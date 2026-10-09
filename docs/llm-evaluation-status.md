# LLM evaluation status

**Status: infrastructure-limited. No valid model-quality benchmark has been completed, and no
defensible 19/19 measurement exists.**

This document reports only what preserved evidence supports. Where an earlier run is described
below, it is labelled as documentary record, because its raw artifact no longer exists.

## 1. What evidence actually exists

Two live runs against Groq are referred to across this repository. Only one left raw evidence on
disk.

| Run | Coverage | Raw artifact |
|---|---|---|
| Earlier run, "7/19" | 7 of 19 cards completed | **None.** Overwritten by the later run. |
| Later run, "4/19" | 4 of 19 cards completed | `evaluation/llm/extraction-results.json` and `.csv` |

The later run is the **only live run with surviving raw evidence**, and every figure attributed to
it below is read directly from that artifact.

**The 4/19 artifact does not contain the 7/19 results.** An earlier version of this document
described the 7/19 run and cited this same file as its source; the two did not agree, because the
file was replaced after those numbers were written down. The discrepancy is corrected here rather
than left to mislead a reader of the artifact.

## 2. The preserved artifact: later run, 4 of 19

Model `openai/gpt-oss-120b` on Groq's OpenAI-compatible endpoint, prompt `extract-v1`, protocol
`1.0`, generation `gen-v1` (`max_output_tokens=16384`), transport `transport-v1`
(`min_request_interval_seconds=60.0`, Retry-After backoff enabled).

These identifiers are those recorded **in the artifact** and are not restated to match current
code. The repository has since moved to protocol `1.1` and prompt `extract-v3`, so this run is not
comparable with any future one (protocol §18 rules 11–13). No artifact has been modified to
reflect the current versions.
`evaluation_date` in the artifact: `2026-10-07T05:51:25+00:00`; artifact written at
`2026-10-07T06:46:28Z`, an elapsed **3,304s (55.1 min)**.

Every figure in this section comes from `evaluation/llm/extraction-results.json`.

| Measure | Value |
|---|---:|
| Primary cards completed | **4 of 19** |
| `failed_datasets` entries | **16** |
| Gold claims | 125 |
| Extracted claims | **10** |
| Matched claims | **0** |
| Unmatched gold claims | 125 |
| Retries | 30 |

Failure composition, as recorded in `failed_datasets`:

| Failure | Count |
|---|---:|
| Daily-quota 429 (tokens per day) | **15** |
| Corrupted-documentation refusal (`ddzyx`, expected) | **1** |
| `unsupported_claim_types` | 0 |
| `invalid_responses` | 15 |
| `refused_corrupted` | 1 |
| HTTP 413 | 0 |
| `QuoteNotFoundError` | 0 |
| `CompoundClaimError` | 0 |
| Malformed or truncated output | 0 |

Only `affnanation/medical-insurance-charges-dataset` yielded claims, all 10 of them unmatched. Its
ten quotes appear in `false_positive`; all 125 gold claims appear in `false_negative`. Per-type
precision and recall are `0.0` wherever a denominator exists and `null` where it does not.

The validation-failure classes are worth noting precisely because they are **absent**: this
artifact records no `QuoteNotFoundError`, no `CompoundClaimError`, and no malformed or truncated
output. Its failure profile is entirely provider quota plus the one expected refusal.

## 3. Earlier run, 7 of 19: documentary record only

**This run has no surviving raw artifact.** Its figures are not present in any file on disk and
cannot be audited against one. They are recorded here because committed documentation states
them: `docs/llm-evaluation-status.md` and `README.md` at commits `8d11449` and `c4a872c`.

As documented at the time: coverage 7 of 19 cards, **12 failed**, elapsed **2,566s (42.8 min)**;
of the 12 failures, 6 on the provider's daily token quota, 1 HTTP 413, 3 `QuoteNotFoundError`,
1 `CompoundClaimError`, 1 corrupted-documentation refusal, 0 minute-window 429s, 0 malformed or
truncated outputs; **77 extractions** and **1 match**; minute-window 429s had fallen from 7 to 0.

These figures are reported here as **historical documentation, not as measurements**. They are
not reconstructed, recomputed, or re-derived, and they are not present in the preserved
artifact. Treat them as a record of what was observed at the time, not as data anyone can now
verify.

### How the two runs diverged

`docs/llm-evaluation-status.md` was last written at `2026-10-07T05:44:18Z`. The preserved
artifact's run began at `2026-10-07T05:51:25Z`, about seven minutes later, and `write_report`
replaced the result files in place with no versioning. The 7/19 figures were written from that
run's console output before the artifact was overwritten, and the documentation was never
reconciled with the file it cited.

The fix is behavioural, not editorial: runs now write to a unique timestamped directory and
refuse to overwrite an existing `extraction-results.json`. See
[`llm-evaluation-protocol.md`](llm-evaluation-protocol.md) §16.

## 4. Both runs are quota-limited, not model measurements

The binding constraint on both runs was Groq's **200,000 tokens/day** limit for
`openai/gpt-oss-120b` on the free tier, not extraction quality.

- **Per-minute (8,000 tokens/minute).** Resolved. Client-side request pacing
  (`transport_config_version: transport-v1`) took minute-window 429s to zero.
- **Per-day (200,000 tokens/day).** Unresolved, and binding. The 4/19 artifact's 429 bodies show
  the organisation counter at `Used 199701, Limit 200000`: the run began with almost no daily
  budget left and could not complete the card set.
- **`Retry-After` backoff is capped at 75s**, while the provider asked for waits of up to 41
  minutes. Requests that a limit of that size would refuse cannot be rescued by backoff.

At roughly 2,900-token prompts plus reasoning-model completions, a full 19-card pass needs on the
order of 90,000–130,000 tokens. That fits a 200,000-token day only when the run starts with the
day largely unused and few responses fail validation, which is why coverage is so sensitive to
when a run begins.

**The scores from either run describe coverage and quote-alignment under throttling. They are not
evidence about the model's extraction ability, and must not be presented as a benchmark.** No
card-comparison or model-ranking claim can rest on 4 productive cards, or on 6 with 76 false
positives against 1 match.

## 5. What a defensible measurement requires

Reaching 19/19 under this unchanged protocol requires provider capacity, not a different
experiment:

- a higher Groq tier with a larger daily token allowance; or
- an explicitly narrowed card set, which would change the experiment's scope and must be recorded
  as such rather than presented as the primary evaluation.

The primary extractable set stays at 19 cards. Throttling, prompt, model, generation settings,
taxonomy, gold claims, matching rules, checkers, verdict mapping and metric definitions are
unchanged and are not proposed for change.

## 6. Evidence handling

- Raw artifacts are per-run and timestamped under `evaluation/llm/<UTC-timestamp>/`, and an
  existing `extraction-results.json` is never overwritten.
- `evaluation/llm/` is gitignored, so these artifacts are **local and not recoverable from git**.
  Preserving each run is the only durability available short of committing results.
- No credential appears in any artifact or in this documentation. Result files record only
  `credential_present`, the fact of a credential being configured.
- `pilot/annotations/claims.csv` and `pilot/datasets/registry.csv` are read-only inputs. The
  4/19 artifact records `gold_reference_modified: false`, and a test enforces it.

Deterministic checking is unaffected by any of this: it depends on no provider and consumed no
tokens.
