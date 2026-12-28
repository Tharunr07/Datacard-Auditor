"""Regression tests for deterministic column data-type verification.

Every table is built in memory; no dataset is downloaded. The cases mirror the
Priority 1 requirements: an incorrect or uncertain type must never reach
``CONFIRMED``, while column-presence behaviour stays exactly as it was.
"""

from __future__ import annotations

from datetime import datetime

import pytest

from datacard_auditor._compat import UTC
from datacard_auditor.checkers import SAMPLE_SCAN, Outcome, ScanPolicy, Table, column_schema
from datacard_auditor.checkers.column_types import (
    NormalizedType,
    infer_column_type,
    parse_expected_type,
)
from datacard_auditor.schema import Claim, ClaimType, Testability, VerdictStatus
from datacard_auditor.verdict import to_verdict

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def claim(**overrides) -> Claim:
    defaults = {
        "claim_id": "CLM-0001",
        "dataset": "owner/data",
        "claim_type": ClaimType.COLUMN_SCHEMA,
        "quote": "a claim",
        "doc_location": "README.md",
        "testability": Testability.TESTABLE,
        "applicable_checker": "column_schema_check",
        "referenced_column": "",
        "expected_value": "",
    }
    defaults.update(overrides)
    return Claim(**defaults)  # type: ignore[arg-type]


def run_check(
    expected: str,
    data: dict[str, list],
    *,
    referenced: str | None = None,
    policy: ScanPolicy | None = None,
):
    """Run the checker and map its observation to a verdict."""
    table = Table.from_dict("owner/data", data)
    c = claim(
        referenced_column=referenced if referenced is not None else "; ".join(data),
        expected_value=expected,
    )
    result = column_schema.check(c, table, policy)
    return result, to_verdict(result, c, evaluated_at=NOW)


# --- expected type parsing ----------------------------------------------------


def test_explicit_type_tokens_are_normalized() -> None:
    assert parse_expected_type("numeric").kind == "numeric"
    assert parse_expected_type("Integer").kind == "integer"
    assert parse_expected_type("int64").kind == "integer"
    assert parse_expected_type("float64").kind == "decimal"
    assert parse_expected_type("String").kind == "text"
    assert parse_expected_type("date").kind == "date"


def test_qualified_and_spanish_numeric_declarations_are_parsed() -> None:
    assert parse_expected_type("numeric years").kind == "numeric"
    assert parse_expected_type("Numérico").kind == "numeric"


def test_unsupported_type_words_are_marked_not_supported() -> None:
    parsed = parse_expected_type("datetime")
    assert parsed is not None
    assert parsed.supported is False


@pytest.mark.parametrize(
    "text",
    [
        "Edad del cliente",
        "Age of the patient (years)",
        "Local date (Asia/Kolkata)",
        "10 columns with declared dtypes",
        "Maximum air temperature at 2 m (C)",
        "",
    ],
)
def test_descriptive_prose_is_not_a_type_declaration(text: str) -> None:
    assert parse_expected_type(text) is None


# --- 1-3. integer / decimal expectations ---------------------------------------


def test_integer_expected_integer_actual_confirms() -> None:
    result, verdict = run_check("integer", {"n": [1, 2, 3, -5, 0]})
    assert result.outcome is Outcome.SUPPORTED
    assert verdict.verdict is VerdictStatus.CONFIRMED


def test_integer_expected_decimal_actual_is_not_confirmed() -> None:
    result, verdict = run_check("integer", {"n": [1.5, 2.5]})
    assert result.outcome is Outcome.CONTRADICTED
    assert verdict.verdict is not VerdictStatus.CONFIRMED


def test_decimal_expected_integer_only_actual_is_not_confirmed() -> None:
    _result, verdict = run_check("decimal", {"n": [1, 2, 3]})
    assert verdict.verdict is not VerdictStatus.CONFIRMED


def test_decimal_expected_decimal_actual_confirms() -> None:
    result, verdict = run_check("decimal", {"n": [1.5, -0.25, 3.0]})
    assert result.outcome is Outcome.SUPPORTED
    assert verdict.verdict is VerdictStatus.CONFIRMED


def test_integer_and_decimal_remain_distinguishable() -> None:
    integer = infer_column_type(Table.from_dict("t", {"n": [1, 2]}).column("n"))
    decimal = infer_column_type(Table.from_dict("t", {"n": [1.5, 2.5]}).column("n"))
    assert integer.inferred is NormalizedType.INTEGER
    assert decimal.inferred is NormalizedType.DECIMAL
    assert integer.accepts("decimal") is False
    assert decimal.accepts("integer") is False


# --- 4-5. text and identifiers -------------------------------------------------


def test_text_expected_accepts_numeric_looking_text() -> None:
    result, verdict = run_check("text", {"code": ["123", "456"]})
    assert result.outcome is Outcome.SUPPORTED
    assert verdict.verdict is VerdictStatus.CONFIRMED


