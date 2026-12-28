"""Integration tests: LLM extraction -> claim validation -> checker -> verdict.

Every model response is a deterministic stub and every table is built in memory.
No network, credential or paid API call is involved.
"""

from __future__ import annotations

import json
from datetime import datetime

import pytest

from datacard_auditor._compat import UTC
from datacard_auditor.api.service import run_extraction_audit
from datacard_auditor.audit import normalise_claim_labels
from datacard_auditor.checkers import Table
from datacard_auditor.llm.types import Documentation
from datacard_auditor.schema import Approximation, Claim, ClaimType, Testability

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


def fixture_table() -> Table:
    return Table.from_dict(
        "owner/data",
        {
            "a": [1, 2, 3],
            "b": ["x", "y", "z"],
            "d": ["2020-06-01", "2020-07-01", "2020-12-31"],
            "cls": ["g1", "g1", "g2"],
            "v": [1, 2, 3],
        },
    )


class StubClient:
    """A model stand-in that records exactly what it was shown."""

    def __init__(self, responses: list[str]) -> None:
        self.responses = list(responses)
        self.calls = 0
        self.messages: list[list] = []

    def complete(self, messages: list, *, max_tokens: int = 4000) -> str:
        self.calls += 1
        self.messages.append(list(messages))
        if len(self.responses) > 1:
            return self.responses.pop(0)
        return self.responses[0]


def claim_payload(claim_type: str, quote: str, expected: str, **extra) -> dict:
    payload = {
        "quote": quote,
        "doc_location": "README.md, Fixture",
        "claim_type": claim_type,
        "testability": "testable",
        "expected_value": expected,
    }
    payload.update(extra)
    return payload


SEVEN_CLAIMS = json.dumps(
    {
        "claims": [
            claim_payload("row count", "Records: 3 rows.", "3", count_unit="rows"),
            claim_payload(
                "column presence/types",
                "Columns: a, b, d, cls, v.",
                "numeric",
                referenced_column="a",
            ),
            claim_payload("missing values", "Missing: no missing values.", "0"),
            claim_payload(
                "date range",
                "Dates: 2020-01-01 to 2020-12-31.",
                "2020-01-01 -> 2020-12-31",
                referenced_column="d",
            ),
            claim_payload(
                "class/group balance",
                "Classes: 2 groups.",
                "2 distinct",
                referenced_column="cls",
            ),
            claim_payload(
                "duplicates",
                "Duplicates: none.",
                "none",
                duplicate_expectation="none",
                referenced_column="a",
            ),
            claim_payload("value range", "Values: {1, 2, 3}.", "{1, 2, 3}", referenced_column="v"),
        ]
    }
)


def audit(
    response: str,
    *,
    documentation: Documentation | None = None,
    table: Table | None = None,
) -> tuple[dict, StubClient]:
    stub = StubClient([response])
    record = run_extraction_audit(
        documentation or Documentation(dataset="owner/data", text=DOC_TEXT),
        client=stub,
        table=table if table is not None else fixture_table(),
        now=NOW,
    )
    return record, stub


def by_type(record: dict) -> dict[str, dict]:
    return {claim["claim_type"]: claim for claim in record["claims"]}


# --- 1-7. every MVP claim type reaches its checker -----------------------------


def test_all_seven_mvp_claim_types_reach_their_checkers() -> None:
    record, _stub = audit(SEVEN_CLAIMS)
    assert record["status"] == "completed"
    claims = by_type(record)
    expected_checkers = {
        "row count": "row_count_check",
        "column presence/types": "column_schema_check",
        "missing values": "missing_values_check",
        "date range": "date_range_check",
        "class/group balance": "class_balance_check",
        "duplicates": "duplicates_check",
        "value range": "value_range_check",
    }
    assert set(claims) == set(expected_checkers)
    for claim_type, checker_id in expected_checkers.items():
        claim = claims[claim_type]
        assert claim["checker"] == checker_id, claim
        assert claim["verdict"] == "CONFIRMED", claim
    assert record["summary"] == {
        "total": 7,
        "by_verdict": {"CONFIRMED": 7},
    }


# --- 8. contradicted expectation ----------------------------------------------


def test_contradicted_expected_value_receives_contradicted() -> None:
    response = json.dumps(
        {
            "claims": [
                claim_payload("row count", "Records: 3 rows.", "99", count_unit="rows"),
            ]
        }
    )
    record, _stub = audit(response)
    claim = record["claims"][0]
    assert claim["checker"] == "row_count_check"
    assert claim["verdict"] == "CONTRADICTED"
    assert claim["observed_value"] == "3"


# --- 9. unsupported claims ----------------------------------------------------


