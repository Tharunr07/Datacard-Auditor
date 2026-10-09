"""Types exchanged with the extraction model.

The request carries **documentation text only**. There is deliberately no field for a
dataset path, a table, or any data-derived value: the model is structurally unable to see
dataset contents, because the type it is given has nowhere to put them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from datacard_auditor.schema import Approximation, CountUnit, DuplicateExpectation, Testability

# The MVP taxonomy the extractor may emit. Anything else is rejected, not coerced.
MVP_CLAIM_TYPES: tuple[str, ...] = (
    "row count",
    "column presence/types",
    "missing values",
    "date range",
    "class/group balance",
    "duplicates",
    "value range",
)

REQUIRED_PARAMETERS: dict[str, tuple[str, ...]] = {
    "row count": ("count_unit",),
    "duplicates": ("duplicate_expectation",),
}

CHECKER_FOR_CLAIM_TYPE: dict[str, str] = {
    "row count": "row_count_check",
    "column presence/types": "column_schema_check",
    "missing values": "missing_values_check",
    "date range": "date_range_check",
    "class/group balance": "class_balance_check",
    "duplicates": "duplicates_check",
    "value range": "value_range_check",
}

COUNT_UNITS = tuple(u.value for u in CountUnit)
DUPLICATE_EXPECTATIONS = tuple(d.value for d in DuplicateExpectation)
APPROXIMATIONS = tuple(a.value for a in Approximation)
TESTABILITIES = tuple(t.value for t in Testability)


@dataclass(frozen=True)
class Documentation:
    """Publisher documentation for one dataset, and nothing else."""

    dataset: str
    text: str
    documentation_url: str = ""
    dataset_revision: str = ""
    documentation_revision: str = ""


@dataclass(frozen=True)
class LlmMessage:
    role: str
    content: str


@dataclass(frozen=True)
class ExtractionRequest:
    """What the model is shown. Documentation only, by construction.

    This dataclass is **not** used by the extraction path: ``ClaimExtractor.extract()`` builds its
    messages directly from ``build_system_prompt()`` and ``build_user_prompt()``. It is retained
    as the declared shape of a request.

    Its ``max_claims`` field has been removed. It carried a second literal claim cap, nothing ever
    constructed or read it, and with ``DEFAULT_MAX_CLAIMS`` at 52 a stale ``25`` here would
    contradict the approved value in a second place. There is now exactly one source of truth for
    the advisory cap: ``datacard_auditor.llm.prompt.DEFAULT_MAX_CLAIMS``, pinned by
    ``tests/test_llm_extraction.py``.
    """

    documentation: Documentation


@runtime_checkable
class LlmClient(Protocol):
    """Minimal model interface, so tests need no network and no credentials."""

    def complete(self, messages: list[LlmMessage], *, max_tokens: int = 4000) -> str:
        """Return the model's raw text response."""
        ...


@dataclass
class ExtractedClaim:
    """One claim as emitted by the model, before it becomes a schema ``Claim``."""

    quote: str
    doc_location: str
    claim_type: str
    testability: str
    expected_value: str
    referenced_column: str = ""
    count_unit: str | None = None
    approximation: str | None = None
    duplicate_expectation: str | None = None
    config: str = ""
    split: str = ""
    notes: str = ""
    warnings: list[str] = field(default_factory=list)

    def to_payload(self) -> dict:
        payload = {
            "quote": self.quote,
            "doc_location": self.doc_location,
            "claim_type": self.claim_type,
            "testability": self.testability,
            "expected_value": self.expected_value,
            "referenced_column": self.referenced_column,
            "notes": self.notes,
        }
        for optional in (
            "count_unit",
            "approximation",
            "duplicate_expectation",
            "config",
            "split",
        ):
            value = getattr(self, optional)
            if value:
                payload[optional] = value
        return payload


__all__ = [
    "APPROXIMATIONS",
    "CHECKER_FOR_CLAIM_TYPE",
    "COUNT_UNITS",
    "DUPLICATE_EXPECTATIONS",
    "MVP_CLAIM_TYPES",
    "REQUIRED_PARAMETERS",
    "TESTABILITIES",
    "Documentation",
    "ExtractedClaim",
    "ExtractionRequest",
    "LlmClient",
    "LlmMessage",
]
