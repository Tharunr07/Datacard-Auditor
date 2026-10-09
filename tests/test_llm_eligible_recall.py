"""Tests for the two additive reporting metrics.

1. **MVP-eligible recall.** The gold register holds 125 claims, but 19 are outside the
   taxonomy the extraction prompt offers, so raw recall has a ceiling of 106/125 = 0.848.
   Both figures must be reported, and neither may be silently used in place of the other.

2. **Per-claim-type F1.** The harmonic mean of per-type precision and recall, with every
   zero-denominator case pinned to ``None`` rather than 0.0.

No test needs an API key, and no test asserts a model score: every expected number here is
arithmetic over synthetic claims, not a measurement.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from datacard_auditor.llm.evaluate_runner import (
    PROTOCOL_VERSION,
    _eligible_gold_types,
    _f1,
    _per_type,
    run_evaluation,
    write_report,
)
from datacard_auditor.llm.evaluation import GoldClaim, evaluate, load_gold
from datacard_auditor.llm.prompt import PROMPT_VERSION
from datacard_auditor.schema.claim import Claim
from datacard_auditor.schema.taxonomy import MVP_TYPES, ClaimType

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLD_CSV = PROJECT_ROOT / "pilot" / "annotations" / "claims.csv"

NON_MVP_LABEL = "non-mvp (outside MVP taxonomy)"
MVP_ROW_COUNT = "row count"
MVP_VALUE_RANGE = "value range"


def _gold(claim_id: str, claim_type: str, quote: str = "q", dataset: str = "ds") -> GoldClaim:
    return GoldClaim(
        claim_id=claim_id,
        dataset=dataset,
        claim_type=claim_type,
        quote=quote,
        expected_value="",
    )


def _claim(claim_id: str, claim_type: str, quote: str, dataset: str = "ds") -> Claim:
    return Claim(
        claim_id=claim_id,
        dataset=dataset,
        claim_type=ClaimType(claim_type),
        quote=quote,
        doc_location="README.md",
        testability="testable",
        applicable_checker="",
        referenced_column="",
        expected_value="",
    )


class TestRecallCeiling:
    """The documented MVP/total ceiling must hold and be derived, not hardcoded."""

    def test_eligible_and_non_eligible_gold_counts(self):
        gold = load_gold(GOLD_CSV)
        eligible = [c for c in gold if c.is_mvp_eligible]
        assert len(gold) == 258
        assert len(eligible) == 240
        assert len(gold) - len(eligible) == 18

    def test_ceiling_is_derived_from_the_register(self):
        gold = load_gold(GOLD_CSV)
        report = evaluate([], gold)
        assert report.recall_ceiling == pytest.approx(240 / 258, abs=1e-9)
        assert round(report.recall_ceiling, 4) == round(240 / 258, 4)

    def test_perfect_eligible_recall_still_falls_short_of_raw_perfect(self):
        """A model that finds all reachable MVP claims scores 1.0 eligible, short of raw."""
        gold = load_gold(GOLD_CSV)
        eligible = [c for c in gold if c.is_mvp_eligible]

        report = evaluate(
            [
                _claim(f"CLM-E{i:03d}", _v1_type(c.claim_type), c.quote, c.dataset)
                for i, c in enumerate(eligible)
            ],
            gold,
        )

        assert report.matched_mvp == 240
        assert report.recall_mvp == 1.0, "every reachable claim was found"
        assert report.recall == pytest.approx(240 / 258, abs=1e-9), "raw recall is capped"
        assert report.recall < 1.0, "raw recall cannot reach 1.0 under the MVP prompt"

    def test_ceiling_is_reported_even_with_no_extraction(self):
        report = evaluate([], load_gold(GOLD_CSV))
        assert report.recall_ceiling == pytest.approx(240 / 258, abs=1e-3)


def _v1_type(gold_label: str) -> str:
    """A gold label's v1 claim type, so a synthetic Claim can carry a valid enum."""
    return "provenance or attribution" if gold_label == NON_MVP_LABEL else gold_label


