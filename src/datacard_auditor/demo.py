"""A small end-to-end demo that needs no model, key, download or network.

    python -m datacard_auditor.demo

The dataset and its documentation are made up, with some wrong claims planted in the text. The
claims come from ``demo/scripted-extraction.json``, written by hand to stand in for a model's
answer. Everything after that is the real pipeline: the same parsing, quote validation, checkers
and verdict rules as an audit of a real dataset. It shows how the tool works, not how accurate
it is.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from datacard_auditor._compat import UTC
from datacard_auditor.audit import audit_extracted_claims
from datacard_auditor.llm.types import Documentation, LlmMessage
from datacard_auditor.uploads import parse_csv_text

ROOT = Path(__file__).resolve().parents[2]
DEMO_DIR = ROOT / "demo"
PAGE_DATA = ROOT / "frontend/data/demo-run.json"
DATASET = "harbour-bikes"
#: Fixed so the saved page data is the same on every run.
MOMENT = datetime(2024, 7, 1, tzinfo=UTC)


class ScriptedClient:
    """Returns the hand-written extraction instead of calling a model."""

    def __init__(self, response: str) -> None:
        self._response = response

    def complete(self, messages: list[LlmMessage], *, max_tokens: int = 4000) -> str:
        return self._response


def run_demo(demo_dir: Path = DEMO_DIR) -> dict:
    """Audit the demo dataset and return what the demo page shows."""
    csv_text = (demo_dir / f"{DATASET}.csv").read_text(encoding="utf-8")
    documentation = (demo_dir / f"{DATASET}.md").read_text(encoding="utf-8")
    scripted = (demo_dir / "scripted-extraction.json").read_text(encoding="utf-8")
    table = parse_csv_text(csv_text, dataset=DATASET).table
    audit = audit_extracted_claims(
        Documentation(DATASET, documentation),
        table,
        client=ScriptedClient(scripted),
        claim_id_prefix="DEMO",
        evaluated_at=MOMENT,
    )
    return {
        "scripted_extraction": True,
        "dataset": DATASET,
        "rows": table.num_rows,
        "columns": [c.name for c in table.columns],
        "documentation": documentation,
        "csv": csv_text,
        "status": audit["status"],
        "rejected": audit["extraction"]["rejected"],
        "summary": audit["summary"],
        "claims": audit["claims"],
    }


def _print(result: dict) -> None:
    print(f"{result['dataset']}: {result['rows']} rows, {len(result['columns'])} columns")
    print("Claims are scripted; the checks and verdicts are real.\n")
    for claim in result["claims"]:
        print(f"{claim['verdict']:<14} {claim['quote']}")
        print(
            f"{'':<14} expected {claim['expected_value']}; found {claim['observed_value'] or '-'}"
        )
        print(f"{'':<14} {claim['reason']}\n")
    counts = ", ".join(f"{k} {v}" for k, v in result["summary"]["by_verdict"].items())
    print(f"{result['summary']['total']} claims: {counts}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m datacard_auditor.demo", description="Run the offline demo audit."
    )
    parser.add_argument(
        "--write", action="store_true", help="also refresh the data behind frontend/demo.html"
    )
    args = parser.parse_args(argv)
    result = run_demo()
    _print(result)
    if args.write:
        text = json.dumps(result, indent=1, ensure_ascii=False) + "\n"
        PAGE_DATA.write_text(text, encoding="utf-8", newline="\n")
        print(f"\nSaved {PAGE_DATA.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
