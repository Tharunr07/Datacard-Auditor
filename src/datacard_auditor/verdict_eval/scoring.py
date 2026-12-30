"""Score predicted verdicts against human-reviewed labels.

A prediction of ``None`` means the condition produced no usable verdict for a claim. It always
counts as wrong and is reported separately, so a gap cannot pass as a CANNOT_VERIFY.
"""

from __future__ import annotations

import csv
import json
import random
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from datacard_auditor.schema import VerdictStatus

VERDICTS: tuple[str, ...] = tuple(v.value for v in VerdictStatus)
DECIDED = frozenset({VerdictStatus.CONFIRMED.value, VerdictStatus.CONTRADICTED.value})
COLUMN_TYPE = "column presence/types"
#: ``expected_value`` entries that state a column type rather than describe the column.
TYPE_TOKENS = frozenset(
    {"int", "int64", "float", "float64", "string", "integer", "enum", "date", "datetime"}
)
#: Value of ``label_status`` a benchmark manifest must carry before its labels can be scored.
REVIEWED_STATUS = "human-reviewed"
#: A person judged a random sample blind, and the rest are machine-made labels that sample supports.
SAMPLE_STATUS = "sample-checked"
SCORABLE = (REVIEWED_STATUS, SAMPLE_STATUS)
#: Machine-made labels that no person has checked. Scored only when the caller asks for it.
PROVISIONAL_STATUS = "provisional"
#: Claims about sources or documents, which no checker handles.
NO_CHECKER_TYPES = frozenset({"non-mvp (outside MVP taxonomy)", "documentation presence"})

Predictions = Mapping[str, "str | None"]


class ProvisionalLabelsError(ValueError):
    """The benchmark's labels have not been marked as reviewed by a person."""


@dataclass(frozen=True)
class ScoringConfig:
    """Choices the protocol may still change."""

    min_claims_for_rate: int = 10
    resamples: int = 10_000
    seed: int = 20261228
    confidence: float = 0.95


@dataclass(frozen=True)
class Label:
    """One benchmark claim and its expected verdict."""

    claim_id: str
    dataset: str
    claim_type: str
    verdict: str
    quote: str = ""
    referenced_column: str = ""
    expected_value: str = ""
    #: ``human`` when a person judged this claim, otherwise how the label was made.
    source: str = ""

    def __post_init__(self) -> None:
        if self.verdict not in VERDICTS:
            raise ValueError(f"{self.claim_id}: unknown verdict {self.verdict!r}")


def load_labels(manifest_path: str | Path, *, allow_provisional: bool = False) -> list[Label]:
    """Load labels for a benchmark version whose manifest says a person reviewed or sampled them.

    The manifest needs a ``label_status`` listed in :data:`SCORABLE` and, under ``files``, entries named
    ``claims_corrected`` and ``expected_verdicts`` with paths relative to the repository root.

    Raises:
        ProvisionalLabelsError: if the manifest does not carry that status. The
            v1.1-corrected manifest does not, so its labels cannot be scored by accident.
    """
    path = Path(manifest_path).resolve()
    manifest = json.loads(path.read_text(encoding="utf-8"))
    status = manifest.get("label_status")
    if status not in SCORABLE and not (allow_provisional and status == PROVISIONAL_STATUS):
        raise ProvisionalLabelsError(
            f"{path.name} has label_status {status!r}, not one of {SCORABLE}: "
            "these verdicts are provisional and must not be used to report accuracy"
        )
    root = next((p for p in path.parents if (p / "pyproject.toml").is_file()), path.parent)

    def rows(key: str) -> dict[str, dict[str, str]]:
        with (root / manifest["files"][key]["path"]).open(encoding="utf-8", newline="") as f:
            return {r["claim_id"]: r for r in csv.DictReader(f)}

    claims, verdicts = rows("claims_corrected"), rows("expected_verdicts")
    if claims.keys() != verdicts.keys():
        raise ValueError("the claims file and the verdicts file list different claims")
    return [
        Label(
            claim_id=claim_id,
            dataset=c["dataset"],
            claim_type=c["claim_type"],
            verdict=verdicts[claim_id]["expected_verdict"],
            quote=c["quote"],
            referenced_column=c["referenced_column"],
            expected_value=c["expected_value"],
            source=verdicts[claim_id].get("label_source") or "",
        )
        for claim_id, c in claims.items()
    ]


def _states_type(label: Label) -> bool:
    return label.expected_value.strip().lower() in TYPE_TOKENS


