"""Fresh-clone deterministic fixture audit (no HF, no LLM, no network).

Uses the small CSV/markdown fixtures under tests/fixtures and runs the real
deterministic verification/report path with a mocked extractor.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime
from pathlib import Path

from datacard_auditor._compat import UTC
from datacard_auditor.api.service import get_upload_audit, run_upload_audit, upload_report_bytes
from datacard_auditor.checkers.base import Table
from datacard_auditor.schema import Claim, ClaimType, CountUnit, Testability
from datacard_auditor.verification import verify_claim

FIXTURES = Path(__file__).resolve().parent / "fixtures"
CSV_PATH = FIXTURES / "audit_fixture.csv"
DOC_PATH = FIXTURES / "audit_fixture.md"
NOW = datetime(2026, 1, 1, tzinfo=UTC)


class StubClient:
    def __init__(self, response: str) -> None:
        self.response = response
        self.calls = 0

    def complete(self, messages: list, *, max_tokens: int = 4000) -> str:
        self.calls += 1
        return self.response


def _coerce(value: str):
    v = value.strip()
    if v == "":
        return None
    if v.lstrip("-").isdigit():
        return int(v)
    try:
        return float(v)
    except ValueError:
        return v


def _load_table() -> Table:
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    data = {name: [_coerce(row[name]) for row in rows] for name in rows[0]}
    return Table.from_dict("fixture/audit_fixture", data)


def test_deterministic_fixture_audit_runs_without_hf_or_llm(tmp_path: Path) -> None:
    table = _load_table()
    claims = [
        Claim(
            claim_id="F-001",
            dataset="fixture/audit_fixture",
            claim_type=ClaimType.ROW_COUNT,
            quote="The dataset contains 5 rows.",
            doc_location="tests/fixtures/audit_fixture.md",
            testability=Testability.TESTABLE,
            applicable_checker="row_count_check",
            referenced_column="",
            expected_value="5",
            count_unit=CountUnit.ROWS,
        ),
        Claim(
            claim_id="F-002",
            dataset="fixture/audit_fixture",
            claim_type=ClaimType.COLUMN_SCHEMA,
            quote="Columns: id, city, date, score, group.",
            doc_location="tests/fixtures/audit_fixture.md",
            testability=Testability.TESTABLE,
            applicable_checker="column_schema_check",
            referenced_column="score",
            expected_value="integer",
        ),
        Claim(
            claim_id="F-003",
            dataset="fixture/audit_fixture",
            claim_type=ClaimType.MISSING_VALUES,
            quote="There are no missing values.",
            doc_location="tests/fixtures/audit_fixture.md",
            testability=Testability.TESTABLE,
            applicable_checker="missing_values_check",
            referenced_column="score",
            expected_value="0",
        ),
        Claim(
            claim_id="F-004",
            dataset="fixture/audit_fixture",
            claim_type=ClaimType.VALUE_RANGE,
            quote="The score column ranges from 10 to 50.",
            doc_location="tests/fixtures/audit_fixture.md",
            testability=Testability.TESTABLE,
            applicable_checker="value_range_check",
            referenced_column="score",
            expected_value="10-50",
        ),
        Claim(
            claim_id="F-005",
            dataset="fixture/audit_fixture",
            claim_type=ClaimType.DATE_RANGE,
            quote="The date column ranges from 2024-01-01 to 2024-01-05.",
            doc_location="tests/fixtures/audit_fixture.md",
            testability=Testability.TESTABLE,
            applicable_checker="date_range_check",
            referenced_column="date",
            expected_value="2024-01-01 to 2024-01-05",
        ),
        Claim(
            claim_id="F-006",
            dataset="fixture/audit_fixture",
            claim_type=ClaimType.DUPLICATES,
            quote="There are no duplicate rows.",
            doc_location="tests/fixtures/audit_fixture.md",
            testability=Testability.TESTABLE,
            applicable_checker="duplicates_check",
            referenced_column="id",
            expected_value="0",
        ),
    ]

    results = [verify_claim(c, table) for c in claims]
    verdicts = [r.verdict.verdict.value for r in results]
    assert verdicts == [
        "CONFIRMED",
        "CONFIRMED",
        "CONFIRMED",
        "CONFIRMED",
        "CONFIRMED",
        "CONFIRMED",
    ]


def test_upload_workflow_fixture_produces_downloadable_reports_all_verdicts(tmp_path: Path) -> None:
    csv_text = CSV_PATH.read_text(encoding="utf-8")
    doc_text = DOC_PATH.read_text(encoding="utf-8")
    # Quotes must appear verbatim in the fixture doc. Expected values are chosen so the
    # deterministic checker produces all four verdict categories (no live LLM).
    response = json.dumps(
        {
            "claims": [
                {  # CONFIRMED
                    "quote": "The dataset contains 5 rows.",
                    "doc_location": "tests/fixtures/audit_fixture.md",
                    "claim_type": "row count",
                    "testability": "testable",
                    "expected_value": "5",
                    "count_unit": "rows",
                },
                {  # CONTRADICTED (quote matches doc; expected value is wrong)
                    "quote": "The dataset contains 5 rows.",
                    "doc_location": "tests/fixtures/audit_fixture.md",
                    "claim_type": "row count",
                    "testability": "testable",
                    "expected_value": "500",
                    "count_unit": "rows",
                },
                {  # AMBIGUOUS
                    "quote": "The score column ranges from 10 to 50.",
                    "doc_location": "tests/fixtures/audit_fixture.md",
                    "claim_type": "value range",
                    "testability": "ambiguous",
                    "expected_value": "about 10 to 50",
                    "referenced_column": "score",
                },
                {  # CANNOT_VERIFY (referenced column missing)
                    "quote": "There are no missing values.",
                    "doc_location": "tests/fixtures/audit_fixture.md",
                    "claim_type": "missing values",
                    "testability": "testable",
                    "expected_value": "0",
                    "referenced_column": "nonexistent_col",
                },
            ]
        }
    )
    record = run_upload_audit(
        dataset="audit-fixture",
        csv_text=csv_text,
        csv_filename="audit_fixture.csv",
        documentation=doc_text,
        model="mocked",
        max_attempts=1,
        client=StubClient(response),
        uploads_base=tmp_path,
        now=NOW,
    )

    assert record["status"] == "completed"
    verdicts = {c["verdict"] for c in record["claims"]}
    assert {"CONFIRMED", "CONTRADICTED", "AMBIGUOUS", "CANNOT_VERIFY"} <= verdicts

    # Reports persisted and downloadable.
    loaded = get_upload_audit(tmp_path, record["id"])
    assert loaded["id"] == record["id"]

    json_bytes, json_media, json_name = upload_report_bytes(tmp_path, record["id"], "json")
    csv_bytes, csv_media, csv_name = upload_report_bytes(tmp_path, record["id"], "csv")
    assert json_name.endswith(".json")
    assert csv_name.endswith(".csv")
    assert json_media == "application/json"
    assert "csv" in csv_media

    parsed = json.loads(json_bytes.decode("utf-8"))
    assert parsed["dataset"] == "audit-fixture"
    assert parsed["summary"]["by_verdict"]["CONFIRMED"] >= 1
    assert parsed["summary"]["by_verdict"]["CONTRADICTED"] >= 1

    rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8"))))
    assert rows
    assert {row["verdict"] for row in rows} == verdicts
    assert any(row["claim_type"] == "row count" for row in rows)
