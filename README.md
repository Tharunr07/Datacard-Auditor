# DataCard Auditor

**Automated Verification of Dataset Documentation Against Underlying Data**

Datasets on public hubs carry a README describing their columns, row counts, ranges, and
quality caveats. Those descriptions are frequently wrong, stale, or absent, and nobody checks
them at scale. DataCard Auditor extracts the factual claims a publisher makes about a dataset,
then verifies each claim against the dataset itself and reports whether the description holds.

## Problem

A dataset's documentation is a set of checkable assertions:

> "100,000 rows sampled, 35 columns." · "No missing values." · "Date range 2000–2026."

Each is verifiable or falsifiable against the data. Today they are verified by hand, if at all,
so errors survive publication and propagate into every analysis built on the dataset.

The core difficulty is separating two jobs that must not be confused:

1. **Reading** what a publisher claims, from prose.
2. **Checking** whether the claim is true, against the data.

Reading is a language task. Checking is arithmetic. Conflating them lets a language model assert
that a dataset "looks correct" without ever inspecting it — which is precisely the failure this
project exists to catch.

## Architecture

```
Documentation → LLM claim extraction → structured Claim → deterministic checker → Outcome
                                                                                    ↓
                                            report ← verdict ← Outcome
```

| Stage | Responsibility |
|---|---|
| **Documentation** | The publisher's verbatim README, nothing else. |
| **LLM claim extraction** | Reads documentation only. Emits atomic, quoted `Claim` records. |
| **Structured Claim** | A validated record: type, verbatim quote, expected value, parameters. |
| **Deterministic checker** | Inspects the dataset. Calculates an observed value. Emits an `Outcome`. |
| **Outcome** | A measurement: expected value, observed value, and whether they agree. |
| **Verdict** | The single mapping from outcome to a four-valued judgement. |
| **Report** | Claims, outcomes, and verdicts for a dataset. |

### The LLM boundary

This boundary is architectural, not advisory. The LLM package is structurally prevented from
importing the checker or verdict packages, so it *cannot* see dataset rows, schema, statistics,
checker output, or verdicts. A test parses every module with `ast` and fails if any import crosses
that line.

| | LLM extraction | Deterministic checkers |
|---|---|---|
| Sees | documentation text | the dataset |
| Produces | `Claim` | `Outcome` |
| Decides | nothing about truth | nothing about meaning |

The model never emits `CONFIRMED`, `CONTRADICTED`, `AMBIGUOUS`, or `CANNOT_VERIFY`. Verification
is reached only through a checker that has actually inspected the data.

## Claim types

Seven MVP types are supported by the deterministic checkers:

| Claim type | Checker |
|---|---|
| row count | `row_count` |
| column presence/types | `column_schema` |
| missing values | `missing_values` |
| date range | `date_range` |
| class/group balance | `class_balance` |
| duplicates | `duplicates` |
| value range | `value_range` |

Five further types were added in taxonomy v1 to close gaps the pilot exposed: synthetic or
generated data, provenance or attribution, documentation presence, documentation integrity, and
derived value formula. See [`docs/claim-taxonomy-v1.md`](docs/claim-taxonomy-v1.md).

## Verdicts

Exactly four, decided in one place ([`verdict/mapping.py`](src/datacard_auditor/verdict/mapping.py)):

| Verdict | Meaning |
|---|---|
| `CONFIRMED` | The checker observed what the documentation stated. |
| `CONTRADICTED` | The checker observed something different. |
| `AMBIGUOUS` | The evidence does not settle the claim. |
| `CANNOT_VERIFY` | The claim cannot be adjudicated, and the reason is recorded. |

The mapping is deliberately conservative: a partial scan confirms nothing, an approximate claim
cannot be contradicted by strict comparison, and uncertainty defaults to `CANNOT_VERIFY` rather
than guessing.

## Repository layout

```
docs/                 protocols, taxonomy, annotation guidelines, evaluation status
pilot/
  cards/              20 dataset documentation transcriptions (verbatim publisher READMEs)
  annotations/        125 human-annotated gold claims, one file per dataset
  datasets/           download registry and provenance
  checks/             deterministic checker run output
  findings/           finding template
schemas/              JSON Schema for Claim and Verdict
src/datacard_auditor/
  schema/             Claim and Verdict models, taxonomy v1
  checkers/           deterministic checkers (one per MVP claim type)
  verdict/            outcome → verdict mapping
  download/           dataset retrieval
  llm/                extraction pipeline, provider adapter, evaluation harness
tests/                560 tests, no network or credentials required
evaluation/           oracle and live evaluation artifacts
```

## Installation

Requires Python 3.10 or newer. The core library has **no runtime dependencies**; the LLM adapter
uses the standard library only.

```bash
uv venv
uv pip install -e ".[dev]"
```

## Testing

```bash
pytest                                  # 560 tests
ruff check .
ruff format --check .
pre-commit run --all-files
```

The suite runs fully offline: the LLM provider's transport is stubbed, and no test requires an
API key or network access.

## LLM configuration

The extraction pipeline is optional. Verification against deterministic checkers works without
it. To run LLM extraction, set credentials in your **shell environment only**:

| Variable | Purpose |
|---|---|
| `DATACARD_LLM_API_KEY` | Provider credential. Read from the environment; never hardcoded, logged, or written to results. |
| `DATACARD_LLM_MODEL` | Model identifier. Required and never defaulted, so a request is never sent with an unverified identifier. |
| `DATACARD_LLM_BASE_URL` | API endpoint. |
| `DATACARD_LLM_MAX_OUTPUT_TOKENS` | Output budget per call. |
| `DATACARD_LLM_MIN_REQUEST_INTERVAL` | Minimum seconds between requests, to stay inside a provider's rate limit. |

