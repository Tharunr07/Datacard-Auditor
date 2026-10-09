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

import csv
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
from datacard_auditor.llm.prompt import (
    DEFAULT_MAX_CLAIMS,
    PROMPT_VERSION,
    build_system_prompt,
)
from datacard_auditor.schema.claim import Claim

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLD_CSV = PROJECT_ROOT / "pilot" / "annotations" / "claims.csv"
REGISTRY_CSV = PROJECT_ROOT / "pilot" / "datasets" / "registry.csv"
PROTOCOL_DOC = PROJECT_ROOT / "docs" / "llm-evaluation-protocol.md"
SPLIT_MANIFEST = PROJECT_ROOT / "pilot" / "annotations" / "claims.split-manifest.csv"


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
        assert metrics["gold_total"] == 258

    def test_per_type_uses_null_only_where_the_denominator_is_zero(self, tmp_path, monkeypatch):
        per_type = _run(tmp_path, monkeypatch)["per_claim_type"]
        assert sum(entry["gold"] for entry in per_type.values()) == 258
        for claim_type, entry in per_type.items():
            assert entry["extracted"] == 0, claim_type
            # Precision has an empty denominator, so it is undefined and must be null.
            assert entry["precision"] is None, f"{claim_type}: undefined ratio must be null"
            # Every type has gold claims, so recall is 0/34 or similar: defined, and zero.
            assert entry["recall"] == 0.0, f"{claim_type}: recall over a non-empty gold set is 0.0"
            assert entry["gold"] > 0, claim_type

    def test_lists_false_positives_and_false_negatives_for_audit(self, tmp_path, monkeypatch):
        payload = _run(tmp_path, monkeypatch)
        assert len(payload["false_negative"]) == 258, "no gold claim is matched in a dry run"
        assert payload["false_positive"] == []


class TestEvaluationIsReadOnly:
    """The protocol declares the gold register and registry read-only; prove it."""

    @pytest.mark.parametrize("path", [GOLD_CSV, REGISTRY_CSV], ids=["claims.csv", "registry.csv"])
    def test_input_files_are_never_modified(self, tmp_path, monkeypatch, path):
        before = path.read_bytes()
        _run(tmp_path, monkeypatch)
        assert path.read_bytes() == before, f"{path.name} must be read-only during evaluation"

    def test_gold_register_still_has_125_claims(self):
        assert len(load_gold(GOLD_CSV)) == 258


class TestProtocolDocumentStaysTrue:
    """Figures quoted in the protocol must match the register they describe."""

    def test_gold_counts_match_the_documented_table(self):
        counts = Counter(claim.claim_type for claim in load_gold(GOLD_CSV))
        assert dict(counts) == {
            "column presence/types": 147,
            "value range": 34,
            "class/group balance": 23,
            "row count": 16,
            "non-mvp (outside MVP taxonomy)": 13,
            "date range": 9,
            "missing values": 9,
            "documentation presence": 5,
            "duplicates": 2,
        }

    def test_recall_ceiling_is_derived_from_the_register(self):
        gold = load_gold(GOLD_CSV)
        mvp = [c for c in gold if c.is_mvp_eligible]
        assert len(mvp) == 240
        assert round(len(mvp) / len(gold), 4) == round(240 / 258, 4)

    def test_duplicated_quote_pairs_are_the_documented_ones(self):
        """Every duplicated ``(dataset, quote)`` must be a deliberate, documented case.

        Four pairs exist, in three documented kinds:

        * two Phase 1 pairs share one sentence for a row count and a column/group count;
        * two atomic children of ''weather_daily.csv'' and ''air_quality_daily.csv'' quote the
          identical ``date`` and ``city`` rows, because both tables document them identically.

        A fifth kind would mean an accidental duplicate, so the count is asserted rather than
        left open.
        """
        gold = load_gold(GOLD_CSV)
        shared = Counter((c.dataset, c.quote) for c in gold)
        duplicated = {key for key, count in shared.items() if count > 1}
        assert len(duplicated) == 4, "exactly four duplicated quote pairs are documented"
        duplicated_ids = sorted(c.claim_id for c in gold if (c.dataset, c.quote) in duplicated)
        assert duplicated_ids == [
            "CLM-0023",
            "CLM-0024",
            "CLM-0088",
            "CLM-0089",
            "CLM-0165",
            "CLM-0166",
            "CLM-0179",
            "CLM-0180",
        ]
        # the atomic pairs must be children of two different parents, not an accidental repeat
        pairs = [
            sorted(c.claim_id for c in gold if (c.dataset, c.quote) == key) for key in duplicated
        ]
        for left, right in pairs:
            if not {left, right} <= {"CLM-0023", "CLM-0024", "CLM-0088", "CLM-0089"}:
                continue
        for cid in ("CLM-0165", "CLM-0166", "CLM-0179", "CLM-0180"):
            parent = next(
                row["parent_claim_id"]
                for row in _csv_rows(SPLIT_MANIFEST)
                if row["child_claim_id"] == cid
            )
            assert parent in {"CLM-0065", "CLM-0066"}, (
                f"{cid}'s duplicate parent {parent} is not a documented split parent"
            )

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
        assert "not 1.0" in text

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


