from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "evaluation/benchmark/v1.1-corrected"
PACK = ROOT / "evaluation/benchmark/human-review-v1.1"
VERDICTS = {"CONFIRMED", "CONTRADICTED", "AMBIGUOUS", "CANNOT_VERIFY"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_items() -> list[dict]:
    return json.loads((PACK / "review-items.json").read_text(encoding="utf-8"))


def test_pack_covers_the_queue_and_the_unapplied_candidates() -> None:
    items = load_items()
    queue = [r["claim_id"] for r in read_csv(BENCH / "review-queue.csv")]
    candidates = [
        r["correction_id"]
        for r in read_csv(BENCH / "corrections.csv")
        if r["status"] == "reviewed_not_applied"
    ]
    assert [i["claim_id"] for i in items if i["kind"] == "flagged"] == queue
    assert [i["item_id"] for i in items if i["kind"] == "correction"] == candidates
    assert len({i["item_id"] for i in items}) == len(items)


def test_reviewer_items_hold_no_verdicts_or_proposals() -> None:
    for item in load_items():
        assert not {"expected_verdict", "proposed_decision", "rationale"} & item.keys()
        assert item["evidence"].strip()
        assert not any(v in json.dumps(item) for v in VERDICTS), item["item_id"]


def test_page_embeds_the_same_items() -> None:
    page = (PACK / "review.html").read_text(encoding="utf-8")
    line = next(x for x in page.splitlines() if x.startswith("const ITEMS="))
    assert json.loads(line.removeprefix("const ITEMS=").removesuffix(";")) == load_items()


def test_proposals_are_labelled_as_not_human() -> None:
    proposals = read_csv(PACK / "ai-proposals.csv")
    # The blind check has no proposals, so there is nothing to compare it with too early.
    expected = [i["item_id"] for i in load_items() if i["kind"] not in {"sample", "rest"}]
    assert [p["item_id"] for p in proposals] == expected
    assert all("not a human review" in p["proposed_by"] for p in proposals)


def test_blind_check_draws_40_claims_nobody_else_covers() -> None:
    items = load_items()
    sample = {i["claim_id"] for i in items if i["kind"] == "sample"}
    covered = {i["claim_id"] for i in items if i["kind"] in {"flagged", "extra"}}
    claims = {r["claim_id"] for r in read_csv(BENCH / "claims.corrected.csv")}
    assert len(sample) == 40
    assert not sample & covered
    rest = {i["claim_id"] for i in items if i["kind"] == "rest"}
    assert rest == claims - covered - sample
    assert len(rest) == 94


def _checker():
    spec = importlib.util.spec_from_file_location("check_decisions", PACK / "check_decisions.py")
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _row(item_id: str, decision: str, reviewer: str = "Test") -> dict[str, str]:
    return {"item_id": item_id, "decision": decision, "reviewer": reviewer}


def test_agreement_matches_a_hand_worked_example() -> None:
    first = [_row("a", "CONFIRMED"), _row("b", "CONFIRMED"), _row("c", "CONTRADICTED")]
    second = [_row("a", "CONFIRMED"), _row("b", "CONTRADICTED"), _row("c", "CONTRADICTED")]
    result = _checker().agreement(first, [*second, _row("only-second", "CONFIRMED")])
    assert result["claims"] == 3
    assert result["agreement"] == pytest.approx(2 / 3)
    # Expected by chance: (2*1 + 1*2) / 9 = 4/9, so kappa = (6/9 - 4/9) / (5/9).
    assert result["kappa"] == pytest.approx(0.4)
    assert result["different"] == ["b"]
    assert _checker().agreement(first, [])["claims"] == 0


def test_second_reviewer_gets_30_claims_from_the_first_review() -> None:
    page = (PACK / "review.html").read_text(encoding="utf-8")
    line = next(x for x in page.splitlines() if x.startswith("const SECOND="))
    second = json.loads(line.removeprefix("const SECOND=new Set(").removesuffix(");"))
    kinds = {i["item_id"]: i["kind"] for i in load_items()}
    assert len(set(second)) == 30
    assert {kinds[i] for i in second} <= {"flagged", "extra", "sample"}


def test_blind_check_result_appears_only_when_complete() -> None:
    check = _checker().check
    items = [{"item_id": f"T-{i}", "kind": "sample"} for i in range(3)]
    labels = {f"T-{i}": "CONFIRMED" for i in range(3)}
    partial = check([_row("T-0", "CONTRADICTED")], items, labels)
    assert partial["blind_check"] is None
    assert partial["progress"] == {"sample": (1, 3)}
    one = [_row("T-0", "CONTRADICTED"), _row("T-1", "CONFIRMED"), _row("T-2", "CONFIRMED")]
    assert check(one, items, labels)["blind_check"] == {
        "different": ["T-0"],
        "review_all_remaining": False,
    }
    two = [*one[:2], _row("T-2", "AMBIGUOUS")]
    assert check(two, items, labels)["blind_check"]["review_all_remaining"] is True


def test_decision_checks_report_bad_rows() -> None:
    items = [{"item_id": "T-0", "kind": "sample"}, {"item_id": "C-0", "kind": "correction"}]
    rows = [_row("T-0", "APPLY"), _row("C-0", "APPLY", " "), _row("X", "CONFIRMED")]
    result = _checker().check(rows, items, {"T-0": "CONFIRMED"})
    assert len(result["problems"]) == 3
    assert result["blind_check"] is None
