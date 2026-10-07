"""Checker registry.

Maps a claim type to the checker that evaluates it. Checkers are looked up by claim type, so a
claim carries its own routing and no dataset-specific knowledge lives here.

This module produces **observations, not verdicts**. Turning a :class:`CheckResult` into a
CONFIRMED / CONTRADICTED / AMBIGUOUS / CANNOT VERIFY record is a separate, later step.
"""

from __future__ import annotations

from collections.abc import Callable

from datacard_auditor.schema import Claim, ClaimType

from . import (
    class_balance,
    column_schema,
    date_range,
    duplicates,
    missing_values,
    row_count,
    value_range,
)
from .base import CheckResult, Outcome, ScanPolicy, Table

CheckerFn = Callable[..., CheckResult]

REGISTRY: dict[ClaimType, tuple[str, CheckerFn]] = {
    ClaimType.ROW_COUNT: (row_count.CHECKER_ID, row_count.check),
    ClaimType.COLUMN_SCHEMA: (column_schema.CHECKER_ID, column_schema.check),
    ClaimType.MISSING_VALUES: (missing_values.CHECKER_ID, missing_values.check),
    ClaimType.DATE_RANGE: (date_range.CHECKER_ID, date_range.check),
    ClaimType.CLASS_BALANCE: (class_balance.CHECKER_ID, class_balance.check),
    ClaimType.DUPLICATES: (duplicates.CHECKER_ID, duplicates.check),
    ClaimType.VALUE_RANGE: (value_range.CHECKER_ID, value_range.check),
}

MVP_CLAIM_TYPES = frozenset(REGISTRY)


def checker_for(claim: Claim) -> tuple[str, CheckerFn] | None:
    return REGISTRY.get(claim.claim_type)


def run(claim: Claim, table: Table, policy: ScanPolicy | None = None) -> CheckResult | None:
    """Run the applicable checker. ``None`` when the claim type has no deterministic checker."""
    entry = checker_for(claim)
    if entry is None:
        return None
    _checker_id, fn = entry
    return fn(claim, table, policy or ScanPolicy())


def supported_claim_types() -> list[str]:
    return sorted(str(t) for t in REGISTRY)


__all__ = [
    "MVP_CLAIM_TYPES",
    "REGISTRY",
    "Outcome",
    "ScanPolicy",
    "Table",
    "checker_for",
    "run",
    "supported_claim_types",
]
