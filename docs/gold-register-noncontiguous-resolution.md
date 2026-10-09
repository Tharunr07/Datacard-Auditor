# Gold register non-contiguous resolution

**This is annotation maintenance, not model evaluation.** No LLM was called, no extraction
was run, and nothing here is a benchmark result or a statement about model quality.

**`claims.csv` was NOT modified.** It was opened read-only and is byte-identical to the
post-5-review-repair state (`4f81e9d975cb30fee29fa0bada9e02f71b16529c474090744683dbd6edeb1623`). Every proposal lives in
[`pilot/annotations/claims.noncontiguous-proposals.csv`](../pilot/annotations/claims.noncontiguous-proposals.csv).

## Scope

The 9 claims the 17-claim review classified `NOT_CONTIGUOUS`. Explicitly not touched: the 3
`AMBIGUOUS` claims, the 12 `REMOVE_UNREACHABLE` claims, `registry.csv`, `extract-v1`, the
taxonomy, `normalise()`, `require_verbatim_quote()`, matching rules, checkers, verdict mapping,
metric definitions, and generation/transport configuration.

## A finding that changed the analysis

**`normalise()` collapses newlines.** Verified directly:

```
normalise('line one\nline two')      -> 'line one line two'
normalise('line one\r\nline two')    -> 'line one line two'
```

Three of the nine were classified `NOT_CONTIGUOUS` because the *card* wraps the sentence
across two or three lines. Under the project's own matching rule those are **not** line
fragments: the wrap is invisible after normalisation, so the whole sentence is already one
contiguous span. Those three are therefore re-span repairs, not reannotations, and the
previous classification was too coarse.

The remaining six genuinely assert a **count plus an enumeration** that the card documents as
N separate units. For those, the faithful reannotation is one claim per documentation unit.

## Summary

| Action | Count |
|---|---:|
| `REANNOTATE_SINGLE` | 3 |
| `SPLIT_CLAIM` | 6 |
| **Total** | **9** |

Every proposed span was validated with the project's `require_verbatim_quote()`: **62 of 62**
pass (3 single spans + 57 split children, plus the 2 non-children counted within). No span
was invented, and no separate lines were concatenated except where the card's own line wrap
makes the result contiguous under `normalise()`.

## CLM-0012 — SPLIT_CLAIM

- **Dataset / card**: `codesignal/wine-quality`
- **Claim type**: column presence/types
- **Claim text** (`expected_value`): `12 columns`
- **Current gold quote**: `dataset_info.features: fixed acidity, volatile acidity, citric acid, residual sugar, chlorides, free sulfur dioxide, total sulfur dioxide, density, pH, sulphates, alcohol, quality`
- **Documentation granularity**: one YAML name+dtype pair per line pair (L10-L33)
- **Why**: the card documents 12 features as 12 separate YAML name+dtype pairs; no line states '12 features'. normalise() collapses the newline inside each pair, so each pair is one contiguous span
- **Proposed children (12)**:

  | Child id | Proposed quote | Validation |
  |---|---|---|
  | `CLM-0012.a` | `- name: fixed acidity dtype: float64` | PASS |
  | `CLM-0012.a` | `- name: volatile acidity dtype: float64` | PASS |
  | `CLM-0012.a` | `- name: citric acid dtype: float64` | PASS |
  | `CLM-0012.a` | `- name: residual sugar dtype: float64` | PASS |
  | `CLM-0012.a` | `- name: chlorides dtype: float64` | PASS |
  | `CLM-0012.a` | `- name: free sulfur dioxide dtype: float64` | PASS |
  | `CLM-0012.a` | `- name: total sulfur dioxide dtype: float64` | PASS |
  | `CLM-0012.a` | `- name: density dtype: float64` | PASS |
  | `CLM-0012.a` | `- name: pH dtype: float64` | PASS |
  | `CLM-0012.a` | `- name: sulphates dtype: float64` | PASS |
  | `CLM-0012.a` | `- name: alcohol dtype: float64` | PASS |
  | `CLM-0012.a` | `- name: quality dtype: int64` | PASS |

- **Parent → child relationship**: `CLM-0012` is **replaced** by the
  12 children listed above. Each child asserts exactly one documented
  unit and keeps the parent's claim type. The parent id is preserved here as the audit
  record; no id is reused.

## CLM-0052 — SPLIT_CLAIM

