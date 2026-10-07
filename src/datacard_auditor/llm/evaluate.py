"""CLI for the extraction evaluation.

    python -m datacard_auditor.llm.evaluate --out evaluation/llm

Requires a credential in ``DATACARD_LLM_API_KEY`` and a model in ``DATACARD_LLM_MODEL``.
Without them the command exits 2 with an explanation. It never falls back to a stub, so a
missing credential cannot yield a plausible-looking score.

``--dry-run`` exercises the pipeline with a stub and reports zeros, explicitly marked
``dry_run`` in the output.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .evaluate_runner import ExtractionReport, run_evaluation, write_report
from .providers import ConfigurationError

DEFAULT_OUT = Path("evaluation/llm")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m datacard_auditor.llm.evaluate",
        description=(
            "Evaluate LLM claim extraction against the 125 gold annotations. "
            "Requires DATACARD_LLM_API_KEY and DATACARD_LLM_MODEL in the environment."
        ),
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output directory")
    parser.add_argument(
        "--model",
        default="",
        help="override the model id (otherwise DATACARD_LLM_MODEL is used)",
    )
    parser.add_argument("--max-attempts", type=int, default=3, help="retries per dataset")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="exercise the pipeline with a stub; reports zeros and is marked dry_run",
    )
    return parser


def _ratio(value: float) -> str:
    """Format a measured figure. ``None`` prints as ``n/a`` so it cannot read as ``0.0000``."""
    return "   n/a" if value is None else f"{value:.4f}"


def _print_report(report: ExtractionReport) -> None:
    print(f"provider     : {report.provider} ({report.provider_api_style})")
    print(f"model        : {report.model}")
    print(f"max_tokens   : {report.generation_config.get('max_output_tokens')}")
    print(f"dry run      : {report.dry_run}")
    print(f"gold claims  : {report.gold_total}")
    print(f"  MVP-eligible: {report.gold_mvp_total}")
    print(f"  outside MVP : {report.gold_non_mvp_total}")
    print(f"extracted    : {report.extracted_total}")
    print(f"matched      : {report.matched} (MVP-eligible {report.matched_mvp})")
    print(
        f"unmatched    : extracted {report.unmatched_extracted_count}, "
        f"gold {report.unmatched_gold_count}"
    )
    if report.dry_run:
        print("precision    :    n/a")
        print("recall (raw) :    n/a")
        print("recall (MVP) :    n/a")
        print("f1 (raw)     :    n/a")
        print("f1 (MVP)     :    n/a")
    else:
        print(f"precision    : {_ratio(report.precision)}")
        # Raw recall divides by a denominator the prompt cannot reach, so it is reported
        # alongside its own ceiling rather than as a score.
        print(f"recall (raw) : {_ratio(report.recall)}  ceiling {_ratio(report.recall_ceiling)}")
        print(f"recall (MVP) : {_ratio(report.recall_mvp)}")
        print(f"f1 (raw)     : {_ratio(report.f1)}")
        print(f"f1 (MVP)     : {_ratio(report.f1_mvp)}")
    print(f"invalid resp : {report.invalid_responses}")
    print(f"unsupported  : {report.unsupported_claim_types}")
    print(f"refused (corrupt doc): {report.refused_corrupted}")
    print(f"retries      : {report.retries}")
    print(f"failed ds    : {len(report.failed_datasets)}")
    if report.per_type:
        print("per claim type (p / r / f1; n/a = undefined denominator):")
        for claim_type, stats in report.per_type.items():
            marker = "" if stats["mvp_eligible"] else "  [outside MVP taxonomy]"
            print(
                f"   {claim_type:<34} gold={stats['gold']:>3} "
                f"extracted={stats['extracted']:>3} "
                f"p={_ratio(stats['precision'])} "
                f"r={_ratio(stats['recall'])} "
                f"f1={_ratio(stats['f1'])}{marker}"
            )


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        report = run_evaluation(
            dry_run=args.dry_run, max_attempts=args.max_attempts, model=args.model
        )
    except ConfigurationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        print(
            "No live evaluation was run and no metrics were produced. Set "
            "DATACARD_LLM_API_KEY and DATACARD_LLM_MODEL, or pass --dry-run to check "
            "wiring only.",
            file=sys.stderr,
        )
        return 2

    if args.dry_run:
        print("DRY RUN: no model was called; the figures below are zeros and are not results.")

    _print_report(report)
    json_path, csv_path = write_report(report, args.out)
    print(f"wrote {json_path}")
    print(f"wrote {csv_path}")
    return 0


__all__ = ["build_parser", "main"]


if __name__ == "__main__":
    sys.exit(main())
