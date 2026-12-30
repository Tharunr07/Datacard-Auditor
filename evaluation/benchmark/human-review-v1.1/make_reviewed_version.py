"""Turn a finished review into a new benchmark version.

    python evaluation/benchmark/human-review-v1.1/make_reviewed_version.py decisions/decisions-name.csv

Writes evaluation/benchmark/v1.2-reviewed/. It changes nothing else and never overwrites. It stops,
and says why, unless every claim, correction and blind-check item has a person's decision. Labels
the person did not judge are kept only if the blind check allows it, and are marked as such.

With --short only the blind check of 40 is needed. The new version, v1.2-short, then holds the 134
claims that check speaks for. The 124 flagged or problem claims are left out and listed in
excluded.csv, and no correction is applied.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from check_decisions import agreement, check, read_csv  # noqa: E402

ROOT = HERE.parents[2]
BENCH = HERE.parent / "v1.1-corrected"
NEW_VALUE = re.compile(r"^\s*new value:\s*(.*?)\s*$", re.IGNORECASE | re.MULTILINE)
#: What each scope choice on the review page means. Anything starting "whole dataset" is the whole table.
CHOICES = {"both splits": "", "train": "split:train", "test": "split:test"}


class NotReadyError(ValueError):
    """The review cannot become a benchmark version yet. Each line says what is missing."""


def resolve_scope(choice: str, rule: str, described: str) -> str:
    """The scope a claim was judged against: the choice made on it, or else the general rule."""
    if choice.startswith("whole dataset"):
        return ""
    if choice in CHOICES:
        return CHOICES[choice]
    return described if choice or rule == "claim" else ""


def provisional(items, claims, labels, scopes, ai_opinion=None) -> dict:
    """The same 134 claims with the script's labels only. No person has checked any of them."""
    keep = {i["claim_id"] for i in items if i["kind"] in ("sample", "rest")}
    built = {
        "claims": [r for k, r in claims.items() if k in keep],
        "verdicts": [
            {"claim_id": k, "dataset": claims[k]["dataset"], "expected_verdict": labels[k]["expected_verdict"], "label_source": "script, not checked"}
            for k in claims
            if k in keep
        ],
        "scopes": [{"claim_id": k, "scope": scopes[k]} for k in claims if k in keep and scopes.get(k)],
        "corrections": [],
        "excluded": excluded_claims(items),
        "summary": {"human_labels": 0, "script_labels": len(keep), "scope_rule": "claim"},
    }
    built["summary"]["excluded_claims"] = len(built["excluded"])
    if ai_opinion:
        # Totals only: which claims differ would spoil the blind check still to come.
        script = [{"item_id": k, "decision": labels[k]["expected_verdict"]} for k in keep]
        both = agreement(script, [r for r in ai_opinion if r["item_id"] in keep])
        built["summary"]["ai_opinion"] = {
            "tool": ai_opinion[0]["reviewer"],
            "claims": both["claims"],
            "agreement": both["agreement"],
            "kappa": both["kappa"],
        }
    return built


def excluded_claims(items) -> list[dict]:
    why = {"flagged": "flagged for review and not reviewed", "extra": "scope or script problem, not reviewed"}
    rows = [
        {"claim_id": i["claim_id"], "dataset": i["dataset"], "claim_type": i["claim_type"], "reason": why[i["kind"]]}
        for i in items
        if i["kind"] in why
    ]
    return sorted(rows, key=lambda r: r["claim_id"])


def shorten(decisions, items, claims, labels, scopes) -> dict:
    """Cut the inputs down to the 134 claims the blind check covers, with the rest as excluded."""
    keep = {i["claim_id"] for i in items if i["kind"] in ("sample", "rest")}
    built = build(
        [r for r in decisions if r["kind"] in ("sample", "rest")],
        [i for i in items if i["kind"] in ("sample", "rest")],
        {k: v for k, v in claims.items() if k in keep},
        {k: v for k, v in labels.items() if k in keep},
        {k: v for k, v in scopes.items() if k in keep},
    )
    built["excluded"] = excluded_claims(items)
    built["summary"]["excluded_claims"] = len(built["excluded"])
    built["summary"]["corrections_not_reviewed"] = sum(i["kind"] == "correction" for i in items)
    return built


