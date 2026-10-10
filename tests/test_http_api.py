"""Contract tests for the deterministic audit HTTP API.

Every test runs against an in-process server on 127.0.0.1 with an ephemeral port and an
isolated runs directory. No test touches the real evaluation artifacts, the network beyond
loopback, credentials, or the LLM path. POST /api/audits exercises real checkers against
real materialized data; nothing here is mocked except the transport itself.
"""

from __future__ import annotations

import http.client
import json
import threading
from pathlib import Path

import pytest

from datacard_auditor.api import service as service_mod
from datacard_auditor.api.server import make_server

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    runs_base = tmp_path_factory.mktemp("api-runs")
    httpd = make_server("127.0.0.1", 0, runs_base=runs_base)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield {"port": port, "runs_base": runs_base, "httpd": httpd}
    httpd.shutdown()
    httpd.server_close()
    thread.join(timeout=5)


def request(server, method, path, body=None, raw: bytes | None = None):
    conn = http.client.HTTPConnection("127.0.0.1", server["port"], timeout=30)
    headers = {}
    payload = raw
    if body is not None:
        payload = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    conn.request(method, path, body=payload, headers=headers)
    response = conn.getresponse()
    data = response.read()
    conn.close()
    return response.status, response.getheaders(), data


def get_json(server, path):
    status, _headers, data = request(server, "GET", path)
    assert status == 200, f"GET {path} -> {status}: {data[:200]!r}"
    return json.loads(data.decode("utf-8"))


def test_health_reports_versions_and_method(server) -> None:
    payload = get_json(server, "/api/health")
    assert payload["status"] == "ok"
    assert payload["protocol_version"] == "1.1"
    assert payload["prompt_version"] == "extract-v3"
    assert payload["method"] == "deterministic"


def test_datasets_lists_the_registry(server) -> None:
    payload = get_json(server, "/api/datasets")
    assert len(payload["datasets"]) == 20
    by_id = {d["id"]: d for d in payload["datasets"]}
    assert "scikit-learn/iris" in by_id
    entry = by_id["scikit-learn/iris"]
    assert entry["gold_claims"] == 6
    assert entry["materialized"] is True
    assert entry["card"] is True
    assert set(entry) == {
        "id",
        "platform",
        "format",
        "license",
        "revision",
        "materialized",
        "card",
        "gold_claims",
    }


def test_post_audit_returns_real_deterministic_verdicts(server) -> None:
    status, _headers, data = request(
        server, "POST", "/api/audits", {"dataset": "scikit-learn/iris"}
    )
    assert status == 201, data[:300]
    run = json.loads(data.decode("utf-8"))["run"]
    assert run["method"] == "deterministic"
    assert run["mock"] is False
    assert run["status"] == "completed"
    assert run["summary"]["total"] == 6
    assert sum(run["summary"]["by_verdict"].values()) == 6
    assert len(run["claims"]) == 6
    for claim in run["claims"]:
        assert claim["verdict"] in ("CONFIRMED", "CONTRADICTED", "AMBIGUOUS", "CANNOT_VERIFY")
        assert claim["dataset"] == "scikit-learn/iris"
    persisted = server["runs_base"] / run["id"] / "deterministic-audit.json"
    assert persisted.is_file()
    assert (server["runs_base"] / run["id"] / "deterministic-audit.csv").is_file()


def test_post_audit_without_a_checker_needs_no_table(server) -> None:
    # Run directories are timestamped to the second and a second POST in the same second is
    # refused as a duplicate (409) rather than silently merged, so the suite waits out the
    # clock: any 1.1s interval is guaranteed to cross a second boundary.
    import time

    time.sleep(1.1)
    status, _headers, data = request(
        server, "POST", "/api/audits", {"dataset": "supersam7/bike_sharing"}
    )
    assert status == 201, data[:300]
    run = json.loads(data.decode("utf-8"))["run"]
    assert run["summary"] == {"total": 1, "by_verdict": {"CANNOT_VERIFY": 1}}


def test_post_unknown_dataset_is_404(server) -> None:
    status, _headers, data = request(server, "POST", "/api/audits", {"dataset": "nope/nothing"})
    assert status == 404
    assert json.loads(data.decode("utf-8"))["error"] == "unknown_dataset"


def test_post_rejects_malformed_bodies(server) -> None:
    status, _h, _d = request(server, "POST", "/api/audits", raw=b"{not json")
    assert status == 400
    status, _h, _d = request(server, "POST", "/api/audits", {})
    assert status == 400
    status, _h, _d = request(server, "POST", "/api/audits", {"dataset": 42})
    assert status == 400
    status, _h, _d = request(server, "POST", "/api/audits", [])
    assert status == 400


def test_post_rejects_oversized_bodies(server) -> None:
    status, _h, _d = request(
        server, "POST", "/api/audits", raw=b'{"dataset": "' + b"x" * (1024 * 1024 + 8) + b'"}'
    )
    assert status == 413


def test_post_rejects_llm_method_explicitly(server) -> None:
    status, _h, data = request(
        server, "POST", "/api/audits", {"dataset": "scikit-learn/iris", "method": "llm"}
    )
    assert status == 501
    assert json.loads(data.decode("utf-8"))["error"] == "extraction_not_supported"


