"""Schema validation tests for the claim and verdict contracts (taxonomy v1).

Two layers are checked:

* the dataclass rules in :mod:`datacard_auditor.schema`, which is what the code actually
  enforces;
* the JSON Schemas in ``schemas/``, which is the language-neutral specification.

If ``jsonschema`` is unavailable the JSON Schema layer is skipped rather than silently
passing, so a missing dependency cannot look like a green suite.
"""

from __future__ import annotations

import csv
import json
import re
from datetime import date, datetime
from pathlib import Path

import pytest

from datacard_auditor._compat import UTC
from datacard_auditor.schema import (
    ALL_TYPES,
    MVP_TYPES,
    NEW_TYPES,
    TAXONOMY_VERSION,
    Approximation,
    CheckerRef,
    Claim,
    ClaimType,
    CountUnit,
    DuplicateExpectation,
    Evidence,
    SchemaError,
    Testability,
    Verdict,
    VerdictStatus,
    claim_from_row,
    load_claims,
    migrate_legacy_type,
    registry_revisions,
)
from datacard_auditor.schema.verdict import write_verdicts

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLAIMS_CSV = PROJECT_ROOT / "pilot" / "annotations" / "claims.csv"
REGISTRY_CSV = PROJECT_ROOT / "pilot" / "datasets" / "registry.csv"
SCHEMA_DIR = PROJECT_ROOT / "schemas"

SHA = "a" * 40


@pytest.fixture(scope="module")
def revisions() -> dict[str, tuple[str, str]]:
    return registry_revisions(REGISTRY_CSV)


@pytest.fixture(scope="module")
def pilot_claims(revisions: dict[str, tuple[str, str]]) -> list[Claim]:
    return load_claims(CLAIMS_CSV, revisions)


def _claim(**overrides) -> Claim:
    defaults = {
        "claim_id": "CLM-0001",
        "dataset": "owner/name",
        "claim_type": ClaimType.VALUE_RANGE,
        "quote": "thr: 3 = normal; 6 = fixed defect",
        "doc_location": "README.md, attribute list",
        "testability": Testability.TESTABLE,
        "applicable_checker": "value_range_check",
        "referenced_column": "thr",
        "expected_value": "{3,6,7}",
    }
    defaults.update(overrides)
    return Claim(**defaults)  # type: ignore[arg-type]


# --- taxonomy shape -----------------------------------------------------------


def test_taxonomy_has_seven_preserved_mvp_types() -> None:
    assert len(MVP_TYPES) == 7
    assert ClaimType.ROW_COUNT in MVP_TYPES
    assert ClaimType.DUPLICATES in MVP_TYPES
    assert ClaimType.VALUE_RANGE in MVP_TYPES


def test_taxonomy_adds_exactly_five_types() -> None:
    assert len(NEW_TYPES) == 5
    assert {str(t) for t in NEW_TYPES} == {
        "synthetic or generated data",
        "provenance or attribution",
        "documentation presence",
        "documentation integrity",
        "derived value formula",
    }


def test_every_phase_one_gap_is_addressed_by_a_type() -> None:
    """Each gap Phase 1 reported must be expressible in v1."""
    covered = {
        "synthetic or generated data": ClaimType.SYNTHETIC_DATA,
        "provenance or attribution": ClaimType.PROVENANCE,
        "documentation presence": ClaimType.DOCUMENTATION_PRESENCE,
        "documentation integrity": ClaimType.DOCUMENTATION_INTEGRITY,
        "derived value formula": ClaimType.DERIVED_FORMULA,
        "duplicate semantics": ClaimType.DUPLICATES,
        "count units": ClaimType.ROW_COUNT,
        "approximate values": ClaimType.VALUE_RANGE,
    }
    assert set(covered.values()) <= ALL_TYPES


def test_taxonomy_has_no_undocumented_types() -> None:
    doc = (PROJECT_ROOT / "docs" / "claim-taxonomy-v1.md").read_text(encoding="utf-8")
    for claim_type in ALL_TYPES:
        assert f"`{claim_type}`" in doc, f"{claim_type} is not documented"


# --- the pilot register validates ---------------------------------------------


def test_all_pilot_claims_validate(pilot_claims: list[Claim]) -> None:
    assert len(pilot_claims) == 258
    for claim in pilot_claims:
        claim.validate()


def test_pilot_claims_are_unique(pilot_claims: list[Claim]) -> None:
    ids = [c.claim_id for c in pilot_claims]
    assert len(set(ids)) == len(ids)


def test_every_pilot_claim_carries_its_pinned_revision(
    pilot_claims: list[Claim], revisions: dict[str, tuple[str, str]]
) -> None:
    for claim in pilot_claims:
        expected = revisions[claim.dataset]
        assert claim.dataset_revision == expected[0]
        assert claim.documentation_revision == expected[1]


