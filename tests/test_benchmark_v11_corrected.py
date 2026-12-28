from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIG = ROOT / "pilot/annotations/claims.csv"
CORRECTED = ROOT / "evaluation/benchmark/v1.1-corrected/claims.corrected.csv"
CORRECTIONS = ROOT / "evaluation/benchmark/v1.1-corrected/corrections.csv"
ANNOT = ROOT / "evaluation/benchmark/v1.1-corrected/expected-verdicts.annotation.csv"
REVIEW = ROOT / "evaluation/benchmark/v1.1-corrected/review-queue.csv"
MANIFEST = ROOT / "evaluation/benchmark/v1.1-corrected/manifest.json"
SCRIPT = ROOT / "evaluation/benchmark/v1.1-corrected/build_expected_verdicts.py"

# Recorded in docs/gold-register-finalisation-log.md
RECORDED_HASHES = {
    "pilot/annotations/claims.csv": "0c9a6454cf6b0a85c9fe2a591ff05ba049e6cc63f74a467c6cd04eed65f79b44",
    "pilot/annotations/claims.split-manifest.csv": "5e7af859cff3280ffad2dc916da55cba09da40dd0af498e219f057e9970b610b",
    "pilot/datasets/registry.csv": "df1581fb651b31635b99bc3b75f7aed8a0cfa14295f4e92af3189e25553d48f0",
    "evaluation/llm/extraction-results.json": "e74543eb732504f3a01b11c3bfd9005b6de78940cc94778d1d96ec27bab82ada",
    "evaluation/llm/extraction-results.csv": "eaa9bc9889f5f3f4b44c0b50ce70cb2d093fac32ff9c6470db197c4bfbeacee0",
}

ALLOWED_VERDICTS = {"CONFIRMED", "CONTRADICTED", "AMBIGUOUS", "CANNOT_VERIFY"}


def matches_recorded(path: Path, expected: str) -> bool:
    """True when a file has the recorded content, whatever line endings git checked out.

    The recorded hashes cover files with CRLF line ends, while git stores and checks out LF. A
    CSV can also hold LF inside a quoted cell, which must stay LF, so it is rewritten through
    the csv module. Any changed value still changes the hash.
    """
    raw = path.read_bytes()
    crlf = raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    candidates = [raw, crlf]
    if path.suffix == ".csv":
        out = io.StringIO(newline="")
        with path.open(encoding="utf-8", newline="") as f:
            csv.writer(out, lineterminator="\r\n").writerows(csv.reader(f))
        candidates.append(out.getvalue().encode("utf-8"))
    return any(hashlib.sha256(c).hexdigest() == expected for c in candidates)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_original_frozen_hashes_match_recorded_values() -> None:
    for rel, expected in RECORDED_HASHES.items():
        # evaluation/llm/ is gitignored, so those artifacts are absent from a fresh clone.
        if rel.startswith("evaluation/llm/") and not (ROOT / rel).exists():
            continue
        assert matches_recorded(ROOT / rel, expected)


def test_original_register_not_modified() -> None:
    # also ensure corrected is a separate file
    assert ORIG.exists()
    assert CORRECTED.exists()
    assert ORIG.resolve() != CORRECTED.resolve()


def test_corrected_register_preserves_claim_ids_and_count() -> None:
    orig = read_csv(ORIG)
    corrected = read_csv(CORRECTED)
    assert len(corrected) == len(orig)
    assert [r["claim_id"] for r in corrected] == [r["claim_id"] for r in orig]
    assert [r["dataset"] for r in corrected] == [r["dataset"] for r in orig]


