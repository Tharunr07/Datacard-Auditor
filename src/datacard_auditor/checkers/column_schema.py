"""Column presence and type checker.

Reports physical dtype and inferred semantic role as *separate* facts. A column named ``year``
holding ``int64`` is temporally named but physically numeric; recording only one of those
would mislead. Semantic role is never used to decide whether a claim holds, only to add context
and to keep numeric bounds off identifier columns.
"""

from __future__ import annotations

from datacard_auditor.schema import Claim

from .base import (
    CheckResult,
    EvidenceRecord,
    Outcome,
    ScanPolicy,
    Table,
    enforce_sampling_rule,
    parse_leading_count,
    resolve_columns,
)

CHECKER_ID = "column_schema_check"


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

    schema_evidence = [
        EvidenceRecord(
            kind="schema",
            detail=f"{c.name}: physical={c.physical_dtype} semantic={c.semantic_role}",
            observed=c.physical_dtype,
        )
        for c in table.columns
    ]

    resolved, missing = resolve_columns(table, claim.referenced_column)

    # An expected column count is checkable on its own.
    expected_count = parse_leading_count(claim.expected_value)
    count_mismatch = (
        expected_count is not None
        and expected_count != len(table.columns)
        and not claim.referenced_column
    )

    if missing:
        extra = [
            EvidenceRecord(
                kind="missing_column",
                detail=f"{name} not present in {table.name}",
                expected=name,
            )
            for name in missing
        ]
        if count_mismatch:
            extra.append(
                EvidenceRecord(
                    kind="column_count",
                    detail="stated count differs from observed",
                    observed=len(table.columns),
                    expected=expected_count,
                )
            )
        return result(
            outcome=Outcome.CONTRADICTED,
            expected_value=claim.expected_value,
            observed_value=[c.name for c in table.columns],
            reason=f"referenced columns absent: {missing}",
            evidence=schema_evidence + extra,
        )

    if resolved:
        evidence = schema_evidence + [
            EvidenceRecord(
                kind="resolved",
                detail=f"{c.name} present, physical={c.physical_dtype}, semantic={c.semantic_role}",
                observed=c.physical_dtype,
                expected=c.semantic_role,
            )
            for c in resolved
        ]
        notes: tuple[str, ...] = ()
        if expected_count is not None and expected_count != len(resolved):
            evidence.append(
                EvidenceRecord(
                    kind="named_count",
                    detail="claim names fewer columns than the dataset has",
                    observed=len(table.columns),
                    expected=expected_count,
                )
            )
            notes = (
                "stated column count is interpreted against the named columns; the dataset "
                f"has {len(table.columns)} in total",
            )
        return result(
            outcome=Outcome.SUPPORTED,
            expected_value=claim.expected_value,
            observed_value=[c.name for c in resolved],
            reason=f"all {len(resolved)} referenced columns present",
            evidence=evidence,
            notes=notes,
        )

    # No referenced columns: judge the stated count alone.
    if expected_count is None:
        return result(
            outcome=Outcome.INCONCLUSIVE,
            expected_value=claim.expected_value,
            observed_value=len(table.columns),
            reason="claim names no columns and states no parseable count",
            evidence=schema_evidence,
        )

    if len(table.columns) == expected_count:
        return result(
            outcome=Outcome.SUPPORTED,
            expected_value=claim.expected_value,
            observed_value=len(table.columns),
            reason=f"column count matches: {expected_count}",
            evidence=schema_evidence,
        )

    return result(
        outcome=Outcome.CONTRADICTED,
        expected_value=claim.expected_value,
        observed_value=len(table.columns),
        reason=(f"column count differs: stated {expected_count}, observed {len(table.columns)}"),
        evidence=schema_evidence,
    )


__all__ = ["CHECKER_ID", "check"]
