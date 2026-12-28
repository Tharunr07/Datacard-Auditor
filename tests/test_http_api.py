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
from datacard_auditor.api.service import ApiError, run_llm_extraction
from datacard_auditor.llm.errors import ProviderError
from datacard_auditor.llm.types import Documentation

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    runs_base = tmp_path_factory.mktemp("api-runs")
    uploads_base = tmp_path_factory.mktemp("api-uploads")
    httpd = make_server("127.0.0.1", 0, runs_base=runs_base, uploads_base=uploads_base)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield {
        "port": port,
        "runs_base": runs_base,
        "uploads_base": uploads_base,
        "httpd": httpd,
    }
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


def _materialized(dataset_id: str) -> bool:
    return any(d["id"] == dataset_id and d["materialized"] for d in service_mod.list_datasets())


def _datasets_pkg_available() -> bool:
    import importlib.util

    return importlib.util.find_spec("datasets") is not None


def test_datasets_lists_the_registry(server) -> None:
    payload = get_json(server, "/api/datasets")
    assert len(payload["datasets"]) == 20
    by_id = {d["id"]: d for d in payload["datasets"]}
    assert "scikit-learn/iris" in by_id
    entry = by_id["scikit-learn/iris"]
    assert entry["gold_claims"] == 6
    if not entry["materialized"]:
        pytest.skip(
            "scikit-learn/iris is not materialized locally (pilot/datasets/raw is gitignored)"
        )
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
    if not _materialized("scikit-learn/iris"):
        pytest.skip(
            "scikit-learn/iris is not materialized locally (pilot/datasets/raw is gitignored)"
        )
    if not _datasets_pkg_available():
        pytest.skip("optional 'datasets' package is not installed (install .[hf])")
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

    if not _materialized("supersam7/bike_sharing"):
        pytest.skip(
            "supersam7/bike_sharing is not materialized locally (pilot/datasets/raw is gitignored)"
        )
    if not _datasets_pkg_available():
        pytest.skip("optional 'datasets' package is not installed (install .[hf])")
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
    if len(payload["runs"]) < 2:
        pytest.skip("fewer than 2 runs were created (materialized-dataset tests were skipped)")
    assert all("claims" not in run for run in payload["runs"])
    assert all(run["mock"] is False for run in payload["runs"])


def test_get_run_results_and_claim(server) -> None:
    runs = get_json(server, "/api/audits")["runs"]
    if not runs:
        pytest.skip("no runs created (materialized-dataset tests were skipped)")
    run_id = runs[0]["id"]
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
    runs = get_json(server, "/api/audits")["runs"]
    if not runs:
        pytest.skip("no runs created (materialized-dataset tests were skipped)")
    run_id = runs[0]["id"]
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
    if not reports:
        pytest.skip("no reports created (materialized-dataset tests were skipped)")
    assert reports
    entry = reports[0]
    assert entry["formats"] == ["json", "csv"]
    for fmt, media in (("json", "application/json"), ("csv", "text/csv")):
        status, headers, data = request(
            server, "GET", f"/api/reports/{entry['id']}/download?format={fmt}"
        )
        assert status == 200
        assert media in {k.lower(): v for k, v in headers}["content-type"]
        assert dict(headers).get("Access-Control-Allow-Origin") == "*"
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


class StubExtractionClient:
    """A model stand-in: canned responses, no network, no credential."""

    def __init__(self, responses: list) -> None:
        self.responses = list(responses)
        self.calls = 0

    def complete(self, messages: list, *, max_tokens: int = 4000) -> str:
        self.calls += 1
        if len(self.responses) > 1:
            return self.responses.pop(0)
        return self.responses[0]


VALID_EXTRACTION_RESPONSE = json.dumps(
    {
        "claims": [
            {
                "quote": "The dataset holds 100 rows.",
                "doc_location": "README.md, Overview",
                "claim_type": "row count",
                "testability": "testable",
                "expected_value": "100 rows",
                "count_unit": "rows",
            },
            {
                "quote": "No value is ever missing.",
                "doc_location": "README.md, Quality",
                "claim_type": "missing values",
                "testability": "testable",
                "expected_value": "0 missing",
                "referenced_column": "age",
            },
        ],
    }
)


