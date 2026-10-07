"""Value-range checker.

Handles three expectation shapes: a set (``{3,6,7}``), an interval (``0..3``, ``0-3``) and a
one-sided bound (``<= 500``, ``>= 18``), plus a bare cardinality ("6 values").

Keeps physical dtype and semantic role apart. ``cp`` is ``int64`` but categorical, so a set
membership test is meaningful even though the dtype is numeric; ``id`` is ``int64`` and
identifying, so a numeric bound on it is reported rather than silently applied. Comparisons
that cannot work across types (``"<= 500"`` against a string column) return INCONCLUSIVE with
evidence instead of raising.
"""

from __future__ import annotations

import math
from collections import Counter

from datacard_auditor.schema import Approximation, Claim

from .base import (
    CheckResult,
    Column,
    EvidenceRecord,
    Outcome,
    ScanPolicy,
    Table,
    compare_set,
    enforce_sampling_rule,
    is_numeric_expectation,
    observed_values,
    parse_integer,
    parse_interval,
    parse_leading_count,
    parse_number,
    parse_set,
    resolve_columns,
)

CHECKER_ID = "value_range_check"

_BOUND_OPS = ("<=", ">=", "<", ">")


def _numeric_values(column: Column) -> tuple[list[float], int]:
    numbers: list[float] = []
    skipped = 0
    for value in column.values:
        if isinstance(value, bool) or value is None:
            skipped += 1
        elif isinstance(value, int | float):
            if isinstance(value, float) and math.isnan(value):
                skipped += 1
            else:
                numbers.append(float(value))
        else:
            skipped += 1
    return numbers, skipped


