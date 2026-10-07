"""Tests for rate-limit backoff.

A 20-card evaluation against a provider enforcing 8,000 tokens per minute will exceed the limit
mid-run. Retrying immediately, as the pipeline originally did, fails all three attempts inside
milliseconds and reports the model as incapable when the real cause was quota exhaustion.

These tests pin that the provider's stated delay is honoured and that an injected ``sleep`` is
used instead of real time, so the suite stays fast and offline.
"""

from __future__ import annotations

import io
import json
import urllib.error

import pytest

from datacard_auditor.llm.errors import ProviderError
from datacard_auditor.llm.pipeline import ClaimExtractor, RunStatus
from datacard_auditor.llm.providers import LlmConfig, _retry_after
from datacard_auditor.llm.types import Documentation, LlmMessage

SECRET = "gsk-not-a-real-key"

CONFIG = LlmConfig(
    model="openai/gpt-oss-120b",
    base_url="https://api.groq.com/openai/v1",
    api_style="openai",
)

INNER_JSON = json.dumps(
    {
        "claims": [
            {
                "quote": "The dataset has 10 rows.",
                "claim_type": "row count",
                "testability": "testable",
                "count_unit": "rows",
                "doc_location": "README.md",
                "expected_value": "10",
            }
        ]
    }
)
GOOD_BODY = json.dumps({"choices": [{"message": {"role": "assistant", "content": INNER_JSON}}]})

RATE_LIMIT_BODY = (
    '{"error":{"message":"Rate limit reached for model `openai/gpt-oss-120b` in organization '
    "`org_abc` service tier `on_demand` on tokens per minute (TPM): Limit 8000, Used 7646, "
    "Requested 3226. Please try again in 21.54s. Need more tokens? Upgrade to Dev Tier today "
    'at https://console.groq.com/settings/billing","type":"tokens","code":"rate_limit_exceeded"}}'
)


def _http_error(code: int, body: str, headers: dict | None = None) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        url="https://api.groq.com/openai/v1/chat/completions",
        code=code,
        msg="err",
        hdrs=None,
        fp=io.BytesIO(body.encode()),
    )


class TestRetryAfterParsing:
    def test_reads_groqs_seconds_from_the_message(self):
        exc = _http_error(429, RATE_LIMIT_BODY)
        assert _retry_after(exc, RATE_LIMIT_BODY) == pytest.approx(21.54, abs=0.01)

    def test_reads_milliseconds_as_fractional_seconds(self):
        body = "Rate limit reached. Please try again in 712.5ms."
        assert _retry_after(_http_error(429, body), body) == pytest.approx(0.7125, abs=0.001)

    def test_reads_a_bare_seconds_phrase(self):
        body = "Please try again in 5s."
        assert _retry_after(_http_error(429, body), body) == pytest.approx(5.0)

    def test_absent_hint_yields_none(self):
        body = "Rate limit reached. No delay given."
        assert _retry_after(_http_error(429, body), body) is None

    def test_absurd_delay_is_capped(self):
        body = "Please try again in 99999s."
        assert _retry_after(_http_error(429, body), body) == pytest.approx(75.0)

    def test_non_numeric_hint_yields_none(self):
        body = "Please try again in a while."
        assert _retry_after(_http_error(429, body), body) is None


class TestProviderErrorCarriesTheHint:
    def test_rate_limit_error_exposes_retry_after(self):
        from datacard_auditor.llm.providers import AnthropicClient

        def transport(url, headers, body, timeout):
            raise _http_error(429, RATE_LIMIT_BODY)

        client = AnthropicClient(config=CONFIG, api_key=SECRET, transport=transport)

        with pytest.raises(ProviderError) as excinfo:
            client.complete([LlmMessage(role="user", content="hi")])

        error = excinfo.value
        assert error.is_rate_limited is True
        assert error.retry_after == pytest.approx(21.54, abs=0.01)

    def test_auth_failure_is_not_treated_as_rate_limited(self):
        from datacard_auditor.llm.providers import AnthropicClient

        def transport(url, headers, body, timeout):
            raise _http_error(401, '{"error":{"message":"invalid api key"}}')

        client = AnthropicClient(config=CONFIG, api_key=SECRET, transport=transport)

        with pytest.raises(ProviderError) as excinfo:
            client.complete([LlmMessage(role="user", content="hi")])

        assert excinfo.value.is_rate_limited is False
        assert excinfo.value.retry_after is None

    def test_server_error_is_retryable_but_uses_default_backoff(self):
        from datacard_auditor.llm.providers import AnthropicClient

        def transport(url, headers, body, timeout):
            raise _http_error(503, "service unavailable")

        client = AnthropicClient(config=CONFIG, api_key=SECRET, transport=transport)

        with pytest.raises(ProviderError) as excinfo:
            client.complete([LlmMessage(role="user", content="hi")])

        assert excinfo.value.retry_after is None


