# Gold register repair log

**This is gold-register maintenance, not model evaluation.** No LLM was called, no extraction
was run, and nothing here is a benchmark result or a statement about model quality. The only
artifact affected is the human-annotated claim register used as the evaluation reference.

## Date and time

- Applied: **2026-10-07T14:05:00Z**
- Source audit: [`docs/gold-register-audit.md`](gold-register-audit.md)
- Source proposal: [`pilot/annotations/claims.repair-proposal.csv`](../pilot/annotations/claims.repair-proposal.csv)
- Applied by: mechanical substitution of the `quote` column only, verified against the
  proposal before and after the write

## Scope of this change

Only the 32 rows whose proposal action is `REPAIR_QUOTE` were modified. Explicitly **not** done:

- the 17 `REVIEW_REQUIRED` claims: **left untouched, still pending human review**
- the 12 `REMOVE_UNREACHABLE` claims: **left in the register, still pending human review**
- the 64 `KEEP` claims: **untouched**
- no change to `extract-v1` (`PROMPT_VERSION`), protocol `1.0`, `gen-v1` / `16384`,
  `transport-v1` / `60.0`, the taxonomy, `normalise()`, `require_verbatim_quote()`, matching
  rules, checkers, verdict mapping, or metric definitions
- no change to `registry.csv`

## Pre-flight verification (before any edit)

Every proposal was re-verified independently rather than trusted from the audit:

| Check | Result |
|---|---|
| `REPAIR_QUOTE` rows in the proposal | exactly 32 |
| Unique claim ids | 32 |
| All marked `confidence: high` | yes |
| Each proposed quote passes the project's `require_verbatim_quote()` against its own card | 32/32 |
| Each original quote **fails** `require_verbatim_quote()` (i.e. the repair is real, not a no-op) | 32/32 |
| Each proposed quote differs from the stored quote | 32/32 |
| `dataset` and `claim_type` match the proposal | 32/32 |

The CSV was also round-tripped through the `csv` module before editing to confirm the rewrite
would be byte-identical when nothing changed (reproduced SHA-256 exactly). The edit was then
applied through that same code path.

## File integrity

| File | SHA-256 |
|---|---|
| `pilot/annotations/claims.csv` **before** | `ed8d8b22db6f93dab06ff723e11a51f054c05c11667856eb1b02b80a8f2833e5` |
| `pilot/annotations/claims.csv` **after** | `547eab6293537d78f0dc61778dceddd8c40ecacf96c79a279116a385e4ba8547` |
| `pilot/datasets/registry.csv` (unchanged) | `df1581fb651b31635b99bc3b75f7aed8a0cfa14295f4e92af3189e25553d48f0` |
| `evaluation/llm/extraction-results.json` (unchanged) | `e74543eb732504f3a01b11c3bfd9005b6de78940cc94778d1d96ec27bab82ada` |
| `evaluation/llm/extraction-results.csv` (unchanged) | `eaa9bc9889f5f3f4b44c0b50ce70cb2d093fac32ff9c6470db197c4bfbeacee0` |

Diff against `HEAD`, verified field by field:

- header identical, column order identical, row count 125 → 125
- **32 rows changed; every one differs in the `quote` column only**
- changed claim-id set is exactly the approved set — 0 unapproved rows touched, 0 approved rows missed
- 93 of 125 rows byte-identical

## Reachability, before and after

Computed with the project's own `normalise()` and the `' / '`-elision rule from
`require_verbatim_quote()`, exactly as protocol §5 defines matching. **The matching algorithm
was not altered to obtain these numbers.**

| Measure | Before | After | Audit projection | Match |
|---|---:|---:|---:|:--:|
| Quotes accepted by `require_verbatim_quote()` | 64 / 125 | **96 / 125** | 96 | yes |
| Reachable gold claims | 64 / 125 | **96 / 125** | 96 | yes |
| Raw recall ceiling | 0.5120 | **0.7680** | 0.7680 | yes |
| MVP-eligible reachable | 58 / 106 | **85 / 106** | 85 | yes |
| **MVP recall ceiling** | **0.5472** | **0.8019** | 0.8019 | yes |

