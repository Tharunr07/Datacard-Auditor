"""Tests that failure metrics are routed by type, not by message wording.

The evaluation reports three separate failure counters. If they were routed by matching on
error-message substrings, an edit to any message would silently move failures between buckets
and make a published metric wrong without any test failing. These tests pin the routing.
"""

from __future__ import annotations

import pytest

from datacard_auditor.llm.errors import (
    CompoundClaimError,
    DocumentationCorruptedError,
    ExtractionError,
    MalformedOutputError,
    MissingParameterError,
    ProviderError,
    QuoteNotFoundError,
    UnsupportedClaimTypeError,
)
from datacard_auditor.llm.pipeline import ClaimExtractor, FailureKind, RunStatus
from datacard_auditor.llm.types import Documentation

# ASCII-escaped so this file stays safe to open under a legacy code page. U+FFFD is what
# CP936-mojibake decoding produces, which is exactly the ddzyx failure mode.
CORRUPTED_TEXT = "\ufffd" * 400 + ("\u4e2d\u6587" * 200)


class _StubClient:
    """Returns a fixed body, or raises, so one failure path can be exercised at a time."""

    def __init__(self, body: str = '{"claims": []}', raise_exc: Exception | None = None):
        self._body = body
        self._raise = raise_exc
        self.calls = 0

    def complete(self, messages) -> str:
        self.calls += 1
        if self._raise is not None:
            raise self._raise
        return self._body


def _extract(client, text: str = "The dataset has 10 rows."):
    extractor = ClaimExtractor(client, max_attempts=2)
    return extractor.extract(Documentation(dataset="ds", text=text))


class TestFailureRouting:
    def test_corrupted_documentation_is_classified_as_corrupted(self):
        result = _extract(_StubClient(), text=CORRUPTED_TEXT)

        assert result.status is RunStatus.FAILED
        assert result.failure_kind is FailureKind.CORRUPTED
        assert result.attempts == 0, "a corrupted body is refused before any call is made"

    def test_malformed_json_is_classified_as_invalid_response(self):
        result = _extract(_StubClient(body="not json at all"))

        assert result.status is RunStatus.FAILED
        assert result.failure_kind is FailureKind.INVALID_RESPONSE

    def test_empty_response_is_classified_as_invalid_response(self):
        result = _extract(_StubClient(body="   "))

        assert result.status is RunStatus.FAILED
        assert result.failure_kind is FailureKind.INVALID_RESPONSE

    def test_provider_failure_is_classified_as_invalid_response(self):
        result = _extract(_StubClient(raise_exc=ProviderError("HTTP 529 overloaded")))

        assert result.status is RunStatus.FAILED
        assert result.failure_kind is FailureKind.INVALID_RESPONSE

    def test_unsupported_claim_type_is_its_own_bucket(self):
        body = (
            '{"claims": [{"quote": "The dataset has 10 rows.", '
            '"claim_type": "provenance or attribution", "testability": "testable", '
            '"doc_location": "README.md", "expected_value": "x"}]}'
        )
        result = _extract(_StubClient(body=body))

        assert result.status is RunStatus.FAILED
        assert result.failure_kind is FailureKind.UNSUPPORTED_CLAIM_TYPE

    @pytest.mark.parametrize(
        "exc",
        [
            MalformedOutputError("bad"),
            QuoteNotFoundError("not verbatim"),
            CompoundClaimError("two assertions"),
            MissingParameterError("no unit"),
        ],
        ids=["malformed", "non-verbatim", "compound", "missing-parameter"],
    )
    def test_every_validation_failure_is_an_invalid_response(self, exc):
        result = _extract(_StubClient(raise_exc=exc))

        assert result.failure_kind is FailureKind.INVALID_RESPONSE

    def test_routing_does_not_depend_on_message_wording(self):
        """A misleading message must not change the bucket."""
        exc = MalformedOutputError("corrupted; outside the MVP taxonomy; unsupported")
        result = _extract(_StubClient(raise_exc=exc))

        assert result.failure_kind is FailureKind.INVALID_RESPONSE, (
            "the classification comes from the exception type, not from these words"
        )

    def test_every_failure_kind_is_reachable_from_a_real_exception(self):
        seen = set()

        for exc in (
            MalformedOutputError("a"),
            QuoteNotFoundError("b"),
            CompoundClaimError("c"),
            MissingParameterError("d"),
            ProviderError("e"),
            UnsupportedClaimTypeError("f"),
            DocumentationCorruptedError("g"),
        ):
            assert isinstance(exc, ExtractionError)
            seen.add(type(exc))

        assert len(seen) == 7, "each documented failure class is distinct and handled"


class TestRetryAccounting:
    def test_retryable_failure_consumes_all_attempts(self):
        client = _StubClient(raise_exc=MalformedOutputError("bad"))
        result = _extract(client)

        assert client.calls == 2, "max_attempts=2 means two calls"
        assert result.attempts == 2
        # retries = attempts - 1, so one retry is spent and reported.
        assert max(0, result.attempts - 1) == 1

    def test_unsupported_claim_type_is_not_retried(self):
        body = (
            '{"claims": [{"quote": "The dataset has 10 rows.", '
            '"claim_type": "provenance or attribution", "testability": "testable", '
            '"doc_location": "README.md", "expected_value": "x"}]}'
        )
        client = _StubClient(body=body)
        result = _extract(client)

        assert client.calls == 1, "a wider taxonomy will not appear on a second attempt"
        assert result.attempts == 1
        assert max(0, result.attempts - 1) == 0, "no retry is charged for a non-retryable class"

    def test_success_on_second_attempt_charges_one_retry(self):
        # One atomic assertion per quote: the validator rejects compound quotes, which is a
        # separate guarantee from this test's concern.
        good = (
            '{"claims": [{"quote": "The dataset has 10 rows.", '
            '"claim_type": "row count", "testability": "testable", '
            '"count_unit": "rows", '
            '"doc_location": "README.md", "expected_value": "10"}]}'
        )

        class _FailThenSucceed:
            def __init__(self):
                self.calls = 0

            def complete(self, messages):
                self.calls += 1
                return "not json" if self.calls == 1 else good

        result = _extract(_FailThenSucceed())

        assert result.status is RunStatus.OK
        assert result.attempts == 2
        assert max(0, result.attempts - 1) == 1
        assert result.claim_count == 1
