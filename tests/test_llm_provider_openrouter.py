"""Tests for OpenRouter as a configured OpenAI-compatible provider.

OpenRouter is reached through the existing provider abstraction rather than a new adapter:
its base URL is a host the style inference has never seen, and an unrecognised host is
already treated as OpenAI-compatible. These tests pin that reasoning down, because three of
its consequences are silent rather than loud:

* **The wrong dialect.** Sending the Anthropic Messages shape to an OpenAI-compatible host
  returns a parseable HTTP error, not a crash, so a dialect mistake would surface as 19 failed
  datasets instead of an obvious configuration error.
* **A mislabelled provider.** The recorded ``provider`` label is what identifies a run in its
  metadata. ``openrouter.ai`` reads as neither ``openai`` nor ``anthropic``, so the fallback
  path must produce a distinct label; a substring collision would silently misattribute every
  result produced against it.
* **Credential leakage.** The key must reach the auth header and appear nowhere else: not in
  the URL, the request body, ``repr``, ``redacted()``, a result file, or an error message.

No test needs an API key or network access: every request is served by a stub transport.
"""

from __future__ import annotations

import io
import json
import urllib.error
from pathlib import Path

import pytest

from datacard_auditor.llm import connectivity as connectivity_module
from datacard_auditor.llm.connectivity import PROBE_PROMPT, check
from datacard_auditor.llm.errors import ProviderError
from datacard_auditor.llm.providers import (
    API_STYLE_ANTHROPIC,
    API_STYLE_OPENAI,
    DEFAULT_BASE_URL,
    DEFAULT_MAX_OUTPUT_TOKENS,
    DEFAULT_MIN_REQUEST_INTERVAL,
    ENV_API_KEY,
    ENV_BASE_URL,
    ENV_MODEL,
    LlmConfig,
    MissingCredentialError,
    build_client,
)
from datacard_auditor.llm.types import LlmMessage

PROJECT_ROOT = Path(__file__).resolve().parents[1]

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = "example-vendor/example-model-slug"
SECRET = "sk-or-v1-not-a-real-key-0123456789"

OPENROUTER_ENV = {
    ENV_API_KEY: SECRET,
    ENV_MODEL: OPENROUTER_MODEL,
    ENV_BASE_URL: OPENROUTER_BASE_URL,
}

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = "openai/gpt-oss-120b"
GROQ_ENV = {
    ENV_API_KEY: SECRET,
    ENV_MODEL: GROQ_MODEL,
    ENV_BASE_URL: GROQ_BASE_URL,
}


class _Recorder:
    """Captures the request instead of sending it."""

    def __init__(self, response: dict | None = None, raise_exc: Exception | None = None):
        self.response = response or {
            "choices": [{"message": {"role": "assistant", "content": '{"claims": []}'}}]
        }
        self.raise_exc = raise_exc
        self.calls: list[tuple[str, dict, dict, float]] = []

    def __call__(self, url, headers, body, timeout):
        self.calls.append((url, headers, body, timeout))
        if self.raise_exc is not None:
            raise self.raise_exc
        return self.response

    @property
    def last(self) -> tuple[str, dict, dict, float]:
        return self.calls[-1]


def _client(env: dict[str, str] | None = None, response: dict | None = None, **kwargs):
    client = build_client(env if env is not None else OPENROUTER_ENV, **kwargs)
    recorder = _Recorder(response)
    client.transport = recorder
    return client, recorder


