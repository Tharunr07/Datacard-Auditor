# extract-v3 Benchmark Preflight

Run plan and acceptance checklist for the definitive `extract-v3` evaluation. This document
authorises no run and records no result: the benchmark has **not** been executed, and it remains
**blocked** until the freeze conditions in §1 are met.

Related records: `docs/llm-evaluation-protocol.md` (normative), `docs/llm-evaluation-status.md`
(prior runs), `docs/gold-register-finalisation-log.md` (register audit).

## 1. Freeze conditions (all required before any run)

The register is **frozen** (`claims.csv` `0C9A6454…65F79B44`; see
`docs/gold-register-finalisation-log.md` §10). Each item below must still hold on the day of
the run; if any fails, the run is at best infrastructure-limited and must be reported as such.

| # | Condition | How to check |
|---|---|---|
| 1 | `CLM-0031` has a defensible disposition | gold quote matches the pinned card, or a reannotation decision is recorded with source evidence |
| 2 | `claims.csv` re-audited after any change | §8 counts recomputed from the file, not carried forward |
| 3 | Protocol §4 restated if totals changed | table, MVP count and ceiling match the file; suite green |
| 4 | `DEFAULT_MAX_CLAIMS` still clears the largest card | cap regression test green (`57 ≥ max`, margin 5 intact) |
| 5 | `PROMPT_VERSION == "extract-v3"`, `PROTOCOL_VERSION == "1.1"` | constants, rendered prompt, protocol §13 |

`CLM-0031` was the open item and is now resolved: its quote was repaired to the pinned
source's verbatim `~9–6` wording (`docs/clm-0031-evidence-review.md`), validated, and the
register re-audited to 258/258 reachable. Guessing was never used. The freeze conditions above
replace the old blocker; every recall figure is now computable without an unmatchable claim.

## 2. Register and manifest integrity checks

Run before any live call, against the frozen files:

- `claims.csv`: 258 rows, unique IDs, no scored aggregate parent, every `parent_claim_id`
  resolves to a manifest parent, every manifest child present exactly once.
- `claims.split-manifest.csv`: 146 rows across the 12 approved parents
  (`CLM-0012` 12, `CLM-0013` 11, `CLM-0052` 10, `CLM-0053` 6, `CLM-0065` 14, `CLM-0066` 19,
  `CLM-0067` 6, `CLM-0082` 10, `CLM-0091` 9, `CLM-0100` 13, `CLM-0105` 14, `CLM-0106` 22).
- `registry.csv` byte-identical to its recorded hash; card revisions pinned per dataset.
- Suite green, including the annotation-lineage, cap-regression, and duplicate-pair tests.

## 3. Version checks

| Identifier | Required value | Where recorded |
|---|---|---|
| `protocol_version` | `1.1` | result `protocol` block |
| `prompt_version` | `extract-v3` | result `protocol` block |
| `gen-v1`, `max_output_tokens=16384` | unchanged | `generation_configuration` |
| `transport-v1`, 60.0s interval | unchanged | `transport_configuration` |

## 4. Environment and command (for the future run — do not execute now)

```powershell
$env:DATACARD_LLM_MODEL = "<a model id you have verified; never defaulted>"
python -m datacard_auditor.llm.evaluate
```

- Credential comes from `DATACARD_LLM_API_KEY` only (name overridable via
  `DATACARD_LLM_API_KEY_ENV`). **Never print, log, or commit a key value** — record only the
  variable name. The result file records `credential_present`, never the secret.
- Both variables are required: the run aborts (exit 2, nothing written) unless
  `DATACARD_LLM_MODEL` **and** the credential variable are set. Verify presence without
  exposing values, e.g. in PowerShell:
  `[string]::IsNullOrEmpty($env:DATACARD_LLM_MODEL)`,
  `[string]::IsNullOrEmpty($env:DATACARD_LLM_API_KEY)` — both must be `False`, and neither
  value may appear in output, logs, or the report.
