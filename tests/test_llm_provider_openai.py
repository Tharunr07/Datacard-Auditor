"""Tests for the Groq / OpenAI-compatible provider configuration.

Covers the two things that could silently corrupt a reported evaluation:

* **The wrong dialect.** Groq speaks the OpenAI chat-completions API. Sending the Anthropic
  Messages shape to it returns a parseable HTTP error, not a crash, so a dialect mistake would
  show up as 19 failed datasets rather than as an obvious error.
* **Credential leakage.** The key must reach the auth header and appear nowhere else: not in
  ``repr``, not in ``redacted()``, not in a result file.

No test needs an API key or network access.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from datacard_auditor.llm.connectivity import PROBE_PROMPT, check
from datacard_auditor.llm.errors import ProviderError
from datacard_auditor.llm.evaluate_runner import run_evaluation, write_report
from datacard_auditor.llm.providers import (
    ANTHROPIC_VERSION,
    API_STYLE_ANTHROPIC,
    API_STYLE_OPENAI,
    ENV_API_KEY,
    ENV_BASE_URL,
    ENV_MODEL,
    ENV_TIMEOUT,
    LlmConfig,
    build_client,
)
from datacard_auditor.llm.types import LlmClient, LlmMessage

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LLM_DIR = PROJECT_ROOT / "src" / "datacard_auditor" / "llm"

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = "openai/gpt-oss-120b"
SECRET = "gsk-not-a-real-key-0123456789"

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
    client = build_client(env or GROQ_ENV, **kwargs)
    recorder = _Recorder(response)
    client.transport = recorder
    return client, recorder


class TestGroqConfiguration:
    def test_environment_maps_to_the_requested_provider(self):
        config = LlmConfig.from_env(GROQ_ENV)

        assert config.model == GROQ_MODEL
        assert config.base_url == GROQ_BASE_URL
        assert config.api_key_env == ENV_API_KEY
        assert config.provider == "groq"

    def test_endpoint_is_chat_completions_not_anthropic_messages(self):
        config = LlmConfig.from_env(GROQ_ENV)

        assert config.endpoint == "https://api.groq.com/openai/v1/chat/completions"
        assert "/v1/messages" not in config.endpoint

    def test_groq_host_selects_the_openai_dialect(self):
        assert LlmConfig.from_env(GROQ_ENV).api_style == API_STYLE_OPENAI

    def test_timeout_is_read_from_the_environment(self):
        config = LlmConfig.from_env({**GROQ_ENV, ENV_TIMEOUT: "45"})
        assert config.timeout == 45.0

    def test_explicit_api_style_overrides_host_inference(self):
        env = {**GROQ_ENV, "DATACARD_LLM_API_STYLE": API_STYLE_ANTHROPIC}
        assert LlmConfig.from_env(env).api_style == API_STYLE_ANTHROPIC

    def test_anthropic_default_is_unchanged(self):
        config = LlmConfig.from_env({ENV_API_KEY: SECRET, ENV_MODEL: "claude-test"})
        assert config.base_url == "https://api.anthropic.com"
        assert config.api_style == API_STYLE_ANTHROPIC
        assert config.endpoint == "https://api.anthropic.com/v1/messages"

    def test_missing_model_still_refuses_to_default(self):
        env = {ENV_API_KEY: SECRET, ENV_BASE_URL: GROQ_BASE_URL}
        with pytest.raises(Exception) as excinfo:
            LlmConfig.from_env(env)
        assert ENV_MODEL in str(excinfo.value)

    def test_missing_credential_raises_before_any_request(self):
        env = {k: v for k, v in GROQ_ENV.items() if k != ENV_API_KEY}
        with pytest.raises(Exception) as excinfo:
            LlmConfig.from_env(env)
        assert ENV_API_KEY in str(excinfo.value)


class TestOpenAiDialectRequest:
    def test_auth_uses_a_bearer_header_not_x_api_key(self):
        client, recorder = _client()

        client.complete([LlmMessage(role="user", content="hi")])

        headers = recorder.last[1]
        assert headers["authorization"] == f"Bearer {SECRET}"
        assert "x-api-key" not in headers
        assert ANTHROPIC_VERSION not in headers

    def test_system_prompt_becomes_a_system_message(self):
        client, recorder = _client()

        client.complete(
            [
                LlmMessage(role="system", content="SYSTEM"),
                LlmMessage(role="user", content="USER"),
            ]
        )

        messages = recorder.last[2]["messages"]
        assert messages[0] == {"role": "system", "content": "SYSTEM"}
        assert messages[1] == {"role": "user", "content": "USER"}
        assert "system" not in recorder.last[2], "the OpenAI dialect has no top-level system field"

    def test_body_carries_the_model_and_no_anthropic_fields(self):
        client, recorder = _client()

        client.complete([LlmMessage(role="user", content="hi")], max_tokens=123)

        body = recorder.last[2]
        assert body["model"] == GROQ_MODEL
        assert body["max_tokens"] == 123
        assert "anthropic-version" not in body

    def test_text_is_read_from_the_first_choice(self):
        client, _ = _client()

        assert client.complete([LlmMessage(role="user", content="hi")]) == '{"claims": []}'

    def test_client_satisfies_the_llmclient_protocol(self):
        client, _ = _client()
        assert isinstance(client, LlmClient)


class TestOpenAiResponseHandling:
    @pytest.mark.parametrize(
        "response",
        [
            {"error": {"message": "invalid api key"}},
            {"choices": []},
            {"choices": [{"message": {}}]},
            {"choices": [{"message": {"content": ""}}]},
            {"choices": [{"message": {"content": None}}]},
            {"choices": [{"message": {"content": 42}}]},
            {"choices": ["not-an-object"]},
            {"unexpected": True},
        ],
        ids=[
            "error-envelope",
            "no-choices",
            "missing-content",
            "empty-content",
            "null-content",
            "non-text-content",
            "choice-not-object",
            "no-choices-key",
        ],
    )
    def test_unusable_responses_raise_rather_than_parsing_as_empty(self, response):
        client, _ = _client(response=response)

        with pytest.raises(ProviderError):
            client.complete([LlmMessage(role="user", content="hi")])

    def test_transport_failure_is_reported_with_the_endpoint(self):
        import urllib.error

        client, recorder = _client()
        # A DNS/connection failure surfaces as URLError from urllib, which the adapter converts.
        recorder.raise_exc = urllib.error.URLError("name resolution failed")

        with pytest.raises(ProviderError) as excinfo:
            client.complete([LlmMessage(role="user", content="hi")])

        assert "chat/completions" in str(excinfo.value), "the failing endpoint must be named"

    def test_an_unmapped_transport_error_is_not_swallowed(self):
        client, recorder = _client()
        recorder.raise_exc = OSError("network unreachable")

        with pytest.raises(OSError):
            client.complete([LlmMessage(role="user", content="hi")])


class TestCredentialHandling:
    def test_repr_never_shows_the_key(self):
        client, _ = _client()
        assert SECRET not in repr(client)

    def test_redacted_reports_only_the_variable_name(self):
        client, _ = _client()
        redacted = client.config.redacted()

        assert redacted["api_key_env"] == ENV_API_KEY
        assert redacted["credential_present"] is True
        assert SECRET not in json.dumps(redacted)

    def test_no_repository_file_contains_a_key_literal(self):
        """The only credential-shaped strings in the repo are test placeholders."""
        offenders: list[str] = []
        for path in LLM_DIR.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            for marker in ("gsk-", "sk-ant-"):
                for line in text.splitlines():
                    # A marker inside an explanatory string is fine; a long literal is not.
                    if marker in line and len(line.split(marker)[-1].strip("\"' ,)")) > 20:
                        offenders.append(f"{path.name}: {marker}...")
        assert not offenders, f"possible hardcoded credentials: {offenders}"

    def test_no_env_file_exists_in_the_repository(self):
        for name in (".env", ".env.local", ".env.production"):
            assert not (PROJECT_ROOT / name).exists(), f"{name} must not exist"


class TestConnectivityCheck:
    def test_probe_prompt_carries_no_dataset_content(self):
        assert "pilot" not in PROBE_PROMPT
        assert len(PROBE_PROMPT) < 60

    def test_probe_is_reachable_through_the_client_abstraction(self):
        """The probe goes through the same LlmClient the extraction uses."""
        client, recorder = _client()

        assert client.complete([LlmMessage(role="user", content=PROBE_PROMPT)], max_tokens=5)
        url, _headers, body, _timeout = recorder.last
        assert url.endswith("/chat/completions")
        assert body["max_tokens"] == 5, "the probe asks for the minimum useful output"
        assert body["messages"] == [{"role": "user", "content": PROBE_PROMPT}]

    def test_connectivity_module_reads_no_pilot_path(self):
        """Source-level guarantee that the probe cannot send dataset content.

        Docstrings are excluded: they explain the guarantee and legitimately name the paths
        they are asserting the absence of. What matters is that no *executable* string literal
        points at a card or annotation file.
        """
        source = (LLM_DIR / "connectivity.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        docstrings = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                doc = ast.get_docstring(node, clean=False)
                if doc is not None:
                    docstrings.add(doc)

        code_literals = [
            node.value
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and node.value not in docstrings
        ]
        assert code_literals, "expected the probe prompt to be a code literal"
        for literal in code_literals:
            assert "pilot" not in literal.lower(), literal
            assert "annotations" not in literal.lower(), literal
            assert "cards" not in literal.lower(), literal
            assert not literal.endswith(".md"), f"probe must not reference a card: {literal!r}"
            assert not literal.endswith(".csv"), (
                f"probe must not reference gold claims: {literal!r}"
            )

    def test_probe_is_the_only_prompt_the_module_defines(self):
        """Exactly one message is constructed, and its content is the fixed probe constant."""
        source = (LLM_DIR / "connectivity.py").read_text(encoding="utf-8")
        tree = ast.parse(source)

        calls = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "LlmMessage"
        ]
        assert len(calls) == 1, "the probe must not be sent alongside a documentation prompt"

        keywords = {kw.arg: kw.value for kw in calls[0].keywords}
        assert set(keywords) == {"role", "content"}
        assert isinstance(keywords["role"], ast.Constant)
        # The content is a Name, not a literal: it must resolve to PROBE_PROMPT, the one
        # content-free string the module defines.
        assert isinstance(keywords["content"], ast.Name)
        assert keywords["content"].id == "PROBE_PROMPT"

        # The message list handed to complete() holds exactly this one probe message.
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "complete":
                (message_list,) = node.args[:1]
                assert isinstance(message_list, ast.List)
                assert len(message_list.elts) == 1, "no second message may accompany the probe"
                assert isinstance(message_list.elts[0], ast.Call)

    def test_missing_configuration_fails_without_a_request(self):
        ok, detail = check({})
        assert ok is False
        assert ENV_MODEL in detail or ENV_API_KEY in detail

    def test_failure_detail_names_the_variable_not_its_value(self):
        ok, detail = check({ENV_MODEL: GROQ_MODEL, ENV_BASE_URL: GROQ_BASE_URL})
        assert ok is False
        assert ENV_API_KEY in detail
        assert SECRET not in detail

    def test_no_fallback_when_configuration_is_incomplete(self):
        """An unusable environment must fail, never resolve to some other provider or model."""
        ok, detail = check({ENV_API_KEY: SECRET})

        assert ok is False
        assert ENV_MODEL in detail
        # No request was attempted, so no provider or model can have been substituted.
        assert "provider=" not in detail


class TestResultsRecordProvider:
    def test_dry_run_records_a_stub_provider(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        write_report(run_evaluation(dry_run=True), tmp_path / "out")
        payload = json.loads((tmp_path / "out" / "extraction-results.json").read_text("utf-8"))

        assert payload["protocol"]["provider"] == "(dry-run stub)"
        assert payload["protocol"]["provider_api_style"] == "none"

    def test_protocol_block_has_provider_fields(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        write_report(run_evaluation(dry_run=True), tmp_path / "out")
        protocol = json.loads((tmp_path / "out" / "extraction-results.json").read_text("utf-8"))[
            "protocol"
        ]

        for field in (
            "provider",
            "provider_api_style",
            "model_identifier",
            "prompt_version",
            "protocol_version",
            "evaluation_date",
            "credential_present",
        ):
            assert field in protocol, field

    def test_credential_value_never_reaches_the_result_file(self, tmp_path, monkeypatch):
        monkeypatch.setenv(ENV_API_KEY, SECRET)
        monkeypatch.setenv(ENV_MODEL, GROQ_MODEL)
        monkeypatch.setenv(ENV_BASE_URL, GROQ_BASE_URL)
        monkeypatch.chdir(tmp_path)

        # A dry run never touches the credential, and the written file must not contain it.
        write_report(run_evaluation(dry_run=True), tmp_path / "out")
        written = (tmp_path / "out" / "extraction-results.json").read_text("utf-8")
        assert SECRET not in written


class TestPipelineIsUnchangedByProvider:
    def test_llm_package_still_excludes_data_and_verdicts(self):
        """The documentation-only boundary must survive the provider change."""
        for path in LLM_DIR.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names: list[str] = []
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names = [node.module]
                for name in names:
                    assert "checkers" not in name, f"{path.name} imports {name}"
                    assert "verdict" not in name, f"{path.name} imports {name}"
                    assert "schema.claim" not in name, f"{path.name} imports {name}"
