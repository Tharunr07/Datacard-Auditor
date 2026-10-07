"""Duplicates checker.

Respects ``duplicate_expectation``. Phase 1 found SAMPOQ stating "The same pair can appear twice,
from both sides" — duplicates that are correct by design. A checker that flags any duplicate
would produce a false positive there, so ``present by design`` can never yield CONTRADICTED and
never claims to have confirmed intent: data cannot establish that duplicates were intended.
"""

from __future__ import annotations

from datacard_auditor.schema import Claim, DuplicateExpectation

from .base import (
    CheckResult,
    EvidenceRecord,
    Outcome,
    ScanPolicy,
    Table,
    enforce_sampling_rule,
    parse_integer,
    resolve_columns,
)

CHECKER_ID = "duplicates_check"


def duplicate_stats(table: Table, columns: list[str]) -> dict:
    """Count rows that repeat an earlier row, over the given columns."""
    names = columns or table.column_names
    seen: set[tuple] = set()
    duplicate_rows = 0
    examples: list[tuple] = []
    for index in range(table.num_rows):
        key = tuple(table.column(name).values[index] for name in names)  # type: ignore[union-attr]
        if key in seen:
            duplicate_rows += 1
            if len(examples) < 5:
                examples.append(key)
        else:
            seen.add(key)
    return {
        "duplicate_rows": duplicate_rows,
        "distinct_rows": len(seen),
        "columns": names,
        "examples": examples,
    }


def check(claim: Claim, table: Table, policy: ScanPolicy | None = None) -> CheckResult:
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

    columns = [c.name for c in resolved]
    stats = duplicate_stats(table, columns)
    duplicates = stats["duplicate_rows"]

    evidence = [
        EvidenceRecord(
            kind="duplicates",
            detail=(
                f"{duplicates} duplicate row(s) over {len(columns)} column(s) "
                f"({', '.join(columns) or 'all'})"
            ),
            observed=duplicates,
            sample=tuple(str(v) for v in stats["examples"][0]) if stats["examples"] else (),
        ),
        EvidenceRecord(
            kind="distinct",
            detail=f"{stats['distinct_rows']} distinct row(s) of {table.num_rows}",
            observed=stats["distinct_rows"],
        ),
    ]

    expectation = claim.duplicate_expectation or DuplicateExpectation.NONE

    if expectation is DuplicateExpectation.PRESENT_BY_DESIGN:
        return result(
            outcome=Outcome.INCONCLUSIVE,
            expected_value=claim.expected_value,
            observed_value=duplicates,
            reason=(
                "duplicates are declared present by design; the data cannot establish "
                "intent, so this claim is neither confirmed nor refuted here"
            ),
            evidence=evidence,
            notes=(
                "duplicate rows observed and permitted; duplicates_check must not report "
                "these as a defect",
            ),
        )

    if expectation is DuplicateExpectation.COUNT:
        expected = parse_integer(claim.expected_value)
        if expected is None:
            return result(
                outcome=Outcome.INCONCLUSIVE,
                expected_value=claim.expected_value,
                observed_value=duplicates,
                reason="expected duplicate count is not parseable",
                evidence=evidence,
            )
        if duplicates == expected:
            return result(
                outcome=Outcome.SUPPORTED,
                expected_value=claim.expected_value,
                observed_value=duplicates,
                reason=f"duplicate count matches: {expected}",
                evidence=evidence,
            )
        return result(
            outcome=Outcome.CONTRADICTED,
            expected_value=claim.expected_value,
            observed_value=duplicates,
            reason=f"duplicate count differs: stated {expected}, observed {duplicates}",
            evidence=evidence,
        )

    # expectation is NONE
    if duplicates == 0:
        return result(
            outcome=Outcome.SUPPORTED,
            expected_value=claim.expected_value,
            observed_value=0,
            reason="no duplicate rows found over a full scan",
            evidence=evidence,
        )

    return result(
        outcome=Outcome.CONTRADICTED,
        expected_value=claim.expected_value,
        observed_value=duplicates,
        reason=f"{duplicates} duplicate row(s) found where the claim states none",
        evidence=evidence,
    )


__all__ = ["CHECKER_ID", "check", "duplicate_stats"]