Newly reachable: **32**, exactly the repaired set. Regressions: **0** — no claim became
unreachable as a side effect.

The documented protocol ceiling remains `106/125 = 0.8480`, which accounts only for the 19
non-MVP claims the prompt cannot emit. The 0.8019 MVP ceiling is the *additional* constraint
imposed by quotes that no model output could ever match. Protocol §4 has **not** been updated;
that is deferred until the review and removal items are resolved.

**These ceilings are properties of the register, not of any model.** They are not model scores
and must not be reported as such.

## The 32 repaired claims

Claim type, dataset, and every parameter (`doc_location`, `testability`,
`applicable_checker`, `referenced_column`, `expected_value`, `notes`) are unchanged in all 32.
Only the erroneous quote/span representation was corrected.

### CLM-0015 — value range

- **Original** : `kind \| burn or neg (paired no-fire control)`
- **Corrected**: ``kind` \| `burn` or `neg` (paired no-fire control)`
- **Reason**: contiguous card span that equals the claim once the following are undone: inline-code (backtick) markers omitted from gold
- **Evidence**: card line 44: \| `kind` \| `burn` or `neg` (paired no-fire control) \|
- **Type / parameters**: unchanged

### CLM-0016 — value range

- **Original** : `severity3_label \| Ordinal severity: 0=low, 1=moderate, 2=high`
- **Corrected**: ``severity3_label` \| Ordinal severity: 0=low, 1=moderate, 2=high`
- **Reason**: contiguous card span that equals the claim once the following are undone: inline-code (backtick) markers omitted from gold
- **Evidence**: card line 45: \| `severity3_label` \| Ordinal severity: 0=low, 1=moderate, 2=high \|
- **Type / parameters**: unchanged

### CLM-0017 — value range

- **Original** : `ecosystem_group \| forest, shrubland_chaparral, grassland_savanna, cropland, wetland`
- **Corrected**: ``ecosystem_group` \| forest, shrubland_chaparral, grassland_savanna, cropland, wetland`
- **Reason**: contiguous card span that equals the claim once the following are undone: inline-code (backtick) markers omitted from gold
- **Evidence**: card line 49: \| `ecosystem_group` \| forest, shrubland_chaparral, grassland_savanna, cropland, wetland \|
- **Type / parameters**: unchanged

### CLM-0018 — value range

- **Original** : `latitude_band \| tropical, subtropical, temperate, boreal_polar`
- **Corrected**: ``latitude_band` \| tropical, subtropical, temperate, boreal_polar`
- **Reason**: contiguous card span that equals the claim once the following are undone: inline-code (backtick) markers omitted from gold
- **Evidence**: card line 50: \| `latitude_band` \| tropical, subtropical, temperate, boreal_polar \|
- **Type / parameters**: unchanged

### CLM-0019 — class/group balance

- **Original** : `split \| train / val / test (70/15/15, event-level)`
- **Corrected**: ``split` \| train / val / test (70/15/15, event-level)`
- **Reason**: contiguous card span that equals the claim once the following are undone: inline-code (backtick) markers omitted from gold
- **Evidence**: card line 51: \| `split` \| train / val / test (70/15/15, event-level) \|
- **Type / parameters**: unchanged

### CLM-0020 — value range

- **Original** : `Quality filters: Minimum dNBR threshold (0.15) and burn pixel fraction (10%) ensure burns are visually distinguishable in RGB.`
- **Corrected**: `- **Quality filters**: Minimum dNBR threshold (0.15) and burn pixel fraction (10%) ensure burns are visually distinguishable in RGB.`
- **Reason**: contiguous card span that equals the claim once the following are undone: leading markdown bullet omitted from gold; bold markers omitted from gold
- **Evidence**: card line 61: - **Quality filters**: Minimum dNBR threshold (0.15) and burn pixel fraction (10%) ensure burns are visually distinguishable in RG
- **Type / parameters**: unchanged

### CLM-0021 — non-mvp (outside MVP taxonomy)

