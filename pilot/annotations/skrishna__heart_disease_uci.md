---
dataset_name: skrishna/heart_disease_uci
platform: huggingface
card_path: pilot/cards/skrishna__heart_disease_uci.md
dataset_revision: 64423cc00bddd6c7d9a98ab3589d4ea10223e4bd
documentation_revision: 64423cc00bddd6c7d9a98ab3589d4ea10223e4bd
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 10
testable: 9
ambiguous: 0
cannot_verify: 1
non_mvp: 1
---

# Claim annotations: skrishna/heart_disease_uci

Per-claim annotations for `pilot/cards/skrishna__heart_disease_uci.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| value range | 7 |
| class/group balance | 1 |
| column presence/types | 1 |
| non-mvp (outside MVP taxonomy) | 1 |

Testability: **9 testable**, **0 ambiguous**, **1 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **1**.

## Claims

### CLM-0035 — column presence/types

#### Claim

> age: age in years

#### Where it appears

- **Card:** `pilot/cards/skrishna__heart_disease_uci.md`
- **Location in documentation:** README.md, attribute list
- **Dataset revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`
- **Documentation revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`

#### Evidence

- **Source:** https://huggingface.co/datasets/skrishna/heart_disease_uci `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** age
- **Expected value as stated:** numeric years

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0036 — value range

#### Claim

> sex: sex (1 = male; 0 = female)

#### Where it appears

- **Card:** `pilot/cards/skrishna__heart_disease_uci.md`
- **Location in documentation:** README.md, attribute list
- **Dataset revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`
- **Documentation revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`

#### Evidence

- **Source:** https://huggingface.co/datasets/skrishna/heart_disease_uci `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** sex
- **Expected value as stated:** {0,1}

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0037 — value range

#### Claim

> cp: chest pain type -- Value 1: typical angina / Value 2: atypical angina / Value 3: non-anginal pain / Value 4: asymptomatic

#### Where it appears

- **Card:** `pilot/cards/skrishna__heart_disease_uci.md`
- **Location in documentation:** README.md, attribute list
- **Dataset revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`
- **Documentation revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`

#### Evidence

- **Source:** https://huggingface.co/datasets/skrishna/heart_disease_uci `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** cp
- **Expected value as stated:** {1,2,3,4}

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0038 — value range

#### Claim

> fbs: (fasting blood sugar > 120 mg/dl) (1 = true; 0 = false)

#### Where it appears

- **Card:** `pilot/cards/skrishna__heart_disease_uci.md`
- **Location in documentation:** README.md, attribute list
- **Dataset revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`
- **Documentation revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`

#### Evidence

- **Source:** https://huggingface.co/datasets/skrishna/heart_disease_uci `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** fbs
- **Expected value as stated:** {0,1}

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0039 — value range

#### Claim

> restecg: resting electrocardiographic results -- Value 0: normal / Value 1: having ST-T wave abnormality / Value 2: showing probable or definite left ventricular hypertrophy

#### Where it appears

- **Card:** `pilot/cards/skrishna__heart_disease_uci.md`
- **Location in documentation:** README.md, attribute list
- **Dataset revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`
- **Documentation revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`

#### Evidence

- **Source:** https://huggingface.co/datasets/skrishna/heart_disease_uci `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** restecg
- **Expected value as stated:** {0,1,2}

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0040 — value range

#### Claim

> slope: the slope of the peak exercise ST segment -- Value 1: upsloping / Value 2: flat / Value 3: downsloping

#### Where it appears

- **Card:** `pilot/cards/skrishna__heart_disease_uci.md`
- **Location in documentation:** README.md, attribute list
- **Dataset revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`
- **Documentation revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`

#### Evidence

- **Source:** https://huggingface.co/datasets/skrishna/heart_disease_uci `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** slope
- **Expected value as stated:** {1,2,3}

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0041 — value range

#### Claim

> ca: number of major vessels (0-3) colored by flourosopy

#### Where it appears

- **Card:** `pilot/cards/skrishna__heart_disease_uci.md`
- **Location in documentation:** README.md, attribute list
- **Dataset revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`
- **Documentation revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`

#### Evidence

- **Source:** https://huggingface.co/datasets/skrishna/heart_disease_uci `README.md` at the pinned revision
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

### CLM-0042 — value range

#### Claim

> thal: 3 = normal; 6 = fixed defect; 7 = reversable defect

#### Where it appears

- **Card:** `pilot/cards/skrishna__heart_disease_uci.md`
- **Location in documentation:** README.md, attribute list
- **Dataset revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`
- **Documentation revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`

#### Evidence

- **Source:** https://huggingface.co/datasets/skrishna/heart_disease_uci `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** thal
- **Expected value as stated:** {3,6,7}

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0043 — class/group balance

#### Claim

> target: diagnosis of heart disease (angiographic disease status) -- Value 0: < 50% diameter narrowing / Value 1: > 50% diameter narrowing

#### Where it appears

- **Card:** `pilot/cards/skrishna__heart_disease_uci.md`
- **Location in documentation:** README.md, attribute list
- **Dataset revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`
- **Documentation revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`

#### Evidence

- **Source:** https://huggingface.co/datasets/skrishna/heart_disease_uci `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** testable
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** target
- **Expected value as stated:** 2 classes

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Value set is checkable; class balance is not stated.

### CLM-0044 — non-mvp (outside MVP taxonomy)

#### Claim

> This dataset card aims to be a base template for new datasets. It has been generated using this raw template.

#### Where it appears

- **Card:** `pilot/cards/skrishna__heart_disease_uci.md`
- **Location in documentation:** README.md, 'Dataset Summary'
- **Dataset revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`
- **Documentation revision audited:** `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`

#### Evidence

- **Source:** https://huggingface.co/datasets/skrishna/heart_disease_uci `README.md` at the pinned revision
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

Card is an unmodified Hugging Face template: 14 of its sections read [More Information Needed]. Homepage filled, Repository/Paper/Leaderboard/Point of Contact left blank.