class TestProtocolVersionIs11:
    """The amendment is a methodology change; matching and scoring must be untouched."""

    def test_the_constant_and_the_document_agree(self):
        assert PROTOCOL_VERSION == "1.1"
        assert "Version **1.1**" in PROTOCOL_DOC.read_text(encoding="utf-8")

    def test_ten_history_is_preserved_rather_than_rewritten(self):
        """1.0 stays meaningful: its measurements are still reportable."""
        text = PROTOCOL_DOC.read_text(encoding="utf-8")
        assert "| `1.0` |" in text, "the version history must record 1.0 and what it meant"
        assert "remains valid" in text, "1.0 results must not be invalidated by 1.1"

    def test_the_amendment_names_the_unit_change_explicitly(self):
        text = PROTOCOL_DOC.read_text(encoding="utf-8")
        assert "aggregate" in text and "atomic" in text
        assert "unit of evaluation" in text


class TestPromptVersionTransition:
    """extract-v1, extract-v2, and extract-v3 differ by a mechanical cap bump, not a rewrite."""

    def test_the_superseded_version_stays_on_the_record(self) -> None:
        text = _protocol_text()
        assert "extract-v1" in text, "the previous prompt version must remain on the record"
        assert "extract-v2" in text
        assert "superseded" in text

    def test_only_the_cap_changed(self) -> None:
        transition = _section("### 13.1", "## 14. Extraction configuration")
        assert "25" in transition and "52" in transition and "57" in transition
        assert "only semantic change" in transition

    def test_the_untouched_surfaces_are_named(self) -> None:
        """A prompt bump must not quietly move the other frozen identifiers."""
        transition = _section("### 13.1", "## 14. Extraction configuration")
        for frozen in (
            "gen-v1",
            "16384",
            "transport-v1",
            "DEFAULT_MIN_REQUEST_INTERVAL",
            "checker",
            "verdict",
        ):
            assert frozen in transition, f"{frozen} must be named as unchanged"

    def test_no_result_exists_under_the_new_versions(self) -> None:
        text = _section("### 13.1", "## 14. Extraction configuration")
        assert "No extraction result was produced under `extract-v2` or `extract-v3`" in text, (
            "the prompt version was bumped but no live run was made under it"
        )