def test_legacy_non_mvp_claims_migrate_to_provenance() -> None:
    assert migrate_legacy_type("non-mvp (outside MVP taxonomy)") is ClaimType.PROVENANCE


def test_no_pilot_claim_is_dropped_by_migration(pilot_claims: list[Claim]) -> None:
    """Every register row migrates to a Claim; none is dropped or mis-typed.

    Counted as CSV records, not physical lines: quotes carry embedded newlines, so a line count
    over-counts. Counting records is also what makes the assertion meaningful -- it compares the
    register against itself, and a dropped row is exactly the failure it exists to catch.
    """
    with CLAIMS_CSV.open(encoding="utf-8", newline="") as handle:
        raw_count = sum(1 for _row in csv.DictReader(handle))
    assert raw_count == len(pilot_claims) == 258


def test_migration_infers_the_file_unit_pilot_found() -> None:
    """Phase 1 CLM-0075 says '5752' meaning JSON files, not rows."""
    revisions = registry_revisions(REGISTRY_CSV)
    claims = {c.claim_id: c for c in load_claims(CLAIMS_CSV, revisions)}
    assert claims["CLM-0075"].count_unit is CountUnit.FILES


def test_migration_does_not_confuse_filing_with_file() -> None:
    """Regression: a substring match on 'file' misread SAMPOQ's row count as a file count."""
    revisions = registry_revisions(REGISTRY_CSV)
    claims = {c.claim_id: c for c in load_claims(CLAIMS_CSV, revisions)}
    assert claims["CLM-0088"].count_unit is CountUnit.ROWS


def test_migration_marks_hedged_counts_approximate() -> None:
    revisions = registry_revisions(REGISTRY_CSV)
    claims = {c.claim_id: c for c in load_claims(CLAIMS_CSV, revisions)}
    assert claims["CLM-0104"].approximation is Approximation.APPROXIMATE


def test_migration_keeps_value_range_intervals_exact() -> None:
    """'ca is 0-3' is the claim itself, not a hedge."""
    revisions = registry_revisions(REGISTRY_CSV)
    claims = {c.claim_id: c for c in load_claims(CLAIMS_CSV, revisions)}
    assert claims["CLM-0041"].approximation is Approximation.EXACT


def test_migration_marks_declared_duplicates_as_by_design() -> None:
    revisions = registry_revisions(REGISTRY_CSV)
    claims = {c.claim_id: c for c in load_claims(CLAIMS_CSV, revisions)}
    assert claims["CLM-0096"].duplicate_expectation is DuplicateExpectation.PRESENT_BY_DESIGN


def test_migrated_claims_flag_inferred_parameters(pilot_claims: list[Claim]) -> None:
    """The Phase 1 register predates these parameters, so all are migration-derived."""
    assert all(claim.parameters_inferred for claim in pilot_claims)


# --- claim validation rules ---------------------------------------------------


@pytest.mark.parametrize("field", ["quote", "doc_location", "expected_value"])
def test_claim_rejects_empty_required_text(field: str) -> None:
    claim = _claim(**{field: "   "})
    with pytest.raises(SchemaError, match=field):
        claim.validate()


def test_claim_rejects_short_revision() -> None:
    claim = _claim(dataset_revision="abc123")
    with pytest.raises(SchemaError, match="40-character"):
        claim.validate()


def test_row_count_requires_a_unit() -> None:
    claim = _claim(claim_type=ClaimType.ROW_COUNT, expected_value="100000")
    with pytest.raises(SchemaError, match="count_unit"):
        claim.validate()


def test_row_count_with_a_unit_is_valid() -> None:
    _claim(
        claim_type=ClaimType.ROW_COUNT,
        expected_value="100000",
        count_unit=CountUnit.ROWS,
        referenced_column="",
    ).validate()


def test_duplicates_require_an_expectation() -> None:
    claim = _claim(claim_type=ClaimType.DUPLICATES, expected_value="0 duplicate rows")
    with pytest.raises(SchemaError, match="duplicate_expectation"):
        claim.validate()


def test_duplicates_present_by_design_is_valid() -> None:
    _claim(
        claim_type=ClaimType.DUPLICATES,
        expected_value="duplicates expected",
        duplicate_expectation=DuplicateExpectation.PRESENT_BY_DESIGN,
        referenced_column="",
    ).validate()


def test_derived_formula_requires_a_formula() -> None:
    claim = _claim(claim_type=ClaimType.DERIVED_FORMULA, expected_value="a composite score")
    with pytest.raises(SchemaError, match="formula"):
        claim.validate()


