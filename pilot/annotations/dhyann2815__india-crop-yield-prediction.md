---
dataset_name: dhyann2815/india-crop-yield-prediction
platform: huggingface
card_path: pilot/cards/dhyann2815__india-crop-yield-prediction.md
dataset_revision: 799b01051f2e54c6ae747161be1a3e68a820f758
documentation_revision: 799b01051f2e54c6ae747161be1a3e68a820f758
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 13
testable: 9
ambiguous: 0
cannot_verify: 0
non_mvp: 2
derived_children: 16
---

# Claim annotations: dhyann2815/india-crop-yield-prediction

Per-claim annotations for `pilot/cards/dhyann2815__india-crop-yield-prediction.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| class/group balance | 3 |
| row count | 3 |
| non-mvp (outside MVP taxonomy) | 2 |
| value range | 2 |
| column presence/types | 1 |
| date range | 1 |
| missing values | 1 |

Testability: **9 testable**, **0 ambiguous**, **0 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **2**.

## Claims

### CLM-0045 — row count

#### Claim

> **Total Records** | 21,750

#### Where it appears

- **Card:** `pilot/cards/dhyann2815__india-crop-yield-prediction.md`
- **Location in documentation:** README.md, 'Dataset Summary' table
- **Dataset revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`
- **Documentation revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`

#### Evidence

- **Source:** https://huggingface.co/datasets/dhyann2815/india-crop-yield-prediction `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 21750

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0046 — row count

#### Claim

> **Train Split** | 17,400 (80%)

#### Where it appears

- **Card:** `pilot/cards/dhyann2815__india-crop-yield-prediction.md`
- **Location in documentation:** README.md, 'Dataset Summary' table
- **Dataset revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`
- **Documentation revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`

#### Evidence

- **Source:** https://huggingface.co/datasets/dhyann2815/india-crop-yield-prediction `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 17400

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0047 — row count

#### Claim

> **Test Split** | 4,350 (20%)

#### Where it appears

- **Card:** `pilot/cards/dhyann2815__india-crop-yield-prediction.md`
- **Location in documentation:** README.md, 'Dataset Summary' table
- **Dataset revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`
- **Documentation revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`

#### Evidence

- **Source:** https://huggingface.co/datasets/dhyann2815/india-crop-yield-prediction `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 4350

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0048 — date range

#### Claim

> **Year Range** | 2000 - 2026

#### Where it appears

- **Card:** `pilot/cards/dhyann2815__india-crop-yield-prediction.md`
- **Location in documentation:** README.md, 'Dataset Summary' table
- **Dataset revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`
- **Documentation revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`

#### Evidence

- **Source:** https://huggingface.co/datasets/dhyann2815/india-crop-yield-prediction `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** date range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `date_range_check`
- **Referenced column(s):** Year
- **Expected value as stated:** 2000..2026

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0049 — class/group balance

#### Claim

> **States/UTs** | 31

#### Where it appears

- **Card:** `pilot/cards/dhyann2815__india-crop-yield-prediction.md`
- **Location in documentation:** README.md, 'Dataset Summary' table
- **Dataset revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`
- **Documentation revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`

#### Evidence

- **Source:** https://huggingface.co/datasets/dhyann2815/india-crop-yield-prediction `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** testable
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** State
- **Expected value as stated:** 31 distinct

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0050 — class/group balance

#### Claim

> **Crop Types** | 62

#### Where it appears

- **Card:** `pilot/cards/dhyann2815__india-crop-yield-prediction.md`
- **Location in documentation:** README.md, 'Dataset Summary' table
- **Dataset revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`
- **Documentation revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`

#### Evidence

- **Source:** https://huggingface.co/datasets/dhyann2815/india-crop-yield-prediction `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** testable
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** Crop
- **Expected value as stated:** 62 distinct

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0051 — missing values

#### Claim

> **Missing Values** | 0

#### Where it appears

- **Card:** `pilot/cards/dhyann2815__india-crop-yield-prediction.md`
- **Location in documentation:** README.md, 'Dataset Summary' table
- **Dataset revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`
- **Documentation revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`

#### Evidence

- **Source:** https://huggingface.co/datasets/dhyann2815/india-crop-yield-prediction `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** missing values
- **Testability:** testable
- **Applicable checker (not yet implemented):** `missing_values_check`
- **Referenced column(s):** all columns
- **Expected value as stated:** 0 missing

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0052 — column presence/types

#### Claim

> Features table: Year int, State string, Crop string, Season string, Area float, Production float, Annual_Rainfall float, Fertilizer float, Pesticide float, Yield float

#### Where it appears

- **Card:** `pilot/cards/dhyann2815__india-crop-yield-prediction.md`
- **Location in documentation:** README.md, 'Features' table
- **Dataset revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`
- **Documentation revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`

#### Evidence

- **Source:** https://huggingface.co/datasets/dhyann2815/india-crop-yield-prediction `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** Year; State; Crop; Season; Area; Production; Annual_Rainfall; Fertilizer; Pesticide; Yield
- **Expected value as stated:** 10 columns with declared dtypes

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

#### Superseded by atomic children (Protocol 1.1, Section 6.3)

