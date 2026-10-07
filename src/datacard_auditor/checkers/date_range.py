"""Date-range checker.

Two refusals are deliberate.

**A collection period is not a record date.** Phase 1 recorded claims such as
``weather_daily.csv | 123,450 | 2020-01-01 -> 2026-10-04``, which describe when data was
*collected*, not a value in a row. This checker never substitutes ``min(date)`` for such a
claim; without an identified per-row date column it returns INCONCLUSIVE.

**A date stored as a string is not silently skipped.** Unparseable values are counted and
reported, because a column that is mostly unparseable is itself evidence about integrity.
"""

from __future__ import annotations

import re
from datetime import date, datetime

from datacard_auditor.schema import Approximation, Claim

from .base import (
    CheckResult,
    EvidenceRecord,
    Outcome,
    ScanPolicy,
    Table,
    enforce_sampling_rule,
)

CHECKER_ID = "date_range_check"

_ISO_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
_SLASH_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_BARE_YEAR = re.compile(r"^(\d{4})$")
# Separators must not match hyphens inside an ISO date, so a bare "-" only counts when it is
# surrounded by whitespace. "2020-01-01 -> 2024-12-31" splits on the arrow, not on the hyphens.
_SEP = re.compile(r"(?:\.\.|->|→|–|—|\s-\s|\sto\s)", re.IGNORECASE)  # noqa: RUF001


def parse_date(value: object) -> date | None:
    """Parse a date from the common textual forms, or from a real date/datetime.

    Prefers an explicit leading-ISO-date match so that a full timestamp such as
    ``2020-01-02T03:04:05Z`` yields its date part rather than failing.
    """
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        # A bare small integer is read as a calendar year, which is how numeric year columns
        # such as `Year` are stored. The physical dtype is reported separately in the
        # evidence so the interpretation stays visible rather than implicit.
        if 1 <= value <= 9999:
            return date(value, 1, 1)
        return None
    if not isinstance(value, str):
        return None
    text = value.strip()

    if match := _ISO_DATE.match(text):
        try:
            return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        except ValueError:
            return None
    if match := _SLASH_DATE.match(text):
        try:
            return date(int(match.group(3)), int(match.group(1)), int(match.group(2)))
        except ValueError:
            return None
    if match := _BARE_YEAR.match(text):
        try:
            return date(int(match.group(1)), 1, 1)
        except ValueError:
            return None
    return None


def split_bounds(text: str) -> tuple[str | None, str | None]:
    """Split ``2020-01-01 -> 2026-10-04`` or ``<= 2026-08-31`` into bounds."""
    stripped = (text or "").strip()
    for operator in ("<=", ">=", "<", ">"):
        if stripped.startswith(operator):
            return operator, stripped[len(operator) :].strip()
    parts = _SEP.split(stripped, maxsplit=1)
    if len(parts) == 2 and parts[0].strip() and parts[1].strip():
        return "..", f"{parts[0].strip()},{parts[1].strip()}"
    return None, None


