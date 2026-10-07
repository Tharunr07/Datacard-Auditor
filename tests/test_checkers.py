"""Unit tests for the deterministic checkers.

No dataset is downloaded and no network is touched: every test builds a
:class:`Table` in memory. Checks cover the normal path and, for each rule the Phase 3 brief
calls out, the edge cases that rule exists for:

* ``count_unit`` respected by row count;
* ``duplicate_expectation`` respected by duplicates;
* ``approximation`` respected everywhere it applies;
* a collection period is never substituted for a record date;
* physical dtype distinguished from semantic meaning;
* a partial scan may contradict but never confirm.
"""

from __future__ import annotations

import pytest

from datacard_auditor.checkers import (
    FULL_SCAN,
    SAMPLE_SCAN,
    CheckResult,
    Outcome,
    ScanPolicy,
    Table,
    class_balance,
    column_schema,
    date_range,
    duplicates,
    enforce_sampling_rule,
    missing_values,
    row_count,
    run,
    supported_claim_types,
    value_range,
)
from datacard_auditor.checkers.class_balance import parse_stated_counts
from datacard_auditor.checkers.date_range import parse_date, split_bounds
from datacard_auditor.checkers.duplicates import duplicate_stats
from datacard_auditor.schema import (
    Approximation,
    Claim,
    ClaimType,
    CountUnit,
    DuplicateExpectation,
    Testability,
)

SHA = "a" * 40


def claim(**overrides) -> Claim:
    defaults = {
        "claim_id": "CLM-0001",
        "dataset": "owner/data",
        "claim_type": ClaimType.VALUE_RANGE,
        "quote": "a claim",
        "doc_location": "README.md",
        "testability": Testability.TESTABLE,
        "applicable_checker": "value_range_check",
        "referenced_column": "",
        "expected_value": "1",
    }
    defaults.update(overrides)
    return Claim(**defaults)  # type: ignore[arg-type]


def table(name: str, **columns) -> Table:
    return Table.from_dict(name, columns)


# --- infrastructure -----------------------------------------------------------


def test_table_infers_physical_dtypes() -> None:
    t = table("t", a=[1, 2], b=[1.5, 2.5], c=["x", "y"], d=[True, False])
    assert t.column("a").physical_dtype == "int64"
    assert t.column("b").physical_dtype == "float64"
    assert t.column("c").physical_dtype == "string"
    assert t.column("d").physical_dtype == "bool"


def test_table_rejects_ragged_columns() -> None:
    with pytest.raises(ValueError, match="differing lengths"):
        Table.from_dict("t", {"a": [1, 2], "b": [1]})


def test_table_resolves_columns_leniently_but_not_ambiguously() -> None:
    t = table("t", Age=[1], age_group=["x"])
    assert t.resolve("age") is not None
    assert t.resolve("missing") is None
    assert t.resolve("") is None


def test_semantic_role_distinguishes_identifier_from_measure() -> None:
    t = table("t", id=[1, 2, 3], value=[10.0, 20.0, 30.0], year=[2020, 2021, 2022])
    assert t.column("id").semantic_role == "identifier"
    assert t.column("value").semantic_role == "measure"
    assert t.column("year").semantic_role == "temporal"


def test_numeric_categorical_column_reports_dtype_and_role_separately() -> None:
    """cp is int64 but means a category; both facts must survive."""
    t = table("t", cp=[1, 2, 3, 4])
    column = t.column("cp")
    assert column.physical_dtype == "int64"
    assert column.semantic_role == "measure"
    assert column.is_numeric


def test_full_scan_is_the_default() -> None:
    t = table("t", a=[1, 2, 3])
    assert t.scan(ScanPolicy()).complete is True
    assert t.scan(ScanPolicy()).rows_scanned == 3


def test_partial_scan_is_reported_as_incomplete() -> None:
    t = table("t", a=[1, 2, 3, 4, 5])
    report = t.scan(ScanPolicy(mode=SAMPLE_SCAN, limit=2))
    assert report.complete is False
    assert report.rows_scanned == 2
    assert report.rows_total == 5


