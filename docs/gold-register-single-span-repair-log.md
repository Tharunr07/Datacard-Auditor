# Gold register single-span repair log

**This is gold-register maintenance, not model evaluation.** No LLM was called, no extraction
was run, and nothing here is a benchmark result or a statement about model quality. The only
artifact modified is the human-annotated claim register used as the evaluation reference.

## Date and time

- Applied: **2026-10-07T16:05:00Z**
- Source review: [`docs/gold-register-noncontiguous-resolution.md`](gold-register-noncontiguous-resolution.md)
- Source proposals: [`pilot/annotations/claims.noncontiguous-proposals.csv`](../pilot/annotations/claims.noncontiguous-proposals.csv)

## Scope

Three claims, resolved as `REANNOTATE_SINGLE`. The gold claim count is unchanged at **125**.
Explicitly **not** done:

- the **6 `SPLIT_CLAIM`** proposals: **not applied**, see §6
- the **12 `REMOVE_UNREACHABLE`** claims: **untouched, still pending**
- the **3 `AMBIGUOUS`** claims (`CLM-0011`, `CLM-0031`, `CLM-0076`): **untouched**
- no change to protocol §4 or any documented ceiling
- no change to `extract-v1` (`PROMPT_VERSION`), `gen-v1` / `16384`, `transport-v1` / `60.0`,
  the taxonomy, `normalise()`, `require_verbatim_quote()`, matching rules, checkers, verdict
  mapping, or metric definitions
- no change to `registry.csv`

## Two earlier proposals were rejected before application

The non-contiguous review proposed three spans. Two were **rejected at pre-flight** because
applying them would have narrowed the claims — the exact outcome this work exists to prevent.
Both were replaced with fuller spans that pass the same validator.

| Claim | Rejected span dropped | Why rejected | Replacement |
|---|---|---|---|
| `CLM-0099` | `Extraction is automated.` | That sentence is documented verbatim on card L71 and is the claim's headline fact — it discloses LLM-based extraction, which is the entire purpose of a `provenance or attribution` claim. The shortened span kept only the follow-on sentence, so the claim would have asserted less than the documentation states. | The full documented bullet, label included |
| `CLM-0101` | `` `result` `` and `String` | The claim is a `value range` **on column `result`**. Without the column name in the quote, the span no longer says which column the three values belong to, so the claim would have become uncheckable against its own `referenced_column`. | The full L61 cell interior |

Content-token accounting confirmed the rejection: the shortened `CLM-0099` lost 2 of gold's 25
content tokens (`extraction`, `automated`); the shortened `CLM-0101` lost both of gold's 2
(`result`, `string`). The applied spans lose **none**.

## Validation method

Wrapped sentences were validated with **`normalise()` semantics, not raw byte-substring
testing**. This matters: `CLM-0071` and `CLM-0099` are single sentences that the card wraps
across two and three lines respectively, and the card holds a **newline** at each wrap. A span
crossing a wrap therefore cannot be byte-identical to the card without inserting a character
the card does not contain. `normalise()` collapses newlines to spaces, and that is the
project's own definition of a verbatim span — it is what `require_verbatim_quote()` compares.

Each applied span was:

1. **sliced from the card programmatically**, never retyped, so no wording could drift;
2. **validated with the project's `require_verbatim_quote()`** against its own card — 3/3 PASS;
3. **confirmed equal to a normalised run of consecutive card lines** — 3/3 PASS;
4. **token-checked against the previous gold quote** — 0 content tokens lost, 3/3.

## File integrity

| File | SHA-256 |
|---|---|
| `pilot/annotations/claims.csv` **before** | `4f81e9d975cb30fee29fa0bada9e02f71b16529c474090744683dbd6edeb1623` |
| `pilot/annotations/claims.csv` **after** | `5a928ac265b5d80c5a5e15bfa400ff7b23b6d4fb6e4aefaac099d6fa48e86303` |
| `pilot/datasets/registry.csv` (unchanged) | `df1581fb651b31635b99bc3b75f7aed8a0cfa14295f4e92af3189e25553d48f0` |
| `evaluation/llm/extraction-results.json` (unchanged) | `e74543eb732504f3a01b11c3bfd9005b6de78940cc94778d1d96ec27bab82ada` |
| `evaluation/llm/extraction-results.csv` (unchanged) | `eaa9bc9889f5f3f4b44c0b50ce70cb2d093fac32ff9c6470db197c4bfbeacee0` |