def test_identifier_values_with_leading_zeros_stay_text() -> None:
    column = Table.from_dict("t", {"code": ["00123", "00456"]}).column("code")
    inference = infer_column_type(column)
    assert inference.inferred is NormalizedType.TEXT
    assert inference.accepts("integer") is False

    _result, verdict = run_check("text", {"code": ["00123", "00456"]})
    assert verdict.verdict is VerdictStatus.CONFIRMED

    _result, verdict = run_check("integer", {"code": ["00123", "00456"]})
    assert verdict.verdict is not VerdictStatus.CONFIRMED


def test_leading_zero_decimal_is_text_not_decimal() -> None:
    column = Table.from_dict("t", {"x": ["01.5", "02.5"]}).column("x")
    assert infer_column_type(column).inferred is NormalizedType.TEXT


# --- 6-7. dates ---------------------------------------------------------------


def test_date_expected_consistent_iso_dates_confirms() -> None:
    result, verdict = run_check("date", {"d": ["2020-01-01", "2020-02-29", "2021-12-31"]})
    assert result.outcome is Outcome.SUPPORTED
    assert verdict.verdict is VerdictStatus.CONFIRMED


def test_date_expected_ambiguous_date_formats_is_not_confirmed() -> None:
    _result, verdict = run_check("date", {"d": ["01/02/2020", "03/04/2020"]})
    assert verdict.verdict is not VerdictStatus.CONFIRMED


def test_date_expected_inconsistent_formats_is_not_confirmed() -> None:
    _result, verdict = run_check("date", {"d": ["2020-01-01", "02/03/2020"]})
    assert verdict.verdict is not VerdictStatus.CONFIRMED


def test_invalid_iso_date_is_not_confirmed_as_date() -> None:
    _result, verdict = run_check("date", {"d": ["2020-02-30", "2020-01-01"]})
    assert verdict.verdict is not VerdictStatus.CONFIRMED


def test_numeric_values_are_never_read_as_dates() -> None:
    column = Table.from_dict("t", {"d": [20200101, 20200102]}).column("d")
    assert infer_column_type(column).inferred is NormalizedType.INTEGER
    _result, verdict = run_check("date", {"d": [20200101, 20200102]})
    assert verdict.verdict is not VerdictStatus.CONFIRMED


def test_date_strings_are_still_text_when_text_is_declared() -> None:
    """Text is the storage type; date is a lexical refinement of it."""
    result, verdict = run_check("text", {"d": ["2020-01-01", "2020-01-02"]})
    assert result.outcome is Outcome.SUPPORTED
    assert verdict.verdict is VerdictStatus.CONFIRMED


# --- 8-9. mixed and empty ------------------------------------------------------


@pytest.mark.parametrize("expected", ["integer", "decimal", "numeric"])
def test_mixed_numeric_and_text_is_not_confirmed(expected: str) -> None:
    _result, verdict = run_check(expected, {"x": ["1", "abc"]})
    assert verdict.verdict is not VerdictStatus.CONFIRMED


@pytest.mark.parametrize("expected", ["integer", "decimal", "numeric"])
def test_mixed_integer_and_decimal_is_not_confirmed_as_numeric(expected: str) -> None:
    _result, verdict = run_check(expected, {"x": ["1", "2.5"]})
    assert verdict.verdict is not VerdictStatus.CONFIRMED


@pytest.mark.parametrize("expected", ["text", "integer", "decimal", "date", "numeric"])
def test_empty_column_gets_no_type_confirmation(expected: str) -> None:
    result, verdict = run_check(expected, {"x": [None, float("nan"), "", "   "]})
    assert result.outcome is Outcome.INCONCLUSIVE
    assert verdict.verdict is VerdictStatus.CANNOT_VERIFY


def test_missing_cells_are_excluded_from_inference_but_reported() -> None:
    result, verdict = run_check("integer", {"n": [1, None, 2, float("nan")]})
    assert result.outcome is Outcome.SUPPORTED
    assert verdict.verdict is VerdictStatus.CONFIRMED
    rendered = " ".join(result.evidence_lines())
    assert "missing=2" in rendered


# --- 10. descriptive column names ---------------------------------------------


def test_descriptive_column_description_confirms_presence_but_not_type() -> None:
    result, verdict = run_check("Edad del cliente", {"Age": [30, 40]})
    # Presence is confirmed...
    assert result.outcome is Outcome.SUPPORTED
    assert verdict.verdict is VerdictStatus.CONFIRMED
    # ...but no type check was performed or claimed.
    rendered = " ".join(result.evidence_lines())
    assert "type_not_checked" in rendered
    assert "type_check" not in rendered
    assert any("column type was not checked" in note for note in result.notes)


# --- 11. genuinely wrong documented types -------------------------------------


def test_wrong_documented_type_is_never_confirmed() -> None:
    result, verdict = run_check("integer", {"x": ["alpha", "beta"]})
    assert result.outcome is Outcome.CONTRADICTED
    assert verdict.verdict is not VerdictStatus.CONFIRMED


def test_unsupported_declared_type_is_not_confirmed() -> None:
    result, verdict = run_check("datetime", {"x": ["2020-01-01 10:00:00"]})
    assert result.outcome is Outcome.INCONCLUSIVE
    assert verdict.verdict is not VerdictStatus.CONFIRMED


