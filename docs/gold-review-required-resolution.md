# Gold review-required resolution

**This is gold-register review, not model evaluation.** No LLM was called, no extraction was
run, and nothing here is a benchmark result or a statement about model quality.

**`claims.csv` was NOT modified.** It was opened read-only and is byte-identical to the
post-32-repair state (`547eab6293537d78f0dc61778dceddd8c40ecacf96c79a279116a385e4ba8547`). Every proposal in this document lives in
[`pilot/annotations/claims.review-resolution.csv`](../pilot/annotations/claims.review-resolution.csv).

## Scope

This covers the **17** claims the completed audit classified `REVIEW_REQUIRED`:

| Group | Count |
|---|---:|
| Internal-ellipsis claims | 5 |
| Claims assembled across multiple documentation lines | 12 |
| **Total** | **17** |

Explicitly not touched: the 12 `REMOVE_UNREACHABLE` claims, `registry.csv`, `extract-v1`, the
taxonomy, `normalise()`, `require_verbatim_quote()`, matching rules, checkers, verdict mapping,
metric definitions, and generation/transport configuration.

## Method

Each claim was tested against exactly one question: **does one contiguous, verbatim
documentation span carry the assertion?**

- Contiguity is judged by `normalise()`, the project's own function, and every proposed span was
  validated with `require_verbatim_quote()` — the same function the extraction pipeline uses to
  reject fabricated quotes.
- Proposed spans are **sliced out of the card programmatically** rather than retyped, so no
  wording or punctuation can drift from the source.
- No separate lines were concatenated, no punctuation invented, no documentation rewritten, and
  no claim split or merged.
- Ambiguous spans were left untouched rather than resolved.

## Summary of the 17 classifications

| Classification | Count | Action |
|---|---:|---|
| `RESOLVABLE_CONTIGUOUS` | 5 | `APPLY_QUOTE_REPAIR` |
| `NOT_CONTIGUOUS` | 9 | `REANNOTATE` |
| `AMBIGUOUS` | 3 | `KEEP_PENDING_REVIEW` |
| **Total** | **17** | |

## 1. Resolvable contiguously

### CLM-0055 — RESOLVABLE_CONTIGUOUS

- **Dataset / card**: `dhyann2815/india-crop-yield-prediction`
- **Claim type**: value range
- **Claim text** (`expected_value`): `31 named values`
- **Current gold quote**: `States Covered: Andhra Pradesh, Arunachal Pradesh, ... West Bengal`
- **Proposed contiguous span**: `Andhra Pradesh, Arunachal Pradesh, Assam, Bihar, Chhattisgarh, Delhi, Goa, Gujarat, Haryana, Himachal Pradesh, Jammu and Kashmir, Jharkhand, Karnataka, Kerala, Madhya Pradesh, Maharashtra, Manipur, Meghalaya, Mizoram, Nagaland, Odisha, Puducherry, Punjab, Rajasthan, Sikkim, Tamil Nadu, Telangana, Tripura, Uttar Pradesh, Uttarakhand, West Bengal`
- **Validation**: `require_verbatim_quote()` PASSES
- **Why**: card line 57 lists all 31 states on ONE physical line; the '...' elipsis gold used was unnecessary
- **Action**: `APPLY_QUOTE_REPAIR`

### CLM-0081 — RESOLVABLE_CONTIGUOUS

- **Dataset / card**: `AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset`
- **Claim type**: non-mvp (outside MVP taxonomy)
- **Claim text** (`expected_value`): `n/a`
- **Current gold quote**: `String Formatting: Raw metrics contain local visual formatting such as commas (`11,257`), currency tags, and trailing percentages (`11%`). Users will need to strip these symbols when casting fields to floats or integers.`
- **Proposed contiguous span**: `* **String Formatting:** Raw metrics contain local visual formatting such as commas (`11,257`), currency tags (`₹`), and trailing percentages (`11%`). Users will need to strip these symbols when casting fields to floats or integers for analysis.`
- **Validation**: `require_verbatim_quote()` PASSES
- **Why**: card line 108 carries the whole String Formatting bullet on one line; gold dropped the `₹` currency tag and truncated 'for analysis'
- **Action**: `APPLY_QUOTE_REPAIR`

### CLM-0094 — RESOLVABLE_CONTIGUOUS