A minimal authenticated connectivity check, which sends no dataset documentation:

```bash
python -m datacard_auditor.llm.connectivity
```

The full extraction evaluation:

```bash
python -m datacard_auditor.llm.evaluate
```

Each run writes to a fresh timestamped directory under `evaluation/llm/`, and an existing
`extraction-results.json` is never overwritten.

Credentials are never committed. `.env` files are gitignored, and results record only the *name*
of the credential variable, never its value. The provider adapter is tested against an explicit
test asserting no secret reaches `repr()`, log output, or a result file.

### Provider selection

The provider is chosen entirely by environment configuration; no provider name appears in the
code. Any OpenAI-compatible endpoint works:

```bash
export DATACARD_LLM_API_KEY="..."                    # provider credential
export DATACARD_LLM_MODEL="..."                      # a model id you have verified
export DATACARD_LLM_BASE_URL="https://host/v1"       # OpenAI-compatible endpoint
```

The request dialect is inferred from the configured host. OpenAI-compatible is the default and
Anthropic's Messages API is the exception, so a newly configured provider needs no code change.
Set `DATACARD_LLM_API_STYLE=anthropic` if a proxy requires the Messages API explicitly. If a
provider uses a differently named credential variable, point `DATACARD_LLM_API_KEY_ENV` at it.

## Evaluation methodology

LLM extraction quality is measured against the canonical gold register
([`pilot/annotations/claims.csv`](pilot/annotations/claims.csv)), currently **258** scored rows
after approved repairs and atomic splits. Its Phase 1 source was 125 human-annotated claims. The full protocol, including
matching rules, metric definitions, and retry accounting, is in
[`docs/llm-evaluation-protocol.md`](docs/llm-evaluation-protocol.md) and is versioned
(`protocol_version: 1.1`, `prompt_version: extract-v3`). Protocol 1.1 makes the **atomic claim** the
unit of evaluation, replacing Protocol 1.0's one-row-per-aggregate rule; the amendment and its
rationale are recorded in
[`docs/protocol-1.1-atomic-claims-amendment.md`](docs/protocol-1.1-atomic-claims-amendment.md).
The current register has **258 scored claims**: the Phase 1 source, less the approved removal of
`CLM-0103`, plus 146 atomic children from twelve approved splits.

Two points that are easy to misread:

**Recall is measured two ways.** Those figures describe the preserved Protocol 1.0/`extract-v1`
evaluation record: nineteen of its 125 gold claims predate the v1 taxonomy and sit
outside the seven MVP types the extraction prompt offers, so the model cannot legitimately emit
them. Raw recall therefore has a **ceiling of 106/125 = 0.848**, not 1.0. MVP-eligible recall
over the 106 reachable claims is reported alongside raw recall.

**Matching is multiset, not set-based.** Two gold pairs (`CLM-0023`/`CLM-0024`,
`CLM-0088`/`CLM-0089`) deliberately share one quote because compound statements were split into
atomic claims. Set-based matching collapses them and under-reports recall.

### Current evaluation status

**No valid model-quality benchmark has been completed. The most recent live LLM evaluation is
infrastructure-limited and must not be presented as one.** No defensible 19/19 measurement exists.

Two live runs are referred to in this repository, and only one left raw evidence:

| Run | Coverage | Raw artifact |
|---|---|---|
| Earlier, "7/19" | 7 of 19 cards completed | **None.** Overwritten by the later run. |
| Later, "4/19" | 4 of 19 cards completed | `evaluation/llm/extraction-results.json` and `.csv` |

The **4/19 run is the only live run with surviving raw evidence**, and every figure attributed to
it is read from that artifact: 4 of 19 primary cards completed, 16 failures (15 on the provider's
daily token quota, plus 1 expected corrupted-documentation refusal), 10 extracted claims and 0
matched, 125 unmatched gold claims, 30 retries, 3,304s elapsed. Its failure profile is entirely
quota; it records no `QuoteNotFoundError`, no `CompoundClaimError` and no truncated output.

The earlier **7/19 figures are documentary record only** — 12 failures, 77 extractions, 1 match.
They survive solely in committed documentation, are not present in the preserved artifact, and
cannot be audited against one. The 4/19 artifact does not contain them.

Two provider limits were diagnosed:

- **Per-minute (8,000 tokens/minute).** Resolved. Client-side request pacing
  (`transport_config_version: transport-v1`) eliminated minute-window rate-limit failures,
  taking them to zero.
- **Per-day (200,000 tokens/day).** **Unresolved and the binding constraint.** At ~2,900-token
  prompts, a single run consumes most of a day's allowance, so coverage depends heavily on how
  much of the day's budget is left when a run starts.

Results are now written per run to a timestamped directory and never overwrite an existing
artifact, so a reported figure stays auditable against the file that produced it. Note that
`evaluation/llm/` is gitignored, so those artifacts are local and not recoverable from git.

Full detail, including exact failure counts and how the two runs diverged, is in
[`docs/llm-evaluation-status.md`](docs/llm-evaluation-status.md).

Deterministic checking is unaffected: it depends on no provider and consumed no tokens.

## License

MIT. See [`LICENSE`](LICENSE).
