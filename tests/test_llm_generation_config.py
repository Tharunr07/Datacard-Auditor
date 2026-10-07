"""Tests for the generation output budget.

The first live Groq run returned JSON truncated mid-object at char 374 and char 9046. That is an
exhausted output budget, not a reasoning failure: ``openai/gpt-oss-120b`` bills its thinking
tokens against the same allowance, so a budget sized for the answer alone leaves nothing for the
claims payload.

These tests pin three things the previous run got wrong:

1. The budget is **configured and explicit**, not a literal buried in a method signature, so the
   value that produced a result is recorded beside that result.
2. The budget is **actually sent** to the provider.
3. Raising it changes **nothing** about validation, matching or scoring.

No test needs an API key, and no test asserts a model score.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from datacard_auditor.llm.evaluate_runner import run_evaluation, write_report
from datacard_auditor.llm.prompt import PROMPT_VERSION
from datacard_auditor.llm.providers import (
    API_STYLE_OPENAI,
    DEFAULT_MAX_OUTPUT_TOKENS,
    ENV_API_KEY,
    ENV_BASE_URL,
    ENV_MAX_OUTPUT_TOKENS,
    ENV_MIN_REQUEST_INTERVAL,
    ENV_MODEL,
    GENERATION_CONFIG_VERSION,
    ConfigurationError,
    LlmConfig,
    build_client,
)
from datacard_auditor.llm.types import LlmMessage

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLD_CSV = PROJECT_ROOT / "pilot" / "annotations" / "claims.csv"

SECRET = "gsk-not-a-real-key"
GROQ_ENV = {
    ENV_API_KEY: SECRET,
    ENV_MODEL: "openai/gpt-oss-120b",
    ENV_BASE_URL: "https://api.groq.com/openai/v1",
}


class _Recorder:
    """Captures the outgoing request instead of sending it."""

    def __init__(self, response: dict | None = None):
        self.response = response or {
            "choices": [{"message": {"role": "assistant", "content": '{"claims": []}'}}]
        }
        self.calls: list[dict] = []

    def __call__(self, url, headers, body, timeout):
        self.calls.append({"url": url, "headers": headers, "body": body})
        return self.response

    @property
    def max_tokens_sent(self) -> list[int]:
        return [call["body"]["max_tokens"] for call in self.calls]


class TestMaxTokensConfiguration:
    def test_default_budget_is_recorded_and_large(self):
        config = LlmConfig.from_env(GROQ_ENV)
        assert config.max_output_tokens == DEFAULT_MAX_OUTPUT_TOKENS

    def test_default_is_far_above_the_previous_implicit_value(self):
        """The first live run used 4000 and produced two truncated responses."""
        assert DEFAULT_MAX_OUTPUT_TOKENS > 4000
        assert DEFAULT_MAX_OUTPUT_TOKENS >= 16384

    def test_environment_can_raise_or_lower_the_budget(self):
        config = LlmConfig.from_env({**GROQ_ENV, ENV_MAX_OUTPUT_TOKENS: "32768"})
        assert config.max_output_tokens == 32768

    def test_non_integer_budget_is_rejected(self):
        with pytest.raises(ConfigurationError) as excinfo:
            LlmConfig.from_env({**GROQ_ENV, ENV_MAX_OUTPUT_TOKENS: "lots"})
        assert ENV_MAX_OUTPUT_TOKENS in str(excinfo.value)

    @pytest.mark.parametrize("value", ["0", "-1"])
    def test_non_positive_budget_is_rejected(self, value):
        with pytest.raises(ConfigurationError):
            LlmConfig.from_env({**GROQ_ENV, ENV_MAX_OUTPUT_TOKENS: value})

    def test_zero_budget_cannot_be_constructed_directly(self):
        with pytest.raises(ConfigurationError):
            LlmConfig(model="m", max_output_tokens=0)


class TestMaxTokensReachesTheProvider:
    def test_configured_budget_is_sent_in_the_request_body(self):
        client = build_client(GROQ_ENV)
        recorder = _Recorder()
        client.transport = recorder

        client.complete([LlmMessage(role="user", content="hi")])

        assert recorder.max_tokens_sent == [DEFAULT_MAX_OUTPUT_TOKENS]

    def test_explicit_argument_overrides_the_configured_budget(self):
        client = build_client({**GROQ_ENV, ENV_MAX_OUTPUT_TOKENS: "8192"})
        recorder = _Recorder()
        client.transport = recorder

        client.complete([LlmMessage(role="user", content="hi")], max_tokens=2048)

        assert recorder.max_tokens_sent == [2048]

    def test_no_literal_default_remains_in_the_signature(self):
        """A literal in the signature is how 4000 became invisible in the first run."""
        import inspect

        signature = inspect.signature(build_client(GROQ_ENV).__class__.complete)
        assert signature.parameters["max_tokens"].default is None

    def test_every_attempt_uses_the_budget(self):
        client = build_client(
            {**GROQ_ENV, ENV_MAX_OUTPUT_TOKENS: "9000", ENV_MIN_REQUEST_INTERVAL: "0"}
        )
        recorder = _Recorder()
        client.transport = recorder

        for _ in range(3):
            client.complete([LlmMessage(role="user", content="hi")])

        assert recorder.max_tokens_sent == [9000, 9000, 9000]


class TestGenerationConfigIsRecorded:
    def test_generation_config_reports_the_budget(self):
        config = LlmConfig.from_env({**GROQ_ENV, ENV_MAX_OUTPUT_TOKENS: "24576"})
        generation = config.generation_config()

        assert generation["max_output_tokens"] == 24576
        assert generation["generation_config_version"] == GENERATION_CONFIG_VERSION

    def test_generation_config_declares_the_backoff_policy(self):
        assert LlmConfig.from_env(GROQ_ENV).generation_config()["rate_limit_backoff"] is True

    def test_generation_config_carries_no_secret(self):
        generation = LlmConfig.from_env(GROQ_ENV).generation_config()
        assert SECRET not in json.dumps(generation)

    @staticmethod
    def _payload(tmp_path, monkeypatch, **env):
        for key, value in env.items():
            monkeypatch.setenv(key, value)
        monkeypatch.chdir(tmp_path)
        write_report(run_evaluation(dry_run=True), tmp_path / "out")
        return json.loads((tmp_path / "out" / "extraction-results.json").read_text("utf-8"))

    def test_result_file_has_a_separate_generation_block(self, tmp_path, monkeypatch):
        payload = self._payload(tmp_path, monkeypatch)

        assert "generation_configuration" in payload, (
            "generation settings must be distinguishable from extraction/scoring settings"
        )
        assert "extraction_configuration" in payload["protocol"]
        generation = payload["generation_configuration"]
        assert set(generation) >= {"max_output_tokens", "generation_config_version"}

    def test_generation_block_is_separate_from_the_protocol_block(self, tmp_path, monkeypatch):
        payload = self._payload(tmp_path, monkeypatch)
        assert "max_output_tokens" not in payload["protocol"], (
            "the budget belongs to the generation block, not the frozen protocol block"
        )
        assert "extraction_configuration" not in payload["generation_configuration"]

    def test_dry_run_records_no_budget_claim(self, tmp_path, monkeypatch):
        generation = self._payload(tmp_path, monkeypatch)["generation_configuration"]
        assert generation["max_output_tokens"] is None, (
            "a dry run makes no call, so no budget should be claimed"
        )
        assert generation["api_style"] == "none"

    def test_different_budgets_are_distinguishable_runs(self, tmp_path, monkeypatch):
        """Two runs differing only in budget must not look like the same generation."""
        first = LlmConfig.from_env({**GROQ_ENV, ENV_MAX_OUTPUT_TOKENS: "4000"}).generation_config()
        second = LlmConfig.from_env(
            {**GROQ_ENV, ENV_MAX_OUTPUT_TOKENS: "16384"}
        ).generation_config()

        assert first["max_output_tokens"] != second["max_output_tokens"]

    def test_prompt_version_is_unchanged_by_this_work(self, tmp_path, monkeypatch):
        payload = self._payload(tmp_path, monkeypatch)
        assert payload["protocol"]["prompt_version"] == PROMPT_VERSION


class TestTruncationHandlingIsDeterministic:
    @staticmethod
    def _payload(tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        write_report(run_evaluation(dry_run=True), tmp_path / "out")
        return json.loads((tmp_path / "out" / "extraction-results.json").read_text("utf-8"))

    """A larger budget must not change what happens to a still-truncated response."""

    def test_truncated_json_is_a_malformed_output_not_a_silent_partial(self):
        """Deterministic: the same truncated payload yields the same failure every time."""
        from datacard_auditor.llm.errors import MalformedOutputError
        from datacard_auditor.llm.validate import parse_response

        truncated = '{"claims": [{"quote": "The dataset has 10 rows.", "claim_type": "row count"'
        outcomes = []
        for _ in range(3):
            with pytest.raises(MalformedOutputError):
                parse_response(truncated)
            outcomes.append("MalformedOutputError")

        assert outcomes == ["MalformedOutputError"] * 3

    def test_truncated_response_raises_rather_than_returning_partial_claims(self):
        from datacard_auditor.llm.errors import MalformedOutputError
        from datacard_auditor.llm.validate import parse_response

        with pytest.raises(MalformedOutputError) as excinfo:
            parse_response('{"claims": [{"quote": "unterminated')

        assert "valid JSON" in str(excinfo.value)

    def test_an_empty_budget_does_not_silently_pass(self):
        """A provider returning empty content must fail, not score as 'no claims found'."""
        from datacard_auditor.llm.errors import ProviderError
        from datacard_auditor.llm.providers import _extract_text

        with pytest.raises(ProviderError):
            _extract_text({"choices": [{"message": {"content": None}}]}, API_STYLE_OPENAI)

    def test_generation_config_records_no_partial_acceptance_flag(self, tmp_path, monkeypatch):
        """There is no 'accept whatever came back' switch; failures stay counted as failures."""
        payload = self._payload(tmp_path, monkeypatch)
        generation = payload["generation_configuration"]
        for permissive_flag in ("accept_partial", "tolerate_truncation", "best_effort"):
            assert permissive_flag not in generation


class TestCredentialIsNeverWritten:
    def test_no_env_var_overrides_put_the_key_in_the_result_file(self, tmp_path, monkeypatch):
        monkeypatch.setenv(ENV_API_KEY, SECRET)
        monkeypatch.setenv(ENV_MODEL, "openai/gpt-oss-120b")
        monkeypatch.setenv(ENV_BASE_URL, "https://api.groq.com/openai/v1")
        monkeypatch.setenv(ENV_MAX_OUTPUT_TOKENS, "16384")
        monkeypatch.chdir(tmp_path)

        write_report(run_evaluation(dry_run=True), tmp_path / "out")

        for name in ("extraction-results.json", "extraction-results.csv"):
            text = (tmp_path / "out" / name).read_text("utf-8")
            assert SECRET not in text, f"{name} contains the credential"
            assert "gsk-" not in text, f"{name} contains a credential-shaped string"

    def test_generation_config_never_carries_the_key(self):
        generation = LlmConfig.from_env(GROQ_ENV).generation_config()
        assert "api_key" not in generation
        assert "key" not in json.dumps(generation).lower()

    def test_gold_register_untouched_by_budget_work(self, tmp_path, monkeypatch):
        before = GOLD_CSV.read_bytes()
        monkeypatch.chdir(tmp_path)
        write_report(run_evaluation(dry_run=True), tmp_path / "out")
        assert GOLD_CSV.read_bytes() == before