- **Original** : `Tight temporal window: Post-fire images are captured 5-25 days after the burn event`
- **Corrected**: `- **Tight temporal window**: Post-fire images are captured 5–25 days after the burn event`
- **Reason**: contiguous card span that equals the claim once the following are undone: leading markdown bullet omitted from gold; bold markers omitted from gold; dash/arrow glyph written as ASCII in gold
- **Evidence**: card line 60: - **Tight temporal window**: Post-fire images are captured 5–25 days after the burn event to minimize seasonal confounds.
- **Type / parameters**: unchanged

### CLM-0028 — missing values

- **Original** : `Removed cancelled flights (`cancelled == 0`) - they have no arrival time`
- **Corrected**: `- Removed cancelled flights (`cancelled == 0`) — they have no arrival time`
- **Reason**: contiguous card span that equals the claim once the following are undone: leading markdown bullet omitted from gold; dash/arrow glyph written as ASCII in gold
- **Evidence**: card line 41: - Removed cancelled flights (`cancelled == 0`) — they have no arrival time
- **Type / parameters**: unchanged

### CLM-0029 — date range

- **Original** : `U.S. Flight Delay Dataset - 2024`
- **Corrected**: `U.S. Flight Delay Dataset — 2024`
- **Reason**: contiguous card span that equals the claim once the following are undone: dash/arrow glyph written as ASCII in gold
- **Evidence**: card line 21: #  U.S. Flight Delay Dataset — 2024
- **Type / parameters**: unchanged

### CLM-0044 — non-mvp (outside MVP taxonomy)

