"""Tests for request pacing.

The gen-v1 live run completed 10 of 19 cards because Groq's 8,000 tokens-per-minute window was
exhausted partway through. ``Retry-After`` backoff could not fix that: it acts only *after* a 429,
by which point the request has already consumed an attempt and the card can still fail once its
attempts are gone.

Pacing prevents the 429 instead of recovering from it. These tests verify the arithmetic with an
injected clock, so they are deterministic and instant.
"""

from __future__ import annotations

import json

import pytest

from datacard_auditor.llm.errors import ProviderError
from datacard_auditor.llm.evaluate_runner import run_evaluation, write_report
from datacard_auditor.llm.providers import (
    DEFAULT_MIN_REQUEST_INTERVAL,
    ENV_API_KEY,
    ENV_BASE_URL,
    ENV_MAX_OUTPUT_TOKENS,
    ENV_MIN_REQUEST_INTERVAL,
    ENV_MODEL,
    TRANSPORT_CONFIG_VERSION,
    ConfigurationError,
    LlmConfig,
    RequestGate,
    build_client,
)
from datacard_auditor.llm.types import LlmMessage

SECRET = "gsk-not-a-real-key"
GROQ_ENV = {
    ENV_API_KEY: SECRET,
    ENV_MODEL: "openai/gpt-oss-120b",
    ENV_BASE_URL: "https://api.groq.com/openai/v1",
    ENV_MAX_OUTPUT_TOKENS: "16384",
    ENV_MIN_REQUEST_INTERVAL: "0",
}


class _FakeClock:
    """Monotonic clock that only advances when something sleeps."""

    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


class _Recorder:
    def __init__(self, response: dict | None = None, raise_exc: Exception | None = None):
        self.response = response or {
            "choices": [{"message": {"role": "assistant", "content": '{"claims": []}'}}]
        }
        self.raise_exc = raise_exc
        self.calls: list[dict] = []

    def __call__(self, url, headers, body, timeout):
        self.calls.append({"url": url, "headers": headers, "body": body})
        if self.raise_exc is not None:
            raise self.raise_exc
        return self.response


class TestRequestGateArithmetic:
    def test_first_request_waits_nothing(self):
        clock = _FakeClock()
        gate = RequestGate(60.0, monotonic=clock.monotonic, sleep=clock.sleep)

        assert gate.wait() == 0.0
        assert clock.sleeps == []

    def test_second_request_waits_the_full_interval(self):
        clock = _FakeClock()
        gate = RequestGate(60.0, monotonic=clock.monotonic, sleep=clock.sleep)

        gate.wait()
        gate.wait()

        assert clock.sleeps == [60.0]

    def test_nineteen_cards_each_wait_once_between_calls(self):
        """The 19-card run: 18 inter-request gaps at the configured interval."""
        clock = _FakeClock()
        gate = RequestGate(60.0, monotonic=clock.monotonic, sleep=clock.sleep)

        for _ in range(19):
            gate.wait()

        assert len(clock.sleeps) == 18
        assert clock.sleeps == [60.0] * 18
        assert clock.now == pytest.approx(18 * 60.0)

    def test_elapsed_time_over_the_interval_reduces_the_wait(self):
        clock = _FakeClock()
        gate = RequestGate(60.0, monotonic=clock.monotonic, sleep=clock.sleep)

        gate.wait()
        clock.now += 45.0  # the request itself took 45 seconds
        gate.wait()

        assert clock.sleeps == [15.0], "only the remaining gap is waited out"

    def test_a_slow_request_implies_no_extra_wait(self):
        clock = _FakeClock()
        gate = RequestGate(60.0, monotonic=clock.monotonic, sleep=clock.sleep)

        gate.wait()
        clock.now += 120.0  # a slow generation already exceeded the interval
        gate.wait()

        assert clock.sleeps == []

    def test_zero_interval_never_sleeps(self):
        clock = _FakeClock()
        gate = RequestGate(0.0, monotonic=clock.monotonic, sleep=clock.sleep)

        for _ in range(5):
            gate.wait()

        assert clock.sleeps == []

    def test_negative_interval_is_clamped_to_zero(self):
        clock = _FakeClock()
        gate = RequestGate(-5.0, monotonic=clock.monotonic, sleep=clock.sleep)

        gate.wait()
        gate.wait()

        assert gate.min_interval == 0.0
        assert clock.sleeps == []

    def test_waits_are_recorded_for_diagnostics(self):
        clock = _FakeClock()
        gate = RequestGate(60.0, monotonic=clock.monotonic, sleep=clock.sleep)

        gate.wait()
        gate.wait()
        gate.wait()

        assert gate.waits == [60.0, 60.0]


