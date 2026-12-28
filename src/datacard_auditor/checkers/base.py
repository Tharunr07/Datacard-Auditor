"""Shared types for deterministic checkers.

Two rules are enforced centrally here rather than in each checker, because a checker that
forgets one is worse than no checker:

**A partial scan can contradict but never confirm.** If a scan did not examine every row, a
SUPPORTED outcome is downgraded to INCONCLUSIVE by :func:`enforce_sampling_rule`. A sample can
always falsify a universal claim; it can never establish one.

**Physical dtype is not semantic meaning.** ``cp`` is ``int64`` but means a category; ``id`` is
``int64`` but is not a measure. Dtype and inferred role are recorded separately and never
substituted for one another.

Nothing here produces a verdict. A :class:`CheckResult` is an observation with evidence;
mapping observations to verdicts is a later, separate step.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, replace

from datacard_auditor._compat import StrEnum
from datacard_auditor.schema import Approximation, Claim, ClaimType, DuplicateExpectation

FULL_SCAN = "full"
SAMPLE_SCAN = "sample"


class Outcome(StrEnum):
    """What a checker observed. Deliberately not a verdict."""

    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    INCONCLUSIVE = "inconclusive"
    NOT_APPLICABLE = "not-applicable"


class SemanticRole(StrEnum):
    """Inferred meaning of a column. Inference only; never a substitute for dtype."""

    IDENTIFIER = "identifier"
    TEMPORAL = "temporal"
    MEASURE = "measure"
    CATEGORY = "category"
    TEXT = "text"
    UNKNOWN = "unknown"


_IDENTIFIER_NAMES = frozenset({"id", "index", "key", "uuid", "guid"})
_TEMPORAL_TOKENS = (
    "date",
    "time",
    "timestamp",
    "year",
    "month",
    "day",
    "epoch",
)
_NUMERIC_DTYPES = ("int", "float", "double", "decimal")


@dataclass(frozen=True)
class ScanPolicy:
    """How much of the dataset to examine. Full scan is the default."""

    mode: str = FULL_SCAN
    limit: int | None = None

    @property
    def is_full(self) -> bool:
        return self.mode == FULL_SCAN and not self.limit


@dataclass(frozen=True)
class ScanReport:
    mode: str
    rows_scanned: int
    rows_total: int
    complete: bool
    note: str = ""


@dataclass(frozen=True)
class EvidenceRecord:
    """One structured observation supporting a result."""

    kind: str
    detail: str
    observed: object = None
    expected: object = None
    sample: tuple = ()

    def render(self) -> str:
        parts = [f"{self.kind}: {self.detail}"]
        if self.observed is not None:
            parts.append(f"observed={self.observed!r}")
        if self.expected is not None:
            parts.append(f"expected={self.expected!r}")
        if self.sample:
            preview = ", ".join(repr(v) for v in self.sample[:8])
            parts.append(f"sample=[{preview}]")
        return " | ".join(parts)


@dataclass(frozen=True)
class CheckResult:
    claim_id: str
    dataset: str
    checker_id: str
    outcome: Outcome
    expected_value: str
    reason: str
    observed_value: object = None
    evidence: tuple[EvidenceRecord, ...] = ()
    scan: ScanReport | None = None
    notes: tuple[str, ...] = ()

    def evidence_lines(self) -> list[str]:
        return [record.render() for record in self.evidence]


def enforce_sampling_rule(result: CheckResult, scan: ScanReport) -> CheckResult:
    """Downgrade SUPPORTED to INCONCLUSIVE when the scan was not exhaustive."""
    if scan.complete:
        return result
    if result.outcome is Outcome.SUPPORTED:
        return replace(
            result,
            outcome=Outcome.INCONCLUSIVE,
            reason=(
                f"{result.reason} | partial scan ({scan.rows_scanned}/{scan.rows_total} rows) "
                "can falsify but cannot confirm a claim"
            ).strip(" |"),
        )
    return replace(result, scan=scan)


def is_missing(value: object) -> bool:
    """A value absent from the data: null or NaN.

    A missing value is not a category and not a numeric observation. Phase 3 found this
    mattering: ``cholesterol_level`` really has three values, and counting a NaN made a
    stated three look wrong.
    """
    if value is None:
        return True
    return isinstance(value, float) and math.isnan(value)


def observed_values(column: Column, *, drop_missing: bool = True) -> tuple:
    """Distinct present values of a column, optionally excluding missing ones."""
    if drop_missing:
        return tuple(v for v in column.values if not is_missing(v))
    return column.values


@dataclass(frozen=True)
class Column:
    name: str
    physical_dtype: str
    values: tuple

    @property
    def is_numeric(self) -> bool:
        return any(token in self.physical_dtype for token in _NUMERIC_DTYPES)

    @property
    def is_identifier(self) -> bool:
        lowered = self.name.strip().lower()
        if lowered in _IDENTIFIER_NAMES or lowered.startswith("unnamed:"):
            return True
        return lowered.endswith(("_id", "id")) and lowered not in {"cp", "fbs"}

    @property
    def looks_temporal(self) -> bool:
        lowered = self.name.strip().lower()
        return any(token in lowered for token in _TEMPORAL_TOKENS)

    @property
    def semantic_role(self) -> SemanticRole:
        """Inferred role from name and dtype alone.

        Reported as evidence, never used to override an expectation. A column named ``year``
        holding ``int64`` is temporally named but physically numeric, and both facts matter.
        """
        if self.is_identifier:
            return SemanticRole.IDENTIFIER
        if self.looks_temporal:
            return SemanticRole.TEMPORAL
        if self.is_numeric:
            return SemanticRole.MEASURE
        if self.is_temporal_dtype:
            return SemanticRole.TEMPORAL
        return SemanticRole.TEXT

    @property
    def is_temporal_dtype(self) -> bool:
        return "date" in self.physical_dtype or "timestamp" in self.physical_dtype


@dataclass(frozen=True)
class Table:
    """A columnar view over one dataset.

    Deliberately not tied to Arrow or pandas so that checkers are testable without any
    dataset present. :mod:`datacard_auditor.checkers.table_io` builds one from a download.
    """

    name: str
    columns: tuple[Column, ...]
    config: str = ""
    split_labels: tuple[str, ...] = ()

    @classmethod
    def from_dict(
        cls,
        name: str,
        data: dict[str, list],
        *,
        config: str = "",
        split_labels: tuple[str, ...] = (),
    ) -> Table:
        lengths = {len(v) for v in data.values()}
        if len(lengths) > 1:
            raise ValueError(f"columns have differing lengths: {sorted(lengths)}")
        row_count = lengths.pop() if lengths else 0
        if split_labels and len(split_labels) != row_count:
            raise ValueError(f"split_labels has {len(split_labels)} entries for {row_count} rows")
        columns = []
        for col_name, values in data.items():
            columns.append(
                Column(
                    name=col_name,
                    physical_dtype=_infer_dtype(values),
                    values=tuple(values),
                )
            )
        return cls(
            name=name,
            columns=tuple(columns),
            config=config,
            split_labels=tuple(split_labels),
        )

    @property
    def num_rows(self) -> int:
        return len(self.columns[0].values) if self.columns else 0

    @property
    def available_splits(self) -> list[str]:
        """Splits present in this table, in first-seen order."""
        seen: list[str] = []
        for label in self.split_labels:
            if label not in seen:
                seen.append(label)
        return seen

    @property
    def is_multi_split(self) -> bool:
        return len(self.available_splits) > 1

    def split_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for label in self.split_labels:
            counts[label] = counts.get(label, 0) + 1
        return counts

    def subset_split(self, split: str) -> Table | None:
        """A view restricted to one split, or ``None`` when it is absent."""
        if split not in self.split_labels:
            return None
        keep = [i for i, label in enumerate(self.split_labels) if label == split]
        columns = tuple(
            Column(c.name, c.physical_dtype, tuple(c.values[i] for i in keep)) for c in self.columns
        )
        return Table(
            name=self.name,
            columns=columns,
            config=self.config,
            split_labels=tuple(self.split_labels[i] for i in keep),
        )

    @property
    def column_names(self) -> list[str]:
        return [c.name for c in self.columns]

    def column(self, name: str) -> Column | None:
        for candidate in self.columns:
            if candidate.name == name:
                return candidate
        return None

    def resolve(self, wanted: str) -> Column | None:
        """Resolve a requested column, tolerating case and spacing differences.

        Returns ``None`` rather than a near-match when ambiguous, so a checker reports
        INCONCLUSIVE instead of quietly checking the wrong column.
        """
        if not wanted:
            return None
        if (direct := self.column(wanted)) is not None:
            return direct
        target = re.sub(r"[^a-z0-9]", "", wanted.lower())
        matches = [c for c in self.columns if re.sub(r"[^a-z0-9]", "", c.name.lower()) == target]
        return matches[0] if len(matches) == 1 else None

    def scan(self, policy: ScanPolicy) -> ScanReport:
        if policy.is_full:
            return ScanReport(
                mode=FULL_SCAN,
                rows_scanned=self.num_rows,
                rows_total=self.num_rows,
                complete=True,
            )
        limit = policy.limit if policy.limit is not None else self.num_rows
        return ScanReport(
            mode=SAMPLE_SCAN,
            rows_scanned=min(limit, self.num_rows),
            rows_total=self.num_rows,
            complete=False,
            note=f"policy requested {policy.mode}",
        )


def _infer_dtype(values: tuple) -> str:
    if not values:
        return "empty"
    kinds = {type(v) for v in values if v is not None}
    if not kinds:
        return "null"
    non_null = [k for k in kinds if k is not type(None)]
    if not non_null:
        return "null"
    if len(non_null) == 1:
        kind = non_null[0]
        mapping = {bool: "bool", int: "int64", float: "float64", str: "string"}
        return mapping.get(kind, kind.__name__)
    return "mixed"


# --- shared expected-value parsing -------------------------------------------

_SET_RE = re.compile(r"\{([^}]*)\}")
# fullmatch, not search: a bare hyphen inside "2020-01-01" must not read as an interval.
# Typographic dashes are matched deliberately: publishers write intervals with an en or em
# dash rather than a hyphen, so both must be accepted.
_INTERVAL_RE = re.compile(r"(-?\d+(?:\.\d+)?)\s*(?:\.\.|[-–—])\s*(-?\d+(?:\.\d+)?)\s*")  # noqa: RUF001
_NUMBER_RE = re.compile(r"-?\d+(?:\.\d+)?")
_LEADING_COUNT_RE = re.compile(r"^\s*(\d+)\b")


def parse_number(text: str) -> float | None:
    match = _NUMBER_RE.search(text or "")
    return float(match.group(0)) if match else None


def parse_integer(text: str) -> int | None:
    value = parse_number(text)
    return int(value) if value is not None and value.is_integer() else None


def parse_set(text: str) -> set[str] | None:
    """Parse a ``{a, b, c}`` expectation into raw string members."""
    match = _SET_RE.search(text or "")
    if not match:
        return None
    members = [part.strip().strip("\"'") for part in match.group(1).split(",")]
    return {m for m in members if m}


def parse_interval(text: str) -> tuple[float, float] | None:
    """Parse an interval that constitutes the whole expectation, e.g. ``0..3``."""
    match = _INTERVAL_RE.fullmatch((text or "").strip())
    if not match:
        return None
    return float(match.group(1)), float(match.group(2))


def parse_leading_count(text: str) -> int | None:
    """Leading integer, for expectations such as ``5 features`` or ``12 columns``."""
    match = _LEADING_COUNT_RE.search(text or "")
    return int(match.group(1)) if match else None


def resolve_columns(table: Table, referenced: str) -> tuple[list[Column], list[str]]:
    """Split a ``referenced_column`` field into resolved columns and unresolved names."""
    wanted = [part.strip() for part in (referenced or "").split(";") if part.strip()]
    if not wanted:
        return [], []
    resolved: list[Column] = []
    missing: list[str] = []
    for name in wanted:
        column = table.resolve(name)
        if column is None:
            missing.append(name)
        else:
            resolved.append(column)
    return resolved, missing


def approximation_note(approximation: Approximation, tolerance: float | None) -> str | None:
    """Reason an approximate claim cannot be settled, or ``None`` if it can."""
    if approximation is Approximation.EXACT:
        return None
    if tolerance is not None:
        return None
    return (
        "claim is approximate and states no tolerance, so neither agreement nor "
        "disagreement can be established"
    )


def duplicate_semantics(claim: Claim) -> DuplicateExpectation:
    return claim.duplicate_expectation or DuplicateExpectation.NONE


def compare_set(members: set[str], observed: tuple) -> tuple[bool, list[str]]:
    """Test membership, comparing numerically when the expectation is numeric.

    Phase 3 found this necessary: ``heart_disease_uci`` stores ``sex``/``cp``/``fbs``/
    ``restecg``/``slope`` as ``float64``, so a stated ``{0, 1}`` stringifies to ``0.0``/``1.0``
    and never matched, producing a false contradiction for data that satisfies the claim.
    """
    numeric = {m: parse_number(m) for m in members}
    all_numeric = all(v is not None for v in numeric.values())
    targets = [v for v in numeric.values() if v is not None]

    unexpected: list[str] = []
    for value in observed:
        if all_numeric and targets:
            number = parse_number(str(value))
            if number is not None and any(
                math.isclose(number, target, rel_tol=1e-9, abs_tol=1e-9) for target in targets
            ):
                continue
        elif str(value) in members:
            continue
        unexpected.append(str(value))
    return (not unexpected), unexpected


def is_numeric_expectation(members: set[str]) -> bool:
    return all(parse_number(m) is not None for m in members)


__all__ = [
    "FULL_SCAN",
    "SAMPLE_SCAN",
    "ClaimType",
    "Column",
    "EvidenceRecord",
    "Outcome",
    "ScanPolicy",
    "ScanReport",
    "SemanticRole",
    "Table",
    "approximation_note",
    "duplicate_semantics",
    "enforce_sampling_rule",
    "field",
    "parse_integer",
    "parse_interval",
    "parse_leading_count",
    "parse_number",
    "parse_set",
    "resolve_columns",
]