def test_derived_formula_with_an_expression_is_valid() -> None:
    _claim(
        claim_type=ClaimType.DERIVED_FORMULA,
        expected_value="risk_score = age * chol / 1000 + trestbps / 100",
    ).validate()


def test_exact_approximation_rejects_a_tilde_hedge() -> None:
    claim = _claim(expected_value="~300 patients", approximation=Approximation.EXACT)
    with pytest.raises(SchemaError, match=re.escape("~")):
        claim.validate()


def test_synthetic_claims_may_not_be_testable() -> None:
    """No deterministic checker can confirm or contradict provenance."""
    claim = _claim(
        claim_type=ClaimType.SYNTHETIC_DATA,
        testability=Testability.TESTABLE,
        expected_value="generated by linear extrapolation",
    )
    with pytest.raises(SchemaError, match="cannot be CONFIRMED or CONTRADICTED"):
        claim.validate()


def test_synthetic_claims_may_be_cannot_verify() -> None:
    _claim(
        claim_type=ClaimType.SYNTHETIC_DATA,
        testability=Testability.CANNOT_VERIFY,
        expected_value="generated by linear extrapolation",
    ).validate()


def test_unknown_legacy_type_is_rejected() -> None:
    row = {
        "claim_id": "CLM-9999",
        "dataset": "owner/name",
        "claim_type": "vibes",
        "quote": "q",
        "doc_location": "l",
        "testability": "testable",
        "applicable_checker": "c",
        "referenced_column": "",
        "expected_value": "v",
        "notes": "",
    }
    with pytest.raises(SchemaError, match="unmapped legacy claim type"):
        claim_from_row(row)


def test_missing_register_is_reported() -> None:
    with pytest.raises(SchemaError, match="claim register not found"):
        load_claims(PROJECT_ROOT / "does-not-exist.csv")


def test_register_missing_columns_is_reported(tmp_path: Path) -> None:
    bad = tmp_path / "claims.csv"
    bad.write_text("claim_id,dataset\nCLM-0001,owner/name\n", encoding="utf-8")
    with pytest.raises(SchemaError, match="missing columns"):
        load_claims(bad)


# --- verdict schema -----------------------------------------------------------


def test_verdict_has_exactly_four_statuses() -> None:
    assert {str(v) for v in VerdictStatus} == {
        "CONFIRMED",
        "CONTRADICTED",
        "AMBIGUOUS",
        "CANNOT_VERIFY",
    }


def _verdict(**overrides) -> Verdict:
    defaults = {
        "claim_id": "CLM-0001",
        "verdict": VerdictStatus.AMBIGUOUS,
        "evaluated_at": datetime(2026, 10, 6, tzinfo=UTC),
        "checker": CheckerRef(checker_id="row_count_check", implemented=False),
        "dataset_revision": SHA,
        "expected_value": "100000",
        "reason": "documentation hedges with a tilde",
    }
    defaults.update(overrides)
    return Verdict(**defaults)  # type: ignore[arg-type]


def test_valid_ambiguous_verdict() -> None:
    _verdict().validate()


@pytest.mark.parametrize("status", [VerdictStatus.CONFIRMED, VerdictStatus.CONTRADICTED])
def test_confirmed_and_contradicted_require_an_implemented_checker(status) -> None:
    verdict = _verdict(
        verdict=status,
        observed_value="10000",
        evidence=(Evidence(source_url="https://example.org", retrieved_on=date(2026, 10, 6)),),
    )
    with pytest.raises(SchemaError, match="implemented checker"):
        verdict.validate()


@pytest.mark.parametrize("status", [VerdictStatus.CONFIRMED, VerdictStatus.CONTRADICTED])
def test_confirmed_and_contradicted_require_an_observation(status) -> None:
    verdict = _verdict(
        verdict=status,
        checker=CheckerRef(checker_id="row_count_check", implemented=True),
        evidence=(Evidence(source_url="https://example.org", retrieved_on=date(2026, 10, 6)),),
    )
    with pytest.raises(SchemaError, match="observed_value"):
        verdict.validate()


@pytest.mark.parametrize("status", [VerdictStatus.CONFIRMED, VerdictStatus.CONTRADICTED])
def test_confirmed_and_contradicted_require_evidence(status) -> None:
    verdict = _verdict(
        verdict=status,
        observed_value="10000",
        checker=CheckerRef(checker_id="row_count_check", implemented=True),
    )
    with pytest.raises(SchemaError, match="evidence"):
        verdict.validate()