class TestIntervalConfiguration:
    def test_default_is_sixty_seconds(self):
        assert DEFAULT_MIN_REQUEST_INTERVAL == 60.0

    def test_environment_overrides_the_interval(self):
        config = LlmConfig.from_env({**GROQ_ENV, ENV_MIN_REQUEST_INTERVAL: "15"})
        assert config.min_request_interval == 15.0

    def test_zero_disables_pacing(self):
        config = LlmConfig.from_env({**GROQ_ENV, ENV_MIN_REQUEST_INTERVAL: "0"})
        assert config.min_request_interval == 0.0

    def test_fractional_intervals_are_allowed(self):
        config = LlmConfig.from_env({**GROQ_ENV, ENV_MIN_REQUEST_INTERVAL: "0.5"})
        assert config.min_request_interval == 0.5

    def test_non_numeric_interval_is_rejected(self):
        with pytest.raises(ConfigurationError) as excinfo:
            LlmConfig.from_env({**GROQ_ENV, ENV_MIN_REQUEST_INTERVAL: "soon"})
        assert ENV_MIN_REQUEST_INTERVAL in str(excinfo.value)

    def test_negative_interval_is_rejected(self):
        with pytest.raises(ConfigurationError):
            LlmConfig.from_env({**GROQ_ENV, ENV_MIN_REQUEST_INTERVAL: "-30"})

    def test_direct_construction_rejects_a_negative_interval(self):
        with pytest.raises(ConfigurationError):
            LlmConfig(model="m", min_request_interval=-1.0)

    def test_default_fits_the_eight_thousand_tpm_window(self):
        """A 60 s floor holds a worst-case request inside 8,000 tokens per minute.

        The largest pilot card produces a ~2,900-token prompt; a reasoning model adds thinking
        tokens to the same allowance, so one request can reach ~5,000. At one request per minute
        that is ~5,000 tokens/minute, inside the limit with headroom rather than at its edge.
        """
        worst_case_request_tokens = 5000
        limit = 8000
        per_minute = worst_case_request_tokens / (DEFAULT_MIN_REQUEST_INTERVAL / 60.0)
        assert per_minute < limit
        # And it leaves genuine headroom, not a rounding-error margin.
        assert per_minute < limit * 0.75


class TestPacingAppliesToEveryRequest:
    def test_two_calls_through_one_client_are_spaced(self):
        clock = _FakeClock()
        client = build_client({**GROQ_ENV, ENV_MIN_REQUEST_INTERVAL: "30"})
        client.gate = RequestGate(30.0, monotonic=clock.monotonic, sleep=clock.sleep)
        recorder = _Recorder()
        client.transport = recorder

        client.complete([LlmMessage(role="user", content="hi")])
        client.complete([LlmMessage(role="user", content="hi again")])

        assert len(recorder.calls) == 2
        assert clock.sleeps == [30.0], "the second call waited"

    def test_pacing_does_not_delay_a_single_call(self):
        clock = _FakeClock()
        client = build_client({**GROQ_ENV, ENV_MIN_REQUEST_INTERVAL: "30"})
        client.gate = RequestGate(30.0, monotonic=clock.monotonic, sleep=clock.sleep)
        client.transport = _Recorder()

        client.complete([LlmMessage(role="user", content="hi")])

        assert clock.sleeps == [], "the first request is never delayed"

    def test_pacing_applies_before_a_failing_request_too(self):
        """A retry enters the window like any other request, so it is paced too."""
        clock = _FakeClock()
        client = build_client({**GROQ_ENV, ENV_MIN_REQUEST_INTERVAL: "30"})
        client.gate = RequestGate(30.0, monotonic=clock.monotonic, sleep=clock.sleep)
        client.transport = _Recorder(raise_exc=ProviderError("boom", retry_after=5.0))

        for _ in range(2):
            with pytest.raises(ProviderError):
                client.complete([LlmMessage(role="user", content="hi")])

        # Two requests means one gap: the first is never delayed.
        assert clock.sleeps == [30.0]

    def test_retry_after_backoff_is_unchanged_and_composes_with_pacing(self):
        """Pacing is additive: the provider's own delay is still honoured separately."""
        from datacard_auditor.llm.pipeline import ClaimExtractor

        slept: list[float] = []

        class _AlwaysRateLimited:
            def __init__(self):
                self.calls = 0

            def complete(self, messages, *, max_tokens=None):
                self.calls += 1
                raise ProviderError("HTTP 429", retry_after=7.0)

        client = _AlwaysRateLimited()
        extractor = ClaimExtractor(client, max_attempts=3, sleep=slept.append)
        result = extractor.extract(
            __import__("datacard_auditor.llm.types", fromlist=["Documentation"]).Documentation(
                dataset="ds", text="The dataset has 10 rows."
            )
        )

        assert slept == [7.0, 7.0], "Retry-After behaviour is exactly as before"
        assert result.status.value == "failed"

    def test_pacing_never_alters_request_content(self):
        """Pacing must not touch the prompt: same body before and after the wait."""
        client = build_client(GROQ_ENV)
        recorder = _Recorder()
        client.transport = recorder
        messages = [LlmMessage(role="user", content="documentation text")]

        client.complete(messages)

        assert recorder.calls[0]["body"]["messages"] == [
            {"role": "user", "content": "documentation text"}
        ]
        assert "system" not in recorder.calls[0]["body"]