Enforced in code during the write, asserted rather than assumed afterwards:

- exactly **3 rows changed**
- every changed row differs in the **`quote` column only** — checked column by column
- **125 rows** before and after; header and column order identical; no row reordered
- no claim id, claim type, or parameter altered
- no semantic narrowing: each applied span retains every content token of the previous quote

## The three repairs

Claim type, dataset, and every parameter (`doc_location`, `testability`,
`applicable_checker`, `referenced_column`, `expected_value`, `notes`) are unchanged in all 3.

### CLM-0071 — class/group balance

- **Dataset / card**: `AkshayKarthick/india-weather-air-quality`
- **Claim text** (`expected_value`): `O3 on 90.1% of days`
- **Original quote**: `CAMS is known to overestimate surface ozone over India, so O3 is the dominant pollutant on 90.1% of days in `india_aqi``
- **Corrected quote**: `CAMS is known to overestimate surface ozone over India, so O₃ is the dominant pollutant on 90.1% of days in `india_aqi``
- **Source evidence**: card lines 129-130 (one wrapped sentence)
- **Why meaning is preserved**: mechanical glyph repair. The card writes `O₃` with
  subscript three (U+2083); gold wrote ASCII `O3`. `normalise()` deliberately does not
  fold glyph families, so the two could never compare equal. Every one of gold's 12
  content tokens is retained, and the asserted figure (90.1% of days in `india_aqi`) is
  unchanged. The card's line wrap is what made the span look non-contiguous; under
  `normalise()` it was already one sentence.
- **Validation**: `require_verbatim_quote()` **PASS**; span equals a normalised run of the
  card lines; **0 content tokens lost**
- **Type / parameters**: unchanged

### CLM-0099 — non-mvp (outside MVP taxonomy)

- **Dataset / card**: `SAMPOQ/supply-chain-10k`
- **Claim text** (`expected_value`): `n/a`
- **Original quote**: `Extraction is automated. Relationships are read out of filing text by a language model, not by a human analyst. The dataset is auditable - every row names its source document - rather than audited.`
- **Corrected quote**: `- **Extraction is automated.** Relationships are read out of filing text by a language model, not by a human analyst. The dataset is auditable — every row names its source document — rather than audited.`
- **Source evidence**: card lines 71-73 (one wrapped bullet)
- **Why meaning is preserved**: the span is the **entire documented bullet**, from
  `- **Extraction is automated.**` through `rather than audited.` Gold asserted both
  sentences; all 25 of gold's content tokens are retained. Two glyph corrections were
  required: gold replaced the card's em dashes (U+2014) with ASCII hyphens, and
  omitted the `- **...**` bullet marker. Both are restored from the card.
- **Validation**: `require_verbatim_quote()` **PASS**; span equals a normalised run of the
  card lines; **0 content tokens lost**
- **Type / parameters**: unchanged

### CLM-0101 — value range

- **Dataset / card**: `ddzyx/european-football-matches-top5`
- **Claim text** (`expected_value`): `{H, D, A}`
- **Original quote**: ``result` \| String \| ... `H`: , `D`: , `A`: `
- **Corrected quote**: ``result` \| String \| 赛果方向（`H`: 主胜, `D`: 平局, `A`: 客胜）`
- **Source evidence**: card line 61, full table cell interior
- **Why meaning is preserved**: the span is the **full table cell interior** for the
  `result` column: name, type, and the documented value description with all three
  enumerated values. Gold's 2 content tokens are retained; the shortened proposal
  would have lost both.
- **Validation**: `require_verbatim_quote()` **PASS**; span equals a normalised run of the
  card lines; **0 content tokens lost**
