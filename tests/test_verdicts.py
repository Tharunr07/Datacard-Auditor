"""Tests for the verdict mapping layer.

Covers every mapping rule individually, the real reason strings the Phase 3 integration run
produced, and the end-to-end path from a schema claim through a deterministic checker to a
validated verdict.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest

from datacard_auditor._compat import UTC
from datacard_auditor.checkers import (
    FULL_SCAN,
    SAMPLE_SCAN,
    CheckResult,
    Outcome,
    ScanPolicy,
    ScanReport,
    Table,
    run,
)
from datacard_auditor.checkers import duplicates as duplicates_checker
from datacard_auditor.checkers import row_count as row_count_checker
from datacard_auditor.checkers import value_range as value_range_checker
from datacard_auditor.schema import (
    Approximation,
    Claim,
    ClaimType,
    CountUnit,
    DuplicateExpectation,
    SchemaError,
    Testability,
    VerdictStatus,
    load_claims,
    registry_revisions,
)
from datacard_auditor.verdict import MappingRule, decide, to_verdict, verdicts_for

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLD_CSV = PROJECT_ROOT / "pilot" / "annotations" / "claims.csv"

NOW = datetime(2026, 10, 6, 12, 0, tzinfo=UTC)
FULL = ScanReport(mode=FULL_SCAN, rows_scanned=10, rows_total=10, complete=True)
PARTIAL = ScanReport(mode=SAMPLE_SCAN, rows_scanned=3, rows_total=10, complete=False)


def claim(**overrides) -> Claim:
    defaults = {
        "claim_id": "CLM-0001",
        "dataset": "owner/data",
        "claim_type": ClaimType.ROW_COUNT,
        "quote": "**Total Records** | 21,750",
        "doc_location": "README.md",
        "testability": Testability.TESTABLE,
        "applicable_checker": "row_count_check",
        "referenced_column": "",
        "expected_value": "21,750",
        "count_unit": CountUnit.ROWS,
        "dataset_revision": "a" * 40,
        "documentation_revision": "a" * 40,
    }
    defaults.update(overrides)
    built = Claim(**defaults)
    built.validate()
    return built


def result(**overrides) -> CheckResult:
    defaults = {
        "claim_id": "CLM-0001",
        "dataset": "owner/data",
        "checker_id": "row_count_check",
        "outcome": Outcome.SUPPORTED,
        "expected_value": "21,750",
        "reason": "row count matches: 21750",
        "observed_value": 21750,
        "evidence": (),
        "scan": FULL,
    }
    defaults.update(overrides)
    return CheckResult(**defaults)  # type: ignore[arg-type]


def evidence_for(**overrides):
    base = {"kind": "row_count", "detail": "rows in owner/data", "observed": 21750}
    base.update(overrides)
    from datacard_auditor.checkers.base import EvidenceRecord

    return (EvidenceRecord(**base),)  # type: ignore[arg-type]


# --- SUPPORTED -> CONFIRMED ---------------------------------------------------


def test_supported_exact_full_scan_confirms() -> None:
    decision = decide(result(), claim())
    assert decision.verdict is VerdictStatus.CONFIRMED
    assert decision.rule is MappingRule.SUPPORTED_EXACT_FULL_SCAN


def test_supported_on_incomplete_scan_cannot_confirm() -> None:
    decision = decide(result(scan=PARTIAL), claim())
    assert decision.verdict is VerdictStatus.CANNOT_VERIFY
    assert decision.rule is MappingRule.SUPPORTED_SCAN_INCOMPLETE


def test_supported_without_a_scan_record_cannot_confirm() -> None:
    decision = decide(result(scan=None), claim())
    assert decision.verdict is VerdictStatus.CANNOT_VERIFY


def test_supported_on_approximate_claim_is_ambiguous() -> None:
    approximate = claim(approximation=Approximation.APPROXIMATE, expected_value="~300")
    decision = decide(result(expected_value="~300"), approximate)
    assert decision.verdict is VerdictStatus.AMBIGUOUS
    assert decision.rule is MappingRule.SUPPORTED_APPROXIMATE


def test_supported_on_ambiguous_claim_is_ambiguous() -> None:
    ambiguous = claim(testability=Testability.AMBIGUOUS)
    decision = decide(result(), ambiguous)
    assert decision.verdict is VerdictStatus.AMBIGUOUS
    assert decision.rule is MappingRule.SUPPORTED_CLAIM_AMBIGUOUS


def test_supported_on_unverifiable_claim_cannot_verify() -> None:
    unverifiable = claim(testability=Testability.CANNOT_VERIFY)
    decision = decide(result(), unverifiable)
    assert decision.verdict is VerdictStatus.CANNOT_VERIFY
    assert decision.rule is MappingRule.SUPPORTED_CLAIM_UNVERIFIABLE


# --- CONTRADICTED -> CONTRADICTED --------------------------------------------


def test_contradicted_exact_claim_stays_contradicted() -> None:
    decision = decide(result(outcome=Outcome.CONTRADICTED, reason="row count differs"), claim())
    assert decision.verdict is VerdictStatus.CONTRADICTED
    assert decision.rule is MappingRule.CONTRADICTED_EXACT


def test_contradicted_on_approximate_claim_is_ambiguous() -> None:
    approximate = claim(approximation=Approximation.APPROXIMATE, expected_value="~300")
    decision = decide(
        result(
            outcome=Outcome.CONTRADICTED,
            reason="row count differs",
            expected_value="~300",
        ),
        approximate,
    )
    assert decision.verdict is VerdictStatus.AMBIGUOUS
    assert decision.rule is MappingRule.CONTRADICTED_APPROXIMATE


def test_split_uncertainty_cannot_become_a_contradiction() -> None:
    """A claim that may be about one split must not be reported as contradicted."""
    split_claim = claim(split="train", count_unit=CountUnit.ROWS)
    decision = decide(
        result(
            outcome=Outcome.CONTRADICTED,
            reason=(
                "stated 1599 matches split(s) ['red'] but not the total 6497; "
                "the claim does not say which split it means"
            ),
        ),
        split_claim,
    )
    assert decision.verdict is not VerdictStatus.CONTRADICTED
    assert decision.verdict is VerdictStatus.AMBIGUOUS


def test_config_uncertainty_cannot_become_a_contradiction() -> None:
    config_claim = claim(config="air_quality")
    for reason in (
        "config 'air_quality' is not materialised locally",
        "split 'validation' is not present in the local materialisation",
    ):
        decision = decide(result(outcome=Outcome.CONTRADICTED, reason=reason), config_claim)
        assert decision.verdict is VerdictStatus.AMBIGUOUS, reason
        assert decision.rule is MappingRule.CONTRADICTED_SCOPE_AMBIGUOUS


def test_contradicted_on_unverifiable_claim_cannot_verify() -> None:
    unverifiable = claim(testability=Testability.CANNOT_VERIFY)
    decision = decide(result(outcome=Outcome.CONTRADICTED, reason="differs"), unverifiable)
    assert decision.verdict is VerdictStatus.CANNOT_VERIFY
    assert decision.rule is MappingRule.CONTRADICTED_CLAIM_UNVERIFIABLE


# --- INCONCLUSIVE classified by reason ---------------------------------------


@pytest.mark.parametrize(
    ("reason", "expected"),
    [
        (
            "expected value is a bare number with no operator, set, or interval",
            VerdictStatus.AMBIGUOUS,
        ),
        ("expected value is not a parseable count of missing values", VerdictStatus.AMBIGUOUS),
        ("expected value is not a parseable date interval or bound", VerdictStatus.AMBIGUOUS),
        ("claim states neither a set, a distribution, nor a cardinality", VerdictStatus.AMBIGUOUS),
        ("expected value is not a set, interval, bound, or cardinality", VerdictStatus.AMBIGUOUS),
        ("claim is approximate (~300); no tolerance stated", VerdictStatus.AMBIGUOUS),
        (
            "stated 1599 matches split(s) ['red'] but not the total 6497; "
            "the claim does not say which split it means",
            VerdictStatus.AMBIGUOUS,
        ),
        (
            "duplicates are declared present by design; the data cannot establish intent",
            VerdictStatus.CANNOT_VERIFY,
        ),
        (
            "no per-row date column identified; a collection period must not be checked "
            "against min/max of an unrelated column",
            VerdictStatus.CANNOT_VERIFY,
        ),
        ("ca holds no numeric values; an interval cannot apply", VerdictStatus.CANNOT_VERIFY),
        ("expectation is numeric but thal holds non-numeric values", VerdictStatus.CANNOT_VERIFY),
        ("no category column identified for a balance claim", VerdictStatus.CANNOT_VERIFY),
        ("no column identified for a value range claim", VerdictStatus.CANNOT_VERIFY),
        ("referenced columns absent: ['india_aqi']", VerdictStatus.CANNOT_VERIFY),
        (
            "claim type provenance or attribution has no deterministic checker in this phase",
            VerdictStatus.CANNOT_VERIFY,
        ),
        ("dataset was not downloaded, so it cannot be examined", VerdictStatus.CANNOT_VERIFY),
        ("something nobody has ever written before", VerdictStatus.CANNOT_VERIFY),
    ],
)
def test_inconclusive_is_classified_by_reason(reason: str, expected: VerdictStatus) -> None:
    decision = decide(result(outcome=Outcome.INCONCLUSIVE, reason=reason), claim())
    assert decision.verdict is expected


def test_inconclusive_default_is_cannot_verify() -> None:
    decision = decide(result(outcome=Outcome.INCONCLUSIVE, reason="mystery"), claim())
    assert decision.rule is MappingRule.INCONCLUSIVE_DEFAULT_UNCLASSIFIED
    assert decision.verdict is VerdictStatus.CANNOT_VERIFY


def test_inconclusive_ambiguity_and_insufficiency_use_distinct_rules() -> None:
    ambiguous = decide(
        result(outcome=Outcome.INCONCLUSIVE, reason="expected value is a bare number"),
        claim(),
    )
    insufficient = decide(
        result(outcome=Outcome.INCONCLUSIVE, reason="no column identified"), claim()
    )
    assert ambiguous.rule is MappingRule.INCONCLUSIVE_AMBIGUOUS_INTERPRETATION
    assert insufficient.rule is MappingRule.INCONCLUSIVE_INSUFFICIENT_EVIDENCE


# --- NOT_APPLICABLE and no_checker -------------------------------------------


def test_not_applicable_maps_to_cannot_verify() -> None:
    decision = decide(
        result(outcome=Outcome.NOT_APPLICABLE, reason="no column identified"), claim()
    )
    assert decision.verdict is VerdictStatus.CANNOT_VERIFY
    assert decision.rule is MappingRule.NOT_APPLICABLE_NO_TARGET


@pytest.mark.parametrize(
    "category", ["no_checker", "dataset_not_downloaded", "checker_error", "table_load_error"]
)
def test_non_outcome_categories_map_to_cannot_verify(category: str) -> None:
    decision = decide(result(outcome=category, reason="no evaluation was possible"), claim())
    assert decision.verdict is VerdictStatus.CANNOT_VERIFY
    assert decision.rule is MappingRule.NO_CHECKER_AVAILABLE


def test_unrecognised_outcome_defaults_to_cannot_verify() -> None:
    decision = decide(result(outcome="something_new", reason="?"), claim())
    assert decision.verdict is VerdictStatus.CANNOT_VERIFY
    assert decision.rule is MappingRule.NOT_EVALUATED


# --- verdict construction ----------------------------------------------------


def test_to_verdict_is_schema_valid_and_preserves_evidence() -> None:
    verdict = to_verdict(result(evidence=evidence_for()), claim(), evaluated_at=NOW)
    verdict.validate()
    assert verdict.verdict is VerdictStatus.CONFIRMED
    assert verdict.evidence
    assert "rows in owner/data" in verdict.evidence[0].quote
    assert verdict.observed_value == "21750"
    assert verdict.rule_version


def test_to_verdict_records_the_mapping_rule_in_the_reason() -> None:
    verdict = to_verdict(result(evidence=evidence_for()), claim(), evaluated_at=NOW)
    assert str(MappingRule.SUPPORTED_EXACT_FULL_SCAN) in verdict.reason


def test_to_verdict_records_scan_scope_when_partial() -> None:
    verdict = to_verdict(
        result(outcome=Outcome.INCONCLUSIVE, reason="approximate", scan=PARTIAL),
        claim(),
        evaluated_at=NOW,
    )
    assert "3/10 rows" in verdict.reason


def test_to_verdict_carries_checker_notes() -> None:
    verdict = to_verdict(
        result(evidence=evidence_for(), notes=("duplicate rows permitted",)),
        claim(),
        evaluated_at=NOW,
    )
    assert "duplicate rows permitted" in verdict.reason


def test_to_verdict_pins_the_dataset_revision() -> None:
    verdict = to_verdict(result(evidence=evidence_for()), claim(), evaluated_at=NOW)
    assert verdict.dataset_revision == "a" * 40


def test_confirmed_verdict_requires_evidence_and_implements_the_checker() -> None:
    verdict = to_verdict(result(evidence=evidence_for()), claim(), evaluated_at=NOW)
    assert verdict.verdict is VerdictStatus.CONFIRMED
    assert verdict.checker.implemented is True
    assert verdict.observed_value is not None


def test_verdicts_for_rejects_an_unknown_claim() -> None:
    with pytest.raises(SchemaError, match="no claim found"):
        verdicts_for([result()], {}, evaluated_at=NOW)


def test_verdicts_for_maps_a_batch() -> None:
    c = claim()
    verdicts = verdicts_for(
        [
            result(evidence=evidence_for()),
            result(outcome=Outcome.CONTRADICTED, reason="differs", evidence=evidence_for()),
        ],
        {c.claim_id: c},
        evaluated_at=NOW,
    )
    assert [v.verdict for v in verdicts] == [
        VerdictStatus.CONFIRMED,
        VerdictStatus.CONTRADICTED,
    ]


# --- end-to-end: claim -> checker -> verdict ---------------------------------


def test_end_to_end_row_count_confirms() -> None:
    c = claim(
        claim_type=ClaimType.ROW_COUNT,
        expected_value="3",
        count_unit=CountUnit.ROWS,
    )
    table = Table.from_dict("owner/data", {"a": [1, 2, 3]})
    checker_result = run(c, table, ScanPolicy())
    assert checker_result is not None
    assert checker_result.outcome is Outcome.SUPPORTED
    verdict = to_verdict(checker_result, c, evaluated_at=NOW)
    assert verdict.verdict is VerdictStatus.CONFIRMED
    verdict.validate()


def test_end_to_end_row_count_contradicts() -> None:
    c = claim(
        claim_type=ClaimType.ROW_COUNT,
        expected_value="999",
        count_unit=CountUnit.ROWS,
    )
    checker_result = run(c, Table.from_dict("owner/data", {"a": [1, 2, 3]}), ScanPolicy())
    assert checker_result is not None
    verdict = to_verdict(checker_result, c, evaluated_at=NOW)
    assert verdict.verdict is VerdictStatus.CONTRADICTED


def test_end_to_end_file_unit_is_cannot_verify() -> None:
    c = claim(
        claim_type=ClaimType.ROW_COUNT,
        expected_value="5752",
        count_unit=CountUnit.FILES,
    )
    checker_result = run(c, Table.from_dict("owner/data", {"a": [1]}), ScanPolicy())
    assert checker_result is not None
    assert checker_result.outcome is Outcome.NOT_APPLICABLE
    verdict = to_verdict(checker_result, c, evaluated_at=NOW)
    assert verdict.verdict is VerdictStatus.CANNOT_VERIFY


def test_end_to_end_duplicates_present_by_design_is_ambiguous() -> None:
    c = claim(
        claim_type=ClaimType.DUPLICATES,
        expected_value="duplicates expected",
        duplicate_expectation=DuplicateExpectation.PRESENT_BY_DESIGN,
        applicable_checker="duplicates_check",
    )
    table = Table.from_dict("owner/data", {"a": [1, 1, 2]})
    checker_result = duplicates_checker.check(c, table)
    assert checker_result.outcome is Outcome.INCONCLUSIVE
    verdict = to_verdict(checker_result, c, evaluated_at=NOW)
    assert verdict.verdict is VerdictStatus.CANNOT_VERIFY


def test_end_to_end_collection_period_is_cannot_verify() -> None:
    from datacard_auditor.checkers import date_range as date_range_checker

    c = claim(
        claim_type=ClaimType.DATE_RANGE,
        referenced_column="",
        expected_value="2020-01-01 -> 2026-10-04",
        applicable_checker="date_range_check",
    )
    table = Table.from_dict("owner/data", {"temperature": [18.0], "city": ["Agra"]})
    checker_result = date_range_checker.check(c, table)
    assert checker_result.outcome is Outcome.INCONCLUSIVE
    verdict = to_verdict(checker_result, c, evaluated_at=NOW)
    assert verdict.verdict is VerdictStatus.CANNOT_VERIFY


def test_end_to_end_approximate_row_count_is_ambiguous() -> None:
    c = claim(
        claim_type=ClaimType.ROW_COUNT,
        expected_value="~300",
        count_unit=CountUnit.ROWS,
        approximation=Approximation.APPROXIMATE,
        testability=Testability.AMBIGUOUS,
    )
    table = Table.from_dict("owner/data", {"a": list(range(303))})
    checker_result = run(c, table, ScanPolicy())
    assert checker_result is not None
    verdict = to_verdict(checker_result, c, evaluated_at=NOW)
    assert verdict.verdict is VerdictStatus.AMBIGUOUS


def test_end_to_end_per_split_ambiguity_is_never_a_contradiction() -> None:
    c = claim(
        claim_type=ClaimType.ROW_COUNT,
        expected_value="3",
        count_unit=CountUnit.ROWS,
    )
    table = Table.from_dict(
        "owner/data",
        {"quality": [5, 5, 5, 6, 6, 6, 6]},
        split_labels=("red", "red", "red", "white", "white", "white", "white"),
    )
    checker_result = row_count_checker.check(c, table)
    assert checker_result.outcome is Outcome.INCONCLUSIVE
    verdict = to_verdict(checker_result, c, evaluated_at=NOW)
    assert verdict.verdict is VerdictStatus.AMBIGUOUS
    assert verdict.verdict is not VerdictStatus.CONTRADICTED


def test_end_to_end_unknown_split_is_cannot_verify() -> None:
    c = claim(
        claim_type=ClaimType.ROW_COUNT,
        expected_value="3",
        count_unit=CountUnit.ROWS,
        split="validation",
    )
    table = Table.from_dict(
        "owner/data", {"a": [1, 2, 3]}, split_labels=("train", "train", "train")
    )
    checker_result = row_count_checker.check(c, table)
    verdict = to_verdict(checker_result, c, evaluated_at=NOW)
    assert verdict.verdict is VerdictStatus.CANNOT_VERIFY


def test_end_to_end_dtype_mismatch_is_cannot_verify() -> None:
    c = claim(
        claim_type=ClaimType.VALUE_RANGE,
        referenced_column="thal",
        expected_value="{3, 6, 7}",
        applicable_checker="value_range_check",
    )
    table = Table.from_dict("owner/data", {"thal": ["normal", "fixed"]})
    checker_result = value_range_checker.check(c, table)
    verdict = to_verdict(checker_result, c, evaluated_at=NOW)
    assert verdict.verdict is VerdictStatus.CANNOT_VERIFY


def test_end_to_end_float_column_numeric_set_confirms() -> None:
    """The Phase 3 fix, seen through the verdict layer."""
    c = claim(
        claim_type=ClaimType.VALUE_RANGE,
        referenced_column="cp",
        expected_value="{1, 2, 3, 4}",
        applicable_checker="value_range_check",
    )
    table = Table.from_dict("owner/data", {"cp": [1.0, 2.0, 3.0, 4.0]})
    checker_result = value_range_checker.check(c, table)
    assert checker_result.outcome is Outcome.SUPPORTED
    verdict = to_verdict(checker_result, c, evaluated_at=NOW)
    assert verdict.verdict is VerdictStatus.CONFIRMED


# --- invariants across the gold register -------------------------------------


def test_mapping_never_asserts_truth_for_unverifiable_claims() -> None:
    """Every claim the pilot marked unverifiable must not become CONFIRMED or CONTRADICTED."""
    revisions = registry_revisions(PROJECT_ROOT / "pilot" / "datasets" / "registry.csv")
    gold = load_claims(GOLD_CSV, revisions)
    unverifiable = [c for c in gold if c.testability is Testability.CANNOT_VERIFY]
    assert unverifiable, "the pilot should contain unverifiable claims"

    for c in unverifiable:
        for outcome in Outcome:
            decision = decide(
                result(outcome=outcome, reason="synthetic reason", observed_value=None),
                c,
            )
            assert decision.verdict not in {
                VerdictStatus.CONFIRMED,
                VerdictStatus.CONTRADICTED,
            }, f"{c.claim_id} escalated to {decision.verdict}"


def test_mapping_never_confirms_approximate_claims() -> None:
    revisions = registry_revisions(PROJECT_ROOT / "pilot" / "datasets" / "registry.csv")
    gold = load_claims(GOLD_CSV, revisions)
    approximate = [c for c in gold if c.approximation is Approximation.APPROXIMATE]
    assert approximate, "the pilot should contain approximate claims"

    for c in approximate:
        for outcome in (Outcome.SUPPORTED, Outcome.CONTRADICTED):
            decision = decide(result(outcome=outcome, reason="strict comparison"), c)
            assert decision.verdict is VerdictStatus.AMBIGUOUS, c.claim_id


def test_every_gold_claim_maps_to_something_without_raising() -> None:
    revisions = registry_revisions(PROJECT_ROOT / "pilot" / "datasets" / "registry.csv")
    gold = load_claims(GOLD_CSV, revisions)
    for c in gold:
        decision = decide(result(outcome=Outcome.INCONCLUSIVE, reason="x"), c)
        assert decision.verdict in set(VerdictStatus)


def test_replacing_a_scan_report_does_not_change_verdict_rules() -> None:
    """Sanity: the mapping reads scan completeness from the report it is given."""
    supported = result()
    complete = decide(supported, claim())
    partial = decide(replace(supported, scan=PARTIAL), claim())
    assert complete.verdict is VerdictStatus.CONFIRMED
    assert partial.verdict is VerdictStatus.CANNOT_VERIFY