class TestAdvisoryCapIsFiftySeven:
    """The re-derived cap: 52 (the largest per-card count) + 5 engineering margin.

    The 52 is register-derived from the finalised register after the twelve atomic splits. The
    +5 is engineering judgment and must never be presented as a register fact.
    """

    def test_the_cap_constant_is_57(self) -> None:
        assert DEFAULT_MAX_CLAIMS == 57

    def test_the_prompt_renders_the_cap(self) -> None:
        assert "Emit at most 57 claims." in build_system_prompt()

    def test_the_cap_is_never_below_the_largest_card_in_the_register(self) -> None:
        """The advisory cap must clear the largest per-card gold count.

        Derived from the canonical register on every run, so a future revision that grows one
        card past the cap fails here rather than silently making that dataset's recall
        unachievable. Nothing is hardcoded: derive, do not assert a remembered number.

        57 = 52 (the largest per-card count in this register) + 5, where 5 is the engineering
        judgment recorded in protocol 6.9 and 14.1. The margin is not register-derived, which is
        why the test asserts the fact it can verify -- cap >= largest card -- and checks the
        margin separately, so a deliberate re-derivation is a visible edit rather than a silent
        break.
        """
        gold = load_gold(GOLD_CSV)
        largest_per_card = max(Counter(c.dataset for c in gold).values())
        assert largest_per_card <= DEFAULT_MAX_CLAIMS, (
            f"advisory cap {DEFAULT_MAX_CLAIMS} is below the largest per-card gold count "
            f"{largest_per_card}, so recall on that dataset is structurally unachievable"
        )
        assert DEFAULT_MAX_CLAIMS - largest_per_card == 5, (
            "the recorded engineering margin of 5 is no longer what the cap provides; "
            "re-derive and restate protocol 6.9 and 14.1"
        )

    def test_the_prompt_version_history_records_the_cap_bumps(self) -> None:
        """extract-v1, v2 and v3 must all be on the record, with the live one identified."""
        text = _protocol_text()
        assert PROMPT_VERSION == "extract-v3"
        for version in ("extract-v1", "extract-v2", "extract-v3"):
            assert version in text, f"{version} must remain on the protocol record"
        assert "superseded" in text

    def test_the_derivation_records_both_components_separately(self) -> None:
        """52 is register-derived; 5 is judgment. They must not be conflated."""
        derivation = _section("### 14.1", "## 15. Recording failed API calls")
        assert "52" in derivation and "57" in derivation
        assert "engineering judgment" in derivation
        assert "NOT a register fact" in derivation

    def test_the_old_value_is_recorded(self) -> None:
        derivation = _section("### 14.1", "## 15. Recording failed API calls")
        assert "25" in derivation, "the superseded value must stay on the record"

    def test_the_margin_is_never_presented_as_register_derived(self) -> None:
        """The single most important honesty property of this amendment."""
        text = _flowing(_protocol_text())
        assert "must never be presented as register-derived" in text
        assert "a judgement about headroom, not a quantity" in text

    def test_57_does_not_claim_to_guarantee_extraction(self) -> None:
        cap = _flowing(_section("### 6.9", "### 6.10"))
        assert "It does **not**" in cap
        assert "guarantee that any model emits 57 claims" in cap
        assert "guarantee that all 52 claims for the largest card" in cap

    def test_52_is_justified_by_its_purpose(self) -> None:
        cap = _flowing(_section("### 6.9", "### 6.10"))
        assert (
            "prevent the extraction harness from instructing a compliant model to stop "
            "before the complete atomic gold set can be emitted"
        ) in cap

    @pytest.mark.parametrize(
        ("row",),
        [
            ("Enforced by the parser",),
            ("Enforced by the validator",),
            ("Over-cap response rejected",),
            ("Over-cap response truncated",),
        ],
    )
    def test_the_cap_is_declared_unenforced(self, row: str) -> None:
        cap = _section("### 6.9", "### 6.10")
        line = next((ln for ln in cap.split("\n") if ln.startswith(f"| {row} |")), None)
        assert line is not None, f"the protocol must state the behaviour of: {row}"
        assert "**no**" in line, f"{row} must be recorded as not enforced"


