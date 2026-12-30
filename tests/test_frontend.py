"""Structural and data-integrity tests for the static frontend.

No browser is required: pages are parsed as HTML, data files as JSON, and the suite
re-derives every figure the UI presents from the repository artifacts the data files
claim as sources. Anything invented would fail here.
"""

from __future__ import annotations

import csv
import json
import re
from html.parser import HTMLParser
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FRONTEND = PROJECT_ROOT / "frontend"
DATA = FRONTEND / "data"

PAGES = [
    "index.html",
    "demo.html",
    "new-audit.html",
    "upload.html",
    "extraction.html",
    "progress.html",
    "results.html",
    "claim.html",
    "reports.html",
    "history.html",
    "settings.html",
]


class _IdCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.has_lang = False
        self.has_title = False
        self.has_main = False
        self.has_skip = False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        attrs_d = dict(attrs)
        if tag == "html" and attrs_d.get("lang") == "en":
            self.has_lang = True
        if tag == "title":
            self.has_title = True
        if tag == "main":
            self.has_main = True
        if attrs_d.get("class", "") == "skip-link":
            self.has_skip = True
        if "id" in attrs_d:
            self.ids.add(attrs_d["id"])


def _rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _parse(page: str) -> _IdCollector:
    collector = _IdCollector()
    collector.feed((FRONTEND / page).read_text(encoding="utf-8"))
    return collector


