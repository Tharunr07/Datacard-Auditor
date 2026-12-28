"""Scorer and direct-LLM baseline, on made-up claims only. No network, no benchmark labels."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from datacard_auditor.checkers.base import Table
from datacard_auditor.llm.errors import ProviderError
from datacard_auditor.verdict_eval.baseline import (
    DATA_UNAVAILABLE,
    NO_DATA,
    SYSTEM_PROMPT,
    BaselineClaim,
    BaselineConfig,
    build_messages,
    parse_response,
    run_baseline,
    table_excerpt,
)
from datacard_auditor.verdict_eval.scoring import (
    Label,
    ProvisionalLabelsError,
    ScoringConfig,
    compare,
    constant_predictions,
    load_labels,
    match_pipeline,
    most_common_verdict,
    score,
    summarise,
)

ROOT = Path(__file__).resolve().parents[1]
YES, NO, MAYBE, CANT = "CONFIRMED", "CONTRADICTED", "AMBIGUOUS", "CANNOT_VERIFY"
FAST = ScoringConfig(resamples=500)


def label(n: int, verdict: str, dataset: str = "a/x", kind: str = "row count", **kw) -> Label:
    return Label(f"T-{n}", dataset, kind, verdict, **kw)


# --- scoring -------------------------------------------------------------------------------


def test_scores_match_a_hand_worked_example() -> None:
    labels = [label(1, YES), label(2, YES), label(3, NO), label(4, NO), label(5, CANT)]
    got = {"T-1": YES, "T-2": NO, "T-3": NO, "T-4": None, "T-5": CANT}
    g = score(labels, got)["groups"]["all"]
    assert g["correct"] == 3
    assert g["accuracy"] == pytest.approx(0.6)
    assert g["no_verdict"] == 1
    assert g["per_verdict"][NO]["precision"] == pytest.approx(0.5)
    assert g["per_verdict"][NO]["recall"] == pytest.approx(0.5)
    # CONFIRMED 2/3, CONTRADICTED 1/2, CANNOT_VERIFY 1; AMBIGUOUS never occurs and is left out.
    assert g["per_verdict"][MAYBE]["f1"] is None
    assert g["macro_f1"] == pytest.approx((2 / 3 + 1 / 2 + 1) / 3)
    assert g["decided_rate"] == pytest.approx(3 / 5)
    assert g["decided_accuracy"] == pytest.approx(2 / 3)
    assert g["confusion"][NO]["NO_VERDICT"] == 1
    assert sum(n for row in g["confusion"].values() for n in row.values()) == 5


def test_column_claims_are_reported_apart_from_the_headline() -> None:
    labels = [
        label(1, YES, kind="column presence/types", expected_value="float64"),
        label(2, YES, kind="column presence/types", expected_value="Total rain (mm)"),
        label(3, NO),
    ]
    result = score(labels, constant_predictions(labels, YES))
    accuracy = {k: v["accuracy"] for k, v in result["groups"].items()}
    assert result["headline_group"] == "non_column"
    assert accuracy["non_column"] == 0
    assert accuracy["column"] == accuracy["column_typed"] == accuracy["column_descriptive"] == 1


def test_small_claim_types_get_counts_without_a_rate() -> None:
    labels = [label(i, YES) for i in range(10)] + [label(10, YES, kind="duplicates")]
    per_type = score(labels, constant_predictions(labels, YES))["per_claim_type"]
    assert per_type["row count"]["accuracy"] == 1
    assert per_type["duplicates"] == {"claims": 1, "correct": 1, "accuracy": None}


def test_predictions_must_cover_the_labels_exactly() -> None:
    labels = [label(1, YES), label(2, NO)]
    with pytest.raises(ValueError, match="1 missing"):
        score(labels, {"T-1": YES})
    with pytest.raises(ValueError, match="unknown predicted"):
        score(labels, {"T-1": YES, "T-2": "TRUE"})


def test_comparison_is_paired_and_the_interval_is_reproducible() -> None:
    labels = [label(i, YES, dataset=f"d/{i % 6}") for i in range(60)]
    good, bad = constant_predictions(labels, YES), constant_predictions(labels, NO)
    clear = compare(labels, [good], [bad], FAST)["all"]
    assert clear["difference"] == 1
    assert clear["interval"] == [1, 1]
    assert clear["excludes_zero"]
    same = compare(labels, [good], [good], FAST)["all"]
    assert same["interval"] == [0, 0]
    assert not same["excludes_zero"]
    mixed = {k: YES if i % 3 else NO for i, k in enumerate(good)}
    first = summarise(labels, [mixed], FAST)["all"]
    assert first == summarise(labels, [mixed], FAST)["all"]
    assert first["interval"][0] <= first["mean_accuracy"] <= first["interval"][1]


def test_repeats_give_mean_and_range_and_one_dataset_gives_no_interval() -> None:
    labels = [label(1, YES), label(2, YES)]
    runs = [{"T-1": YES, "T-2": YES}, {"T-1": YES, "T-2": NO}]
    s = summarise(labels, runs, FAST)["all"]
    assert s["mean_accuracy"] == pytest.approx(0.75)
    assert s["range"] == [0.5, 1.0]
    assert s["interval"] is None


def test_trivial_baseline_uses_the_most_common_label() -> None:
    assert most_common_verdict([label(1, NO), label(2, NO), label(3, YES)]) == NO


def test_pipeline_matching_handles_shared_quotes_misses_and_extras() -> None:
    quote = "100 rows, 3 columns"
    labels = [
        label(1, YES, quote=quote),
        label(2, NO, kind="column presence/types", quote=quote),
        label(3, YES, quote="never extracted"),
    ]
    records = [
        {
            "dataset": "a/x",
            "quote": quote,
            "claim_type": "column presence/types",
            "verdict": NO,
        },
        {
            "dataset": "a/x",
            "quote": "100  rows, 3 columns",
            "claim_type": "row count",
            "verdict": YES,
        },
        {"dataset": "a/x", "quote": "made up", "claim_type": "row count", "verdict": YES},
    ]
    predictions, extra = match_pipeline(labels, records)
    assert predictions == {"T-1": YES, "T-2": NO, "T-3": None}
    assert extra == 1


def test_provisional_benchmark_cannot_be_scored() -> None:
    manifest = ROOT / "evaluation/benchmark/v1.1-corrected/manifest.json"
    with pytest.raises(ProvisionalLabelsError):
        load_labels(manifest)


def test_reviewed_benchmark_loads(tmp_path: Path) -> None:
    (tmp_path / "claims.csv").write_text(
        "claim_id,dataset,claim_type,quote,referenced_column,expected_value\n"
        "T-1,a/x,row count,3 rows,,3\n",
        encoding="utf-8",
    )
    (tmp_path / "verdicts.csv").write_text(
        "claim_id,expected_verdict\nT-1,CONFIRMED\n", encoding="utf-8"
    )
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "label_status": "human-reviewed",
                "files": {
                    "claims_corrected": {"path": "claims.csv"},
                    "expected_verdicts": {"path": "verdicts.csv"},
                },
            }
        ),
        encoding="utf-8",
    )
    assert load_labels(manifest) == [label(1, YES, quote="3 rows", expected_value="3")]


# --- baseline ------------------------------------------------------------------------------


class StubClient:
    """Returns the queued replies in order and records what it was sent."""

    def __init__(self, *replies: str | Exception) -> None:
        self.replies = list(replies)
        self.sent: list[str] = []

    def complete(self, messages, *, max_tokens: int = 4000) -> str:
        self.sent.append("\n".join(m.content for m in messages))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def claim(n: int, dataset: str = "a/x", **kw) -> BaselineClaim:
    return BaselineClaim(f"T-{n}", dataset, "row count", f"quote {n}", expected_value="3", **kw)


def reply(*verdicts: str) -> str:
    return json.dumps(
        [{"claim": i, "verdict": v, "reason": "r"} for i, v in enumerate(verdicts, 1)]
    )


def run(claims, client, **kw):
    kw.setdefault("config", BaselineConfig(include_data=False))
    return run_baseline(
        claims, client=client, model="stub", documentation_for=lambda d: f"card {d}", **kw
    )


TABLE = Table.from_dict("a/x", {"n": list(range(200)), "t": ["x" * 500] + [None] * 199})


def test_claim_type_has_no_field_that_could_leak_an_answer() -> None:
    assert {f.name for f in dataclasses.fields(BaselineClaim)} == {
        "claim_id",
        "dataset",
        "claim_type",
        "quote",
        "referenced_column",
        "expected_value",
        "scope",
    }


def test_prompt_and_review_page_use_the_same_verdict_definitions() -> None:
    page = (ROOT / "evaluation/benchmark/human-review-v1.1/review.template.html").read_text(
        encoding="utf-8"
    )
    lines = [x[2:] for x in SYSTEM_PROMPT.splitlines() if x.startswith("- ")]
    assert len(lines) == 4
    assert all(x in page for x in lines)


def test_excerpt_is_fixed_and_limited() -> None:
    config = BaselineConfig(head_rows=5, sample_rows=7, max_cell_chars=10)
    text = table_excerpt(TABLE, config)
    assert text == table_excerpt(TABLE, config)
    assert text != table_excerpt(TABLE, dataclasses.replace(config, sample_seed=1))
    assert "Rows: 200" in text
    numbered = [x for x in text.splitlines() if x.split(",")[0].isdigit()]
    assert len(numbered) == 12
    assert len({x.split(",")[0] for x in numbered}) == 12
    assert "x" * 11 not in text


def test_small_tables_are_shown_whole() -> None:
    text = table_excerpt(Table.from_dict("a/x", {"n": [1, 2]}), BaselineConfig())
    assert "First 2 rows" in text
    assert "random" not in text


def test_prompt_says_when_data_is_withheld_or_missing() -> None:
    withheld = build_messages("card", [claim(1)], TABLE, BaselineConfig(include_data=False))
    assert NO_DATA in withheld[1].content
    assert "Rows: 200" not in withheld[1].content
    missing = build_messages("card", [claim(1)], None, BaselineConfig())
    assert DATA_UNAVAILABLE in missing[1].content


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (reply(YES, NO), {1: (YES, "r"), 2: (NO, "r")}),
        ("```json\n" + reply(YES) + "\n```", {1: (YES, "r")}),
        ("not json", {}),
        ('{"claim": 1, "verdict": "CONFIRMED"}', {}),
        ('[{"claim": 1, "verdict": "confirmed"}]', {}),
        ('[{"claim": 9, "verdict": "CONFIRMED"}, {"claim": true, "verdict": "CONFIRMED"}]', {}),
        (
            '[{"claim": 1, "verdict": "CONFIRMED"}, {"claim": 1, "verdict": "AMBIGUOUS"},'
            ' {"claim": 1, "verdict": "AMBIGUOUS"}]',
            {},
        ),
    ],
)
def test_parsing_accepts_only_clear_answers(text: str, expected: dict) -> None:
    assert parse_response(text, 2) == expected


def test_only_unanswered_claims_are_asked_again() -> None:
    client = StubClient(reply(YES), reply(NO))
    result = run([claim(1), claim(2)], client)
    assert result.scorable() == {"T-1": YES, "T-2": NO}
    assert "quote 1" not in client.sent[1]
    assert "quote 2" in client.sent[1]


def test_bad_output_ends_as_no_verdict_but_the_run_is_scorable() -> None:
    result = run([claim(1)], StubClient("?", "?", "?"))
    assert result.scorable() == {"T-1": None}
    assert len(result.calls) == 3


def test_provider_failure_makes_the_run_unscorable() -> None:
    waits: list[float] = []
    errors = [ProviderError("HTTP 429", retry_after=4) for _ in range(3)]
    result = run([claim(1)], StubClient(*errors), sleep=waits.append)
    assert waits == [4, 4]
    assert not result.complete
    with pytest.raises(ValueError, match="incomplete"):
        result.scorable()


def test_provider_failure_followed_by_an_answer_is_fine() -> None:
    client = StubClient(ProviderError("HTTP 500"), reply(YES))
    assert run([claim(1)], client, sleep=lambda s: None).scorable() == {"T-1": YES}


def test_batches_follow_dataset_scope_and_size() -> None:
    claims = [claim(1), claim(2), claim(3), claim(4, scope="split:test"), claim(5, "b/y")]
    asked: list[tuple[str, str]] = []

    def table_for(dataset: str, scope: str) -> Table:
        asked.append((dataset, scope))
        return TABLE

    client = StubClient(reply(YES, YES), reply(YES), reply(NO), reply(CANT))
    result = run(claims, client, table_for=table_for, config=BaselineConfig(batch_size=2))
    assert asked == [("a/x", ""), ("a/x", "split:test"), ("b/y", "")]
    assert [c["claim_ids"] for c in result.calls] == [["T-1", "T-2"], ["T-3"], ["T-4"], ["T-5"]]
    assert "card b/y" in client.sent[3]
    assert "the test split" in client.sent[2]


def test_data_condition_requires_a_table_source() -> None:
    with pytest.raises(ValueError, match="table_for"):
        run([claim(1)], StubClient(), config=BaselineConfig())


def test_saved_run_keeps_raw_output_and_is_never_overwritten(tmp_path: Path) -> None:
    result = run([claim(1)], StubClient(reply(YES)))
    path = result.write(tmp_path / "out" / "run.json")
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["calls"][0]["response"] == reply(YES)
    assert saved["config"]["sample_seed"] == BaselineConfig().sample_seed
    assert saved["complete"] is True
    with pytest.raises(FileExistsError):
        result.write(path)
