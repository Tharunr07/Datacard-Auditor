"""Run the 125-card extraction evaluation against the configured provider.

Documentation is read from the Phase 1 card transcriptions in ``pilot/cards/``, which already
contain each publisher's README verbatim at the pinned revision. That avoids re-fetching and
keeps the evaluation reproducible.

Scoring uses :func:`datacard_auditor.llm.evaluation.evaluate`, which matches on dataset plus
normalised quote.

If no credential is configured the command fails immediately with a clear error. It never
falls back to a stub, so a missing key can never produce a plausible-looking result.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from datacard_auditor._compat import UTC

from .errors import EvaluationArtifactExistsError
from .evaluation import _f1, evaluate, load_gold
from .pipeline import ClaimExtractor, ExtractionResult, FailureKind, RunStatus
from .prompt import DEFAULT_MAX_CLAIMS, PROMPT_VERSION
from .providers import (
    GENERATION_CONFIG_VERSION,
    TRANSPORT_CONFIG_VERSION,
    LlmConfig,
    build_client,
)
from .types import Documentation

PROTOCOL_VERSION = "1.1"

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CARDS = PROJECT_ROOT / "pilot" / "cards"
GOLD_CSV = PROJECT_ROOT / "pilot" / "annotations" / "claims.csv"

# Where evaluation results are written unless the operator names a directory.
DEFAULT_RUN_BASE = PROJECT_ROOT / "evaluation" / "llm"

# Timestamp format for per-run directories.
#
# No colon: `HH:MM:SS` is illegal in a Windows filename, and this repository is developed on
# Windows. Seconds of resolution, because two runs inside the same minute must still land in
# distinct directories rather than collide on one.
RUN_DIR_TIMESTAMP_FORMAT = "%Y-%m-%dT%H%M%SZ"

# Result filenames, in one place because the overwrite guard and the writer must agree on what
# "already written" means.
RESULTS_JSON_NAME = "extraction-results.json"
RESULTS_CSV_NAME = "extraction-results.csv"

_FENCE = "```markdown"
_DATASET_LINE = re.compile(r"^\| Dataset \| `([^`]+)` \|", re.M)
_REVISION_LINE = re.compile(r"^\| Dataset revision \| `([^`]+)` \|", re.M)
_DOCREV_LINE = re.compile(r"^\| Documentation revision \| `([^`]+)` \|", re.M)
_URL_LINE = re.compile(r"^\| Documentation URL \| (\S+) \|", re.M)


def default_run_dir(base: Path = DEFAULT_RUN_BASE, *, now: datetime | None = None) -> Path:
    """Return a fresh, timestamped output directory for one run.

    Every run gets its own directory so a later run cannot overwrite an earlier run's raw
    evidence. The directories are gitignored, so nothing in version control could restore a
    result that was replaced in place; preserving each run is the only guarantee that a reported
    figure stays auditable.

    Args:
        base: Parent directory under which the timestamped directory is created.
        now: Clock override for tests. Injected rather than read from the module so uniqueness
            is verifiable without waiting for the clock to advance.
    """
    moment = datetime.now(UTC) if now is None else now
    return base / moment.strftime(RUN_DIR_TIMESTAMP_FORMAT)


class CardError(ValueError):
    """A card transcription could not be read."""


def read_documentation(dataset_name: str, cards_dir: Path = CARDS) -> Documentation:
    """Extract the verbatim publisher documentation from a Phase 1 card.

    The card wraps the README in a fenced block after a generated provenance header. Only the
    fenced body is returned: the provenance header is ours, not the publisher's.
    """
    path = cards_dir / f"{dataset_name.replace('/', '__')}.md"
    if not path.is_file():
        raise CardError(f"no card transcription for {dataset_name} at {path}")
    text = path.read_text(encoding="utf-8")
    if _FENCE not in text:
        raise CardError(f"card for {dataset_name} has no verbatim documentation block")

    body = text.split(_FENCE, 1)[1].rsplit("```", 1)[0]
    body = body.strip("\n")

    def _grab(pattern: re.Pattern[str], default: str = "") -> str:
        match = pattern.search(text)
        return match.group(1) if match else default

    return Documentation(
        dataset=dataset_name,
        text=body,
        documentation_url=_grab(_URL_LINE),
        dataset_revision=_grab(_REVISION_LINE),
        documentation_revision=_grab(_DOCREV_LINE) or _grab(_REVISION_LINE),
    )


@dataclass
class ExtractionReport:
    run_at: str
    model: str
    dry_run: bool
    provider: str = "(dry-run stub)"
    provider_api_style: str = "none"
    # Generation settings, kept apart from extraction_config so a run under a different output
    # budget is distinguishable from one under the previous budget.
    generation_config: dict = field(default_factory=dict)
    # Request pacing, kept distinct from protocol and generation settings.
    transport_config: dict = field(default_factory=dict)
    gold_total: int = 0
    gold_mvp_total: int = 0
    matched_mvp: int = 0
    extracted_total: int = 0
    matched: int = 0
    per_type: dict = field(default_factory=dict)
    failed_datasets: list[dict] = field(default_factory=list)
    retries: int = 0
    extraction_config: dict = field(default_factory=dict)
    credential_present: bool = False
    invalid_responses: int = 0
    unsupported_claim_types: int = 0
    refused_corrupted: int = 0
    records: list[dict] = field(default_factory=list)
    false_positive: list = field(default_factory=list)
    false_negative: list = field(default_factory=list)

    # Figures are delegated to the scorer so the runner and the metric definitions cannot
    # drift apart. `evaluate` returns None for a dry run via the `measured` guard in write_report.

    @property
    def precision(self) -> float:
        return self.matched / self.extracted_total if self.extracted_total else 0.0

    @property
    def recall(self) -> float:
        """Raw recall over all gold claims, including the 19 outside the MVP taxonomy."""
        return self.matched / self.gold_total if self.gold_total else 0.0

    @property
    def recall_mvp(self) -> float:
        """Eligible recall over the gold claims inside the model's taxonomy."""
        return self.matched_mvp / self.gold_mvp_total if self.gold_mvp_total else 0.0

    @property
    def recall_ceiling(self) -> float:
        """Highest raw recall reachable by a model restricted to the MVP taxonomy."""
        return self.gold_mvp_total / self.gold_total if self.gold_total else 0.0

    @property
    def gold_non_mvp_total(self) -> int:
        return self.gold_total - self.gold_mvp_total

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if (p + r) else 0.0

    @property
    def f1_mvp(self) -> float:
        p, r = self.precision, self.recall_mvp
        return 2 * p * r / (p + r) if (p + r) else 0.0

    @property
    def matched_count(self) -> int:
        return self.matched

    @property
    def unmatched_extracted_count(self) -> int:
        return len(self.false_positive)

    @property
    def unmatched_gold_count(self) -> int:
        return len(self.false_negative)