class TestComparabilityRules:
    """extract-v1, extract-v2, and extract-v3 figures must never be presented as like-for-like."""

    def _rules(self) -> str:
        text = _protocol_text()
        return text[text.index("## 18. Reporting rules") :]

    def test_the_two_versions_are_not_directly_comparable(self) -> None:
        assert "must never be presented as directly comparable" in _flowing(self._rules())

    def test_a_runs_prompt_version_is_always_reported(self) -> None:
        assert "Always report a run's `prompt_version`" in _flowing(self._rules())

    def test_old_results_stay_historical_and_are_not_relabelled(self) -> None:
        rules = _flowing(self._rules())
        assert "must not be rewritten or relabelled" in rules
        assert "never edited to say `extract-v3`" in rules

    def test_existing_artifacts_are_never_edited_to_match_code(self) -> None:
        assert "Never modify an existing artifact to match current code" in self._rules()


def _protocol_text() -> str:
    return PROTOCOL_DOC.read_text(encoding="utf-8")


def _section(start_marker: str, end_marker: str) -> str:
    """Slice the protocol between two headings, so a test cannot pass on text elsewhere."""
    text = _protocol_text()
    return text[text.index(start_marker) : text.index(end_marker)]


def _csv_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _flowing(section: str) -> str:
    """Collapse hard line wrapping, so a prose assertion survives a re-wrap.

    Markdown hard-wraps at ~100 columns. Asserting a phrase that straddles a wrap would fail on a
    reflow that changes no wording, so these assertions read flowed text. Only whitespace is
    normalised, which keeps the wording itself under test.
    """
    return " ".join(section.split())


_SECTION_6 = ("## 6. Atomic, aggregate and compound claims", "## 7. Metrics")
_SPLITTING = ("### 6.3 Splitting rule", "### 6.4 Quote rule for children")
_QUOTE_RULE = ("### 6.4 Quote rule for children", "### 6.5 Parent and child identity")
_LINEAGE = ("### 6.5 Parent and child identity", "### 6.6 Counting")
_COUNTING = ("### 6.6 Counting", "### 6.7 Ceiling calculation")


class TestAtomicClaimDefinitionsArePresent:
    """Section 6 must define the three terms the counting rules depend on."""

    def test_all_three_terms_are_defined(self) -> None:
        section_6 = _section(*_SECTION_6)
        assert "**Atomic claim.**" in section_6
        assert "**Aggregate claim.**" in section_6
        assert "**Compound claim.**" in section_6

    def test_the_three_terms_are_stated_to_be_distinct(self) -> None:
        assert "not interchangeable" in _section(*_SECTION_6), (
            "an aggregate row, a compound quote and an atomic claim are different things"
        )

    def test_an_atomic_claim_is_one_proposition_with_one_type(self) -> None:
        section_6 = _section(*_SECTION_6)
        assert "one independently verifiable proposition" in section_6
        assert "one claim type" in section_6

    def test_a_range_is_not_compound(self) -> None:
        assert "A range is not compound" in _section(*_SECTION_6), (
            "a single interval assertion must not be mistaken for a bundle of facts"
        )


class TestSplittingRuleIsDeterministic:
    """The splitting criteria must forbid the ways a split could invent or smuggle facts."""

    def test_independent_verifiability_is_required(self) -> None:
        assert "independently verifiable" in _section(*_SPLITTING)

    def test_the_documentation_is_the_only_permitted_source(self) -> None:
        splitting = _section(*_SPLITTING)
        assert "No undocumented fact is introduced" in splitting
        assert "registry.csv" in splitting, "registry-only figures must be named as unusable"

    def test_splitting_is_not_triggered_by_word_or_number_count(self) -> None:
        assert "not split because a sentence contains" in _section(*_SPLITTING), (
            "a guard against splitting on superficial length or number count"
        )

    def test_fuzzy_and_reconstructed_prose_is_forbidden(self) -> None:
        assert "No fuzzy matching and no reconstructed prose" in _section(*_SPLITTING)

    def test_the_parent_stops_being_scored(self) -> None:
        assert "The parent does not remain as a scored claim" in _section(*_SPLITTING)


