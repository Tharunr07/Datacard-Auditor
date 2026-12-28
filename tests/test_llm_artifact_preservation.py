"""Tests for evaluation-artifact preservation, versioning and credential metadata.

Three properties, all of which failed once and must not fail again:

1. **A run's raw evidence is never destroyed.** Results used to be written to a fixed path and
   replaced in place. Because ``evaluation/llm/`` is gitignored, an overwritten result was
   unrecoverable, which is exactly how a documented 7/19 run lost its artifact and left
   documentation citing a file that no longer held its figures. Each run now writes to its own
   timestamped directory, and an existing ``extraction-results.json`` is never replaced.
2. **Credential metadata is truthful.** ``credential_present`` was declared on the report and
   never assigned, so it serialised ``false`` even on a live run. It now reflects the run, and
   the credential *value* still never reaches a result file, a log, or a repr.
3. **Documentation does not overclaim.** The status document and the README must describe the
   artifact that actually exists.

No test needs a real credential or network access: live-shaped tests stub the transport.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

import pytest

from datacard_auditor._compat import UTC
from datacard_auditor.llm.errors import EvaluationArtifactExistsError
from datacard_auditor.llm.evaluate import main as evaluate_main
from datacard_auditor.llm.evaluate_runner import (
    DEFAULT_RUN_BASE,
    PROTOCOL_VERSION,
    RESULTS_CSV_NAME,
    RESULTS_JSON_NAME,
    RUN_DIR_TIMESTAMP_FORMAT,
    default_run_dir,
    run_evaluation,
    write_report,
)
from datacard_auditor.llm.providers import (
    ENV_API_KEY,
    ENV_BASE_URL,
    ENV_MIN_REQUEST_INTERVAL,
    ENV_MODEL,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LLM_OUT = PROJECT_ROOT / "evaluation" / "llm"
HISTORICAL_JSON = LLM_OUT / RESULTS_JSON_NAME
HISTORICAL_CSV = LLM_OUT / RESULTS_CSV_NAME
STATUS_DOC = PROJECT_ROOT / "docs" / "llm-evaluation-status.md"
README = PROJECT_ROOT / "README.md"

# The preserved 4/19 run's raw evidence, pinned so a later change that mutates it fails here.
# These are the artifacts that document that run, so they are treated as immutable.
HISTORICAL_JSON_SHA256 = "e74543eb732504f3a01b11c3bfd9005b6de78940cc94778d1d96ec27bab82ada"
HISTORICAL_CSV_SHA256 = "eaa9bc9889f5f3f4b44c0b50ce70cb2d093fac32ff9c6470db197c4bfbeacee0"

SECRET = "gsk-not-a-real-key-preservation-tests"
LIVE_ENV = {
    ENV_API_KEY: SECRET,
    ENV_MODEL: "openai/gpt-oss-120b",
    ENV_BASE_URL: "https://api.groq.com/openai/v1",
    # Pacing is set to zero because the live path paces real requests; without this the stubbed
    # run would sleep the transport interval between all 20 gold datasets.
    ENV_MIN_REQUEST_INTERVAL: "0",
}


def _stub_transport(url, headers, body, timeout):
    """Answer every request locally. No network, and no credential leaves the process."""
    assert SECRET in headers["authorization"]
    return {"choices": [{"message": {"role": "assistant", "content": '{"claims": []}'}}]}


@pytest.fixture
def live_client(monkeypatch: pytest.MonkeyPatch):
    """Configure a live-shaped provider whose transport never reaches the network."""
    from datacard_auditor.llm import evaluate_runner

    for name, value in LIVE_ENV.items():
        monkeypatch.setenv(name, value)

    def _fake_build_client(environ=None, **kwargs):
        from datacard_auditor.llm.providers import AnthropicClient

        return AnthropicClient.from_env(LIVE_ENV, transport=_stub_transport)

    monkeypatch.setattr(evaluate_runner, "build_client", _fake_build_client)


def _payload(directory: Path) -> dict:
    """Read the result file in a run directory, or the file itself if given one."""
    path = directory if directory.suffix == ".json" else directory / RESULTS_JSON_NAME
    return json.loads(path.read_text(encoding="utf-8"))


class TestTimestampedRunDirectories:
    """Each run must get its own directory so evidence accumulates instead of being replaced."""

    def test_default_directory_is_timestamped_under_the_run_base(self):
        moment = datetime(2026, 10, 7, 5, 51, 25, tzinfo=UTC)

        run_dir = default_run_dir(now=moment)

        assert run_dir.parent == DEFAULT_RUN_BASE
        assert run_dir.name == "2026-10-07T055125Z"

    def test_default_directory_lives_under_the_gitignored_evaluation_llm_tree(self):
        assert DEFAULT_RUN_BASE == LLM_OUT, (
            "runs must be written under evaluation/llm/ so the gitignore rule covers them"
        )
        ignored = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
        assert "evaluation/llm/" in ignored

    def test_timestamp_carries_no_colon(self):
        """A colon is illegal in a Windows filename, and this repository is developed there."""
        for moment in (
            datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC),
            datetime(2026, 12, 31, 23, 59, 59, tzinfo=UTC),
        ):
            assert ":" not in default_run_dir(now=moment).name

    def test_timestamp_matches_the_declared_format(self):
        moment = datetime(2026, 10, 7, 5, 51, 25, tzinfo=UTC)
        assert default_run_dir(now=moment).name == moment.strftime(RUN_DIR_TIMESTAMP_FORMAT)

    def test_distinct_moments_produce_distinct_directories(self):
        first = default_run_dir(now=datetime(2026, 10, 7, 5, 51, 25, tzinfo=UTC))
        second = default_run_dir(now=datetime(2026, 10, 7, 5, 51, 26, tzinfo=UTC))

        assert first != second, "two runs must never resolve to the same directory"

    def test_omitting_out_resolves_a_timestamped_directory_at_call_time(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ):
        """The default is resolved when the command runs, not when it is imported.

        ``default_run_dir`` is redirected at the CLI boundary rather than followed through to the
        real ``evaluation/llm/``, so this test writes nothing into the run tree it also guards.
        """
        from datacard_auditor.llm import evaluate as evaluate_module

        resolved = tmp_path / "llm" / "2026-10-07T055125Z"
        calls: list[int] = []

        def _fake_default_run_dir(*args, **kwargs):
            calls.append(1)
            return resolved

        monkeypatch.setattr(evaluate_module, "default_run_dir", _fake_default_run_dir)
        monkeypatch.delenv(ENV_API_KEY, raising=False)

        exit_code = evaluate_main(["--dry-run"])

        assert exit_code == 0
        assert calls == [1], "the default output directory must be resolved at call time"
        assert (resolved / RESULTS_JSON_NAME).is_file()
        assert (resolved / RESULTS_CSV_NAME).is_file()

    def test_no_dry_run_artifact_exists_in_the_real_run_tree(self):
        """Guard on the guard.

        ``evaluation/llm/`` holds real runs, and a timestamped directory is the correct shape for
        one, so the invariant is not "this tree is empty" but "nothing here is a dry run". Every
        test in this module redirects its output to ``tmp_path``; if one leaked, it would leave a
        ``dry_run: true`` artifact sitting beside genuine evidence, where it could later be cited
        as a measurement. The protocol forbids exactly that.
        """
        if not LLM_OUT.exists():
            # The run tree is gitignored and absent on a fresh clone; there is nothing to leak into.
            return

        leaked = []
        for run_dir in LLM_OUT.iterdir():
            if not run_dir.is_dir():
                continue
            result = run_dir / RESULTS_JSON_NAME
            if not result.is_file():
                continue
            if json.loads(result.read_text(encoding="utf-8"))["protocol"]["dry_run"] is True:
                leaked.append(run_dir.name)

        assert not leaked, (
            f"a dry-run artifact leaked into the run tree: {leaked}. "
            "A dry run reports zeros and must never be stored as a result."
        )

    def test_an_explicit_out_directory_is_used_verbatim(self, tmp_path: Path, monkeypatch):
        from datacard_auditor.llm import evaluate as evaluate_module

        monkeypatch.setattr(
            evaluate_module,
            "default_run_dir",
            lambda *a, **k: pytest.fail("an explicit --out must not be overridden"),
        )
        monkeypatch.delenv(ENV_API_KEY, raising=False)
        out = tmp_path / "chosen"

        assert evaluate_main(["--dry-run", "--out", str(out)]) == 0
        assert (out / RESULTS_JSON_NAME).is_file()

    def test_out_defaults_to_none_so_resolution_happens_at_runtime(self):
        from datacard_auditor.llm.evaluate import build_parser

        assert build_parser().parse_args([]).out is None, (
            "--out must not be resolved at import time, or two runs collide on one directory"
        )
        explicit = build_parser().parse_args(["--out", "somewhere"]).out
        assert explicit == Path("somewhere")


class TestStrictOverwriteGuard:
    """An existing result file is evidence; it must never be replaced."""

    def test_second_write_to_the_same_directory_raises(self, tmp_path: Path):
        out = tmp_path / "run"
        write_report(run_evaluation(dry_run=True), out)

        with pytest.raises(EvaluationArtifactExistsError):
            write_report(run_evaluation(dry_run=True), out)

    def test_guarded_write_leaves_the_existing_bytes_untouched(self, tmp_path: Path):
        out = tmp_path / "run"
        write_report(run_evaluation(dry_run=True), out)
        json_path = out / RESULTS_JSON_NAME
        csv_path = out / RESULTS_CSV_NAME
        before_json = json_path.read_bytes()
        before_csv = csv_path.read_bytes()

        with pytest.raises(EvaluationArtifactExistsError):
            write_report(run_evaluation(dry_run=True), out)

        assert json_path.read_bytes() == before_json
        assert csv_path.read_bytes() == before_csv

    def test_guard_reports_the_offending_path_and_says_nothing_was_replaced(self, tmp_path: Path):
        out = tmp_path / "run"
        write_report(run_evaluation(dry_run=True), out)

        with pytest.raises(EvaluationArtifactExistsError, match="refusing to overwrite") as excinfo:
            write_report(run_evaluation(dry_run=True), out)

        assert RESULTS_JSON_NAME in str(excinfo.value)

    def test_refused_write_creates_no_new_directory(self, tmp_path: Path):
        occupied = tmp_path / "run"
        occupied.mkdir()
        (occupied / RESULTS_JSON_NAME).write_text("existing", encoding="utf-8")

        with pytest.raises(EvaluationArtifactExistsError):
            write_report(run_evaluation(dry_run=True), occupied)

        assert sorted(p.name for p in occupied.iterdir()) == [RESULTS_JSON_NAME], (
            "a refused write must not add files beside the existing artifact"
        )

    def test_two_separate_directories_hold_two_independent_runs(self, tmp_path: Path):
        first = default_run_dir(tmp_path / "llm", now=datetime(2026, 10, 7, 5, 51, 25, tzinfo=UTC))
        second = default_run_dir(tmp_path / "llm", now=datetime(2026, 10, 7, 6, 2, 0, tzinfo=UTC))

        write_report(run_evaluation(dry_run=True), first)
        write_report(run_evaluation(dry_run=True), second)

        assert first.is_dir() and second.is_dir()
        assert (first / RESULTS_JSON_NAME).is_file()
        assert (second / RESULTS_JSON_NAME).is_file()
        assert first != second

    def test_cli_reports_a_refused_write_and_exits_non_zero(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
    ):
        monkeypatch.chdir(tmp_path)
        monkeypatch.delenv(ENV_API_KEY, raising=False)
        out = tmp_path / "run"
        assert evaluate_main(["--dry-run", "--out", str(out)]) == 0

        exit_code = evaluate_main(["--dry-run", "--out", str(out)])

        captured = capsys.readouterr()
        assert exit_code == 1
        assert "refusing to overwrite" in captured.err
        assert "Nothing" in captured.err and "modified" in captured.err

    def test_guard_does_not_leave_a_partial_csv(self, tmp_path: Path):
        out = tmp_path / "run"
        write_report(run_evaluation(dry_run=True), out)
        # Remove the CSV only: the guard keys on the JSON, so the outcome must be unchanged.
        (out / RESULTS_CSV_NAME).unlink()

        with pytest.raises(EvaluationArtifactExistsError):
            write_report(run_evaluation(dry_run=True), out)

        assert not (out / RESULTS_CSV_NAME).exists(), (
            "the guard must not write a CSV that does not match a preserved JSON"
        )


class TestCredentialMetadata:
    """``credential_present`` must describe the run, and never the secret."""

    def test_dry_run_records_no_credential(self, tmp_path: Path):
        assert _payload_after_dry_run(tmp_path)["protocol"]["credential_present"] is False

    def test_live_run_records_a_credential(self, tmp_path: Path, live_client):
        write_report(run_evaluation(), tmp_path / "out")

        assert _payload(tmp_path / "out")["protocol"]["credential_present"] is True

    def test_live_run_still_records_no_credential_for_a_dry_run(self, tmp_path: Path, live_client):
        """A credential being configured must not mark a dry run as having used one."""
        write_report(run_evaluation(dry_run=True), tmp_path / "out")

        assert _payload(tmp_path / "out")["protocol"]["credential_present"] is False

    def test_credential_value_never_reaches_the_json_result(self, tmp_path: Path, live_client):
        write_report(run_evaluation(), tmp_path / "out")

        written = (tmp_path / "out" / RESULTS_JSON_NAME).read_text(encoding="utf-8")
        assert SECRET not in written

    def test_credential_value_never_reaches_the_csv_result(self, tmp_path: Path, live_client):
        write_report(run_evaluation(), tmp_path / "out")

        written = (tmp_path / "out" / RESULTS_CSV_NAME).read_text(encoding="utf-8")
        assert SECRET not in written

    def test_result_records_the_fact_and_never_the_secret(self, tmp_path: Path, live_client):
        write_report(run_evaluation(), tmp_path / "out")
        protocol = _payload(tmp_path / "out")["protocol"]

        assert protocol["credential_present"] is True
        assert SECRET not in json.dumps(protocol)
        # The fact that a credential was configured is recorded; the value is nowhere in it.
        assert ENV_API_KEY not in json.dumps(protocol)

    def test_dry_run_needs_no_credential_configured(self, tmp_path: Path, monkeypatch):
        for name in (ENV_API_KEY, ENV_MODEL):
            monkeypatch.delenv(name, raising=False)

        assert _payload_after_dry_run(tmp_path)["protocol"]["credential_present"] is False


def _payload_after_dry_run(tmp_path: Path) -> dict:
    write_report(run_evaluation(dry_run=True), tmp_path / "out")
    return _payload(tmp_path / "out")


class TestHistoricalArtifactUnchanged:
    """The preserved 4/19 run is the only live run with surviving raw evidence."""

    @pytest.mark.skipif(
        not HISTORICAL_JSON.is_file(),
        reason="evaluation/llm/ is gitignored; the preserved artifact is absent on a fresh clone",
    )
    def test_preserved_json_matches_its_recorded_hash(self):
        digest = hashlib.sha256(HISTORICAL_JSON.read_bytes()).hexdigest()

        assert digest == HISTORICAL_JSON_SHA256, (
            "the preserved 4/19 artifact must not change; it is the evidence that run exists"
        )

    @pytest.mark.skipif(
        not HISTORICAL_CSV.is_file(),
        reason="evaluation/llm/ is gitignored; the preserved artifact is absent on a fresh clone",
    )
    def test_preserved_csv_matches_its_recorded_hash(self):
        digest = hashlib.sha256(HISTORICAL_CSV.read_bytes()).hexdigest()

        assert digest == HISTORICAL_CSV_SHA256

    @pytest.mark.skipif(
        not HISTORICAL_JSON.is_file(),
        reason="evaluation/llm/ is gitignored; the preserved artifact is absent on a fresh clone",
    )
    def test_preserved_artifact_is_the_later_four_of_nineteen_run(self):
        payload = _payload(HISTORICAL_JSON)

        assert payload["protocol"]["dry_run"] is False
        assert len(payload["failed_datasets"]) == 16
        assert payload["metrics"]["extracted_total"] == 10
        assert payload["metrics"]["matched"] == 0

    @pytest.mark.skipif(
        not HISTORICAL_JSON.is_file(),
        reason="evaluation/llm/ is gitignored; the preserved artifact is absent on a fresh clone",
    )
    def test_no_credential_is_stored_in_the_preserved_artifact(self):
        written = HISTORICAL_JSON.read_text(encoding="utf-8")

        assert "gsk_" not in written


class TestDocumentationMatchesEvidence:
    """Documentation must not claim figures the preserved artifact does not contain."""

    def test_status_doc_distinguishes_the_two_runs(self):
        text = STATUS_DOC.read_text(encoding="utf-8")

        assert "4/19" in text and "7/19" in text, (
            "both runs must be named so they can be told apart"
        )

    def test_status_doc_marks_the_earlier_run_as_recorded_only(self):
        text = STATUS_DOC.read_text(encoding="utf-8")

        assert "no surviving raw artifact" in text.lower()
        assert "documentary record" in text.lower()

    def test_status_doc_does_not_attribute_earlier_figures_to_the_preserved_artifact(self):
        text = STATUS_DOC.read_text(encoding="utf-8")

        assert "does not contain the 7/19 results" in text

    def test_status_doc_reports_only_figures_the_artifact_supports(self):
        text = STATUS_DOC.read_text(encoding="utf-8")

        for figure in ("4 of 19", "16", "15", "3,304s"):
            assert figure in text, f"the preserved artifact supports {figure}, which must be stated"

    def test_status_doc_records_the_absence_of_validation_failures(self):
        text = STATUS_DOC.read_text(encoding="utf-8")

        assert "QuoteNotFoundError" in text
        assert "CompoundClaimError" in text

    def test_status_doc_keeps_the_quota_limitation_and_denies_a_benchmark(self):
        text = STATUS_DOC.read_text(encoding="utf-8")

        assert "infrastructure-limited" in text
        assert "200,000 tokens/day" in text
        assert "no valid model-quality benchmark" in text.lower()
        assert "19/19" in text

    def test_status_doc_states_no_metric_was_reconstructed(self):
        text = STATUS_DOC.read_text(encoding="utf-8")

        assert "not reconstructed" in text

    def test_readme_does_not_claim_the_artifact_holds_the_earlier_run(self):
        text = README.read_text(encoding="utf-8")

        assert "None." in text, "the README must mark the earlier run as having no artifact"
        assert "does not contain them" in text

    def test_readme_agrees_with_the_status_document_on_coverage(self):
        readme = README.read_text(encoding="utf-8")

        assert "4 of 19" in readme
        assert "7/19" in readme

    def test_readme_keeps_the_recall_ceiling_unchanged(self):
        """This work corrects reporting, not methodology: the ceiling must not move."""
        text = README.read_text(encoding="utf-8")

        assert "106/125 = 0.848" in text

    def test_readme_still_documents_the_timestamped_output(self):
        text = README.read_text(encoding="utf-8")

        assert "timestamped directory" in text
        assert "never overwritten" in text

    def test_protocol_doc_documents_the_timestamped_layout_and_version(self):
        text = (PROJECT_ROOT / "docs" / "llm-evaluation-protocol.md").read_text(encoding="utf-8")

        assert "evaluation/llm/<UTC-timestamp>/extraction-results.json" in text
        # The protocol version advances only through a deliberate amendment, and the document
        # must then name the version it replaced rather than silently rewriting it.
        assert f"| `protocol_version` | `{PROTOCOL_VERSION}` |" in text, (
            "the documented version must match the code constant"
        )
        assert "| `1.0` |" in text, "the version history must keep 1.0 on the record"
        assert "| `1.1` |" in text, "the version history must record the amendment"

    def test_protocol_doc_says_a_result_is_never_overwritten(self):
        text = (PROJECT_ROOT / "docs" / "llm-evaluation-protocol.md").read_text(encoding="utf-8")

        assert "never\noverwritten" in text or "never overwritten" in text
        assert "EvaluationArtifactExistsError" in text