def _doc(
    dataset: str = "scikit-learn/iris",
    text: str = "The dataset holds 100 rows. No value is ever missing.",
) -> object:

    return Documentation(dataset=dataset, text=text)


def test_extraction_returns_unscored_drafts() -> None:

    record = run_llm_extraction(_doc(), client=StubExtractionClient([VALID_EXTRACTION_RESPONSE]))
    extraction = record["extraction"]
    assert extraction["status"] == "ok"
    assert [c["claim_id"] for c in extraction["claims"]] == ["LLM-0001", "LLM-0002"]
    assert extraction["claims"][0]["expected_value"] == "100 rows"
    assert extraction["claims"][1]["referenced_column"] == "age"
    assert record["meta"]["protocol_version"] == "1.1"
    assert record["meta"]["prompt_version"] == "extract-v3"


def test_extraction_record_carries_no_verdicts_or_observations() -> None:

    record = run_llm_extraction(_doc(), client=StubExtractionClient([VALID_EXTRACTION_RESPONSE]))
    blob = json.dumps(record)
    for forbidden in (
        "verdict",
        "observed_value",
        "checker_outcome",
        "CONFIRMED",
        "CONTRADICTED",
        "column_schema_check",
    ):
        assert forbidden not in blob, f"extraction must not contain {forbidden}"


def test_extraction_rejects_bad_input() -> None:

    stub = StubExtractionClient([VALID_EXTRACTION_RESPONSE])
    with pytest.raises(ApiError) as excinfo:
        run_llm_extraction(_doc(text="   "), client=stub)
    assert excinfo.value.status == 400
    with pytest.raises(ApiError) as excinfo:
        run_llm_extraction(_doc(text="x" * 200001), client=stub)
    assert excinfo.value.status == 400
    for bad_attempts in (0, 11, "3", None):
        with pytest.raises(ApiError) as excinfo:
            run_llm_extraction(_doc(), max_attempts=bad_attempts, client=stub)
        assert excinfo.value.status == 400, bad_attempts
    assert stub.calls == 0, "invalid input must never reach the model"


def test_extraction_refuses_corrupted_documentation() -> None:

    stub = StubExtractionClient([VALID_EXTRACTION_RESPONSE])
    with pytest.raises(ApiError) as excinfo:
        run_llm_extraction(_doc(text="� unreadable �"), client=stub)
    assert excinfo.value.status == 422
    assert excinfo.value.code == "documentation_refused"
    assert stub.calls == 0


def test_extraction_provider_failure_is_a_failed_record_not_invented_claims() -> None:

    class TimingOut:
        def complete(self, messages: list, *, max_tokens: int = 4000) -> str:
            raise ProviderError("timed out after 5s")

    record = run_llm_extraction(_doc(), client=TimingOut())
    assert record["extraction"]["status"] == "failed"
    assert record["extraction"]["claims"] == []
    assert any("timed out" in error for error in record["extraction"]["errors"])


def test_extraction_malformed_output_is_a_failed_record() -> None:

    record = run_llm_extraction(
        _doc(), max_attempts=1, client=StubExtractionClient(["not json at all"])
    )
    assert record["extraction"]["status"] == "failed"
    assert record["extraction"]["failure_kind"] == "invalid_response"
    assert record["extraction"]["claims"] == []


def test_http_extraction_round_trip(server, monkeypatch) -> None:
    monkeypatch.setattr(
        service_mod, "build_client", lambda: StubExtractionClient([VALID_EXTRACTION_RESPONSE])
    )
    status, _headers, data = request(
        server,
        "POST",
        "/api/extractions",
        {
            "documentation": {
                "dataset": "scikit-learn/iris",
                "text": "The dataset holds 100 rows. No value is ever missing.",
            }
        },
    )
    assert status == 200, data[:300]
    record = json.loads(data.decode("utf-8"))
    assert [c["claim_id"] for c in record["extraction"]["claims"]] == ["LLM-0001", "LLM-0002"]
    assert "verdict" not in json.dumps(record)