class TestEligibleRecallCalculation:
    def test_matching_only_counts_towards_eligible_when_the_gold_claim_is_mvp(self):
        gold = [_gold("CLM-1", MVP_ROW_COUNT, "a"), _gold("CLM-2", NON_MVP_LABEL, "b")]

        # Only the MVP claim is found; the non-MVP one is left unmatched.
        report = evaluate([_claim("LLM-1", MVP_ROW_COUNT, "a")], gold)

        assert report.matched == 1
        assert report.matched_mvp == 1
        assert report.gold_mvp_total == 1
        assert report.recall_mvp == 1.0
        assert report.recall == 0.5, "raw recall still divides by both gold claims"

    def test_a_matched_non_mvp_claim_counts_for_raw_but_not_eligible(self):
        """Even a model that somehow emits the out-of-taxonomy claim gets no eligible credit."""
        gold = [_gold("CLM-1", MVP_ROW_COUNT, "a"), _gold("CLM-2", NON_MVP_LABEL, "b")]

        report = evaluate(
            [
                _claim("LLM-1", MVP_ROW_COUNT, "a"),
                _claim("LLM-2", ClaimType.PROVENANCE.value, "b"),
            ],
            gold,
        )

        assert report.matched == 2
        assert report.matched_mvp == 1, "the non-MVP match is excluded from the numerator"
        assert report.recall == 1.0
        assert report.recall_mvp == 1.0

    def test_raw_and_eligible_recall_are_reported_separately(self):
        gold = load_gold(GOLD_CSV)
        eligible = [c for c in gold if c.is_mvp_eligible][:50]

        report = evaluate(
            [
                _claim(f"CLM-X{i:03d}", _v1_type(c.claim_type), c.quote, c.dataset)
                for i, c in enumerate(eligible)
            ],
            gold,
        )

        assert report.recall_mvp == pytest.approx(50 / 240, abs=1e-9)
        assert report.recall == pytest.approx(50 / 258, abs=1e-9)
        # Same numerator, smaller denominator: eligible recall is always the higher figure,
        # and the ratio between them is exactly the ceiling.
        assert report.recall_mvp > report.recall
        assert report.recall_mvp / report.recall == pytest.approx(258 / 240, abs=1e-9)

    def test_eligible_recall_is_zero_when_nothing_is_found(self):
        report = evaluate([], load_gold(GOLD_CSV))
        assert report.matched_mvp == 0
        assert report.recall_mvp == 0.0

    def test_mvp_f1_uses_eligible_recall_not_raw_recall(self):
        gold = [_gold("CLM-1", MVP_ROW_COUNT, "a"), _gold("CLM-2", NON_MVP_LABEL, "b")]
        report = evaluate([_claim("LLM-1", MVP_ROW_COUNT, "a")], gold)

        assert report.precision == 1.0
        assert report.recall == 0.5
        assert report.recall_mvp == 1.0
        assert report.f1 == pytest.approx(2 / 3, abs=1e-9)
        assert report.f1_mvp == 1.0, "MVP F1 is not penalised for an unreachable denominator"


class TestNonMvpExclusion:
    def test_only_non_mvp_labels_are_ineligible(self):
        """Every ineligible type must be a v1 non-MVP type, never an MVP one.

        The register carries two: the 19 Phase 1 legacy rows, and the five
        documentation-presence claims Protocol 1.1 retyped. Both are outside the seven MVP
        types, so both are excluded from the eligible denominator.
        """
        gold = load_gold(GOLD_CSV)
        ineligible = {c.claim_type for c in gold if not c.is_mvp_eligible}
        assert ineligible == {NON_MVP_LABEL, "documentation presence"}

    def test_eligibility_covers_every_mvp_type_present_in_the_register(self):
        gold = load_gold(GOLD_CSV)
        labels = {c.claim_type for c in gold if c.is_mvp_eligible}
        assert labels == {t.value for t in MVP_TYPES if t.value in {g.claim_type for g in gold}}

    def test_eligible_types_helper_excludes_only_non_mvp(self):
        gold = load_gold(GOLD_CSV)
        eligible = _eligible_gold_types(gold)
        assert NON_MVP_LABEL not in eligible
        assert len(eligible) == 7
        assert eligible == {
            MVP_ROW_COUNT,
            MVP_VALUE_RANGE,
            "column presence/types",
            "missing values",
            "date range",
            "class/group balance",
            "duplicates",
        }

    def test_ineligible_claims_are_excluded_from_the_eligible_denominator(self):
        gold = load_gold(GOLD_CSV)
        report = evaluate([], gold)
        assert report.gold_mvp_total + report.gold_non_mvp_total == report.gold_total
        assert report.gold_non_mvp_total == 18


