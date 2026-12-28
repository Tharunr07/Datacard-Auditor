"""Formal verdict schema.

A verdict records what a checker concluded about one claim at one dataset revision. Exactly
four outcomes are permitted, and each has entry conditions that make it non-arbitrary:

``CONFIRMED``
    A checker executed and the observed value matches the claim as stated.
``CONTRADICTED``
    A checker executed and the observed value conflicts with the claim as stated.
``AMBIGUOUS``
    A checker executed but the evidence does not settle the claim, or the claim itself is
    imprecise (approximate, interval-valued, self-contradictory).
``CANNOT_VERIFY``
    No checker could adjudicate: the claim type has no deterministic target, the required
    artifact is unavailable, or the documentation is unusable.

A verdict may only exist for a claim in the register. ``CANNOT_VERIFY`` is a real result, not
a failure to try: Phase 1 recorded 25 claims no checker could address.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path

from datacard_auditor._compat import StrEnum

from .errors import SchemaError
from .taxonomy import TAXONOMY_VERSION


class VerdictStatus(StrEnum):
    """The four permitted outcomes. No fifth value is allowed."""

    CONFIRMED = "CONFIRMED"
    CONTRADICTED = "CONTRADICTED"
    AMBIGUOUS = "AMBIGUOUS"
    CANNOT_VERIFY = "CANNOT_VERIFY"


@dataclass(frozen=True)
class Evidence:
    """A source consulted when reaching a verdict.

    ``source_url`` accepts an ``http(s)`` URL for retrieved sources, or a ``urn:`` for
    sources that are not retrievable at a web address. Checker-derived evidence is the
    latter: a deterministic checker observes data, it does not publish a document, and giving
    it a fabricated web URL would be worse than naming it precisely.
    """

    source_url: str
    retrieved_on: date
    quote: str = ""

    def validate(self) -> None:
        if not self.source_url.strip():
            raise SchemaError("evidence.source_url is empty")
        if not self.source_url.startswith(("http://", "https://", "urn:")):
            raise SchemaError(
                "evidence.source_url must be an http(s) URL or a urn: "
                f"identifier: {self.source_url!r}"
            )


@dataclass(frozen=True)
class CheckerRef:
    """Identifies the checker that produced a verdict.

    ``implemented`` is false while Phase 3 has not landed. Recording the intended checker id
    keeps verdicts attributable without implying the code exists.
    """

    checker_id: str
    version: str = "0.0.0"
    implemented: bool = False

    def validate(self) -> None:
        if not self.checker_id.strip():
            raise SchemaError("checker.checker_id is empty")


@dataclass(frozen=True)
class Verdict:
    """One claim's outcome.

    Attributes:
        claim_id: Must reference a claim in the register.
        verdict: One of the four permitted statuses.
        evaluated_at: When the evaluation ran.
        checker: What produced it.
        dataset_revision: Revision actually evaluated. Must be the pinned one.
        expected_value: Echo of the claim, so a verdict is self-contained.
        observed_value: What was found; None when nothing could be measured.
        reason: Why this verdict rather than an adjacent one.
        evidence: Sources consulted.
        rule_version: Taxonomy version the verdict was decided under.
    """

    claim_id: str
    verdict: VerdictStatus
    evaluated_at: datetime
    checker: CheckerRef
    dataset_revision: str
    expected_value: str
    reason: str
    observed_value: str | None = None
    evidence: tuple[Evidence, ...] = ()
    rule_version: str = TAXONOMY_VERSION
    problems: tuple[str, ...] = field(default=(), compare=False)

    def validate(self) -> None:
        """Raise :class:`SchemaError` if any rule is violated."""
        problems: list[str] = []
        if not self.claim_id.strip():
            problems.append("claim_id is empty")
        if not self.reason.strip():
            problems.append("reason is empty: a verdict must be justifiable")
        if len(self.dataset_revision) != 40:
            problems.append("dataset_revision must be a 40-character SHA")

        if self.verdict is VerdictStatus.CANNOT_VERIFY:
            # Legitimate to have nothing measured, but the reason must say why.
            if not self.reason.strip():
                problems.append("CANNOT_VERIFY requires a reason naming the obstacle")
        elif self.verdict in (VerdictStatus.CONFIRMED, VerdictStatus.CONTRADICTED):
            if self.observed_value is None:
                problems.append(f"{self.verdict} requires observed_value: a measurement was made")
            if self.evidence == ():
                problems.append(f"{self.verdict} requires at least one evidence record")
            if not self.checker.implemented:
                problems.append(
                    f"{self.verdict} requires an implemented checker; "
                    "checkers are not implemented in this phase"
                )
        elif self.verdict is VerdictStatus.AMBIGUOUS and not self.checker.implemented:
            # AMBIGUOUS may be reached by reading the documentation alone, so an
            # unimplemented checker is allowed; it is recorded as such.
            pass

        for item in self.evidence:
            try:
                item.validate()
            except SchemaError as exc:
                problems.append(str(exc))
        try:
            self.checker.validate()
        except SchemaError as exc:
            problems.append(str(exc))

        if problems:
            raise SchemaError(f"{self.claim_id or '<no id>'}: " + "; ".join(problems))

    def to_json(self) -> dict:
        payload = asdict(self)
        payload.pop("problems", None)
        payload["verdict"] = str(self.verdict)
        payload["evaluated_at"] = self.evaluated_at.isoformat()
        payload["rule_version"] = self.rule_version
        payload["checker"] = asdict(self.checker)
        payload["evidence"] = [
            {**asdict(e), "retrieved_on": e.retrieved_on.isoformat()} for e in self.evidence
        ]
        return payload


def write_verdicts(path: str | Path, verdicts: list[Verdict]) -> Path:
    """Serialise verdicts as a JSON array. The caller must have validated them."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps([v.to_json() for v in verdicts], indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return target
