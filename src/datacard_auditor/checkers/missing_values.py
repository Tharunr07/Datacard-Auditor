"""Missing-values checker.

Reports *which* missing markers were found rather than only a total, because an empty string
is sometimes a real value and sometimes an absence. Phase 1 recorded AYUSHKHAIRE stating that
raw metrics carry local formatting, and ``nezahatkorkmaz`` shipping a ``missing_values`` column
that counts nulls in other columns, so the distinction matters.
"""

from __future__ import annotations

import math

from datacard_auditor.schema import Claim

from .base import (
    CheckResult,
    Column,
    EvidenceRecord,
    Outcome,
    ScanPolicy,
    Table,
    enforce_sampling_rule,
    parse_integer,
    resolve_columns,
)

CHECKER_ID = "missing_values_check"


def _is_missing(value: object, *, empty_is_missing: bool) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    return bool(empty_is_missing) and isinstance(value, str) and value.strip() == ""


def count_missing(column: Column, *, empty_is_missing: bool) -> dict:
    counts = {"null": 0, "nan": 0, "empty_string": 0}
    for value in column.values:
        if value is None:
            counts["null"] += 1
        elif isinstance(value, float) and math.isnan(value):
            counts["nan"] += 1
        elif empty_is_missing and isinstance(value, str) and value.strip() == "":
            counts["empty_string"] += 1
    counts["total"] = sum(counts.values())
    return counts


def check(
    claim: Claim,
    table: Table,
    policy: ScanPolicy | None = None,
    *,
    empty_is_missing: bool = True,
) -> CheckResult:
    policy = policy or ScanPolicy()
    scan = table.scan(policy)

    def result(**kwargs) -> CheckResult:
        return enforce_sampling_rule(
            CheckResult(
                claim_id=claim.claim_id,
                dataset=claim.dataset,
                checker_id=CHECKER_ID,
                scan=scan,
                **kwargs,
            ),
            scan,
        )

    resolved, missing = resolve_columns(table, claim.referenced_column)
    if missing:
        return result(
            outcome=Outcome.NOT_APPLICABLE,
            expected_value=claim.expected_value,
            reason=f"referenced columns absent: {missing}",
            evidence=[
                EvidenceRecord(kind="missing_column", detail=name, expected=name)
                for name in missing
            ],
        )

    targets = resolved or list(table.columns)
    per_column = {c.name: count_missing(c, empty_is_missing=empty_is_missing) for c in targets}
    total = sum(v["total"] for v in per_column.values())

    evidence = [
        EvidenceRecord(
            kind="missing",
            detail=(
                f"{name}: null={counts['null']} nan={counts['nan']} "
                f"empty_string={counts['empty_string']}"
            ),
            observed=counts["total"],
        )
        for name, counts in per_column.items()
    ]
    evidence.append(
        EvidenceRecord(
            kind="total",
            detail=f"total missing across {len(targets)} column(s)",
            observed=total,
        )
    )

    expected = parse_integer(claim.expected_value)
    if expected is None:
        return result(
            outcome=Outcome.INCONCLUSIVE,
            expected_value=claim.expected_value,
            observed_value=total,
            reason="expected value is not a parseable count of missing values",
            evidence=evidence,
        )

    if total == expected:
        return result(
            outcome=Outcome.SUPPORTED,
            expected_value=claim.expected_value,
            observed_value=total,
            reason=f"missing value count matches: {expected}",
            evidence=evidence,
        )

    return result(
        outcome=Outcome.CONTRADICTED,
        expected_value=claim.expected_value,
        observed_value=total,
        reason=f"missing value count differs: stated {expected}, observed {total}",
        evidence=evidence,
    )


__all__ = ["CHECKER_ID", "check", "count_missing"]