def test_http_extraction_audit_reaches_a_deterministic_verdict(server, monkeypatch) -> None:
    if not _materialized("scikit-learn/iris"):
        pytest.skip(
            "scikit-learn/iris is not materialized locally (pilot datasets raw dir is gitignored)"
        )
    if not _datasets_pkg_available():
        pytest.skip("optional 'datasets' package is not installed (install .[hf])")
    response = json.dumps(
        {
            "claims": [
                {
                    "quote": "The dataset holds 150 rows.",
                    "doc_location": "README.md, Overview",
                    "claim_type": "row count",
                    "testability": "testable",
                    "expected_value": "150",
                    "count_unit": "rows",
                }
            ]
        }
    )
    monkeypatch.setattr(service_mod, "build_client", lambda: StubExtractionClient([response]))
    status, _headers, data = request(
        server,
        "POST",
        "/api/extraction-audits",
        {
            "documentation": {
                "dataset": "scikit-learn/iris",
                "text": "The dataset holds 150 rows.",
            }
        },
    )
    assert status == 200, data[:300]
    record = json.loads(data.decode("utf-8"))
    assert record["method"] == "llm+deterministic"
    assert record["claims"][0]["checker"] == "row_count_check"
    assert record["claims"][0]["verdict"] == "CONFIRMED"


def test_http_upload_audit_round_trip_list_get_and_download(server, monkeypatch) -> None:
    response = json.dumps(
        {
            "claims": [
                {
                    "quote": "The dataset has 2 rows.",
                    "doc_location": "README.md, Overview",
                    "claim_type": "row count",
                    "testability": "testable",
                    "expected_value": "2",
                    "count_unit": "rows",
                }
            ]
        }
    )
    monkeypatch.setattr(service_mod, "build_client", lambda: StubExtractionClient([response]))
    status, _headers, data = request(
        server,
        "POST",
        "/api/upload-audits",
        {
            "dataset": "my-upload",
            "csv": "code,value\n00123,1\n00456,2\n",
            "csv_filename": "data.csv",
            "documentation": "The dataset has 2 rows.",
            "documentation_filename": "README.md",
        },
    )
    assert status == 201, data[:300]
    record = json.loads(data.decode("utf-8"))["audit"]
    assert record["claims"][0]["verdict"] == "CONFIRMED"
    assert record["source"]["rows"] == 2
    audit_id = record["id"]

    listed = get_json(server, "/api/upload-audits")
    assert any(item["id"] == audit_id for item in listed["audits"])

    fetched = get_json(server, f"/api/upload-audits/{audit_id}")
    assert fetched["audit"]["id"] == audit_id

    status, headers, body = request(
        server, "GET", f"/api/upload-audits/{audit_id}/download?format=json"
    )
    assert status == 200
    assert dict(headers).get("Content-Type") == "application/json"
    assert json.loads(body.decode("utf-8"))["id"] == audit_id

    status, headers, body = request(
        server, "GET", f"/api/upload-audits/{audit_id}/download?format=csv"
    )
    assert status == 200
    assert dict(headers).get("Content-Type") == "text/csv"
    # The website runs on another port, so without this header the browser blocks the download.
    assert dict(headers).get("Access-Control-Allow-Origin") == "*"
    assert body.decode("utf-8").splitlines()[0].startswith("audit_id,dataset")


def test_http_upload_audit_rejects_bad_csv_without_calling_a_model(server) -> None:
    status, _headers, data = request(
        server,
        "POST",
        "/api/upload-audits",
        {
            "dataset": "d",
            "csv": "a,a\n1,2\n",
            "csv_filename": "data.csv",
            "documentation": "docs",
        },
    )
    assert status == 400
    assert "duplicate" in json.loads(data.decode("utf-8"))["message"]


def test_http_upload_audit_rejects_malformed_fields(server) -> None:
    base = {
        "dataset": "d",
        "csv": "a\n1\n",
        "csv_filename": "data.csv",
        "documentation": "docs",
    }
    for bad in (
        {},
        {**base, "dataset": ""},
        {**base, "csv": ""},
        {**base, "csv": 7},
        {**base, "csv_filename": 7},
        {**base, "documentation": ""},
        {**base, "documentation_filename": 7},
        {**base, "max_attempts": 99},
    ):
        status, _h, _d = request(server, "POST", "/api/upload-audits", bad)
        assert status == 400, bad