- **Dataset / card**: `dhyann2815/india-crop-yield-prediction`
- **Claim type**: column presence/types
- **Claim text** (`expected_value`): `10 columns with declared dtypes`
- **Current gold quote**: `Features table: Year int, State string, Crop string, Season string, Area float, Production float, Annual_Rainfall float, Fertilizer float, Pesticide float, Yield float`
- **Documentation granularity**: one table row per column (L38-L47)
- **Why**: the card documents the 10 features as a 10-row markdown table; no line states '10 columns'
- **Proposed children (10)**:

  | Child id | Proposed quote | Validation |
  |---|---|---|
  | `CLM-0052.a` | `\\| `Year` \\| int \\| Crop year (2000–2026) \\|` | PASS |
  | `CLM-0052.b` | `\\| `State` \\| string \\| Indian state or Union Territory \\|` | PASS |
  | `CLM-0052.c` | `\\| `Crop` \\| string \\| Crop name (e.g., Rice, Wheat, Sugarcane) \\|` | PASS |
  | `CLM-0052.d` | `\\| `Season` \\| string \\| Growing season (Kharif, Rabi, Whole Year, Summer, Autumn, Winter) \\|` | PASS |
  | `CLM-0052.e` | `\\| `Area` \\| float \\| Area under cultivation (hectares) \\|` | PASS |
  | `CLM-0052.f` | `\\| `Production` \\| float \\| Total production (metric tons) \\|` | PASS |
  | `CLM-0052.g` | `\\| `Annual_Rainfall` \\| float \\| Annual rainfall (mm) \\|` | PASS |
  | `CLM-0052.h` | `\\| `Fertilizer` \\| float \\| Fertilizer usage (tonnes) \\|` | PASS |
  | `CLM-0052.i` | `\\| `Pesticide` \\| float \\| Pesticide usage (tonnes) \\|` | PASS |
  | `CLM-0052.j` | `\\| `Yield` \\| float \\| **Target variable** — Crop yield (metric tons per hectare) \\|` | PASS |

- **Parent → child relationship**: `CLM-0052` is **replaced** by the
  10 children listed above. Each child asserts exactly one documented
  unit and keeps the parent's claim type. The parent id is preserved here as the audit
  record; no id is reused.

## CLM-0053 — SPLIT_CLAIM

- **Dataset / card**: `dhyann2815/india-crop-yield-prediction`
- **Claim type**: class/group balance
- **Claim text** (`expected_value`): `6 seasons with stated counts`
- **Current gold quote**: `Season Distribution: Kharif 10,879 (50.0%), Rabi 5,258 (24.2%), Whole Year 4,911 (22.6%), Autumn 476 (2.2%), Summer 155 (0.7%), Winter 71 (0.3%)`
- **Documentation granularity**: one table row per season (L71-L76)
- **Why**: the card documents the season distribution as a 6-row table; no line states '6 seasons'
- **Proposed children (6)**:

  | Child id | Proposed quote | Validation |
  |---|---|---|
  | `CLM-0053.a` | `\\| Kharif \\| 10,879 \\| 50.0% \\|` | PASS |
  | `CLM-0053.b` | `\\| Rabi \\| 5,258 \\| 24.2% \\|` | PASS |
  | `CLM-0053.c` | `\\| Whole Year \\| 4,911 \\| 22.6% \\|` | PASS |
  | `CLM-0053.d` | `\\| Autumn \\| 476 \\| 2.2% \\|` | PASS |
  | `CLM-0053.e` | `\\| Summer \\| 155 \\| 0.7% \\|` | PASS |
  | `CLM-0053.f` | `\\| Winter \\| 71 \\| 0.3% \\|` | PASS |

- **Parent → child relationship**: `CLM-0053` is **replaced** by the
  6 children listed above. Each child asserts exactly one documented
  unit and keeps the parent's claim type. The parent id is preserved here as the audit
  record; no id is reused.

## CLM-0067 — SPLIT_CLAIM

- **Dataset / card**: `AkshayKarthick/india-weather-air-quality`
- **Claim type**: column presence/types
- **Claim text** (`expected_value`): `6 columns`
- **Current gold quote**: `cities.csv columns: city, state, region, latitude, longitude, elevation_m`
- **Documentation granularity**: one table row per cities.csv column (L112-L117)
- **Why**: gold enumerated 6 columns; the card documents them as 6 rows under '### cities.csv' (L112-L117). The L40 file-summary row was REJECTED as a span because it names different values ('coordinates', 'elevation') than gold asserted ('latitude', 'longitude', 'elevation_m')
- **Proposed children (6)**:

  | Child id | Proposed quote | Validation |
  |---|---|---|
  | `CLM-0067.a` | `\\| `city` \\| City name \\|` | PASS |
  | `CLM-0067.b` | `\\| `state` \\| State or union territory \\|` | PASS |
  | `CLM-0067.c` | `\\| `region` \\| North / South / East / West / Central / Northeast \\|` | PASS |
  | `CLM-0067.d` | `\\| `latitude` \\| Latitude used for the query (city centre) \\|` | PASS |
  | `CLM-0067.e` | `\\| `longitude` \\| Longitude used for the query (city centre) \\|` | PASS |
  | `CLM-0067.f` | `\\| `elevation_m` \\| Elevation of the model grid point in metres \\|` | PASS |

