# DataCard Auditor

**Automated Verification of Dataset Documentation Against Underlying Data**

Datasets on public hubs carry a README describing their columns, row counts, ranges, and
quality caveats. Those descriptions are frequently wrong, stale, or absent, and nobody checks
them at scale. DataCard Auditor extracts the factual claims a publisher makes about a dataset,
then verifies each claim against the dataset itself and reports whether the description holds.

**Status:** the checkers, extraction, CSV upload and reports work. For accuracy, and what has and has
not been measured, see [Evaluation status](#evaluation-status).

## Try it

This needs Python 3.10 or newer, and no key, download or network access once installed:

```bash
pip install -e .
python -m datacard_auditor.demo
```

It audits a small made-up dataset whose documentation has two wrong claims:

```
CONTRADICTED   `rentals` ranges from 0 to 200.
               expected 0..200; found 1
               contradicted_exact: an observed value conflicts with an exact claim | notes: examples: [214]
```

Here "found 1" means one value lies outside the stated range. The claims in the demo are written by
hand in place of a model's answer. The checks and verdicts are real.

To see the same audit as a web page, start the website and choose **Demo**:

```bash
python -m datacard_auditor.web
```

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

In an audit, the model never emits `CONFIRMED`, `CONTRADICTED`, `AMBIGUOUS`, or `CANNOT_VERIFY`.
Verification is reached only through a checker that has actually inspected the data. The one place a
model is asked for verdicts is the evaluation baseline, which exists to compare the two approaches.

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
demo/                 made-up dataset, documentation and scripted claims for the demo
frontend/             website: demo, CSV upload, audits and reports (no build step)
pilot/
  cards/              20 dataset documentation transcriptions (verbatim publisher READMEs)
  annotations/        gold claim register, one annotation file per dataset
  datasets/           download registry and provenance
  checks/             deterministic checker run output
  findings/           finding template
schemas/              JSON Schema for Claim and Verdict
scripts/              runs the comparison with asking an LLM directly
src/datacard_auditor/
  schema/             Claim and Verdict models, taxonomy v1
  checkers/           deterministic checkers (one per MVP claim type)
  verdict/            outcome → verdict mapping
  audit.py            extraction → checkers → verdicts
  uploads.py          CSV upload parsing; upload_reports.py writes the reports
  api/                local HTTP API used by the website
  llm/                extraction pipeline, provider adapter, extraction evaluation
  verdict_eval/       verdict scoring, the direct-LLM baseline and the results report
  download/           dataset retrieval
  demo.py             offline demo
tests/                test suite, no network or credentials required
evaluation/           benchmark versions, human review pack, evaluation artifacts
```

## Installation

Requires Python 3.10 or newer. The core library has **no runtime dependencies**; the LLM adapter
uses the standard library only.

With pip:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

With [uv](https://docs.astral.sh/uv/):

```bash
uv venv
uv pip install -e ".[dev]"
```

Auditing the registry datasets also needs the optional Hugging Face package,
`pip install -e ".[hf]"`, and a download step described in
[`docs/downloading-pilot-datasets.md`](docs/downloading-pilot-datasets.md). The demo and CSV upload
need neither.

## Using the website

One command starts the website and its API together, and opens it in your browser:

```bash
python -m datacard_auditor.web --ask-key
```

It asks for a model key without showing it, and forgets the key when it stops. Press Enter to go on
without one. On Windows you can double-click `scripts/start_website.cmd` instead.

- **Demo** needs no key.
- **Audit a CSV** checks your own file against its README and offers JSON and CSV reports. It needs
  both files and a model key. `--ask-key` uses OpenRouter; for another provider, set the
  [LLM settings](#llm-configuration) first. The model sees only the documentation.
- **Saved audits** lists every audit. Open one to see its results and download the report.
- **Benchmark datasets** checks the recorded claims for a downloaded registry dataset, without a model.

The website can also be served as plain files, for example on GitHub Pages. It then shows the demo,
the results and labelled sample data, but cannot run audits. `.github/workflows/pages.yml` publishes
it, only when started by hand and only after Pages is turned on in the repository settings.

The API listens only on your own computer. To run it alone, use `python -m datacard_auditor.api`.
Its routes are in
[`docs/backend-http-api.md`](docs/backend-http-api.md).

## Testing

```bash
pytest
ruff check .
ruff format --check .
pre-commit run --all-files
```

The suite runs fully offline: the LLM provider's transport is stubbed, and no test requires an
API key or network access. Tests that need downloaded datasets are skipped when those are absent.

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

Two configurations are known to work, and switching between them is a configuration change
with no source edit:

```bash
# Groq
export DATACARD_LLM_BASE_URL="https://api.groq.com/openai/v1"

# OpenRouter
export DATACARD_LLM_BASE_URL="https://openrouter.ai/api/v1"
```

`DATACARD_LLM_BASE_URL` defaults to `https://api.anthropic.com`, so setting only the key and
model targets Anthropic. Set it explicitly for every other provider. The request dialect is
inferred from the configured host — OpenAI-compatible is the default and Anthropic's Messages
API is the exception, so a newly configured provider needs no code change. Set
`DATACARD_LLM_API_STYLE=anthropic` if a proxy requires the Messages API explicitly. If a
provider uses a differently named credential variable, point `DATACARD_LLM_API_KEY_ENV` at it.

Each provider's model catalogue, quota, rate limits, and account-specific model access differ
and change over time, so a model id must be verified against your own account; nothing is
defaulted or substituted. See [`docs/operator-llm-setup.md`](docs/operator-llm-setup.md) for
the full operator procedure.

## Evaluation status

<!-- results:start -->
> **Provisional: no person has checked these labels. A script made them, so the figures show how often the tool agrees with that script. They are not a measured accuracy.**

DataCard Auditor agreed with the script on **130 of 134 claims (97.0%)**. The 95% interval, which allows for claims coming from the same dataset, is 91.1% to 100.0%.

| | All claims (134) | Column claims (108) | Other claims a checker can test (10) |
|---|---:|---:|---:|
| DataCard Auditor | 97.0% | 98.1% | 80.0% |
| Always answering Confirmed | 85.8% | 100.0% | 70.0% |
| Always giving the most common label | 85.8% | 100.0% | 70.0% |

Of the 3 claims labelled as contradicted, it found 2. It called 2 claims contradicted, and 2 of those calls match the label.

### What this does and does not show

- A person still has to check a random 40 of these labels. The result after that check replaces this one.
- An AI coding tool (opencode-agent) also judged these claims. It agreed with the script's label on 97.8% of 134. It could read this repository, so it may have seen the labels. This is a second machine opinion, not a review.
- 124 of the benchmark's claims are left out. They were flagged as unclear or had a known problem, and no person has settled them. The scored claims are the easier ones, so the score may be higher than on the full set.
- 108 of the scored claims are about columns. Always answering Confirmed does at least as well as the tool on those, so they say little about its skill.
- The checkers were built using these same datasets. The score does not show how the tool does on new ones.
- The comparison with asking an LLM directly has not been run.

### By claim type

| Claim type | Correct |
|---|---:|
| column presence/types | 106 of 108 |
| non-mvp (outside MVP taxonomy) | 11 of 11 |
| all other types together | 13 of 15 |
<!-- results:end -->

Still open:

| Question | Status |
|---|---|
| Do the scores hold on labels a person has checked? | **Not known yet.** A person still has to check 40 of the 134 labels. |
| Does the LLM find the claims in a dataset card? | **No valid result.** Past runs were cut short by provider limits; see below. |

- The review pack is in
  [`evaluation/benchmark/human-review-v1.1/`](evaluation/benchmark/human-review-v1.1/README.md).
- The design of the accuracy evaluation is in
  [`docs/evaluation-protocol-priority-6.md`](docs/evaluation-protocol-priority-6.md). Its command
  refuses to score labels that no person has reviewed or sampled, unless `--allow-provisional` is
  given. Every result made that way is marked provisional.
- On Windows, `scripts/compare_with_llm.ps1` runs the LLM comparison once the 40 labels are checked.
  It asks for an API key without showing or saving it, and sends nothing until you type `yes`. Your
  provider may charge for the run.

The checkers were developed on the same 20 datasets as the benchmark, so any future score will
describe familiar data unless it comes from new datasets.

## Extraction evaluation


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

### Extraction runs so far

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

## Author

Tharun R ([@Tharunr07](https://github.com/Tharunr07))

## License

MIT. See [`LICENSE`](LICENSE).
