"""Scoped tables and the evaluation command, on made-up data. No network, no real labels."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from datacard_auditor.checkers.base import Table
from datacard_auditor.llm.errors import ProviderError
from datacard_auditor.llm.types import Documentation
from datacard_auditor.schema.claim import load_claims
from datacard_auditor.verdict_eval import run as run_module
from datacard_auditor.verdict_eval.baseline import BaselineClaim, BaselineConfig, build_messages
from datacard_auditor.verdict_eval.run import RunError, evaluate, main, plan
from datacard_auditor.verdict_eval.scoring import VERDICTS, Label, ScoringConfig
from datacard_auditor.verdict_eval.tables import (
    EXTRA_FILES_DIR,
    ScopeError,
    TableSource,
    load_scopes,
    scope_for,
)

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "evaluation/benchmark"
MANIFEST = BENCH / "v1.1-corrected/manifest.json"
SCOPES = BENCH / "human-review-v1.1/claim-scopes.csv"
SMALL = ScoringConfig(resamples=50)


# --- scoped tables -------------------------------------------------------------------------


@pytest.fixture
def source(tmp_path: Path) -> TableSource:
    (tmp_path / "a__x").mkdir()
    extra = tmp_path / EXTRA_FILES_DIR / "a__x"
    extra.mkdir(parents=True)
    (extra / "more.csv").write_text("n,ratio,code,note\n1,0.5,007,\n2,,010,hi\n", encoding="utf-8")
    loads: list[str] = []

    def loader(dataset: str, raw_root) -> Table:
        loads.append(dataset)
        return Table.from_dict(
            dataset,
            {"v": [1, 2, 3, 4], "day": ["2026-01-01", "2026-02-01", None, "2026-03-01"]},
            split_labels=("train", "train", "test", "test"),
        )

    result = TableSource(tmp_path, loader)
    result.loads = loads  # type: ignore[attr-defined]
    return result


def column(table: Table | None, name: str) -> list:
    assert table is not None
    return next(list(c.values) for c in table.columns if c.name == name)


def test_each_scope_selects_its_part(source: TableSource) -> None:
    assert column(source("a/x"), "v") == [1, 2, 3, 4]
    assert column(source("a/x", "split:test"), "v") == [3, 4]
    assert column(source("a/x", "where:day>=2026-02-01"), "v") == [2, 4]
    assert source.loads == ["a/x"]  # type: ignore[attr-defined]


def test_file_scope_reads_a_typed_csv(source: TableSource) -> None:
    table = source("a/x", "file:more.csv")
    assert column(table, "n") == [1, 2]
    assert column(table, "ratio") == [0.5, None]
    assert column(table, "code") == ["007", "010"]
    assert column(table, "note") == [None, "hi"]


def test_missing_data_is_none_and_never_the_whole_table(source: TableSource) -> None:
    assert source("a/x", "unavailable") is None
    assert source("a/x", "file:absent.csv") is None
    assert source("b/y") is None
    assert source("b/y", "split:train") is None


@pytest.mark.parametrize(
    "scope", ["split:dev", "where:nope>=1", "where:day", "file:../secret.csv", "file:", "train"]
)
def test_bad_scopes_are_refused(source: TableSource, scope: str) -> None:
    with pytest.raises(ScopeError):
        source("a/x", scope)


def test_scope_rule_can_be_switched() -> None:
    scopes = {"T-1": "split:train"}
    assert scope_for("T-1", scopes, "claim") == "split:train"
    assert scope_for("T-2", scopes, "claim") == ""
    assert scope_for("T-1", scopes, "whole") == ""
    with pytest.raises(ScopeError):
        scope_for("T-1", scopes, "other")


def test_proposed_scopes_name_real_claims() -> None:
    with (BENCH / "v1.1-corrected/claims.corrected.csv").open(encoding="utf-8", newline="") as f:
        ids = {r["claim_id"] for r in csv.DictReader(f)}
    assert load_scopes(SCOPES).keys() <= ids


def test_unpublished_data_is_not_hinted_at_without_data() -> None:
    def prompt(scope: str) -> str:
        item = BaselineClaim("T-1", "a/x", "row count", "q", scope=scope)
        return build_messages("card", [item], None, BaselineConfig(include_data=False))[1].content

    assert prompt("unavailable") == prompt("")
    assert "cities.csv" in prompt("file:cities.csv")


# --- running -------------------------------------------------------------------------------

FIELDS = [
    "claim_id",
    "dataset",
    "claim_type",
    "quote",
    "doc_location",
    "testability",
    "applicable_checker",
    "referenced_column",
    "expected_value",
    "notes",
]
ROWS = [
    ("CLM-9001", "a/x", "row count", "2 rows in train", "row_count_check", "", "2"),
    ("CLM-9002", "a/x", "row count", "9 rows in total", "row_count_check", "", "9"),
    ("CLM-9003", "b/y", "row count", "5 rows", "row_count_check", "", "5"),
]
TRUTH = ["CONFIRMED", "CONTRADICTED", "CANNOT_VERIFY"]


@pytest.fixture
def bench(tmp_path: Path) -> dict:
    path = tmp_path / "claims.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        for claim_id, dataset, kind, quote, checker, col, expected in ROWS:
            # Labelled ambiguous on purpose: the annotators' label must not decide a verdict.
            writer.writerow(
                [
                    claim_id,
                    dataset,
                    kind,
                    quote,
                    "README.md",
                    "ambiguous",
                    checker,
                    col,
                    expected,
                    "",
                ]
            )
    table = Table.from_dict("a/x", {"v": [1, 2, 3]}, split_labels=("train", "train", "test"))
    parts = {("a/x", ""): table, ("a/x", "split:train"): table.subset_split("train")}
    return {
        "claims": load_claims(path),
        "labels": [
            Label(r[0], r[1], r[2], v, quote=r[3], expected_value=r[6])
            for r, v in zip(ROWS, TRUTH, strict=True)
        ],
        "scopes": {"CLM-9001": "split:train", "CLM-9002": "", "CLM-9003": ""},
        "tables": lambda dataset, scope: parts.get((dataset, scope)),
        "documentation_for": lambda d: Documentation(d, "2 rows in train. 9 rows in total. 5 rows"),
        "scoring": SMALL,
    }


class AlwaysConfirmed:
    """Answers every claim in the prompt with CONFIRMED."""

    def complete(self, messages, *, max_tokens: int = 4000) -> str:
        block = messages[1].content.split("<claims>\n")[1].split("\n</claims>")[0]
        return json.dumps(
            [
                {"claim": c["claim"], "verdict": "CONFIRMED", "reason": "r"}
                for c in json.loads(block)
            ]
        )


class Down:
    def complete(self, messages, *, max_tokens: int = 4000) -> str:
        raise ProviderError("HTTP 500")


def test_checkers_and_baseline_are_run_and_compared(bench: dict, tmp_path: Path) -> None:
    out = tmp_path / "out"
    results = evaluate(
        **bench, conditions=["A", "C", "D"], out=out, client=AlwaysConfirmed(), model="stub", runs=2
    )
    saved = json.loads((out / "A-1.json").read_text(encoding="utf-8"))["predictions"]
    assert list(saved.values()) == TRUTH
    accuracy = {k: v["summary"]["all"]["mean_accuracy"] for k, v in results["conditions"].items()}
    assert accuracy["A"] == 1
    assert accuracy["D"] == accuracy["E_always_confirmed"] == pytest.approx(1 / 3)
    assert results["comparisons"]["A minus D"]["all"]["difference"] == pytest.approx(2 / 3)
    names = {
        "A-1.json",
        "C-1.json",
        "C-2.json",
        "D-1.json",
        "D-2.json",
        "results.json",
        "identity.json",
    }
    assert {p.name for p in out.iterdir()} == names
    with pytest.raises(FileExistsError):
        evaluate(**bench, conditions=["A"], out=out)


def test_whole_rule_changes_what_the_checker_sees(bench: dict, tmp_path: Path) -> None:
    bench["scopes"] = dict.fromkeys(bench["scopes"], "")
    evaluate(**bench, conditions=["A"], out=tmp_path / "out")
    saved = json.loads((tmp_path / "out/A-1.json").read_text(encoding="utf-8"))["predictions"]
    assert saved["CLM-9001"] != "CONFIRMED"


@pytest.mark.parametrize("condition", ["B", "D"])
def test_a_provider_failure_leaves_the_condition_unscored(
    bench: dict, tmp_path: Path, condition: str
) -> None:
    results = evaluate(
        **bench, conditions=["A", condition], out=tmp_path / "out", client=Down(), runs=1
    )
    assert condition in results["incomplete"]
    assert condition not in results["conditions"]
    assert "A" in results["conditions"]


def test_full_pipeline_is_matched_to_the_benchmark(bench: dict, tmp_path: Path) -> None:
    class Extractor:
        def complete(self, messages, *, max_tokens: int = 4000) -> str:
            found = {
                "quote": "9 rows in total",
                "doc_location": "README.md",
                "claim_type": "row count",
                "testability": "testable",
                "expected_value": "9",
                "referenced_column": "",
                "count_unit": "rows",
                "notes": "",
            }
            return json.dumps({"claims": [found]})

    out = tmp_path / "out"
    results = evaluate(**bench, conditions=["B"], out=out, client=Extractor(), runs=1)
    saved = json.loads((out / "B-1.json").read_text(encoding="utf-8"))
    assert saved["predictions"] == {
        "CLM-9001": None,
        "CLM-9002": "CONTRADICTED",
        "CLM-9003": None,
    }
    # The same claim was also "found" in the other card, where the benchmark does not have it.
    assert results["extra_claims"] == {"B": [1]}


def test_unusable_extraction_counts_as_missed_claims(bench: dict, tmp_path: Path) -> None:
    class Nonsense:
        def complete(self, messages, *, max_tokens: int = 4000) -> str:
            return "no json here"

    results = evaluate(**bench, conditions=["B"], out=tmp_path / "o", client=Nonsense(), runs=1)
    assert not results["incomplete"]
    assert results["conditions"]["B"]["runs"][0]["groups"]["all"]["no_verdict"] == 3


def test_model_conditions_need_a_client(bench: dict, tmp_path: Path) -> None:
    with pytest.raises(RunError):
        evaluate(**bench, conditions=["D"], out=tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_plan_shows_no_verdict(bench: dict) -> None:
    del bench["labels"], bench["scoring"]
    result = plan(**bench, runs=3)
    assert result["claims"] == 3
    assert result["claims_without_data"] == 1
    assert result["requests"]["D"]["calls"] == 9
    assert not any(v in json.dumps(result) for v in VERDICTS)


def test_command_refuses_provisional_labels(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    code = main(["--manifest", str(MANIFEST), "--scopes", str(SCOPES), "--out", str(out)])
    assert code == 2
    assert "provisional" in capsys.readouterr().err
    assert not out.exists()


@pytest.mark.parametrize(
    ("extra", "status", "message"),
    [
        (["--conditions", "D"], "", "--live"),
        (["--conditions", "A"], " M file.py", "commit the code"),
        (["--conditions", "X"], "", "choose conditions"),
    ],
)
def test_command_guards(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
    extra: list[str],
    status: str,
    message: str,
) -> None:
    # Stand in for a reviewed benchmark; every case must stop before any claim is judged.
    monkeypatch.setattr(run_module, "load_labels", lambda path, **kw: [])
    monkeypatch.setattr(run_module, "_git", lambda *a: status if a[0] == "status" else "abc123")
    monkeypatch.setattr(run_module, "evaluate", lambda **kw: pytest.fail("must not run"))
    out = tmp_path / "out"
    args = ["--manifest", str(MANIFEST), "--scopes", str(SCOPES), "--out", str(out), *extra]
    assert main(args) == 2
    assert message in capsys.readouterr().err
    assert not out.exists()


class DownAfter:
    """Answers a set number of times, then fails like a provider that hit its daily limit."""

    def __init__(self, answers: int) -> None:
        self.left = answers
        self.calls = 0

    def complete(self, messages, *, max_tokens: int = 4000) -> str:
        self.calls += 1
        if self.left <= 0:
            raise ProviderError("HTTP 429 daily limit")
        self.left -= 1
        return AlwaysConfirmed().complete(messages)


def test_a_stopped_evaluation_continues_without_repeating_finished_runs(
    bench: dict, tmp_path: Path
) -> None:
    out = tmp_path / "out"
    common = {**bench, "conditions": ["A", "C", "D"], "out": out, "model": "stub", "runs": 2}
    # Each run is three requests, so the limit lands inside the second run of C.
    first = DownAfter(4)
    stopped = evaluate(**common, client=first)
    assert set(stopped["incomplete"]) == {"C", "D"}
    assert not (out / "D-1.json").exists()
    assert first.calls == 4 + 3  # one batch, tried three times, and then nothing more

    kept = (out / "C-1.json").read_bytes()
    second = DownAfter(100)
    done = evaluate(**common, client=second, resume=True)
    assert not done["incomplete"]
    assert second.calls == 9
    assert (out / "C-1.json").read_bytes() == kept
    assert (out / "C-2.earlier-1.json").exists()
    assert done["conditions"]["D"]["summary"]["all"]["runs"] == 2


def test_continuing_with_other_settings_is_refused(bench: dict, tmp_path: Path) -> None:
    out = tmp_path / "out"
    common = {**bench, "conditions": ["A", "C"], "out": out, "runs": 1}
    evaluate(**common, client=AlwaysConfirmed(), model="one")
    with pytest.raises(RunError, match="model changed"):
        evaluate(**common, client=AlwaysConfirmed(), model="two", resume=True)
    with pytest.raises(RunError, match="no evaluation"):
        missing = {**common, "out": tmp_path / "none"}
        evaluate(**missing, client=AlwaysConfirmed(), model="one", resume=True)
