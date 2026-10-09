# Gold register review repair log

**This is annotation maintenance, not model evaluation.** No LLM was called, no extraction was
run, and nothing here is a benchmark result or a statement about model quality. The only
artifact modified is the human-annotated claim register used as the evaluation reference.

## Date and time

- Applied: **2026-10-07T15:05:00Z**
- Source review: [`docs/gold-review-required-resolution.md`](gold-review-required-resolution.md)
- Source decisions: [`pilot/annotations/claims.review-resolution.csv`](../pilot/annotations/claims.review-resolution.csv)
- Prior pass: [`docs/gold-register-repair-log.md`](gold-register-repair-log.md) (32 mechanical repairs)

## Scope

Only the **5** claims classified `RESOLVABLE_CONTIGUOUS` with action `APPLY_QUOTE_REPAIR` were
modified. Explicitly **not** done:

- the **9** `NOT_CONTIGUOUS` claims: **untouched, still pending reannotation**
- the **3** `AMBIGUOUS` claims: **untouched, still pending an annotator decision**
- the **12** `REMOVE_UNREACHABLE` claims: **left in the register, still pending**
- no change to `extract-v1` (`PROMPT_VERSION`), protocol `1.0`, `gen-v1` / `16384`,
  `transport-v1` / `60.0`, the taxonomy, `normalise()`, `require_verbatim_quote()`, matching
  rules, checkers, verdict mapping, or metric definitions
- no change to `registry.csv`

## Pre-flight verification

Four gates, each re-checked against a fresh read of the cards rather than trusted from the
resolution file:

| Gate | Result |
|---|---|
| Exactly 5 `APPLY_QUOTE_REPAIR` rows, unique claim ids | pass |
| Each proposed quote passes the project's `require_verbatim_quote()` against its own card | 5/5 |
| Each stored quote **fails** `require_verbatim_quote()` (so each repair is real, not a no-op) | 5/5 |
| Each proposed quote is a byte-exact substring of **exactly one** card line (sliced from source, not retyped) | 5/5 |
| `dataset` / `claim_type` unchanged; resolution row matches the file | 5/5 |

Carrier lines confirmed during the write: `CLM-0055` → L57, `CLM-0081` → L108, `CLM-0094` → L49, `CLM-0095` → L48, `CLM-0102` → L52.

## File integrity

| File | SHA-256 |
|---|---|
| `pilot/annotations/claims.csv` **before** | `547eab6293537d78f0dc61778dceddd8c40ecacf96c79a279116a385e4ba8547` |
| `pilot/annotations/claims.csv` **after** | `4f81e9d975cb30fee29fa0bada9e02f71b16529c474090744683dbd6edeb1623` |
| `pilot/datasets/registry.csv` (unchanged) | `df1581fb651b31635b99bc3b75f7aed8a0cfa14295f4e92af3189e25553d48f0` |
| `evaluation/llm/extraction-results.json` (unchanged) | `e74543eb732504f3a01b11c3bfd9005b6de78940cc94778d1d96ec27bab82ada` |
| `evaluation/llm/extraction-results.csv` (unchanged) | `eaa9bc9889f5f3f4b44c0b50ce70cb2d093fac32ff9c6470db197c4bfbeacee0` |

Enforced in code during the write, not assumed afterwards:

- exactly **5 rows changed**
- every changed row differs in the **`quote` column only** — asserted column by column
- row count 125 → 125, header and column order identical, no row reordered
- the changed claim-id set is exactly the approved set: 0 unapproved rows touched, 0 approved missed

## Reachability, before and after

Computed with the project's own `normalise()` and the `' / '`-elision rule from
`require_verbatim_quote()`, exactly as protocol §5 defines matching. **The matching algorithm
was not altered.**