def _tidy(number: float) -> int | float:
    return int(number) if float(number).is_integer() else number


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
    if missing or not resolved:
        return result(
            outcome=Outcome.NOT_APPLICABLE,
            expected_value=claim.expected_value,
            reason="no column identified for a value range claim",
            evidence=[
                EvidenceRecord(kind="columns", detail=", ".join(table.column_names) or "(none)")
            ],
        )

    column = resolved[0]
    # A missing value is not an observed value: it must not create a category, and must not
    # be reported as falling outside a stated set.
    present = observed_values(column, drop_missing=True)
    distinct = Counter(present)
    dropped = len(column.values) - len(present)
    evidence = [
        EvidenceRecord(
            kind="column",
            detail=(
                f"{column.name}: physical={column.physical_dtype} semantic={column.semantic_role}"
            ),
            observed=column.physical_dtype,
        ),
        EvidenceRecord(
            kind="observed_values",
            detail=f"{len(distinct)} distinct present value(s)",
            observed=len(distinct),
            sample=tuple(str(v) for v, _ in distinct.most_common(8)),
        ),
    ]
    if dropped:
        evidence.append(
            EvidenceRecord(
                kind="excluded_missing",
                detail=f"{dropped} missing value(s) excluded from the comparison",
                observed=dropped,
            )
        )

    approx = claim.approximation is Approximation.APPROXIMATE

    def finish(outcome: Outcome, reason: str, observed=None, notes=()) -> CheckResult:
        return result(
            outcome=outcome,
            expected_value=claim.expected_value,
            observed_value=observed,
            reason=reason,
            evidence=evidence,
            notes=notes,
        )

    # --- set membership -----------------------------------------------------
    members = parse_set(claim.expected_value)
    if members is not None:
        # A numeric set against a string column (or the reverse) is an encoding disagreement,
        # not evidence the claim is false. Physical dtype and semantic meaning are kept apart.
        members_numeric = is_numeric_expectation(members)
        if members_numeric != column.is_numeric:
            return finish(
                Outcome.INCONCLUSIVE,
                (
                    f"expectation is {_numeric_or_text(members_numeric)} but "
                    f"{column.name} holds {_numeric_or_text(column.is_numeric)} values"
                ),
                observed=column.physical_dtype,
                notes=(
                    f"physical dtype {column.physical_dtype}, inferred role "
                    f"{column.semantic_role}; the claim may describe a different encoding",
                ),
            )
        _matched, unexpected = compare_set(members, tuple(distinct))
        if unexpected:
            if approx:
                return finish(
                    Outcome.INCONCLUSIVE,
                    "values fall outside the stated set, but the claim is approximate so "
                    "disagreement cannot be asserted",
                    observed=unexpected[:8],
                )
            return finish(
                Outcome.CONTRADICTED,
                f"values outside the stated set: {unexpected[:8]}",
                observed=unexpected[:8],
            )
        present_labels = sorted(str(v) for v in distinct)
        if approx:
            return finish(
                Outcome.INCONCLUSIVE,
                "all values are inside the stated set, but the claim is approximate",
                observed=present_labels,
            )
        return finish(
            Outcome.SUPPORTED,
            "every observed value is within the stated set",
            observed=present_labels,
        )

    # --- interval -----------------------------------------------------------
    interval = parse_interval(claim.expected_value)
    if interval is not None:
        low, high = interval
        numbers, skipped = _numeric_values(column)
        if not numbers:
            return finish(
                Outcome.INCONCLUSIVE,
                f"{column.name} holds no numeric values; an interval cannot apply",
                observed=column.physical_dtype,
                notes=("physical dtype and semantic role disagree with the expectation",),
            )
        outside = [n for n in numbers if n < low or n > high]
        evidence.append(
            EvidenceRecord(
                kind="numeric_summary",
                detail=f"{len(numbers)} numeric value(s), {skipped} non-numeric",
                observed=(min(numbers), max(numbers)),
            )
        )
        if skipped:
            evidence.append(
                EvidenceRecord(
                    kind="skipped",
                    detail=f"{skipped} value(s) were not numeric and were not compared",
                    observed=skipped,
                )
            )
        if outside:
            if approx:
                return finish(
                    Outcome.INCONCLUSIVE,
                    "values fall outside the stated interval, but the claim is approximate",
                    observed=len(outside),
                    notes=(f"{len(outside)} value(s) outside {low}..{high}",),
                )
            return finish(
                Outcome.CONTRADICTED,
                f"{len(outside)} value(s) fall outside {low}..{high}",
                observed=len(outside),
                notes=(f"examples: {[_tidy(v) for v in outside[:5]]}",),
            )
        if approx:
            return finish(
                Outcome.INCONCLUSIVE,
                "all values fall inside the stated interval, but the claim is approximate",
                observed=(min(numbers), max(numbers)),
            )
        return finish(
            Outcome.SUPPORTED,
            f"all {len(numbers)} numeric value(s) fall inside {low}..{high}",
            observed=(min(numbers), max(numbers)),
        )

    # --- one-sided bound ----------------------------------------------------
    stripped = claim.expected_value.strip()
    for operator in _BOUND_OPS:
        if stripped.startswith(operator):
            bound = parse_number(stripped[len(operator) :])
            if bound is None:
                break
            numbers, skipped = _numeric_values(column)
            if not numbers:
                return finish(
                    Outcome.INCONCLUSIVE,
                    f"{column.name} holds no numeric values; bound cannot apply",
                    observed=column.physical_dtype,
                )
            violating = [n for n in numbers if not _satisfies(operator, n, bound)]
            evidence.append(
                EvidenceRecord(
                    kind="numeric_summary",
                    detail=f"min={_tidy(min(numbers))} max={_tidy(max(numbers))}",
                    observed=(min(numbers), max(numbers)),
                )
            )
            if violating:
                if approx:
                    return finish(
                        Outcome.INCONCLUSIVE,
                        f"{len(violating)} value(s) violate {operator} {_tidy(bound)}, "
                        "but the claim is approximate",
                        observed=len(violating),
                    )
                return finish(
                    Outcome.CONTRADICTED,
                    f"{len(violating)} value(s) violate {operator} {_tidy(bound)}",
                    observed=len(violating),
                )
            if approx:
                return finish(
                    Outcome.INCONCLUSIVE,
                    f"all values satisfy {operator} {_tidy(bound)}, but the claim is approximate",
                    observed=(min(numbers), max(numbers)),
                )
            return finish(
                Outcome.SUPPORTED,
                f"all {len(numbers)} value(s) satisfy {operator} {_tidy(bound)}",
                observed=(min(numbers), max(numbers)),
            )

    # --- bare cardinality ---------------------------------------------------
    expected_values = parse_leading_count(claim.expected_value)
    if expected_values is not None and (
        "value" in claim.expected_value.lower() or "categor" in claim.expected_value.lower()
    ):
        if len(distinct) == expected_values:
            return finish(
                Outcome.SUPPORTED,
                f"distinct value count matches: {expected_values}",
                observed=len(distinct),
            )
        return finish(
            Outcome.CONTRADICTED,
            f"distinct value count differs: stated {expected_values}, observed {len(distinct)}",
            observed=sorted(str(v) for v in distinct),
            notes=(
                f"observed values: {sorted(str(v) for v in distinct)[:8]}; missing values "
                "were excluded from this count"
            ),
        )

    if parse_integer(claim.expected_value) is not None and not stripped.startswith("{"):
        return finish(
            Outcome.INCONCLUSIVE,
            "expected value is a bare number with no operator, set, or interval",
            observed=len(distinct),
        )

    return finish(
        Outcome.INCONCLUSIVE,
        "expected value is not a set, interval, bound, or cardinality",
        observed=len(distinct),
    )


def _numeric_or_text(is_numeric: bool) -> str:
    return "numeric" if is_numeric else "non-numeric"


def _satisfies(operator: str, value: float, bound: float) -> bool:
    return {
        "<=": value <= bound,
        "<": value < bound,
        ">=": value >= bound,
        ">": value > bound,
    }[operator]


__all__ = ["CHECKER_ID", "check"]