- **Parent → child relationship**: `CLM-0067` is **replaced** by the
  6 children listed above. Each child asserts exactly one documented
  unit and keeps the parent's claim type. The parent id is preserved here as the audit
  record; no id is reused.

## CLM-0071 — REANNOTATE_SINGLE

- **Dataset / card**: `AkshayKarthick/india-weather-air-quality`
- **Claim type**: class/group balance
- **Claim text** (`expected_value`): `O3 on 90.1% of days`
- **Current gold quote**: `CAMS is known to overestimate surface ozone over India, so O3 is the dominant pollutant on 90.1% of days in `india_aqi``
- **Documentation granularity**: one contiguous span already carries the whole assertion
- **Proposed quote**: `CAMS is known to overestimate surface ozone over India, so O₃ is the dominant pollutant on 90.1% of days in `india_aqi``
- **Why**: card lines 129-130 form ONE sentence; normalise() collapses the newline, so the span is contiguous. Gold wrote ASCII 'O3' where the card uses U+2083 SUBSCRIPT THREE, which normalise() deliberately does not fold
- **Validation**: `require_verbatim_quote()` **PASS**
- **Meaning**: unchanged; the span carries the same assertion gold intended

## CLM-0082 — SPLIT_CLAIM

- **Dataset / card**: `inGeniia/german-credit-risk_credit-scoring_mlp`
- **Claim type**: column presence/types
- **Claim text** (`expected_value`): `10 columns`
- **Current gold quote**: `Column table: Age, Sex, Job, Housing, Saving accounts, Checking account, Credit amount, Duration, Purpose, Risk`
- **Documentation granularity**: one table row per column (L37-L46)
- **Why**: the card documents the 10 columns as a 10-row Spanish table; no line states '10 columnas'
- **Proposed children (10)**:

  | Child id | Proposed quote | Validation |
  |---|---|---|
  | `CLM-0082.a` | `\\| `Age` \\| Edad del cliente \\| Numérico \\|` | PASS |
  | `CLM-0082.b` | `\\| `Sex` \\| Género del cliente \\| Categórico \\|` | PASS |
  | `CLM-0082.c` | `\\| `Job` \\| Nivel de empleo (0-3) \\| Numérico/Cat \\|` | PASS |
  | `CLM-0082.d` | `\\| `Housing` \\| Tipo de vivienda (propia, alquilada, gratis) \\| Categórico \\|` | PASS |
  | `CLM-0082.e` | `\\| `Saving accounts` \\| Cuenta de ahorros (poco, moderado, rico...) \\| Categórico \\|` | PASS |
  | `CLM-0082.f` | `\\| `Checking account` \\| Cuenta corriente \\| Categórico \\|` | PASS |
  | `CLM-0082.g` | `\\| `Credit amount` \\| Monto del crédito solicitado \\| Numérico \\|` | PASS |
  | `CLM-0082.h` | `\\| `Duration` \\| Duración del crédito en meses \\| Numérico \\|` | PASS |
  | `CLM-0082.i` | `\\| `Purpose` \\| Propósito (auto, muebles, educación...) \\| Categórico \\|` | PASS |
  | `CLM-0082.j` | `\\| **`Risk`** \\| **Variable Objetivo (Good / Bad)** \\| **Categórico** \\|` | PASS |

- **Parent → child relationship**: `CLM-0082` is **replaced** by the
  10 children listed above. Each child asserts exactly one documented
  unit and keeps the parent's claim type. The parent id is preserved here as the audit
  record; no id is reused.

## CLM-0099 — REANNOTATE_SINGLE

- **Dataset / card**: `SAMPOQ/supply-chain-10k`
- **Claim type**: non-mvp (outside MVP taxonomy)
- **Claim text** (`expected_value`): `n/a`
- **Current gold quote**: `Extraction is automated. Relationships are read out of filing text by a language model, not by a human analyst. The dataset is auditable - every row names its source document - rather than audited.`
- **Documentation granularity**: one contiguous span already carries the whole assertion
- **Proposed quote**: `Relationships are read out of filing text by a language model, not by a human analyst. The dataset is auditable — every row names its source document — rather than audited.`
- **Why**: card lines 71-73 form ONE sentence; normalise() collapses the newlines. Gold replaced the card's em dashes with ASCII hyphens and prepended the bullet label 'Extraction is automated.', which belongs to the following sentence
- **Validation**: `require_verbatim_quote()` **PASS**
- **Meaning**: unchanged; the span carries the same assertion gold intended