class TestOpenRouterConfiguration:
    def test_base_url_resolves_to_the_chat_completions_endpoint(self):
        config = LlmConfig.from_env(OPENROUTER_ENV)

        assert config.base_url == OPENROUTER_BASE_URL
        assert config.endpoint == OPENROUTER_ENDPOINT
        assert "/v1/messages" not in config.endpoint

    def test_openrouter_host_infers_the_openai_dialect(self):
        assert LlmConfig.from_env(OPENROUTER_ENV).api_style == API_STYLE_OPENAI

    def test_no_api_style_variable_is_required(self):
        """Inference alone is sufficient; an operator needs no dialect override."""
        assert "DATACARD_LLM_API_STYLE" not in OPENROUTER_ENV
        assert LlmConfig.from_env(OPENROUTER_ENV).api_style == API_STYLE_OPENAI

    def test_explicit_api_style_is_honoured_when_given(self):
        env = {**OPENROUTER_ENV, "DATACARD_LLM_API_STYLE": API_STYLE_ANTHROPIC}

        assert LlmConfig.from_env(env).api_style == API_STYLE_ANTHROPIC

    def test_invalid_api_style_is_rejected(self):
        env = {**OPENROUTER_ENV, "DATACARD_LLM_API_STYLE": "openrouter"}

        with pytest.raises(Exception) as excinfo:
            LlmConfig.from_env(env)
        assert "DATACARD_LLM_API_STYLE" in str(excinfo.value)

    @pytest.mark.parametrize(
        "base_url",
        [
            "https://openrouter.ai/api/v1/",
            "https://openrouter.ai/api/v1",
            "https://openrouter.ai/api/v1/chat/completions",
        ],
        ids=["trailing-slash", "plain", "full-path"],
    )
    def test_no_url_variant_duplicates_the_path_segment(self, base_url):
        env = {**OPENROUTER_ENV, ENV_BASE_URL: base_url}

        assert LlmConfig.from_env(env).endpoint == OPENROUTER_ENDPOINT

    def test_provider_label_identifies_openrouter_distinctly(self):
        """A collision here would misattribute every result produced against this host."""
        label = LlmConfig.from_env(OPENROUTER_ENV).provider

        assert label == "openrouter"
        assert label not in ("openai", "anthropic", "groq")

    def test_relative_base_url_is_rejected(self):
        env = {**OPENROUTER_ENV, ENV_BASE_URL: "openrouter.ai/api/v1"}

        with pytest.raises(Exception) as excinfo:
            LlmConfig.from_env(env)
        assert ENV_BASE_URL in str(excinfo.value)

    def test_non_http_scheme_is_rejected(self):
        env = {**OPENROUTER_ENV, ENV_BASE_URL: "ftp://openrouter.ai/api/v1"}

        with pytest.raises(Exception) as excinfo:
            LlmConfig.from_env(env)
        assert ENV_BASE_URL in str(excinfo.value)


class TestModelIdIsNeverSubstituted:
    @pytest.mark.parametrize(
        "model",
        [
            "example-vendor/example-model-slug",
            "example-vendor/example-model-slug:free",
            "openai/gpt-oss-120b",
            "anthropic/claude-test-alias",
        ],
    )
    def test_configured_model_reaches_the_request_verbatim(self, model):
        client, recorder = _client({**OPENROUTER_ENV, ENV_MODEL: model})

        client.complete([LlmMessage(role="user", content="hi")], max_tokens=7)

        assert recorder.last[2]["model"] == model
        assert client.config.model == model

    def test_no_fallback_model_is_chosen_when_the_variable_is_unset(self):
        env = {k: v for k, v in OPENROUTER_ENV.items() if k != ENV_MODEL}

        with pytest.raises(Exception) as excinfo:
            LlmConfig.from_env(env)
        assert ENV_MODEL in str(excinfo.value)

    def test_a_model_served_by_another_vendor_is_not_relabelled(self):
        """A Groq slug stays verbatim: OpenRouter fronts many vendors' catalogues."""
        client, recorder = _client()

        client.complete([LlmMessage(role="user", content="hi")])

        assert recorder.last[2]["model"] == OPENROUTER_MODEL
        assert "openrouter/" not in recorder.last[2]["model"]


class TestAuthenticationHeader:
    def test_credential_travels_only_in_the_bearer_header(self):
        client, recorder = _client()

        client.complete([LlmMessage(role="user", content="hi")])

        headers = recorder.last[1]
        assert headers["authorization"] == f"Bearer {SECRET}"
        assert "x-api-key" not in headers

    def test_credential_is_absent_from_the_url_and_the_body(self):
        client, recorder = _client()

        client.complete([LlmMessage(role="user", content="hi")])

        url, headers, body, _timeout = recorder.last
        assert SECRET not in url
        assert SECRET not in json.dumps(body)
        assert [h for h, v in headers.items() if SECRET in str(v)] == ["authorization"]

    def test_no_optional_attribution_headers_are_added(self):
        """OpenRouter's optional referral headers are non-secret but unnecessary.

        Sending them would add request surface the project does not need and would make two
        runs differ in transport for no recorded reason.
        """
        client, recorder = _client()

        client.complete([LlmMessage(role="user", content="hi")])

        assert set(recorder.last[1]) == {"authorization", "content-type", "user-agent"}

    def test_system_prompt_becomes_a_system_message(self):
        client, recorder = _client()

        client.complete(
            [
                LlmMessage(role="system", content="SYSTEM"),
                LlmMessage(role="user", content="USER"),
            ]
        )

        body = recorder.last[2]
        assert body["messages"][0] == {"role": "system", "content": "SYSTEM"}
        assert "system" not in body, "the OpenAI dialect has no top-level system field"

    def test_text_is_read_from_the_first_choice(self):
        client, _ = _client()

        assert client.complete([LlmMessage(role="user", content="hi")]) == '{"claims": []}'


