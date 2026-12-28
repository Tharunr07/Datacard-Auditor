"""Formal schemas for claims and verdicts (taxonomy v1).

Phase 2. Defines the shape of an annotated claim and of a verification outcome. No checker
logic and no verdicts are produced here; this package only states and validates the contract.
"""

from .claim import (
    REQUIRED_CLAIM_COLUMNS,
    Claim,
    claim_from_row,
    infer_approximation,
    load_claims,
    registry_revisions,
)
from .errors import SchemaError
from .taxonomy import (
    ALL_TYPES,
    LEGACY_TYPE_MAP,
    MVP_TYPES,
    NEW_TYPES,
    TAXONOMY_VERSION,
    Approximation,
    ClaimType,
    CountUnit,
    DuplicateExpectation,
    Severity,
    Testability,
    migrate_legacy_type,
)
from .verdict import CheckerRef, Evidence, Verdict, VerdictStatus, write_verdicts

__all__ = [
    "ALL_TYPES",
    "LEGACY_TYPE_MAP",
    "MVP_TYPES",
    "NEW_TYPES",
    "REQUIRED_CLAIM_COLUMNS",
    "TAXONOMY_VERSION",
    "Approximation",
    "CheckerRef",
    "Claim",
    "ClaimType",
    "CountUnit",
    "DuplicateExpectation",
    "Evidence",
    "SchemaError",
    "Severity",
    "Testability",
    "Verdict",
    "VerdictStatus",
    "claim_from_row",
    "infer_approximation",
    "load_claims",
    "migrate_legacy_type",
    "registry_revisions",
    "write_verdicts",
]