def test_post_unmaterialized_dataset_is_422_without_writing(server) -> None:
    names = {d["id"] for d in service_mod.list_datasets() if not d["materialized"]}
    assert names, "expected at least one unmaterialized dataset in this repo"
    before = {p.name for p in server["runs_base"].iterdir()}
    status, _h, data = request(server, "POST", "/api/audits", {"dataset": sorted(names)[0]})
    assert status == 422
    assert json.loads(data.decode("utf-8"))["error"] == "dataset_not_materialized"
    assert {p.name for p in server["runs_base"].iterdir()} == before


def test_duplicate_run_directory_is_a_conflict_not_an_overwrite(server, tmp_path) -> None:
    from datetime import datetime, timezone

    from datacard_auditor.api.service import ApiError, run_deterministic_audit

    moment = datetime(2026, 10, 10, 4, 0, 0, tzinfo=timezone.utc)
    first = run_deterministic_audit("supersam7/bike_sharing", runs_base=tmp_path, now=moment)
    assert first["id"] == "2026-10-10T040000Z"
    with pytest.raises(ApiError) as excinfo:
        run_deterministic_audit("supersam7/bike_sharing", runs_base=tmp_path, now=moment)
    assert excinfo.value.status == 409
    assert excinfo.value.code == "report_exists"


def test_get_audits_lists_created_runs(server) -> None:
    payload = get_json(server, "/api/audits")
    assert len(payload["runs"]) >= 2
    assert all("claims" not in run for run in payload["runs"])
    assert all(run["mock"] is False for run in payload["runs"])


def test_get_run_results_and_claim(server) -> None:
    run_id = get_json(server, "/api/audits")["runs"][0]["id"]
    record = get_json(server, f"/api/audits/{run_id}")
    assert record["run"]["id"] == run_id
    assert len(record["run"]["claims"]) == record["run"]["summary"]["total"]
    results = get_json(server, f"/api/audits/{run_id}/results")
    assert results["id"] == run_id
    assert len(results["claims"]) == record["run"]["summary"]["total"]
    claim_id = record["run"]["claims"][0]["claim_id"]
    claim = get_json(server, f"/api/audits/{run_id}/claims/{claim_id}")
    assert claim["claim"]["claim_id"] == claim_id


def test_missing_runs_and_claims_are_404(server) -> None:
    status, _h, data = request(server, "GET", "/api/audits/2000-01-01T000000Z")
    assert status == 404
    assert json.loads(data.decode("utf-8"))["error"] == "report_not_found"
    run_id = get_json(server, "/api/audits")["runs"][0]["id"]
    status, _h, _d = request(server, "GET", f"/api/audits/{run_id}/claims/CLM-9999")
    assert status == 404


def test_malformed_ids_and_traversal_are_400(server) -> None:
    for path in (
        "/api/audits/not-an-id",
        "/api/audits/../claims.csv",
        "/api/audits/%2e%2e/claims.csv",
        "/api/audits/2026-10-10T043602Z/claims/not-a-claim",
    ):
        status, _h, _d = request(server, "GET", path)
        assert status == 400, path


def test_reports_list_and_download_round_trip(server) -> None:
    reports = get_json(server, "/api/reports")["reports"]
    assert reports
    entry = reports[0]
    assert entry["formats"] == ["json", "csv"]
    for fmt, media in (("json", "application/json"), ("csv", "text/csv")):
        status, headers, data = request(
            server, "GET", f"/api/reports/{entry['id']}/download?format={fmt}"
        )
        assert status == 200
        assert media in {k.lower(): v for k, v in headers}["content-type"]
        stored = (server["runs_base"] / entry["id"] / f"deterministic-audit.{fmt}").read_bytes()
        assert data == stored, "downloaded bytes must equal the stored artifact"
    status, _h, _d = request(server, "GET", f"/api/reports/{entry['id']}/download?format=xml")
    assert status == 400
    status, _h, _d = request(server, "GET", "/api/reports/2000-01-01T000000Z/download?format=json")
    assert status == 404


def test_unknown_routes_and_methods(server) -> None:
    status, _h, _d = request(server, "GET", "/api/nope")
    assert status == 404
    status, _h, _d = request(server, "PUT", "/api/audits")
    assert status == 405
    status, _h, _d = request(server, "POST", "/api/datasets")
    assert status == 405
    status, headers, _d = request(server, "OPTIONS", "/api/audits")
    assert status == 204
    lowered = {k.lower(): v for k, v in headers}
    assert lowered.get("access-control-allow-origin") == "*"


def test_json_responses_carry_cors_headers(server) -> None:
    _status, headers, _data = request(server, "GET", "/api/health")
    lowered = {k.lower(): v for k, v in headers}
    assert lowered.get("access-control-allow-origin") == "*"


def test_errors_carry_no_paths_or_secrets(server, monkeypatch) -> None:
    monkeypatch.setenv("DATACARD_LLM_API_KEY", "gsk_test_secret_value_abc123")
    bodies = []
    for method, path, body in [
        ("GET", "/api/nope", None),
        ("PUT", "/api/audits", None),
        ("POST", "/api/audits", {"dataset": "nope/nothing"}),
        ("GET", "/api/audits/not-an-id", None),
    ]:
        _s, _h, data = request(server, method, path, body)
        bodies.append(data.decode("utf-8", errors="replace"))
    runs_base = str(server["runs_base"])
    for body in bodies:
        assert "gsk_test_secret_value_abc123" not in body
        assert "DATACARD_LLM_API_KEY" not in body
        assert runs_base not in body
