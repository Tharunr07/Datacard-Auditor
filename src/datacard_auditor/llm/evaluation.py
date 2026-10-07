"""Evaluation of extracted claims against the Phase 1 gold annotations.

The 125 manually annotated claims in ``pilot/annotations/claims.csv`` are the reference. They
are read-only and are never modified by anything here.

Matching is on normalised quote text within the same dataset, because that is what identifies a
claim independently of how the two annotators typed surrounding metadata.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from datacard_auditor.llm.validate import normalise
from datacard_auditor.schema import Claim
from datacard_auditor.schema.taxonomy import MVP_TYPES, migrate_legacy_type


@dataclass
class GoldClaim:
    claim_id: str
    dataset: str
    claim_type: str
    quote: str
    expected_value: str

    @property
    def is_mvp_eligible(self) -> bool:
        """Whether this claim sits inside the taxonomy the extraction prompt offers.

        Phase 1 recorded 19 claims as ``non-mvp (outside MVP taxonomy)``, before the v1
        taxonomy existed. Under v1 they map to :data:`PROVENANCE`, which is not an MVP type,
        so the extraction prompt cannot legitimately emit them. Those claims are excluded from
        eligible recall, which is why the documented ceiling is 106/125 rather than 1.0.

        Eligibility is derived from the taxonomy via :func:`migrate_legacy_type` rather than
        string-matching the legacy label, so it stays correct if the labels are ever renamed.
        """
        return migrate_legacy_type(self.claim_type) in MVP_TYPES


@dataclass
class EvaluationReport:
    gold_total: int = 0
    extracted_total: int = 0
    matched: int = 0
    # Gold claims the extraction prompt can legitimately produce, and how many were found.
    gold_mvp_total: int = 0
    matched_mvp: int = 0
    false_positive: list[tuple[str, str]] = field(default_factory=list)
    false_negative: list[tuple[str, str]] = field(default_factory=list)

    @property
    def precision(self) -> float:
        return self.matched / self.extracted_total if self.extracted_total else 0.0

    @property
    def recall(self) -> float:
        """Raw recall: matched over **all** gold claims, including the 19 non-MVP ones."""
        return self.matched / self.gold_total if self.gold_total else 0.0

    @property
    def recall_mvp(self) -> float:
        """Eligible recall: matched over the gold claims inside the model's taxonomy.

        This is the metric to judge extraction quality by. ``recall`` divides by a denominator
        the prompt cannot reach, so it understates the model by a fixed amount: the ceiling is
        106/125 = 0.848, never 1.0.
        """
        return self.matched_mvp / self.gold_mvp_total if self.gold_mvp_total else 0.0

    @property
    def recall_ceiling(self) -> float:
        """Highest raw recall achievable by a model restricted to the MVP taxonomy."""
        return self.gold_mvp_total / self.gold_total if self.gold_total else 0.0

    @property
    def gold_non_mvp_total(self) -> int:
        return self.gold_total - self.gold_mvp_total

    @property
    def f1(self) -> float:
        return _f1(self.precision, self.recall)

    @property
    def f1_mvp(self) -> float:
        """F1 over the eligible gold set, so precision is not penalised for a denominator the
        model could never satisfy."""
        return _f1(self.precision, self.recall_mvp)

    @property
    def matched_count(self) -> int:
        return self.matched

    @property
    def unmatched_extracted_count(self) -> int:
        return len(self.false_positive)

    @property
    def unmatched_gold_count(self) -> int:
        return len(self.false_negative)

    def per_dataset(self) -> dict[str, tuple[int, int]]:
        counts: dict[str, tuple[int, int]] = defaultdict(lambda: (0, 0))
        for dataset, _ in self.matched_pairs:
            gold, found = counts[dataset]
            counts[dataset] = (gold + 1, found + 1)
        return dict(counts)

    matched_pairs: list[tuple[str, str]] = field(default_factory=list)
    matched_claim_pairs: list[tuple[str, str]] = field(default_factory=list)


def load_gold(path: str | Path) -> list[GoldClaim]:
    """Read the Phase 1 register. Opened read-only; never written."""
    with Path(path).open(encoding="utf-8", newline="") as handle:
        return [
            GoldClaim(
                claim_id=row["claim_id"],
                dataset=row["dataset"],
                claim_type=row["claim_type"],
                quote=row["quote"],
                expected_value=row["expected_value"],
            )
            for row in csv.DictReader(handle)
        ]


def _f1(precision: float | None, recall: float | None) -> float:
    """Harmonic mean, with every zero-denominator case pinned to ``None``.

    A type with no gold claims has no recall, and a type with no extracted claims has no
    precision; neither is a score of zero. Returning ``None`` keeps an undefined ratio from
    being reported as a measured failure.
    """
    if precision is None or recall is None:
        return None  # type: ignore[return-value]
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def _key(dataset: str, quote: str) -> str:
    return f"{dataset}||{normalise(quote)}"


def evaluate(extracted: list[Claim], gold: list[GoldClaim]) -> EvaluationReport:
    """Compare extracted claims with the gold register.

    A claim counts as matched when the same dataset has a gold claim with the same normalised
    quote. Everything extracted but unmatched is a false positive; everything gold but
    unmatched is a false negative.

    Matching is multiset-based, not set-based. The gold register contains two pairs of claims
    that deliberately share one quote, because Phase 1 split compound statements (a row count
    and a column count) into atomic claims while quoting the same sentence twice. A set-based
    comparison silently collapsed those pairs and under-reported recall.
    """
    report = EvaluationReport(
        gold_total=len(gold),
        extracted_total=len(extracted),
        gold_mvp_total=sum(1 for claim in gold if claim.is_mvp_eligible),
    )

    unmatched: list[GoldClaim] = list(gold)
    for claim in extracted:
        key = _key(claim.dataset, claim.quote)
        position = next(
            (
                i
                for i, gold_claim in enumerate(unmatched)
                if _key(gold_claim.dataset, gold_claim.quote) == key
            ),
            None,
        )
        if position is None:
            report.false_positive.append((claim.dataset, claim.quote[:70]))
            continue
        match = unmatched.pop(position)
        report.matched += 1
        if match.is_mvp_eligible:
            report.matched_mvp += 1
        report.matched_pairs.append((match.dataset, match.claim_id))
        report.matched_claim_pairs.append((claim.claim_id, match.claim_id))

    report.false_negative = [(g.dataset, g.claim_id) for g in unmatched]
    return report


def evaluate_against_register(extracted: list[Claim], gold_csv: str | Path) -> EvaluationReport:
    return evaluate(extracted, load_gold(gold_csv))


__all__ = [
    "EvaluationReport",
    "GoldClaim",
    "_f1",
    "evaluate",
    "evaluate_against_register",
    "load_gold",
]