#: Reported together, so column claims cannot hide the rest. ``non_column`` is the headline.
GROUPS: dict[str, Callable[[Label], bool]] = {
    "all": lambda x: True,
    "non_column": lambda x: x.claim_type != COLUMN_TYPE,
    "column": lambda x: x.claim_type == COLUMN_TYPE,
    "other_checkable": lambda x: x.claim_type not in {COLUMN_TYPE, *NO_CHECKER_TYPES},
    "human_checked": lambda x: x.source == "human",
    "column_typed": lambda x: x.claim_type == COLUMN_TYPE and _states_type(x),
    "column_descriptive": lambda x: x.claim_type == COLUMN_TYPE and not _states_type(x),
}


def _check(labels: Sequence[Label], predictions: Predictions) -> None:
    ids = {x.claim_id for x in labels}
    if len(ids) != len(labels):
        raise ValueError("duplicate claim ids in the labels")
    if ids != predictions.keys():
        raise ValueError(
            f"predictions must cover exactly the labelled claims: "
            f"{len(ids - predictions.keys())} missing, {len(predictions.keys() - ids)} unknown "
            "(use None for a claim with no usable verdict)"
        )
    bad = {v for v in predictions.values() if v is not None and v not in VERDICTS}
    if bad:
        raise ValueError(f"unknown predicted verdicts: {sorted(bad)}")


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def _group_scores(labels: Sequence[Label], predictions: Predictions) -> dict:
    pairs = Counter((x.verdict, predictions[x.claim_id]) for x in labels)
    correct = sum(n for (gold, got), n in pairs.items() if gold == got)
    per_verdict = {}
    for v in VERDICTS:
        gold = sum(n for (g, _), n in pairs.items() if g == v)
        said = sum(n for (_, p), n in pairs.items() if p == v)
        hit = pairs[v, v]
        per_verdict[v] = {
            "labelled": gold,
            "predicted": said,
            "precision": _ratio(hit, said),
            "recall": _ratio(hit, gold),
            # Undefined only when the verdict is neither labelled nor predicted.
            "f1": _ratio(2 * hit, gold + said),
        }
    f1s = [s["f1"] for s in per_verdict.values() if s["f1"] is not None]
    decided = [x for x in labels if predictions[x.claim_id] in DECIDED]
    right = sum(predictions[x.claim_id] == x.verdict for x in decided)
    by_dataset = defaultdict(list)
    for x in labels:
        by_dataset[x.dataset].append(predictions[x.claim_id] == x.verdict)
    return {
        "claims": len(labels),
        "correct": correct,
        "accuracy": _ratio(correct, len(labels)),
        "macro_f1": sum(f1s) / len(f1s) if f1s else None,
        "dataset_mean_accuracy": (
            sum(sum(v) / len(v) for v in by_dataset.values()) / len(by_dataset)
            if by_dataset
            else None
        ),
        "no_verdict": sum(n for (_, p), n in pairs.items() if p is None),
        "decided_rate": _ratio(len(decided), len(labels)),
        "decided_accuracy": _ratio(right, len(decided)),
        "per_verdict": per_verdict,
        "confusion": {
            g: {str(p or "NO_VERDICT"): pairs[g, p] for p in (*VERDICTS, None)} for g in VERDICTS
        },
    }


def score(
    labels: Sequence[Label], predictions: Predictions, config: ScoringConfig | None = None
) -> dict:
    """Score one run of one condition."""
    config = config or ScoringConfig()
    _check(labels, predictions)
    per_type = {}
    for claim_type, total in Counter(x.claim_type for x in labels).most_common():
        hit = sum(
            predictions[x.claim_id] == x.verdict for x in labels if x.claim_type == claim_type
        )
        per_type[claim_type] = {
            "claims": total,
            "correct": hit,
            # Small groups are reported as counts only.
            "accuracy": hit / total if total >= config.min_claims_for_rate else None,
        }
    return {
        "headline_group": "non_column",
        "groups": {
            name: _group_scores([x for x in labels if member(x)], predictions)
            for name, member in GROUPS.items()
        },
        "per_claim_type": per_type,
    }


def _mean_correct(labels: Sequence[Label], runs: Sequence[Predictions]) -> dict[str, float]:
    if not runs:
        raise ValueError("at least one run is needed")
    for run in runs:
        _check(labels, run)
    return {x.claim_id: sum(r[x.claim_id] == x.verdict for r in runs) / len(runs) for x in labels}