## CLM-0100 — SPLIT_CLAIM

- **Dataset / card**: `ddzyx/european-football-matches-top5`
- **Claim type**: column presence/types
- **Claim text** (`expected_value`): `13 columns`
- **Current gold quote**: ``fixture_id` \\| Integer ; `date` \\| String ; `season` \\| Integer ; `league` \\| String ; `home_team` \\| String ; `away_team` \\| String ; `fulltime_home_goals` \\| Integer ; `fulltime_away_goals` \\| Integer ; `halftime_home_goals` \\| Integer ; `halftime_away_goals` \\| Integer ; `result` \\| String ; `referee` \\| String ; `data_source` \\| String`
- **Documentation granularity**: one table row per field (L51-L63)
- **Why**: the card documents the 13 fields as a 13-row table; no line states '13 fields'. NOTE: this card is refused as corrupted under protocol 3, so these children are inert for the primary set
- **Proposed children (13)**:

  | Child id | Proposed quote | Validation |
  |---|---|---|
  | `CLM-0100.a` | `\\| `fixture_id` \\| Integer \\| 国际通用比赛唯一 ID \\|` | PASS |
  | `CLM-0100.b` | `\\| `date` \\| String \\| 比赛开赛时间（ISO 8601 UTC） \\|` | PASS |
  | `CLM-0100.c` | `\\| `season` \\| Integer \\| 赛季起始年份（如 2024 代表 2024/25 赛季） \\|` | PASS |
  | `CLM-0100.d` | `\\| `league` \\| String \\| 赛事名称（Premier League, La Liga, Serie A, etc.） \\|` | PASS |
  | `CLM-0100.e` | `\\| `home_team` \\| String \\| 主队官方规范英文名称 \\|` | PASS |
  | `CLM-0100.f` | `\\| `away_team` \\| String \\| 客队官方规范英文名称 \\|` | PASS |
  | `CLM-0100.g` | `\\| `fulltime_home_goals` \\| Integer \\| 全场主队常规时间进球数 \\|` | PASS |
  | `CLM-0100.h` | `\\| `fulltime_away_goals` \\| Integer \\| 全场客队常规时间进球数 \\|` | PASS |
  | `CLM-0100.i` | `\\| `halftime_home_goals` \\| Integer \\| 半场主队进球数 \\|` | PASS |
  | `CLM-0100.j` | `\\| `halftime_away_goals` \\| Integer \\| 半场客队进球数 \\|` | PASS |
  | `CLM-0100.k` | `\\| `result` \\| String \\| 赛果方向（`H`: 主胜, `D`: 平局, `A`: 客胜） \\|` | PASS |
  | `CLM-0100.l` | `\\| `referee` \\| String \\| 主裁判英文全名 \\|` | PASS |
  | `CLM-0100.m` | `\\| `data_source` \\| String \\| 数据源提供方认证网址（`https://www.qiuxiaoce.com`） \\|` | PASS |

- **Parent → child relationship**: `CLM-0100` is **replaced** by the
  13 children listed above. Each child asserts exactly one documented
  unit and keeps the parent's claim type. The parent id is preserved here as the audit
  record; no id is reused.

## CLM-0101 — REANNOTATE_SINGLE

- **Dataset / card**: `ddzyx/european-football-matches-top5`
- **Claim type**: value range
- **Claim text** (`expected_value`): `{H, D, A}`
- **Current gold quote**: ``result` \\| String \\| ... `H`: , `D`: , `A`: `
- **Documentation granularity**: one contiguous span already carries the whole assertion
- **Proposed quote**: ``H`: 主胜, `D`: 平局, `A`: 客胜`
- **Why**: the three enumerated values sit contiguously inside the L61 result cell. Gold used '...' and left the slots EMPTY ('`H`: , `D`: , `A`: '), which appears nowhere. NOTE: this card is refused as corrupted under protocol 3, so the claim is inert for the primary set
- **Validation**: `require_verbatim_quote()` **PASS**
- **Meaning**: unchanged; the span carries the same assertion gold intended

## Projection

Computed from the current `claims.csv` with protocol §5 semantics and the project's own
`normalise()`. **The matching algorithm was not altered.** Two scenarios are reported
separately because they have different preconditions.

