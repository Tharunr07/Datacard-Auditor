"""Claim taxonomy v1.

Derived from the 125 claims annotated in Phase 1. Seven MVP types are preserved unchanged in
meaning; five are added to close gaps that the pilot actually exposed.

Deliberately **not** added, despite appearing in the Phase 1 notes: a separate claim type for
extraction method, for data-quality/formatting, and for intended use. Each is real, but none
was among the gaps Phase 2 was scoped to close, and inventing categories the evidence does
not demand is the failure mode this taxonomy exists to avoid. Extraction method is carried by
``PROVENANCE``; dirty numeric formatting is carried by ``VALUE_RANGE`` with a reduced
``strictness``. The residual gaps are recorded in ``docs/claim-taxonomy-v1.md``.
"""

from __future__ import annotations

from datacard_auditor._compat import StrEnum

TAXONOMY_VERSION = "1.0"


class ClaimType(StrEnum):
    """A claim type, each with a defined parameter set and testability rule."""

    # --- MVP types, preserved -------------------------------------------------
    ROW_COUNT = "row count"
    COLUMN_SCHEMA = "column presence/types"
    MISSING_VALUES = "missing values"
    DATE_RANGE = "date range"
    CLASS_BALANCE = "class/group balance"
    DUPLICATES = "duplicates"
    VALUE_RANGE = "value range"

    # --- added in v1 to close Phase 1 gaps ------------------------------------
    SYNTHETIC_DATA = "synthetic or generated data"
    PROVENANCE = "provenance or attribution"
    DOCUMENTATION_PRESENCE = "documentation presence"
    DOCUMENTATION_INTEGRITY = "documentation integrity"
    DERIVED_FORMULA = "derived value formula"


MVP_TYPES: frozenset[ClaimType] = frozenset(
    {
        ClaimType.ROW_COUNT,
        ClaimType.COLUMN_SCHEMA,
        ClaimType.MISSING_VALUES,
        ClaimType.DATE_RANGE,
        ClaimType.CLASS_BALANCE,
        ClaimType.DUPLICATES,
        ClaimType.VALUE_RANGE,
    }
)
NEW_TYPES: frozenset[ClaimType] = frozenset(ClaimType) - MVP_TYPES

ALL_TYPES: frozenset[ClaimType] = frozenset(ClaimType)


class Testability(StrEnum):
    """Annotation-time judgement, recorded before any checker runs.

    Distinct from a verdict. Testability says whether a checker *could* adjudicate the claim;
    it says nothing about the outcome.
    """

    __test__ = False  # not a pytest test class, despite the name

    TESTABLE = "testable"
    AMBIGUOUS = "ambiguous"
    CANNOT_VERIFY = "cannot-verify"


class CountUnit(StrEnum):
    """Unit for a count claim. Phase 1 found ``row count`` used for files, not rows."""

    ROWS = "rows"
    FILES = "files"
    RECORDS = "records"
    DOCUMENTS = "documents"
    EXAMPLES = "examples"


class Approximation(StrEnum):
    """How precisely the publisher states the expectation.

    Phase 1 found both hedges (``~300 patients``) and intervals where a single value is
    implied (``123-125 rows for training``).

    An interval that *is* the claim is not approximate: a date range of ``2000 - 2026`` is
    stated exactly. Only a hedge, or an interval standing in for a single implied value,
    counts as approximate.
    """

    EXACT = "exact"
    APPROXIMATE = "approximate"


class DuplicateExpectation(StrEnum):
    """What a duplicates claim asserts. Phase 1 found duplicates declared intentional."""

    NONE = "none"
    PRESENT_BY_DESIGN = "present by design"
    COUNT = "count"


class Severity(StrEnum):
    """Severity of a finding, distinct from claim testability."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


# Legacy values recorded during Phase 1, mapped to the v1 taxonomy.
#
# Phase 1 artifacts are immutable audit records, so ``pilot/annotations/claims.csv`` is not
# rewritten. Legacy rows are mapped on read instead, and ``tests/test_schema.py`` asserts that
# all 125 migrate with nothing dropped.
LEGACY_TYPE_MAP: dict[str, ClaimType] = {
    "row count": ClaimType.ROW_COUNT,
    "column presence/types": ClaimType.COLUMN_SCHEMA,
    "missing values": ClaimType.MISSING_VALUES,
    "date range": ClaimType.DATE_RANGE,
    "class/group balance": ClaimType.CLASS_BALANCE,
    "duplicates": ClaimType.DUPLICATES,
    "value range": ClaimType.VALUE_RANGE,
    # Phase 1 recorded 19 claims as outside the MVP list. Each maps to the v1 type that now
    # expresses it; `notes` on the original row remains the authoritative detail.
    "non-mvp (outside MVP taxonomy)": ClaimType.PROVENANCE,
}


def migrate_legacy_type(legacy: str) -> ClaimType:
    """Map a Phase 1 ``claim_type`` string to its v1 type.

    Migration is idempotent. Once Protocol 1.1 reannotation wrote v1 taxonomy strings
    directly into the register, a row may already carry one, so a string that is itself a v1
    type resolves to itself. A Phase 1 legacy label still maps through ``LEGACY_TYPE_MAP``,
    so no historical row changes meaning.

    Raises:
        ValueError: if the value is neither a legacy label nor a v1 type, so a typo cannot
            silently pass.
    """
    try:
        return LEGACY_TYPE_MAP[legacy]
    except KeyError:
        pass
    try:
        return ClaimType(legacy)
    except ValueError:
        raise ValueError(f"unmapped legacy claim type: {legacy!r}") from None
