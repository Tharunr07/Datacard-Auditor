"""Row-count checker.

Respects ``count_unit``: a claim about *files* has no target in a materialised table, and
returns NOT_APPLICABLE rather than comparing against row count. Respects ``approximation``:
an approximate count with no stated tolerance cannot be settled.
"""

from __future__ import annotations

from datacard_auditor.schema import Approximation, Claim, CountUnit, Testability

from .base import (
    CheckResult,
    EvidenceRecord,
    Outcome,
    ScanPolicy,
    ScanReport,
    Table,
    enforce_sampling_rule,
    parse_integer,
)

CHECKER_ID = "row_count_check"

_TABULAR_UNITS = {CountUnit.ROWS, CountUnit.EXAMPLES, CountUnit.RECORDS}


def check(claim: Claim, table: Table, policy: ScanPolicy | None = None) -> CheckResult:
    # A row count is a property of the table itself, not of sampled rows, so this checker
    # always reports an exhaustive scan. Sampling cannot make a count partial.
    policy = ScanPolicy()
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

    unit = claim.count_unit or CountUnit.ROWS
    evidence = [
        EvidenceRecord(
            kind="row_count",
            detail=f"rows in {table.name}",
            observed=table.num_rows,
            expected=claim.expected_value,
        ),
        EvidenceRecord(
            kind="unit",
            detail=f"claim unit is {unit}; local artifact is a materialised table",
            observed="rows",
        ),
    ]

    if unit not in _TABULAR_UNITS:
        return result(
            outcome=Outcome.NOT_APPLICABLE,
            expected_value=claim.expected_value,
            observed_value=table.num_rows,
            reason=(
                f"count_unit is {unit}; a materialised table exposes rows, so a "
                f"{unit} count has no local target"
            ),
            evidence=evidence,
            notes=(
                "Phase 1 recorded this mismatch: AYUSHKHAIRE states 5752 meaning JSON "
                "files, not rows."
            ),
        )

    expected = parse_integer(claim.expected_value)
    if expected is None:
        return result(
            outcome=Outcome.INCONCLUSIVE,
            expected_value=claim.expected_value,
            observed_value=table.num_rows,
            reason="expected value is not a parseable integer",
            evidence=evidence,
        )

    # A claim that names its split is checked against that split only.
    if claim.split:
        subset = table.subset_split(claim.split)
        if subset is None:
            return result(
                outcome=Outcome.INCONCLUSIVE,
                expected_value=claim.expected_value,
                observed_value=None,
                reason=(
                    f"claim names split {claim.split!r}, which is not present in the local "
                    f"materialisation (available: {table.available_splits or 'none'})"
                ),
                evidence=[
                    *evidence,
                    EvidenceRecord(
                        kind="available_splits",
                        detail=str(table.split_counts()),
                    ),
                ],
            )
        evidence.append(
            EvidenceRecord(
                kind="split",
                detail=f"restricted to split {claim.split}",
                observed=subset.num_rows,
            )
        )
        return _compare(expected, subset.num_rows, claim, result, evidence)

    # A multi-split dataset with a count matching exactly one split, and not the total, is
    # almost certainly a per-split claim. That is ambiguity, not a contradiction, and the
    # schema will not let the checker guess which split was meant.
    if table.is_multi_split:
        counts = table.split_counts()
        matching = [name for name, size in counts.items() if size == expected]
        if matching and expected != table.num_rows:
            return result(
                outcome=Outcome.INCONCLUSIVE,
                expected_value=claim.expected_value,
                observed_value=table.num_rows,
                reason=(
                    f"stated {expected} matches split(s) {matching} but not the total "
                    f"{table.num_rows}; the claim does not say which split it means"
                ),
                evidence=[*evidence, EvidenceRecord(kind="split_counts", detail=str(counts))],
                notes=(
                    "declaring `split` on the claim would resolve this; the claim does not "
                    "state one, so it is not inferred",
                ),
            )

    return _compare(expected, table.num_rows, claim, result, evidence)


def _compare(expected: int, observed: int, claim: Claim, result, evidence) -> CheckResult:
    if claim.approximation is Approximation.APPROXIMATE:
        return result(
            outcome=Outcome.INCONCLUSIVE,
            expected_value=claim.expected_value,
            observed_value=observed,
            reason=(
                f"claim is approximate ({claim.expected_value}); no tolerance stated, so "
                "agreement and disagreement are both unestablished"
            ),
            evidence=evidence,
            notes=(f"observed {observed} against stated {claim.expected_value}",),
        )

    if observed == expected:
        return result(
            outcome=Outcome.SUPPORTED,
            expected_value=claim.expected_value,
            observed_value=observed,
            reason=f"row count matches: {expected}",
            evidence=evidence,
        )

    return result(
        outcome=Outcome.CONTRADICTED,
        expected_value=claim.expected_value,
        observed_value=observed,
        reason=f"row count differs: stated {expected}, observed {observed}",
        evidence=evidence,
    )


__all__ = ["CHECKER_ID", "ScanReport", "Testability", "check"]
