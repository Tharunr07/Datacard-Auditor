"""Mapping from checker outcome to the four project verdicts.

A verdict is a claim about the relationship between what a publisher stated and what a
checker observed. This module is the only place that relationship is decided.

The mapping is deliberately conservative. It never promotes an observation to a verdict about
truth unless the evidence actually supports one:

* a partial scan cannot CONFIRM anything;
* an approximate claim cannot be CONFIRMED or CONTRADICTED by strict comparison;
* uncertainty about ``config`` or ``split`` cannot become a CONTRADICTION;
* an unrecognised reason defaults to CANNOT VERIFY rather than guessing.

Every verdict records which rule fired, alongside the checker's evidence and the checker's own
reason, so a reader can retrace the decision.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from datacard_auditor._compat import UTC, StrEnum
from datacard_auditor.checkers.base import CheckResult, Outcome, ScanReport
from datacard_auditor.schema import (
    TAXONOMY_VERSION,
    Approximation,
    CheckerRef,
    Claim,
    Evidence,
    SchemaError,
    Testability,
    Verdict,
    VerdictStatus,
)

# Outcomes produced by the integration run that are not members of the checker's Outcome enum.
NON_OUTCOME_CATEGORIES = frozenset(
    {"no_checker", "dataset_not_downloaded", "checker_error", "table_load_error"}
)


class MappingRule(StrEnum):
    """Which rule produced a verdict. Recorded on the verdict for auditability."""

    SUPPORTED_EXACT_FULL_SCAN = "supported_exact_full_scan"
    SUPPORTED_CLAIM_AMBIGUOUS = "supported_but_claim_ambiguous"
    SUPPORTED_APPROXIMATE = "supported_but_claim_approximate"
    SUPPORTED_SCAN_INCOMPLETE = "supported_but_scan_incomplete"
    SUPPORTED_CLAIM_UNVERIFIABLE = "supported_but_claim_unverifiable"

    CONTRADICTED_EXACT = "contradicted_exact"
    CONTRADICTED_APPROXIMATE = "contradicted_but_claim_approximate"
    CONTRADICTED_SCOPE_AMBIGUOUS = "contradicted_but_scope_ambiguous"
    CONTRADICTED_CLAIM_UNVERIFIABLE = "contradicted_but_claim_unverifiable"

    INCONCLUSIVE_AMBIGUOUS_INTERPRETATION = "inconclusive_ambiguous_interpretation"
    INCONCLUSIVE_INSUFFICIENT_EVIDENCE = "inconclusive_insufficient_evidence"
    INCONCLUSIVE_DEFAULT_UNCLASSIFIED = "inconclusive_default_unclassified"

    NOT_APPLICABLE_NO_TARGET = "not_applicable_no_target"
    NO_CHECKER_AVAILABLE = "no_checker_available"
    NOT_EVALUATED = "not_evaluated"


# Reasons that mean the claim itself admits more than one reading.
AMBIGUITY_MARKERS: tuple[str, ...] = (
    "not a parseable",
    "expected value is not",
    "bare number",
    "states neither",
    "does not say which split",
    "is approximate",
    "approximate (",
    "no tolerance stated",
)

# Reasons that mean we lack the data, scope, or evidence to decide.
INSUFFICIENCY_MARKERS: tuple[str, ...] = (
    "cannot establish intent",
    "no per-row date column",
    "collection window",
    "refusing to substitute",
    "no numeric values",
    "holds non-numeric",
    "encoding disagreement",
    "no category column",
    "no column identified",
    "referenced columns absent",
    "has no deterministic checker",
    "was not downloaded",
    "not materialised",
    "not present in the local",
    "failed to load",
    "aggregate",
)


def _classify_inconclusive(reason: str) -> tuple[VerdictStatus, MappingRule]:
    """Split INCONCLUSIVE into ambiguity versus insufficient evidence.

    Insufficiency is tested first because it is the safer classification: both outcomes avoid
    asserting anything about truth, but "we could not check" is the more accurate description
    when the data or scope is missing.
    """
    lowered = (reason or "").lower()
    if any(marker in lowered for marker in INSUFFICIENCY_MARKERS):
        return VerdictStatus.CANNOT_VERIFY, MappingRule.INCONCLUSIVE_INSUFFICIENT_EVIDENCE
    if any(marker in lowered for marker in AMBIGUITY_MARKERS):
        return VerdictStatus.AMBIGUOUS, MappingRule.INCONCLUSIVE_AMBIGUOUS_INTERPRETATION
    # Unknown wording must not be read as ambiguity: assume we simply could not decide.
    return VerdictStatus.CANNOT_VERIFY, MappingRule.INCONCLUSIVE_DEFAULT_UNCLASSIFIED


def _scan_complete(result: CheckResult) -> bool:
    scan = result.scan
    return bool(scan is not None and scan.complete)


def _blocks_contradiction(reason: str) -> bool:
    """True when the reason indicates scope uncertainty rather than a real disagreement.

    Config and split uncertainty must never be reported as a contradiction of the claim: the
    claim may simply be about a different subset of the data.
    """
    lowered = (reason or "").lower()
    return any(
        marker in lowered
        for marker in (
            "does not say which split",
            "not present in the local",
            "not materialised",
            "no per-row date column",
            "collection window",
            "refusing to substitute",
        )
    )


@dataclass(frozen=True)
class MappingDecision:
    verdict: VerdictStatus
    rule: MappingRule
    rationale: str


def decide(result: CheckResult, claim: Claim) -> MappingDecision:
    """Map one checker result and its claim to a verdict and the rule that decided it."""
    outcome = str(result.outcome)
    reason = result.reason or ""
    approximate = claim.approximation is Approximation.APPROXIMATE
    ambiguous = claim.testability is Testability.AMBIGUOUS
    unverifiable = claim.testability is Testability.CANNOT_VERIFY
    complete = _scan_complete(result)

    if outcome in NON_OUTCOME_CATEGORIES:
        return MappingDecision(
            VerdictStatus.CANNOT_VERIFY,
            MappingRule.NO_CHECKER_AVAILABLE,
            f"no deterministic evaluation was possible: {reason}",
        )

    if outcome == str(Outcome.NOT_APPLICABLE):
        return MappingDecision(
            VerdictStatus.CANNOT_VERIFY,
            MappingRule.NOT_APPLICABLE_NO_TARGET,
            f"the claim has no checkable target here: {reason}",
        )

    if outcome == str(Outcome.INCONCLUSIVE):
        verdict, rule = _classify_inconclusive(reason)
        rationale = (
            "the claim admits more than one reading"
            if verdict is VerdictStatus.AMBIGUOUS
            else "the data or scope was insufficient to decide"
        )
        return MappingDecision(verdict, rule, f"{rationale}: {reason}")

    if outcome == str(Outcome.SUPPORTED):
        if unverifiable:
            return MappingDecision(
                VerdictStatus.CANNOT_VERIFY,
                MappingRule.SUPPORTED_CLAIM_UNVERIFIABLE,
                "the claim was annotated as unverifiable, so an observed match asserts nothing",
            )
        if approximate:
            return MappingDecision(
                VerdictStatus.AMBIGUOUS,
                MappingRule.SUPPORTED_APPROXIMATE,
                "an approximate claim cannot be confirmed by strict comparison",
            )
        if ambiguous:
            return MappingDecision(
                VerdictStatus.AMBIGUOUS,
                MappingRule.SUPPORTED_CLAIM_AMBIGUOUS,
                "the claim is ambiguous, so an observed match does not settle it",
            )
        if not complete:
            return MappingDecision(
                VerdictStatus.CANNOT_VERIFY,
                MappingRule.SUPPORTED_SCAN_INCOMPLETE,
                "the scan did not cover every row, so it cannot confirm a universal claim",
            )
        return MappingDecision(
            VerdictStatus.CONFIRMED,
            MappingRule.SUPPORTED_EXACT_FULL_SCAN,
            "an exhaustive scan of an exact, unambiguous claim matched",
        )

    if outcome == str(Outcome.CONTRADICTED):
        if unverifiable:
            return MappingDecision(
                VerdictStatus.CANNOT_VERIFY,
                MappingRule.CONTRADICTED_CLAIM_UNVERIFIABLE,
                "the claim was annotated as unverifiable, so a mismatch asserts nothing",
            )
        if approximate:
            return MappingDecision(
                VerdictStatus.AMBIGUOUS,
                MappingRule.CONTRADICTED_APPROXIMATE,
                "an approximate claim cannot be contradicted by strict comparison",
            )
        if _blocks_contradiction(reason):
            return MappingDecision(
                VerdictStatus.AMBIGUOUS,
                MappingRule.CONTRADICTED_SCOPE_AMBIGUOUS,
                f"scope uncertainty, not a disagreement: {reason}",
            )
        if ambiguous:
            return MappingDecision(
                VerdictStatus.AMBIGUOUS,
                MappingRule.CONTRADICTED_SCOPE_AMBIGUOUS,
                "the claim is ambiguous, so a strict mismatch does not establish falsity",
            )
        return MappingDecision(
            VerdictStatus.CONTRADICTED,
            MappingRule.CONTRADICTED_EXACT,
            "an observed value conflicts with an exact claim",
        )

    return MappingDecision(
        VerdictStatus.CANNOT_VERIFY,
        MappingRule.NOT_EVALUATED,
        f"unrecognised outcome {outcome!r}; defaulting to cannot verify",
    )


def to_verdict(
    result: CheckResult,
    claim: Claim,
    *,
    evaluated_at: datetime | None = None,
    documentation_url: str = "",
    checker_implemented: bool = True,
) -> Verdict:
    """Build a validated :class:`Verdict` from a checker result.

    Checker evidence is preserved verbatim as the verdict's evidence, alongside the mapping
    rule that decided the outcome.

    Args:
        checker_implemented: Set False when no deterministic checker actually ran, for
            example a claim type with no checker or a dataset that was never downloaded.
            Recording that honestly matters: Phase 2 forbids CONFIRMED and CONTRADICTED
            without an implemented checker, and a verdict implying one ran would be a lie.
    """
    decision = decide(result, claim)

    scan = result.scan
    checker = CheckerRef(
        checker_id=result.checker_id or "none",
        version=TAXONOMY_VERSION,
        implemented=checker_implemented,
    )
    evidence = tuple(
        Evidence(
            source_url=documentation_url or f"urn:checker:{result.checker_id}",
            retrieved_on=(evaluated_at or datetime.now(UTC)).date(),
            quote=line,
        )
        for line in result.evidence_lines()
    )
    if not evidence:
        evidence = (
            Evidence(
                source_url=documentation_url or f"urn:checker:{result.checker_id}",
                retrieved_on=(evaluated_at or datetime.now(UTC)).date(),
                quote=result.reason,
            ),
        )

    rationale = f"{decision.rule}: {decision.rationale}"
    if result.notes:
        rationale = f"{rationale} | notes: {'; '.join(result.notes)}"
    if scan is not None and not scan.complete:
        rationale = f"{rationale} | scan covered {scan.rows_scanned}/{scan.rows_total} rows"

    observed: str | None = None
    if result.observed_value is not None:
        observed = str(result.observed_value)

    verdict = Verdict(
        claim_id=claim.claim_id,
        verdict=decision.verdict,
        evaluated_at=evaluated_at or datetime.now(UTC),
        checker=checker,
        dataset_revision=claim.dataset_revision or "0" * 40,
        expected_value=claim.expected_value,
        reason=rationale,
        observed_value=observed,
        evidence=evidence,
        rule_version=TAXONOMY_VERSION,
    )
    verdict.validate()
    return verdict


def verdicts_for(results: list[CheckResult], claims: dict[str, Claim], **kwargs) -> list[Verdict]:
    """Map a batch of results whose ``claim_id`` all resolve in ``claims``."""
    built: list[Verdict] = []
    for result in results:
        claim = claims.get(result.claim_id)
        if claim is None:
            raise SchemaError(f"no claim found for {result.claim_id}")
        built.append(to_verdict(result, claim, **kwargs))
    return built


__all__ = [
    "AMBIGUITY_MARKERS",
    "INSUFFICIENCY_MARKERS",
    "NON_OUTCOME_CATEGORIES",
    "MappingDecision",
    "MappingRule",
    "ScanReport",
    "decide",
    "to_verdict",
    "verdicts_for",
]
