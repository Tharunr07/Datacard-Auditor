"""Tests for the provider adapter, the evaluation command, and the LLM data boundary.

No test requires an API key or network access: the provider's transport is stubbed, and the
credential paths are exercised through injected environments.

The boundary tests assert an architectural property rather than a runtime one: the LLM package
must not import the checker or verdict packages, so it is structurally unable to see dataset
rows, checker output, or verdicts.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from datacard_auditor.llm.errors import ProviderError
from datacard_auditor.llm.evaluate import main as evaluate_main
from datacard_auditor.llm.evaluate_runner import (
    CardError,
    read_documentation,
    run_evaluation,
    write_report,
)
from datacard_auditor.llm.providers import (
    ANTHROPIC_VERSION,
    ENV_API_KEY,
    ENV_MODEL,
    AnthropicClient,
    ConfigurationError,
    LlmConfig,
    MissingCredentialError,
    build_client,
)
from datacard_auditor.llm.types import Documentation, LlmMessage

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LLM_DIR = PROJECT_ROOT / "src" / "datacard_auditor" / "llm"
CARDS = PROJECT_ROOT / "pilot" / "cards"

VALID_ENV = {ENV_API_KEY: "test-key-not-a-real-secret", ENV_MODEL: "test-model"}

RESPONSE = {"content": [{"type": "text", "text": '{"claims": []}'}]}


def stub_transport(payload=None, error: Exception | None = None, recorder: list | None = None):
    def transport(url, headers, body, timeout):
        if recorder is not None:
            recorder.append({"url": url, "headers": headers, "body": body, "timeout": timeout})
        if error is not None:
            raise error
        return payload if payload is not None else RESPONSE

    return transport


# --- configuration ------------------------------------------------------------


def test_config_reads_model_and_key_from_environment() -> None:
    config = LlmConfig.from_env(VALID_ENV)
    assert config.model == "test-model"
    assert config.api_key_env == ENV_API_KEY


def test_missing_model_is_refused_rather_than_defaulted() -> None:
    with pytest.raises(ConfigurationError, match="not set"):
        LlmConfig.from_env({ENV_API_KEY: "secret"})


def test_missing_credential_fails_loudly() -> None:
    with pytest.raises(MissingCredentialError, match="not set"):
        LlmConfig.from_env({ENV_MODEL: "test-model"})


def test_blank_credential_counts_as_missing() -> None:
    with pytest.raises(MissingCredentialError):
        LlmConfig.from_env({ENV_API_KEY: "   ", ENV_MODEL: "test-model"})


def test_custom_credential_variable_is_honoured() -> None:
    config = LlmConfig.from_env(
        {"DATACARD_LLM_API_KEY_ENV": "OTHER_KEY", "OTHER_KEY": "s", ENV_MODEL: "m"}
    )
    assert config.api_key_env == "OTHER_KEY"


def test_invalid_timeout_is_refused() -> None:
    with pytest.raises(ConfigurationError, match="must be a number"):
        LlmConfig.from_env({**VALID_ENV, "DATACARD_LLM_TIMEOUT": "soon"})


def test_config_redaction_never_contains_the_secret() -> None:
    redacted = LlmConfig.from_env(VALID_ENV).redacted()
    assert "test-key-not-a-real-secret" not in json.dumps(redacted)
    assert redacted["credential_present"] is True


def test_no_key_is_ever_written_into_the_repository() -> None:
    """Guard against a credential being pasted into source or config."""
    needles = ("sk-ant-", "ANTHROPIC_API_KEY=", 'api_key = "')
    paths = [
        *LLM_DIR.rglob("*.py"),
        PROJECT_ROOT / "pyproject.toml",
        PROJECT_ROOT / ".pre-commit-config.yaml",
    ]
    for path in paths:
        text = path.read_text(encoding="utf-8")
        for needle in needles:
            assert needle not in text, f"{path} contains {needle!r}"


# --- the client ---------------------------------------------------------------


def test_client_sends_a_well_formed_request() -> None:
    recorder: list = []
    client = AnthropicClient(
        config=LlmConfig.from_env(VALID_ENV),
        api_key="k",
        transport=stub_transport(recorder=recorder),
    )
    client.complete(
        [
            LlmMessage(role="system", content="be careful"),
            LlmMessage(role="user", content="extract claims"),
        ],
        max_tokens=1234,
    )
    call = recorder[0]
    assert call["url"].endswith("/v1/messages")
    assert call["headers"]["x-api-key"] == "k"
    assert call["headers"]["anthropic-version"] == ANTHROPIC_VERSION
    assert call["body"]["model"] == "test-model"
    assert call["body"]["max_tokens"] == 1234
    assert call["body"]["system"] == "be careful"
    assert call["body"]["messages"] == [{"role": "user", "content": "extract claims"}]


def test_client_returns_the_text_block() -> None:
    client = AnthropicClient(
        config=LlmConfig.from_env(VALID_ENV), api_key="k", transport=stub_transport()
    )
    assert client.complete([LlmMessage(role="user", content="x")]) == '{"claims": []}'


def test_client_joins_multiple_text_blocks() -> None:
    payload = {"content": [{"type": "text", "text": "a"}, {"type": "text", "text": "b"}]}
    client = AnthropicClient(
        config=LlmConfig.from_env(VALID_ENV), api_key="k", transport=stub_transport(payload)
    )
    assert client.complete([LlmMessage(role="user", content="x")]) == "ab"


def test_http_error_becomes_a_provider_error() -> None:
    import urllib.error

    error = urllib.error.HTTPError(
        "u",
        429,
        "Too Many Requests",
        {},
        None,  # type: ignore[arg-type]
    )
    client = AnthropicClient(
        config=LlmConfig.from_env(VALID_ENV),
        api_key="k",
        transport=stub_transport(error=error),
    )
    with pytest.raises(ProviderError, match="HTTP 429"):
        client.complete([LlmMessage(role="user", content="x")])


def test_unreachable_provider_becomes_a_provider_error() -> None:
    import urllib.error

    client = AnthropicClient(
        config=LlmConfig.from_env(VALID_ENV),
        api_key="k",
        transport=stub_transport(error=urllib.error.URLError("dns")),
    )
    with pytest.raises(ProviderError, match="could not reach"):
        client.complete([LlmMessage(role="user", content="x")])


@pytest.mark.parametrize(
    "payload",
    [
        {"content": []},
        {"content": [{"type": "tool_use"}]},
        {"type": "error", "error": {"message": "bad"}},
        {"unexpected": True},
        "a string",
    ],
)
def test_unusable_payloads_become_provider_errors(payload) -> None:
    client = AnthropicClient(
        config=LlmConfig.from_env(VALID_ENV), api_key="k", transport=stub_transport(payload)
    )
    with pytest.raises(ProviderError):
        client.complete([LlmMessage(role="user", content="x")])


def test_client_refuses_to_call_without_a_key() -> None:
    client = AnthropicClient(
        config=LlmConfig.from_env(VALID_ENV), api_key="", transport=stub_transport()
    )
    with pytest.raises(MissingCredentialError, match="refusing to call"):
        client.complete([LlmMessage(role="user", content="x")])


def test_client_refuses_an_empty_message_list() -> None:
    client = AnthropicClient(
        config=LlmConfig.from_env(VALID_ENV), api_key="k", transport=stub_transport()
    )
    with pytest.raises(ProviderError, match="no messages"):
        client.complete([])


def test_build_client_from_environment() -> None:
    client = build_client(VALID_ENV, transport=stub_transport())
    assert client.config.model == "test-model"


def test_build_client_without_credentials_raises() -> None:
    with pytest.raises(MissingCredentialError):
        build_client({ENV_MODEL: "m"})


def test_api_key_is_not_repr_exposed() -> None:
    client = AnthropicClient(
        config=LlmConfig.from_env(VALID_ENV), api_key="super-secret", transport=stub_transport()
    )
    assert "super-secret" not in repr(client)


# --- the data boundary --------------------------------------------------------


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def test_llm_package_cannot_import_checkers_or_verdicts() -> None:
    """Structural guarantee: the LLM path has no access to data or verdicts."""
    forbidden = ("datacard_auditor.checkers", "datacard_auditor.verdict")
    for path in LLM_DIR.rglob("*.py"):
        for module in _imported_modules(path):
            assert not any(module.startswith(f) for f in forbidden), (
                f"{path.name} imports {module}; the LLM path must not reach data or verdicts"
            )


def test_pipeline_prompt_carries_documentation_only() -> None:
    from datacard_auditor.llm import build_system_prompt, build_user_prompt

    documentation = Documentation(
        dataset="owner/data",
        text="| **Total Records** | 21,750 |",
        dataset_revision="a" * 40,
        documentation_revision="a" * 40,
    )
    prompt = build_user_prompt(documentation)
    assert "21,750" in prompt
    for forbidden in ("CONFIRMED", "CONTRADICTED", "checker_outcome", "load_from_disk"):
        assert forbidden not in prompt
        assert forbidden not in build_system_prompt()


def test_documentation_carries_no_data_fields() -> None:
    fields = set(Documentation.__dataclass_fields__)
    assert fields == {
        "dataset",
        "text",
        "documentation_url",
        "dataset_revision",
        "documentation_revision",
    }


# --- reading documentation from Phase 1 cards --------------------------------


def test_read_documentation_extracts_the_verbatim_body() -> None:
    doc = read_documentation("scikit-learn/iris", CARDS)
    assert doc.dataset == "scikit-learn/iris"
    assert "Iris Species Dataset" in doc.text
    assert len(doc.dataset_revision) == 40
    assert doc.documentation_url.startswith("https://")


def test_read_documentation_excludes_our_own_provenance_header() -> None:
    doc = read_documentation("scikit-learn/iris", CARDS)
    assert "Transcription of the publisher" not in doc.text
    assert "| Registry format |" not in doc.text


def test_read_documentation_missing_card_raises() -> None:
    with pytest.raises(CardError, match="no card transcription"):
        read_documentation("owner/nope", CARDS)


def test_every_gold_dataset_has_a_readable_card() -> None:
    from datacard_auditor.llm.evaluation import load_gold

    gold = load_gold(PROJECT_ROOT / "pilot" / "annotations" / "claims.csv")
    for dataset in sorted({g.dataset for g in gold}):
        assert read_documentation(dataset, CARDS).text.strip()


# --- the evaluation command ---------------------------------------------------


def test_live_evaluation_fails_clearly_without_a_key(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for var in (ENV_API_KEY, ENV_MODEL):
        monkeypatch.delenv(var, raising=False)
    exit_code = evaluate_main(["--out", str(PROJECT_ROOT / "evaluation" / "llm-test")])
    assert exit_code == 2
    err = capsys.readouterr().err
    assert "No live evaluation was run" in err
    assert "no metrics were produced" in err


def test_live_evaluation_does_not_write_output_without_a_key(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    for var in (ENV_API_KEY, ENV_MODEL):
        monkeypatch.delenv(var, raising=False)
    out = tmp_path / "out"
    evaluate_main(["--out", str(out)])
    assert not out.exists(), "a failed run must not leave a results file"


def test_dry_run_reports_zeros_and_marks_itself(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    for var in (ENV_API_KEY, ENV_MODEL):
        monkeypatch.delenv(var, raising=False)
    exit_code = evaluate_main(["--dry-run", "--out", str(tmp_path / "out")])
    out = capsys.readouterr().out
    assert exit_code == 0
    assert "DRY RUN" in out
    assert "not results" in out

    payload = json.loads((tmp_path / "out" / "extraction-results.json").read_text("utf-8"))
    # The run block was superseded by the protocol block, which is the reproducibility record.
    assert payload["protocol"]["dry_run"] is True
    assert payload["protocol"]["uses_llm"] is False
    # Metrics are null rather than 0.0: a stub that extracted nothing must not look like a
    # model that failed every claim.
    assert payload["metrics"]["f1"] is None
    assert payload["metrics"]["gold_total"] == 125
    assert payload["metrics"]["refused_corrupted"] == 1


def test_dry_run_uses_a_stub_not_a_real_provider(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    for var in (ENV_API_KEY, ENV_MODEL):
        monkeypatch.delenv(var, raising=False)
    report = run_evaluation(dry_run=True)
    assert report.model == "(dry-run stub)"
    assert report.extracted_total == 0
    json_path, csv_path = write_report(report, tmp_path)
    assert json_path.exists() and csv_path.exists()


def test_dry_run_reads_every_gold_dataset_documentation() -> None:
    """19 datasets are readable; ddzyx is refused because its documentation is corrupted."""
    report = run_evaluation(dry_run=True)
    refused = {entry["dataset"]: entry["reason"] for entry in report.failed_datasets}
    assert set(refused) == {"ddzyx/european-football-matches-top5"}
    assert "corrupted" in refused["ddzyx/european-football-matches-top5"]


def test_gold_register_is_not_modified_by_the_evaluation() -> None:
    gold_csv = PROJECT_ROOT / "pilot" / "annotations" / "claims.csv"
    before = gold_csv.read_bytes()
    run_evaluation(dry_run=True)
    assert gold_csv.read_bytes() == before