- **Type / parameters**: unchanged

## Reachability, before and after

Computed with the project's own `normalise()` and the `' / '`-elision rule from
`require_verbatim_quote()`, exactly as protocol §5 defines matching. **The matching algorithm
was not altered.**

| Measure | Before | After | Expected | Match |
|---|---:|---:|---:|:--:|
| Quotes accepted by `require_verbatim_quote()` | 96 / 125 | **104 / 125** | — | — |
| Raw reachable | 101 / 125 = 0.8080 | **104 / 125 = 0.8320** | 104 / 125 = 0.8320 | yes |
| MVP-eligible reachable | 89 / 106 = 0.8396 | **91 / 106 = 0.8585** | 91 / 106 = 0.8585 | yes |
| **MVP recall ceiling** | **0.8396** | **0.8585** | 0.8585 | yes |

Both projections matched exactly, so no discrepancy investigation was required.
Newly reachable: **3**. Regressions: **0**.

**These ceilings are properties of the gold register, not of any model.** They are not model
scores and must not be reported as such. Protocol §4's documented `106/125 = 0.848` and the
README's statement of it are **deliberately unchanged**; reconciling them with the measured
reachability is deferred until every remaining queue is resolved.

## The six SPLIT_CLAIM proposals remain unapplied

All six are present in `claims.csv` with their original quotes, byte-identical:

```
CLM-0012 CLM-0052 CLM-0053 CLM-0067 CLM-0082 CLM-0100
```

They remain unapplied because applying them changes the gold count (125 → 176) and therefore
protocol §4's documented totals and the `106/125 = 0.848` recall ceiling, which at least 13
test assertions across 6 files pin. Amending protocol 1.0 is out of scope for this pass.

The **12 `REMOVE_UNREACHABLE`** claims also remain present and unmodified:

```
CLM-0013 CLM-0022 CLM-0033 CLM-0034 CLM-0065 CLM-0066 CLM-0087 CLM-0091 CLM-0103 CLM-0105 CLM-0106 CLM-0125
```

and the **3 `AMBIGUOUS`** claims (`CLM-0011`, `CLM-0031`, `CLM-0076`) are untouched.
21 gold claims still cannot be matched by any model output.

## Verification performed

| Check | Result |
|---|---|
| `pytest` | 656 passed |
| `ruff check .` | all checks passed |
| `ruff format --check .` | 67 files already formatted |
| `pre-commit run --all-files` | all 9 hooks passed |
| Applied spans validated by `require_verbatim_quote()` | 3/3 PASS |
| Applied spans validated by `normalise()` run-equality | 3/3 PASS |
| Semantic narrowing check | 3/3 zero content tokens lost |
| Live API calls | none |
| Credential requested, read, printed or used | none |
| `registry.csv` | unchanged |
| `evaluation/llm/` artifacts | unchanged byte-for-byte |
| Frozen configuration | `extract-v1`, `1.0`, `gen-v1`/`16384`, `transport-v1`/`60.0` unchanged |
| Gold claim count | 125, unchanged |
| Committed or pushed | nothing |

## Next step

The register is materially closer but **not ready** for the definitive 19/19 run: 21 gold
claims remain unmatchable. Three queues remain, all needing human decisions rather than
mechanical fixes:

1. **6 `SPLIT_CLAIM`** — require a protocol 1.0 amendment to the documented totals and
   ceiling. A genuine methodological decision about what the register *is*.
2. **3 `AMBIGUOUS`** — `CLM-0011` (span choice changes the claim's subject), `CLM-0031` (the
   card and gold disagree about a number: the card reads `~9-6`, gold reads `~9-16`),
   `CLM-0076` (count versus enumeration).
3. **12 `REMOVE_UNREACHABLE`** — reannotate the absent-documentation findings under
   `documentation presence`, and the label-prefixed paraphrases as one claim per table row.

Resolve all three, re-audit for the final ceiling, reconcile protocol §4 and the README, and
only then run the primary evaluation on a fresh daily quota.
