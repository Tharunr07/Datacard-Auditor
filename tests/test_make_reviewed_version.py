"""Creating a benchmark version from a review. Decisions here are made up and stay in tmp_path."""

from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from datacard_auditor.schema.claim import load_claims
from datacard_auditor.verdict_eval.scoring import ProvisionalLabelsError, load_labels, score
from datacard_auditor.verdict_eval.tables import load_scopes

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "evaluation/benchmark/human-review-v1.1"
BENCH = ROOT / "evaluation/benchmark/v1.1-corrected"


@pytest.fixture(scope="module")
def tool():
    sys.path.insert(0, str(PACK))
    try:
        spec = importlib.util.spec_from_file_location(
            "make_reviewed", PACK / "make_reviewed_version.py"
        )
        assert spec
        assert spec.loader
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.path.remove(str(PACK))
        sys.modules.pop("check_decisions", None)


@pytest.fixture
def inputs(tool) -> dict:
    items = json.loads((PACK / "review-items.json").read_text(encoding="utf-8"))
    labels = {r["claim_id"]: r for r in tool.read_csv(BENCH / "expected-verdicts.annotation.csv")}
    rows = []
    for item in items:
        if item["kind"] == "rest":
            continue
        correction = item["kind"] == "correction"
        old = "" if correction else labels[item["claim_id"]]["expected_verdict"]
        rows.append(
            {
                "item_id": item["item_id"],
                "kind": item["kind"],
                "claim_id": item["claim_id"],
                "decision": "KEEP_ORIGINAL" if correction else old,
                "scope_used": "",
                "notes": "",
                "reviewer": "Made Up",
                "decided_at": "2026-01-01T00:00:00Z",
                "scope_rule": "claim",
                "seen_checker_output": "no",
            }
        )
    return {
        "decisions": rows,
        "items": items,
        "claims": {r["claim_id"]: r for r in tool.read_csv(BENCH / "claims.corrected.csv")},
        "labels": labels,
        "scopes": {r["claim_id"]: r["scope"] for r in tool.read_csv(PACK / "claim-scopes.csv")},
    }


def row(inputs: dict, item_id: str) -> dict[str, str]:
    return next(r for r in inputs["decisions"] if r["item_id"] == item_id)


def test_finished_review_becomes_a_version_the_evaluation_accepts(
    tool, inputs: dict, tmp_path: Path
) -> None:
    row(inputs, "CLM-0005")["decision"] = "CONFIRMED"
    row(inputs, "CAND-0002").update(decision="APPLY", notes="A type is clearer\nNew value: float")
    source = tmp_path / "decisions.csv"
    with source.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(inputs["decisions"][0]))
        writer.writeheader()
        writer.writerows(inputs["decisions"])
    manifest = tool.write(tool.build(**inputs), source, tmp_path / "v-test")

    labels = {x.claim_id: x for x in load_labels(manifest)}
    assert len(labels) == 258
    assert labels["CLM-0005"].verdict == "CONFIRMED"
    record = json.loads(manifest.read_text(encoding="utf-8"))
    assert record["review"]["human_labels"] == 164
    assert record["review"]["labels_accepted_after_blind_check"] == 94
    assert record["review"]["labels_changed"] == 1
    assert record["second_review"] == "not recorded"
    claims = {c.claim_id: c for c in load_claims(record["files"]["claims_corrected"]["path"])}
    assert claims["CLM-0170"].expected_value == "float"
    assert load_scopes(record["files"]["claim_scopes"]["path"]) == inputs["scopes"]
    verdicts = {r["claim_id"]: r for r in tool.read_csv(manifest.parent / "expected-verdicts.csv")}
    assert verdicts["CLM-0005"]["label_source"] == "human"
    assert "blind check" in verdicts["CLM-0004"]["label_source"]
    with pytest.raises(FileExistsError):
        tool.write(tool.build(**inputs), source, tmp_path / "v-test")


def test_unfinished_review_is_refused_with_every_reason(tool, inputs: dict) -> None:
    inputs["decisions"] = [r for r in inputs["decisions"] if r["item_id"] != "CLM-0005"]
    row(inputs, "CAND-0001")["decision"] = "UNSURE"
    row(inputs, "CAND-0002")["decision"] = "APPLY"
    with pytest.raises(tool.NotReadyError) as error:
        tool.build(**inputs)
    text = str(error.value)
    assert "flagged claims: 1 of 86" in text
    assert "CAND-0001: still marked Unsure" in text
    assert "CAND-0002: Apply needs" in text


