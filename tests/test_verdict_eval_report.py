"""The results report, on made-up verdicts for made-up claims."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from datacard_auditor.verdict_eval import report
from datacard_auditor.verdict_eval.scoring import Label, ScoringConfig, score, summarise

ROOT = Path(__file__).resolve().parents[1]


def results(status: str = "sample-checked") -> dict:
    labels = [
        Label(
            f"T-{i}",
            f"d/{i % 3}",
            "row count",
            "CONTRADICTED" if i < 2 else "CONFIRMED",
            source="human",
        )
        for i in range(10)
    ]
    tool = {x.claim_id: "CONTRADICTED" if x.claim_id == "T-0" else "CONFIRMED" for x in labels}
    config = ScoringConfig(resamples=50)
    condition = {
        "summary": summarise(labels, [tool], config),
        "runs": [score(labels, tool, config)],
    }
    return {
        "provenance": {
            "label_status": status,
            "started": "2026-01-01T00:00:00+00:00",
            "benchmark_version": "made-up",
            "review": {
                "human_labels": 4,
                "labels_accepted_after_blind_check": 6,
                "blind_check_differences": 1,
                "excluded_claims": 5,
                "reviewer_had_seen_checker_results": "no",
            },
        },
        "conditions": {"A": condition, "E_always_confirmed": condition},
    }


def test_report_states_the_score_with_its_limits() -> None:
    text = report.render(report.summary(results()))
    assert "**9 of 10 claims (90.0%)**" in text
    assert "Of the 2 claims labelled as contradicted, it found 1." in text
    assert "judged 4 of the 10 labels" in text
    assert "The other 6 labels were made by a script" in text
    assert "5 of the benchmark's claims are left out" in text
    assert "has not been run" in text


def test_blind_is_claimed_only_when_the_reviewer_said_so() -> None:
    data = results()
    assert "without seeing the tool's answers" in report.render(report.summary(data))
    data["provenance"]["review"]["reviewer_had_seen_checker_results"] = "some"
    text = report.render(report.summary(data))
    assert "without seeing" not in text
    assert "already seen the tool's answers: some" in text


@pytest.mark.parametrize(("interval", "clear"), [([0.05, 0.3], True), ([-0.1, 0.3], False)])
def test_llm_comparison_claims_a_win_only_when_it_is_clear(interval: list, clear: bool) -> None:
    data = results()
    data["conditions"]["D"] = data["conditions"]["A"]
    difference = {"difference": 0.12, "interval": interval, "excludes_zero": clear}
    data["comparisons"] = {"A minus D": {"all": difference}}
    text = report.render(report.summary(data))
    assert "scored 12.0 points higher" in text
    assert ("does not show that either is better" in text) is not clear
    assert "has not been run" not in text


def test_provisional_results_lead_with_the_warning() -> None:
    data = results(status="provisional")
    data["provenance"]["review"] = {
        "human_labels": 0,
        "script_labels": 10,
        "ai_opinion": {"tool": "made-up", "claims": 10, "agreement": 0.8, "kappa": 0.5},
    }
    s = report.summary(data)
    text = report.render(s)
    assert text.startswith("> **Provisional: no person has checked these labels.")
    assert "agreed with the script on **9 of 10" in text
    assert "gave the expected verdict" not in text
    assert "not a review" in text
    assert "80.0% of 10" in text
    assert report.warning(report.summary(results())) == ""


def test_unreviewed_results_are_refused() -> None:
    with pytest.raises(report.ReportError):
        report.summary(results(status=""))


def test_command_updates_all_three_places(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "frontend/data").mkdir(parents=True)
    readme = f"before\n{report.START}\nold\n{report.END}\nafter\n"
    (tmp_path / "README.md").write_text(readme, encoding="utf-8")
    source = tmp_path / "results.json"
    source.write_text(json.dumps(results()), encoding="utf-8")
    assert report.main([str(source)], root=tmp_path) == 0
    text = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert text.startswith("before\n")
    assert text.endswith("\nafter\n")
    assert "old" not in text
    assert "9 of 10" in text
    page = json.loads((tmp_path / "frontend/data/evaluation.json").read_text(encoding="utf-8"))
    assert page["status"] == "ready"
    assert page["limits"]
    # A second run replaces the section instead of adding another.
    assert report.main([str(source)], root=tmp_path) == 0
    assert (tmp_path / "README.md").read_text(encoding="utf-8") == text


def test_project_readme_has_a_place_for_results() -> None:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert report.update_readme(text, report.summary(results())) != text


def test_website_result_is_pending_or_complete() -> None:
    data = json.loads((ROOT / "frontend/data/evaluation.json").read_text(encoding="utf-8"))
    assert data["status"] in {"pending", "ready"}
    if data["status"] == "ready":
        assert data["limits"]
        assert data["conditions"][0]["id"] == "A"


def test_small_claim_types_are_not_shown_one_by_one_before_the_human_check() -> None:
    types = {
        "column": {"claims": 20, "correct": 19, "accuracy": 0.95},
        "duplicates": {"claims": 1, "correct": 0, "accuracy": None},
        "row count": {"claims": 4, "correct": 4, "accuracy": None},
    }
    data = results(status="provisional")
    data["conditions"]["A"]["runs"][0]["per_claim_type"] = types
    shown = report.summary(data)["per_claim_type"]
    assert shown["all other types together"] == {"claims": 5, "correct": 4, "accuracy": 0.8}
    assert "duplicates" not in shown and "column" in shown
    data["provenance"]["label_status"] = "sample-checked"
    assert report.summary(data)["per_claim_type"] == types
