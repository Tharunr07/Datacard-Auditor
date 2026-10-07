"""Tests for the LLM evaluation protocol in docs/llm-evaluation-protocol.md.

Two jobs:

1. **Metadata is recorded correctly.** The protocol's ``protocol`` block is the reproducibility
   record, so a reported figure can be traced back to the prompt, model, date and configuration
   that produced it. If that block regresses, a published number becomes unverifiable.

2. **The protocol's own claims stay true.** The document quotes gold counts, claim ids and a
   recall ceiling. If the gold register is ever corrected, these tests fail and force the
   document to be updated alongside it.

No test needs an API key: the evaluation runs with ``dry_run=True`` and the provider transport
is never reached.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from pathlib import Path

import pytest

from datacard_auditor.llm.evaluate_runner import (
    PROTOCOL_VERSION,
    _per_type,
    run_evaluation,
    write_report,
)
from datacard_auditor.llm.evaluation import evaluate, load_gold
from datacard_auditor.llm.prompt import DEFAULT_MAX_CLAIMS, PROMPT_VERSION
from datacard_auditor.schema.claim import Claim

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLD_CSV = PROJECT_ROOT / "pilot" / "annotations" / "claims.csv"
REGISTRY_CSV = PROJECT_ROOT / "pilot" / "datasets" / "registry.csv"
PROTOCOL_DOC = PROJECT_ROOT / "docs" / "llm-evaluation-protocol.md"


def _run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """Run a dry evaluation into a temporary directory and return the written payload."""
    monkeypatch.chdir(tmp_path)
    report = run_evaluation(dry_run=True)
    write_report(report, tmp_path / "out")
    return json.loads((tmp_path / "out" / "extraction-results.json").read_text(encoding="utf-8"))


class TestProtocolMetadata:
    """The reproducibility record must be complete in every result file."""

    def test_records_protocol_and_prompt_versions(self, tmp_path, monkeypatch):
        protocol = _run(tmp_path, monkeypatch)["protocol"]
        assert protocol["protocol_version"] == PROTOCOL_VERSION
        assert protocol["prompt_version"] == PROMPT_VERSION
        assert protocol["specification"] == "docs/llm-evaluation-protocol.md"

    def test_records_model_identifier_and_evaluation_date(self, tmp_path, monkeypatch):
        protocol = _run(tmp_path, monkeypatch)["protocol"]
        assert protocol["model_identifier"] == "(dry-run stub)"
        # Must be a parseable ISO-8601 timestamp, not a formatted string.
        parsed = datetime.fromisoformat(protocol["evaluation_date"])
        assert parsed.tzinfo is not None, "the evaluation date must carry a timezone"

    def test_declares_the_documentation_only_boundary(self, tmp_path, monkeypatch):
        protocol = _run(tmp_path, monkeypatch)["protocol"]
        assert protocol["generates_verdicts"] is False
        assert protocol["uses_deterministic_checkers"] is False
        assert protocol["gold_reference_modified"] is False

    def test_records_extraction_configuration(self, tmp_path, monkeypatch):
        config = _run(tmp_path, monkeypatch)["protocol"]["extraction_configuration"]
        assert config["max_attempts"] == 3
        assert config["max_claims_per_dataset"] == DEFAULT_MAX_CLAIMS
        assert config["allow_corrupted_documentation"] is False
        assert config["gold_csv"] == "claims.csv"
        assert config["nondeterministic"] is True

    def test_records_credential_presence_without_the_secret(self, tmp_path, monkeypatch):
        protocol = _run(tmp_path, monkeypatch)["protocol"]
        assert protocol["credential_present"] is False
        assert "DATACARD_LLM_API_KEY" not in json.dumps(protocol)

    def test_records_matching_method_and_gold_reference(self, tmp_path, monkeypatch):
        protocol = _run(tmp_path, monkeypatch)["protocol"]
        assert "multiset" in protocol["matching_method"]
        assert "claims.csv" in protocol["gold_reference"]
        assert (
            "19 of 20" in protocol["primary_extractable_set"]
            or "19 cards" in protocol["primary_extractable_set"]
        )

    def test_dry_run_reports_null_metrics_not_zeros(self, tmp_path, monkeypatch):
        payload = _run(tmp_path, monkeypatch)
        assert payload["protocol"]["dry_run"] is True
        assert payload["protocol"]["uses_llm"] is False
        for metric in ("precision", "recall", "f1"):
            assert payload["metrics"][metric] is None, (
                f"{metric} must be null on a dry run; a 0.0 would be indistinguishable "
                "from a model that failed completely"
            )

    def test_dry_run_counts_the_refused_corrupted_card(self, tmp_path, monkeypatch):
        metrics = _run(tmp_path, monkeypatch)["metrics"]
        assert metrics["refused_corrupted"] == 1, "ddzyx documentation is corrupted"
        assert metrics["failed_datasets"] == 1
        assert metrics["gold_total"] == 125

    def test_per_type_uses_null_only_where_the_denominator_is_zero(self, tmp_path, monkeypatch):
        per_type = _run(tmp_path, monkeypatch)["per_claim_type"]
        assert sum(entry["gold"] for entry in per_type.values()) == 125
        for claim_type, entry in per_type.items():
            assert entry["extracted"] == 0, claim_type
            # Precision has an empty denominator, so it is undefined and must be null.
            assert entry["precision"] is None, f"{claim_type}: undefined ratio must be null"
            # Every type has gold claims, so recall is 0/34 or similar: defined, and zero.
            assert entry["recall"] == 0.0, f"{claim_type}: recall over a non-empty gold set is 0.0"
            assert entry["gold"] > 0, claim_type

    def test_lists_false_positives_and_false_negatives_for_audit(self, tmp_path, monkeypatch):
        payload = _run(tmp_path, monkeypatch)
        assert len(payload["false_negative"]) == 125, "no gold claim is matched in a dry run"
        assert payload["false_positive"] == []


class TestEvaluationIsReadOnly:
    """The protocol declares the gold register and registry read-only; prove it."""

    @pytest.mark.parametrize("path", [GOLD_CSV, REGISTRY_CSV], ids=["claims.csv", "registry.csv"])
    def test_input_files_are_never_modified(self, tmp_path, monkeypatch, path):
        before = path.read_bytes()
        _run(tmp_path, monkeypatch)
        assert path.read_bytes() == before, f"{path.name} must be read-only during evaluation"

    def test_gold_register_still_has_125_claims(self):
        assert len(load_gold(GOLD_CSV)) == 125


class TestProtocolDocumentStaysTrue:
    """Figures quoted in the protocol must match the register they describe."""

    def test_gold_counts_match_the_documented_table(self):
        counts = Counter(claim.claim_type for claim in load_gold(GOLD_CSV))
        assert dict(counts) == {
            "value range": 34,
            "non-mvp (outside MVP taxonomy)": 19,
            "class/group balance": 18,
            "column presence/types": 18,
            "row count": 16,
            "date range": 9,
            "missing values": 9,
            "duplicates": 2,
        }

    def test_recall_ceiling_is_106_of_125(self):
        gold = load_gold(GOLD_CSV)
        mvp = [c for c in gold if c.claim_type != "non-mvp (outside MVP taxonomy)"]
        assert len(mvp) == 106
        assert round(len(mvp) / len(gold), 3) == 0.848

    def test_the_two_duplicate_quote_pairs_are_the_documented_ones(self):
        gold = load_gold(GOLD_CSV)
        shared = Counter((c.dataset, c.quote) for c in gold)
        duplicated = {key for key, count in shared.items() if count > 1}
        assert len(duplicated) == 2, "protocol states exactly two duplicated quote pairs"
        duplicated_ids = sorted(c.claim_id for c in gold if (c.dataset, c.quote) in duplicated)
        assert duplicated_ids == ["CLM-0023", "CLM-0024", "CLM-0088", "CLM-0089"]

    def test_document_defines_every_required_section(self):
        text = PROTOCOL_DOC.read_text(encoding="utf-8")
        for required in (
            "20 Phase 1 card transcriptions",
            "19 of 20",
            "125",
            "Claim matching",
            "precision",
            "recall",
            "F1",
            "unsupported_claim_types",
            "invalid_responses",
            "refused_corrupted",
            "Retry accounting",
            "Per-claim-type metrics",
            "model_identifier",
            "evaluation_date",
            "prompt_version",
            "Extraction configuration",
            "failed_datasets",
            "multiset",
            "Reproducible storage",
        ):
            assert required in text, f"the protocol must define: {required}"

    def test_document_states_it_reports_no_results(self):
        """The protocol must declare that it holds no results.

        The wording changed once results moved to separate artifacts; what is asserted is the
        guarantee, not the phrasing, so a future reword does not fail the suite.
        """
        text = PROTOCOL_DOC.read_text(encoding="utf-8")
        assert "no evaluation results" in text

    def test_document_does_not_claim_no_evaluation_has_ever_run(self):
        """Live runs have happened; the protocol must not say otherwise.

        Results live in `evaluation/llm/` and `docs/llm-evaluation-status.md`. This document
        stays result-free by pointing at them, not by denying that they exist.
        """
        text = PROTOCOL_DOC.read_text(encoding="utf-8")
        assert "No live evaluation has been" not in text
        assert "Live\nevaluations may be conducted" in text or (
            "Live evaluations may be conducted" in text
        )
        assert "evaluation status documentation" in text

    def test_document_definitions_survive_the_eligible_recall_work(self):
        """Eligible recall is additive reporting; the specification it implements is unchanged.

        If this text changed, the metric and the protocol would disagree about what is being
        measured, which is exactly what this repository is meant to prevent.
        """
        text = PROTOCOL_DOC.read_text(encoding="utf-8")
        assert "106/125 = 0.848, not 1.0" in text

    def test_document_forbids_invented_metrics_and_llm_verdicts(self):
        text = PROTOCOL_DOC.read_text(encoding="utf-8")
        assert "Never report a metric that was not produced by a model call" in text
        assert "Never report a verdict derived from LLM output" in text

    def test_document_keeps_corrupted_refusal_as_the_default(self):
        text = PROTOCOL_DOC.read_text(encoding="utf-8")
        assert "allow_corrupted` is **False** by default" in text or (
            "must stay False for the primary evaluation" in text
        )
        assert "allow_corrupted=True" not in text.replace("``allow_corrupted=True``", ""), (
            "the primary evaluation must not enable corrupted documentation"
        )


class TestPerTypeMetrics:
    """Precision must follow the label the extractor assigned, not the gold label."""

    @staticmethod
    def _claim(claim_id: str, dataset: str, claim_type: str, quote: str) -> Claim:
        return Claim(
            claim_id=claim_id,
            dataset=dataset,
            claim_type=claim_type,  # type: ignore[arg-type]
            quote=quote,
            doc_location="README.md",
            testability="high",  # type: ignore[arg-type]
            applicable_checker="",
            referenced_column="",
            expected_value="",
        )

    def test_a_mis_typed_claim_lowers_the_bucket_the_extractor_chose(self):
        gold = load_gold(GOLD_CSV)
        row_count = next(c for c in gold if c.claim_type == "row count")
        extracted = [self._claim("CLM-9001", row_count.dataset, "value range", row_count.quote)]

        per_type = _per_type(extracted, gold, evaluate(extracted, gold))

        assert per_type["row count"]["recall"] > 0.0, "the gold claim was found"
        assert per_type["row count"]["extracted"] == 0, "nothing was extracted as row count"
        assert per_type["value range"]["precision"] == 1.0, "the found claim is credited"
        # value range has 34 gold claims, so its recall is defined (just zero here): the
        # claim was matched, but as the wrong type, so it earns no value-range recall.
        assert per_type["value range"]["recall"] == 0.0
        assert per_type["value range"]["matched_gold"] == 0, (
            "recall is credited by the gold type, precision by the extractor's type"
        )
        assert per_type["row count"]["matched_gold"] == 1

    def test_an_unmatched_claim_lowers_the_precision_of_its_type(self):
        gold = load_gold(GOLD_CSV)
        extracted = [self._claim("CLM-9002", "no/such-dataset", "row count", "invented quote")]

        per_type = _per_type(extracted, gold, evaluate(extracted, gold))

        assert per_type["row count"]["precision"] == 0.0, "a false positive costs precision"
        assert per_type["row count"]["extracted"] == 1
        assert per_type["row count"]["recall"] is not None, "gold row-count claims still exist"

    def test_matched_pairs_carry_both_sides_for_audit(self):
        gold = load_gold(GOLD_CSV)
        row_count = next(c for c in gold if c.claim_type == "row count")
        extracted = [self._claim("CLM-9003", row_count.dataset, "row count", row_count.quote)]

        report = evaluate(extracted, gold)

        assert report.matched_claim_pairs == [("CLM-9003", row_count.claim_id)]
        assert len(report.matched_pairs) == 1

    def test_duplicate_quotes_match_two_gold_claims(self):
        """The multiset rule: one quote, two atomic gold claims, two extracted claims."""
        gold = load_gold(GOLD_CSV)
        shared = Counter((c.dataset, c.quote) for c in gold)
        (dataset, quote), copies = max(
            ((key, count) for key, count in shared.items() if count > 1),
            key=lambda item: item[1],
        )
        assert copies == 2
        pair = [c for c in gold if c.dataset == dataset and c.quote == quote]
        extracted = [
            self._claim(f"CLM-90{i:02d}", pair[0].dataset, pair[i].claim_type, pair[0].quote)
            for i in range(2)
        ]

        report = evaluate(extracted, gold)

        assert report.matched == 2, "one extracted claim must not consume both gold claims"
        assert report.matched_claim_pairs == [
            ("CLM-9000", pair[0].claim_id),
            ("CLM-9001", pair[1].claim_id),
        ]
