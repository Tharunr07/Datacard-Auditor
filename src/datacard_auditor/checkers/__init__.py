"""Deterministic checkers for MVP claim types.

Each checker compares a claim against the data and returns a :class:`CheckResult` carrying
structured evidence. No verdict is produced here, and no LLM is involved.

Full dataset scans are the default. A partial scan may contradict a claim but can never
confirm one; that rule is enforced centrally in :func:`base.enforce_sampling_rule`.
"""

from .base import (
    FULL_SCAN,
    SAMPLE_SCAN,
    CheckResult,
    Column,
    EvidenceRecord,
    Outcome,
    ScanPolicy,
    ScanReport,
    SemanticRole,
    Table,
    enforce_sampling_rule,
    resolve_columns,
)
from .registry import MVP_CLAIM_TYPES, REGISTRY, checker_for, run, supported_claim_types

__all__ = [
    "FULL_SCAN",
    "MVP_CLAIM_TYPES",
    "REGISTRY",
    "SAMPLE_SCAN",
    "CheckResult",
    "Column",
    "EvidenceRecord",
    "Outcome",
    "ScanPolicy",
    "ScanReport",
    "SemanticRole",
    "Table",
    "checker_for",
    "enforce_sampling_rule",
    "resolve_columns",
    "run",
    "supported_claim_types",
]
