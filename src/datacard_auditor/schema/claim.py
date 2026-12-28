"""Formal claim schema.

A claim is one atomic factual assertion taken from a dataset's documentation, recorded with
enough provenance that an auditor can re-derive it. Claims carry no verdict: verification is a
separate record in :mod:`datacard_auditor.schema.verdict`.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from .errors import SchemaError
from .taxonomy import (
    TAXONOMY_VERSION,
    Approximation,
    ClaimType,
    CountUnit,
    DuplicateExpectation,
    Testability,
    migrate_legacy_type,
)

REQUIRED_CLAIM_COLUMNS: tuple[str, ...] = (
    "claim_id",
    "dataset",
    "claim_type",
    "quote",
    "doc_location",
    "testability",
    "applicable_checker",
    "referenced_column",
    "expected_value",
    "notes",
)

_SHA_LENGTH = 40


@dataclass(frozen=True)
class Claim:
    """One atomic claim.

    Attributes:
        claim_id: Unique identifier, ``CLM-nnnn``.
        dataset: Registry ``dataset_name``.
        claim_type: v1 taxonomy type.
        quote: Verbatim text from the documentation. Never a paraphrase.
        doc_location: Where in the documentation the quote appears.
        testability: Annotation-time judgement, before any verification.
        applicable_checker: Checker that would adjudicate it. Named, not executed.
        referenced_column: Column(s) the claim concerns; empty for dataset-wide claims.
        expected_value: The expectation exactly as the documentation states it.
        notes: Ambiguity, self-contradiction, or why it is not checkable.
        config: Repository configuration the claim refers to, when the publisher ships
            several. Never inferred; stays empty when the documentation does not establish it.
        split: Dataset split the claim refers to, for per-split counts. Never inferred.
    """

    claim_id: str
    dataset: str
    claim_type: ClaimType
    quote: str
    doc_location: str
    testability: Testability
    applicable_checker: str
    referenced_column: str
    expected_value: str
    notes: str = ""
    dataset_revision: str = ""
    documentation_revision: str = ""
    retrieved_on: date | None = None
    config: str = ""
    split: str = ""

    # Parameters below are optional; each is required only for its own claim type, which
    # `_validate_type_parameters` enforces.
    count_unit: CountUnit | None = None
    approximation: Approximation = Approximation.EXACT
    duplicate_expectation: DuplicateExpectation | None = None
    taxonomy_version: str = TAXONOMY_VERSION
    verifier: str = ""
    source_row_claim_type: str = ""
    parameters_inferred: bool = False
    problems: tuple[str, ...] = field(default=(), compare=False)

    def validate(self) -> None:
        """Raise :class:`SchemaError` if any rule is violated."""
        problems: list[str] = []
        if not self.claim_id.strip():
            problems.append("claim_id is empty")
        if not self.dataset.strip():
            problems.append("dataset is empty")
        if not self.quote.strip():
            problems.append("quote is empty: claims must quote the documentation verbatim")
        if not self.doc_location.strip():
            problems.append("doc_location is empty")
        if not self.applicable_checker.strip():
            problems.append("applicable_checker is empty")
        if not self.expected_value.strip():
            problems.append("expected_value is empty")
        for label, revision in (
            ("dataset_revision", self.dataset_revision),
            ("documentation_revision", self.documentation_revision),
        ):
            if revision and len(revision) != _SHA_LENGTH:
                problems.append(f"{label} must be a {_SHA_LENGTH}-character SHA")
        problems.extend(self._validate_type_parameters())
        if problems:
            raise SchemaError(f"{self.claim_id or '<no id>'}: " + "; ".join(problems))

    def _validate_type_parameters(self) -> list[str]:
        """Type-specific parameter rules. Empty list means valid."""
        problems: list[str] = []

        if self.claim_type is ClaimType.ROW_COUNT and self.count_unit is None:
            problems.append(
                "row count claims must state count_unit: Phase 1 found '5752' describing "
                "JSON files, not rows"
            )
        if self.claim_type is ClaimType.DUPLICATES and self.duplicate_expectation is None:
            problems.append(
                "duplicates claims must state duplicate_expectation: Phase 1 found a "
                "publisher declaring duplicates intentional"
            )
        if self.approximation is Approximation.EXACT and "~" in self.expected_value:
            problems.append("approximation 'exact' contradicts a '~' hedge in expected_value")
        if self.claim_type is ClaimType.DERIVED_FORMULA:
            has_operators = any(op in self.expected_value for op in ("=", "*", "/", "+", "-"))
            if not has_operators:
                problems.append(
                    "derived value formula claims must state a formula in expected_value"
                )
        if self.claim_type is ClaimType.SYNTHETIC_DATA and self.testability is Testability.TESTABLE:
            problems.append(
                "synthetic or generated data cannot be CONFIRMED or CONTRADICTED by a "
                "deterministic checker; testability must be ambiguous or cannot-verify"
            )
        return problems


def migrate_parameters(row: dict[str, str], claim_type: ClaimType) -> dict:
    """Infer v1 parameters for a Phase 1 row that predates them.

    Phase 1's register predates the parameters this schema requires. The register is an
    immutable audit record, so it is not rewritten; instead the missing parameters are
    derived from text the annotator already recorded, and the claim is flagged
    ``parameters_inferred``.

    This is a migration aid, not a general rule. New annotations must state parameters
    explicitly.
    """
    if row.get("count_unit"):
        return {"count_unit": CountUnit(row["count_unit"])}

    haystack = " ".join(
        [
            row.get("expected_value", ""),
            row.get("notes", ""),
            row.get("quote", ""),
        ]
    ).lower()

    if claim_type is ClaimType.ROW_COUNT:
        # Word-boundary match: a plain "file" substring also matches "filing", which would
        # misread SAMPOQ's "16,106 rows across 2,643 filers" as a file count.
        unit = CountUnit.FILES if re.search(r"\bfiles?\b", haystack) else CountUnit.ROWS
        return {
            "count_unit": unit,
            "approximation": _infer_approximation(row, claim_type),
        }

    if claim_type is ClaimType.DUPLICATES:
        expected = row.get("expected_value", "").lower()
        intentional = any(marker in expected for marker in ("expected", "intentional", "by design"))
        return {
            "duplicate_expectation": (
                DuplicateExpectation.PRESENT_BY_DESIGN if intentional else DuplicateExpectation.NONE
            )
        }

    if claim_type in (ClaimType.DATE_RANGE, ClaimType.VALUE_RANGE):
        return {"approximation": _infer_approximation(row, claim_type)}

    return {}


def _infer_approximation(row: dict[str, str], claim_type: ClaimType) -> Approximation:
    """Classify how precisely the expectation is stated.

    An interval is only approximate when a single value is implied. For a date-range claim the
    interval *is* the claim, so ``2000 - 2026`` stays exact.
    """
    return infer_approximation(
        row.get("expected_value", ""),
        notes=row.get("notes", ""),
        quote=row.get("quote", ""),
        claim_type=claim_type,
    )


def infer_approximation(
    expected_value: str,
    *,
    notes: str = "",
    quote: str = "",
    claim_type: ClaimType,
) -> Approximation:
    """Derive approximation from the claim text alone, never from a model label.

    Shared by register migration and by LLM-extraction audits: a model may *say* a claim is
    approximate, but only a hedge or an interval in the text can establish it.
    """
    haystack = " ".join([expected_value, notes, quote]).lower()

    if "~" in haystack or "approx" in haystack or "tilde" in haystack:
        return Approximation.APPROXIMATE

    # En and em dashes are matched deliberately: Phase 1 recorded publishers writing
    # intervals as "2000 - 2026" with typographic dashes.
    interval = re.search(r"\d\s*(?:\.\.|[-–—])\s*\d", expected_value)  # noqa: RUF001
    if interval and claim_type is ClaimType.ROW_COUNT:
        # A count is inherently a single number, so "123-125 rows" is the publisher hedging.
        # For a value-range claim the interval *is* the claim ("ca is 0-3"), which is exact.
        return Approximation.APPROXIMATE

    return Approximation.EXACT


def claim_from_row(
    row: dict[str, str], revisions: dict[str, tuple[str, str]] | None = None
) -> Claim:
    """Build a :class:`Claim` from a claim-register CSV row.

    ``revisions`` maps ``dataset_name`` to ``(dataset_revision, documentation_revision)``.
    A legacy ``claim_type`` from the Phase 1 register is migrated to the v1 taxonomy and
    preserved on ``source_row_claim_type``.
    """
    raw_type = (row.get("claim_type") or "").strip()
    if not raw_type:
        raise SchemaError("claim_type is empty")
    try:
        claim_type = migrate_legacy_type(raw_type)
    except ValueError as exc:
        raise SchemaError(str(exc)) from None

    dataset = (row.get("dataset") or "").strip()
    dataset_revision, documentation_revision = (revisions or {}).get(dataset, ("", ""))

    explicit = any(
        (row.get(key) or "").strip()
        for key in ("count_unit", "approximation", "duplicate_expectation")
    )
    inferred = migrate_parameters(row, claim_type)

    claim = Claim(
        claim_id=(row.get("claim_id") or "").strip(),
        dataset=dataset,
        claim_type=claim_type,
        quote=(row.get("quote") or "").strip(),
        doc_location=(row.get("doc_location") or "").strip(),
        testability=Testability((row.get("testability") or "").strip()),
        applicable_checker=(row.get("applicable_checker") or "").strip(),
        referenced_column=(row.get("referenced_column") or "").strip(),
        expected_value=(row.get("expected_value") or "").strip(),
        notes=(row.get("notes") or "").strip(),
        dataset_revision=dataset_revision,
        documentation_revision=documentation_revision,
        parameters_inferred=not explicit,
        **inferred,
        source_row_claim_type=raw_type,
    )
    claim.validate()
    return claim


def load_claims(
    claims_path: str | Path,
    revisions: dict[str, tuple[str, str]] | None = None,
) -> list[Claim]:
    """Load and validate the claim register.

    Raises:
        SchemaError: if a required column is absent, or any claim is invalid.
    """
    path = Path(claims_path)
    if not path.is_file():
        raise SchemaError(f"claim register not found: {path}")

    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED_CLAIM_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise SchemaError(f"claim register {path} is missing columns: {missing}")
        return [claim_from_row(row, revisions) for row in reader]


def registry_revisions(registry_path: str | Path) -> dict[str, tuple[str, str]]:
    """Map ``dataset_name`` to its ``(dataset_revision, documentation_revision)``."""
    with Path(registry_path).open(newline="", encoding="utf-8") as handle:
        return {
            row["dataset_name"]: (row["dataset_revision"], row["documentation_revision"])
            for row in csv.DictReader(handle)
        }
