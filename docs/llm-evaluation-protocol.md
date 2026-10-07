# LLM extraction evaluation protocol

Version **1.0**. This document defines how LLM claim extraction is measured against the
Phase 1 gold annotations, so that a reported figure can be reproduced or challenged.

It defines *what is measured and how*. **This protocol contains no evaluation results.** Live
evaluations may be conducted using this protocol; their results are recorded separately in
evaluation artifacts and the evaluation status documentation. This protocol forbids reporting a
number that was not produced by a real model call.

## Contents

1. [What is being evaluated](#1-what-is-being-evaluated)
2. [Evaluation dataset](#2-evaluation-dataset)
3. [Primary extractable set: 19 cards](#3-primary-extractable-set-19-cards)
4. [Gold reference](#4-gold-reference)
5. [Claim matching](#5-claim-matching)
6. [Duplicate and compound claims](#6-duplicate-and-compound-claims)
7. [Metrics](#7-metrics)
8. [Failure metrics](#8-failure-metrics)
9. [Retry accounting](#9-retry-accounting)
10. [Per-claim-type metrics](#10-per-claim-type-metrics)
11. [Model identifier](#11-model-identifier)
12. [Evaluation date](#12-evaluation-date)
13. [Prompt and version identifiers](#13-prompt-and-version-identifiers)
14. [Extraction configuration](#14-extraction-configuration)
15. [Recording failed API calls](#15-recording-failed-api-calls)
16. [Reproducible storage](#16-reproducible-storage)
17. [Command](#17-command)
18. [Reporting rules](#18-reporting-rules)

## 1. What is being evaluated

Does an LLM, given only a dataset's published documentation, recover the same factual claims
that a human annotator recorded?

Extraction only. The evaluation deliberately excludes:

- **verification.** No deterministic checker runs. No claim from LLM output is turned into a
  verdict. Verdicts belong to the Phase 5 pipeline and consume checker outcomes, never LLM
  output.
- **finding generation.** Nothing is written to `pilot/findings/`.
- **the large audit.** This is a 20-card measurement, not a public sweep.

## 2. Evaluation dataset

The **20 Phase 1 card transcriptions** in `pilot/cards/`, each containing the publisher's
`README.md` verbatim at the revision recorded in `pilot/datasets/registry.csv`.

Only the fenced verbatim block is shown to the model. The generated provenance header around
it is auditor-authored and is **excluded**, so the model never sees text the publisher did not
write.

Reading from the existing cards rather than re-fetching keeps the evaluation reproducible and
avoids a second network dependency.

## 3. Primary extractable set: 19 cards

`ddzyx/european-football-matches-top5` is **refused** and excluded from the primary set.

Its documentation is mojibake (UTF-8 decoded as CP936): column names survive, all prose is
destroyed. `ClaimExtractor` detects this and refuses, because building claims on unreadable
text would produce claims nobody can check.

- `allow_corrupted` is **False** by default and must stay False for the primary evaluation.
- `refused_corrupted` is reported as its own metric, never folded into `invalid_responses`,
  because a refused dataset says nothing about model quality.
- Including it would require a separately reported, separately justified run. That is not this
  protocol.

**Primary set: 19 of 20.** Recall denominators are unaffected, because gold recall is computed
per claim type over all 125 gold claims.

## 4. Gold reference

`pilot/annotations/claims.csv` — the **125** manually annotated Phase 1 claims.

Read-only. Opened once, never written. The protocol asserts this in a test
(`test_gold_register_is_not_modified_by_the_evaluation`) and records
`gold_reference_modified: false` in every result file.

Gold claim types are the eight values present in that file:

| Gold claim type | Gold claims |
|---|---:|
| value range | 34 |
| non-mvp (outside MVP taxonomy) | 19 |
| class/group balance | 18 |
| column presence/types | 18 |
| row count | 16 |
| date range | 9 |
| missing values | 9 |
| duplicates | 2 |
| **Total** | **125** |

The 19 `non-mvp` gold claims are a known asymmetry. Phase 1 recorded them before the v1
taxonomy existed; under v1 they are `provenance or attribution`. The extraction prompt offers
only the seven MVP types and **rejects** anything else, so the model cannot legitimately
produce those 19. **Their ceiling on recall is therefore 106/125 = 0.848, not 1.0.**

Reported recall must be stated against that ceiling as well as against 1.0, so the gap is not
mistaken for model weakness.

## 5. Claim matching

An extracted claim matches a gold claim when:

1. the `dataset` is identical, **and**
2. `normalise(quote)` is identical.

`normalise` applies NFC, folds non-breaking space and typographic quotes to ASCII, and
collapses runs of whitespace. It does **not** repair encoding damage, so a corrupted quote
cannot be silently matched.

`claim_type`, `testability`, `expected_value` and `doc_location` are **not** part of matching.
A claim matched on quote but typed differently still counts as matched for precision and
recall; the type discrepancy is visible in the per-type table instead. This keeps the headline
metrics about *whether the assertion was found*, and reserves type accuracy for Section 10.

Matching is **one-to-one, as a multiset**, not set-based.

## 6. Duplicate and compound claims

Phase 1 split compound statements into atomic claims **while quoting the same sentence twice**.
Two pairs in the gold register share an identical `(dataset, quote)`:

- CLM-0023 and CLM-0024 — `**Size:** 100,000 rows sampled, 35 columns` (row count, then column count)
- CLM-0088 and CLM-0089 — `**16,106 rows across 2,643 filers**, ...` (row count, then group balance)

Set-based matching collapsed these pairs and under-reported recall as 123/125. Multiset
matching is therefore mandatory, and both pairs must be matchable by two separate extracted
claims quoting the same sentence with different types.

Consequence for the model: an atomic quote may legitimately back two claims. The prompt asks
for one assertion per claim, and the pipeline rejects a compound quote as
`CompoundClaimError`. A single extracted claim therefore matches **at most one** gold claim;
the second member of a pair is counted as a missed gold claim unless the model emits it too.

The model is not credited twice for one quote, and is not penalised for failing to split
compound statements it never split correctly — those failures surface as a false negative
against the second member of the pair.

## 7. Metrics

Let `G` = gold claims (125), `E` = extracted claims, `M` = matched pairs.

### Precision

```
precision = M / E        (0 when E = 0)
```

The fraction of extracted claims that correspond to a real gold claim. Penalises
over-generation, including fabricated quotes — though a fabricated quote is normally rejected
before scoring by `QuoteNotFoundError`, so it never reaches the numerator or denominator.

### Recall

```
recall = M / G        (0 when G = 0)
```

Also reported against the 106-claim MVP ceiling of Section 4.

### F1

```
f1 = 2 * precision * recall / (precision + recall)        (0 when both are 0)
```

Harmonic mean, so it is dominated by the weaker of the two. That is deliberate: an extractor
that emits one confident claim scores poorly, which is the correct signal.

### Reported precision, recall and F1 are `null` on a dry run

A dry run calls a stub and extracts nothing. Reporting `0.0` would be indistinguishable from
a model that failed completely, so the metric fields are `null` and `dry_run: true` is recorded.
A `null` is never a result.

## 8. Failure metrics

Three distinct counters, never merged:

| Metric | Definition | Recorded when |
|---|---|---|
| `unsupported_claim_types` | Extraction attempts rejected because the model emitted a claim type outside the seven MVP types | `UnsupportedClaimTypeError`. **Not retried** — a later attempt will not widen the taxonomy. |
| `invalid_responses` | Responses rejected as unusable: malformed JSON, empty body, non-verbatim quote, compound quote, unknown enum value, missing required parameter, inferred `config`/`split`, or any provider/transport failure | `MalformedOutputError`, `QuoteNotFoundError`, `CompoundClaimError`, `MissingParameterError`, `InferredScopeError`, `ProviderError` |
| `refused_corrupted` | Datasets refused before any call, because documentation is corrupted | `DocumentationCorruptedError` |

**Routing is by exception type, never by message wording.** `ClaimExtractor` records a
`FailureKind` on every result, so rewording a message cannot move a failure between buckets.
`tests/test_llm_failure_routing.py` pins this, including a case whose message deliberately
contains the words `corrupted`, `MVP taxonomy` and `unsupported` and must still be counted as
an invalid response.

A response that fails validation is rejected **whole**, not per claim. One fabricated quote
discards a batch of otherwise good claims, because a batch containing a fabricated quote has
unknown integrity.

`failed_datasets` additionally lists the dataset and the reason text for each failure.

## 9. Retry accounting

`retries` is `sum(max(0, attempts - 1))` over all datasets, where `attempts` counts provider
calls made for that dataset.

Retried: malformed JSON, empty response, provider transport failure, HTTP error, any
validation failure other than the non-retryable classes above.

Not retried: unsupported claim type, corrupted documentation.

Default `max_attempts` is **3** per dataset. Recorded in `extraction_configuration.max_attempts`.

## 10. Per-claim-type metrics

For each claim type `T`, over the union of gold and extracted types:

```
recall(T)    = matched gold claims of type T / gold claims of type T
precision(T) = extracted claims of type T that matched a gold claim of type T
               / extracted claims of type T
```

Both `gold` and `extracted` counts are reported alongside, and a `null` is used where the
denominator is zero — an undefined ratio is not `0.0`.

Precision is attributed to the type the **extractor** assigned, not the gold type, so a
mis-typed claim lowers the precision of the wrong bucket and shows up as a cross-type error.
Types present only in gold have `extracted: 0` and `precision: null`.

The per-type table is the diagnostic for systematic failure: a low-recall type indicates a
category the model under-finds, and a low-precision type indicates one it over-generates.

## 11. Model identifier

`model_identifier`, taken from `DATACARD_LLM_MODEL` or `--model`.

It is **never defaulted**. A missing model is a hard configuration error, so no request is
ever sent with an identifier nobody has verified. A model id that does not exist surfaces as an
HTTP error from the provider, recorded in `failed_datasets` with its status and body.

Credentials come from `DATACARD_LLM_API_KEY` only (overridable via
`DATACARD_LLM_API_KEY_ENV`). No key is hardcoded, logged, or persisted; the result file
records `credential_present`, never the secret.

The extraction is **not deterministic** (`extraction_configuration.nondeterministic: true`).
Repeat runs may differ. Figures are therefore single-run observations, not reproducible
constants, and any comparison between two models should account for that.

## 12. Evaluation date

`evaluation_date`, an ISO-8601 UTC timestamp recorded at run start
(`datetime.now(UTC).isoformat(timespec="seconds")`).

Because the underlying documentation is versioned, a result should also be tied to the card
revisions it used. Each extracted record carries `dataset_revision` from the card, so the
provenance of the input is recoverable per claim.

## 13. Prompt and version identifiers

| Identifier | Value | Meaning |
|---|---|---|
| `protocol_version` | `1.0` | This specification. |
| `prompt_version` | `extract-v1` | `PROMPT_VERSION`, bumped whenever `SYSTEM_PROMPT` or `build_user_prompt` changes. |

`prompt_version` identifies the prompt independently of the package version, so a result can
be tied to the exact prompt that produced it. Bump it in the same commit as any prompt change;
a recorded result whose prompt version does not match the current code is not comparable.

## 14. Extraction configuration

Recorded verbatim in every result file:

| Field | Value | Effect |
|---|---|---|
| `max_attempts` | 3 | Retries per dataset. |
| `max_claims_per_dataset` | 25 | Ceiling passed to the prompt. |
| `allow_corrupted_documentation` | `false` | Corrupted documentation refused. |
| `gold_csv` | `claims.csv` | Gold reference file name. |
| `cards_dir` | `cards` | Documentation source directory. |
| `nondeterministic` | `true` | Single-run figures only. |

## 15. Recording failed API calls

A failed call never aborts the run and never silently disappears.

- Provider transport failures, HTTP errors, and unusable payloads are raised as
  `ProviderError` by the adapter, carrying the status code and a truncated body.
- The pipeline retries retryable failures, then records the final error type and message.
- A dataset whose extraction ultimately fails is listed in `failed_datasets` with
  `{dataset, reason}` and increments exactly one of the Section 8 counters.
- Claims from datasets that succeeded are kept. Partial success is normal and is reported as
  counts, not as an all-or-nothing outcome.
- **A credential or configuration failure aborts before any call and writes nothing.** The
  command exits `2` and creates no result file, so a missing key can never produce a file that
  looks like a result.

## 16. Reproducible storage

```
evaluation/llm/extraction-results.json    protocol metadata, metrics, per-type, failures, records
evaluation/llm/extraction-results.csv     one row per extracted claim
```

The JSON `protocol` block is the reproducibility record and contains: `protocol_version`,
`specification`, `prompt_version`, `evaluation_date`, `model_identifier`, `dry_run`,
`uses_llm`, `generates_verdicts`, `uses_deterministic_checkers`, `evaluation_dataset`,
`primary_extractable_set`, `gold_reference`, `gold_reference_modified`, `matching_method`,
`corrupted_documentation_policy`, and `extraction_configuration`.

Alongside: `metrics`, `per_claim_type`, `failed_datasets`, `false_positive`,
`false_negative`, and per-claim `records`.

`false_positive` lists every extracted claim that matched nothing, with dataset and quote
prefix. `false_negative` lists every unmatched gold claim id. A reader can audit any aggregate
figure against these lists.

To reproduce a figure: re-run the command, then check that `prompt_version`,
`protocol_version`, `gold_reference`, and `extraction_configuration` are unchanged. Model
sampling is not seeded, so expect variation; treat differences within a few points as noise.

## 17. Command

```powershell
$env:DATACARD_LLM_API_KEY = "..."      # never committed
$env:DATACARD_LLM_MODEL = "..."        # a model id you have verified; no default
python -m datacard_auditor.llm.evaluate --out evaluation/llm
```

| Flag | Effect |
|---|---|
| `--model` | Override `DATACARD_LLM_MODEL`. |
| `--out` | Output directory. Default `evaluation/llm`. |
| `--max-attempts` | Retries per dataset. Default 3. |
| `--dry-run` | Stub client. Prints zeros, writes metrics as `null`, marks `dry_run: true`. |

Exit codes: `0` completed, `2` configuration or credential failure with nothing written.

The evaluation uses **no** API key when run under `--dry-run` or in the test suite. Tests stub
the provider transport, so the suite passes with no credential.

## 18. Reporting rules

1. **Never report a metric that was not produced by a model call.** No extrapolation from a
   dry run, no illustrative values.
2. **Always state the 106/125 MVP ceiling** alongside recall (Section 4).
3. **Always report the three failure counters separately** (Section 8).
4. **Never report a verdict derived from LLM output.** This protocol produces claims only.
5. **Always record the model identifier and prompt version** with any figure.
6. If a result file has `dry_run: true` or `null` metrics, it is not a result and must not be
   cited as one.
