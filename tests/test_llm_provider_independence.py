"""Tests for provider independence.

Provider switching was blocked by an allowlist of known OpenAI-compatible hosts: any host not on
it fell through to the Anthropic Messages dialect, so pointing ``DATACARD_LLM_BASE_URL`` at a
different provider produced a request that could not succeed. That made changing provider a code
change rather than a configuration change.

These tests pin the corrected behaviour: dialect follows the configured host (Anthropic being the
exception, not the rule), the credential still comes only from the environment, and switching
provider or model touches no frozen evaluation artifact.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from datacard_auditor.llm.evaluate_runner import PROTOCOL_VERSION, run_evaluation, write_report
from datacard_auditor.llm.prompt import PROMPT_VERSION
from datacard_auditor.llm.providers import (
    API_STYLE_ANTHROPIC,
    API_STYLE_OPENAI,
    DEFAULT_BASE_URL,
    ENV_API_KEY,
    ENV_API_STYLE,
    ENV_BASE_URL,
    ENV_MAX_OUTPUT_TOKENS,
    ENV_MIN_REQUEST_INTERVAL,
    ENV_MODEL,
    GENERATION_CONFIG_VERSION,
    TRANSPORT_CONFIG_VERSION,
    ConfigurationError,
    LlmConfig,
    MissingCredentialError,
    build_client,
)
from datacard_auditor.llm.types import LlmClient, LlmMessage

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLD_CSV = PROJECT_ROOT / "pilot" / "annotations" / "claims.csv"
REGISTRY_CSV = PROJECT_ROOT / "pilot" / "datasets" / "registry.csv"

SECRET = "placeholder-not-a-real-secret"

GROQ = {
    ENV_API_KEY: SECRET,
    ENV_MODEL: "openai/gpt-oss-120b",
    ENV_BASE_URL: "https://api.groq.com/openai/v1",
    ENV_MIN_REQUEST_INTERVAL: "0",
}

# OpenAI-compatible endpoints an operator might reasonably choose, none of which may need a
# code change to use.
OTHER_OPENAI_COMPATIBLE = [
    ("https://api.together.xyz/v1", "together"),
    ("https://api.fireworks.ai/inference/v1", "fireworks"),
    ("https://openrouter.ai/api/v1", "openrouter"),
    ("https://api.deepseek.com/v1", "deepseek"),
    ("https://api.mistral.ai/v1", "mistral"),
    ("https://api.moonshot.ai/v1", "moonshot"),
    ("https://generativelanguage.googleapis.com/v1beta/openai", "generativelanguage"),
]

# Self-hosted servers may or may not carry a port; the label falls back to the host:port pair.
LOCAL_SELF_HOSTED = "http://localhost:8000/v1"


def _config(env: dict[str, str]) -> LlmConfig:
    return LlmConfig.from_env(env)


class TestDialectFollowsTheConfiguredHost:
    @pytest.mark.parametrize(("base_url", "expected_provider"), OTHER_OPENAI_COMPATIBLE)
    def test_unlisted_openai_compatible_host_needs_no_code_change(
        self, base_url, expected_provider
    ):
        config = _config({**GROQ, ENV_BASE_URL: base_url})

        assert config.api_style == API_STYLE_OPENAI, (
            "an unrecognised host must default to the OpenAI-compatible dialect, not Anthropic"
        )
        assert config.endpoint.endswith("/chat/completions")
        assert config.provider == expected_provider

    def test_no_allowlist_of_providers_remains(self):
        """The old blocker was a hardcoded host list; it must not come back."""
        import datacard_auditor.llm.providers as providers

        assert not hasattr(providers, "OPENAI_COMPATIBLE_HOSTS")
        assert providers.ANTHROPIC_HOSTS == ("api.anthropic.com",), (
            "only Anthropic is treated as the exception"
        )

    def test_anthropic_host_still_selects_the_messages_dialect(self):
        config = _config({**GROQ, ENV_BASE_URL: "https://api.anthropic.com"})

        assert config.api_style == API_STYLE_ANTHROPIC
        assert config.endpoint.endswith("/v1/messages")

    def test_anthropic_subdomain_is_recognised(self):
        config = _config({**GROQ, ENV_BASE_URL: "https://eu.api.anthropic.com/v1"})
        assert config.api_style == API_STYLE_ANTHROPIC

    def test_explicit_api_style_overrides_inference(self):
        config = _config(
            {**GROQ, ENV_BASE_URL: "https://api.example.com/v1", ENV_API_STYLE: "anthropic"}
        )

        assert config.api_style == API_STYLE_ANTHROPIC
        assert config.endpoint.endswith("/v1/messages")

    def test_invalid_api_style_is_rejected(self):
        with pytest.raises(ConfigurationError) as excinfo:
            _config({**GROQ, ENV_API_STYLE: "grpc"})
        assert ENV_API_STYLE in str(excinfo.value)

    def test_inference_never_rewrites_the_destination(self):
        """A typo must still surface as a connection error, not a request elsewhere."""
        config = _config({**GROQ, ENV_BASE_URL: "https://api.together.co/v1"})

        assert config.base_url == "https://api.together.co/v1"
        assert config.endpoint.startswith("https://api.together.co/")


class TestEndpointConstruction:
    @pytest.mark.parametrize(
        ("base_url", "expected"),
        [
            ("https://api.groq.com/openai/v1", "https://api.groq.com/openai/v1/chat/completions"),
            ("https://api.together.xyz/v1", "https://api.together.xyz/v1/chat/completions"),
            ("https://api.example.com/v1/", "https://api.example.com/v1/chat/completions"),
            (
                "https://api.example.com/v1/chat/completions",
                "https://api.example.com/v1/chat/completions",
            ),
        ],
    )
    def test_openai_endpoint_is_the_base_url_plus_chat_completions(self, base_url, expected):
        assert _config({**GROQ, ENV_BASE_URL: base_url}).endpoint == expected

    def test_a_full_path_is_not_duplicated(self):
        once = _config(
            {**GROQ, ENV_BASE_URL: "https://api.example.com/v1/chat/completions"}
        ).endpoint
        twice = _config({**GROQ, ENV_BASE_URL: once}).endpoint
        assert once == twice

    def test_trailing_slash_does_not_double_up(self):
        endpoint = _config({**GROQ, ENV_BASE_URL: "https://api.example.com/v1//"}).endpoint
        assert endpoint == "https://api.example.com/v1/chat/completions"

    def test_anthropic_endpoint_is_unchanged(self):
        config = _config({**GROQ, ENV_BASE_URL: DEFAULT_BASE_URL})
        assert config.endpoint == "https://api.anthropic.com/v1/messages"

    def test_full_anthropic_path_is_not_duplicated(self):
        full = "https://api.anthropic.com/v1/messages"
        assert _config({**GROQ, ENV_BASE_URL: full, ENV_API_STYLE: "anthropic"}).endpoint == full


class TestConfigurationValidation:
    def test_base_url_must_be_absolute(self):
        with pytest.raises(ConfigurationError) as excinfo:
            _config({**GROQ, ENV_BASE_URL: "api.example.com/v1"})
        assert ENV_BASE_URL in str(excinfo.value)

    def test_base_url_scheme_is_checked(self):
        with pytest.raises(ConfigurationError):
            _config({**GROQ, ENV_BASE_URL: "ftp://api.example.com/v1"})

    def test_localhost_http_is_permitted(self):
        """Self-hosted OpenAI-compatible servers have no TLS."""
        config = _config({**GROQ, ENV_BASE_URL: "http://localhost:8000/v1"})
        assert config.endpoint.startswith("http://localhost:8000/")

    def test_model_is_still_required_and_never_defaulted(self):
        env = {k: v for k, v in GROQ.items() if k != ENV_MODEL}
        with pytest.raises(ConfigurationError) as excinfo:
            _config(env)
        assert ENV_MODEL in str(excinfo.value)

    def test_credential_is_still_required(self):
        env = {k: v for k, v in GROQ.items() if k != ENV_API_KEY}
        with pytest.raises(MissingCredentialError) as excinfo:
            _config(env)
        assert ENV_API_KEY in str(excinfo.value)

    def test_blank_credential_is_treated_as_missing(self):
        with pytest.raises(MissingCredentialError):
            _config({**GROQ, ENV_API_KEY: "   "})

    def test_alternate_credential_variable_name_is_supported(self):
        """A second provider often uses a differently named variable."""
        config = _config(
            {**GROQ, ENV_API_KEY: "", "DATACARD_LLM_API_KEY_ENV": "OTHER_KEY", "OTHER_KEY": "x"}
        )
        assert config.api_key_env == "OTHER_KEY"

    @pytest.mark.parametrize(
        ("variable", "value"),
        [
            (ENV_MAX_OUTPUT_TOKENS, "not-a-number"),
            (ENV_MAX_OUTPUT_TOKENS, "0"),
            (ENV_MIN_REQUEST_INTERVAL, "soon"),
            (ENV_MIN_REQUEST_INTERVAL, "-1"),
        ],
    )
    def test_numeric_settings_are_validated(self, variable, value):
        with pytest.raises(ConfigurationError):
            _config({**GROQ, variable: value})

    def test_switching_provider_requires_no_other_setting(self):
        """Only the three documented variables change between providers."""
        for base_url, _ in OTHER_OPENAI_COMPATIBLE:
            config = _config({**GROQ, ENV_BASE_URL: base_url})
            assert config.api_style == API_STYLE_OPENAI
            assert config.max_output_tokens == 16384
            assert config.min_request_interval == 0.0


class TestCredentialsAreNeverExposed:
    @pytest.mark.parametrize(("base_url", "_"), OTHER_OPENAI_COMPATIBLE)
    def test_repr_never_shows_the_credential(self, base_url, _):
        client = build_client({**GROQ, ENV_BASE_URL: base_url})
        assert SECRET not in repr(client)

    @pytest.mark.parametrize(("base_url", "_"), OTHER_OPENAI_COMPATIBLE)
    def test_redacted_reports_only_the_variable_name(self, base_url, _):
        client = build_client({**GROQ, ENV_BASE_URL: base_url})
        redacted = client.config.redacted()

        assert redacted["api_key_env"] == ENV_API_KEY
        assert SECRET not in json.dumps(redacted)

    def test_generation_and_transport_configs_carry_no_credential(self):
        config = _config(GROQ)
        for block in (config.generation_config(), config.transport_config()):
            assert SECRET not in json.dumps(block)
            assert "key" not in json.dumps(block).lower()

    def test_credential_reaches_only_the_auth_header(self):
        """The secret is sent, and nowhere else in the request."""
        captured: dict = {}

        def transport(url, headers, body, timeout):
            captured["url"] = url
            captured["headers"] = headers
            captured["body"] = body
            return {"choices": [{"message": {"content": "{}"}}]}

        client = build_client(GROQ, transport=transport)
        client.complete([LlmMessage(role="user", content="hi")])

        assert captured["headers"]["authorization"] == f"Bearer {SECRET}"
        assert SECRET not in json.dumps(captured["body"])
        assert SECRET not in captured["url"]

    def test_still_an_llm_client(self):
        assert isinstance(build_client(GROQ), LlmClient)


class TestSwitchingChangesNoFrozenArtifact:
    @staticmethod
    def _write(tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        write_report(run_evaluation(dry_run=True), tmp_path / "out")
        return json.loads((tmp_path / "out" / "extraction-results.json").read_text("utf-8"))

    def test_configuration_identifiers_are_unchanged_by_a_provider_switch(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.setenv(ENV_BASE_URL, "https://api.together.xyz/v1")
        # A dry run makes no call, so the configured budget is deliberately not claimed.
        payload = self._write(tmp_path, monkeypatch)

        # Compared against the constants, not literals: a provider switch must not change any
        # version identifier, and a deliberate amendment must not break an unrelated test.
        assert payload["protocol"]["prompt_version"] == PROMPT_VERSION
        assert payload["protocol"]["protocol_version"] == PROTOCOL_VERSION
        assert payload["generation_configuration"]["generation_config_version"] == (
            GENERATION_CONFIG_VERSION
        )
        assert payload["generation_configuration"]["max_output_tokens"] is None
        assert payload["generation_configuration"]["generation_config_version"] == (
            GENERATION_CONFIG_VERSION
        )
        assert payload["transport_configuration"]["transport_config_version"] == (
            TRANSPORT_CONFIG_VERSION
        )

    def test_the_real_budget_and_interval_survive_a_provider_switch(self):
        """Dry-run metadata reports none; the live configuration must still carry them."""
        for base_url, _ in OTHER_OPENAI_COMPATIBLE:
            config = _config({**GROQ, ENV_BASE_URL: base_url})
            assert config.max_output_tokens == 16384
            assert config.min_request_interval == 0.0, "interval comes from the environment"

    def test_prompt_and_taxonomy_sources_are_untouched_by_configuration(self):
        prompt = (PROJECT_ROOT / "src" / "datacard_auditor" / "llm" / "prompt.py").read_text(
            "utf-8"
        )
        taxonomy = (PROJECT_ROOT / "src" / "datacard_auditor" / "schema" / "taxonomy.py").read_text(
            "utf-8"
        )

        for needle in ("groq", "together", "openai", "fireworks", "api_key", "base_url"):
            assert needle not in prompt.lower(), f"prompt.py must not mention {needle}"
            assert needle not in taxonomy.lower(), f"taxonomy.py must not mention {needle}"

    def test_gold_and_registry_are_read_only(self, tmp_path, monkeypatch):
        monkeypatch.setenv(ENV_BASE_URL, "https://api.together.xyz/v1")
        before_gold = GOLD_CSV.read_bytes()
        before_registry = REGISTRY_CSV.read_bytes()

        self._write(tmp_path, monkeypatch)

        assert GOLD_CSV.read_bytes() == before_gold
        assert REGISTRY_CSV.read_bytes() == before_registry

    def test_groq_configuration_is_unchanged(self):
        """The working provider must not regress."""
        config = _config(GROQ)

        assert config.api_style == API_STYLE_OPENAI
        assert config.endpoint == "https://api.groq.com/openai/v1/chat/completions"
        assert config.provider == "groq"
        assert config.max_output_tokens == 16384

    def test_self_hosted_openai_compatible_server_is_accepted(self):
        config = _config({**GROQ, ENV_BASE_URL: LOCAL_SELF_HOSTED})
        assert config.api_style == API_STYLE_OPENAI
        assert config.endpoint == "http://localhost:8000/v1/chat/completions"