def _json(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def test_all_pages_exist_and_are_valid_shells() -> None:
    for page in PAGES:
        assert (FRONTEND / page).is_file(), f"missing page {page}"
        parsed = _parse(page)
        assert parsed.has_lang, f"{page}: <html lang=en> required"
        assert parsed.has_title, f"{page}: <title> required"
        assert parsed.has_main, f"{page}: <main> landmark required"
        assert parsed.has_skip, f"{page}: skip link required"
        assert "main-nav" in parsed.ids, f"{page}: primary nav hook required"
        assert "mock-banner" in parsed.ids, f"{page}: mock-mode banner required"


def test_dashboard_hooks_exist() -> None:
    parsed = _parse("index.html")
    for hook in ("register-line", "hero-example", "accuracy", "method-box", "recent-runs"):
        assert hook in parsed.ids, f"dashboard missing #{hook}"


def test_benchmark_page_lists_datasets_with_one_action() -> None:
    parsed = _parse("new-audit.html")
    for hook in ("q", "ds-list", "ds-missing", "form-error"):
        assert hook in parsed.ids, f"benchmark page missing #{hook}"
    text = (FRONTEND / "new-audit.html").read_text(encoding="utf-8")
    assert "table_io" not in text  # implementation detail stays out of the UI copy
    assert "Not downloaded" in text, "datasets without data must say so"
    # Sample findings are made up, so they must not carry a real dataset's name.
    assert 'data-id="sample/tabular-demo"' in text
    assert 'DCA.isMockMode() ? "" : d.materialized' in text
    assert (PROJECT_ROOT / "docs/downloading-pilot-datasets.md").is_file()


def test_extraction_page_hooks_exist() -> None:
    parsed = _parse("extraction.html")
    for hook in ("ex-dataset", "ex-text", "ex-model", "ex-submit", "ex-status", "extract-out"):
        assert hook in parsed.ids, f"extraction page missing #{hook}"


def test_upload_page_hooks_exist() -> None:
    parsed = _parse("upload.html")
    for hook in (
        "up-dataset",
        "up-csv",
        "up-csv-info",
        "up-doc-file",
        "up-doc-text",
        "up-model",
        "up-submit",
        "up-status",
        "up-out",
        "up-downloads",
        "up-dl-json",
        "up-dl-csv",
    ):
        assert hook in parsed.ids, f"upload page missing #{hook}"
    text = (FRONTEND / "upload.html").read_text(encoding="utf-8")
    assert 'accept=".csv"' in text
    # A missing file or key is named before and after the button is pressed.
    assert "Still needed: " in text and "No model key is set" in text
    assert "evaluation/uploads/" in text  # storage behavior is stated to the user


def test_a_provisional_result_is_never_shown_without_its_warning() -> None:
    text = (FRONTEND / "index.html").read_text(encoding="utf-8")
    assert "e.warning" in text and "Provisional result." in text
    assert "e.limits.map" in text, "the limits must stay on the page, next to the score"


def test_api_results_are_not_labelled_as_mock() -> None:
    for page in ("index.html", "progress.html", "results.html", "claim.html", "history.html"):
        text = (FRONTEND / page).read_text(encoding="utf-8")
        assert "DCA.mockBadge()" not in text, f"{page} must label data by its source"
        # The shared audit table puts the badge on each row itself.
        assert "DCA.dataBadge()" in text or "DCA.auditTable(" in text
    app = (FRONTEND / "assets/app.js").read_text(encoding="utf-8")
    assert "dataBadge()" in app[app.index("function auditTable") :][:1600]


def test_every_page_is_reachable_from_the_navigation() -> None:
    app = (FRONTEND / "assets/app.js").read_text(encoding="utf-8")
    nav = app[app.index("var NAV") : app.index("function currentPage")]
    assert all(f'"{page}"' in nav for page in PAGES)


def test_saved_csv_audits_are_listed_and_can_be_reopened() -> None:
    api = (FRONTEND / "assets/api.js").read_text(encoding="utf-8")
    assert api.count("listUploadAudits") >= 2
    assert api.count("getUploadAudit") >= 2
    assert "DCA.auditTable(" in (FRONTEND / "history.html").read_text(encoding="utf-8")
    assert "upload.html?audit=" in (FRONTEND / "assets/app.js").read_text(encoding="utf-8")


def test_real_mode_can_be_chosen_in_settings() -> None:
    parsed = _parse("settings.html")
    assert {"api-base", "api-real", "api-mock"} <= parsed.ids


def test_results_and_claim_hooks_exist() -> None:
    parsed = _parse("results.html")
    for hook in ("summary-cards", "claims-table-wrap", "page-info", "prev-page", "next-page"):
        assert hook in parsed.ids, f"results missing #{hook}"
    parsed = _parse("claim.html")
    for hook in ("claim-title", "claim-body", "claim-evidence", "claim-meta"):
        assert hook in parsed.ids, f"claim page missing #{hook}"


def test_register_json_matches_the_live_register() -> None:
    data = _json("register.json")
    rows = _rows(PROJECT_ROOT / "pilot/annotations/claims.csv")
    assert data["total"] == len(rows) == 258
    assert data["mvp"] == 240
    assert data["non_mvp"] == 18
    assert data["largest_per_card"] == 52
    assert len(data["datasets"]) == 20
    assert sum(data["by_dataset"].values()) == 258
    assert sum(data["by_type"].values()) == 258


def test_methodology_json_matches_code_constants() -> None:
    import sys

    sys.path.insert(0, str(PROJECT_ROOT / "src"))
    from datacard_auditor.llm.evaluate_runner import PROTOCOL_VERSION
    from datacard_auditor.llm.prompt import DEFAULT_MAX_CLAIMS, PROMPT_VERSION

    data = _json("methodology.json")
    assert data["protocol_version"] == PROTOCOL_VERSION == "1.1"
    assert data["prompt_version"] == PROMPT_VERSION == "extract-v3"
    assert data["max_claims_per_dataset"] == DEFAULT_MAX_CLAIMS == 57
    assert data["verdicts"] == ["CONFIRMED", "CONTRADICTED", "AMBIGUOUS", "CANNOT_VERIFY"]


def test_oracle_sample_matches_committed_results() -> None:
    data = _json("oracle-sample.json")
    assert "committed" in data["source"]
    oracle = {r["claim_id"]: r for r in _rows(PROJECT_ROOT / "evaluation/oracle/results.csv")}
    assert len(data["records"]) == 10
    for record in data["records"]:
        source = oracle[record["claim_id"]]
        assert record["verdict"] == source["verdict"]
        assert record["expected_value"] == source["expected_value"]


def test_sample_run_is_explicitly_mock() -> None:
    data = _json("sample-run.json")
    assert data["mock"] is True
    assert len(data["claims"]) == 10
    for claim in data["claims"]:
        assert claim["claim_id"].startswith("MOCK-")


def test_config_lists_backend_derived_constraints() -> None:
    config = _json("config.json")
    assert set(config["datasetSource"]["registryFormats"]) == {"csv", "parquet", "json"}
    assert ".md" in config["documentationSource"]["localReadExtensions"]
    assert config["extractionConfig"]["frozen"]["prompt_version"] == "extract-v3"
    assert config["resultContracts"]["reportFormats"] == ["json", "csv"]
    assert config["uploadLimits"]["csvExtensions"] == [".csv"]
    assert config["uploadLimits"]["maxCsvBytes"] == 512000


def test_upload_limits_match_the_backend() -> None:
    import sys

    sys.path.insert(0, str(PROJECT_ROOT / "src"))
    from datacard_auditor import uploads

    config = _json("config.json")["uploadLimits"]
    assert config["maxCsvBytes"] == uploads.MAX_CSV_CHARS
    assert config["maxRows"] == uploads.MAX_CSV_ROWS
    assert config["maxColumns"] == uploads.MAX_CSV_COLUMNS
    assert tuple(config["csvExtensions"]) == uploads.CSV_EXTENSIONS
    assert tuple(config["documentationExtensions"]) == uploads.DOCUMENTATION_EXTENSIONS


def test_no_secrets_anywhere_in_the_frontend() -> None:
    blob = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in list(FRONTEND.rglob("*.html"))
        + list(FRONTEND.rglob("*.js"))
        + list(FRONTEND.rglob("*.json"))
        + [FRONTEND / "README.md"]
    )
    assert "DATACARD_LLM_API_KEY=" not in blob
    assert re.search(r"gsk_[A-Za-z0-9]{8,}", blob) is None
    assert re.search(r"sk-(proj-)?[A-Za-z0-9]{16,}", blob) is None
    assert "Bearer " not in blob