| Measure | Before this change | After | Expected | Match |
|---|---:|---:|---:|:--:|
| Quotes accepted by `require_verbatim_quote()` | 96 / 125 | **101 / 125** | — | — |
| Raw reachable | 96 / 125 = 0.7680 | **101 / 125 = 0.8080** | 101 / 125 = 0.8080 | yes |
| MVP-eligible reachable | 85 / 106 = 0.8019 | **89 / 106 = 0.8396** | 89 / 106 = 0.8396 | yes |
| **MVP recall ceiling** | **0.8019** | **0.8396** | 0.8396 | yes |

Both projections matched exactly, so no discrepancy investigation was required. Regressions: **0** — no claim became unreachable as a side effect.

Cumulative across both repair passes: **37** claims moved from unreachable to reachable (32 mechanical + 5 resolvable-contiguous), taking raw reachability from 64/125 to 101/125 and
the MVP ceiling from 0.5472 to 0.8396.

**These ceilings are properties of the gold register, not of any model.** They are not model
scores and must not be reported as such.

## The 5 repaired claims

Claim type, dataset, and every parameter (`doc_location`, `testability`,
`applicable_checker`, `referenced_column`, `expected_value`, `notes`) are unchanged in all 5.
Only the quote/span representation was corrected.

### CLM-0055 — value range

- **Dataset / card**: `dhyann2815/india-crop-yield-prediction`
- **Claim text** (`expected_value`): `31 named values`
- **Original quote**: `States Covered: Andhra Pradesh, Arunachal Pradesh, ... West Bengal`
- **Corrected quote**: `Andhra Pradesh, Arunachal Pradesh, Assam, Bihar, Chhattisgarh, Delhi, Goa, Gujarat, Haryana, Himachal Pradesh, Jammu and Kashmir, Jharkhand, Karnataka, Kerala, Madhya Pradesh, Maharashtra, Manipur, Meghalaya, Mizoram, Nagaland, Odisha, Puducherry, Punjab, Rajasthan, Sikkim, Tamil Nadu, Telangana, Tripura, Uttar Pradesh, Uttarakhand, West Bengal`
- **Source evidence**: card line 57 of `dhyann2815/india-crop-yield-prediction`
- **Reason**: card line 57 lists all 31 states on ONE physical line; the '...' elipsis gold used was unnecessary
- **Validation**: `require_verbatim_quote()` **PASS**; span is a byte-exact contiguous substring of one card line
- **Type / parameters**: unchanged

### CLM-0081 — non-mvp (outside MVP taxonomy)

- **Dataset / card**: `AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset`
- **Claim text** (`expected_value`): `n/a`
- **Original quote**: `String Formatting: Raw metrics contain local visual formatting such as commas (`11,257`), currency tags, and trailing percentages (`11%`). Users will need to strip these symbols when casting fields to floats or integers.`
- **Corrected quote**: `* **String Formatting:** Raw metrics contain local visual formatting such as commas (`11,257`), currency tags (`₹`), and trailing percentages (`11%`). Users will need to strip these symbols when casting fields to floats or integers for analysis.`
- **Source evidence**: card line 108 of `AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset`
- **Reason**: card line 108 carries the whole String Formatting bullet on one line; gold dropped the `₹` currency tag and truncated 'for analysis'
- **Validation**: `require_verbatim_quote()` **PASS**; span is a byte-exact contiguous substring of one card line
- **Type / parameters**: unchanged

### CLM-0094 — missing values

- **Dataset / card**: `SAMPOQ/supply-chain-10k`
- **Claim text** (`expected_value`): `0 missing`
- **Original quote**: `filing_date \| date \| ... Never empty - this is the column the snapshot is cut on, and rows without a filing on record are not published.`
- **Corrected quote**: `Never empty — this is the column the snapshot is cut on, and rows without a filing on record are not published.`
- **Source evidence**: card line 49 of `SAMPOQ/supply-chain-10k`
- **Reason**: the missing-values assertion is a contiguous tail of the filing_date cell; gold used '...' to skip the cell's opening sentence
- **Validation**: `require_verbatim_quote()` **PASS**; span is a byte-exact contiguous substring of one card line
- **Type / parameters**: unchanged

