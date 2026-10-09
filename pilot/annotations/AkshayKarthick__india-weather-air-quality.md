---
dataset_name: AkshayKarthick/india-weather-air-quality
platform: huggingface
card_path: pilot/cards/AkshayKarthick__india-weather-air-quality.md
dataset_revision: 4ae144aee3fef6c2d4d5a932cd049de140a3c3af
documentation_revision: 4ae144aee3fef6c2d4d5a932cd049de140a3c3af
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 16
testable: 11
ambiguous: 1
cannot_verify: 0
non_mvp: 1
derived_children: 39
---

# Claim annotations: AkshayKarthick/india-weather-air-quality

Per-claim annotations for `pilot/cards/AkshayKarthick__india-weather-air-quality.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| class/group balance | 3 |
| column presence/types | 3 |
| row count | 3 |
| value range | 3 |
| date range | 2 |
| missing values | 1 |
| non-mvp (outside MVP taxonomy) | 1 |

Testability: **11 testable**, **1 ambiguous**, **0 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **1**.

## Claims

### CLM-0058 — row count

#### Claim

> `weather_daily.csv` | 123,450

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, files table
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 123450

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0059 — row count

#### Claim

> `air_quality_daily.csv` | 76,100

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, files table
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 76100

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0060 — row count

#### Claim

> `cities.csv` | 50

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, files table
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 50

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0061 — class/group balance

#### Claim

> Daily **weather** and **air quality** for **50 Indian cities**, covering every region from Leh to Port Blair.

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, Overview para 1
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** testable
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** city
- **Expected value as stated:** 50 distinct cities

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0062 — date range

#### Claim

> `weather_daily.csv` | 123,450 | 2020-01-01 -> 2026-10-04

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, files table
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** date range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `date_range_check`
- **Referenced column(s):** date
- **Expected value as stated:** 2020-01-01..2026-10-04

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0063 — date range

#### Claim

> `air_quality_daily.csv` | 76,100 | 2022-08-05 -> 2026-10-04

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, files table
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** date range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `date_range_check`
- **Referenced column(s):** date
- **Expected value as stated:** 2022-08-05..2026-10-04

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Starts 2022 because CAMS history for India begins August 2022.

### CLM-0064 — class/group balance

#### Claim

> Highest average PM-based AQI: Agra (191), Delhi (182), Kanpur (137), Ludhiana (136), Amritsar (132). Lowest: Leh (10), Port Blair (19), Thiruvananthapuram (30), Coimbatore (30), Mysuru (31).

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, Overview para 2
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** testable
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** city; pm2_5_mean
- **Expected value as stated:** named cities with stated mean AQI

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Group means are checkable but require an aggregation the MVP checkers do not define.

### CLM-0065 — column presence/types

#### Claim

> weather_daily.csv columns: date, city, temperature_2m_max, temperature_2m_min, temperature_2m_mean, apparent_temperature_max, precipitation_sum, precipitation_hours, relative_humidity_2m_mean, wind_speed_10m_max, wind_direction_10m_dominant, shortwave_radiation_sum, et0_fao_evapotranspiration, weather_code

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, 'Files and columns'
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** 14 columns
- **Expected value as stated:** 14 columns

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

#### Superseded by atomic children (Protocol 1.1, Section 6.3)

This aggregate parent is **no longer a scored claim**. It was split into 14 atomic children (`CLM-0165` through `CLM-0178`), one per documented unit. The Phase 1 annotation above is retained as the human-readable audit record of what the publisher documents; the parent row itself has been removed from the register and must not be counted.

Every child carries `parent_claim_id` pointing back to this claim, together with its own verbatim quote, claim type, parameters and documented source span in `pilot/annotations/claims.split-manifest.csv`.

### CLM-0066 — column presence/types

#### Claim

> air_quality_daily.csv columns: date, city, pm2_5_mean, pm2_5_max, pm10_mean, pm10_max, no2_mean, so2_mean, o3_8h_max, co_8h_max, dust_mean, aod_mean, us_aqi_max, hours_available, india_aqi, india_aqi_category, dominant_pollutant, india_aqi_pm, india_aqi_pm_category

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, 'Files and columns'
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** 19 columns
- **Expected value as stated:** 19 columns

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

#### Superseded by atomic children (Protocol 1.1, Section 6.3)

This aggregate parent is **no longer a scored claim**. It was split into 19 atomic children (`CLM-0179` through `CLM-0197`), one per documented unit. The Phase 1 annotation above is retained as the human-readable audit record of what the publisher documents; the parent row itself has been removed from the register and must not be counted.

Every child carries `parent_claim_id` pointing back to this claim, together with its own verbatim quote, claim type, parameters and documented source span in `pilot/annotations/claims.split-manifest.csv`.

### CLM-0067 — column presence/types

#### Claim

> cities.csv columns: city, state, region, latitude, longitude, elevation_m

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, 'Files and columns'
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** 6 columns
- **Expected value as stated:** 6 columns

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

#### Superseded by atomic children (Protocol 1.1, Section 6.3)

This aggregate parent is **no longer a scored claim**. It was split into 6 atomic children (`CLM-0198` through `CLM-0203`), one per documented unit. The Phase 1 annotation above is retained as the human-readable audit record of what the publisher documents; the parent row itself has been removed from the register and must not be counted.

Every child carries `parent_claim_id` pointing back to this claim, together with its own verbatim quote, claim type, parameters and documented source span in `pilot/annotations/claims.split-manifest.csv`.

### CLM-0068 — value range

#### Claim

> The top "Severe" band is extended linearly and capped at 500.

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, 'How the Indian AQI is computed'
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** india_aqi; india_aqi_pm
- **Expected value as stated:** <= 500

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0069 — value range

#### Claim

> india_aqi_category | Good / Satisfactory / Moderate / Poor / Very Poor / Severe

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, 'Files and columns'
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** india_aqi_category
- **Expected value as stated:** 6 categories

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0070 — value range

#### Claim

> hours_available | Hours of model data behind the daily values (days with < 18 are dropped)

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, 'Files and columns'
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** hours_available
- **Expected value as stated:** >= 18

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0071 — class/group balance

#### Claim

> CAMS is known to overestimate surface ozone over India, so O3 is the dominant pollutant on 90.1% of days in `india_aqi`

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, 'Ozone caveat'
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** testable
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** dominant_pollutant
- **Expected value as stated:** O3 on 90.1% of days

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0072 — missing values

#### Claim

> The AQI is the highest sub-index, reported when at least 3 pollutants, including PM, are available.

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, 'How the Indian AQI is computed'
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** missing values
- **Testability:** ambiguous
- **Applicable checker (not yet implemented):** `missing_values_check`
- **Referenced column(s):** india_aqi
- **Expected value as stated:** >= 3 pollutants incl. PM

#### Reasoning

The documentation asserts something checkable in principle, but the statement is approximate, self-contradictory, or missing the precision a checker would need. Any future verdict would depend on an interpretation the publisher has not pinned down.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Defines when the value exists, implying india_aqi is null otherwise. Does not say how many such rows there are.

### CLM-0073 — non-mvp (outside MVP taxonomy)

#### Claim

> The last ~10 days are provisional and can change slightly in later versions.

#### Where it appears

- **Card:** `pilot/cards/AkshayKarthick__india-weather-air-quality.md`
- **Location in documentation:** README.md, 'Limitations'
- **Dataset revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`
- **Documentation revision audited:** `4ae144aee3fef6c2d4d5a932cd049de140a3c3af`

#### Evidence

- **Source:** https://huggingface.co/datasets/AkshayKarthick/india-weather-air-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** non-mvp (outside MVP taxonomy)
- **Testability:** cannot-verify
- **Applicable checker (not yet implemented):** `none (MVP taxonomy gap)`
- **Referenced column(s):** date
- **Expected value as stated:** n/a

#### Reasoning

This falls outside the MVP claim taxonomy, which assumes a tabular dataset with row counts, schemas, missingness, dates, class balance, duplicates, or value ranges. The statement is recorded so the taxonomy gap is visible rather than lost.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Version volatility. MVP has no claim type for mutable-upstream guarantees.