class TestFailsClosedBeforeAnyRequest:
    def test_missing_credential_raises_without_calling_the_provider(self):
        env = {k: v for k, v in OPENROUTER_ENV.items() if k != ENV_API_KEY}

        with pytest.raises(MissingCredentialError) as excinfo:
            build_client(env, transport=_Recorder())
        assert ENV_API_KEY in str(excinfo.value)

    def test_blank_credential_is_treated_as_missing(self):
        env = {**OPENROUTER_ENV, ENV_API_KEY: "   "}

        with pytest.raises(MissingCredentialError):
            build_client(env, transport=_Recorder())

    def test_missing_model_raises_without_calling_the_provider(self):
        env = {k: v for k, v in OPENROUTER_ENV.items() if k != ENV_MODEL}

        with pytest.raises(Exception) as excinfo:
            build_client(env, transport=_Recorder())
        assert ENV_MODEL in str(excinfo.value)

    def test_an_emptied_client_refuses_to_call_the_provider(self):
        recorder = _Recorder()
        client = build_client(OPENROUTER_ENV, transport=recorder)
        client.api_key = ""

        with pytest.raises(MissingCredentialError):
            client.complete([LlmMessage(role="user", content="hi")])
        assert recorder.calls == [], "no request may be attempted without a credential"

    def test_alternative_credential_variable_name_is_honoured(self):
        env = {
            ENV_MODEL: OPENROUTER_MODEL,
            ENV_BASE_URL: OPENROUTER_BASE_URL,
            "DATACARD_LLM_API_KEY_ENV": "OTHER_LLM_KEY",
            "OTHER_LLM_KEY": SECRET,
        }

        client, recorder = _client(env)

        assert client.config.api_key_env == "OTHER_LLM_KEY"
        client.complete([LlmMessage(role="user", content="hi")])
        assert recorder.last[1]["authorization"] == f"Bearer {SECRET}"

    def test_connectivity_probe_reports_the_missing_variable_not_its_value(self):
        ok, detail = check({ENV_MODEL: OPENROUTER_MODEL, ENV_BASE_URL: OPENROUTER_BASE_URL})

        assert ok is False
        assert ENV_API_KEY in detail
        assert SECRET not in detail

    def test_connectivity_probe_refuses_to_substitute_another_provider(self):
        ok, detail = check({ENV_API_KEY: SECRET, ENV_BASE_URL: OPENROUTER_BASE_URL})

        assert ok is False
        assert ENV_MODEL in detail
        assert "provider=" not in detail


class TestResponseHandling:
    @pytest.mark.parametrize(
        "response",
        [
            {"error": {"message": "No auth credentials found", "code": 401}},
            {"error": {"message": "Provider returned error"}},
            {"choices": []},
            {"choices": [{"message": {"content": None}}]},
            {"choices": [{"message": {"content": ""}}]},
            {"choices": [{"finish_reason": "error", "message": {}}]},
        ],
        ids=[
            "auth-error-envelope",
            "provider-error-envelope",
            "no-choices",
            "null-content",
            "empty-content",
            "no-message-content",
        ],
    )
    def test_unusable_responses_raise_rather_than_parsing_as_empty(self, response):
        client, _ = _client(response=response)

        with pytest.raises(ProviderError):
            client.complete([LlmMessage(role="user", content="hi")])

    def test_http_error_names_the_endpoint_and_never_the_credential(self):
        recorder = _Recorder()
        recorder.raise_exc = urllib.error.HTTPError(
            OPENROUTER_ENDPOINT,
            401,
            "Unauthorized",
            {},
            io.BytesIO(b'{"error":{"message":"No auth credentials found"}}'),
        )
        client, _ = _client()
        client.transport = recorder

        with pytest.raises(ProviderError) as excinfo:
            client.complete([LlmMessage(role="user", content="hi")])

        message = str(excinfo.value)
        assert "401" in message
        assert "chat/completions" in message
        assert SECRET not in message

    def test_rate_limit_carries_the_providers_own_delay(self):
        recorder = _Recorder()
        recorder.raise_exc = urllib.error.HTTPError(
            OPENROUTER_ENDPOINT,
            429,
            "Too Many Requests",
            {"Retry-After": "12.5"},
            io.BytesIO(b'{"error":{"message":"Rate limit exceeded"}}'),
        )
        client, _ = _client()
        client.transport = recorder

        with pytest.raises(ProviderError) as excinfo:
            client.complete([LlmMessage(role="user", content="hi")])

        assert excinfo.value.is_rate_limited
        assert excinfo.value.retry_after == 12.5
        assert SECRET not in str(excinfo.value)

    def test_connection_failure_names_the_configured_endpoint(self):
        recorder = _Recorder()
        recorder.raise_exc = urllib.error.URLError("name resolution failed")
        client, _ = _client()
        client.transport = recorder

        with pytest.raises(ProviderError) as excinfo:
            client.complete([LlmMessage(role="user", content="hi")])

        assert OPENROUTER_ENDPOINT in str(excinfo.value)

    def test_timeout_is_passed_to_the_transport(self):
        client, recorder = _client({**OPENROUTER_ENV, "DATACARD_LLM_TIMEOUT": "45"})

        client.complete([LlmMessage(role="user", content="hi")])

        assert recorder.last[3] == 45.0