class _RateLimitedThenOk:
    """Fails with the provider's stated delay, then succeeds."""

    def __init__(self, failures: int):
        self.failures = failures
        self.calls = 0

    def complete(self, messages, *, max_tokens: int = 4000) -> str:
        self.calls += 1
        if self.calls <= self.failures:
            raise ProviderError(f"HTTP 429 from Groq: {RATE_LIMIT_BODY}", retry_after=21.0)
        # A client returns the model's text; unwrapping the envelope is the adapter's job.
        return INNER_JSON


class TestPipelineHonoursBackoff:
    def test_rate_limited_run_waits_then_succeeds(self):
        client = _RateLimitedThenOk(failures=2)
        slept: list[float] = []
        extractor = ClaimExtractor(client, max_attempts=3, sleep=slept.append)

        result = extractor.extract(Documentation(dataset="ds", text="The dataset has 10 rows."))

        assert result.status is RunStatus.OK
        assert result.claim_count == 1
        assert slept == [21.0, 21.0], "each rate-limited attempt must wait the stated delay"

    def test_a_non_rate_limited_failure_does_not_sleep(self):
        class _BadJson:
            def __init__(self):
                self.calls = 0

            def complete(self, messages, *, max_tokens: int = 4000) -> str:
                self.calls += 1
                return "not json"

        slept: list[float] = []
        extractor = ClaimExtractor(_BadJson(), max_attempts=3, sleep=slept.append)

        result = extractor.extract(Documentation(dataset="ds", text="The dataset has 10 rows."))

        assert result.status is RunStatus.FAILED
        assert result.failure_kind.value == "invalid_response"
        assert slept == [], "a malformed response is not a quota problem"

    def test_exhausting_attempts_while_rate_limited_still_fails_cleanly(self):
        client = _RateLimitedThenOk(failures=99)
        slept: list[float] = []
        extractor = ClaimExtractor(client, max_attempts=3, sleep=slept.append)

        result = extractor.extract(Documentation(dataset="ds", text="The dataset has 10 rows."))

        assert result.status is RunStatus.FAILED
        assert client.calls == 3
        assert len(slept) == 2, "no sleep after the final attempt"

    def test_rate_limit_failure_is_recorded_as_an_invalid_response(self):
        """The pipeline's metric taxonomy has no rate-limit bucket; it lands in invalid_responses.

        The retry count still shows the throttling, and the per-dataset reason keeps the HTTP
        status, so a reader can tell quota exhaustion apart from a model that answered badly.
        """
        client = _RateLimitedThenOk(failures=99)
        extractor = ClaimExtractor(client, max_attempts=2, sleep=lambda _s: None)

        result = extractor.extract(Documentation(dataset="ds", text="The dataset has 10 rows."))

        assert result.failure_kind.value == "invalid_response"
        assert "429" in "; ".join(result.errors)


class TestBackoffDoesNotChangeValidationSemantics:
    def test_the_prompt_and_taxonomy_are_untouched_by_backoff(self):
        """Backoff is a transport concern only: same claims are accepted as before."""
        client = _RateLimitedThenOk(failures=1)
        extractor = ClaimExtractor(client, max_attempts=3, sleep=lambda _s: None)

        with_backoff = extractor.extract(
            Documentation(dataset="ds", text="The dataset has 10 rows.")
        )

        clean = ClaimExtractor(_RateLimitedThenOk(failures=0), max_attempts=3).extract(
            Documentation(dataset="ds", text="The dataset has 10 rows.")
        )

        assert with_backoff.claim_count == clean.claim_count == 1
        assert with_backoff.claims[0].claim_type == clean.claims[0].claim_type
