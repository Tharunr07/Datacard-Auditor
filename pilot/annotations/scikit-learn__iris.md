---
dataset_name: scikit-learn/iris
platform: huggingface
card_path: pilot/cards/scikit-learn__iris.md
dataset_revision: 0bda0ce801be0fa2f464ff845a9d5ceae99aad7d
documentation_revision: 0bda0ce801be0fa2f464ff845a9d5ceae99aad7d
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 6
testable: 5
ambiguous: 0
cannot_verify: 1
non_mvp: 1
---

# Claim annotations: scikit-learn/iris

Per-claim annotations for `pilot/cards/scikit-learn__iris.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| value range | 2 |
| class/group balance | 1 |
| column presence/types | 1 |
| non-mvp (outside MVP taxonomy) | 1 |
| row count | 1 |

Testability: **5 testable**, **0 ambiguous**, **1 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **1**.

## Claims

### CLM-0004 — row count

#### Claim

> It includes three iris species with 50 samples each

#### Where it appears

- **Card:** `pilot/cards/scikit-learn__iris.md`
- **Location in documentation:** README.md, body para 2
- **Dataset revision audited:** `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d`
- **Documentation revision audited:** `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d`

#### Evidence

- **Source:** https://huggingface.co/datasets/scikit-learn/iris `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 150

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0005 — class/group balance

#### Claim

> The data set contains 3 classes of 50 instances each, where each class refers to a type of iris plant.

#### Where it appears

- **Card:** `pilot/cards/scikit-learn__iris.md`
- **Location in documentation:** README.md, UCI description para 1
- **Dataset revision audited:** `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d`
- **Documentation revision audited:** `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d`

#### Evidence

- **Source:** https://huggingface.co/datasets/scikit-learn/iris `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** testable
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** class
- **Expected value as stated:** 3 classes x 50 rows

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Restates the 50-per-species claim from a different source paragraph.

### CLM-0006 — column presence/types

#### Claim

> sepal length in cm / sepal width in cm / petal length in cm / petal width in cm / class

#### Where it appears

- **Card:** `pilot/cards/scikit-learn__iris.md`
- **Location in documentation:** README.md, 'Features in this dataset'
- **Dataset revision audited:** `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d`
- **Documentation revision audited:** `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d`

#### Evidence

- **Source:** https://huggingface.co/datasets/scikit-learn/iris `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** SepalLengthCm; SepalWidthCm; PetalLengthCm; PetalWidthCm; Species
- **Expected value as stated:** 5 features

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Card names features descriptively; shipped columns use different capitalisation.

### CLM-0007 — value range

#### Claim

> The 35th sample should be: 4.9,3.1,1.5,0.2,"Iris-setosa" where the error is in the fourth feature.

#### Where it appears

- **Card:** `pilot/cards/scikit-learn__iris.md`
- **Location in documentation:** README.md, UCI description para 3
- **Dataset revision audited:** `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d`
- **Documentation revision audited:** `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d`

#### Evidence

- **Source:** https://huggingface.co/datasets/scikit-learn/iris `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** row 35 (all features)
- **Expected value as stated:** 4.9,3.1,1.5,0.2,Iris-setosa

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Specific expected values for a single row; checkable cell by cell.

### CLM-0008 — value range

#### Claim

> The 38th sample: 4.9,3.6,1.4,0.1,"Iris-setosa" where the errors are in the second and third features.

#### Where it appears

- **Card:** `pilot/cards/scikit-learn__iris.md`
- **Location in documentation:** README.md, UCI description para 3
- **Dataset revision audited:** `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d`
- **Documentation revision audited:** `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d`

#### Evidence

- **Source:** https://huggingface.co/datasets/scikit-learn/iris `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** row 38 (all features)
- **Expected value as stated:** 4.9,3.6,1.4,0.1,Iris-setosa

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0009 — non-mvp (outside MVP taxonomy)

#### Claim

> One class is linearly separable from the other 2; the latter are NOT linearly separable from each other.

#### Where it appears

- **Card:** `pilot/cards/scikit-learn__iris.md`
- **Location in documentation:** README.md, UCI description para 1
- **Dataset revision audited:** `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d`
- **Documentation revision audited:** `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d`

#### Evidence

- **Source:** https://huggingface.co/datasets/scikit-learn/iris `README.md` at the pinned revision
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

A model-geometry property. No MVP claim type can express separability.