class TestTransportMetadata:
    def test_transport_config_reports_the_interval_and_version(self):
        config = LlmConfig.from_env({**GROQ_ENV, ENV_MIN_REQUEST_INTERVAL: "45"})
        transport = config.transport_config()

        assert transport["min_request_interval_seconds"] == 45.0
        assert transport["transport_config_version"] == TRANSPORT_CONFIG_VERSION
        assert transport["retry_after_backoff"] is True

    def test_transport_config_carries_no_secret(self):
        transport = LlmConfig.from_env(GROQ_ENV).transport_config()
        assert SECRET not in json.dumps(transport)
        assert "key" not in json.dumps(transport).lower()

    @staticmethod
    def _payload(tmp_path, monkeypatch, **env):
        for key, value in env.items():
            monkeypatch.setenv(key, value)
        monkeypatch.chdir(tmp_path)
        write_report(run_evaluation(dry_run=True), tmp_path / "out")
        return json.loads((tmp_path / "out" / "extraction-results.json").read_text("utf-8"))

    def test_result_file_has_a_separate_transport_block(self, tmp_path, monkeypatch):
        payload = self._payload(tmp_path, monkeypatch)

        assert "transport_configuration" in payload
        assert set(payload["transport_configuration"]) >= {
            "min_request_interval_seconds",
            "transport_config_version",
        }

    def test_transport_block_is_separate_from_protocol_and_generation(self, tmp_path, monkeypatch):
        payload = self._payload(tmp_path, monkeypatch)

        assert "min_request_interval_seconds" not in payload["protocol"]
        assert "min_request_interval_seconds" not in payload["generation_configuration"]
        assert "max_output_tokens" not in payload["transport_configuration"]

    def test_dry_run_claims_no_pacing(self, tmp_path, monkeypatch):
        transport = self._payload(tmp_path, monkeypatch)["transport_configuration"]
        assert transport["min_request_interval_seconds"] is None, (
            "a dry run makes no request, so no interval should be claimed"
        )

    def test_different_intervals_are_distinguishable_runs(self):
        first = LlmConfig.from_env({**GROQ_ENV, ENV_MIN_REQUEST_INTERVAL: "0"}).transport_config()
        second = LlmConfig.from_env({**GROQ_ENV, ENV_MIN_REQUEST_INTERVAL: "60"}).transport_config()
        assert first["min_request_interval_seconds"] != second["min_request_interval_seconds"]


class TestPacingDoesNotChangeExperimentSemantics:
    @staticmethod
    def _payload(tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        write_report(run_evaluation(dry_run=True), tmp_path / "out")
        return json.loads((tmp_path / "out" / "extraction-results.json").read_text("utf-8"))

    def test_pacing_is_not_applied_to_the_dry_run_client(self):
        """A dry run must not gain a 60-second-per-card delay."""
        import time

        started = time.monotonic()
        run_evaluation(dry_run=True)
        assert time.monotonic() - started < 30.0, "a dry run must not sleep between cards"

    def test_prompt_version_is_untouched_by_pacing(self, tmp_path, monkeypatch):
        from datacard_auditor.llm.prompt import PROMPT_VERSION

        payload = self._payload(tmp_path, monkeypatch)
        assert payload["protocol"]["prompt_version"] == PROMPT_VERSION

    def test_gold_register_is_untouched(self, tmp_path, monkeypatch):
        from pathlib import Path

        gold = Path(__file__).resolve().parents[1] / "pilot" / "annotations" / "claims.csv"
        before = gold.read_bytes()
        self._payload(tmp_path, monkeypatch)
        assert gold.read_bytes() == before