- Optional overrides: `--model`, `--out`, `--max-attempts` (default 3). Optional environment:
  `DATACARD_LLM_BASE_URL`, `DATACARD_LLM_API_STYLE`, `DATACARD_LLM_TIMEOUT`,
  `DATACARD_LLM_MAX_OUTPUT_TOKENS`, `DATACARD_LLM_MIN_REQUEST_INTERVAL`.
- Omit `--out` so the run lands in a fresh `evaluation/llm/<UTC-timestamp>/` directory.
- Exit codes: `0` completed · `1` run completed but refused to write (target occupied) ·
  `2` configuration/credential failure with nothing written.
- `--dry-run` exercises wiring only; its `null` metrics are not a result and must never be cited.

## 5. Coverage requirements

- 20 cards attempted; 19 in the primary set.
- `ddzyx/european-football-matches-top5` must be **refused** as corrupted
  (`refused_corrupted`), never scored — its 15 gold claims stay in the denominator per protocol.
- Per-card extraction is one request per card (`DEFAULT_MAX_CLAIMS = 57` advisory hint only;
  unenforced). Largest card holds 52 gold claims.

## 6. Retry, backoff and rate limits

- `max_attempts` 3 per dataset. Retryable: malformed JSON, empty response, transport/HTTP
  errors, retryable validation failures. **Not retried**: unsupported claim type, corrupted
  documentation.
- Lesson from prior runs: per-minute pacing (8,000 tokens/min) is resolved via transport-v1;
  the binding constraint was a 200,000 tokens/day quota, and `Retry-After` backoff is capped at
  75s while providers have asked for waits up to ~41 minutes. Start with a full daily budget;
  a run begun near-exhausted cannot complete and must be reported as quota-limited, not as a
  model measurement.

## 7. Artifact protection

- Fresh timestamped directory per run; an existing `extraction-results.json` is **never
  overwritten** (`EvaluationArtifactExistsError`, exit 1, nothing modified).
- Historical artifacts (`evaluation/llm/extraction-results.*`, oracle results) are read-only
  inputs to history, never edited or relabelled.

## 8. Metrics and denominators

Formulas unchanged (§7): `precision = M/E`, `recall = M/G`, eligible recall over MVP gold,
multiset matching on `(dataset, normalise(quote))`. Current denominators: **258 raw, 240 MVP**;
register-audit ceilings **258/258 raw, 240/240 MVP** now that `CLM-0031` is resolved. Report
per-type tables, the three failure counters separately, and the cap in force
(`max_claims_per_dataset: 57`).

## 9. Acceptance: definitive vs infrastructure-limited

A run is **definitive** only if all hold: freeze conditions (§1) met · all 20 cards attempted
with 19 completed-or-refused as specified · no malformed-output or quote-validation failures
beyond the expected `ddzyx` refusal · no unexplained missing cards · versions as in §3 · fresh
timestamped output · historical artifacts untouched · metrics computed by the unchanged formulas
· quota/retry conditions documented · matching exact, no fuzzy matching.

Anything less — quota exhaustion, missing cards, unexpected validation failures, version drift —
is **infrastructure-limited** and must be reported as such, with the limiting cause named. A run
is never called definitive merely because all cards were attempted.

No numerical success threshold is imposed: the protocol defines no passing score, and inventing
one would be prompt tuning by another name.

## 10. Post-run integrity and reproducibility

- Recompute `claims.csv` / manifest / `registry.csv` hashes; confirm historical artifacts
  byte-identical.
- Confirm the artifact's `protocol_version`, `prompt_version`, `model_identifier`,
  `gold_reference_modified: false`, and `extraction_configuration`.
- Audit every aggregate figure against `false_positive` / `false_negative` lists.
- Record the run in `docs/llm-evaluation-status.md` as a new entry; never edit prior entries.