- **Dataset / card**: `SAMPOQ/supply-chain-10k`
- **Claim type**: missing values
- **Claim text** (`expected_value`): `0 missing`
- **Current gold quote**: `filing_date \| date \| ... Never empty - this is the column the snapshot is cut on, and rows without a filing on record are not published.`
- **Proposed contiguous span**: `Never empty — this is the column the snapshot is cut on, and rows without a filing on record are not published.`
- **Validation**: `require_verbatim_quote()` PASSES
- **Why**: the missing-values assertion is a contiguous tail of the filing_date cell; gold used '...' to skip the cell's opening sentence
- **Action**: `APPLY_QUOTE_REPAIR`

### CLM-0095 — RESOLVABLE_CONTIGUOUS

- **Dataset / card**: `SAMPOQ/supply-chain-10k`
- **Claim type**: missing values
- **Claim text** (`expected_value`): `partially empty by design`
- **Current gold quote**: `related_ticker \| ... empty when it does not (common for private and foreign counterparties). An empty value means unresolved, never absent.`
- **Proposed contiguous span**: `empty when it does not (common for private and foreign counterparties). An empty value means unresolved, never absent.`
- **Validation**: `require_verbatim_quote()` PASSES
- **Why**: the assertion is a contiguous tail of the related_ticker cell; gold used '...' to skip the cell's opening clause
- **Action**: `APPLY_QUOTE_REPAIR`

### CLM-0102 — RESOLVABLE_CONTIGUOUS

- **Dataset / card**: `ddzyx/european-football-matches-top5`
- **Claim type**: date range
- **Claim text** (`expected_value`): `ISO 8601 UTC`
- **Current gold quote**: ``date` \| String \| ... ISO 8601 UTC`
- **Proposed contiguous span**: ``date` \| String \| 比赛开赛时间（ISO 8601 UTC）`
- **Validation**: `require_verbatim_quote()` PASSES
- **Why**: the whole date cell is contiguous; gold used '...' to elide the CJK description text. NOTE: this card is refused as corrupted, so the claim is inert for the primary set
- **Action**: `APPLY_QUOTE_REPAIR`

## 2. Not contiguous

### CLM-0012 — NOT_CONTIGUOUS

- **Dataset / card**: `codesignal/wine-quality`
- **Claim type**: column presence/types
- **Claim text** (`expected_value`): `12 columns`
- **Current gold quote**: `dataset_info.features: fixed acidity, volatile acidity, citric acid, residual sugar, chlorides, free sulfur dioxide, total sulfur dioxide, density, pH, sulphates, alcohol, quality`
- **Why**: the 12 feature names are 12 separate '- name:' lines interleaved with 'dtype:' lines (L10-L31); no single contiguous span lists them
- **Action**: `REANNOTATE`

### CLM-0052 — NOT_CONTIGUOUS

- **Dataset / card**: `dhyann2815/india-crop-yield-prediction`
- **Claim type**: column presence/types
- **Claim text** (`expected_value`): `10 columns with declared dtypes`
- **Current gold quote**: `Features table: Year int, State string, Crop string, Season string, Area float, Production float, Annual_Rainfall float, Fertilizer float, Pesticide float, Yield float`
- **Why**: the 10 columns are 10 separate table rows (L38-L47); no contiguous span lists them
- **Action**: `REANNOTATE`

### CLM-0053 — NOT_CONTIGUOUS

- **Dataset / card**: `dhyann2815/india-crop-yield-prediction`
- **Claim type**: class/group balance
- **Claim text** (`expected_value`): `6 seasons with stated counts`
- **Current gold quote**: `Season Distribution: Kharif 10,879 (50.0%), Rabi 5,258 (24.2%), Whole Year 4,911 (22.6%), Autumn 476 (2.2%), Summer 155 (0.7%), Winter 71 (0.3%)`
- **Why**: the 6 season counts are 6 separate table rows (L71-L76); no contiguous span lists them
- **Action**: `REANNOTATE`

### CLM-0067 — NOT_CONTIGUOUS

- **Dataset / card**: `AkshayKarthick/india-weather-air-quality`
- **Claim type**: column presence/types
- **Claim text** (`expected_value`): `6 columns`
- **Current gold quote**: `cities.csv columns: city, state, region, latitude, longitude, elevation_m`
- **Why**: gold uses the annotator-supplied prefix 'cities.csv columns:'; the card carries '### cities.csv' (L109) then one row per column (L112-L117). No contiguous span
- **Action**: `REANNOTATE`