def test_corrections_are_traceable_and_applied() -> None:
    orig = {r["claim_id"]: r for r in read_csv(ORIG)}
    corrected = {r["claim_id"]: r for r in read_csv(CORRECTED)}
    corrections = read_csv(CORRECTIONS)
    assert corrections
    seen = set()
    for c in corrections:
        assert c["correction_id"] not in seen
        seen.add(c["correction_id"])
        assert c["claim_id"] in orig
        assert c["field"] in orig[c["claim_id"]]
        # original value must match frozen register
        assert c["original_value"] == orig[c["claim_id"]][c["field"]]
        assert c["reason"].strip()
        assert c["evidence"].strip()
        assert c["correction_date"].strip()
        assert c["status"] in {"accepted", "reviewed_not_applied"}
        if c["status"] == "accepted":
            assert corrected[c["claim_id"]][c["field"]] == c["corrected_value"]
            assert corrected[c["claim_id"]][c["field"]] != c["original_value"]
        else:
            # not applied: corrected keeps original
            assert corrected[c["claim_id"]][c["field"]] == orig[c["claim_id"]][c["field"]]

    accepted = [c for c in corrections if c["status"] == "accepted"]
    assert len(accepted) == 2
    assert {c["claim_id"] for c in accepted} == {"CLM-0023", "CLM-0024"}


def test_only_accepted_corrections_change_the_register() -> None:
    orig = read_csv(ORIG)
    corrected = read_csv(CORRECTED)
    corrections = read_csv(CORRECTIONS)
    accepted = {(c["claim_id"], c["field"]) for c in corrections if c["status"] == "accepted"}
    for o, c in zip(orig, corrected, strict=True):
        assert o.keys() == c.keys()
        for field in o:
            if (o["claim_id"], field) in accepted:
                continue
            assert o[field] == c[field], (o["claim_id"], field)


def test_expected_verdict_annotations_cover_all_claims() -> None:
    corrected = read_csv(CORRECTED)
    ann = read_csv(ANNOT)
    assert len(ann) == len(corrected)
    assert [r["claim_id"] for r in ann] == [r["claim_id"] for r in corrected]
    ids = [r["claim_id"] for r in ann]
    assert len(ids) == len(set(ids))
    for row in ann:
        assert row["expected_verdict"] in ALLOWED_VERDICTS
        assert row["review_required"] in {"yes", "no"}
        assert row["rationale"].strip()
        assert row["evidence_ref"].strip()
        assert row["source_of_truth"].strip()
        assert row["dataset"].strip()
        assert row["claim_type"].strip()
        assert row["annotation_date"].strip()
        assert row["annotator"].strip()


def test_review_queue_matches_review_required_annotations() -> None:
    ann = read_csv(ANNOT)
    review = read_csv(REVIEW)
    flagged = [r["claim_id"] for r in ann if r["review_required"] == "yes"]
    assert [r["claim_id"] for r in review] == flagged
    for row in review:
        assert row["second_review_status"] == "pending"
        assert "second_reviewer" in row


def test_manifest_hashes_match_files() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for key, entry in manifest["files"].items():
        path = ROOT / entry["path"]
        assert path.exists(), key
        assert matches_recorded(path, entry["sha256"]), key
    based = manifest["based_on"]
    assert matches_recorded(ROOT / based["claims_csv"], based["claims_csv_sha256"])
    assert matches_recorded(ROOT / based["split_manifest"], based["split_manifest_sha256"])
    assert matches_recorded(ROOT / based["registry_csv"], based["registry_csv_sha256"])


def test_annotation_script_does_not_use_checker_outputs() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    lower = text.lower()
    # Must not import or execute project checker code.
    assert "from datacard_auditor.checkers" not in lower
    assert "import datacard_auditor.checkers" not in lower
    assert "checkers.table_io" not in lower
    assert "checkers.registry" not in lower
    # Must not read checker output artifacts.
    assert "pilot/checks" not in lower
    assert "checker-run" not in lower
    assert "evaluation/oracle/results" not in lower
    assert "verdicts_by_claim" not in lower
    # No checker-like verdict function names from the project.
    assert "to_verdict(" not in text
    assert "run_audit(" not in text


def test_dataset_split_source_of_truth_is_recorded() -> None:
    ann = read_csv(ANNOT)
    for row in ann:
        assert "pilot/datasets/raw/" in row["source_of_truth"]
        assert "config=default" in row["source_of_truth"]
        assert "no claim-level split/config specified" in row["source_of_truth"]