def test_confirmed_verdict_is_valid_when_all_preconditions_hold() -> None:
    _verdict(
        verdict=VerdictStatus.CONFIRMED,
        observed_value="100000",
        checker=CheckerRef(checker_id="row_count_check", version="1.0", implemented=True),
        evidence=(Evidence(source_url="https://example.org", retrieved_on=date(2026, 10, 6)),),
    ).validate()


def test_cannot_verify_requires_a_substantive_reason() -> None:
    with pytest.raises(SchemaError, match="reason"):
        _verdict(verdict=VerdictStatus.CANNOT_VERIFY, reason="").validate()


def test_cannot_verify_may_have_no_observation() -> None:
    _verdict(
        verdict=VerdictStatus.CANNOT_VERIFY,
        observed_value=None,
        reason="payload is imagery, not a table, so no row target exists",
    ).validate()


def test_verdict_requires_a_pinned_revision() -> None:
    with pytest.raises(SchemaError, match="40-character"):
        _verdict(dataset_revision="main").validate()


def test_evidence_url_must_be_absolute_or_a_urn() -> None:
    evidence = Evidence(source_url="/relative/path", retrieved_on=date(2026, 10, 6))
    with pytest.raises(SchemaError, match="http"):
        evidence.validate()


def test_evidence_accepts_a_urn_for_a_non_retrievable_source() -> None:
    """A deterministic checker observes data but does not publish a document."""
    evidence = Evidence(source_url="urn:checker:row_count_check", retrieved_on=date(2026, 10, 6))
    evidence.validate()


def test_verdict_serialises_to_json(tmp_path: Path) -> None:
    verdict = _verdict(
        evidence=(Evidence(source_url="https://example.org", retrieved_on=date(2026, 10, 6)),)
    )
    path = write_verdicts(tmp_path / "verdicts.json", [verdict])
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload[0]["verdict"] == "AMBIGUOUS"
    assert payload[0]["rule_version"] == TAXONOMY_VERSION
    assert payload[0]["evidence"][0]["retrieved_on"] == "2026-10-06"


# --- JSON Schema layer --------------------------------------------------------

jsonschema = pytest.importorskip("jsonschema", reason="JSON Schema validation needs jsonschema")


def _load_schema(name: str) -> dict:
    return json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))


def test_claim_json_schema_is_valid() -> None:
    _load_schema("claim.schema.json")
    jsonschema.Draft202012Validator.check_schema(_load_schema("claim.schema.json"))


def test_verdict_json_schema_is_valid() -> None:
    jsonschema.Draft202012Validator.check_schema(_load_schema("verdict.schema.json"))


def test_verdict_json_schema_permits_exactly_four_values() -> None:
    schema = _load_schema("verdict.schema.json")
    assert set(schema["properties"]["verdict"]["enum"]) == {
        "CONFIRMED",
        "CONTRADICTED",
        "AMBIGUOUS",
        "CANNOT_VERIFY",
    }


def test_claim_json_schema_enum_matches_the_code() -> None:
    schema = _load_schema("claim.schema.json")
    assert set(schema["properties"]["claim_type"]["enum"]) == {str(t) for t in ALL_TYPES}


def _claim_json(**overrides) -> dict:
    payload = {
        "claim_id": "CLM-0001",
        "dataset": "owner/name",
        "claim_type": "value range",
        "quote": "thr: 3 = normal",
        "doc_location": "README.md",
        "testability": "testable",
        "applicable_checker": "value_range_check",
        "expected_value": "{3,6,7}",
    }
    payload.update(overrides)
    return payload


def test_json_schema_accepts_a_valid_claim() -> None:
    jsonschema.validate(_claim_json(), _load_schema("claim.schema.json"))


def test_json_schema_rejects_row_count_without_a_unit() -> None:
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(
            _claim_json(claim_type="row count", expected_value="100000"),
            _load_schema("claim.schema.json"),
        )


def test_json_schema_rejects_duplicates_without_an_expectation() -> None:
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(
            _claim_json(claim_type="duplicates", expected_value="0 duplicate rows"),
            _load_schema("claim.schema.json"),
        )


def test_json_schema_rejects_an_unknown_claim_type() -> None:
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(_claim_json(claim_type="vibes"), _load_schema("claim.schema.json"))


def test_json_schema_rejects_a_fifth_verdict_value() -> None:
    verdict = _verdict().to_json()
    verdict["verdict"] = "PROBABLY_TRUE"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(verdict, _load_schema("verdict.schema.json"))


def test_json_schema_blocks_confirmed_without_an_implemented_checker() -> None:
    verdict = _verdict(
        verdict=VerdictStatus.CONFIRMED,
        observed_value="10000",
        evidence=(Evidence(source_url="https://example.org", retrieved_on=date(2026, 10, 6)),),
    ).to_json()
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(verdict, _load_schema("verdict.schema.json"))