def build(decisions, items, claims, labels, scopes) -> dict:
    """Work out the new claims, labels and scopes. Raises NotReadyError with every problem found."""
    if not decisions:
        raise NotReadyError("the file holds no decisions for this route")
    result = check(decisions, items, {k: r["expected_verdict"] for k, r in labels.items()})
    problems = list(result["problems"])
    names = {"flagged": "flagged claims", "extra": "scope or script problems", "correction": "correction candidates", "sample": "blind check"}
    for kind, name in names.items():
        done, total = result["progress"].get(kind, (0, 0))
        if done < total:
            problems.append(f"{name}: {total - done} of {total} still to decide")
    blind = result["blind_check"]
    rest_done, rest_total = result["progress"].get("rest", (0, 0))
    if blind and blind["review_all_remaining"] and rest_done < rest_total:
        problems.append(f"the blind check found {len(blind['different'])} different labels, so the other {rest_total} need a decision too")
    for field, name in (("scope_rule", "scope rule"), ("seen_checker_output", "answer about checker results"), ("reviewer", "reviewer")):
        values = {r[field] for r in decisions}
        if len(values) != 1 or "" in values:
            problems.append(f"the file needs exactly one {name}, found {sorted(values)}")

    kinds = {i["item_id"]: i for i in items}
    new_claims = {k: dict(r) for k, r in claims.items()}
    applied = []
    for r in decisions:
        item = kinds.get(r["item_id"])
        if not item or item["kind"] != "correction":
            continue
        if r["decision"] == "UNSURE":
            problems.append(f"{r['item_id']}: still marked Unsure")
        elif r["decision"] == "APPLY":
            value = NEW_VALUE.search(r["notes"])
            if not value or not value[1]:
                problems.append(f"{r['item_id']}: Apply needs a note line such as 'New value: string'")
                continue
            claim = item["claim_id"]
            applied.append({"correction_id": r["item_id"], "claim_id": claim, "field": "expected_value", "original_value": claims[claim]["expected_value"], "corrected_value": value[1], "reviewer": r["reviewer"]})
            new_claims[claim]["expected_value"] = value[1]
    if problems:
        raise NotReadyError("\n".join(problems))

    judged = {r["item_id"]: r for r in decisions if kinds[r["item_id"]]["kind"] != "correction"}
    rule = decisions[0]["scope_rule"]
    verdicts, out_scopes = [], []
    for claim in claims:
        r = judged.get(claim)
        old = labels[claim]["expected_verdict"]
        verdicts.append({
            "claim_id": claim,
            "dataset": claims[claim]["dataset"],
            "expected_verdict": r["decision"] if r else old,
            "label_source": "human" if r else "script, accepted after the blind check",
            "previous_verdict": old,
            "reviewer": r["reviewer"] if r else "",
            "decided_at": r["decided_at"] if r else "",
            "note": r["notes"] if r else "",
        })
        scope = resolve_scope(r["scope_used"] if r else "", rule, scopes.get(claim, ""))
        if scope:
            out_scopes.append({"claim_id": claim, "scope": scope})
    return {
        "claims": list(new_claims.values()),
        "verdicts": verdicts,
        "scopes": out_scopes,
        "corrections": applied,
        "summary": {
            "human_labels": len(judged),
            "labels_accepted_after_blind_check": len(claims) - len(judged),
            "labels_changed": sum(v["expected_verdict"] != v["previous_verdict"] for v in verdicts),
            "blind_check_differences": len(blind["different"]),
            "scope_rule": rule,
            "reviewer": decisions[0]["reviewer"],
            "reviewer_had_seen_checker_results": decisions[0]["seen_checker_output"],
        },
    }


def write(
    built: dict, decisions_file: Path | None, out: Path, root: Path = ROOT, status: str = "human-reviewed"
) -> Path:
    out.mkdir(parents=True, exist_ok=False)

    def save(name, rows, fields=None):
        with (out / name).open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields or list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    save("claims.csv", built["claims"])
    save("expected-verdicts.csv", built["verdicts"])
    save("claim-scopes.csv", built["scopes"], ["claim_id", "scope"])
    save("corrections.csv", built["corrections"], ["correction_id", "claim_id", "field", "original_value", "corrected_value", "reviewer"])
    if built.get("excluded"):
        save("excluded.csv", built["excluded"])
    if decisions_file:
        (out / "decisions.csv").write_bytes(decisions_file.read_bytes())

    def entry(name):
        path = out / name
        where = path.relative_to(root).as_posix() if path.is_relative_to(root) else path.as_posix()
        return {"path": where, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    manifest = {
        "benchmark_version": out.name,
        "based_on": "v1.1-corrected",
        "label_status": status,
        "review": built["summary"],
        "second_review": "not recorded",
        "files": {
            "claims_corrected": entry("claims.csv"),
            "expected_verdicts": entry("expected-verdicts.csv"),
            "claim_scopes": entry("claim-scopes.csv"),
            "corrections": entry("corrections.csv"),
        },
    }
    if decisions_file:
        manifest["files"]["decisions"] = entry("decisions.csv")
    if built.get("excluded"):
        manifest["files"]["excluded"] = entry("excluded.csv")
    path = out / "manifest.json"
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("decisions", type=Path, nargs="?")
    parser.add_argument("--provisional", action="store_true", help="the 134 claims with the script's labels, checked by no one")
    parser.add_argument("--ai-opinion", type=Path, help="with --provisional: an AI tool's decisions, for an agreement total")
    parser.add_argument("--short", action="store_true", help="only the blind check of 40 was done")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if bool(args.decisions) == args.provisional:
        parser.error("give a decisions file, or --provisional without one")
    name = "v1.2-provisional" if args.provisional else "v1.2-short" if args.short else "v1.2-reviewed"
    out = args.out or HERE.parent / name
    items = json.loads((HERE / "review-items.json").read_text(encoding="utf-8"))
    claims = {r["claim_id"]: r for r in read_csv(BENCH / "claims.corrected.csv")}
    labels = {r["claim_id"]: r for r in read_csv(BENCH / "expected-verdicts.annotation.csv")}
    scopes = {r["claim_id"]: r["scope"] for r in read_csv(HERE / "claim-scopes.csv")}
    try:
        if args.provisional:
            opinion = read_csv(args.ai_opinion) if args.ai_opinion else None
            manifest = write(provisional(items, claims, labels, scopes, opinion), None, out.resolve(), status="provisional")
            print(f"Saved {manifest}\n134 script labels. No person has checked them.")
            return 0
        make = shorten if args.short else build
        built = make(read_csv(args.decisions), items, claims, labels, scopes)
        # Only a sample was checked by a person on the short route, so the status says so.
        status = "sample-checked" if args.short else "human-reviewed"
        manifest = write(built, args.decisions, out.resolve(), status=status)
    except NotReadyError as exc:
        print("Not ready:\n" + "\n".join(f"- {line}" for line in str(exc).splitlines()))
        return 1
    except FileExistsError:
        print(f"{out} already exists; choose another folder with --out")
        return 2
    s = built["summary"]
    print(f"Saved {manifest}")
    print(f"{s['human_labels']} labels from {s['reviewer']}, {s['labels_accepted_after_blind_check']} accepted after the blind check, {s['labels_changed']} changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