class TestSecretNeverEscapes:
    def test_repr_never_shows_the_key(self):
        client, _ = _client()
        assert SECRET not in repr(client)

    def test_redacted_reports_only_the_variable_name(self):
        client, _ = _client()
        redacted = client.config.redacted()

        assert redacted["api_key_env"] == ENV_API_KEY
        assert redacted["credential_present"] is True
        assert redacted["provider"] == "openrouter"
        assert SECRET not in json.dumps(redacted)

    def test_generation_and_transport_blocks_carry_no_key(self):
        client, _ = _client()

        for block in (client.config.generation_config(), client.config.transport_config()):
            assert SECRET not in json.dumps(block)

    def test_a_probe_through_openrouter_reports_redacted_metadata(self, monkeypatch):
        client, recorder = _client()
        monkeypatch.setattr(connectivity_module, "build_client", lambda environ=None, **kw: client)

        ok, detail = check(OPENROUTER_ENV)

        assert ok is True
        assert "provider=openrouter" in detail
        assert f"dialect={API_STYLE_OPENAI}" in detail
        assert f"credential_var={ENV_API_KEY}" in detail
        assert OPENROUTER_ENDPOINT in detail
        assert SECRET not in detail
        assert recorder.last[2]["messages"] == [{"role": "user", "content": PROBE_PROMPT}]

    def test_no_repository_file_contains_an_openrouter_key_literal(self):
        """Documentation and source must carry no key-shaped OpenRouter string."""
        offenders: list[str] = []
        for path in list(PROJECT_ROOT.rglob("*.md")) + list((PROJECT_ROOT / "src").rglob("*.py")):
            if any(part in {".git", ".venv", "node_modules", "__pycache__"} for part in path.parts):
                continue
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                if "sk-or-v1-" in line and len(line.split("sk-or-v1-")[-1].strip("\"' ,)")) > 20:
                    offenders.append(f"{path.relative_to(PROJECT_ROOT)}: sk-or-v1-...")
        assert not offenders, f"possible hardcoded credentials: {offenders}"


class TestGroqIsUnaffected:
    def test_groq_configuration_resolves_exactly_as_before(self):
        config = LlmConfig.from_env(GROQ_ENV)

        assert config.api_style == API_STYLE_OPENAI
        assert config.provider == "groq"
        assert config.endpoint == "https://api.groq.com/openai/v1/chat/completions"
        assert config.model == GROQ_MODEL

    def test_groq_uses_the_same_bearer_authentication(self):
        client, recorder = _client(GROQ_ENV)

        client.complete([LlmMessage(role="user", content="hi")])

        assert recorder.last[1]["authorization"] == f"Bearer {SECRET}"
        assert recorder.last[1].keys() == {"authorization", "content-type", "user-agent"}

    def test_groq_keeps_its_own_transport_defaults(self):
        """Adding a second provider must not move the pacing or output budget of the first."""
        config = LlmConfig.from_env(GROQ_ENV)

        assert config.min_request_interval == DEFAULT_MIN_REQUEST_INTERVAL
        assert config.max_output_tokens == DEFAULT_MAX_OUTPUT_TOKENS

    def test_the_anthropic_default_is_unchanged(self):
        config = LlmConfig.from_env({ENV_API_KEY: SECRET, ENV_MODEL: "claude-test"})

        assert config.base_url == DEFAULT_BASE_URL == "https://api.anthropic.com"
        assert config.api_style == API_STYLE_ANTHROPIC
        assert config.endpoint == "https://api.anthropic.com/v1/messages"

    def test_switching_between_providers_is_configuration_only(self):
        """No source change separates the two; the base URL is the whole switch."""
        openrouter = LlmConfig.from_env(OPENROUTER_ENV)
        groq = LlmConfig.from_env(GROQ_ENV)

        assert openrouter.api_style == groq.api_style
        assert openrouter.provider != groq.provider
        assert openrouter.endpoint != groq.endpoint