class TestPerTypeF1:
    def test_f1_is_the_harmonic_mean(self):
        assert _f1(1.0, 1.0) == 1.0
        assert _f1(0.5, 1.0) == pytest.approx(2 / 3, abs=1e-9)
        assert _f1(1.0, 0.5) == pytest.approx(2 / 3, abs=1e-9)
        assert _f1(0.5, 0.5) == pytest.approx(0.5, abs=1e-9)

    def test_f1_is_zero_when_both_sides_are_zero(self):
        """Defined ratios that are both zero are a measured failure, not an undefined one."""
        assert _f1(0.0, 0.0) == 0.0

    @pytest.mark.parametrize("precision,recall", [(None, 1.0), (1.0, None), (None, None)])
    def test_f1_is_none_when_either_side_is_undefined(self, precision, recall):
        assert _f1(precision, recall) is None

    def test_per_type_reports_f1_alongside_precision_and_recall(self):
        gold = [
            _gold("CLM-1", MVP_ROW_COUNT, "a"),
            _gold("CLM-2", MVP_ROW_COUNT, "b"),
        ]
        extracted = [_claim("LLM-1", MVP_ROW_COUNT, "a")]

        row = _per_type(extracted, gold, evaluate(extracted, gold))[MVP_ROW_COUNT]

        assert row["precision"] == 1.0
        assert row["recall"] == 0.5
        assert row["f1"] == pytest.approx(2 / 3, abs=1e-4)

    def test_per_type_f1_is_none_when_nothing_was_extracted_of_that_type(self):
        gold = load_gold(GOLD_CSV)
        row = _per_type([], gold, evaluate([], gold))[MVP_VALUE_RANGE]

        assert row["extracted"] == 0
        assert row["precision"] is None
        assert row["recall"] == 0.0, "recall over 34 gold claims is defined"
        assert row["f1"] is None, "F1 needs both sides"

    def test_per_type_marks_the_out_of_taxonomy_row(self):
        gold = load_gold(GOLD_CSV)
        per_type = _per_type([], gold, evaluate([], gold))

        assert per_type[NON_MVP_LABEL]["mvp_eligible"] is False
        assert per_type[MVP_ROW_COUNT]["mvp_eligible"] is True
        assert per_type[NON_MVP_LABEL]["gold"] == 13

    def test_per_type_counts_still_sum_to_the_gold_register(self):
        gold = load_gold(GOLD_CSV)
        per_type = _per_type([], gold, evaluate([], gold))
        assert sum(row["gold"] for row in per_type.values()) == 258


