"""Structural checks on the Phase 1 annotation artifacts.

These guard the pilot data itself: every registry dataset must have a card and an annotation
file, and every recorded claim must carry the fields an auditor needs to re-derive it.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pytest

from datacard_auditor.download.registry import load_registry
from datacard_auditor.llm.evaluate_runner import read_documentation
from datacard_auditor.llm.validate import require_verbatim_quote
from datacard_auditor.schema.taxonomy import ALL_TYPES, migrate_legacy_type

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CARDS = PROJECT_ROOT / "pilot" / "cards"
ANNOTATIONS = PROJECT_ROOT / "pilot" / "annotations"
CLAIMS_CSV = ANNOTATIONS / "claims.csv"
SPLIT_MANIFEST = ANNOTATIONS / "claims.split-manifest.csv"


def _csv_rows(path: Path) -> list[dict]:
    """Read a decision CSV, closing the handle so no ResourceWarning is raised."""
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


MVP_CLAIM_TYPES = frozenset(
    {
        "row count",
        "column presence/types",
        "missing values",
        "date range",
        "class/group balance",
        "duplicates",
        "value range",
    }
)
NON_MVP = "non-mvp (outside MVP taxonomy)"
TESTABILITY = frozenset({"testable", "ambiguous", "cannot-verify"})


@pytest.fixture(scope="module")
def registry() -> list:
    return load_registry(PROJECT_ROOT / "pilot" / "datasets" / "registry.csv")


@pytest.fixture(scope="module")
def claims() -> list[dict]:
    with CLAIMS_CSV.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_there_is_a_card_per_registry_dataset(registry: list) -> None:
    missing = [
        record.dataset_name for record in registry if not (CARDS / f"{record.slug}.md").is_file()
    ]
    assert missing == [], f"datasets without a transcribed card: {missing}"


def test_there_is_an_annotation_file_per_registry_dataset(registry: list) -> None:
    missing = [
        record.dataset_name
        for record in registry
        if not (ANNOTATIONS / f"{record.slug}.md").is_file()
    ]
    assert missing == [], f"datasets without an annotation file: {missing}"


def test_every_card_pins_the_registry_revision(registry: list) -> None:
    for record in registry:
        card = (CARDS / f"{record.slug}.md").read_text(encoding="utf-8")
        assert record.dataset_revision in card, f"{record.dataset_name} card lacks its revision"
        assert record.documentation_revision in card


def test_claim_ids_are_unique_and_existing_ids_are_not_renumbered(
    claims: list[dict],
) -> None:
    """Protocol 1.1 6.5: ids are never reassigned or reused.

    Phase 1 asserted a contiguous ``CLM-0001..CLM-000N`` block. Protocol 1.1 breaks that
    deliberately and correctly: ``CLM-0103`` was removed by an approved decision, which leaves a
    permanent gap, and renumbering the survivors to close it would rewrite ids other artifacts
    already reference. Uniqueness is the invariant that matters; contiguity was an artefact of
    Phase 1 having only ever appended.
    """
    ids = [row["claim_id"] for row in claims]
    assert len(set(ids)) == len(ids), "claim_id must be unique"
    assert len(claims) >= 20


def test_the_approved_removal_leaves_exactly_one_gap(claims: list[dict]) -> None:
    """Gaps are allowed only where the decision log records them.

    This pins the invariant rather than the count: every gap must trace to an approved removal
    in the unreachable-resolution decision record, so a future edit cannot quietly delete a row.
    """
    ids = {row["claim_id"] for row in claims}
    manifests = _csv_rows(SPLIT_MANIFEST)
    split_parents = {int(m["parent_claim_id"].split("-")[1]) for m in manifests}
    removed = {
        int(row["claim_id"].split("-")[1])
        for row in _csv_rows(ANNOTATIONS / "claims.unreachable-resolution.csv")
        if row["decision"] == "REMOVE"
    }
    numbers = {int(cid.split("-")[1]) for cid in ids}
    expected = set(range(min(numbers), max(numbers) + 1))
    unexplained = expected - numbers - removed - split_parents
    assert sorted(unexplained) == [], f"unexplained gaps in the id sequence: {sorted(unexplained)}"


def test_split_parents_are_not_scored_and_children_carry_lineage(claims: list[dict]) -> None:
    """Protocol 1.1 6.3 rule 7 and 6.5: the aggregate parent is not a scored claim, and every
    child traces back to exactly one parent through ``parent_claim_id``."""
    manifest = _csv_rows(SPLIT_MANIFEST)
    scored = {row["claim_id"] for row in claims}
    parents = {row["parent_claim_id"] for row in manifest}
    children = {row["claim_id"] for row in claims if row["parent_claim_id"]}

    assert parents, "the split manifest is empty"
    assert not (parents & scored), "an aggregate parent is still scored as a claim"
    assert children == {row["child_claim_id"] for row in manifest}, (
        "every manifest child must be present in the register, and only those"
    )
    for child in children:
        parent = next(row["parent_claim_id"] for row in claims if row["claim_id"] == child)
        assert parent in parents, f"{child} points at a parent with no manifest entry"
        # a child is never itself a parent
        assert child not in parents, f"{child} is both a child and a parent"


def test_child_ids_follow_the_documented_deterministic_scheme(claims: list[dict]) -> None:
    """Protocol 1.1 6.5: children continue the ``CLM-nnnn`` sequence, parents ascending, in
    card order. The scheme is what makes a rerun reproduce the same identifiers."""
    manifest = _csv_rows(SPLIT_MANIFEST)
    rows = {row["claim_id"]: row for row in claims}
    existing = {
        int(cid.split("-")[1]) for cid in rows if cid not in {m["child_claim_id"] for m in manifest}
    }

    by_parent: dict[str, list[dict]] = {}
    for m in manifest:
        by_parent.setdefault(m["parent_claim_id"], []).append(m)

    # ids were handed out in parent order, then child order, starting above every existing id
    expected = max(existing) + 1
    for parent in sorted(by_parent):
        for m in sorted(by_parent[parent], key=lambda r: int(r["child_index"])):
            assert m["child_claim_id"] == f"CLM-{expected:04d}", (
                f"{parent} child {m['child_index']} is {m['child_claim_id']}, "
                f"expected CLM-{expected:04d}"
            )
            expected += 1

    for m in manifest:
        row = rows[m["child_claim_id"]]
        assert row["parent_claim_id"] == m["parent_claim_id"]
        assert int(m["child_index"]) <= int(m["children_total"])


def test_every_split_parent_has_its_documented_children(claims: list[dict]) -> None:
    """The manifest must cover every split parent, with no missing or extra children."""
    manifest = _csv_rows(SPLIT_MANIFEST)
    rows = {row["claim_id"]: row for row in claims}

    # parents come from two decision records; both are authoritative
    nc = {
        row["claim_id"]
        for row in _csv_rows(ANNOTATIONS / "claims.noncontiguous-proposals.csv")
        if row["action"] == "SPLIT_CLAIM"
    }
    un = {
        row["claim_id"]
        for row in _csv_rows(ANNOTATIONS / "claims.unreachable-resolution.csv")
        if row["group"] == "B"
    }
    expected_parents = nc | un

    found = {row["parent_claim_id"] for row in manifest}
    assert found == expected_parents, (
        f"split parents on record are {sorted(expected_parents)}, manifest has {sorted(found)}"
    )
    for parent in expected_parents:
        rows_here = [m for m in manifest if m["parent_claim_id"] == parent]
        total = int(rows_here[0]["children_total"])
        assert len(rows_here) == total, f"{parent} has {len(rows_here)}/{total} children"
        assert sorted(int(m["child_index"]) for m in rows_here) == list(range(1, total + 1))
        for m in rows_here:
            assert rows[m["child_claim_id"]]["quote"] == m["source_quote"]
            assert rows[m["child_claim_id"]]["claim_type"] == m["claim_type"]
            assert rows[m["child_claim_id"]]["referenced_column"] == m["referenced_column"]
            assert rows[m["child_claim_id"]]["expected_value"] == m["expected_value"]


def test_every_child_quote_is_verbatim_in_its_own_card(claims: list[dict]) -> None:
    """Protocol 1.1 6.4: each child's quote passes require_verbatim_quote against its own card.

    Every documented column was found for every parent, so no child was invented and no span
    was reconstructed.
    """
    children = [row for row in claims if row["parent_claim_id"]]
    assert children, "no atomic children in the register"
    manifests = _csv_rows(SPLIT_MANIFEST)
    assert len(children) == len(manifests)
    for m in manifests:
        row = next(r for r in children if r["claim_id"] == m["child_claim_id"])
        require_verbatim_quote(row["quote"], read_documentation(row["dataset"]).text)
        assert m["quote_validated"] == "yes"


def test_every_claim_carries_auditable_fields(claims: list[dict]) -> None:
    for row in claims:
        assert row["quote"].strip(), f"{row['claim_id']} has no quote"
        assert row["doc_location"].strip(), f"{row['claim_id']} has no location"
        assert row["applicable_checker"].strip(), f"{row['claim_id']} has no checker"
        assert row["expected_value"].strip(), f"{row['claim_id']} has no expected value"
        assert row["testability"] in TESTABILITY, row["claim_id"]
        # Protocol 1.1 reannotation wrote v1 taxonomy types directly into the register, so the
        # allowed set is the migrated type of every row, not the Phase 1 MVP list plus one
        # legacy label.
        assert migrate_legacy_type(row["claim_type"]) in ALL_TYPES, row["claim_id"]


def test_documentation_presence_claims_stay_outside_the_mvp_taxonomy(
    claims: list[dict],
) -> None:
    """The five reannotated absence claims must not be quietly promoted into an MVP type."""
    from datacard_auditor.schema.taxonomy import MVP_TYPES, migrate_legacy_type

    present = [row for row in claims if row["claim_type"] == "documentation presence"]
    assert len(present) == 5, f"expected 5 documentation-presence claims, got {len(present)}"
    for row in present:
        assert migrate_legacy_type(row["claim_type"]) not in MVP_TYPES, (
            f"{row['claim_id']} was promoted into the MVP taxonomy"
        )
        # no checker exists yet, so it can never be CONFIRMED or CONTRADICTED
        assert row["applicable_checker"] == "none (no checker implemented)", row["claim_id"]


def test_documentation_presence_claims_carry_no_registry_only_facts(
    claims: list[dict],
) -> None:
    """The approved decision dropped row/column and file counts sourced only from registry.csv.

    They are absent from the cards, so restating them as documentation claims would rebuild
    exactly the defect the split fixed.
    """
    registry_only = re.compile(r"\b\d[\d,]*\s*(?:rows?|columns?|CSVs?)\b", re.I)
    for row in claims:
        if row["claim_type"] != "documentation presence":
            continue
        assert not registry_only.search(row["notes"]), (
            f"{row['claim_id']} carries a registry-only figure in its notes"
        )


def test_claims_only_reference_registered_datasets(registry: list, claims: list[dict]) -> None:
    known = {record.dataset_name for record in registry}
    unknown = sorted({row["dataset"] for row in claims} - known)
    assert unknown == [], f"claims reference unregistered datasets: {unknown}"


def test_every_registered_dataset_has_at_least_one_claim(
    registry: list, claims: list[dict]
) -> None:
    annotated = {row["dataset"] for row in claims}
    missing = sorted({record.dataset_name for record in registry} - annotated)
    assert missing == [], f"datasets with no recorded claim: {missing}"


def test_annotation_files_declare_nothing_is_verified(registry: list) -> None:
    """No verdict may exist yet: verification is a later phase."""
    for record in registry:
        text = (ANNOTATIONS / f"{record.slug}.md").read_text(encoding="utf-8")
        assert "verification_status: not_verified" in text
        assert "Not assessed." in text


def test_annotation_sections_account_for_every_registered_claim(
    registry: list, claims: list[dict]
) -> None:
    """Every register row is accounted for: a human annotation section, or a manifest child.

    The old assertion was ``claim_count == claims.csv count == number of ### sections``, which
    held only while one claim meant one section. Protocol 1.1 splits a documented table into
    atomic children, so the intended invariant is stronger, not weaker:

    ``sections + derived children == claims.csv rows`` per dataset.

    Retaining a Phase 1 section for a split parent keeps the human-readable record; counting it
    as a scored claim would reintroduce the aggregate parent the protocol removes. So the test
    checks that sections account for the *annotated* set and that the manifest accounts for the
    remainder, with no claim counted twice.
    """
    manifests = _csv_rows(SPLIT_MANIFEST)
    child_ids = {row["child_claim_id"] for row in manifests}
    parent_ids = {row["parent_claim_id"] for row in manifests}
    derived_by_dataset: dict[str, int] = {}
    for row in manifests:
        derived_by_dataset[row["dataset"]] = derived_by_dataset.get(row["dataset"], 0) + 1

    for record in registry:
        text = (ANNOTATIONS / f"{record.slug}.md").read_text(encoding="utf-8")
        declared = re.search(r"^claim_count: (\d+)$", text, re.M)
        assert declared is not None, f"{record.dataset_name} has no claim_count"
        section_ids = re.findall(r"^### (CLM-\d{4})", text, re.M)
        n_derived = derived_by_dataset.get(record.dataset_name, 0)
        in_register = sum(1 for row in claims if row["dataset"] == record.dataset_name)

        # the declared count matches the sections actually present in the file
        assert int(declared.group(1)) == len(section_ids), (
            f"{record.dataset_name} declares claim_count {declared.group(1)} "
            f"but has {len(section_ids)} sections"
        )
        # A retained split-parent section is the human-readable Phase 1 record, not a scored
        # claim. It must not be counted as one, or the aggregate parent is resurrected.
        n_superseded = len([s for s in section_ids if s in parent_ids])
        n_scored_sections = len(section_ids) - n_superseded

        # surviving sections + children must reproduce the register exactly
        assert n_scored_sections + n_derived == in_register, (
            f"{record.dataset_name}: {len(section_ids)} sections "
            f"({n_superseded} superseded) + {n_derived} children != "
            f"{in_register} register rows"
        )
        # no child is also narrated as a section, and no section is a scored child
        assert not (set(section_ids) & child_ids), (
            f"{record.dataset_name} has a section for a derived child"
        )
