"""Extraction pipeline.

Orchestration only. It builds the prompt, calls the model, parses the response, validates it,
and converts accepted claims into Phase 2 schema objects. It never touches dataset contents and
never produces a verdict.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from datacard_auditor._compat import StrEnum
from datacard_auditor.llm.prompt import build_system_prompt, build_user_prompt, checker_for
from datacard_auditor.llm.types import (
    Documentation,
    ExtractedClaim,
    LlmClient,
    LlmMessage,
)
from datacard_auditor.llm.validate import (
    detect_corruption,
    parse_response,
    parse_response_lenient,
    validate_claims,
    validate_claims_individually,
)
from datacard_auditor.schema import (
    Approximation,
    Claim,
    ClaimType,
    CountUnit,
    DuplicateExpectation,
    Testability,
)

from .errors import (
    DocumentationCorruptedError,
    ExtractionError,
    MalformedOutputError,
    ProviderError,
    UnsupportedClaimTypeError,
)

logger = logging.getLogger(__name__)

DEFAULT_MAX_ATTEMPTS = 3

# Retrying these is pointless: a different attempt will not widen the taxonomy or invent a
# parameter the model was never going to produce.
_NON_RETRYABLE = (UnsupportedClaimTypeError, DocumentationCorruptedError)


def _classify(exc: ExtractionError) -> FailureKind:
    """Route a failure to exactly one metric bucket, by type rather than by wording."""
    if isinstance(exc, DocumentationCorruptedError):
        return FailureKind.CORRUPTED
    if isinstance(exc, UnsupportedClaimTypeError):
        return FailureKind.UNSUPPORTED_CLAIM_TYPE
    return FailureKind.INVALID_RESPONSE


class RunStatus(StrEnum):
    OK = "ok"
    FAILED = "failed"


class FailureKind(StrEnum):
    """Why an extraction failed. Recorded so metrics never depend on message wording."""

    INVALID_RESPONSE = "invalid_response"
    UNSUPPORTED_CLAIM_TYPE = "unsupported_claim_type"
    CORRUPTED = "corrupted_documentation"


@dataclass
class ExtractionResult:
    """Outcome of extracting from one documentation body."""

    dataset: str
    status: RunStatus
    claims: list[Claim] = field(default_factory=list)
    drafts: list[ExtractedClaim] = field(default_factory=list)
    attempts: int = 0
    corruption: dict = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    rejected: list[str] = field(default_factory=list)
    # Classification survives alongside the message, so callers can route a failure without
    # matching on wording that may change.
    failure_kind: FailureKind = FailureKind.INVALID_RESPONSE

    @property
    def claim_count(self) -> int:
        return len(self.claims)


class ClaimExtractor:
    """Extract claims from dataset documentation using a model.

    Args:
        client: Model interface. Tests inject a stub; nothing here needs credentials.
        max_attempts: Retries for retryable failures such as malformed JSON.
        allow_corrupted: Extract from corrupted documentation, forcing claims to
            ``cannot-verify``. When False, corrupted documentation is refused outright.
        sleep: Injected delay function, so tests exercise rate-limit backoff without waiting.
    """

    def __init__(
        self,
        client: LlmClient,
        *,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
        allow_corrupted: bool = False,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.client = client
        self.max_attempts = max_attempts
        self.allow_corrupted = allow_corrupted
        self._sleep = sleep

    def extract(
        self,
        documentation: Documentation,
        *,
        claim_id_prefix: str = "LLM",
        start_index: int = 1,
        isolate_claim_failures: bool = False,
    ) -> ExtractionResult:
        """Extract claims from documentation.

        ``isolate_claim_failures`` keeps one malformed or invalid claim from
        discarding the rest: per-item parse and validation errors are recorded on
        ``ExtractionResult.rejected`` and the accepted claims are still converted.
        The default strict behaviour is unchanged.
        """
        corruption = detect_corruption(documentation.text)
        if corruption["corrupted"] and not self.allow_corrupted:
            return ExtractionResult(
                dataset=documentation.dataset,
                status=RunStatus.FAILED,
                corruption=corruption,
                errors=[
                    "documentation is corrupted; extraction refused so no claim is built on "
                    "unreadable text"
                ],
                failure_kind=FailureKind.CORRUPTED,
            )

        messages = [
            LlmMessage(role="system", content=build_system_prompt()),
            LlmMessage(role="user", content=build_user_prompt(documentation)),
        ]

        last_error: ExtractionError | None = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                raw = self.client.complete(messages)
            except ProviderError as exc:
                # A rate-limited provider states how long to wait; waiting out the limit is the
                # only retry that can succeed, and retrying immediately just burns the quota.
                last_error = exc
                if exc.retry_after and attempt < self.max_attempts:
                    # No point waiting out a limit we will not then use.
                    logger.warning(
                        "rate limited on attempt %s; waiting %.1fs", attempt, exc.retry_after
                    )
                    self._sleep(exc.retry_after)
                else:
                    logger.warning("provider failure on attempt %s: %s", attempt, exc)
                continue
            except Exception as exc:
                last_error = ProviderError(f"{type(exc).__name__}: {exc}")
                logger.warning("provider failure on attempt %s: %s", attempt, exc)
                continue

            if not raw or not raw.strip():
                last_error = MalformedOutputError("model returned an empty response")
                continue

            try:
                if isolate_claim_failures:
                    drafts, rejected = parse_response_lenient(raw)
                    accepted, validation_rejected = validate_claims_individually(
                        drafts,
                        documentation.text,
                        corrupted=bool(corruption["corrupted"]),
                    )
                    rejected.extend(validation_rejected)
                else:
                    drafts = parse_response(raw)
                    accepted = validate_claims(
                        drafts,
                        documentation.text,
                        corrupted=bool(corruption["corrupted"]),
                    )
                    rejected = []
            except ExtractionError as exc:
                last_error = exc
                if isinstance(exc, _NON_RETRYABLE):
                    return ExtractionResult(
                        dataset=documentation.dataset,
                        status=RunStatus.FAILED,
                        attempts=attempt,
                        corruption=corruption,
                        errors=[f"{type(exc).__name__}: {exc}"],
                        failure_kind=_classify(exc),
                    )
                logger.warning("retryable failure on attempt %s: %s", attempt, exc)
                continue

            claims: list[Claim] = []
            kept_drafts: list[ExtractedClaim] = []
            index = start_index
            for draft in accepted:
                try:
                    converted = self._to_claim(
                        draft,
                        documentation,
                        claim_id_prefix=claim_id_prefix,
                        index=index,
                        corrupted=bool(corruption["corrupted"]),
                    )
                    if isolate_claim_failures:
                        # Enforce the Claim schema per claim, so one invalid
                        # claim cannot take the whole extraction down.
                        converted.validate()
                except Exception as exc:
                    if not isolate_claim_failures:
                        raise
                    rejected.append(
                        f"claim ({draft.claim_type!r} at {draft.doc_location!r}): "
                        f"{type(exc).__name__}: {exc}"
                    )
                    continue
                claims.append(converted)
                kept_drafts.append(draft)
                index += 1

            return ExtractionResult(
                dataset=documentation.dataset,
                status=RunStatus.OK,
                claims=claims,
                drafts=kept_drafts,
                attempts=attempt,
                corruption=corruption,
                rejected=rejected,
            )

        return ExtractionResult(
            dataset=documentation.dataset,
            status=RunStatus.FAILED,
            attempts=self.max_attempts,
            corruption=corruption,
            errors=[f"{type(last_error).__name__}: {last_error}"] if last_error else [],
            failure_kind=_classify(last_error) if last_error else FailureKind.INVALID_RESPONSE,
        )

    def _to_claim(
        self,
        draft: ExtractedClaim,
        documentation: Documentation,
        *,
        claim_id_prefix: str,
        index: int,
        corrupted: bool,
    ) -> Claim:
        """Convert a validated draft into a Phase 2 schema ``Claim``.

        A claim extracted from corrupted documentation is forced to ``cannot-verify``: text
        that cannot be read reliably cannot support a checkable expectation.
        """
        testability = draft.testability
        notes = draft.notes
        if corrupted and testability == Testability.TESTABLE.value:
            testability = Testability.CANNOT_VERIFY.value
            notes = (
                f"{notes} | documentation is corrupted, so testability was downgraded to "
                "cannot-verify"
            ).strip(" |")

        return Claim(
            claim_id=f"{claim_id_prefix}-{index:04d}",
            dataset=documentation.dataset,
            claim_type=ClaimType(draft.claim_type),
            quote=draft.quote,
            doc_location=draft.doc_location,
            testability=Testability(testability),
            applicable_checker=checker_for(draft.claim_type),
            referenced_column=draft.referenced_column,
            expected_value=draft.expected_value,
            notes=notes,
            dataset_revision=documentation.dataset_revision,
            documentation_revision=documentation.documentation_revision,
            config=draft.config,
            split=draft.split,
            count_unit=CountUnit(draft.count_unit) if draft.count_unit else None,
            approximation=Approximation(draft.approximation)
            if draft.approximation
            else Approximation.EXACT,
            duplicate_expectation=DuplicateExpectation(draft.duplicate_expectation)
            if draft.duplicate_expectation
            else None,
            source_row_claim_type=draft.claim_type,
        )


__all__ = ["ClaimExtractor", "ExtractionResult", "RunStatus"]
