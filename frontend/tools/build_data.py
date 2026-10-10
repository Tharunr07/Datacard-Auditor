"""Derive frontend data files from repository artifacts. Nothing here is invented.

Reads (all committed, all read-only):
- pilot/annotations/claims.csv          -> register.json (counts, per-type, per-dataset)
- pilot/datasets/registry.csv           -> datasets list (id, platform, format, license, revision)
- evaluation/oracle/results.csv         -> oracle-sample.json (real deterministic findings)
- src constants (imported, not copied)  -> methodology.json (frozen versions, cap, categories)

Run from the repository root:
    .venv/Scripts/python.exe frontend/tools/build_data.py
The pytest suite re-derives the same figures and fails if the JSON drifts.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from datacard_auditor.llm.evaluate_runner import PROTOCOL_VERSION  # noqa: E402
from datacard_auditor.llm.prompt import DEFAULT_MAX_CLAIMS, PROMPT_VERSION  # noqa: E402
from datacard_auditor.llm.providers import (  # noqa: E402
    DEFAULT_MAX_OUTPUT_TOKENS,
    DEFAULT_MIN_REQUEST_INTERVAL,
    GENERATION_CONFIG_VERSION,
    TRANSPORT_CONFIG_VERSION,
)
from datacard_auditor.schema.taxonomy import MVP_TYPES, migrate_legacy_type  # noqa: E402

OUT = ROOT / "frontend" / "data"
OUT.mkdir(parents=True, exist_ok=True)

claims = list(csv.DictReader((ROOT / "pilot/annotations/claims.csv").open(encoding="utf-8")))
registry = list(csv.DictReader((ROOT / "pilot/datasets/registry.csv").open(encoding="utf-8")))


def is_mvp(row: dict) -> bool:
    return migrate_legacy_type(row["claim_type"]) in MVP_TYPES


mvp = [c for c in claims if is_mvp(c)]
per_type = Counter(c["claim_type"] for c in claims)
per_dataset = Counter(c["dataset"] for c in claims)

register = {
    "generated_from": "pilot/annotations/claims.csv + pilot/datasets/registry.csv",
    "total": len(claims),
    "mvp": len(mvp),
    "non_mvp": len(claims) - len(mvp),
    "children": sum(1 for c in claims if c.get("parent_claim_id")),
    "by_type": dict(sorted(per_type.items(), key=lambda kv: -kv[1])),
    "by_dataset": dict(sorted(per_dataset.items(), key=lambda kv: -kv[1])),
    "largest_per_card": max(per_dataset.values()),
    "datasets": [
        {
            "id": r["dataset_name"],
            "platform": r["platform"],
            "format": r["format"],
            "license": r["license"],
            "revision": r["dataset_revision"],
            "claims": per_dataset.get(r["dataset_name"], 0),
        }
        for r in registry
    ],
}
(OUT / "register.json").write_text(
    json.dumps(register, indent=2) + "\n", encoding="utf-8", newline="\n"
)

methodology = {
    "protocol_version": PROTOCOL_VERSION,
    "prompt_version": PROMPT_VERSION,
    "generation_config_version": GENERATION_CONFIG_VERSION,
    "transport_config_version": TRANSPORT_CONFIG_VERSION,
    "max_output_tokens": DEFAULT_MAX_OUTPUT_TOKENS,
    "min_request_interval_seconds": DEFAULT_MIN_REQUEST_INTERVAL,
    "max_claims_per_dataset": DEFAULT_MAX_CLAIMS,
    "max_claims_margin_note": "advisory output-size hint only; never enforced (protocol 6.9)",
    "verdicts": ["CONFIRMED", "CONTRADICTED", "AMBIGUOUS", "CANNOT_VERIFY"],
    "failure_kinds": ["invalid_response", "unsupported_claim_type", "corrupted_documentation"],
    "report_files": ["extraction-results.json", "extraction-results.csv"],
    "mvp_claim_types": sorted(t.value for t in MVP_TYPES),
}
(OUT / "methodology.json").write_text(
    json.dumps(methodology, indent=2) + "\n", encoding="utf-8", newline="\n"
)

# A small, real sample of deterministic checker findings from the committed oracle run.
# Presented in the UI as repository records, never as the outcome of a mock audit.
oracle = list(csv.DictReader((ROOT / "evaluation/oracle/results.csv").open(encoding="utf-8")))
wanted = {
    "CLM-0027",
    "CLM-0049",
    "CLM-0092",
    "CLM-0093",
    "CLM-0112",
    "CLM-0025",
    "CLM-0058",
    "CLM-0061",
    "CLM-0104",
    "CLM-0118",
}
sample = [
    {
        k: r[k]
        for k in (
            "dataset",
            "claim_id",
            "claim_type",
            "expected_value",
            "checker",
            "checker_outcome",
            "verdict",
            "observed_value",
            "evidence",
        )
        if k in r
    }
    for r in oracle
    if r["claim_id"] in wanted
]
assert len(sample) == len(wanted), f"oracle sample incomplete: {len(sample)}/{len(wanted)}"
(OUT / "oracle-sample.json").write_text(
    json.dumps(
        {
            "source": "evaluation/oracle/results.csv (committed deterministic run)",
            "records": sample,
        },
        indent=2,
    )
    + "\n",
    encoding="utf-8",
)

print(f"register.json: {len(claims)} claims, {len(mvp)} MVP")
print(f"methodology.json: protocol {PROTOCOL_VERSION}, prompt {PROMPT_VERSION}")
print(f"oracle-sample.json: {len(sample)} records")
