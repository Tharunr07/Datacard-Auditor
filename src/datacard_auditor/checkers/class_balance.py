"""Class / group balance checker.

Distinguishes three kinds of claim, because "balance" means different things:

* a **stated distribution** (``Kharif 10,879, Rabi 5,258, ...``) is compared count by count;
* a **stated cardinality** (``31 distinct``, ``62 distinct``) is compared exactly;
* a **stated category set** (``{male, female}``) is compared as a set.

A numeric column's distinct count is meaningless as "balance", so a cardinality claim against
a measure column is reported as NOT_APPLICABLE with evidence rather than compared blindly.

Aggregate claims such as per-city mean AQI are out of scope: the taxonomy recorded that they
need an aggregation specification this checker does not yet implement.
"""

from __future__ import annotations

import re
from collections import Counter

from datacard_auditor.schema import Claim

from .base import (
    CheckResult,
    Column,
    EvidenceRecord,
    Outcome,
    ScanPolicy,
    SemanticRole,
    Table,
    enforce_sampling_rule,
    is_missing,
    parse_leading_count,
    parse_set,
    resolve_columns,
)

CHECKER_ID = "class_balance_check"

_COUNT_PAIR = re.compile(r"([A-Za-z_][A-Za-z0-9_. \-]{0,40}?)\s+(\d[\d,]*)\s*(\(|\s*%)?")
_DISTINCT_HINT = re.compile(r"(\d+)\s*distinct", re.IGNORECASE)


def distribution(column: Column) -> Counter:
    """Category counts, excluding missing values.

    A missing value is not a category. Phase 3 found ``cholesterol_level`` holding ``nan``
    alongside its three documented values, which made a correct claim look wrong.
    """
    return Counter(v for v in column.values if not is_missing(v))


def parse_stated_counts(text: str) -> dict[str, int] | None:
    """Parse ``Kharif 10,879 (50.0%), Rabi 5,258`` into counts."""
    if not text:
        return None
    stated: dict[str, int] = {}
    for name, number, _paren in _COUNT_PAIR.findall(text):
        cleaned = number.replace(",", "")
        if not cleaned.isdigit():
            continue
        stated[name.strip()] = int(cleaned)
    return stated or None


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
            reason="no category column identified for a balance claim",
            evidence=[
                EvidenceRecord(
                    kind="columns",
                    detail=", ".join(table.column_names) or "(none)",
                )
            ],
        )

    column = resolved[0]
    counts = distribution(column)

    evidence = [
        EvidenceRecord(
            kind="column",
            detail=(
                f"{column.name}: physical={column.physical_dtype} semantic={column.semantic_role}"
            ),
            observed=column.physical_dtype,
        ),
        EvidenceRecord(
            kind="observed_distribution",
            detail=f"{len(counts)} distinct value(s) across {table.num_rows} rows",
            observed=len(counts),
            sample=tuple(f"{k}={v}" for k, v in counts.most_common(8)),
        ),
    ]

    # 1. explicit category set
    members = parse_set(claim.expected_value)
    if members is not None:
        observed_labels = {str(v) for v in counts}
        unexpected = sorted(observed_labels - members)
        if unexpected:
            return result(
                outcome=Outcome.CONTRADICTED,
                expected_value=claim.expected_value,
                observed_value=sorted(observed_labels),
                reason=f"values outside the stated set: {unexpected[:8]}",
                evidence=evidence,
            )
        return result(
            outcome=Outcome.SUPPORTED,
            expected_value=claim.expected_value,
            observed_value=sorted(observed_labels),
            reason="every observed value is within the stated set",
            evidence=evidence,
        )

    # 2. stated distribution
    stated = parse_stated_counts(claim.expected_value)
    if stated and len(stated) > 1:
        observed = {str(k): v for k, v in counts.items()}
        disagreements = {
            name: (want, observed.get(name))
            for name, want in stated.items()
            if observed.get(name) != want
        }
        if disagreements:
            return result(
                outcome=Outcome.CONTRADICTED,
                expected_value=claim.expected_value,
                observed_value=observed,
                reason=f"stated per-category counts disagree: {disagreements}",
                evidence=evidence,
            )
        return result(
            outcome=Outcome.SUPPORTED,
            expected_value=claim.expected_value,
            observed_value=observed,
            reason=f"all {len(stated)} stated category counts match",
            evidence=evidence,
        )

    # 3. stated cardinality
    distinct_match = _DISTINCT_HINT.search(claim.expected_value)
    expected_distinct = (
        int(distinct_match.group(1))
        if distinct_match
        else parse_leading_count(claim.expected_value)
    )
    if expected_distinct is not None:
        if (
            column.is_numeric
            and column.semantic_role is not SemanticRole.IDENTIFIER
            and len(counts) + sum(1 for v in column.values if is_missing(v)) == table.num_rows
        ):
            return result(
                outcome=Outcome.NOT_APPLICABLE,
                expected_value=claim.expected_value,
                observed_value=len(counts),
                reason=(
                    f"{column.name} is numeric and unique per row; distinct-value "
                    "cardinality is not a balance property for a measure column"
                ),
                evidence=evidence,
            )
        if len(counts) == expected_distinct:
            return result(
                outcome=Outcome.SUPPORTED,
                expected_value=claim.expected_value,
                observed_value=len(counts),
                reason=f"distinct count matches: {expected_distinct}",
                evidence=evidence,
            )
        return result(
            outcome=Outcome.CONTRADICTED,
            expected_value=claim.expected_value,
            observed_value=len(counts),
            reason=(f"distinct count differs: stated {expected_distinct}, observed {len(counts)}"),
            evidence=evidence,
        )

    return result(
        outcome=Outcome.INCONCLUSIVE,
        expected_value=claim.expected_value,
        observed_value=dict(counts.most_common(8)),
        reason="claim states neither a set, a distribution, nor a cardinality",
        evidence=evidence,
        notes=(
            "aggregate claims such as per-group means need an aggregation specification "
            "that this checker does not implement",
        ),
    )


__all__ = ["CHECKER_ID", "check", "distribution", "parse_stated_counts"]
