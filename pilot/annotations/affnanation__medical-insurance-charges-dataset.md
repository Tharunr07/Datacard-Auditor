---
dataset_name: affnanation/medical-insurance-charges-dataset
platform: huggingface
card_path: pilot/cards/affnanation__medical-insurance-charges-dataset.md
dataset_revision: 4e6882ba6fbd09dd816eac76fa4ca560b760c093
documentation_revision: 4e6882ba6fbd09dd816eac76fa4ca560b760c093
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 6
testable: 5
ambiguous: 0
cannot_verify: 1
non_mvp: 1
---

# Claim annotations: affnanation/medical-insurance-charges-dataset

Per-claim annotations for `pilot/cards/affnanation__medical-insurance-charges-dataset.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| value range | 3 |
| column presence/types | 2 |
| non-mvp (outside MVP taxonomy) | 1 |

Testability: **5 testable**, **0 ambiguous**, **1 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **1**.

## Claims

### CLM-0116 — column presence/types

#### Claim

> **age**: Age of the primary beneficiary (numeric)

#### Where it appears

- **Card:** `pilot/cards/affnanation__medical-insurance-charges-dataset.md`
- **Location in documentation:** README.md, 'Data Columns'
- **Dataset revision audited:** `4e6882ba6fbd09dd816eac76fa4ca560b760c093`
- **Documentation revision audited:** `4e6882ba6fbd09dd816eac76fa4ca560b760c093`

#### Evidence

- **Source:** https://huggingface.co/datasets/affnanation/medical-insurance-charges-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** age
- **Expected value as stated:** numeric

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0117 — value range

#### Claim

> **sex**: Insurance contractor gender (`male`, `female`)

#### Where it appears

- **Card:** `pilot/cards/affnanation__medical-insurance-charges-dataset.md`
- **Location in documentation:** README.md, 'Data Columns'
- **Dataset revision audited:** `4e6882ba6fbd09dd816eac76fa4ca560b760c093`
- **Documentation revision audited:** `4e6882ba6fbd09dd816eac76fa4ca560b760c093`

#### Evidence

- **Source:** https://huggingface.co/datasets/affnanation/medical-insurance-charges-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** sex
- **Expected value as stated:** {male, female}

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0118 — value range

#### Claim

> **smoker**: Smoking status (`yes`, `no`)

#### Where it appears

- **Card:** `pilot/cards/affnanation__medical-insurance-charges-dataset.md`
- **Location in documentation:** README.md, 'Data Columns'
- **Dataset revision audited:** `4e6882ba6fbd09dd816eac76fa4ca560b760c093`
- **Documentation revision audited:** `4e6882ba6fbd09dd816eac76fa4ca560b760c093`

#### Evidence

- **Source:** https://huggingface.co/datasets/affnanation/medical-insurance-charges-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** smoker
- **Expected value as stated:** {yes, no}

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0119 — value range

#### Claim

> **region**: The beneficiary's residential area in the US (`southwest`, `southeast`, `northwest`, `northeast`)

#### Where it appears

- **Card:** `pilot/cards/affnanation__medical-insurance-charges-dataset.md`
- **Location in documentation:** README.md, 'Data Columns'
- **Dataset revision audited:** `4e6882ba6fbd09dd816eac76fa4ca560b760c093`
- **Documentation revision audited:** `4e6882ba6fbd09dd816eac76fa4ca560b760c093`

#### Evidence

- **Source:** https://huggingface.co/datasets/affnanation/medical-insurance-charges-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** region
- **Expected value as stated:** 4 values

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0120 — column presence/types

#### Claim

> **bmi**: Body Mass Index (numeric) / **children**: Number of children covered by insurance (numeric) / **charges**: Individual medical costs billed by health insurance (prediction target, numeric)

#### Where it appears

- **Card:** `pilot/cards/affnanation__medical-insurance-charges-dataset.md`
- **Location in documentation:** README.md, 'Data Columns'
- **Dataset revision audited:** `4e6882ba6fbd09dd816eac76fa4ca560b760c093`
- **Documentation revision audited:** `4e6882ba6fbd09dd816eac76fa4ca560b760c093`

#### Evidence

- **Source:** https://huggingface.co/datasets/affnanation/medical-insurance-charges-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** bmi; children; charges
- **Expected value as stated:** numeric

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0121 — non-mvp (outside MVP taxonomy)

#### Claim

> This dataset originates from Kaggle (Medical Cost Personal Datasets)

#### Where it appears

- **Card:** `pilot/cards/affnanation__medical-insurance-charges-dataset.md`
- **Location in documentation:** README.md, 'Dataset Description'
- **Dataset revision audited:** `4e6882ba6fbd09dd816eac76fa4ca560b760c093`
- **Documentation revision audited:** `4e6882ba6fbd09dd816eac76fa4ca560b760c093`

#### Evidence

- **Source:** https://huggingface.co/datasets/affnanation/medical-insurance-charges-dataset `README.md` at the pinned revision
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

Provenance pointer. No row count, date range, or missingness is stated anywhere in this card.
