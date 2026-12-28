"""Deterministic verification of one claim against one table.

Both audit paths dispatch through here: the gold-register audit and the
LLM-extraction audit. Keeping one implementation means a claim type reaches its
checker the same way regardless of where the claim came from, and a verdict is
always produced by :func:`datacard_auditor.verdict.mapping.to_verdict`, never by a
model.

A checker exception is contained to its own claim: it becomes a ``checker_error``
observation mapped to ``CANNOT_VERIFY`` rather than aborting the audit.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from datacard_auditor._compat import UTC
from datacard_auditor.checkers.base import CheckResult, ScanPolicy, Table
from datacard_auditor.checkers.registry import checker_for
from datacard_auditor.checkers.registry import run as run_checker
from datacard_auditor.schema import Claim, Verdict
from datacard_auditor.verdict.mapping import to_verdict


@dataclass(frozen=True)
class ClaimVerification:
    """One claim's deterministic observation and the verdict mapped from it."""

    claim: Claim
    result: CheckResult
    verdict: Verdict
    checker_implemented: bool


def no_checker_result(claim: Claim) -> CheckResult:
    """An honest observation for a claim type no deterministic checker handles."""
    return CheckResult(
        claim_id=claim.claim_id,
        dataset=claim.dataset,
        checker_id="none",
        outcome="no_checker",
        expected_value=claim.expected_value,
        reason=f"no deterministic checker for claim type {claim.claim_type.value}",
    )


def _checker_error_result(claim: Claim, exc: Exception) -> CheckResult:
    entry = checker_for(claim)
    return CheckResult(
        claim_id=claim.claim_id,
        dataset=claim.dataset,
        checker_id=entry[0] if entry else "none",
        outcome="checker_error",
        expected_value=claim.expected_value,
        reason=f"{type(exc).__name__} while checking this claim",
    )


def verify_claim(
    claim: Claim,
    table: Table | None,
    *,
    evaluated_at: datetime | None = None,
    policy: ScanPolicy | None = None,
    documentation_url: str = "",
) -> ClaimVerification:
    """Run the claim's checker independently and map the observation to a verdict.

    ``table=None`` means no table was materialised; the claim is recorded as
    unchecked rather than assumed true. The claim's labels are read exactly as
    given: normalising LLM labels is the extraction audit's job, not this core's,
    so gold-register behaviour is unchanged.
    """
    moment = evaluated_at or datetime.now(UTC)
    entry = checker_for(claim)
    if table is None or entry is None:
        result = no_checker_result(claim)
        implemented = False
    else:
        implemented = True
        try:
            result = run_checker(claim, table, policy)
        except Exception as exc:  # one claim's failure must not abort the audit
            result = _checker_error_result(claim, exc)
        if result is None:  # defensive: registry.run returns None only without a checker
            result = no_checker_result(claim)
            implemented = False

    verdict = to_verdict(
        result,
        claim,
        evaluated_at=moment,
        documentation_url=documentation_url,
        checker_implemented=implemented,
    )
    return ClaimVerification(
        claim=claim,
        result=result,
        verdict=verdict,
        checker_implemented=implemented,
    )


__all__ = ["ClaimVerification", "no_checker_result", "verify_claim"]
