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

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CARDS = PROJECT_ROOT / "pilot" / "cards"
ANNOTATIONS = PROJECT_ROOT / "pilot" / "annotations"
CLAIMS_CSV = ANNOTATIONS / "claims.csv"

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


def test_claims_csv_is_present_and_non_empty(claims: list[dict]) -> None:
    assert len(claims) >= 20
    assert {row["claim_id"] for row in claims} == {
        f"CLM-{i:04d}" for i in range(1, len(claims) + 1)
    }


def test_every_claim_carries_auditable_fields(claims: list[dict]) -> None:
    for row in claims:
        assert row["quote"].strip(), f"{row['claim_id']} has no quote"
        assert row["doc_location"].strip(), f"{row['claim_id']} has no location"
        assert row["applicable_checker"].strip(), f"{row['claim_id']} has no checker"
        assert row["expected_value"].strip(), f"{row['claim_id']} has no expected value"
        assert row["testability"] in TESTABILITY, row["claim_id"]
        assert row["claim_type"] in MVP_CLAIM_TYPES | {NON_MVP}, row["claim_id"]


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


def test_annotation_section_count_matches_declared_claim_count(
    registry: list, claims: list[dict]
) -> None:
    per_dataset: dict[str, int] = {}
    for row in claims:
        per_dataset[row["dataset"]] = per_dataset.get(row["dataset"], 0) + 1

    for record in registry:
        text = (ANNOTATIONS / f"{record.slug}.md").read_text(encoding="utf-8")
        expected = per_dataset[record.dataset_name]
        declared = re.search(r"^claim_count: (\d+)$", text, re.M)
        assert declared is not None, f"{record.dataset_name} has no claim_count"
        assert int(declared.group(1)) == expected
        assert len(re.findall(r"^### CLM-\d{4}", text, re.M)) == expected
