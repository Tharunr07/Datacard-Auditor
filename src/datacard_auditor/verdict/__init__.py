"""The verdict layer.

Converts deterministic checker outcomes into the four project verdicts. This is the boundary
between observing data and asserting something about a publisher's claim.

It does not inspect data, and it does not replace the checkers: it consumes their results.
"""

from .mapping import (
    AMBIGUITY_MARKERS,
    INSUFFICIENCY_MARKERS,
    NON_OUTCOME_CATEGORIES,
    MappingDecision,
    MappingRule,
    decide,
    to_verdict,
    verdicts_for,
)

__all__ = [
    "AMBIGUITY_MARKERS",
    "INSUFFICIENCY_MARKERS",
    "NON_OUTCOME_CATEGORIES",
    "MappingDecision",
    "MappingRule",
    "decide",
    "to_verdict",
    "verdicts_for",
]