def test_unsupported_claim_type_is_recorded_not_confirmed() -> None:
    response = json.dumps(
        {
            "claims": [
                claim_payload(
                    "provenance or attribution",
                    "Records: 3 rows.",
                    "published by someone",
                ),
            ]
        }
    )
    record, _stub = audit(response)
    assert record["claims"] == []
    assert record["extraction"]["rejected"], "the unsupported claim must be recorded"
    assert any("UnsupportedClaimTypeError" in item for item in record["extraction"]["rejected"])
    assert "CONFIRMED" not in json.dumps(record)


def test_supported_claim_without_a_target_is_not_confirmed() -> None:
    response = json.dumps(
        {
            "claims": [
                claim_payload(
                    "value range",
                    "Values: {1, 2, 3}.",
                    "{1, 2, 3}",
                    referenced_column="does_not_exist",
                )
            ]
        }
    )
    record, _stub = audit(response)
    claim = record["claims"][0]
    assert claim["checker"] == "value_range_check"
    assert claim["verdict"] == "CANNOT_VERIFY"


# --- 10-11. malformed and independent claims ----------------------------------


def test_malformed_claim_does_not_crash_the_audit() -> None:
    response = json.dumps(
        {
            "claims": [
                claim_payload("row count", "Records: 3 rows.", "3", count_unit="rows"),
                # Missing expected_value: rejected at parse time.
                {
                    "quote": "Missing: no missing values.",
                    "doc_location": "README.md, Quality",
                    "claim_type": "missing values",
                    "testability": "testable",
                },
                claim_payload("missing values", "Missing: no missing values.", "0"),
            ]
        }
    )
    record, _stub = audit(response)
    assert record["status"] == "completed"
    assert len(record["claims"]) == 2
    assert len(record["extraction"]["rejected"]) == 1
    assert [c["verdict"] for c in record["claims"]] == ["CONFIRMED", "CONFIRMED"]


def test_unparseable_response_is_a_failed_record_not_a_crash() -> None:
    record, _stub = audit("not json at all")
    assert record["status"] == "extraction_failed"
    assert record["claims"] == []
    assert record["extraction"]["failure_kind"] == "invalid_response"
    assert record["summary"] == {"total": 0, "by_verdict": {}}


def test_checker_failure_is_contained_to_its_own_claim(monkeypatch) -> None:
    from datacard_auditor import verification

    real_run = verification.run_checker
    calls = {"n": 0}

    def flaky(claim, table, policy=None):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("boom")
        return real_run(claim, table, policy)

    monkeypatch.setattr(verification, "run_checker", flaky)
    response = json.dumps(
        {
            "claims": [
                claim_payload("row count", "Records: 3 rows.", "3", count_unit="rows"),
                claim_payload("missing values", "Missing: no missing values.", "0"),
            ]
        }
    )
    record, _stub = audit(response)
    assert record["claims"][0]["verdict"] == "CANNOT_VERIFY"
    assert record["claims"][1]["verdict"] == "CONFIRMED"


def test_multiple_claims_are_verified_independently() -> None:
    response = json.dumps(
        {
            "claims": [
                claim_payload("row count", "Records: 3 rows.", "3", count_unit="rows"),
                claim_payload("row count", "Records: 3 rows.", "99", count_unit="rows"),
            ]
        }
    )
    record, _stub = audit(response)
    verdicts = [c["verdict"] for c in record["claims"]]
    assert verdicts == ["CONFIRMED", "CONTRADICTED"]
    assert record["summary"]["by_verdict"] == {"CONFIRMED": 1, "CONTRADICTED": 1}


# --- 12-14. LLM labels cannot control the verdict ------------------------------


@pytest.mark.parametrize("label", ["ambiguous", "cannot-verify"])
def test_non_testable_label_cannot_suppress_a_matching_result(label: str) -> None:
    response = json.dumps(
        {
            "claims": [
                claim_payload(
                    "row count",
                    "Records: 3 rows.",
                    "3",
                    count_unit="rows",
                    testability=label,
                )
            ]
        }
    )
    record, _stub = audit(response)
    claim = record["claims"][0]
    # The model's label is preserved for the reader...
    assert claim["testability"] == label
    # ...but it neither suppressed nor downgraded the checker.
    assert claim["verdict"] == "CONFIRMED"
    decision = next(d for d in claim["label_decisions"] if d["field"] == "testability")
    assert decision["used"] == "testable"
    assert decision["review_required"] is True


def test_ambiguous_label_cannot_override_a_contradiction() -> None:
    response = json.dumps(
        {
            "claims": [
                claim_payload(
                    "row count",
                    "Records: 3 rows.",
                    "99",
                    count_unit="rows",
                    testability="ambiguous",
                )
            ]
        }
    )
    record, _stub = audit(response)
    assert record["claims"][0]["verdict"] == "CONTRADICTED"


def test_testable_label_does_not_bypass_the_checker() -> None:
    response = json.dumps(
        {
            "claims": [
                claim_payload(
                    "row count",
                    "Records: 3 rows.",
                    "99",
                    count_unit="rows",
                    testability="testable",
                )
            ]
        }
    )
    record, _stub = audit(response)
    claim = record["claims"][0]
    assert claim["checker"] == "row_count_check"
    assert claim["verdict"] == "CONTRADICTED"