def test_http_upload_audit_ids_and_formats_are_validated(server) -> None:
    status, _h, _d = request(server, "GET", "/api/upload-audits/not-an-id")
    assert status == 400
    status, _h, _d = request(server, "GET", "/api/upload-audits/2026-01-01T000000Z-abcdef")
    assert status == 404
    status, _h, _d = request(
        server, "GET", "/api/upload-audits/2026-01-01T000000Z-abcdef/download?format=json"
    )
    assert status == 404
    status, _h, _d = request(
        server, "GET", "/api/upload-audits/2026-01-01T000000Z-abcdef/download?format=html"
    )
    assert status == 400


def test_http_extraction_model_override_reaches_the_record(server, monkeypatch) -> None:
    from types import SimpleNamespace

    stub = StubExtractionClient([VALID_EXTRACTION_RESPONSE])
    stub.config = SimpleNamespace(
        model="orig", api_key_env="K", base_url="U", timeout=5, api_style="openai"
    )
    monkeypatch.setattr(service_mod, "build_client", lambda: stub)
    status, _headers, data = request(
        server,
        "POST",
        "/api/extractions",
        {
            "documentation": {"dataset": "scikit-learn/iris", "text": "Some text here."},
            "model": "other/model",
        },
    )
    assert status == 200, data[:300]
    assert json.loads(data.decode("utf-8"))["extraction"]["model"] == "other/model"


def test_http_extraction_without_configuration_is_503(server, monkeypatch) -> None:
    body = {"documentation": {"dataset": "scikit-learn/iris", "text": "Some text here."}}
    monkeypatch.delenv("DATACARD_LLM_API_KEY", raising=False)
    monkeypatch.delenv("DATACARD_LLM_MODEL", raising=False)
    status, _headers, data = request(server, "POST", "/api/extractions", body)
    assert status == 503
    assert json.loads(data.decode("utf-8"))["error"] == "model_not_configured"
    monkeypatch.setenv("DATACARD_LLM_MODEL", "test/only-a-model-id")
    status, _headers, data = request(server, "POST", "/api/extractions", body)
    assert status == 503
    assert json.loads(data.decode("utf-8"))["error"] == "credential_not_configured"


def test_http_extraction_rejects_malformed_bodies(server) -> None:
    status, _h, _d = request(server, "POST", "/api/extractions", raw=b"{oops")
    assert status == 400
    status, _h, _d = request(server, "POST", "/api/extractions", {})
    assert status == 400
    status, _h, _d = request(
        server, "POST", "/api/extractions", {"documentation": {"dataset": "", "text": "x"}}
    )
    assert status == 400
    status, _h, _d = request(
        server, "POST", "/api/extractions", {"documentation": {"dataset": "d", "text": "  "}}
    )
    assert status == 400
    status, _h, _d = request(
        server,
        "POST",
        "/api/extractions",
        {"documentation": {"dataset": "d", "text": "x"}, "max_attempts": 99},
    )
    assert status == 400
    status, _h, _d = request(server, "GET", "/api/extractions")
    assert status == 404


def test_extraction_paths_never_echo_credentials(server, monkeypatch) -> None:
    monkeypatch.setenv("DATACARD_LLM_API_KEY", "gsk_test_secret_value_abc123")
    monkeypatch.setattr(
        service_mod, "build_client", lambda: StubExtractionClient([VALID_EXTRACTION_RESPONSE])
    )
    bodies = []
    _s, _h, data = request(
        server,
        "POST",
        "/api/extractions",
        {"documentation": {"dataset": "scikit-learn/iris", "text": "Some text here."}},
    )
    bodies.append(data.decode("utf-8"))
    _s, _h, data = request(server, "POST", "/api/extractions", {"documentation": {"dataset": "d"}})
    bodies.append(data.decode("utf-8"))
    for body in bodies:
        assert "gsk_test_secret_value_abc123" not in body
        assert "DATACARD_LLM_API_KEY" not in body