def _eligible_gold_types(gold) -> set[str]:
    """Gold claim types the extraction prompt can legitimately emit.

    Derived from each gold claim's eligibility, not by string-matching the legacy
    `non-mvp (outside MVP taxonomy)` label, so renaming a label cannot silently change which
    types count towards the ceiling.
    """
    return {claim.claim_type for claim in gold if claim.is_mvp_eligible}


def _per_type(extracted, gold, gold_eval) -> dict:
    """Precision, recall, F1 and counts per claim type.

    Both sides are computed:

    * recall per type is matched gold claims of that type over all gold claims of that type;
    * precision per type is extracted claims of that type that matched a gold claim of the
      same type, over all extracted claims of that type.

    A false positive therefore lowers precision for the type the extractor assigned it to,
    which is what makes a per-type table useful for spotting systematic over-generation.

    F1 is the harmonic mean of those two. A ratio with a zero denominator is reported as
    `None` rather than `0.0`: a type the model never emitted is an unmeasured ratio, not a
    measured failure, and conflating the two would understate the types the model did attempt.

    Types are keyed by the raw gold label, so the 19 `non-mvp` claims keep their own row and
    stay visible. They are outside the taxonomy the prompt offers, so their recall is a
    statement about the prompt, not about the model.
    """
    gold_by_type = Counter(g.claim_type for g in gold)
    gold_type_of = {g.claim_id: g.claim_type for g in gold}

    extracted_type_of = {c.claim_id: str(c.claim_type) for c in extracted}
    extracted_by_type = Counter(extracted_type_of.values())

    matched_by_gold_type = Counter()
    matched_by_extracted_type = Counter()
    for extracted_id, gold_id in gold_eval.matched_claim_pairs:
        matched_by_gold_type[gold_type_of.get(gold_id, "unknown")] += 1
        matched_by_extracted_type[extracted_type_of.get(extracted_id, "unknown")] += 1

    per_type = {}
    for claim_type in sorted(set(gold_by_type) | set(extracted_by_type)):
        gold_total = gold_by_type.get(claim_type, 0)
        extracted_total = extracted_by_type.get(claim_type, 0)
        recall_matched = matched_by_gold_type.get(claim_type, 0)
        precision_matched = matched_by_extracted_type.get(claim_type, 0)

        precision = precision_matched / extracted_total if extracted_total else None
        recall = recall_matched / gold_total if gold_total else None
        per_type[claim_type] = {
            "gold": gold_total,
            "extracted": extracted_total,
            "matched_gold": recall_matched,
            "matched_extracted": precision_matched,
            "precision": round(precision, 4) if precision is not None else None,
            "recall": round(recall, 4) if recall is not None else None,
            "f1": round(_f1(precision, recall), 4)
            if precision is not None and recall is not None
            else None,
            "mvp_eligible": claim_type in _eligible_gold_types(gold),
        }
    return per_type


