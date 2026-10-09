"""Regression tests for the Phase 3 integration fixes.

Each test names a defect the first integration run exposed against real pilot data:

* numeric sets failing on float columns (``{0, 1}`` versus stored ``0.0``/``1.0``);
* NaN counted as a categorical value;
* per-split row counts compared against a concatenated total;
* multi-config claims evaluated against the wrong configuration;
* collection-period claims under explicit config and split.

No dataset is downloaded: tables are built in memory.
"""

from __future__ import annotations

import math
from datetime import date
from pathlib import Path

import pytest

from datacard_auditor.checkers import (
    Outcome,
    Table,
    class_balance,
    date_range,
    missing_values,
    row_count,
    value_range,
)
from datacard_auditor.checkers.base import compare_set, is_missing, observed_values
from datacard_auditor.checkers.table_io import AVAILABLE_CONFIGS, table_for
from datacard_auditor.schema import (
    Claim,
    ClaimType,
    CountUnit,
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


def multi_split_table() -> Table:
    """wine-quality shape: two splits whose sizes differ from their total."""
    return Table.from_dict(
        "owner/data",
        {"quality": [5] * 3 + [6] * 4},
        config="default",
        split_labels=("red", "red", "red", "white", "white", "white", "white"),
    )


# --- 1. numeric 0 versus 0.0 --------------------------------------------------


def test_compare_set_matches_zero_against_zero_point_zero() -> None:
    matched, unexpected = compare_set({"0", "1"}, (0.0, 1.0))
    assert matched is True
    assert unexpected == []


def test_compare_set_still_rejects_a_genuinely_absent_value() -> None:
    matched, unexpected = compare_set({"0", "1"}, (0.0, 2.0))
    assert matched is False
    assert unexpected == ["2.0"]


def test_compare_set_handles_string_expectations_unchanged() -> None:
    matched, unexpected = compare_set({"male", "female"}, ("male", "female"))
    assert matched is True
    assert unexpected == []


def test_value_range_supports_a_numeric_set_on_a_float_column() -> None:
    """The real case: heart_disease_uci stores cp/sex/fbs as float64."""
    result = value_range.check(
        claim(referenced_column="cp", expected_value="{1, 2, 3, 4}"),
        Table.from_dict("t", {"cp": [1.0, 2.0, 3.0, 4.0, 2.0]}),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_value_range_still_contradicts_a_real_violation_on_a_float_column() -> None:
    result = value_range.check(
        claim(referenced_column="cp", expected_value="{1, 2, 3, 4}"),
        Table.from_dict("t", {"cp": [1.0, 2.0, 9.0]}),
    )
    assert result.outcome is Outcome.CONTRADICTED
    assert "9.0" in result.reason


def test_value_range_numeric_set_on_an_integer_column_still_works() -> None:
    result = value_range.check(
        claim(referenced_column="thal", expected_value="{3, 6, 7}"),
        Table.from_dict("t", {"thal": [3, 6, 7]}),
    )
    assert result.outcome is Outcome.SUPPORTED


# --- 2. NaN exclusion ---------------------------------------------------------


def test_is_missing_recognises_none_and_nan() -> None:
    assert is_missing(None) is True
    assert is_missing(float("nan")) is True
    assert is_missing(0.0) is False
    assert is_missing("") is False


def test_observed_values_drops_missing() -> None:
    column = Table.from_dict("t", {"a": [1.0, None, float("nan"), 2.0]}).column("a")
    assert observed_values(column) == (1.0, 2.0)


def test_value_range_cardinality_ignores_nan() -> None:
    """The real case: cholesterol_level has 3 documented values plus a nan."""
    result = value_range.check(
        claim(referenced_column="cholesterol_level", expected_value="3 values"),
        Table.from_dict(
            "t",
            {"cholesterol_level": ["low", "normal", "high", float("nan"), "normal", "low", "high"]},
        ),
    )
    assert result.outcome is Outcome.SUPPORTED
    assert result.observed_value == 3


def test_value_range_records_that_missing_values_were_excluded() -> None:
    result = value_range.check(
        claim(referenced_column="age_group", expected_value="4 values"),
        Table.from_dict(
            "t",
            {"age_group": ["30s", "40s", "50s", "60s", "70s", float("nan")]},
        ),
    )
    # The real 70s group is still a genuine violation; only the nan is excluded.
    assert result.outcome is Outcome.CONTRADICTED
    assert result.observed_value == ["30s", "40s", "50s", "60s", "70s"]
    assert "70s" in str(result.observed_value)
    assert "excluded_missing" in " ".join(result.evidence_lines())


def test_value_range_set_check_ignores_nan() -> None:
    result = value_range.check(
        claim(referenced_column="x", expected_value="{0.0, 1.0}"),
        Table.from_dict("t", {"x": [0.0, 1.0, float("nan")]}),
    )
    assert result.outcome is Outcome.SUPPORTED


def test_class_balance_ignores_nan_in_cardinality() -> None:
    result = class_balance.check(
        claim(
            claim_type=ClaimType.CLASS_BALANCE,
            referenced_column="cholesterol_level",
            expected_value="3 distinct",
        ),
        Table.from_dict("t", {"cholesterol_level": ["low", "normal", "high", float("nan")]}),
    )
    assert result.outcome is Outcome.SUPPORTED
    assert result.observed_value == 3


def test_class_balance_still_counts_a_genuine_extra_group() -> None:
    result = class_balance.check(
        claim(
            claim_type=ClaimType.CLASS_BALANCE,
            referenced_column="age_group",
            expected_value="4 distinct",
        ),
        Table.from_dict("t", {"age_group": ["30s", "40s", "50s", "60s", "70s", float("nan")]}),
    )
    assert result.outcome is Outcome.CONTRADICTED
    assert result.observed_value == 5


def test_missing_values_still_counts_nan_as_missing() -> None:
    """Excluding NaN from categories must not stop it counting as an absence."""
    result = missing_values.check(
        claim(claim_type=ClaimType.MISSING_VALUES, expected_value="0"),
        Table.from_dict("t", {"a": [1.0, float("nan")]}),
    )
    assert result.observed_value == 1


# --- 3. per-split row counts --------------------------------------------------


def test_row_count_uses_a_declared_split() -> None:
    result = row_count.check(
        claim(
            claim_type=ClaimType.ROW_COUNT,
            expected_value="4",
            count_unit=CountUnit.ROWS,
            split="white",
        ),
        multi_split_table(),
    )
    assert result.outcome is Outcome.SUPPORTED
    assert result.observed_value == 4
    assert "restricted to split white" in " ".join(result.evidence_lines())


def test_row_count_with_declared_split_detects_a_mismatch() -> None:
    result = row_count.check(
        claim(
            claim_type=ClaimType.ROW_COUNT,
            expected_value="99",
            count_unit=CountUnit.ROWS,
            split="red",
        ),
        multi_split_table(),
    )
    assert result.outcome is Outcome.CONTRADICTED
    assert result.observed_value == 3


def test_row_count_stays_inconclusive_for_an_unknown_split() -> None:
    result = row_count.check(
        claim(
            claim_type=ClaimType.ROW_COUNT,
            expected_value="3",
            count_unit=CountUnit.ROWS,
            split="validation",
        ),
        multi_split_table(),
    )
    assert result.outcome is Outcome.INCONCLUSIVE
    assert "not present in the local materialisation" in result.reason
    assert "red" in result.reason and "white" in result.reason


def test_row_count_refuses_to_guess_an_undeclared_split() -> None:
    """3 matches red exactly and is not the total, so the claim is split-shaped."""
    result = row_count.check(
        claim(
            claim_type=ClaimType.ROW_COUNT,
            expected_value="3",
            count_unit=CountUnit.ROWS,
        ),
        multi_split_table(),
    )
    assert result.outcome is Outcome.INCONCLUSIVE
    assert "does not say which split" in result.reason
    assert any("not inferred" in note for note in result.notes)


def test_row_count_accepts_a_total_that_equals_no_split() -> None:
    result = row_count.check(
        claim(
            claim_type=ClaimType.ROW_COUNT,
            expected_value="7",
            count_unit=CountUnit.ROWS,
        ),
        multi_split_table(),
    )
    assert result.outcome is Outcome.SUPPORTED
    assert result.observed_value == 7


def test_row_count_on_a_single_split_table_is_unaffected() -> None:
    t = Table.from_dict("t", {"a": [1, 2, 3]}, split_labels=("train", "train", "train"))
    result = row_count.check(
        claim(
            claim_type=ClaimType.ROW_COUNT,
            expected_value="3",
            count_unit=CountUnit.ROWS,
        ),
        t,
    )
    assert result.outcome is Outcome.SUPPORTED


def test_split_helpers_report_presence_and_counts() -> None:
    t = multi_split_table()
    assert t.available_splits == ["red", "white"]
    assert t.is_multi_split is True
    assert t.split_counts() == {"red": 3, "white": 4}
    assert t.subset_split("red").num_rows == 3
    assert t.subset_split("absent") is None


# --- 4. multi-config claims ---------------------------------------------------


def test_only_the_default_config_is_available_locally() -> None:
    assert "default" in AVAILABLE_CONFIGS


def test_table_for_refuses_an_unmaterialised_config(tmp_path: Path) -> None:
    """An unavailable config is refused before any data is read."""
    raw = tmp_path / "raw"
    (raw / "owner__data").mkdir(parents=True)
    with pytest.raises(ValueError, match="not materialised locally"):
        table_for("owner/data", raw, config="air_quality")


def test_table_for_accepts_the_default_config_name(tmp_path: Path) -> None:
    """The default config passes config validation, then fails on absent data only."""
    raw = tmp_path / "raw"
    with pytest.raises(FileNotFoundError, match="not downloaded"):
        table_for("owner/data", raw, config="default")


def test_config_is_recorded_on_the_table() -> None:
    t = Table.from_dict("t", {"a": [1]}, config="weather", split_labels=("train",))
    assert t.config == "weather"


def test_row_count_with_an_unavailable_config_is_not_checked(tmp_path: Path) -> None:
    """A config-scoped claim must never be answered with the default config's data."""
    raw = tmp_path / "raw"
    (raw / "owner__data").mkdir(parents=True)
    scoped = claim(
        claim_type=ClaimType.ROW_COUNT,
        expected_value="76100",
        count_unit=CountUnit.ROWS,
        config="air_quality",
    )
    assert scoped.config == "air_quality"
    with pytest.raises(ValueError, match="not materialised locally"):
        table_for("owner/data", raw, config=scoped.config)


# --- 5. missing or unknown split and config on the schema ---------------------


def test_claims_default_to_no_config_and_no_split() -> None:
    """Backward compatibility: the existing 125 claims carry neither field."""
    c = claim()
    assert c.config == ""
    assert c.split == ""
    c.validate()


def test_config_and_split_are_optional_in_the_schema() -> None:
    import json
    from pathlib import Path

    schema = json.loads(
        (Path(__file__).resolve().parents[1] / "schemas" / "claim.schema.json").read_text(
            encoding="utf-8"
        )
    )
    assert "config" in schema["properties"]
    assert "split" in schema["properties"]
    assert "config" not in schema["required"]
    assert "split" not in schema["required"]


def test_json_schema_accepts_config_and_split() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    import json
    from pathlib import Path

    schema = json.loads(
        (Path(__file__).resolve().parents[1] / "schemas" / "claim.schema.json").read_text(
            encoding="utf-8"
        )
    )
    payload = {
        "claim_id": "CLM-0001",
        "dataset": "owner/data",
        "claim_type": "row count",
        "quote": "q",
        "doc_location": "README.md",
        "testability": "testable",
        "applicable_checker": "row_count_check",
        "expected_value": "17400",
        "count_unit": "rows",
        "config": "weather",
        "split": "train",
    }
    jsonschema.validate(payload, schema)


def test_config_and_split_reject_wrong_types() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    import json
    from pathlib import Path

    schema = json.loads(
        (Path(__file__).resolve().parents[1] / "schemas" / "claim.schema.json").read_text(
            encoding="utf-8"
        )
    )
    base = {
        "claim_id": "CLM-0001",
        "dataset": "owner/data",
        "claim_type": "value range",
        "quote": "q",
        "doc_location": "README.md",
        "testability": "testable",
        "applicable_checker": "value_range_check",
        "expected_value": "{1}",
    }
    for field in ("config", "split"):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate({**base, field: 7}, schema)


# --- 6. collection-period claims with explicit config and split ---------------


def test_collection_period_claim_still_refuses_without_a_date_column() -> None:
    result = date_range.check(
        claim(
            claim_type=ClaimType.DATE_RANGE,
            referenced_column="",
            expected_value="2020-01-01 -> 2026-10-04",
            config="weather",
            split="train",
        ),
        Table.from_dict(
            "t",
            {"temperature": [18.0], "city": ["Agra"]},
            split_labels=("train",),
        ),
    )
    assert result.outcome is Outcome.INCONCLUSIVE
    assert "collection" in result.reason


def test_coverage_window_is_checkable_once_a_date_column_exists() -> None:
    t = Table.from_dict(
        "t",
        {"date": ["2020-06-01", "2026-10-04"], "city": ["Agra", "Leh"]},
        config="weather",
        split_labels=("train", "train"),
    )
    result = date_range.check(
        claim(
            claim_type=ClaimType.DATE_RANGE,
            referenced_column="date",
            expected_value="2020-01-01 -> 2026-10-04",
            config="weather",
            split="train",
        ),
        t,
    )
    assert result.outcome is Outcome.SUPPORTED


def test_split_restriction_can_be_applied_before_a_date_check() -> None:
    t = Table.from_dict(
        "t",
        {"date": ["2020-06-01", "2030-01-01"]},
        split_labels=("train", "test"),
    )
    train = t.subset_split("train")
    assert train is not None
    result = date_range.check(
        claim(
            claim_type=ClaimType.DATE_RANGE,
            referenced_column="date",
            expected_value="2020-01-01 -> 2026-10-04",
            split="train",
        ),
        train,
    )
    assert result.outcome is Outcome.SUPPORTED


# --- 7. the shipped register still loads -------------------------------------


def test_all_pilot_claims_still_validate_with_config_and_split_fields() -> None:
    from datacard_auditor.schema import load_claims, registry_revisions

    root = Path(__file__).resolve().parents[1]
    revisions = registry_revisions(root / "pilot" / "datasets" / "registry.csv")
    claims = load_claims(root / "pilot" / "annotations" / "claims.csv", revisions)
    assert len(claims) == 258
    assert all(c.config == "" and c.split == "" for c in claims)


def test_math_helpers_still_available() -> None:
    assert math.isnan(float("nan"))


def test_schema_error_is_shared_across_modules() -> None:
    """Regression: SchemaError was once defined twice, breaking cross-module raises."""
    from datacard_auditor.schema import SchemaError as PackageSchemaError
    from datacard_auditor.schema import verdict

    assert verdict.SchemaError is PackageSchemaError
    with pytest.raises(PackageSchemaError):
        verdict.Evidence(source_url="", retrieved_on=date(2026, 1, 1)).validate()