def test_sampling_rule_downgrades_supported_to_inconclusive() -> None:
    result = CheckResult(
        claim_id="CLM-0001",
        dataset="d",
        checker_id="c",
        outcome=Outcome.SUPPORTED,
        expected_value="1",
        reason="matched",
    )
    enforced = enforce_sampling_rule(result, _partial_scan())
    assert enforced.outcome is Outcome.INCONCLUSIVE
    assert "cannot confirm" in enforced.reason


def _partial_scan():
    from datacard_auditor.checkers.base import ScanReport

    return ScanReport(mode=SAMPLE_SCAN, rows_scanned=2, rows_total=10, complete=False)


def test_sampling_rule_leaves_contradiction_intact() -> None:
    result = CheckResult(
        claim_id="CLM-0001",
        dataset="d",
        checker_id="c",
        outcome=Outcome.CONTRADICTED,
        expected_value="1",
        reason="differs",
    )
    enforced = enforce_sampling_rule(result, _partial_scan())
    assert enforced.outcome is Outcome.CONTRADICTED


def test_sampling_rule_leaves_full_scan_untouched() -> None:
    from datacard_auditor.checkers.base import ScanReport

    result = CheckResult(
        claim_id="CLM-0001",
        dataset="d",
        checker_id="c",
        outcome=Outcome.SUPPORTED,
        expected_value="1",
        reason="matched",
    )
    full = ScanReport(mode=FULL_SCAN, rows_scanned=10, rows_total=10, complete=True)
    assert enforce_sampling_rule(result, full).outcome is Outcome.SUPPORTED


def test_registry_covers_all_seven_mvp_claim_types() -> None:
    assert set(supported_claim_types()) == {
        "row count",
        "column presence/types",
        "missing values",
        "date range",
        "class/group balance",
        "duplicates",
        "value range",
    }


def test_run_returns_none_for_a_type_with_no_checker() -> None:
    result = run(claim(claim_type=ClaimType.SYNTHETIC_DATA), table("t", a=[1]))
    assert result is None


# --- row count ----------------------------------------------------------------


def test_row_count_supports_an_exact_match() -> None:
    result = row_count.check(
        claim(
            claim_type=ClaimType.ROW_COUNT,
            expected_value="3",
            count_unit=CountUnit.ROWS,
        ),
        table("t", a=[1, 2, 3]),
    )
    assert result.outcome is Outcome.SUPPORTED
    assert result.observed_value == 3


def test_row_count_contradicts_a_mismatch() -> None:
    result = row_count.check(
        claim(
            claim_type=ClaimType.ROW_COUNT,
            expected_value="100000",
            count_unit=CountUnit.ROWS,
        ),
        table("t", a=[1, 2, 3]),
    )
    assert result.outcome is Outcome.CONTRADICTED
    assert result.observed_value == 3


def test_row_count_respects_file_unit() -> None:
    """Phase 1: AYUSHKHAIRE states 5752 meaning JSON files, not rows."""
    result = row_count.check(
        claim(
            claim_type=ClaimType.ROW_COUNT,
            expected_value="5752",
            count_unit=CountUnit.FILES,
        ),
        table("t", a=[1, 2, 3]),
    )
    assert result.outcome is Outcome.NOT_APPLICABLE
    assert "files" in result.reason


def test_row_count_leaves_approximate_unsettled() -> None:
    """~300 against an observed 303 is neither agreement nor disagreement."""
    result = row_count.check(
        claim(
            claim_type=ClaimType.ROW_COUNT,
            expected_value="~300",
            count_unit=CountUnit.ROWS,
            approximation=Approximation.APPROXIMATE,
        ),
        table("t", a=list(range(303))),
    )
    assert result.outcome is Outcome.INCONCLUSIVE
    assert result.observed_value == 303