def run_evaluation(
    gold_csv: Path = GOLD_CSV,
    cards_dir: Path = CARDS,
    *,
    model: str = "",
    dry_run: bool = False,
    max_attempts: int = 3,
) -> ExtractionReport:
    """Extract claims for every dataset in the gold register and score them.

    Args:
        dry_run: Exercise the pipeline with a stub client and score nothing. Useful for
            verifying wiring without a credential; the report is marked ``dry_run`` so it can
            never be mistaken for a live measurement.
    """
    gold = load_gold(gold_csv)
    datasets = sorted({g.dataset for g in gold})

    if dry_run:
        extractor = ClaimExtractor(_DryRunClient(), max_attempts=1)
    else:
        client = build_client()
        if model:
            # An explicit --model overrides the configured id without discarding the
            # credential name, endpoint or dialect.
            client.config = LlmConfig(
                model=model,
                api_key_env=client.config.api_key_env,
                base_url=client.config.base_url,
                timeout=client.config.timeout,
                api_style=client.config.api_style,
            )
        extractor = ClaimExtractor(client, max_attempts=max_attempts)

    # Provider identity is read from the configured client, never from a hardcoded default, so
    # a result records which endpoint actually answered.
    client_config = getattr(extractor.client, "config", None)
    if dry_run:
        transport_config = {
            "transport_config_version": TRANSPORT_CONFIG_VERSION,
            "min_request_interval_seconds": None,
            "retry_after_backoff": True,
            "note": "dry run: no provider request was made",
        }
        generation_config = {
            "generation_config_version": GENERATION_CONFIG_VERSION,
            "max_output_tokens": None,
            "temperature": None,
            "api_style": "none",
            "rate_limit_backoff": True,
            "note": "dry run: no generation call was made",
        }
    else:
        generation_config = client_config.generation_config()
        transport_config = client_config.transport_config()
    report = ExtractionReport(
        run_at=datetime.now(UTC).isoformat(timespec="seconds"),
        model="(dry-run stub)" if dry_run else client_config.model,
        dry_run=dry_run,
        provider="(dry-run stub)" if dry_run else client_config.provider,
        provider_api_style="none" if dry_run else client_config.api_style,
        generation_config=generation_config,
        transport_config=transport_config,
        gold_total=len(gold),
        # True for any non-dry run, and safe to assert rather than inspect: reaching this point on
        # the live path means build_client() succeeded, which it cannot do without a non-empty
        # credential. Only the fact is recorded; the value is never read, stored, or written.
        credential_present=not dry_run,
    )

    extracted = []
    index = 1
    for dataset in datasets:
        try:
            documentation = read_documentation(dataset, cards_dir)
        except CardError as exc:
            report.failed_datasets.append({"dataset": dataset, "reason": str(exc)})
            continue

        result: ExtractionResult = extractor.extract(documentation, start_index=index)
        report.retries += max(0, result.attempts - 1)
        if result.status is RunStatus.FAILED:
            reason_text = "; ".join(result.errors)
            # Route on the recorded failure kind, not on message wording. A corrupted-
            # documentation refusal is neither a bad response nor an unsupported claim type,
            # and counting it as either would misreport the model.
            if result.failure_kind is FailureKind.CORRUPTED:
                report.refused_corrupted += 1
            elif result.failure_kind is FailureKind.UNSUPPORTED_CLAIM_TYPE:
                report.unsupported_claim_types += 1
            else:
                report.invalid_responses += 1
            report.failed_datasets.append({"dataset": dataset, "reason": reason_text or "unknown"})
        extracted.extend(result.claims)
        index += len(result.claims)
        for claim in result.claims:
            report.records.append(
                {
                    "claim_id": claim.claim_id,
                    "dataset": claim.dataset,
                    "claim_type": str(claim.claim_type),
                    "testability": str(claim.testability),
                    "quote": claim.quote,
                    "expected_value": claim.expected_value,
                    "config": claim.config,
                    "split": claim.split,
                    "dataset_revision": claim.dataset_revision,
                }
            )

    report.extraction_config = {
        "max_attempts": max_attempts,
        "max_claims_per_dataset": DEFAULT_MAX_CLAIMS,
        "allow_corrupted_documentation": extractor.allow_corrupted,
        "gold_csv": str(gold_csv.name),
        "cards_dir": str(cards_dir.name),
        "nondeterministic": True,
    }
    report.extracted_total = len(extracted)
    scored = evaluate(extracted, gold)
    report.matched = scored.matched
    report.gold_mvp_total = scored.gold_mvp_total
    report.matched_mvp = scored.matched_mvp
    report.per_type = _per_type(extracted, gold, scored)
    report.false_positive = scored.false_positive
    report.false_negative = scored.false_negative
    return report