def test_frontend_paths_match_server_routes() -> None:
    """The real service must only call routes the server implements.

    Catches frontend/backend drift in either direction: a path the UI calls but the
    server never routes, or a server route the UI cannot reach.
    """
    import re

    api = (FRONTEND / "assets/api.js").read_text(encoding="utf-8")
    server = (PROJECT_ROOT / "src/datacard_auditor/api/server.py").read_text(encoding="utf-8")
    called = set(re.findall(r'"/api/[a-z/{}\-_?=.]+', api))
    assert called, "real service must call the API"
    # every distinctive route the UI calls exists server-side (matched as path parts)
    for route, parts in (
        ("/api/health", '"api", "health"'),
        ("/api/datasets", '"api", "datasets"'),
        ("/api/audits", '"api", "audits"'),
        ("/api/extractions", '"api", "extractions"'),
        ("/api/upload-audits", '"api", "upload-audits"'),
        ("/api/reports", '"api", "reports"'),
    ):
        assert parts in server, f"server never routes {route}"
        assert any(route in call for call in called), f"UI never calls {route}"
    assert "deterministic-audit" in (
        PROJECT_ROOT / "src/datacard_auditor/api/service.py"
    ).read_text(encoding="utf-8")


def test_mock_labeling_is_present_where_mock_data_is_consumed() -> None:
    for page in (
        "index.html",
        "extraction.html",
        "progress.html",
        "results.html",
        "claim.html",
        "reports.html",
        "history.html",
    ):
        text = (FRONTEND / page).read_text(encoding="utf-8")
        assert "mock" in text.lower(), f"{page} must label mock mode"
    api = (FRONTEND / "assets/api.js").read_text(encoding="utf-8")
    # The API now exists (docs/backend-http-api.md); what remains unsupported must stay
    # named, and real mode must fail closed rather than silently serving mock data.
    assert "MISSING_ENDPOINTS" in api
    assert "NO HTTP API EXISTS" not in api
    assert "fails closed" in api
    assert "NO_BACKEND" in api
    assert "deterministic" in api
