"""Errors raised during LLM claim extraction.

Every failure mode is a distinct type so the pipeline can decide whether retrying could
possibly help. A malformed output is retried; an unsupported claim type is not, because a
different attempt will not suddenly make the taxonomy accept it.
"""

from __future__ import annotations


class ExtractionError(Exception):
    """Base class for any extraction failure."""


class ProviderError(ExtractionError):
    """The model could not be reached, or returned an empty response.

    ``retry_after`` carries the provider's own rate-limit delay in seconds when it supplied one
    (Groq reports ``Please try again in 21.54s``). Honouring it is the difference between a
    retry that succeeds and one that burns the quota again immediately.
    """

    def __init__(self, message: str, *, retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after

    @property
    def is_rate_limited(self) -> bool:
        return self.retry_after is not None


class MalformedOutputError(ExtractionError):
    """The model response was not the expected JSON structure."""


class UnsupportedClaimTypeError(ExtractionError):
    """The model emitted a claim type outside the MVP taxonomy."""


class MissingParameterError(ExtractionError):
    """A required parameter for the claim type was absent."""


class QuoteNotFoundError(ExtractionError):
    """The quoted text does not appear in the documentation.

    The most important guardrail in the pipeline: a quote that cannot be located is a
    fabricated quote, and a fabricated quote invalidates the whole extraction.
    """


class InferredScopeError(ExtractionError):
    """A config or split was emitted that the documentation does not state."""


class CompoundClaimError(ExtractionError):
    """One quote bundled several assertions instead of one atomic claim."""


class DocumentationCorruptedError(ExtractionError):
    """The documentation is too corrupted to support trustworthy extraction."""


__all__ = [
    "CompoundClaimError",
    "DocumentationCorruptedError",
    "ExtractionError",
    "InferredScopeError",
    "MalformedOutputError",
    "MissingParameterError",
    "ProviderError",
    "QuoteNotFoundError",
    "UnsupportedClaimTypeError",
]