def test_uncorroborated_approximate_label_cannot_force_ambiguity() -> None:
    response = json.dumps(
        {
            "claims": [
                claim_payload(
                    "row count",
                    "Records: 3 rows.",
                    "3",
                    count_unit="rows",
                    approximation="approximate",
                )
            ]
        }
    )
    record, _stub = audit(response)
    claim = record["claims"][0]
    assert claim["verdict"] == "CONFIRMED"
    decision = next(d for d in claim["label_decisions"] if d["field"] == "approximation")
    assert decision["used"] == "exact"
    assert decision["review_required"] is True


def test_model_notes_cannot_force_approximation() -> None:
    response = json.dumps(
        {
            "claims": [
                claim_payload(
                    "row count",
                    "Records: 3 rows.",
                    "3",
                    count_unit="rows",
                    approximation="approximate",
                    notes="approx, maybe, unclear",
                )
            ]
        }
    )
    record, _stub = audit(response)
    assert record["claims"][0]["verdict"] == "CONFIRMED"


def test_unexpected_label_is_rejected_without_losing_other_claims() -> None:
    response = json.dumps(
        {
            "claims": [
                claim_payload("row count", "Records: 3 rows.", "3", count_unit="rows"),
                claim_payload(
                    "missing values",
                    "Missing: no missing values.",
                    "0",
                    testability="maybe",
                ),
            ]
        }
    )
    record, _stub = audit(response)
    assert len(record["claims"]) == 1
    assert record["claims"][0]["verdict"] == "CONFIRMED"
    assert any("unknown testability" in item for item in record["extraction"]["rejected"])


def test_model_confidence_score_is_ignored() -> None:
    response = json.dumps(
        {
            "claims": [
                claim_payload(
                    "row count",
                    "Records: 3 rows.",
                    "99",
                    count_unit="rows",
                    confidence=0.99,
                )
            ]
        }
    )
    record, _stub = audit(response)
    assert record["claims"][0]["verdict"] == "CONTRADICTED"


def direct_claim(**overrides) -> Claim:
    defaults = {
        "claim_id": "CLM-0001",
        "dataset": "owner/data",
        "claim_type": ClaimType.ROW_COUNT,
        "quote": "Records: 3 rows.",
        "doc_location": "README.md",
        "testability": Testability.TESTABLE,
        "applicable_checker": "row_count_check",
        "referenced_column": "",
        "expected_value": "3",
    }
    defaults.update(overrides)
    return Claim(**defaults)  # type: ignore[arg-type]


def test_approximation_is_normalized_from_the_claim_text() -> None:
    # A hedge the model marked exact still cannot be strictly confirmed.
    hedged = normalise_claim_labels(
        direct_claim(expected_value="~3", approximation=Approximation.EXACT)
    )
    decision = next(d for d in hedged.decisions if d.field == "approximation")
    assert decision.used == "approximate"

    # An uncorroborated "approximate" is not obeyed.
    plain = normalise_claim_labels(
        direct_claim(expected_value="3", approximation=Approximation.APPROXIMATE)
    )
    decision = next(d for d in plain.decisions if d.field == "approximation")
    assert decision.used == "exact"


def test_label_without_a_checker_is_retained_but_cannot_confirm() -> None:
    normalised = normalise_claim_labels(
        direct_claim(claim_type=ClaimType.SYNTHETIC_DATA, testability=Testability.CANNOT_VERIFY)
    )
    decision = next(d for d in normalised.decisions if d.field == "testability")
    assert decision.used == "cannot-verify"
    assert decision.review_required is False


# --- 15. the model sees documentation only ------------------------------------


def test_extraction_request_never_exposes_dataset_contents_or_checker_results() -> None:
    secret_table = Table.from_dict(
        "owner/data",
        {
            "secret_column_xyz": ["SECRET-ROW-VALUE-42", "SECRET-ROW-VALUE-43"],
        },
    )
    documentation = Documentation(
        dataset="owner/data",
        text="Records: 2 rows.",
        documentation_url="https://example.test/readme",
    )
    response = json.dumps(
        {
            "claims": [
                claim_payload("row count", "Records: 2 rows.", "2", count_unit="rows"),
            ]
        }
    )
    record, stub = audit(response, documentation=documentation, table=secret_table)

    assert record["claims"][0]["verdict"] == "CONFIRMED"
    assert stub.calls == 1
    shown = "\n".join(message.content for message in stub.messages[0])
    # Documentation is present...
    assert "Records: 2 rows." in shown
    # ...and nothing data-derived or checker-derived is.
    for forbidden in (
        "SECRET-ROW-VALUE-42",
        "secret_column_xyz",
        "row_count_check",
        "observed_value",
        "CONFIRMED",
        "CONTRADICTED",
        "int64",
    ):
        assert forbidden not in shown, f"extraction request leaked {forbidden!r}"