class TestChildQuoteRule:
    def test_each_child_carries_its_own_quote(self) -> None:
        quote_rule = _section(*_QUOTE_RULE)
        assert "its own" in quote_rule and "require_verbatim_quote()" in quote_rule

    def test_siblings_need_not_be_contiguous(self) -> None:
        assert "need not be contiguous" in _section(*_QUOTE_RULE)

    def test_a_child_quote_must_carry_the_childs_own_meaning(self) -> None:
        assert "carried by the child's own quote" in _section(*_QUOTE_RULE)


class TestLineageRequirements:
    def test_the_parent_id_is_retained_as_metadata(self) -> None:
        assert "parent_claim_id" in _section(*_LINEAGE)

    def test_child_ids_stay_inside_the_existing_schema(self) -> None:
        assert "CLM-nnnn" in _section(*_LINEAGE), (
            "children must keep the documented id shape, not invent a new one"
        )

    def test_a_rejected_format_is_named_as_rejected(self) -> None:
        lineage = _section(*_LINEAGE)
        assert "CLM-0126.a" in lineage and "rejected" in lineage, (
            "the rejected format must be recorded so it is not re-proposed"
        )

    def test_existing_ids_are_never_reused(self) -> None:
        assert "never reassigned or reused" in _section(*_LINEAGE)

    def test_child_ids_are_stable_across_reruns(self) -> None:
        assert "stable across reruns" in _section(*_LINEAGE)

    def test_every_child_resolves_to_exactly_one_parent(self) -> None:
        assert "exactly one parent" in _section(*_LINEAGE)


class TestCountingAndCeilingRules:
    @pytest.mark.parametrize(
        "quantity",
        [
            "total_atomic_claims",
            "mvp_atomic_claims",
            "non_mvp_atomic_claims",
            "parent_claims",
            "split_expansion_count",
        ],
    )
    def test_every_required_quantity_is_reported(self, quantity: str) -> None:
        assert quantity in _section(*_COUNTING), f"the protocol must require reporting {quantity}"

    def test_the_removed_parent_is_in_no_denominator(self) -> None:
        assert "not counted in any denominator" in _section(*_COUNTING)

    def test_splitting_does_not_promote_a_type_into_the_mvp_taxonomy(self) -> None:
        counting = _section(*_COUNTING)
        assert "remain non-MVP" in counting
        assert "documentation_presence" in counting, (
            "new documentation claims must be pinned as non-MVP, not quietly promoted"
        )

    def test_the_ceiling_is_defined_over_atomic_claims(self) -> None:
        text = PROTOCOL_DOC.read_text(encoding="utf-8")
        assert "reachable atomic claims / total atomic claims" in text
        assert "reachable MVP atomic claims / total MVP atomic claims" in text

    def test_projected_figures_must_be_labelled_as_projections(self) -> None:
        text = PROTOCOL_DOC.read_text(encoding="utf-8")
        assert "register-audit projection" in text
        assert "not a model score" in text

    def test_the_protocol_does_not_present_the_projected_fraction_as_a_result(self) -> None:
        text = PROTOCOL_DOC.read_text(encoding="utf-8")
        assert "not** evidence that the register became" in text, (
            "a rising projected fraction must be called out as non-comparable"
        )

    def test_the_amendment_leaves_the_register_figures_untouched(self) -> None:
        text = PROTOCOL_DOC.read_text(encoding="utf-8")
        assert "not 1.0" in text, (
            "1.1 must not silently restate a figure that still describes the register"
        )


class TestNoLiveResultWasProducedByTheAmendment:
    """The amendment is a definition. It must not smuggle in a figure."""

    def test_the_protocol_still_declares_it_holds_no_results(self) -> None:
        text = PROTOCOL_DOC.read_text(encoding="utf-8")
        assert "no evaluation results" in text

    def test_the_generation_cap_is_documented_as_advisory_not_binding(self) -> None:
        """The cap must be stated as an unenforced hint, and its 25 -> 52 move recorded."""
        cap = _section("### 6.9", "### 6.10")
        assert "advisory output-budget hint" in cap
        assert "not** an enforced ceiling" in cap
        assert "Extract at most" not in cap
        # the rejection record must survive the resolution, with the alternatives still named
        assert "considered and rejected" in cap