@pytest.mark.parametrize("expected", ["numeric years", "Numérico"])
def test_text_column_claimed_as_numeric_is_not_confirmed(expected: str) -> None:
    result, verdict = run_check(expected, {"x": ["alpha", "beta"]})
    assert result.outcome is Outcome.CONTRADICTED
    assert verdict.verdict is not VerdictStatus.CONFIRMED


def test_float_values_including_scientific_notation_are_decimal() -> None:
    column = Table.from_dict("t", {"x": [1e-05, 2.5, 0.0]}).column("x")
    inference = infer_column_type(column)
    assert inference.inferred is NormalizedType.DECIMAL
    assert inference.accepts("decimal") is True
    assert inference.accepts("integer") is False

    result, verdict = run_check("decimal", {"x": [1e-05, 2.5]})
    assert result.outcome is Outcome.SUPPORTED
    assert verdict.verdict is VerdictStatus.CONFIRMED


def test_scientific_notation_strings_are_decimal_not_integer() -> None:
    inference = infer_column_type(Table.from_dict("t", {"x": ["1e-05", "2.5"]}).column("x"))
    assert inference.inferred is NormalizedType.DECIMAL
    assert inference.accepts("integer") is False


@pytest.mark.parametrize(
    ("expected", "values"),
    [
        ("datetime", [datetime(2020, 1, 1), datetime(2020, 1, 2)]),
        ("enum", ["customer", "supplier"]),
        ("boolean", [True, False]),
    ],
)
def test_non_normalized_type_claims_are_never_confirmed(expected: str, values: list) -> None:
    result, verdict = run_check(expected, {"x": values})
    assert result.outcome is Outcome.INCONCLUSIVE
    assert verdict.verdict is not VerdictStatus.CONFIRMED


def test_explicit_but_unparsed_type_is_not_confirmed() -> None:
    result, verdict = run_check("ordinal", {"x": ["low", "medium", "high"]})
    assert result.outcome is Outcome.INCONCLUSIVE
    assert verdict.verdict is not VerdictStatus.CONFIRMED


# --- 12. existing presence behaviour ------------------------------------------


def test_column_presence_still_supports_a_present_column() -> None:
    result = column_schema.check(
        claim(referenced_column="a", expected_value="anything"),
        Table.from_dict("t", {"a": [1], "b": ["x"]}),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_column_presence_still_contradicts_a_missing_column() -> None:
    result = column_schema.check(
        claim(referenced_column="absent", expected_value="anything"),
        Table.from_dict("t", {"a": [1]}),
    )
    assert result.outcome is Outcome.CONTRADICTED
    assert "absent" in result.reason


def test_column_count_behaviour_is_unchanged() -> None:
    matching = column_schema.check(
        claim(expected_value="2 columns"),
        Table.from_dict("t", {"a": [1], "b": [2]}),
    )
    assert matching.outcome is Outcome.SUPPORTED
    mismatching = column_schema.check(
        claim(expected_value="10 columns"),
        Table.from_dict("t", {"a": [1], "b": [2]}),
    )
    assert mismatching.outcome is Outcome.CONTRADICTED


def test_count_claim_with_named_columns_still_supports_presence() -> None:
    result = column_schema.check(
        claim(referenced_column="a; b", expected_value="2 columns"),
        Table.from_dict("t", {"a": [1], "b": [2], "c": [3]}),
    )
    assert result.outcome is Outcome.SUPPORTED


# --- extra edge cases ---------------------------------------------------------


def test_numeric_family_accepts_integer_and_decimal_but_not_text() -> None:
    assert infer_column_type(Table.from_dict("t", {"x": [1, 2]}).column("x")).accepts("numeric")
    assert infer_column_type(Table.from_dict("t", {"x": [1.5, 2.5]}).column("x")).accepts("numeric")
    assert not infer_column_type(Table.from_dict("t", {"x": ["a", "b"]}).column("x")).accepts(
        "numeric"
    )


def test_numeric_family_does_not_accept_mixed_integer_and_decimal() -> None:
    inference = infer_column_type(Table.from_dict("t", {"x": ["1", "2.5"]}).column("x"))
    assert inference.accepts("numeric") is False


def test_boolean_column_is_not_confirmed_as_text() -> None:
    _result, verdict = run_check("text", {"flag": [True, False]})
    assert verdict.verdict is not VerdictStatus.CONFIRMED


def test_one_wrong_column_contradicts_a_multi_column_type_claim() -> None:
    result, verdict = run_check("integer", {"a": [1, 2], "b": [1.5, 2.5]})
    assert result.outcome is Outcome.CONTRADICTED
    assert verdict.verdict is VerdictStatus.CONTRADICTED


def test_partial_scan_cannot_confirm_a_type_match() -> None:
    result, verdict = run_check(
        "integer",
        {"n": list(range(10))},
        policy=ScanPolicy(mode=SAMPLE_SCAN, limit=3),
    )
    assert result.outcome is Outcome.INCONCLUSIVE
    assert verdict.verdict is not VerdictStatus.CONFIRMED