- **Original** : `This dataset card aims to be a base template for new datasets. It has been generated using this raw template.`
- **Corrected**: `This dataset card aims to be a base template for new datasets. It has been generated using [this raw template](https://github.com/huggingface/huggingface_hub/blob/main/src/huggingface_hub/templates/datasetcard_template.md?plain=1).`
- **Reason**: contiguous card span that equals the claim once the following are undone: markdown link markup stripped from gold
- **Evidence**: card line 72: This dataset card aims to be a base template for new datasets. It has been generated using [this raw template](https://github.com/
- **Type / parameters**: unchanged

### CLM-0048 — date range

- **Original** : `**Year Range** \| 2000 - 2026`
- **Corrected**: `**Year Range** \| 2000 – 2026`
- **Reason**: contiguous card span that equals the claim once the following are undone: dash/arrow glyph written as ASCII in gold
- **Evidence**: card line 27: \| **Year Range** \| 2000 – 2026 \|
- **Type / parameters**: unchanged

### CLM-0054 — value range

- **Original** : `Season \| string \| Growing season (Kharif, Rabi, Whole Year, Summer, Autumn, Winter)`
- **Corrected**: ``Season` \| string \| Growing season (Kharif, Rabi, Whole Year, Summer, Autumn, Winter)`
- **Reason**: contiguous card span that equals the claim once the following are undone: inline-code (backtick) markers omitted from gold
- **Evidence**: card line 41: \| `Season` \| string \| Growing season (Kharif, Rabi, Whole Year, Summer, Autumn, Winter) \|
- **Type / parameters**: unchanged

### CLM-0056 — non-mvp (outside MVP taxonomy)

- **Original** : `**2021-2026:** Extended using state-crop-specific linear trend extrapolation from historical patterns, with realistic noise modeling for rainfall variability, fertilizer/pesticide growth trends, and natural yield fluctuations.`
- **Corrected**: `- **2021–2026:** Extended using state-crop-specific linear trend extrapolation from historical patterns, with realistic noise modeling for rainfall variability, fertilizer/pesticide growth trends, and natural yield fluctuations.`
- **Reason**: contiguous card span that equals the claim once the following are undone: leading markdown bullet omitted from gold; dash/arrow glyph written as ASCII in gold
- **Evidence**: card line 129: - **2021–2026:** Extended using state-crop-specific linear trend extrapolation from historical patterns, with realistic noise mode
- **Type / parameters**: unchanged

### CLM-0062 — date range

- **Original** : ``weather_daily.csv` \| 123,450 \| 2020-01-01 -> 2026-10-04`
- **Corrected**: ``weather_daily.csv` \| 123,450 \| 2020-01-01 → 2026-10-04`
- **Reason**: contiguous card span that equals the claim once the following are undone: dash/arrow glyph written as ASCII in gold
- **Evidence**: card line 38: \| `weather_daily.csv` \| 123,450 \| 2020-01-01 → 2026-10-04 \|
- **Type / parameters**: unchanged

### CLM-0063 — date range

- **Original** : ``air_quality_daily.csv` \| 76,100 \| 2022-08-05 -> 2026-10-04`
- **Corrected**: ``air_quality_daily.csv` \| 76,100 \| 2022-08-05 → 2026-10-04`
- **Reason**: contiguous card span that equals the claim once the following are undone: dash/arrow glyph written as ASCII in gold
- **Evidence**: card line 39: \| `air_quality_daily.csv` \| 76,100 \| 2022-08-05 → 2026-10-04 \|
- **Type / parameters**: unchanged

### CLM-0069 — value range

- **Original** : `india_aqi_category \| Good / Satisfactory / Moderate / Poor / Very Poor / Severe`
- **Corrected**: ``india_aqi_category` \| Good / Satisfactory / Moderate / Poor / Very Poor / Severe`
- **Reason**: contiguous card span that equals the claim once the following are undone: inline-code (backtick) markers omitted from gold
- **Evidence**: card line 104: \| `india_aqi_category` \| Good / Satisfactory / Moderate / Poor / Very Poor / Severe \|
- **Type / parameters**: unchanged

### CLM-0070 — value range

- **Original** : `hours_available \| Hours of model data behind the daily values (days with < 18 are dropped)`
- **Corrected**: ``hours_available` \| Hours of model data behind the daily values (days with < 18 are dropped)`
- **Reason**: contiguous card span that equals the claim once the following are undone: inline-code (backtick) markers omitted from gold
- **Evidence**: card line 102: \| `hours_available` \| Hours of model data behind the daily values (days with < 18 are dropped) \|
- **Type / parameters**: unchanged

### CLM-0077 — class/group balance

- **Original** : `Stakeholder Classes: Promoters +, FIIs +, DIIs +, Public +, Government +`
- **Corrected**: `**Stakeholder Classes:** `Promoters +`, `FIIs +`, `DIIs +`, `Public +`, `Government +``
- **Reason**: contiguous card span that equals the claim once the following are undone: inline-code (backtick) markers omitted from gold; bold markers omitted from gold
- **Evidence**: card line 99: * **Stakeholder Classes:** `Promoters +`, `FIIs +`, `DIIs +`, `Public +`, `Government +`.
- **Type / parameters**: unchanged

### CLM-0079 — missing values

- **Original** : `Missing Values: Certain fields may be absent for companies with limited reporting histories or unavailable disclosures on the source platform.`
- **Corrected**: `**Missing Values:** Certain fields may be absent for companies with limited reporting histories or unavailable disclosures on the source platform.`
- **Reason**: contiguous card span that equals the claim once the following are undone: bold markers omitted from gold
- **Evidence**: card line 109: * **Missing Values:** Certain fields may be absent for companies with limited reporting histories or unavailable disclosures on th
- **Type / parameters**: unchanged

### CLM-0083 — value range

- **Original** : ``Job` \| Nivel de empleo (0-3) \| Numerico/Cat`
- **Corrected**: ``Job` \| Nivel de empleo (0-3) \| Numérico/Cat`
- **Reason**: contiguous card span that equals the claim once the following are undone: whitespace only
- **Evidence**: card line 39: \| `Job` \| Nivel de empleo (0-3) \| Numérico/Cat \|
- **Type / parameters**: unchanged

### CLM-0084 — class/group balance

- **Original** : `**`Risk`** \| **Variable Objetivo (Good / Bad)** \| **Categorico**`
- **Corrected**: `**`Risk`** \| **Variable Objetivo (Good / Bad)** \| **Categórico**`
- **Reason**: contiguous card span that equals the claim once the following are undone: whitespace only
- **Evidence**: card line 46: \| **`Risk`** \| **Variable Objetivo (Good / Bad)** \| **Categórico** \|
- **Type / parameters**: unchanged

### CLM-0085 — column presence/types

- **Original** : ``Age` \| Edad del cliente \| Numerico`
- **Corrected**: ``Age` \| Edad del cliente \| Numérico`
- **Reason**: contiguous card span that equals the claim once the following are undone: whitespace only
- **Evidence**: card line 37: \| `Age` \| Edad del cliente \| Numérico \|
- **Type / parameters**: unchanged

### CLM-0086 — non-mvp (outside MVP taxonomy)

- **Original** : `Fuente Original: UCI Machine Learning Repository (Statlog German Credit Data).`
- **Corrected**: `**Fuente Original:** UCI Machine Learning Repository (Statlog German Credit Data).`
- **Reason**: contiguous card span that equals the claim once the following are undone: bold markers omitted from gold
- **Evidence**: card line 58: * **Fuente Original:** UCI Machine Learning Repository (Statlog German Credit Data).
- **Type / parameters**: unchanged

### CLM-0092 — value range

- **Original** : `source_cik \| string \| SEC Central Index Key of the filer, zero-padded to 10 digits.`
- **Corrected**: ``source_cik` \| string \| SEC Central Index Key of the filer, zero-padded to 10 digits.`
- **Reason**: contiguous card span that equals the claim once the following are undone: inline-code (backtick) markers omitted from gold
- **Evidence**: card line 44: \| `source_cik` \| string \| SEC Central Index Key of the filer, zero-padded to 10 digits. The join key for other SEC datasets. \|
- **Type / parameters**: unchanged

### CLM-0093 — value range

- **Original** : `relation_type \| enum \| 'customer' if the filer sells to the counterparty, 'supplier' if it buys from it.`
- **Corrected**: ``relation_type` \| enum \| 'customer' if the filer sells to the counterparty, 'supplier' if it buys from it.`
- **Reason**: contiguous card span that equals the claim once the following are undone: inline-code (backtick) markers omitted from gold
- **Evidence**: card line 46: \| `relation_type` \| enum \| 'customer' if the filer sells to the counterparty, 'supplier' if it buys from it. Always from the filer
- **Type / parameters**: unchanged

### CLM-0107 — value range

- **Original** : `risk_score \| Composite risk score: (`age * chol / 1000 + trestbps / 100`)`
- **Corrected**: ``risk_score` \| Composite risk score: (`age * chol / 1000 + trestbps / 100`)`
- **Reason**: contiguous card span that equals the claim once the following are undone: whitespace only
- **Evidence**: card line 42: \| `risk_score` \| Composite risk score: (`age * chol / 1000 + trestbps / 100`) \|
- **Type / parameters**: unchanged

### CLM-0108 — value range

- **Original** : `symptom_severity \| Severity index based on symptoms: (`cp * oldpeak`)`
- **Corrected**: ``symptom_severity` \| Severity index based on symptoms: (`cp * oldpeak`)`
- **Reason**: contiguous card span that equals the claim once the following are undone: whitespace only
- **Evidence**: card line 43: \| `symptom_severity` \| Severity index based on symptoms: (`cp * oldpeak`) \|
- **Type / parameters**: unchanged

### CLM-0109 — value range

- **Original** : `risk_factor \| Advanced risk factor: (`cp * oldpeak * thal`)`
- **Corrected**: ``risk_factor` \| Advanced risk factor: (`cp * oldpeak * thal`)`
- **Reason**: contiguous card span that equals the claim once the following are undone: whitespace only
- **Evidence**: card line 49: \| `risk_factor` \| Advanced risk factor: (`cp * oldpeak * thal`) \|
- **Type / parameters**: unchanged

### CLM-0110 — missing values

- **Original** : `missing_values \| Count of missing values in `ca` and `thal``
- **Corrected**: ``missing_values` \| Count of missing values in `ca` and `thal``
- **Reason**: contiguous card span that equals the claim once the following are undone: whitespace only
- **Evidence**: card line 50: \| `missing_values` \| Count of missing values in `ca` and `thal` \|
- **Type / parameters**: unchanged

### CLM-0113 — value range

- **Original** : `cholesterol_level \| Cholesterol status (`low`, `normal`, `high`)`
- **Corrected**: ``cholesterol_level` \| Cholesterol status (`low`, `normal`, `high`)`
- **Reason**: contiguous card span that equals the claim once the following are undone: whitespace only
- **Evidence**: card line 40: \| `cholesterol_level` \| Cholesterol status (`low`, `normal`, `high`) \|
- **Type / parameters**: unchanged

### CLM-0114 — value range

- **Original** : `age_group \| Age category (`30s`, `40s`, `50s`, `60s`)`
- **Corrected**: ``age_group` \| Age category (`30s`, `40s`, `50s`, `60s`)`
- **Reason**: contiguous card span that equals the claim once the following are undone: whitespace only
- **Evidence**: card line 39: \| `age_group` \| Age category (`30s`, `40s`, `50s`, `60s`) \|
- **Type / parameters**: unchanged

### CLM-0124 — non-mvp (outside MVP taxonomy)

- **Original** : `This directory contains split datasets of Pima Indians Diabetes Database`
- **Corrected**: `This directory contains split datasets of [Pima Indians Diabetes Database](https://www.kaggle.com/datasets/uciml/pima-indians-diabetes-database)`
- **Reason**: contiguous card span that equals the claim once the following are undone: markdown link markup stripped from gold
- **Evidence**: card line 7: This directory contains split datasets of [Pima Indians Diabetes Database](https://www.kaggle.com/datasets/uciml/pima-indians-diab
- **Type / parameters**: unchanged

## Repair classes

| Class | Claims |
|---|---:|
| Inline-code (backtick) markers omitted | 14 |
| Dash/arrow glyph written as ASCII | 8 |
| Bold markers stripped | 4 |
| Leading markdown bullet omitted | 4 |
| Accented letter written unaccented | 2 |
| Markdown link markup stripped | 1 |
| **Total** | **32** |

Each repair restores the publisher's own glyphs and markup from the card. None restates the
claim, and none changes what the claim asserts.

## Still pending human review

| Pending action | Claims | Status |
|---|---:|---|
| `REVIEW_REQUIRED` | 17 | unmodified, awaiting a span decision |
| `REMOVE_UNREACHABLE` | 12 | still present in the register, awaiting reannotation or removal |

The 12 removals comprise 6 claims whose quote is the annotator's description of *absent*
documentation (recommended for reannotation under `documentation presence`, outside the MVP
taxonomy) and 6 paraphrases carrying a label the publisher never wrote (recommended for
reannotation as one claim per card table row). None were removed by this change.

## Verification performed

| Check | Result |
|---|---|
| `pytest` | 656 passed |
| `ruff check .` | all checks passed |
| `ruff format --check .` | 63 files already formatted |
| `pre-commit run --all-files` | all 9 hooks passed |
| Live API calls made | none |
| Credential requested, read, printed or used | none |
| `registry.csv` | unchanged |
| `evaluation/llm/` artifacts | unchanged byte-for-byte |
| Frozen configuration | `extract-v1`, `1.0`, `gen-v1`/`16384`, `transport-v1`/`60.0` all unchanged |
| Committed or pushed | nothing |

## Claim ids repaired

```
CLM-0015 CLM-0016 CLM-0017 CLM-0018 CLM-0019 CLM-0020 CLM-0021 CLM-0028
CLM-0029 CLM-0044 CLM-0048 CLM-0054 CLM-0056 CLM-0062 CLM-0063 CLM-0069
CLM-0070 CLM-0077 CLM-0079 CLM-0083 CLM-0084 CLM-0085 CLM-0086 CLM-0092
CLM-0093 CLM-0107 CLM-0108 CLM-0109 CLM-0110 CLM-0113 CLM-0114 CLM-0124
```

## Next step

The register is **not** yet ready for the definitive 19/19 run. The 17 review items and 12
removals must be resolved first: at 96/125 reachability, 29 gold claims still cannot be matched
by any model output, and a score computed against them would not be interpretable. Resolve both
queues, re-run the audit to obtain the final ceiling, record it in protocol §4, and only then
run the primary evaluation on a fresh daily quota.