def _to_date(text: str) -> date | None:
    return parse_date(text.strip().strip('"'))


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

    column = table.resolve(claim.referenced_column)
    if column is None:
        return result(
            outcome=Outcome.INCONCLUSIVE,
            expected_value=claim.expected_value,
            reason=(
                "no per-row date column identified. Phase 1 recorded claims that describe a "
                "collection window rather than a value in a record; a collection period "
                "must not be checked against min/max of an unrelated column"
            ),
            evidence=[
                EvidenceRecord(
                    kind="available_columns",
                    detail=", ".join(table.column_names) or "(none)",
                )
            ],
            notes=("refusing to substitute another column as a proxy",),
        )

    assert column is not None
    values = column.values
    parsed: list[date] = []
    unparsed = 0
    for value in values:
        got = parse_date(value)
        if got is None:
            unparsed += 1
        else:
            parsed.append(got)

    evidence = [
        EvidenceRecord(
            kind="column",
            detail=(
                f"{column.name}: physical={column.physical_dtype} semantic={column.semantic_role}"
            ),
            observed=column.physical_dtype,
        ),
        EvidenceRecord(
            kind="parsed",
            detail=f"{len(parsed)} of {len(values)} values parsed as dates",
            observed=len(parsed),
        ),
    ]
    if unparsed:
        unparsed_values = [v for v in values if parse_date(v) is None][:8]
        evidence.append(
            EvidenceRecord(
                kind="unparsed",
                detail=f"{unparsed} values are not dates",
                observed=unparsed,
                sample=tuple(unparsed_values),
            )
        )

    if not parsed:
        return result(
            outcome=Outcome.CONTRADICTED,
            expected_value=claim.expected_value,
            reason=f"column {column.name} contains no parseable date values",
            evidence=evidence,
        )

    observed_min, observed_max = min(parsed), max(parsed)
    evidence.append(
        EvidenceRecord(
            kind="observed_range",
            detail=f"min={observed_min.isoformat()} max={observed_max.isoformat()}",
            observed=(observed_min.isoformat(), observed_max.isoformat()),
        )
    )

    operator, bounds = split_bounds(claim.expected_value)
    if operator is None or bounds is None:
        return result(
            outcome=Outcome.INCONCLUSIVE,
            expected_value=claim.expected_value,
            observed_value=(observed_min.isoformat(), observed_max.isoformat()),
            reason="expected value is not a parseable date interval or bound",
            evidence=evidence,
        )

    if operator == "..":
        low_text, high_text = bounds.split(",", 1)
        low, high = _to_date(low_text), _to_date(high_text)
        if low is None or high is None:
            return result(
                outcome=Outcome.INCONCLUSIVE,
                expected_value=claim.expected_value,
                observed_value=(observed_min.isoformat(), observed_max.isoformat()),
                reason="interval bound is not a parseable date",
                evidence=evidence,
            )
        if observed_min >= low and observed_max <= high:
            return result(
                outcome=Outcome.SUPPORTED,
                expected_value=claim.expected_value,
                observed_value=(observed_min.isoformat(), observed_max.isoformat()),
                reason=(
                    f"observed range sits inside the stated interval "
                    f"{low.isoformat()}..{high.isoformat()}"
                ),
                evidence=evidence,
            )
        return result(
            outcome=Outcome.CONTRADICTED,
            expected_value=claim.expected_value,
            observed_value=(observed_min.isoformat(), observed_max.isoformat()),
            reason=(
                f"observed range {observed_min.isoformat()}..{observed_max.isoformat()} "
                f"escapes the stated interval {low.isoformat()}..{high.isoformat()}"
            ),
            evidence=evidence,
        )

    bound = _to_date(bounds)
    if bound is None:
        return result(
            outcome=Outcome.INCONCLUSIVE,
            expected_value=claim.expected_value,
            observed_value=(observed_min.isoformat(), observed_max.isoformat()),
            reason="bound is not a parseable date",
            evidence=evidence,
        )

    satisfies = {
        "<=": observed_max <= bound,
        "<": observed_max < bound,
        ">=": observed_min >= bound,
        ">": observed_min > bound,
    }[operator]

    if claim.approximation is Approximation.APPROXIMATE:
        return result(
            outcome=Outcome.INCONCLUSIVE,
            expected_value=claim.expected_value,
            observed_value=(observed_min.isoformat(), observed_max.isoformat()),
            reason="claim is approximate; bound agreement cannot be established",
            evidence=evidence,
        )

    if satisfies:
        return result(
            outcome=Outcome.SUPPORTED,
            expected_value=claim.expected_value,
            observed_value=(observed_min.isoformat(), observed_max.isoformat()),
            reason=f"every observed date satisfies {operator} {bound.isoformat()}",
            evidence=evidence,
        )

    return result(
        outcome=Outcome.CONTRADICTED,
        expected_value=claim.expected_value,
        observed_value=(observed_min.isoformat(), observed_max.isoformat()),
        reason=f"observed range violates {operator} {bound.isoformat()}",
        evidence=evidence,
    )


__all__ = ["CHECKER_ID", "check", "parse_date", "split_bounds"]