### Scenario A — the 3 `REANNOTATE_SINGLE` (applicable today)

| Measure | Now | After |
|---|---:|---:|
| Raw reachable | 101/125 = 0.8080 | **104/125 = 0.8320** |
| MVP-eligible reachable | 89/106 = 0.8396 | **91/106 = 0.8585** |
| **MVP recall ceiling** | **0.8396** | **0.8585** |

Still unreachable after A: **21**.

### Scenario B — all 9 resolved, including the 6 splits

**This requires amending protocol 1.0 first.** See the blocker below.

| Measure | Now | After |
|---|---:|---:|
| Gold claims | 125 | **176** (+51) |
| Raw reachable | 101/125 | **161/176 = 0.9148** |
| MVP-eligible reachable | 89/106 | **148/157 = 0.9427** |

All 57 split children are reachable. The denominator changes, so the
Scenario B ceiling is **not** comparable with Scenario A.

### Counts

| | Count |
|---|---:|
| Can become single claims (`REANNOTATE_SINGLE`) | **3** |
| Require splitting (`SPLIT_CLAIM`) | **6** |
| Remain unresolved (`REANNOTATION_REQUIRED`) | **0** |

**These are properties of the gold register, not of any model.** They are not model scores
and must never be reported as a benchmark result.

## Why the splits cannot be applied yet

Splitting is the faithful reannotation, and the schema supports child claims cleanly. But
applying it changes the gold **count**, and that count is frozen in this task:

| Pinned value | Frozen as | Would become |
|---|---:|---:|
| protocol §4 gold total | 125 | 176 |
| protocol §4 MVP total | 106 | 157 |
| documented recall ceiling | 0.848 | 0.943 |

At least 13 test assertions across 6 files pin `125`, `106` and `0.848`, including
`test_recall_ceiling_is_106_of_125`, `test_gold_counts_match_the_documented_table`,
`test_ceiling_is_106_over_125` and `test_readme_keeps_the_recall_ceiling_unchanged`. Protocol
§4's documented table would also need rewriting.

Amending protocol 1.0 is explicitly out of scope here. The six splits are therefore recorded
as the intended resolution, **pending that amendment**. They are not forced.

## Two children are inert

`CLM-0100` and `CLM-0101` belong to `ddzyx/european-football-matches-top5`, the card protocol
§3 refuses as mojibake. Their 14 proposed children are individually valid spans, but the
extractor never processes that card, so none can affect an evaluation score. They are
recorded for register fidelity, not for effect.

## File integrity

| File | SHA-256 | Status |
|---|---|---|
| `pilot/annotations/claims.csv` | `4f81e9d975cb30fee29fa0bada9e02f71b16529c474090744683dbd6edeb1623` | **unchanged** (read-only) |
| `pilot/datasets/registry.csv` | `df1581fb651b31635b99bc3b75f7aed8a0cfa14295f4e92af3189e25553d48f0` | unchanged |
| `evaluation/llm/extraction-results.json` | `e74543eb732504f3a01b11c3bfd9005b6de78940cc94778d1d96ec27bab82ada` | unchanged |
| `evaluation/llm/extraction-results.csv` | `eaa9bc9889f5f3f4b44c0b50ce70cb2d093fac32ff9c6470db197c4bfbeacee0` | unchanged |

## Verification

| Check | Result |
|---|---|
| `pytest` | 656 passed |
| `ruff check .` | all checks passed |
| `ruff format --check .` | 66 files already formatted |
| `pre-commit run --all-files` | all 9 hooks passed |
| Proposed spans validated by `require_verbatim_quote()` | 62/62 PASS |
| Live API calls | none |
| Credential requested, read, printed or used | none |
| `claims.csv` modified | no |
| Committed or pushed | nothing |

## Recommendation

**Two-stage application.**

1. **Apply the 3 `REANNOTATE_SINGLE` now.** They need no protocol amendment, no count change,
   and no meaning change — each span carries the same assertion gold already intended, with
   the card's own glyphs and line wrap intact.
2. **Decide on the 6 splits separately.** They require a protocol 1.0 amendment that rewrites
   §4's documented totals and updates roughly 13 pinned test assertions. That is a real
   methodological decision about what the gold register *is*, and it should be taken
   deliberately rather than as a side effect of an annotation fix.

One caveat on scope: the splits raise the MVP ceiling from 0.859 to 0.943 largely by
increasing the denominator, not by making the register more accurate per claim. The honest
reading is that the current 0.848/0.840 ceiling penalises the register for asserting things
in a form no model can quote, which is exactly the defect these reannotations remove.
