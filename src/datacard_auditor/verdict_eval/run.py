"""Run the Priority 6 evaluation. See ``docs/evaluation-protocol-priority-6.md``.

    python -m datacard_auditor.verdict_eval --manifest <manifest.json> --plan
    python -m datacard_auditor.verdict_eval --manifest <manifest.json> --conditions A
    python -m datacard_auditor.verdict_eval --manifest <manifest.json> --conditions A,B,C,D --live

``--plan`` reports what a run would load and send. It calls no model, runs no checker and shows
no verdict. Conditions B, C and D call the configured model and need ``--live``.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path

from datacard_auditor._compat import UTC
from datacard_auditor.audit import audit_extracted_claims, normalise_claim_labels
from datacard_auditor.checkers.base import Table
from datacard_auditor.llm.errors import ExtractionError, ProviderError
from datacard_auditor.llm.evaluate_runner import CARDS, CardError, read_documentation
from datacard_auditor.llm.prompt import PROMPT_VERSION as EXTRACT_PROMPT_VERSION
from datacard_auditor.llm.types import Documentation, LlmClient, LlmMessage
from datacard_auditor.schema import Claim, SchemaError
from datacard_auditor.schema.claim import load_claims
from datacard_auditor.verification import verify_claim

from .baseline import (
    PROMPT_VERSION as DIRECT_PROMPT_VERSION,
)
from .baseline import (
    BaselineClaim,
    BaselineConfig,
    build_messages,
    run_baseline,
)
from .scoring import (
    VERDICTS,
    Label,
    ProvisionalLabelsError,
    ScoringConfig,
    compare,
    constant_predictions,
    load_labels,
    match_pipeline,
    most_common_verdict,
    score,
    summarise,
)
from .tables import SCOPE_RULES, ScopeError, TableSource, load_scopes, scope_for

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "pilot/datasets/raw"
OUT = ROOT / "evaluation/verdicts"
LLM_CONDITIONS = frozenset("BCD")

Tables = Callable[[str, str], "Table | None"]


class RunError(ValueError):
    """The evaluation cannot start as asked. Nothing has been run or written."""


class _Watched:
    """Notes whether the last model call failed at the provider rather than in the answer."""

    def __init__(self, client: LlmClient) -> None:
        self._client = client
        self.error = ""

    def complete(self, messages: list[LlmMessage], **kwargs) -> str:
        try:
            text = self._client.complete(messages, **kwargs)
        except ProviderError as exc:
            self.error = str(exc)
            raise
        self.error = ""
        return text


def run_checkers(
    claims: Sequence[Claim], scopes: Mapping[str, str], tables: Tables
) -> dict[str, str]:
    """Condition A: the deterministic checkers on benchmark claims.

    Testability and approximation labels are treated as in the product, where they are advisory.
    Obeying the annotators' labels would hand the checkers knowledge the LLM is not given.
    """
    out = {}
    for claim in claims:
        table = tables(claim.dataset, scopes[claim.claim_id])
        result = verify_claim(normalise_claim_labels(claim).claim, table)
        out[claim.claim_id] = result.verdict.verdict.value
    return out


def run_pipeline(
    labels: Sequence[Label],
    documentation_for: Callable[[str], Documentation],
    tables: Tables,
    client: LlmClient,
) -> dict:
    """Condition B: extract from each card, then check against the default table."""
    watched = _Watched(client)
    records: list[dict] = []
    audits, errors = [], []
    for dataset in sorted({x.dataset for x in labels}):
        watched.error = ""
        audit = audit_extracted_claims(
            documentation_for(dataset), tables(dataset, ""), client=watched
        )
        audits.append(audit)
        records += audit["claims"]
        if audit["status"] != "completed" and watched.error:
            errors.append(f"{dataset}: {watched.error}")
    predictions, extra = match_pipeline(labels, records)
    return {
        "predictions": predictions,
        "extra_claims": extra,
        "provider_errors": errors,
        "complete": not errors,
        "audits": audits,
    }


def baseline_claims(claims: Sequence[Claim], scopes: Mapping[str, str]) -> list[BaselineClaim]:
    return [
        BaselineClaim(
            claim_id=c.claim_id,
            dataset=c.dataset,
            claim_type=c.claim_type.value,
            quote=c.quote,
            referenced_column=c.referenced_column,
            expected_value=c.expected_value,
            scope=scopes[c.claim_id],
        )
        for c in claims
    ]


def plan(
    claims: Sequence[Claim],
    scopes: Mapping[str, str],
    tables: Tables,
    documentation_for: Callable[[str], Documentation],
    runs: int,
) -> dict:
    """What a full run would load and send. Contains no verdict of any kind."""
    items = baseline_claims(claims, scopes)
    groups: dict[tuple[str, str], list[BaselineClaim]] = {}
    for c in items:
        groups.setdefault((c.dataset, c.scope), []).append(c)
    out = []
    totals = {"C": [0, 0], "D": [0, 0]}
    for (dataset, scope), members in groups.items():
        table = tables(dataset, scope)
        out.append(
            {
                "dataset": dataset,
                "scope": scope or "whole table",
                "claims": len(members),
                "rows": table.num_rows if table else None,
            }
        )
        text = documentation_for(dataset).text
        for name, config in (
            ("C", BaselineConfig(include_data=False)),
            ("D", BaselineConfig()),
        ):
            for i in range(0, len(members), config.batch_size):
                batch = members[i : i + config.batch_size]
                messages = build_messages(text, batch, table, config)
                totals[name][0] += 1
                totals[name][1] += sum(len(m.content) for m in messages)
    return {
        "claims": len(items),
        "tables": out,
        "claims_without_data": sum(t["claims"] for t in out if t["rows"] is None),
        "runs": runs,
        "requests": {
            name: {
                "calls": calls * runs,
                # Four characters per token is a rule of thumb, and output is not included.
                "input_tokens_estimate": math.ceil(chars / 4) * runs,
            }
            for name, (calls, chars) in totals.items()
        },
    }


def _git(*args: str) -> str:
    try:
        done = subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True, timeout=30
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.strip()


def _write(path: Path, record: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(record, f, ensure_ascii=False, indent=1)


def evaluate(
    *,
    claims: Sequence[Claim],
    labels: Sequence[Label],
    scopes: Mapping[str, str],
    tables: Tables,
    documentation_for: Callable[[str], Documentation],
    conditions: Sequence[str],
    out: Path,
    client: LlmClient | None = None,
    model: str = "",
    runs: int = 3,
    provenance: Mapping[str, object] | None = None,
    scoring: ScoringConfig | None = None,
) -> dict:
    """Run the conditions, save raw output, then score. ``out`` must not exist yet."""
    if LLM_CONDITIONS & set(conditions) and client is None:
        raise RunError("conditions B, C and D need a model client")
    if [c.claim_id for c in claims] != [x.claim_id for x in labels]:
        raise RunError("the claims and the labels do not list the same claims in the same order")
    scoring = scoring or ScoringConfig()
    out.mkdir(parents=True, exist_ok=False)

    finished: dict[str, list[dict]] = {}
    incomplete: dict[str, list[str]] = {}
    extra: dict[str, list[int]] = {}
    if "A" in conditions:
        # Deterministic, so one run is enough.
        finished["A"] = [run_checkers(claims, scopes, tables)]
        _write(out / "A-1.json", {"predictions": finished["A"][0]})
    for name in ("B", "C", "D"):
        if name not in conditions:
            continue
        assert client is not None
        for number in range(1, runs + 1):
            path = out / f"{name}-{number}.json"
            if name == "B":
                result = run_pipeline(labels, documentation_for, tables, client)
                _write(path, result)
                errors, predictions = result["provider_errors"], result["predictions"]
                extra.setdefault("B", []).append(result["extra_claims"])
            else:
                run = run_baseline(
                    baseline_claims(claims, scopes),
                    client=client,
                    model=model,
                    documentation_for=lambda d: documentation_for(d).text,
                    table_for=tables,
                    config=BaselineConfig(include_data=name == "D"),
                )
                run.write(path)
                errors, predictions = run.provider_errors, run.predictions
            if errors:
                incomplete.setdefault(name, []).extend(f"run {number}: {e}" for e in errors)
            finished.setdefault(name, []).append(predictions)

    # A condition with any lost run is left unscored instead of being averaged over fewer runs.
    usable = {k: v for k, v in finished.items() if k not in incomplete}
    common = most_common_verdict(labels)
    usable["E_always_confirmed"] = [constant_predictions(labels, VERDICTS[0])]
    usable["E_most_common"] = [constant_predictions(labels, common)]
    results = {
        "provenance": dict(provenance or {}),
        "model": model,
        "most_common_label": common,
        "incomplete": incomplete,
        "extra_claims": extra,
        "conditions": {
            k: {
                "summary": summarise(labels, v, scoring),
                "runs": [score(labels, r, scoring) for r in v],
            }
            for k, v in usable.items()
        },
        "comparisons": {
            f"A minus {k}": compare(labels, usable["A"], v, scoring)
            for k, v in usable.items()
            if "A" in usable and k in ("C", "D", "E_always_confirmed", "E_most_common")
        },
    }
    _write(out / "results.json", results)
    return results


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m datacard_auditor.verdict_eval")
    p.add_argument("--manifest", type=Path, required=True, help="benchmark manifest.json")
    p.add_argument("--conditions", default="A", help="comma-separated, from A, B, C, D")
    p.add_argument("--runs", type=int, default=3, help="repeats of B, C and D")
    p.add_argument("--scope-rule", choices=SCOPE_RULES, default="claim")
    p.add_argument("--scopes", type=Path, help="defaults to claim_scopes in the manifest")
    p.add_argument("--out", type=Path, help="defaults to evaluation/verdicts/<UTC time>")
    p.add_argument("--plan", action="store_true", help="show the size of a run and stop")
    p.add_argument("--live", action="store_true", help="allow calls to the configured model")
    p.add_argument("--allow-dirty", action="store_true", help="run with uncommitted code")
    return p


def _run(args: argparse.Namespace) -> int:
    conditions = [c.strip().upper() for c in args.conditions.split(",") if c.strip()]
    if not conditions or set(conditions) - set("ABCD") or args.runs < 1:
        raise RunError("choose conditions from A, B, C and D, and at least one run")
    # Checked first, so provisional labels stop the run before anything is computed.
    labels = [] if args.plan else load_labels(args.manifest)

    files = json.loads(args.manifest.read_text(encoding="utf-8"))["files"]
    claims = load_claims(ROOT / files["claims_corrected"]["path"])
    listed: dict[str, str] = {}
    if args.scope_rule == "claim":
        path = args.scopes or (
            ROOT / files["claim_scopes"]["path"] if "claim_scopes" in files else None
        )
        if path is None:
            raise RunError("the manifest lists no claim_scopes; pass --scopes")
        listed = load_scopes(path)
        unknown = listed.keys() - {c.claim_id for c in claims}
        if unknown:
            raise RunError(f"scopes name unknown claims: {sorted(unknown)[:5]}")
    scopes = {c.claim_id: scope_for(c.claim_id, listed, args.scope_rule) for c in claims}
    tables = TableSource(RAW)

    def documentation_for(dataset: str) -> Documentation:
        return read_documentation(dataset, CARDS)

    if args.plan:
        print(json.dumps(plan(claims, scopes, tables, documentation_for, args.runs), indent=1))
        return 0

    needs_model = bool(LLM_CONDITIONS & set(conditions))
    if needs_model and not args.live:
        raise RunError("conditions B, C and D call a model; add --live to allow that")
    dirty = bool(_git("status", "--porcelain"))
    commit = _git("rev-parse", "HEAD")
    if (dirty or not commit) and not args.allow_dirty:
        raise RunError("commit the code first, so the results can be traced to it")
    client, model = None, ""
    if needs_model:
        from datacard_auditor.llm.providers import build_client

        client = build_client()
        model = client.config.model

    started = datetime.now(UTC)
    out = args.out or OUT / started.strftime("%Y-%m-%dT%H%M%SZ")
    results = evaluate(
        claims=claims,
        labels=labels,
        scopes=scopes,
        tables=tables,
        documentation_for=documentation_for,
        conditions=conditions,
        out=out,
        client=client,
        model=model,
        runs=args.runs,
        provenance={
            "started": started.isoformat(timespec="seconds"),
            "commit": commit,
            "uncommitted_changes": dirty,
            "manifest": str(args.manifest),
            "scope_rule": args.scope_rule,
            "extract_prompt": EXTRACT_PROMPT_VERSION,
            "direct_prompt": DIRECT_PROMPT_VERSION,
        },
    )
    print(f"Saved to {out}")
    for name, condition in results["conditions"].items():
        s = condition["summary"]
        cells = ", ".join(f"{g} {s[g]['mean_accuracy']:.3f}" for g in s)
        print(f"{name}: {cells}")
    for name, errors in results["incomplete"].items():
        print(f"{name}: not scored, {len(errors)} provider failure(s)")
    return 1 if results["incomplete"] else 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return _run(args)
    except (
        RunError,
        ScopeError,
        SchemaError,
        CardError,
        ProvisionalLabelsError,
        ExtractionError,
        FileExistsError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


__all__ = ["RunError", "evaluate", "main", "plan", "run_checkers", "run_pipeline"]