def test_failed_blind_check_requires_the_remaining_labels(tool, inputs: dict) -> None:
    sample = [i["item_id"] for i in inputs["items"] if i["kind"] == "sample"][:2]
    for item_id in sample:
        r = row(inputs, item_id)
        r["decision"] = "AMBIGUOUS" if r["decision"] != "AMBIGUOUS" else "CONFIRMED"
    with pytest.raises(tool.NotReadyError, match="other 94 need a decision"):
        tool.build(**inputs)
    template = row(inputs, "CLM-0005")
    for item in inputs["items"]:
        if item["kind"] == "rest":
            old = inputs["labels"][item["claim_id"]]["expected_verdict"]
            entry = {"item_id": item["item_id"], "claim_id": item["claim_id"], "decision": old}
            inputs["decisions"].append({**template, "kind": "rest", **entry})
    assert tool.build(**inputs)["summary"]["human_labels"] == 258


def test_missing_scope_rule_is_refused(tool, inputs: dict) -> None:
    for r in inputs["decisions"]:
        r["scope_rule"] = ""
    with pytest.raises(tool.NotReadyError, match="scope rule"):
        tool.build(**inputs)


@pytest.mark.parametrize(
    ("choice", "rule", "expected"),
    [
        ("", "claim", "split:red"),
        ("", "whole", ""),
        ("named split", "whole", "split:red"),
        ("whole dataset", "claim", ""),
        ("whole dataset (both files)", "claim", ""),
        ("train", "claim", "split:train"),
        ("both splits", "claim", ""),
    ],
)
def test_scope_choices(tool, choice: str, rule: str, expected: str) -> None:
    assert tool.resolve_scope(choice, rule, "split:red") == expected


def test_every_scope_option_on_the_page_is_understood(tool, inputs: dict) -> None:
    for item in inputs["items"]:
        for option in item["scopes"]:
            described = inputs["scopes"].get(item["claim_id"], "")
            known = option in tool.CHOICES or option.startswith("whole dataset")
            assert known or described, (item["item_id"], option)


def test_short_route_keeps_134_claims_and_lists_the_rest(
    tool, inputs: dict, tmp_path: Path
) -> None:
    inputs["decisions"] = [r for r in inputs["decisions"] if r["kind"] == "sample"]
    source = tmp_path / "d.csv"
    source.write_text("made up\n", encoding="utf-8")
    with pytest.raises(tool.NotReadyError):
        tool.build(**inputs)
    built = tool.shorten(**inputs)
    manifest = tool.write(built, source, tmp_path / "short", status="sample-checked")
    record = json.loads(manifest.read_text(encoding="utf-8"))
    assert record["label_status"] == "sample-checked"
    assert record["review"]["human_labels"] == 40
    assert record["review"]["labels_accepted_after_blind_check"] == 94
    assert record["review"]["excluded_claims"] == 124
    assert len(tool.read_csv(manifest.parent / "excluded.csv")) == 124
    labels = load_labels(manifest)
    claims = load_claims(record["files"]["claims_corrected"]["path"])
    assert [c.claim_id for c in claims] == [x.claim_id for x in labels]
    # Counts only: nothing here runs a checker or compares one with these labels.
    groups = score(labels, {x.claim_id: None for x in labels})["groups"]
    sizes = {name: groups[name]["claims"] for name in groups}
    assert sizes["all"] == 134
    assert sizes["column"] == 108
    assert sizes["other_checkable"] == 10
    assert sizes["human_checked"] == 40


def test_short_route_stops_when_the_blind_check_fails(tool, inputs: dict) -> None:
    inputs["decisions"] = [r for r in inputs["decisions"] if r["kind"] == "sample"]
    for r in inputs["decisions"][:2]:
        r["decision"] = "AMBIGUOUS" if r["decision"] != "AMBIGUOUS" else "CONFIRMED"
    with pytest.raises(tool.NotReadyError, match="other 94 need a decision"):
        tool.shorten(**inputs)
    inputs["decisions"] = []
    with pytest.raises(tool.NotReadyError):
        tool.shorten(**inputs)


def test_provisional_version_is_marked_and_needs_explicit_permission(
    tool, inputs: dict, tmp_path: Path
) -> None:
    opinion = [r for r in inputs["decisions"] if r["kind"] == "sample"]
    built = tool.provisional(
        inputs["items"], inputs["claims"], inputs["labels"], inputs["scopes"], opinion
    )
    manifest = tool.write(built, None, tmp_path / "p", status="provisional")
    with pytest.raises(ProvisionalLabelsError):
        load_labels(manifest)
    labels = load_labels(manifest, allow_provisional=True)
    assert len(labels) == 134
    assert not any(x.source == "human" for x in labels)
    review = json.loads(manifest.read_text(encoding="utf-8"))["review"]
    assert review["human_labels"] == 0
    assert review["ai_opinion"] == {
        "tool": "Made Up",
        "claims": 40,
        "agreement": 1.0,
        "kappa": pytest.approx(1.0),
    }
    # The unreviewed original stays refused even with permission for provisional versions.
    with pytest.raises(ProvisionalLabelsError):
        load_labels(BENCH / "manifest.json", allow_provisional=True)