### CLM-0071 — NOT_CONTIGUOUS

- **Dataset / card**: `AkshayKarthick/india-weather-air-quality`
- **Claim type**: class/group balance
- **Claim text** (`expected_value`): `O3 on 90.1% of days`
- **Current gold quote**: `CAMS is known to overestimate surface ozone over India, so O3 is the dominant pollutant on 90.1% of days in `india_aqi``
- **Why**: the sentence spans L129-L130; L129 alone ends mid-sentence without the '90.1%' the claim asserts
- **Action**: `REANNOTATE`

### CLM-0082 — NOT_CONTIGUOUS

- **Dataset / card**: `inGeniia/german-credit-risk_credit-scoring_mlp`
- **Claim type**: column presence/types
- **Claim text** (`expected_value`): `10 columns`
- **Current gold quote**: `Column table: Age, Sex, Job, Housing, Saving accounts, Checking account, Credit amount, Duration, Purpose, Risk`
- **Why**: the 10 columns are 10 separate table rows (L37-L46); no contiguous span lists them
- **Action**: `REANNOTATE`

### CLM-0099 — NOT_CONTIGUOUS

- **Dataset / card**: `SAMPOQ/supply-chain-10k`
- **Claim type**: non-mvp (outside MVP taxonomy)
- **Claim text** (`expected_value`): `n/a`
- **Current gold quote**: `Extraction is automated. Relationships are read out of filing text by a language model, not by a human analyst. The dataset is auditable - every row names its source document - rather than audited.`
- **Why**: the passage spans L71-L73 across two line breaks
- **Action**: `REANNOTATE`

### CLM-0100 — NOT_CONTIGUOUS

- **Dataset / card**: `ddzyx/european-football-matches-top5`
- **Claim type**: column presence/types
- **Claim text** (`expected_value`): `13 columns`
- **Current gold quote**: ``fixture_id` \| Integer ; `date` \| String ; `season` \| Integer ; `league` \| String ; `home_team` \| String ; `away_team` \| String ; `fulltime_home_goals` \| Integer ; `fulltime_away_goals` \| Integer ; `halftime_home_goals` \| Integer ; `halftime_away_goals` \| Integer ; `result` \| String ; `referee` \| String ; `data_source` \| String`
- **Why**: the 13 columns are 13 separate table rows (L51-L63); no contiguous span lists them. NOTE: card refused as corrupted, so the claim is inert for the primary set
- **Action**: `REANNOTATE`

### CLM-0101 — NOT_CONTIGUOUS

- **Dataset / card**: `ddzyx/european-football-matches-top5`
- **Claim type**: value range
- **Claim text** (`expected_value`): `{H, D, A}`
- **Current gold quote**: ``result` \| String \| ... `H`: , `D`: , `A`: `
- **Why**: gold elides the CJK cell text leaving empty fragments '`H`: , `D`: , `A`: ' that appear nowhere; the readable content is a full contiguous cell. NOTE: card refused as corrupted, so the claim is inert for the primary set
- **Action**: `REANNOTATE`

## 3. Ambiguous

### CLM-0011 — AMBIGUOUS

- **Dataset / card**: `codesignal/wine-quality`
- **Claim type**: row count
- **Claim text** (`expected_value`): `4898`
- **Current gold quote**: `splits: - name: white / num_examples: 4898`
- **Why**: the claim asserts the WHITE split has 4898 rows. The only contiguous span carrying the value is 'num_examples: 4898' (L40), which drops the subject (the split name, L38). The alternative - quoting across L38-L40 - is not contiguous. Choosing between them changes what the claim says
- **Action**: `KEEP_PENDING_REVIEW`

### CLM-0031 — AMBIGUOUS

- **Dataset / card**: `avihayamor/US_flight-delay-2024`
- **Claim type**: class/group balance
- **Claim text** (`expected_value`): `B6, NK highest mean arr_delay`
- **Current gold quote**: `B6 (JetBlue) and NK (Spirit) have the highest average delays (~9-16 minutes late)`
- **Why**: card line 75 reads '(~9-6 minutes late)' with U+2013 and NO '1'; gold reads '(~9-16 minutes late)'. The card appears to be missing a digit. Adopting the card span would change the claimed number from 9-16 to 9-6; keeping gold keeps an unmatchable quote. Neither can be decided mechanically
- **Action**: `KEEP_PENDING_REVIEW`

