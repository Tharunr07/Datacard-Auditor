from __future__ import annotations

import csv
import json
from pathlib import Path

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
    assert [p["item_id"] for p in proposals] == [i["item_id"] for i in load_items()]
    assert all("not a human review" in p["proposed_by"] for p in proposals)