def _interval(
    labels: Sequence[Label], value: Mapping[str, float], config: ScoringConfig
) -> list[float] | None:
    """Percentile interval from resampling whole datasets, or None with fewer than two."""
    by_dataset = defaultdict(list)
    for x in labels:
        by_dataset[x.dataset].append(value[x.claim_id])
    clusters = [(sum(v), len(v)) for _, v in sorted(by_dataset.items())]
    if len(clusters) < 2:
        return None
    rng = random.Random(config.seed)
    means = []
    for _ in range(config.resamples):
        drawn = rng.choices(clusters, k=len(clusters))
        means.append(sum(t for t, _ in drawn) / sum(n for _, n in drawn))
    means.sort()
    tail = (1 - config.confidence) / 2
    last = len(means) - 1
    return [means[round(tail * last)], means[round((1 - tail) * last)]]


def summarise(
    labels: Sequence[Label], runs: Sequence[Predictions], config: ScoringConfig | None = None
) -> dict:
    """Accuracy over repeated runs of one condition: mean, range and interval per group."""
    config = config or ScoringConfig()
    value = _mean_correct(labels, runs)
    out = {}
    for name, member in GROUPS.items():
        group = [x for x in labels if member(x)]
        if not group:
            continue
        each = [sum(r[x.claim_id] == x.verdict for x in group) / len(group) for r in runs]
        out[name] = {
            "claims": len(group),
            "runs": len(runs),
            "mean_accuracy": sum(each) / len(each),
            "range": [min(each), max(each)],
            "interval": _interval(group, value, config),
        }
    return out


def compare(
    labels: Sequence[Label],
    first: Sequence[Predictions],
    second: Sequence[Predictions],
    config: ScoringConfig | None = None,
) -> dict:
    """Accuracy of ``first`` minus ``second``, paired by claim, per group."""
    config = config or ScoringConfig()
    a, b = _mean_correct(labels, first), _mean_correct(labels, second)
    difference = {k: a[k] - b[k] for k in a}
    out = {}
    for name, member in GROUPS.items():
        group = [x for x in labels if member(x)]
        if not group:
            continue
        interval = _interval(group, difference, config)
        out[name] = {
            "claims": len(group),
            "difference": sum(difference[x.claim_id] for x in group) / len(group),
            "interval": interval,
            "excludes_zero": bool(interval and (interval[0] > 0 or interval[1] < 0)),
        }
    return out


def constant_predictions(labels: Iterable[Label], verdict: str) -> dict[str, str | None]:
    """Trivial baseline: the same verdict for every claim."""
    return {x.claim_id: verdict for x in labels}


def most_common_verdict(labels: Sequence[Label]) -> str:
    counts = Counter(x.verdict for x in labels)
    return max(VERDICTS, key=lambda v: counts[v])


def match_pipeline(
    labels: Sequence[Label], records: Iterable[Mapping[str, str]]
) -> tuple[dict[str, str | None], int]:
    """Line up full-pipeline output with the benchmark claims.

    ``records`` are the claim records of ``audit_extracted_claims``. Matching follows the
    extraction protocol: same dataset and same normalised quote, one to one. Claims split from
    one sentence share a quote, so among equal quotes the closest claim type and column wins.

    Returns the predictions, with ``None`` for claims that were not extracted, and the number of
    extracted claims that matched nothing.
    """
    from datacard_auditor.llm.evaluation import _key

    waiting = defaultdict(list)
    for r in records:
        waiting[_key(r["dataset"], r["quote"])].append(r)
    groups = defaultdict(list)
    for x in labels:
        groups[_key(x.dataset, x.quote)].append(x)

    predictions: dict[str, str | None] = {x.claim_id: None for x in labels}
    for key, group in groups.items():
        pool = waiting[key]

        def closeness(pair: tuple[int, int], group=group, pool=pool) -> tuple:
            x, r = group[pair[0]], pool[pair[1]]
            same_type = r["claim_type"] == x.claim_type
            same_column = (r.get("referenced_column") or "") == x.referenced_column
            return (-same_type, -same_column, *pair)

        pairs = [(i, j) for i in range(len(group)) for j in range(len(pool))]
        used_labels, used_records = set(), set()
        for i, j in sorted(pairs, key=closeness):
            if i not in used_labels and j not in used_records:
                used_labels.add(i)
                used_records.add(j)
                predictions[group[i].claim_id] = pool[j]["verdict"]
        waiting[key] = [r for j, r in enumerate(pool) if j not in used_records]
    return predictions, sum(len(v) for v in waiting.values())


__all__ = [
    "GROUPS",
    "PROVISIONAL_STATUS",
    "REVIEWED_STATUS",
    "SAMPLE_STATUS",
    "VERDICTS",
    "Label",
    "ProvisionalLabelsError",
    "ScoringConfig",
    "compare",
    "constant_predictions",
    "load_labels",
    "match_pipeline",
    "most_common_verdict",
    "score",
    "summarise",
]