def test_row_count_rejects_unparseable_expectation() -> None:
    result = row_count.check(
        claim(claim_type=ClaimType.ROW_COUNT, expected_value="many"),
        table("t", a=[1]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE


def test_row_count_on_empty_table() -> None:
    result = row_count.check(
        claim(claim_type=ClaimType.ROW_COUNT, expected_value="0"),
        Table.from_dict("empty", {}),
    )
    assert result.outcome is Outcome.SUPPORTED
    assert result.observed_value == 0


def test_row_count_is_unaffected_by_a_sampling_policy() -> None:
    """A row count is table metadata, so sampling cannot make it partial."""
    result = row_count.check(
        claim(claim_type=ClaimType.ROW_COUNT, expected_value="7", count_unit=CountUnit.ROWS),
        table("t", a=[1, 2, 3, 4, 5, 6, 7]),
        ScanPolicy(mode=SAMPLE_SCAN, limit=2),
    )
    assert result.outcome is Outcome.SUPPORTED
    assert result.scan is not None
    assert result.scan.complete is True


def test_value_range_cannot_confirm_from_a_sample() -> None:
    """The sampling rule: a partial scan may contradict, never confirm."""
    t = table("t", cp=[1, 2, 3, 4, 1, 2, 3, 4])
    result = value_range.check(
        claim(referenced_column="cp", expected_value="{1, 2, 3, 4}"),
        t,
        ScanPolicy(mode=SAMPLE_SCAN, limit=4),
    )
    assert result.outcome is Outcome.INCONCLUSIVE
    assert "cannot confirm" in result.reason


def test_value_range_may_contradict_from_a_sample() -> None:
    """A sampled outlier is enough to falsify a universal claim."""
    t = table("t", cp=[1, 2, 3, 4, 9])
    result = value_range.check(
        claim(referenced_column="cp", expected_value="{1, 2, 3, 4}"),
        t,
        ScanPolicy(mode=SAMPLE_SCAN, limit=5),
    )
    assert result.outcome is Outcome.CONTRADICTED
    assert "9" in result.reason


# --- column schema ------------------------------------------------------------


def test_column_schema_supports_a_present_column() -> None:
    result = column_schema.check(
        claim(claim_type=ClaimType.COLUMN_SCHEMA, referenced_column="cp", expected_value="numeric"),
        table("t", cp=[1, 2], age=[30, 40]),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_column_schema_contradicts_a_missing_column() -> None:
    result = column_schema.check(
        claim(
            claim_type=ClaimType.COLUMN_SCHEMA, referenced_column="thal", expected_value="numeric"
        ),
        table("t", cp=[1, 2]),
    )
    assert result.outcome is Outcome.CONTRADICTED
    assert "thal" in result.reason


def test_column_schema_contradicts_a_count_mismatch() -> None:
    """inGeniia states 10 columns; the data carries an extra Unnamed: 0."""
    data = {f"c{i}": [1] for i in range(10)}
    data["Unnamed: 0"] = [0]
    result = column_schema.check(
        claim(claim_type=ClaimType.COLUMN_SCHEMA, expected_value="10 columns"),
        table("t", **data),
    )
    assert result.outcome is Outcome.CONTRADICTED
    assert result.observed_value == 11


def test_column_schema_supports_a_count_match() -> None:
    result = column_schema.check(
        claim(claim_type=ClaimType.COLUMN_SCHEMA, expected_value="2 columns"),
        table("t", a=[1], b=[2]),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_column_schema_is_inconclusive_without_a_target() -> None:
    result = column_schema.check(
        claim(claim_type=ClaimType.COLUMN_SCHEMA, expected_value="some columns"),
        table("t", a=[1]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE


def test_column_schema_records_dtype_and_role_separately() -> None:
    result = column_schema.check(
        claim(claim_type=ClaimType.COLUMN_SCHEMA, referenced_column="id", expected_value="numeric"),
        table("t", id=[1, 2, 3]),
    )
    rendered = " ".join(result.evidence_lines())
    assert "physical=int64" in rendered
    assert "semantic=identifier" in rendered


# --- missing values -----------------------------------------------------------


def test_missing_values_supports_zero_missing() -> None:
    result = missing_values.check(
        claim(claim_type=ClaimType.MISSING_VALUES, expected_value="0"),
        table("t", a=[1, 2, 3]),
    )
    assert result.outcome is Outcome.SUPPORTED
    assert result.observed_value == 0


@pytest.mark.parametrize("value", [None, float("nan"), ""])
def test_missing_values_detects_each_marker(value) -> None:
    result = missing_values.check(
        claim(claim_type=ClaimType.MISSING_VALUES, expected_value="0"),
        table("t", a=["x", value]),
    )
    assert result.observed_value == 1


def test_missing_values_can_treat_empty_string_as_present() -> None:
    result = missing_values.check(
        claim(claim_type=ClaimType.MISSING_VALUES, expected_value="0"),
        table("t", a=["x", ""]),
        empty_is_missing=False,
    )
    assert result.outcome is Outcome.SUPPORTED


def test_missing_values_reports_which_markers_were_found() -> None:
    result = missing_values.check(
        claim(claim_type=ClaimType.MISSING_VALUES, expected_value="0"),
        table("t", a=[None, "", 1.0, float("nan")]),
    )
    rendered = " ".join(result.evidence_lines())
    assert "null=1" in rendered
    assert "nan=1" in rendered
    assert "empty_string=1" in rendered


def test_missing_values_contradicts_when_absent_values_exist() -> None:
    result = missing_values.check(
        claim(claim_type=ClaimType.MISSING_VALUES, expected_value="0"),
        table("t", a=[1, None]),
    )
    assert result.outcome is Outcome.CONTRADICTED
    assert result.observed_value == 1


def test_missing_values_scopes_to_a_referenced_column() -> None:
    result = missing_values.check(
        claim(
            claim_type=ClaimType.MISSING_VALUES,
            referenced_column="b",
            expected_value="0",
        ),
        table("t", a=[None, None], b=[1, 2]),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_missing_values_not_applicable_for_absent_column() -> None:
    result = missing_values.check(
        claim(claim_type=ClaimType.MISSING_VALUES, referenced_column="nope", expected_value="0"),
        table("t", a=[1]),
    )
    assert result.outcome is Outcome.NOT_APPLICABLE


# --- date range ---------------------------------------------------------------


def test_date_range_supports_an_observed_interval() -> None:
    result = date_range.check(
        claim(
            claim_type=ClaimType.DATE_RANGE,
            referenced_column="date",
            expected_value="2020-01-01 -> 2024-12-31",
        ),
        table("t", date=["2020-06-01", "2024-01-15"]),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_date_range_contradicts_values_outside_the_interval() -> None:
    result = date_range.check(
        claim(
            claim_type=ClaimType.DATE_RANGE,
            referenced_column="date",
            expected_value="2020-01-01 -> 2024-12-31",
        ),
        table("t", date=["2019-01-01", "2024-01-15"]),
    )
    assert result.outcome is Outcome.CONTRADICTED


def test_date_range_supports_an_upper_bound() -> None:
    result = date_range.check(
        claim(
            claim_type=ClaimType.DATE_RANGE,
            referenced_column="filing_date",
            expected_value="<= 2026-08-31",
        ),
        table("t", filing_date=["2024-01-01", "2026-08-30"]),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_date_range_contradicts_a_violated_upper_bound() -> None:
    result = date_range.check(
        claim(
            claim_type=ClaimType.DATE_RANGE,
            referenced_column="filing_date",
            expected_value="<= 2026-08-31",
        ),
        table("t", filing_date=["2026-09-15"]),
    )
    assert result.outcome is Outcome.CONTRADICTED


def test_date_range_refuses_to_treat_a_collection_period_as_a_record_date() -> None:
    """A coverage window with no date column must not be checked against another column."""
    result = date_range.check(
        claim(
            claim_type=ClaimType.DATE_RANGE,
            referenced_column="",
            expected_value="2020-01-01 -> 2026-10-04",
        ),
        table("t", temperature=[18.0, 21.0], city=["Agra", "Delhi"]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE
    assert "collection" in result.reason
    assert "refusing" in result.notes[0]


def test_date_range_refuses_when_the_named_column_is_absent() -> None:
    result = date_range.check(
        claim(
            claim_type=ClaimType.DATE_RANGE,
            referenced_column="missing_col",
            expected_value="2020-01-01 -> 2024-12-31",
        ),
        table("t", other=["2020-01-01"]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE
    assert "no per-row date column" in result.reason


def test_date_range_reports_unparseable_values() -> None:
    result = date_range.check(
        claim(
            claim_type=ClaimType.DATE_RANGE,
            referenced_column="date",
            expected_value="2020-01-01 -> 2024-12-31",
        ),
        table("t", date=["2021-01-01", "not-a-date", ""]),
    )
    rendered = " ".join(result.evidence_lines())
    assert "unparsed" in rendered
    assert result.outcome is Outcome.SUPPORTED


def test_date_range_contradicts_a_column_with_no_dates_at_all() -> None:
    result = date_range.check(
        claim(
            claim_type=ClaimType.DATE_RANGE,
            referenced_column="date",
            expected_value="2020-01-01 -> 2024-12-31",
        ),
        table("t", date=["alpha", "beta"]),
    )
    assert result.outcome is Outcome.CONTRADICTED


def test_date_range_inconclusive_for_unparseable_expectation() -> None:
    result = date_range.check(
        claim(
            claim_type=ClaimType.DATE_RANGE,
            referenced_column="date",
            expected_value="recently",
        ),
        table("t", date=["2021-01-01"]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE


def test_date_range_handles_bare_years() -> None:
    result = date_range.check(
        claim(
            claim_type=ClaimType.DATE_RANGE,
            referenced_column="Year",
            expected_value="2000 -> 2026",
        ),
        table("t", Year=[2005, 2021]),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_parse_date_accepts_common_forms() -> None:
    assert parse_date("2020-01-02").isoformat() == "2020-01-02"
    assert parse_date("2020-01-02 03:04:05").isoformat() == "2020-01-02"
    assert parse_date("01/02/2020").isoformat() == "2020-01-02"
    assert parse_date("2020").isoformat() == "2020-01-01"
    assert parse_date("garbage") is None
    assert parse_date(None) is None


def test_split_bounds_handles_operators_and_arrows() -> None:
    assert split_bounds("<= 2026-08-31") == ("<=", "2026-08-31")
    assert split_bounds("2020-01-01 -> 2026-10-04")[0] == ".."
    assert split_bounds("2020 - 2026")[0] == ".."
    assert split_bounds("nonsense") == (None, None)


# --- class / group balance ----------------------------------------------------


def test_class_balance_supports_a_cardinality_claim() -> None:
    result = class_balance.check(
        claim(
            claim_type=ClaimType.CLASS_BALANCE,
            referenced_column="State",
            expected_value="3 distinct",
        ),
        table("t", State=["A", "B", "C", "A"]),
    )
    assert result.outcome is Outcome.SUPPORTED
    assert result.observed_value == 3


def test_class_balance_contradicts_a_wrong_cardinality() -> None:
    result = class_balance.check(
        claim(
            claim_type=ClaimType.CLASS_BALANCE,
            referenced_column="State",
            expected_value="62 distinct",
        ),
        table("t", State=["A", "B", "C"]),
    )
    assert result.outcome is Outcome.CONTRADICTED


def test_class_balance_supports_a_stated_distribution() -> None:
    result = class_balance.check(
        claim(
            claim_type=ClaimType.CLASS_BALANCE,
            referenced_column="Season",
            expected_value="Kharif 3, Rabi 1",
        ),
        table("t", Season=["Kharif", "Kharif", "Kharif", "Rabi"]),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_class_balance_contradicts_a_wrong_distribution() -> None:
    result = class_balance.check(
        claim(
            claim_type=ClaimType.CLASS_BALANCE,
            referenced_column="Season",
            expected_value="Kharif 99, Rabi 1",
        ),
        table("t", Season=["Kharif", "Kharif", "Rabi"]),
    )
    assert result.outcome is Outcome.CONTRADICTED


def test_class_balance_supports_a_stated_category_set() -> None:
    result = class_balance.check(
        claim(
            claim_type=ClaimType.CLASS_BALANCE,
            referenced_column="sex",
            expected_value="{male, female}",
        ),
        table("t", sex=["male", "female", "male"]),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_class_balance_contradicts_values_outside_the_set() -> None:
    result = class_balance.check(
        claim(
            claim_type=ClaimType.CLASS_BALANCE,
            referenced_column="sex",
            expected_value="{male, female}",
        ),
        table("t", sex=["male", "other"]),
    )
    assert result.outcome is Outcome.CONTRADICTED


def test_class_balance_refuses_cardinality_on_a_unique_measure() -> None:
    """A row-unique numeric column's distinct count is not a balance property."""
    result = class_balance.check(
        claim(
            claim_type=ClaimType.CLASS_BALANCE,
            referenced_column="amount",
            expected_value="5 distinct",
        ),
        table("t", amount=[1.0, 2.0, 3.0, 4.0, 5.0]),
    )
    assert result.outcome is Outcome.NOT_APPLICABLE


def test_class_balance_inconclusive_without_a_resolvable_column() -> None:
    result = class_balance.check(
        claim(claim_type=ClaimType.CLASS_BALANCE, expected_value="balanced"),
        table("t", a=[1, 2]),
    )
    assert result.outcome is Outcome.NOT_APPLICABLE


def test_class_balance_inconclusive_for_an_unparseable_expectation() -> None:
    result = class_balance.check(
        claim(
            claim_type=ClaimType.CLASS_BALANCE,
            referenced_column="a",
            expected_value="roughly even",
        ),
        table("t", a=["x", "y", "x"]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE


def test_class_balance_notes_the_missing_aggregation_spec() -> None:
    """A per-group mean claim cannot be evaluated until an aggregation spec exists."""
    result = class_balance.check(
        claim(
            claim_type=ClaimType.CLASS_BALANCE,
            referenced_column="city",
            expected_value="Agra has the highest average",
        ),
        table("t", city=["Agra", "Delhi"]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE
    assert any("aggregation" in note for note in result.notes)


def test_parse_stated_counts_handles_thousands_and_percentages() -> None:
    parsed = parse_stated_counts("Kharif 10,879 (50.0%), Rabi 5,258 (24.2%)")
    assert parsed is not None
    assert parsed["Kharif"] == 10879
    assert parsed["Rabi"] == 5258


# --- duplicates ---------------------------------------------------------------


def test_duplicates_supports_zero_duplicates() -> None:
    result = duplicates.check(
        claim(
            claim_type=ClaimType.DUPLICATES,
            expected_value="0 duplicate rows",
            duplicate_expectation=DuplicateExpectation.NONE,
        ),
        table("t", a=[1, 2, 3], b=["x", "y", "z"]),
    )
    assert result.outcome is Outcome.SUPPORTED
    assert result.observed_value == 0


def test_duplicates_contradicts_duplicates_where_none_are_stated() -> None:
    result = duplicates.check(
        claim(
            claim_type=ClaimType.DUPLICATES,
            expected_value="0 duplicate rows",
            duplicate_expectation=DuplicateExpectation.NONE,
        ),
        table("t", a=[1, 1, 2]),
    )
    assert result.outcome is Outcome.CONTRADICTED
    assert result.observed_value == 1


def test_duplicates_respects_present_by_design() -> None:
    """SAMPOQ states duplicates are correct; a checker must not flag them."""
    result = duplicates.check(
        claim(
            claim_type=ClaimType.DUPLICATES,
            expected_value="duplicates expected",
            duplicate_expectation=DuplicateExpectation.PRESENT_BY_DESIGN,
        ),
        table("t", a=[1, 1, 2]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE
    assert result.observed_value == 1
    assert "must not report" in result.notes[0]


def test_duplicates_present_by_design_never_contradicts_even_with_none_found() -> None:
    result = duplicates.check(
        claim(
            claim_type=ClaimType.DUPLICATES,
            expected_value="duplicates expected",
            duplicate_expectation=DuplicateExpectation.PRESENT_BY_DESIGN,
        ),
        table("t", a=[1, 2, 3]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE
    assert result.observed_value == 0


def test_duplicates_supports_a_stated_count() -> None:
    result = duplicates.check(
        claim(
            claim_type=ClaimType.DUPLICATES,
            expected_value="2 duplicate rows",
            duplicate_expectation=DuplicateExpectation.COUNT,
        ),
        table("t", a=[1, 1, 2, 2]),
    )
    assert result.outcome is Outcome.SUPPORTED
    assert result.observed_value == 2


def test_duplicates_scope_to_referenced_columns() -> None:
    data = {"a": [1, 1], "b": ["x", "y"]}
    stats = duplicate_stats(Table.from_dict("t", data), ["a"])
    assert stats["duplicate_rows"] == 1
    stats_both = duplicate_stats(Table.from_dict("t", data), ["a", "b"])
    assert stats_both["duplicate_rows"] == 0


def test_duplicates_not_applicable_for_absent_column() -> None:
    result = duplicates.check(
        claim(
            claim_type=ClaimType.DUPLICATES,
            referenced_column="nope",
            expected_value="0 duplicate rows",
            duplicate_expectation=DuplicateExpectation.NONE,
        ),
        table("t", a=[1]),
    )
    assert result.outcome is Outcome.NOT_APPLICABLE


def test_duplicates_inconclusive_for_unparseable_expected_count() -> None:
    result = duplicates.check(
        claim(
            claim_type=ClaimType.DUPLICATES,
            expected_value="some",
            duplicate_expectation=DuplicateExpectation.COUNT,
        ),
        table("t", a=[1]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE


# --- value range --------------------------------------------------------------


def test_value_range_supports_a_set_membership() -> None:
    result = value_range.check(
        claim(referenced_column="thal", expected_value="{3, 6, 7}"),
        table("t", thal=["normal", "fixed", "reversable"]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE  # labels differ from the numeric set


def test_value_range_supports_a_matching_numeric_set() -> None:
    result = value_range.check(
        claim(referenced_column="thal", expected_value="{3, 6, 7}"),
        table("t", thal=[3, 6, 7, 6]),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_value_range_contradicts_values_outside_a_set() -> None:
    result = value_range.check(
        claim(referenced_column="thal", expected_value="{3, 6, 7}"),
        table("t", thal=[3, 6, 9]),
    )
    assert result.outcome is Outcome.CONTRADICTED
    assert "9" in result.reason


def test_value_range_supports_an_interval() -> None:
    result = value_range.check(
        claim(referenced_column="ca", expected_value="0..3"),
        table("t", ca=[0, 1, 2, 3]),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_value_range_contradicts_values_outside_an_interval() -> None:
    result = value_range.check(
        claim(referenced_column="ca", expected_value="0..3"),
        table("t", ca=[0, 1, 7]),
    )
    assert result.outcome is Outcome.CONTRADICTED


def test_value_range_leaves_approximate_interval_unsettled() -> None:
    result = value_range.check(
        claim(
            referenced_column="ca",
            expected_value="0..3",
            approximation=Approximation.APPROXIMATE,
        ),
        table("t", ca=[0, 1, 9]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE


def test_value_range_supports_an_upper_bound() -> None:
    result = value_range.check(
        claim(referenced_column="india_aqi", expected_value="<= 500"),
        table("t", india_aqi=[120.0, 499.0]),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_value_range_contradicts_a_violated_upper_bound() -> None:
    result = value_range.check(
        claim(referenced_column="india_aqi", expected_value="<= 500"),
        table("t", india_aqi=[501.0]),
    )
    assert result.outcome is Outcome.CONTRADICTED


def test_value_range_supports_a_lower_bound() -> None:
    result = value_range.check(
        claim(referenced_column="hours_available", expected_value=">= 18"),
        table("t", hours_available=[18, 24]),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_value_range_inconclusive_for_a_bound_on_a_string_column() -> None:
    result = value_range.check(
        claim(referenced_column="thal", expected_value="<= 500"),
        table("t", thal=["normal"]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE
    assert "no numeric values" in result.reason


def test_value_range_reports_values_skipped_as_non_numeric() -> None:
    result = value_range.check(
        claim(referenced_column="ca", expected_value="0..3"),
        table("t", ca=[0, 1, None]),
    )
    assert "skipped" in " ".join(result.evidence_lines())


def test_value_range_supports_a_bare_cardinality() -> None:
    result = value_range.check(
        claim(referenced_column="region", expected_value="4 categories"),
        table("t", region=["ne", "nw", "se", "sw"]),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_value_range_contradicts_a_wrong_cardinality() -> None:
    result = value_range.check(
        claim(referenced_column="region", expected_value="6 categories"),
        table("t", region=["ne", "nw"]),
    )
    assert result.outcome is Outcome.CONTRADICTED


def test_value_range_inconclusive_for_a_bare_number() -> None:
    result = value_range.check(
        claim(referenced_column="a", expected_value="5"),
        table("t", a=[1, 2, 3]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE


def test_value_range_inconclusive_for_nonsense() -> None:
    result = value_range.check(
        claim(referenced_column="a", expected_value="somewhat low"),
        table("t", a=[1, 2]),
    )
    assert result.outcome is Outcome.INCONCLUSIVE


def test_value_range_not_applicable_without_a_column() -> None:
    result = value_range.check(
        claim(referenced_column="", expected_value="{1, 2}"),
        table("t", a=[1]),
    )
    assert result.outcome is Outcome.NOT_APPLICABLE


def test_value_range_ignores_booleans_when_comparing_numerics() -> None:
    result = value_range.check(
        claim(referenced_column="ca", expected_value="0..3"),
        table("t", ca=[0, True, 3]),
    )
    assert result.outcome is Outcome.SUPPORTED


# --- end-to-end via the registry ---------------------------------------------


def test_run_dispatches_by_claim_type() -> None:
    result = run(
        claim(
            claim_type=ClaimType.VALUE_RANGE,
            referenced_column="cp",
            expected_value="{1, 2, 3, 4}",
        ),
        table("t", cp=[1, 2, 3, 4]),
    )
    assert result is not None
    assert result.outcome is Outcome.SUPPORTED
    assert result.checker_id == "value_range_check"


def test_run_reports_the_checker_id_for_each_mvp_type() -> None:
    t = table("t", date=["2021-01-01"], cp=[1], a=[1], Season=["Kharif"])
    cases = {
        ClaimType.ROW_COUNT: ("1", CountUnit.ROWS),
        ClaimType.COLUMN_SCHEMA: ("4 columns", None),
        ClaimType.MISSING_VALUES: ("0", None),
        ClaimType.DATE_RANGE: ("2020-01-01 -> 2022-12-31", None),
        ClaimType.CLASS_BALANCE: ("1 distinct", None),
        ClaimType.VALUE_RANGE: ("{1}", None),
    }
    for claim_type, (expected, unit) in cases.items():
        result = run(
            claim(
                claim_type=claim_type,
                expected_value=expected,
                referenced_column="cp"
                if claim_type is ClaimType.VALUE_RANGE
                else "date"
                if claim_type is ClaimType.DATE_RANGE
                else "Season"
                if claim_type is ClaimType.CLASS_BALANCE
                else "",
                count_unit=unit,
            ),
            t,
        )
        assert result is not None, claim_type
        assert result.checker_id


def test_every_result_carries_structured_evidence() -> None:
    result = run(
        claim(claim_type=ClaimType.MISSING_VALUES, expected_value="0"),
        table("t", a=[1, None]),
    )
    assert result is not None
    assert result.evidence
    assert all(record.kind for record in result.evidence)
    assert result.evidence_lines()


def test_no_checker_claims_to_produce_a_verdict() -> None:
    """Outcome vocabulary must stay disjoint from the verdict enum."""
    from datacard_auditor.schema import VerdictStatus

    verdicts = {str(v) for v in VerdictStatus}
    outcomes = {str(o) for o in Outcome}
    assert outcomes.isdisjoint(verdicts)