### CLM-0095 — missing values

- **Dataset / card**: `SAMPOQ/supply-chain-10k`
- **Claim text** (`expected_value`): `partially empty by design`
- **Original quote**: `related_ticker \| ... empty when it does not (common for private and foreign counterparties). An empty value means unresolved, never absent.`
- **Corrected quote**: `empty when it does not (common for private and foreign counterparties). An empty value means unresolved, never absent.`
- **Source evidence**: card line 48 of `SAMPOQ/supply-chain-10k`
- **Reason**: the assertion is a contiguous tail of the related_ticker cell; gold used '...' to skip the cell's opening clause
- **Validation**: `require_verbatim_quote()` **PASS**; span is a byte-exact contiguous substring of one card line
- **Type / parameters**: unchanged

### CLM-0102 — date range

- **Dataset / card**: `ddzyx/european-football-matches-top5`
- **Claim text** (`expected_value`): `ISO 8601 UTC`
- **Original quote**: ``date` \| String \| ... ISO 8601 UTC`
- **Corrected quote**: ``date` \| String \| 比赛开赛时间（ISO 8601 UTC）`
- **Source evidence**: card line 52 of `ddzyx/european-football-matches-top5`
- **Reason**: the whole date cell is contiguous; gold used '...' to elide the CJK description text. NOTE: this card is refused as corrupted, so the claim is inert for the primary set
- **Validation**: `require_verbatim_quote()` **PASS**; span is a byte-exact contiguous substring of one card line
- **Type / parameters**: unchanged

## Repair classes

| Class | Claims |
|---|---:|
| Ellipsis removed because the full text was contiguous | 5 |
| **Total** | **5** |

In all five the documentation already carried the complete assertion on a single line; the
stored quote had abbreviated it. Each repair restores the publisher's own text and adds no
wording of the auditor's.

## One repair is inert

`CLM-0102` belongs to `ddzyx/european-football-matches-top5`, the card protocol §3 refuses as
mojibake. Its span is valid and the claim is now reachable in principle, but the extractor never
processes that card, so this repair changes no evaluation score. It is recorded for
consistency of the register, not for effect.

## The remaining 24 annotation decisions

| Pending | Claims | Status |
|---|---:|---|
| `NOT_CONTIGUOUS` (this queue) | 9 | unmodified; faithful fix is reannotation, one claim per card line or table row |
| `AMBIGUOUS` (this queue) | 3 | unmodified; each needs an annotator judgement |
| `REMOVE_UNREACHABLE` | 12 | still present; awaiting reannotation or removal |

All 24 verified byte-identical to their pre-task quotes. **24 gold claims still cannot be
matched by any model output.**

## Verification performed

| Check | Result |
|---|---|
| `pytest` | 656 passed |
| `ruff check .` | all checks passed |
| `ruff format --check .` | 65 files already formatted |
| `pre-commit run --all-files` | all 9 hooks passed |
| Live API calls made | none |
| Credential requested, read, printed or used | none |
| `registry.csv` | unchanged |
| `evaluation/llm/` artifacts | unchanged byte-for-byte |
| Frozen configuration | `extract-v1`, `1.0`, `gen-v1`/`16384`, `transport-v1`/`60.0` all unchanged |
| Committed or pushed | nothing |

## Next step

The register is closer to ready but **not ready for the definitive 19/19 run**. 24 gold claims
remain unmatchable. The 9 `NOT_CONTIGUOUS` and 12 `REMOVE_UNREACHABLE` claims need
reannotation decisions, and the 3 `AMBIGUOUS` claims need annotator judgement — most sharply
`CLM-0031`, where the card and the gold register disagree about a number. Resolve all three
queues, re-run the audit for the final ceiling, record it in protocol §4, and only then run
the primary evaluation on a fresh daily quota.