This aggregate parent is **no longer a scored claim**. It was split into 10 atomic children (`CLM-0149` through `CLM-0158`), one per documented unit. The Phase 1 annotation above is retained as the human-readable audit record of what the publisher documents; the parent row itself has been removed from the register and must not be counted.

Every child carries `parent_claim_id` pointing back to this claim, together with its own verbatim quote, claim type, parameters and documented source span in `pilot/annotations/claims.split-manifest.csv`.

### CLM-0053 — class/group balance

#### Claim

> Season Distribution: Kharif 10,879 (50.0%), Rabi 5,258 (24.2%), Whole Year 4,911 (22.6%), Autumn 476 (2.2%), Summer 155 (0.7%), Winter 71 (0.3%)

#### Where it appears

- **Card:** `pilot/cards/dhyann2815__india-crop-yield-prediction.md`
- **Location in documentation:** README.md, 'Season Distribution' table
- **Dataset revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`
- **Documentation revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`

#### Evidence

- **Source:** https://huggingface.co/datasets/dhyann2815/india-crop-yield-prediction `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** testable
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** Season
- **Expected value as stated:** 6 seasons with stated counts

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Counts sum to 21,750, matching the stated total.

#### Superseded by atomic children (Protocol 1.1, Section 6.3)

This aggregate parent is **no longer a scored claim**. It was split into 6 atomic children (`CLM-0159` through `CLM-0164`), one per documented unit. The Phase 1 annotation above is retained as the human-readable audit record of what the publisher documents; the parent row itself has been removed from the register and must not be counted.

Every child carries `parent_claim_id` pointing back to this claim, together with its own verbatim quote, claim type, parameters and documented source span in `pilot/annotations/claims.split-manifest.csv`.

### CLM-0054 — value range

#### Claim

> Season | string | Growing season (Kharif, Rabi, Whole Year, Summer, Autumn, Winter)

#### Where it appears

- **Card:** `pilot/cards/dhyann2815__india-crop-yield-prediction.md`
- **Location in documentation:** README.md, 'Features' table
- **Dataset revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`
- **Documentation revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`

#### Evidence

- **Source:** https://huggingface.co/datasets/dhyann2815/india-crop-yield-prediction `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** Season
- **Expected value as stated:** 6 values

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0055 — value range

#### Claim

> States Covered: Andhra Pradesh, Arunachal Pradesh, ... West Bengal

#### Where it appears

- **Card:** `pilot/cards/dhyann2815__india-crop-yield-prediction.md`
- **Location in documentation:** README.md, 'States Covered'
- **Dataset revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`
- **Documentation revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`

#### Evidence

- **Source:** https://huggingface.co/datasets/dhyann2815/india-crop-yield-prediction `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** State
- **Expected value as stated:** 31 named values

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0056 — non-mvp (outside MVP taxonomy)

#### Claim

> **2021-2026:** Extended using state-crop-specific linear trend extrapolation from historical patterns, with realistic noise modeling for rainfall variability, fertilizer/pesticide growth trends, and natural yield fluctuations.

#### Where it appears

- **Card:** `pilot/cards/dhyann2815__india-crop-yield-prediction.md`
- **Location in documentation:** README.md, 'Data Sources & Methodology'
- **Dataset revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`
- **Documentation revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`

#### Evidence

- **Source:** https://huggingface.co/datasets/dhyann2815/india-crop-yield-prediction `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** non-mvp (outside MVP taxonomy)
- **Testability:** cannot-verify
- **Applicable checker (not yet implemented):** `none (MVP taxonomy gap)`
- **Referenced column(s):** Year >= 2021
- **Expected value as stated:** n/a

#### Reasoning

This falls outside the MVP claim taxonomy, which assumes a tabular dataset with row counts, schemas, missingness, dates, class balance, duplicates, or value ranges. The statement is recorded so the taxonomy gap is visible rather than lost.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Discloses that 6 of the 27 stated years are synthetic extrapolation. MVP has no claim type for synthetic/derived values. Material for provenance.

### CLM-0057 — non-mvp (outside MVP taxonomy)

#### Claim

> **Gap-filling:** Missing state-crop combinations for 20 major agricultural states were filled using crop-specific yield ranges and state-level rainfall parameters from Indian Meteorological Department norms.

#### Where it appears

- **Card:** `pilot/cards/dhyann2815__india-crop-yield-prediction.md`
- **Location in documentation:** README.md, 'Data Sources & Methodology'
- **Dataset revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`
- **Documentation revision audited:** `799b01051f2e54c6ae747161be1a3e68a820f758`

#### Evidence

- **Source:** https://huggingface.co/datasets/dhyann2815/india-crop-yield-prediction `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** non-mvp (outside MVP taxonomy)
- **Testability:** cannot-verify
- **Applicable checker (not yet implemented):** `none (MVP taxonomy gap)`
- **Referenced column(s):** n/a
- **Expected value as stated:** n/a

#### Reasoning

This falls outside the MVP claim taxonomy, which assumes a tabular dataset with row counts, schemas, missingness, dates, class balance, duplicates, or value ranges. The statement is recorded so the taxonomy gap is visible rather than lost.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Discloses imputation contradicting the earlier 'Missing Values | 0' claim. Needs a provenance claim type.