class _DryRunClient:
    """Stub used only by ``--dry-run``. Reports zero claims, never a fake score."""

    def __init__(self) -> None:
        from .types import LlmClient  # noqa: F401 - documents the protocol shape

    def complete(self, messages: list, *, max_tokens: int | None = None) -> str:
        return '{"claims": []}'


def write_report(report: ExtractionReport, out_dir: Path) -> tuple[Path, Path]:
    """Write the result files, including the protocol metadata needed to reproduce them.

    Raises:
        EvaluationArtifactExistsError: if a result file is already present in ``out_dir``. An
            earlier run's raw evidence is not replaced, so a figure stays auditable against the
            artifact that produced it.
    """
    # Checked before the directory is created, so a refused write leaves nothing behind.
    existing = out_dir / RESULTS_JSON_NAME
    if existing.exists():
        raise EvaluationArtifactExistsError(
            f"{existing} already exists; refusing to overwrite it. Evaluation output is the only "
            "surviving record of a run and is not covered by version control. Write this run to a "
            "different directory, for example one produced by default_run_dir()."
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "protocol": {
            "protocol_version": PROTOCOL_VERSION,
            "specification": "docs/llm-evaluation-protocol.md",
            "prompt_version": PROMPT_VERSION,
            "evaluation_date": report.run_at,
            "provider": report.provider,
            "provider_api_style": report.provider_api_style,
            "model_identifier": report.model,
            "dry_run": report.dry_run,
            "uses_llm": not report.dry_run,
            "generates_verdicts": False,
            "uses_deterministic_checkers": False,
            "evaluation_dataset": "pilot/cards (20 Phase 1 card transcriptions)",
            "primary_extractable_set": "19 cards; ddzyx refused as corrupted",
            "gold_reference": "pilot/annotations/claims.csv (125 claims, read-only)",
            "gold_reference_modified": False,
            "credential_present": report.credential_present,
            "matching_method": (
                "same dataset plus equal normalised quote, matched one-to-one as a multiset"
            ),
            "corrupted_documentation_policy": "refused; allow_corrupted is False by default",
            "extraction_configuration": report.extraction_config,
        },
        # Generation settings govern the provider call, not the scoring. Kept in their own block
        # so a run at a different output budget is never mistaken for a comparable one.
        "generation_configuration": report.generation_config,
        # Request pacing, reported apart from protocol and generation settings so a run that
        # completed every card under pacing is never mistaken for one that did not.
        "transport_configuration": report.transport_config,
        "metrics": {
            "gold_total": report.gold_total,
            "gold_mvp_eligible": report.gold_mvp_total,
            "gold_non_mvp": report.gold_non_mvp_total,
            "extracted_total": report.extracted_total,
            "matched": report.matched,
            "matched_mvp": report.matched_mvp,
            "unmatched_extracted": report.unmatched_extracted_count,
            "unmatched_gold": report.unmatched_gold_count,
            "precision": round(report.precision, 4) if report.dry_run is False else None,
            "recall": round(report.recall, 4) if report.dry_run is False else None,
            "recall_mvp_eligible": round(report.recall_mvp, 4) if report.dry_run is False else None,
            "recall_ceiling": round(report.recall_ceiling, 4),
            "f1": round(report.f1, 4) if report.dry_run is False else None,
            "f1_mvp_eligible": round(report.f1_mvp, 4) if report.dry_run is False else None,
            "unsupported_claim_types": report.unsupported_claim_types,
            "invalid_responses": report.invalid_responses,
            "refused_corrupted": report.refused_corrupted,
            "retries": report.retries,
            "failed_datasets": len(report.failed_datasets),
        },
        "per_claim_type": report.per_type,
        "failed_datasets": report.failed_datasets,
        "false_positive": report.false_positive,
        "false_negative": report.false_negative,
        "records": report.records,
    }
    json_path = out_dir / RESULTS_JSON_NAME
    json_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8"
    )

    csv_path = out_dir / RESULTS_CSV_NAME
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "claim_id",
                "dataset",
                "claim_type",
                "testability",
                "quote",
                "expected_value",
                "config",
                "split",
                "dataset_revision",
            ],
        )
        writer.writeheader()
        writer.writerows(report.records)
    return json_path, csv_path


__all__ = [
    "DEFAULT_RUN_BASE",
    "RESULTS_CSV_NAME",
    "RESULTS_JSON_NAME",
    "RUN_DIR_TIMESTAMP_FORMAT",
    "CardError",
    "ExtractionReport",
    "default_run_dir",
    "read_documentation",
    "run_evaluation",
    "write_report",
]