### CLM-0076 — AMBIGUOUS

- **Dataset / card**: `AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset`
- **Claim type**: column presence/types
- **Claim text** (`expected_value`): `7 keys`
- **Current gold quote**: `Each company file contains a root object broken down into **7 primary keys**: ratios, peers, quarters, profit_loss, balance_sheet, cash_flows, share_holding_pattern`
- **Why**: two defensible spans with different semantics: card line 59 carries only the COUNT ('7 primary keys'), while the seven key names live in separate table rows (L63-L69). Whether the claim is about the count or the enumeration is a semantic decision, not a span decision
- **Action**: `KEEP_PENDING_REVIEW`

## Projection

Computed from the current `claims.csv` with protocol §5 semantics, assuming only the 5
`APPLY_QUOTE_REPAIR` spans were applied and **nothing else changed**. The 3 ambiguous and 9
not-contiguous claims are counted exactly as they stand today.

| Measure | Now | Projected |
|---|---:|---:|
| Raw reachable | 96/125 = 0.7680 | **101/125 = 0.8080** |
| MVP-eligible reachable | 85/106 = 0.8019 | **89/106 = 0.8396** |
| **MVP recall ceiling** | **0.8019** | **0.8396** |

Newly reachable: **5** (CLM-0055, CLM-0081, CLM-0094, CLM-0095, CLM-0102). Regressions: **0**.

Still unreachable after this step: **12** — the 3 ambiguous and
9 not-contiguous claims from this queue, plus the 12 `REMOVE_UNREACHABLE` claims handled
separately.

**These are properties of the gold register, not of any model.** A projected ceiling is not a
benchmark result and must never be reported as a model score.

## Three claims on a corrupted card

`CLM-0100`, `CLM-0101` and `CLM-0102` belong to `ddzyx/european-football-matches-top5`, the card
protocol §3 refuses as mojibake. `CLM-0102` does have a valid contiguous span, so it is
classified `RESOLVABLE_CONTIGUOUS` on its merits, but the claim is **inert** for the primary
evaluation because the extractor never processes that card. Fixing its quote changes no score.

## File integrity

| File | SHA-256 | Status |
|---|---|---|
| `pilot/annotations/claims.csv` | `547eab6293537d78f0dc61778dceddd8c40ecacf96c79a279116a385e4ba8547` | **unchanged** (read-only) |
| `pilot/datasets/registry.csv` | `df1581fb651b31635b99bc3b75f7aed8a0cfa14295f4e92af3189e25553d48f0` | unchanged |
| `evaluation/llm/extraction-results.json` | `e74543eb732504f3a01b11c3bfd9005b6de78940cc94778d1d96ec27bab82ada` | unchanged |
| `evaluation/llm/extraction-results.csv` | `eaa9bc9889f5f3f4b44c0b50ce70cb2d093fac32ff9c6470db197c4bfbeacee0` | unchanged |

## Verification

| Check | Result |
|---|---|
| `pytest` | 656 passed |
| `ruff check .` | all checks passed |
| `ruff format --check .` | 64 files already formatted |
| `pre-commit run --all-files` | all 9 hooks passed |
| Proposed spans validated by `require_verbatim_quote()` | 5/5 PASS |
| Live API calls | none |
| Credential requested, read, printed or used | none |
| `claims.csv` modified | no |
| Committed or pushed | nothing |

## Recommendation

**Partly ready.** The 5 `APPLY_QUOTE_REPAIR` rows are mechanical and safe to apply
deterministically: each span was sliced from the card and validated by the pipeline's own
quote checker. The remaining 12 need human decisions that are not mechanical:

- **3 `AMBIGUOUS`** — `CLM-0011` (span choice changes the claim's subject), `CLM-0031` (the
  card is missing a digit the gold asserts, so adopting the card would change the claimed
  number), `CLM-0076` (count versus enumeration). Each needs an annotator judgement.
- **9 `NOT_CONTIGUOUS`** — these are genuine claims recorded with an unquotable span. The
  faithful fix is reannotation as one claim per card line or per table row, which changes the
  register's shape and is an annotation-scope decision.

No span in this queue was auto-resolved, and nothing here should be applied without review.
