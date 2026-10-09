---
dataset_name: nezahatkorkmaz/heart-disease-dataset
platform: huggingface
card_path: pilot/cards/nezahatkorkmaz__heart-disease-dataset.md
dataset_revision: d36f5537c920dcf39e37eee5a99dcd5d80b35c5b
documentation_revision: d36f5537c920dcf39e37eee5a99dcd5d80b35c5b
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 12
testable: 8
ambiguous: 1
cannot_verify: 0
non_mvp: 1
derived_children: 36
---

# Claim annotations: nezahatkorkmaz/heart-disease-dataset

Per-claim annotations for `pilot/cards/nezahatkorkmaz__heart-disease-dataset.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| value range | 6 |
| column presence/types | 2 |
| class/group balance | 1 |
| missing values | 1 |
| non-mvp (outside MVP taxonomy) | 1 |
| row count | 1 |

Testability: **8 testable**, **1 ambiguous**, **0 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **1**.

## Claims

### CLM-0104 — row count

#### Claim

> **Instances**: ~300 patients

#### Where it appears

- **Card:** `pilot/cards/nezahatkorkmaz__heart-disease-dataset.md`
- **Location in documentation:** README.md, 'File Info'
- **Dataset revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`
- **Documentation revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`

#### Evidence

- **Source:** https://huggingface.co/datasets/nezahatkorkmaz/heart-disease-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** ambiguous
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** ~300

#### Reasoning

The documentation asserts something checkable in principle, but the statement is approximate, self-contradictory, or missing the precision a checker would need. Any future verdict would depend on an interpretation the publisher has not pinned down.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Approximate. Actual is 303; the tilde makes this not strictly checkable.

### CLM-0105 — column presence/types

#### Claim

> Original Features table: age, sex, cp, trestbps, chol, fbs, restecg, thalach, exang, oldpeak, slope, ca, thal, num

#### Where it appears

- **Card:** `pilot/cards/nezahatkorkmaz__heart-disease-dataset.md`
- **Location in documentation:** README.md, 'Original Features'
- **Dataset revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`
- **Documentation revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`

#### Evidence

- **Source:** https://huggingface.co/datasets/nezahatkorkmaz/heart-disease-dataset `README.md` at the pinned revision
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

This aggregate parent is **no longer a scored claim**. It was split into 14 atomic children (`CLM-0236` through `CLM-0249`), one per documented unit. The Phase 1 annotation above is retained as the human-readable audit record of what the publisher documents; the parent row itself has been removed from the register and must not be counted.

Every child carries `parent_claim_id` pointing back to this claim, together with its own verbatim quote, claim type, parameters and documented source span in `pilot/annotations/claims.split-manifest.csv`.

### CLM-0106 — column presence/types

#### Claim

> Engineered Features table: age_group, cholesterol_level, bp_level, risk_score, symptom_severity, log_chol, log_trestbps, age_squared, chol_squared, age_thalach_ratio, risk_factor, missing_values, chol_trestbps_ratio, log_thalach_chol, symptom_zscore, avg_chol_by_age_group, thalach_chol_diff, symptom_severity_diff, age_chol_effect, thalach_risk_effect, age_trestbps_effect, chol_risk_ratio

#### Where it appears

- **Card:** `pilot/cards/nezahatkorkmaz__heart-disease-dataset.md`
- **Location in documentation:** README.md, 'Engineered Features'
- **Dataset revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`
- **Documentation revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`

#### Evidence

- **Source:** https://huggingface.co/datasets/nezahatkorkmaz/heart-disease-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** 22 columns
- **Expected value as stated:** 22 columns

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Derived features absent from the UCI source. Card does disclose them as engineered.

#### Superseded by atomic children (Protocol 1.1, Section 6.3)

This aggregate parent is **no longer a scored claim**. It was split into 22 atomic children (`CLM-0250` through `CLM-0271`), one per documented unit. The Phase 1 annotation above is retained as the human-readable audit record of what the publisher documents; the parent row itself has been removed from the register and must not be counted.

Every child carries `parent_claim_id` pointing back to this claim, together with its own verbatim quote, claim type, parameters and documented source span in `pilot/annotations/claims.split-manifest.csv`.

### CLM-0107 — value range

#### Claim

> risk_score | Composite risk score: (`age * chol / 1000 + trestbps / 100`)

#### Where it appears

- **Card:** `pilot/cards/nezahatkorkmaz__heart-disease-dataset.md`
- **Location in documentation:** README.md, 'Engineered Features'
- **Dataset revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`
- **Documentation revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`

#### Evidence

- **Source:** https://huggingface.co/datasets/nezahatkorkmaz/heart-disease-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** risk_score
- **Expected value as stated:** risk_score == age*chol/1000 + trestbps/100

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Deterministic formula: exactly checkable per row.

### CLM-0108 — value range

#### Claim

> symptom_severity | Severity index based on symptoms: (`cp * oldpeak`)

#### Where it appears

- **Card:** `pilot/cards/nezahatkorkmaz__heart-disease-dataset.md`
- **Location in documentation:** README.md, 'Engineered Features'
- **Dataset revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`
- **Documentation revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`

#### Evidence

- **Source:** https://huggingface.co/datasets/nezahatkorkmaz/heart-disease-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** symptom_severity
- **Expected value as stated:** symptom_severity == cp*oldpeak

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0109 — value range

#### Claim

> risk_factor | Advanced risk factor: (`cp * oldpeak * thal`)

#### Where it appears

- **Card:** `pilot/cards/nezahatkorkmaz__heart-disease-dataset.md`
- **Location in documentation:** README.md, 'Engineered Features'
- **Dataset revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`
- **Documentation revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`

#### Evidence

- **Source:** https://huggingface.co/datasets/nezahatkorkmaz/heart-disease-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** risk_factor
- **Expected value as stated:** risk_factor == cp*oldpeak*thal

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0110 — missing values

#### Claim

> missing_values | Count of missing values in `ca` and `thal`

#### Where it appears

- **Card:** `pilot/cards/nezahatkorkmaz__heart-disease-dataset.md`
- **Location in documentation:** README.md, 'Engineered Features'
- **Dataset revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`
- **Documentation revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`

#### Evidence

- **Source:** https://huggingface.co/datasets/nezahatkorkmaz/heart-disease-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** missing values
- **Testability:** testable
- **Applicable checker (not yet implemented):** `missing_values_check`
- **Referenced column(s):** missing_values
- **Expected value as stated:** count of null ca/thal

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

The dataset carries its own missingness counter, so nulls may be encoded rather than null.

### CLM-0111 — value range

#### Claim

> `ca` | Number of major vessels colored by fluoroscopy

#### Where it appears

- **Card:** `pilot/cards/nezahatkorkmaz__heart-disease-dataset.md`
- **Location in documentation:** README.md, 'Original Features'
- **Dataset revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`
- **Documentation revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`

#### Evidence

- **Source:** https://huggingface.co/datasets/nezahatkorkmaz/heart-disease-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** ca
- **Expected value as stated:** 0..3

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0112 — class/group balance

#### Claim

> `num` | Diagnosis of heart disease (0 = no disease, 1-4 = disease severity levels)

#### Where it appears

- **Card:** `pilot/cards/nezahatkorkmaz__heart-disease-dataset.md`
- **Location in documentation:** README.md, 'Original Features'
- **Dataset revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`
- **Documentation revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`

#### Evidence

- **Source:** https://huggingface.co/datasets/nezahatkorkmaz/heart-disease-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** testable
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** num
- **Expected value as stated:** 5 classes {0,1,2,3,4}

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0113 — value range

#### Claim

> cholesterol_level | Cholesterol status (`low`, `normal`, `high`)

#### Where it appears

- **Card:** `pilot/cards/nezahatkorkmaz__heart-disease-dataset.md`
- **Location in documentation:** README.md, 'Engineered Features'
- **Dataset revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`
- **Documentation revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`

#### Evidence

- **Source:** https://huggingface.co/datasets/nezahatkorkmaz/heart-disease-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** cholesterol_level
- **Expected value as stated:** 3 values

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0114 — value range

#### Claim

> age_group | Age category (`30s`, `40s`, `50s`, `60s`)

#### Where it appears

- **Card:** `pilot/cards/nezahatkorkmaz__heart-disease-dataset.md`
- **Location in documentation:** README.md, 'Engineered Features'
- **Dataset revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`
- **Documentation revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`

#### Evidence

- **Source:** https://huggingface.co/datasets/nezahatkorkmaz/heart-disease-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** age_group
- **Expected value as stated:** 4 values

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0115 — non-mvp (outside MVP taxonomy)

#### Claim

> **Format**: CSV or DataFrame (depending on hosting)

#### Where it appears

- **Card:** `pilot/cards/nezahatkorkmaz__heart-disease-dataset.md`
- **Location in documentation:** README.md, 'File Info'
- **Dataset revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`
- **Documentation revision audited:** `d36f5537c920dcf39e37eee5a99dcd5d80b35c5b`

#### Evidence

- **Source:** https://huggingface.co/datasets/nezahatkorkmaz/heart-disease-dataset `README.md` at the pinned revision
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

Publisher does not state which format is actually published.
