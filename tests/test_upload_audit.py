"""Tests for CSV upload, upload audits and downloadable reports.

Everything is local: CSV fixtures are in-memory strings, the model is a stub and
reports are written under ``tmp_path``. No network, credential or live API call.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime
from pathlib import Path

import pytest

from datacard_auditor import upload_reports, uploads
from datacard_auditor._compat import UTC
from datacard_auditor.api.service import (
    ApiError,
    get_upload_audit,
    list_upload_audits,
    run_upload_audit,
    upload_report_bytes,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)

DOC_TEXT = (
    "Records: 3 rows.\n"
    "Columns: a, b, d, cls, v.\n"
    "Missing: no missing values.\n"
    "Dates: 2020-01-01 to 2020-12-31.\n"
    "Classes: 2 groups.\n"
    "Duplicates: none.\n"
    "Values: {1, 2, 3}.\n"
)

CSV_TEXT = "a,b,d,cls,v\n1,x,2020-06-01,g1,1\n2,y,2020-07-01,g1,2\n3,z,2020-12-31,g2,3\n"


class StubClient:
    """Canned model output that records every message it was shown."""

    def __init__(self, response: str) -> None:
        self.response = response
        self.calls = 0
        self.messages: list[list] = []

    def complete(self, messages: list, *, max_tokens: int = 4000) -> str:
        self.calls += 1
        self.messages.append(list(messages))
        return self.response


def payload(claim_type: str, quote: str, expected: str, **extra) -> dict:
    item = {
        "quote": quote,
        "doc_location": "README.md, Fixture",
        "claim_type": claim_type,
        "testability": "testable",
        "expected_value": expected,
    }
    item.update(extra)
    return item


def response(*claims: dict) -> str:
    return json.dumps({"claims": list(claims)})


SEVEN_CLAIMS = response(
    payload("row count", "Records: 3 rows.", "3", count_unit="rows"),
    payload("column presence/types", "Columns: a, b, d, cls, v.", "numeric", referenced_column="a"),
    payload("missing values", "Missing: no missing values.", "0"),
    payload(
        "date range",
        "Dates: 2020-01-01 to 2020-12-31.",
        "2020-01-01 -> 2020-12-31",
        referenced_column="d",
    ),
    payload("class/group balance", "Classes: 2 groups.", "2 distinct", referenced_column="cls"),
    payload(
        "duplicates",
        "Duplicates: none.",
        "none",
        duplicate_expectation="none",
        referenced_column="a",
    ),
    payload("value range", "Values: {1, 2, 3}.", "{1, 2, 3}", referenced_column="v"),
)


def audit(
    model_response: str = SEVEN_CLAIMS,
    *,
    csv_text: str = CSV_TEXT,
    csv_filename: str = "data.csv",
    documentation: str = DOC_TEXT,
    documentation_filename: str = "",
    uploads_base: Path,
    dataset: str = "my-upload",
) -> tuple[dict, StubClient]:
    stub = StubClient(model_response)
    record = run_upload_audit(
        dataset=dataset,
        csv_text=csv_text,
        csv_filename=csv_filename,
        documentation=documentation,
        documentation_filename=documentation_filename,
        client=stub,
        uploads_base=uploads_base,
        now=NOW,
    )
    return record, stub


# --- 1, 5-10. CSV parsing -------------------------------------------------------


def test_valid_csv_upload_is_parsed_without_changing_values() -> None:
    parsed = uploads.parse_csv_text(CSV_TEXT, filename="data.csv", dataset="demo")
    assert parsed.rows == 3
    assert parsed.columns == 5
    assert parsed.table.num_rows == 3
    assert parsed.table.column("b").values == ("x", "y", "z")
    # Whole-number columns are usable by numeric checkers...
    assert parsed.table.column("a").values == (1, 2, 3)
    assert parsed.table.column("a").physical_dtype == "int64"


def test_empty_csv_is_rejected() -> None:
    for text in ("", "   \n", "\ufeff"):
        with pytest.raises(uploads.UploadError, match="empty"):
            uploads.parse_csv_text(text, filename="data.csv")


def test_malformed_csv_is_rejected() -> None:
    with pytest.raises(uploads.UploadError, match=r"malformed|fields"):
        uploads.parse_csv_text('a,b\n1,"unclosed\n', filename="data.csv")
    with pytest.raises(uploads.UploadError, match="fields"):
        uploads.parse_csv_text("a,b\n1,2,3\n", filename="data.csv")


def test_missing_header_is_rejected() -> None:
    with pytest.raises(uploads.UploadError, match="header"):
        uploads.parse_csv_text(",,\n1,2,3\n", filename="data.csv")


def test_duplicate_headers_are_rejected() -> None:
    with pytest.raises(uploads.UploadError, match="duplicate"):
        uploads.parse_csv_text("a,a\n1,2\n", filename="data.csv")
    with pytest.raises(uploads.UploadError, match="duplicate"):
        uploads.parse_csv_text("Age, age \n1,2\n", filename="data.csv")


def test_invalid_encoding_markers_are_rejected() -> None:
    with pytest.raises(uploads.UploadError, match="NUL"):
        uploads.parse_csv_text("a\n\x00\n", filename="data.csv")
    with pytest.raises(uploads.UploadError, match="UTF-8"):
        uploads.parse_csv_text("a\n\ufffd\n", filename="data.csv")


def test_leading_zero_identifiers_are_preserved() -> None:
    parsed = uploads.parse_csv_text("code,zip\n00123,00456\n123,456\n", filename="data.csv")
    assert parsed.table.column("code").values == ("00123", "123")
    # "123" is numeric and "00123" is not, so the column stays text as a whole.
    assert parsed.table.column("code").physical_dtype == "string"


def test_whitespace_is_not_silently_stripped() -> None:
    parsed = uploads.parse_csv_text("x\n 1\n", filename="data.csv")
    assert parsed.table.column("x").values == (" 1",)
    assert parsed.table.column("x").physical_dtype == "string"


def test_empty_cells_become_missing_and_bom_is_stripped() -> None:
    parsed = uploads.parse_csv_text("\ufeffa,b\n1,\n2,x\n", filename="data.csv")
    assert parsed.table.column("a").values == (1, 2)
    assert parsed.table.column("b").values == (None, "x")


def test_unsupported_file_types_are_rejected() -> None:
    with pytest.raises(uploads.UploadError, match="unsupported CSV file type"):
        uploads.parse_csv_text("a\n1\n", filename="data.txt")
    with pytest.raises(uploads.UploadError, match="unsupported documentation file type"):
        uploads.validate_filename(
            "README.json",
            extensions=uploads.DOCUMENTATION_EXTENSIONS,
            label="documentation",
        )


def test_filenames_with_paths_are_rejected() -> None:
    for name in ("../data.csv", "sub/data.csv", "sub\\data.csv"):
        with pytest.raises(uploads.UploadError, match="path"):
            uploads.parse_csv_text("a\n1\n", filename=name)


def test_file_size_row_and_column_limits(monkeypatch) -> None:
    with pytest.raises(uploads.UploadError, match="characters"):
        uploads.parse_csv_text("a\n" + "x" * uploads.MAX_CSV_CHARS, filename="data.csv")

    monkeypatch.setattr(uploads, "MAX_CSV_ROWS", 2)
    with pytest.raises(uploads.UploadError, match="data rows"):
        uploads.parse_csv_text("a\n1\n2\n3\n", filename="data.csv")

    monkeypatch.setattr(uploads, "MAX_CSV_COLUMNS", 2)
    with pytest.raises(uploads.UploadError, match="columns"):
        uploads.parse_csv_text("a,b,c\n1,2,3\n", filename="data.csv")


def test_header_only_csv_is_valid_with_zero_rows() -> None:
    parsed = uploads.parse_csv_text("a,b\n", filename="data.csv")
    assert parsed.rows == 0
    assert parsed.table.num_rows == 0


# --- 2-4. full upload -> extraction -> verification -----------------------------


def test_upload_audit_runs_documentation_and_csv_through_the_pipeline(tmp_path: Path) -> None:
    record, stub = audit(uploads_base=tmp_path, documentation_filename="README.md")
    assert stub.calls == 1
    assert record["status"] == "completed"
    assert record["source"]["kind"] == "csv-upload"
    assert record["source"]["csv_filename"] == "data.csv"
    assert record["source"]["rows"] == 3
    assert record["source"]["documentation_filename"] == "README.md"


def test_all_seven_mvp_claim_types_reach_their_checkers(tmp_path: Path) -> None:
    record, _stub = audit(uploads_base=tmp_path)
    claims = {claim["claim_type"]: claim for claim in record["claims"]}
    expected = {
        "row count": "row_count_check",
        "column presence/types": "column_schema_check",
        "missing values": "missing_values_check",
        "date range": "date_range_check",
        "class/group balance": "class_balance_check",
        "duplicates": "duplicates_check",
        "value range": "value_range_check",
    }
    assert set(claims) == set(expected)
    for claim_type, checker_id in expected.items():
        assert claims[claim_type]["checker"] == checker_id, claims[claim_type]
        assert claims[claim_type]["verdict"] == "CONFIRMED", claims[claim_type]
    assert record["counts"]["by_verdict"] == {
        "CONFIRMED": 7,
        "CONTRADICTED": 0,
        "AMBIGUOUS": 0,
        "CANNOT_VERIFY": 0,
    }


def test_upload_audit_preserves_quote_and_expected_value(tmp_path: Path) -> None:
    record, _stub = audit(uploads_base=tmp_path)
    row_count = next(c for c in record["claims"] if c["claim_type"] == "row count")
    assert row_count["quote"] == "Records: 3 rows."
    assert row_count["expected_value"] == "3"
    assert row_count["observed_value"] == "3"


def test_one_malformed_claim_does_not_stop_the_others(tmp_path: Path) -> None:
    response_text = response(
        payload("row count", "Records: 3 rows.", "3", count_unit="rows"),
        {
            "quote": "Records: 3 rows.",
            "doc_location": "README.md",
            "claim_type": "missing values",
            "testability": "testable",
            # expected_value missing
        },
        payload("missing values", "Missing: no missing values.", "0"),
    )
    record, _stub = audit(response_text, uploads_base=tmp_path)
    assert len(record["claims"]) == 2
    assert record["extraction"]["rejected"]
    assert [c["verdict"] for c in record["claims"]] == ["CONFIRMED", "CONFIRMED"]


def test_model_testability_cannot_bypass_a_contradiction(tmp_path: Path) -> None:
    response_text = response(
        payload(
            "row count",
            "Records: 3 rows.",
            "99",
            count_unit="rows",
            testability="cannot-verify",
        )
    )
    record, _stub = audit(response_text, uploads_base=tmp_path)
    assert record["claims"][0]["verdict"] == "CONTRADICTED"
    assert record["claims"][0]["review_required"] is True


# --- 11-13, 15-16. reports ------------------------------------------------------


def test_report_is_persisted_and_no_temporary_files_remain(tmp_path: Path) -> None:
    record, _stub = audit(uploads_base=tmp_path)
    target = tmp_path / record["id"]
    assert sorted(p.name for p in target.iterdir()) == ["upload-audit.csv", "upload-audit.json"]
    assert not list(tmp_path.rglob(".tmp-*"))


def test_a_failed_write_cleans_up_its_temporary_file_and_directory(
    tmp_path: Path, monkeypatch
) -> None:
    record, _stub = audit(uploads_base=tmp_path)
    report = json.loads((tmp_path / record["id"] / "upload-audit.json").read_text(encoding="utf-8"))
    other_id = "2026-01-01T000000Z-abcdef"
    report["id"] = other_id

    def broken_replace(self, target):
        raise OSError("disk full")

    # Patched on Path, not os: Python 3.10's pathlib keeps its own reference to os.replace.
    monkeypatch.setattr(Path, "replace", broken_replace)
    with pytest.raises(OSError, match="disk full"):
        upload_reports.persist_report(report, tmp_path)
    assert not (tmp_path / other_id).exists()
    assert not list(tmp_path.rglob(".tmp-*"))


def test_report_contents_cover_every_verdict(tmp_path: Path) -> None:
    response_text = response(
        payload("row count", "Records: 3 rows.", "3", count_unit="rows"),
        payload("row count", "Records: 3 rows.", "99", count_unit="rows"),
        payload(
            "row count", "Records: 3 rows.", "~3", count_unit="rows", approximation="approximate"
        ),
        payload("row count", "Records: 3 rows.", "3", count_unit="files"),
    )
    record, _stub = audit(response_text, uploads_base=tmp_path)
    verdicts = [c["verdict"] for c in record["claims"]]
    assert verdicts == ["CONFIRMED", "CONTRADICTED", "AMBIGUOUS", "CANNOT_VERIFY"]
    assert record["counts"]["by_verdict"] == {
        "CONFIRMED": 1,
        "CONTRADICTED": 1,
        "AMBIGUOUS": 1,
        "CANNOT_VERIFY": 1,
    }
    for claim in record["claims"]:
        assert claim["quote"]
        assert claim["expected_value"]
        assert claim["reason"]
    assert record["claims"][0]["evidence"]
    # AMBIGUOUS and CANNOT_VERIFY stay distinct records, not one "unclear" bucket.
    assert record["claims"][2]["verdict"] != record["claims"][3]["verdict"]


def test_report_download_returns_json_and_csv(tmp_path: Path) -> None:
    record, _stub = audit(uploads_base=tmp_path)
    body, media, name = upload_report_bytes(tmp_path, record["id"], "json")
    assert media == "application/json"
    assert name == f"upload-audit-{record['id']}.json"
    assert json.loads(body.decode("utf-8"))["id"] == record["id"]

    body, media, name = upload_report_bytes(tmp_path, record["id"], "csv")
    assert media == "text/csv"
    assert name.endswith(".csv")
    rows = list(csv.DictReader(io.StringIO(body.decode("utf-8"))))
    assert len(rows) == len(record["claims"])
    assert rows[0]["audit_id"] == record["id"]

    with pytest.raises(ApiError) as excinfo:
        upload_report_bytes(tmp_path, record["id"], "html")
    assert excinfo.value.status == 400


def test_invalid_and_traversing_audit_ids_are_rejected(tmp_path: Path) -> None:
    record, _stub = audit(uploads_base=tmp_path)
    for bad in (
        "",
        "not-an-id",
        "../upload-audit",
        record["id"] + "/../x",
        "2026-01-01T000000Z-ABCDEF",
    ):
        with pytest.raises(ApiError) as excinfo:
            get_upload_audit(tmp_path, bad)
        assert excinfo.value.status == 400, bad
    with pytest.raises(ApiError) as excinfo:
        get_upload_audit(tmp_path, "2026-01-01T000000Z-abcdef")
    assert excinfo.value.status == 404

    (tmp_path / "outside.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ApiError) as excinfo:
        get_upload_audit(tmp_path, "..")
    assert excinfo.value.status == 400


def test_list_upload_audits_returns_summaries(tmp_path: Path) -> None:
    record, _stub = audit(uploads_base=tmp_path)
    listed = list_upload_audits(tmp_path)
    assert [item["id"] for item in listed] == [record["id"]]
    assert "claims" not in listed[0]
    assert listed[0]["formats"] == ["json", "csv"]


def test_user_text_is_escaped_in_both_report_formats(tmp_path: Path) -> None:
    hostile = 'evil", <script>alert(1)</script>'
    multiline_quote = "Records: 3 rows.\nColumns: a, b, d, cls, v."
    record, _stub = audit(
        response(payload("row count", multiline_quote, "3", count_unit="rows")),
        uploads_base=tmp_path,
        dataset=hostile,
    )
    assert record["dataset"] == hostile
    assert record["claims"][0]["quote"] == multiline_quote

    json_text = (tmp_path / record["id"] / "upload-audit.json").read_text(encoding="utf-8")
    assert json.loads(json_text)["dataset"] == hostile
    assert json.loads(json_text)["claims"][0]["quote"] == multiline_quote

    csv_text = (tmp_path / record["id"] / "upload-audit.csv").read_text(encoding="utf-8")
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    assert rows[0]["dataset"] == hostile
    assert rows[0]["quote"] == multiline_quote


def test_reports_contain_no_credentials(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DATACARD_LLM_API_KEY", "gsk_test_secret_value_abc123")
    record, _stub = audit(uploads_base=tmp_path)
    for name in ("upload-audit.json", "upload-audit.csv"):
        text = (tmp_path / record["id"] / name).read_text(encoding="utf-8")
        assert "gsk_test_secret_value_abc123" not in text
        assert "DATACARD_LLM_API_KEY" not in text


# --- model boundary ------------------------------------------------------------


def test_model_sees_documentation_only_never_csv_contents(tmp_path: Path) -> None:
    record, stub = audit(uploads_base=tmp_path)
    assert record["claims"]
    shown = "\n".join(message.content for message in stub.messages[0])
    assert DOC_TEXT.strip() in shown
    for forbidden in (
        "a,b,d,cls,v",
        "2020-06-01",
        "row_count_check",
        "observed_value",
        "CONFIRMED",
    ):
        assert forbidden not in shown, f"extraction request leaked {forbidden!r}"


# --- input validation ----------------------------------------------------------


def test_invalid_documentation_and_metadata_are_rejected(tmp_path: Path) -> None:
    with pytest.raises(ApiError) as excinfo:
        audit(uploads_base=tmp_path, documentation="   ")
    assert excinfo.value.status == 400

    with pytest.raises(ApiError) as excinfo:
        audit(uploads_base=tmp_path, documentation_filename="README.json")
    assert excinfo.value.status == 400
    assert "documentation" in excinfo.value.message

    with pytest.raises(ApiError) as excinfo:
        audit(uploads_base=tmp_path, dataset="bad\x01name")
    assert excinfo.value.status == 400

    with pytest.raises(ApiError) as excinfo:
        audit(uploads_base=tmp_path, csv_filename="data.txt")
    assert excinfo.value.status == 400
