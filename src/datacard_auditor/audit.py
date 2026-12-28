"""Audit path from LLM-extracted claims to deterministic verdicts.

The model's only job is extraction. Every label it emits is validated, and for a
claim a deterministic checker can adjudicate its verification labels are treated
as **advisory**: the checker decides whether a comparison is possible and
:mod:`datacard_auditor.verdict.mapping` decides the verdict. A model therefore
cannot use ``testable``, ``ambiguous``, ``cannot-verify`` or ``approximate`` to
bypass, suppress or override an independent result.

The model never receives a table, a checker result, an observed value or a
verdict: :func:`audit_extracted_claims` passes documentation to extraction and
the table only to verification afterwards.

This module lives outside the ``llm`` package on purpose: the LLM package is
forbidden from importing checkers or verdicts, and that boundary is enforced by
tests. Orchestration may depend on both; extraction may not.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime

from datacard_auditor._compat import UTC
from datacard_auditor.checkers.base import ScanPolicy, Table
from datacard_auditor.checkers.registry import checker_for
from datacard_auditor.llm.pipeline import ClaimExtractor, RunStatus
from datacard_auditor.llm.types import Documentation, LlmClient
from datacard_auditor.schema import (
    Approximation,
    Claim,
    Testability,
    infer_approximation,
)
from datacard_auditor.verification import ClaimVerification, verify_claim

#: Fields the model emits that a reader could mistake for verdict authority.
VERDICT_AFFECTING_LABELS: tuple[str, ...] = ("testability", "approximation")


@dataclass(frozen=True)
class LabelDecision:
    """What was done with one model label, and why."""

    field: str
    stated: str
    used: str
    rule: str
    review_required: bool = False

    def to_record(self) -> dict:
        return {
            "field": self.field,
            "stated": self.stated,
            "used": self.used,
            "rule": self.rule,
            "review_required": self.review_required,
        }


@dataclass(frozen=True)
class NormalisedClaim:
    """A claim with model labels normalised for deterministic verification."""

    claim: Claim
    decisions: tuple[LabelDecision, ...]

    @property
    def review_required(self) -> bool:
        return any(decision.review_required for decision in self.decisions)


def normalise_claim_labels(claim: Claim) -> NormalisedClaim:
    """Validate and normalise the labels that could affect a verdict.

    ``testability``
        Kept only when no checker exists for the claim. Otherwise it is advisory:
        the claim is verified as ``testable`` because the checker itself reports
        ``INCONCLUSIVE``/``NOT_APPLICABLE`` when comparison is impossible. A
        non-testable label is recorded and flagged for review, never obeyed.
    ``approximation``
        Corroborated against the claim text with the same rule the register
        migration uses. An uncorroborated ``approximate`` is normalised to
        ``exact``; a hedge the model failed to mark is normalised to
        ``approximate``, because strict comparison cannot settle it.
    """
    decisions: list[LabelDecision] = []
    updates: dict = {}
    has_checker = checker_for(claim) is not None

    stated_testability = claim.testability
    if has_checker:
        used_testability = Testability.TESTABLE
        if stated_testability is Testability.TESTABLE:
            rule = "kept: a deterministic checker is dispatched"
            review = False
        else:
            rule = (
                "advisory only: a deterministic checker exists, so this label cannot "
                "suppress or downgrade its result"
            )
            review = True
    else:
        used_testability = stated_testability
        rule = "retained: no deterministic checker exists, so no positive verdict is possible"
        review = stated_testability is Testability.TESTABLE
    if used_testability is not stated_testability:
        updates["testability"] = used_testability
    decisions.append(
        LabelDecision(
            field="testability",
            stated=stated_testability.value,
            used=used_testability.value,
            rule=rule,
            review_required=review,
        )
    )

    stated_approximation = claim.approximation
    # Corroborate from the expected value and the verbatim quote only. `notes` is
    # model-authored free text, so letting it say "approx" would give the model a
    # side channel to force AMBIGUOUS.
    corroborated = infer_approximation(
        claim.expected_value,
        quote=claim.quote,
        claim_type=claim.claim_type,
    )
    if stated_approximation is Approximation.APPROXIMATE and corroborated is Approximation.EXACT:
        used_approximation = Approximation.EXACT
        rule = "normalized: neither the expected value nor the quote hedges or states an interval"
        review = True
    elif stated_approximation is Approximation.EXACT and corroborated is Approximation.APPROXIMATE:
        used_approximation = Approximation.APPROXIMATE
        rule = (
            "normalized: the claim text hedges or states an interval, so strict comparison "
            "cannot settle it"
        )
        review = False
    else:
        used_approximation = stated_approximation
        rule = "kept: consistent with the claim text"
        review = False
    if used_approximation is not stated_approximation:
        updates["approximation"] = used_approximation
    decisions.append(
        LabelDecision(
            field="approximation",
            stated=stated_approximation.value,
            used=used_approximation.value,
            rule=rule,
            review_required=review,
        )
    )

    normalised = replace(claim, **updates) if updates else claim
    return NormalisedClaim(claim=normalised, decisions=tuple(decisions))


def _claim_record(
    original: Claim, normalised: NormalisedClaim, verification: ClaimVerification
) -> dict:
    verdict = verification.verdict
    return {
        "claim_id": original.claim_id,
        "dataset": original.dataset,
        "claim_type": original.claim_type.value,
        "quote": original.quote,
        "doc_location": original.doc_location,
        # The model's own label is recorded verbatim; what verification used is in
        # label_decisions, so a reader can see the difference.
        "testability": original.testability.value,
        "referenced_column": original.referenced_column,
        "expected_value": original.expected_value,
        "observed_value": verdict.observed_value,
        "verdict": verdict.verdict.value,
        "checker": verdict.checker.checker_id,
        "reason": verdict.reason,
        "evidence": [
            {
                "source": item.source_url,
                "retrieved_on": item.retrieved_on.isoformat(),
                "quote": item.quote,
            }
            for item in verdict.evidence
        ],
        "label_decisions": [decision.to_record() for decision in normalised.decisions],
        "review_required": normalised.review_required,
    }


def audit_extracted_claims(
    documentation: Documentation,
    table: Table,
    *,
    client: LlmClient,
    max_attempts: int = 3,
    claim_id_prefix: str = "LLM",
    evaluated_at: datetime | None = None,
    policy: ScanPolicy | None = None,
) -> dict:
    """Extract claims from documentation, then verify each one independently.

    Extraction sees ``documentation`` only. ``table`` is used afterwards by the
    deterministic checkers and is never part of a model message.

    Returns an audit record with per-claim verdicts, label decisions, rejected
    claims, and a summary. An extraction failure returns a record with status
    ``extraction_failed`` rather than raising, so an audit endpoint always
    answers with what actually happened.
    """
    moment = evaluated_at or datetime.now(UTC)
    extractor = ClaimExtractor(client, max_attempts=max_attempts)
    extraction = extractor.extract(
        documentation,
        claim_id_prefix=claim_id_prefix,
        isolate_claim_failures=True,
    )

    records = []
    by_verdict: dict[str, int] = {}
    for claim in extraction.claims:
        normalised = normalise_claim_labels(claim)
        verification = verify_claim(
            normalised.claim,
            table,
            evaluated_at=moment,
            policy=policy,
            documentation_url=documentation.documentation_url,
        )
        records.append(_claim_record(claim, normalised, verification))
        key = verification.verdict.verdict.value
        by_verdict[key] = by_verdict.get(key, 0) + 1

    return {
        "dataset": documentation.dataset,
        "method": "llm+deterministic",
        "status": "completed" if extraction.status is RunStatus.OK else "extraction_failed",
        "created_at": moment.isoformat(timespec="seconds"),
        "extraction": {
            "status": extraction.status.value,
            "attempts": extraction.attempts,
            "failure_kind": extraction.failure_kind.value,
            "errors": list(extraction.errors),
            "rejected": list(extraction.rejected),
            "claim_count": extraction.claim_count,
        },
        "summary": {"total": len(records), "by_verdict": by_verdict},
        "claims": records,
    }


__all__ = [
    "VERDICT_AFFECTING_LABELS",
    "LabelDecision",
    "NormalisedClaim",
    "audit_extracted_claims",
    "normalise_claim_labels",
]