class TestDuplicateCompoundClaimsUnderBothMetrics:
    """One quote, two atomic gold claims: multiset matching must credit both."""

    @staticmethod
    def _duplicate_pair() -> list[GoldClaim]:
        gold = load_gold(GOLD_CSV)
        shared = Counter((c.dataset, c.quote) for c in gold)
        (dataset, quote), _ = max(
            ((key, count) for key, count in shared.items() if count > 1),
            key=lambda item: item[1],
        )
        return [g for g in gold if g.dataset == dataset and g.quote == quote]

    def test_one_extracted_claim_cannot_consume_both_gold_claims(self):
        pair = self._duplicate_pair()
        assert len(pair) == 2
        dataset = pair[0].dataset
        extracted = [_claim("LLM-1", ClaimType(pair[0].claim_type).value, pair[0].quote, dataset)]

        report = evaluate(extracted, pair)

        assert report.matched == 1
        assert report.unmatched_gold_count == 1, "the second gold claim stays unmatched"

    def test_two_extracted_claims_credit_both_gold_claims(self):
        pair = self._duplicate_pair()
        dataset = pair[0].dataset
        extracted = [
            _claim("LLM-1", ClaimType(pair[0].claim_type).value, pair[0].quote, dataset),
            _claim("LLM-2", ClaimType(pair[1].claim_type).value, pair[1].quote, dataset),
        ]

        report = evaluate(extracted, pair)

        assert report.matched == 2
        assert report.unmatched_gold_count == 0
        assert report.recall == 1.0

    def test_duplicate_pair_within_the_full_register_raises_both_recalls(self):
        gold = load_gold(GOLD_CSV)
        pair = self._duplicate_pair()
        eligible_gold = [g for g in gold if g.is_mvp_eligible]
        # Every eligible gold claim is extracted once, so eligible recall reaches 1.0.
        extracted = [
            _claim(f"CLM-Y{i:03d}", _v1_type(c.claim_type), c.quote, c.dataset)
            for i, c in enumerate(eligible_gold)
        ]
        # The duplicate pair shares one quote, so its two members are already covered by the
        # loop above. Emit both again to model a model that does emit compound splits.
        extracted.extend(
            _claim(f"CLM-D{i}", ClaimType(p.claim_type).value, p.quote, p.dataset)
            for i, p in enumerate(pair)
        )

        report = evaluate(extracted, gold)

        # The pair's two gold claims sit inside the eligible 240 and were matched by the loop;
        # the extra pair claims have nothing left to match, so they are false positives.
        assert report.matched_mvp == 240
        assert report.recall_mvp == 1.0
        assert report.recall == pytest.approx(240 / 258, abs=1e-9)
        assert report.unmatched_extracted_count == len(pair), (
            "one extracted claim matches at most one gold claim, so the surplus is spurious"
        )


class TestMetricsAreWrittenToTheResultFile:
    @staticmethod
    def _payload(tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        write_report(run_evaluation(dry_run=True), tmp_path / "out")
        import json

        return json.loads((tmp_path / "out" / "extraction-results.json").read_text("utf-8"))

    def test_both_recalls_and_the_ceiling_are_recorded(self, tmp_path, monkeypatch):
        metrics = self._payload(tmp_path, monkeypatch)["metrics"]

        assert metrics["gold_total"] == 258
        assert metrics["gold_mvp_eligible"] == 240
        assert metrics["gold_non_mvp"] == 18
        assert metrics["recall_ceiling"] == pytest.approx(240 / 258, abs=1e-3)
        # Dry run: nothing measured, so nothing reported as a score.
        assert metrics["recall"] is None
        assert metrics["recall_mvp_eligible"] is None
        assert metrics["f1"] is None
        assert metrics["f1_mvp_eligible"] is None

    def test_matched_counts_are_recorded(self, tmp_path, monkeypatch):
        metrics = self._payload(tmp_path, monkeypatch)["metrics"]
        assert metrics["matched"] == 0
        assert metrics["matched_mvp"] == 0
        assert metrics["unmatched_extracted"] == 0
        assert metrics["unmatched_gold"] == 258

    def test_per_type_f1_is_recorded_for_every_type(self, tmp_path, monkeypatch):
        per_type = self._payload(tmp_path, monkeypatch)["per_claim_type"]
        assert per_type
        for claim_type, row in per_type.items():
            assert "f1" in row, claim_type
            assert "mvp_eligible" in row, claim_type
            assert row["f1"] is None, claim_type

    def test_protocol_metadata_is_still_present(self, tmp_path, monkeypatch):
        protocol = self._payload(tmp_path, monkeypatch)["protocol"]
        assert protocol["protocol_version"] == PROTOCOL_VERSION
        assert protocol["prompt_version"] == PROMPT_VERSION
