"""Turn ``results.json`` into the results page, the README section and the website's data.

    python -m datacard_auditor.verdict_eval.report evaluation/verdicts/<run>/results.json

Every number is copied from the results file. The limits of the labels are written next to the
numbers, so neither can be quoted without the other being close by.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .scoring import PROVISIONAL_STATUS, SAMPLE_STATUS, SCORABLE

ROOT = Path(__file__).resolve().parents[3]
START, END = "<!-- results:start -->", "<!-- results:end -->"
GROUP_NAMES = {
    "all": "All claims",
    "column": "Column claims",
    "other_checkable": "Other claims a checker can test",
    "human_checked": "Claims judged by a person",
}
CONDITION_NAMES = {
    "A": "DataCard Auditor",
    "B": "Full pipeline",
    "C": "LLM, no data",
    "D": "LLM, with a data sample",
    "E_always_confirmed": "Always answering Confirmed",
    "E_most_common": "Always giving the most common label",
}


SMALL_TYPE = 10  # claim types with fewer claims are too small to describe on their own


class ReportError(ValueError):
    """The results cannot be reported."""


def _percent(value: float | None) -> str:
    return "n/a" if value is None else f"{100 * value:.1f}%"


def _claim_types(types: dict, provisional: bool) -> dict:
    """Before the human check, small types are added together.

    A type with one claim would tell the reviewer which of the labels the tool disagrees with.
    """
    small = [t for t in types.values() if t["claims"] < SMALL_TYPE]
    if not provisional or not small:
        return types
    kept = {name: t for name, t in types.items() if t["claims"] >= SMALL_TYPE}
    claims, correct = (sum(t[k] for t in small) for k in ("claims", "correct"))
    kept["all other types together"] = {
        "claims": claims,
        "correct": correct,
        "accuracy": correct / claims,
    }
    return kept


def summary(results: dict) -> dict:
    """The figures the report and the website share."""
    source = results["provenance"]
    if source.get("label_status") not in (*SCORABLE, PROVISIONAL_STATUS):
        raise ReportError("these results were not scored against reviewed or sample-checked labels")
    if "A" not in results["conditions"]:
        raise ReportError("the results have no checker run to report")
    review = source.get("review", {})
    rows = []
    for name, title in CONDITION_NAMES.items():
        condition = results["conditions"].get(name)
        if condition:
            cells = {}
            for group in GROUP_NAMES:
                s = condition["summary"].get(group)
                if s:
                    right = round(s["mean_accuracy"] * s["claims"], 1)
                    cells[group] = {
                        "claims": s["claims"],
                        "correct": int(right) if right == int(right) else right,
                        "accuracy": s["mean_accuracy"],
                        "interval": s["interval"],
                    }
            rows.append({"id": name, "name": title, "groups": cells})
    checked = results["conditions"]["A"]["runs"][0]
    wrong = checked["groups"]["all"]["per_verdict"]["CONTRADICTED"]
    return {
        "status": "ready",
        "run": source.get("started", ""),
        "benchmark": source.get("benchmark_version", ""),
        "label_status": source["label_status"],
        "human_labels": review.get("human_labels", 0),
        "script_labels": review.get(
            "labels_accepted_after_blind_check", review.get("script_labels", 0)
        ),
        "ai_opinion": review.get("ai_opinion"),
        "reviewer_saw_tool_answers": review.get(
            "reviewer_had_seen_checker_results", "not recorded"
        ),
        "sample_differences": review.get("blind_check_differences", 0),
        "excluded": review.get("excluded_claims", 0),
        "conditions": rows,
        "contradicted": wrong,
        "llm_comparison": {
            name: results.get("comparisons", {}).get(f"A minus {name}", {}).get("all")
            for name in ("C", "D")
            if name in results["conditions"]
        },
        "per_claim_type": _claim_types(
            checked["per_claim_type"], source["label_status"] == PROVISIONAL_STATUS
        ),
    }


def warning(s: dict) -> str:
    """Shown before the first number whenever no person has checked the labels."""
    if s["label_status"] != PROVISIONAL_STATUS:
        return ""
    return (
        "Provisional: no person has checked these labels. A script made them, so the figures "
        "show how often the tool agrees with that script. They are not a measured accuracy."
    )


def limits(s: dict) -> list[str]:
    out = []
    if s["label_status"] == PROVISIONAL_STATUS:
        out.append(
            "A person still has to check a random 40 of these labels. The result after that check "
            "replaces this one."
        )
    if s["label_status"] == PROVISIONAL_STATUS and s["ai_opinion"]:
        ai = s["ai_opinion"]
        out.append(
            f"An AI coding tool ({ai['tool']}) also judged these claims. It agreed with the script's "
            f"label on {_percent(ai['agreement'])} of {ai['claims']}. It could read this repository, "
            "so it may have seen the labels. This is a second machine opinion, not a review."
        )
    seen = s["reviewer_saw_tool_answers"]
    blind = (
        "without seeing the tool's answers"
        if seen == "no"
        else f"and said they had already seen the tool's answers: {seen}"
    )
    if s["label_status"] == SAMPLE_STATUS:
        out.append(
            f"A person judged {s['human_labels']} of the {s['human_labels'] + s['script_labels']} "
            f"labels, chosen at random, {blind}. "
            f"{s['sample_differences']} of them differed from the script's label. The other "
            f"{s['script_labels']} labels were made by a script."
        )
    if s["excluded"]:
        out.append(
            f"{s['excluded']} of the benchmark's claims are left out. They were flagged as unclear "
            "or had a known problem, and no person has settled them. The scored claims are the "
            "easier ones, so the score may be higher than on the full set."
        )
    scores = {c["id"]: c["groups"].get("column") for c in s["conditions"]}
    tool, always = scores.get("A"), scores.get("E_always_confirmed")
    if tool and always and always["accuracy"] >= tool["accuracy"]:
        out.append(
            f"{tool['claims']} of the scored claims are about columns. Always answering Confirmed "
            "does at least as well as the tool on those, so they say little about its skill."
        )
    out.append(
        "The checkers were built using these same datasets. The score does not show how the tool "
        "does on new ones."
    )
    if not any(c["id"] in "CD" for c in s["conditions"]):
        out.append("The comparison with asking an LLM directly has not been run.")
    return out


def comparison(s: dict) -> list[str]:
    """One sentence for each way of asking the LLM directly, claiming a win only when it is clear."""
    out = []
    for name, d in s["llm_comparison"].items():
        if not d:
            continue
        points = 100 * d["difference"]
        text = f"Against the {CONDITION_NAMES[name]}, DataCard Auditor scored {abs(points):.1f} points {'higher' if points >= 0 else 'lower'}"
        if d["interval"]:
            low, high = (100 * x for x in d["interval"])
            text += f" (95% interval for the difference: {low:+.1f} to {high:+.1f})"
            if not d["excludes_zero"]:
                text += ". The interval includes zero, so this does not show that either is better"
        out.append(text + ".")
    return out


def render(s: dict, heading: str = "#") -> str:
    groups = [g for g in GROUP_NAMES if any(g in c["groups"] for c in s["conditions"])]
    sizes = {
        g: next(c["groups"][g]["claims"] for c in s["conditions"] if g in c["groups"])
        for g in groups
    }
    lines = [
        "| | " + " | ".join(f"{GROUP_NAMES[g]} ({sizes[g]})" for g in groups) + " |",
        "|---|" + "---:|" * len(groups),
    ]
    for c in s["conditions"]:
        cells = [_percent(c["groups"][g]["accuracy"]) if g in c["groups"] else "" for g in groups]
        lines.append(f"| {c['name']} | " + " | ".join(cells) + " |")
    tool = s["conditions"][0]["groups"]["all"]
    provisional = warning(s)
    did = "agreed with the script" if provisional else "gave the expected verdict"
    text = f"DataCard Auditor {did} on **{tool['correct']} of {tool['claims']} claims ({_percent(tool['accuracy'])})**."
    if tool["interval"]:
        low, high = tool["interval"]
        text += f" The 95% interval, which allows for claims coming from the same dataset, is {_percent(low)} to {_percent(high)}."
    k = s["contradicted"]
    found = round((k["recall"] or 0) * k["labelled"])
    wrong = (
        f"Of the {k['labelled']} claims labelled as contradicted, it found {found}. "
        f"It called {k['predicted']} claims contradicted, and {round((k['precision'] or 0) * k['predicted'])} of those calls match the label."
    )
    types = ["| Claim type | Correct |", "|---|---:|"]
    types += [
        f"| {name} | {t['correct']} of {t['claims']} |" for name, t in s["per_claim_type"].items()
    ]
    return "\n".join(
        [
            *([f"> **{provisional}**", ""] if provisional else []),
            text,
            "",
            *lines,
            "",
            wrong,
            "",
            *(line for text in comparison(s) for line in (text, "")),
            f"{heading}# What this does and does not show",
            "",
            *(f"- {x}" for x in limits(s)),
            "",
            f"{heading}# By claim type",
            "",
            *types,
        ]
    )


def update_readme(text: str, s: dict) -> str:
    if text.count(START) != 1 or text.count(END) != 1:
        raise ReportError("the README has no results section to fill")
    before, rest = text.split(START)
    after = rest.split(END)[1]
    return f"{before}{START}\n{render(s, '##')}\n{END}{after}"


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(prog="python -m datacard_auditor.verdict_eval.report")
    parser.add_argument("results", type=Path)
    args = parser.parse_args(argv)
    try:
        s = summary(json.loads(args.results.read_text(encoding="utf-8")))
        readme = root / "README.md"
        new_readme = update_readme(readme.read_text(encoding="utf-8"), s)
    except ReportError as exc:
        print(f"error: {exc}")
        return 2
    title = "Provisional evaluation results" if warning(s) else "Evaluation results"
    page = (
        f"# {title}\n\n"
        + render(s)
        + f"\n\nRun started {s['run']} on benchmark `{s['benchmark']}`.\n"
    )
    (root / "docs/evaluation-results.md").write_text(page, encoding="utf-8", newline="\n")
    data = {**s, "warning": warning(s), "comparison": comparison(s), "limits": limits(s)}
    (root / "frontend/data/evaluation.json").write_text(
        json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    readme.write_text(new_readme, encoding="utf-8", newline="\n")
    print("Updated docs/evaluation-results.md, README.md and frontend/data/evaluation.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
