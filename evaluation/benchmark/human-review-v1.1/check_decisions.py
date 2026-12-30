"""Check an exported decisions file. Reads only; it changes no label.

    python evaluation/benchmark/human-review-v1.1/check_decisions.py decisions/decisions-name.csv
    python evaluation/benchmark/human-review-v1.1/check_decisions.py first.csv --second second.csv

Shows how much is left. Once all 40 blind-check claims are decided, it also says how many differ
from the provisional labels, and whether the other 94 unreviewed labels need checking too. With
--second it reports how often two reviewers agree.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABELS = HERE.parent / "v1.1-corrected/expected-verdicts.annotation.csv"
VERDICTS = {"CONFIRMED", "CONTRADICTED", "AMBIGUOUS", "CANNOT_VERIFY"}
CORRECTIONS = {"APPLY", "KEEP_ORIGINAL", "UNSURE"}
#: The protocol asks for all remaining labels to be reviewed when more than this many are wrong.
ALLOWED_DIFFERENCES = 1


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check(decisions: list[dict[str, str]], items: list[dict], labels: dict[str, str]) -> dict:
    kinds = {i["item_id"]: i["kind"] for i in items}
    problems = []
    decided: dict[str, str] = {}
    for row in decisions:
        item, decision = row["item_id"], row["decision"]
        if item not in kinds:
            problems.append(f"{item}: not in the review pack")
        elif item in decided:
            problems.append(f"{item}: decided twice")
        elif decision not in (CORRECTIONS if kinds[item] == "correction" else VERDICTS):
            problems.append(f"{item}: unknown decision {decision!r}")
        elif not row["reviewer"].strip():
            problems.append(f"{item}: no reviewer name")
        else:
            decided[item] = decision
    total, done = Counter(kinds.values()), Counter(kinds[i] for i in decided)
    result = {
        "progress": {k: (done[k], n) for k, n in total.items()},
        "problems": problems,
        "blind_check": None,
    }
    # Shown only when complete, so partial results cannot steer the remaining decisions.
    if done["sample"] == total["sample"]:
        differ = [i for i, k in kinds.items() if k == "sample" and decided[i] != labels[i]]
        result["blind_check"] = {
            "different": differ,
            "review_all_remaining": len(differ) > ALLOWED_DIFFERENCES,
        }
    return result


def agreement(first: list[dict[str, str]], second: list[dict[str, str]]) -> dict:
    """Raw agreement and Cohen's kappa over the claims both people judged."""
    a = {r["item_id"]: r["decision"] for r in first if r["decision"] in VERDICTS}
    b = {r["item_id"]: r["decision"] for r in second if r["decision"] in VERDICTS}
    shared = sorted(a.keys() & b.keys())
    n = len(shared)
    if not n:
        return {"claims": 0, "agreement": None, "kappa": None, "different": []}
    same = sum(a[i] == b[i] for i in shared) / n
    left, right = Counter(a[i] for i in shared), Counter(b[i] for i in shared)
    chance = sum(left[v] * right[v] for v in VERDICTS) / n**2
    return {
        "claims": n,
        "agreement": same,
        # Undefined when both people gave every claim the same single verdict.
        "kappa": None if chance == 1 else (same - chance) / (1 - chance),
        "different": [i for i in shared if a[i] != b[i]],
    }


def main(argv: list[str]) -> int:
    second = argv[2] if len(argv) == 3 and argv[1] == "--second" else ""
    if len(argv) != 1 and not second:
        print(__doc__)
        return 2
    items = json.loads((HERE / "review-items.json").read_text(encoding="utf-8"))
    labels = {r["claim_id"]: r["expected_verdict"] for r in read_csv(LABELS)}
    result = check(read_csv(Path(argv[0])), items, labels)
    for kind, (done, total) in result["progress"].items():
        if kind != "rest" or done:
            print(f"{kind}: {done} of {total} decided")
    for problem in result["problems"]:
        print(f"problem: {problem}")
    blind = result["blind_check"]
    if blind is None:
        print("Blind check: finish all 40 to see the result")
    else:
        print(f"Blind check: {len(blind['different'])} of 40 differ from the provisional labels")
        for claim in blind["different"]:
            print(f"  {claim}")
        if blind["review_all_remaining"]:
            print("Review the other 94 labels too: open review.html?rest and use the Remaining labels list")
        else:
            print("The other 94 labels can stand")
    if second:
        both = agreement(read_csv(Path(argv[0])), read_csv(Path(second)))
        if both["claims"]:
            kappa = "undefined" if both["kappa"] is None else f"{both['kappa']:.2f}"
            print(f"Two reviewers: {both['claims']} shared claims, {both['agreement']:.0%} agreement, kappa {kappa}")
            print("Differences to discuss: " + (", ".join(both["different"]) or "none"))
        else:
            print("Two reviewers: no shared claims")
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
