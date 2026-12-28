"""Column presence and type checker.

Reports physical dtype and inferred semantic role as *separate* facts. A column named ``year``
holding ``int64`` is temporally named but physically numeric; recording only one of those
would mislead. Semantic role is never used to decide whether a claim holds, only to add context
and to keep numeric bounds off identifier columns.

Presence and type are checked independently. A referenced column existing is enough to
confirm presence, but a type is verified only when the documentation states one explicitly:
``Edad del cliente`` describes a column, it does not declare a type. The inference rules
themselves live in :mod:`datacard_auditor.checkers.column_types`.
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
from .column_types import (
    SUPPORTED_TYPE_KINDS,
    ExpectedType,
    TypeInference,
    infer_column_type,
    parse_expected_type,
)

CHECKER_ID = "column_schema_check"


def _inference_evidence(column_name: str, inference: TypeInference) -> EvidenceRecord:
    detail = (
        f"{column_name}: inferred={inference.inferred.value} "
        f"present={inference.present} missing={inference.missing}"
    )
    if inference.blank_strings:
        detail += f" blank_strings={inference.blank_strings}"
    return EvidenceRecord(
        kind="type_inference",
        detail=detail,
        observed=inference.inferred.value,
        sample=inference.samples,
    )


def _type_check_evidence(
    column_name: str, inference: TypeInference, expected: ExpectedType
) -> EvidenceRecord:
    matched = inference.accepts(expected.kind)
    return EvidenceRecord(
        kind="type_check",
        detail=(
            f"{column_name}: declared={expected.raw!r} normalized={expected.kind} "
            f"observed={inference.inferred.value} {'matched' if matched else 'not matched'}"
        ),
        observed=inference.inferred.value,
        expected=expected.kind,
    )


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
    expected_type = parse_expected_type(claim.expected_value)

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
        notes: list[str] = []
        if expected_count is not None and expected_count != len(resolved):
            evidence.append(
                EvidenceRecord(
                    kind="named_count",
                    detail="claim names fewer columns than the dataset has",
                    observed=len(table.columns),
                    expected=expected_count,
                )
            )
            notes.append(
                "stated column count is interpreted against the named columns; the dataset "
                f"has {len(table.columns)} in total"
            )

        # --- presence confirmed, no type declared -----------------------------
        if expected_type is None:
            evidence.extend(
                EvidenceRecord(
                    kind="type_not_checked",
                    detail=(
                        f"{c.name}: expected value {claim.expected_value!r} states no "
                        "explicit type; only presence was checked"
                    ),
                    observed=infer_column_type(c).inferred.value,
                )
                for c in resolved
            )
            notes.append(
                "expected value is descriptive, not a type declaration: column presence "
                "was verified, column type was not checked"
            )
            return result(
                outcome=Outcome.SUPPORTED,
                expected_value=claim.expected_value,
                observed_value=[c.name for c in resolved],
                reason=f"all {len(resolved)} referenced columns present",
                evidence=evidence,
                notes=tuple(notes),
            )

        # --- an explicit type was declared but cannot be adjudicated ----------
        if not expected_type.supported:
            return result(
                outcome=Outcome.INCONCLUSIVE,
                expected_value=claim.expected_value,
                observed_value=[c.name for c in resolved],
                reason=(
                    f"expected type {expected_type.raw!r} is not one of the supported "
                    f"normalized types {list(SUPPORTED_TYPE_KINDS)}"
                ),
                evidence=evidence,
                notes=tuple(notes),
            )

        # --- verify the declared type against every referenced column ---------
        inferences = [(c, infer_column_type(c)) for c in resolved]
        for column, inference in inferences:
            evidence.append(_inference_evidence(column.name, inference))
            evidence.append(_type_check_evidence(column.name, inference, expected_type))

        mismatched = [
            (c, i)
            for c, i in inferences
            if not i.accepts(expected_type.kind) and not _is_undecided(i, expected_type.kind)
        ]
        undecided = [
            (c, i)
            for c, i in inferences
            if not i.accepts(expected_type.kind) and _is_undecided(i, expected_type.kind)
        ]

        if mismatched:
            details = ", ".join(f"{c.name}={i.inferred.value}" for c, i in mismatched)
            return result(
                outcome=Outcome.CONTRADICTED,
                expected_value=claim.expected_value,
                observed_value=[c.name for c in resolved],
                reason=f"declared type {expected_type.raw!r} does not hold for {details}",
                evidence=evidence,
                notes=tuple(notes),
            )

        if undecided:
            details = ", ".join(f"{c.name}={i.inferred.value}" for c, i in undecided)
            return result(
                outcome=Outcome.INCONCLUSIVE,
                expected_value=claim.expected_value,
                observed_value=[c.name for c in resolved],
                reason=f"declared type {expected_type.raw!r} cannot be established for {details}",
                evidence=evidence,
                notes=tuple(notes),
            )

        names = ", ".join(c.name for c in resolved)
        return result(
            outcome=Outcome.SUPPORTED,
            expected_value=claim.expected_value,
            observed_value=[c.name for c in resolved],
            reason=f"declared type {expected_type.raw!r} matches: {names}",
            evidence=evidence,
            notes=tuple(notes),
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


def _is_undecided(inference: TypeInference, kind: str) -> bool:
    """Whether a failed type check is uncertainty rather than a real mismatch."""
    if inference.inferred.value in ("mixed", "empty"):
        return True
    # A date-shaped value in a non-ISO format is not evidence against the date type;
    # the format is simply not adjudicable by these rules.
    return kind == "date" and inference.has_unrecognized_date_like


__all__ = ["CHECKER_ID", "check"]
