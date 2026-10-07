---
dataset_name: khoaguin/pima-indians-diabetes-database
platform: huggingface
card_path: pilot/cards/khoaguin__pima-indians-diabetes-database.md
dataset_revision: 3515e6998654696a82b011e9fd2d58f8cda0cbc3
documentation_revision: 3515e6998654696a82b011e9fd2d58f8cda0cbc3
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 3
testable: 1
ambiguous: 1
cannot_verify: 1
non_mvp: 1
---

# Claim annotations: khoaguin/pima-indians-diabetes-database

Per-claim annotations for `pilot/cards/khoaguin__pima-indians-diabetes-database.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| row count | 2 |
| non-mvp (outside MVP taxonomy) | 1 |

Testability: **1 testable**, **1 ambiguous**, **1 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **1**.

## Claims

### CLM-0122 — row count

#### Claim

> **Mock data**: The mock data is a smaller dataset (10 rows for both train and test)

#### Where it appears

- **Card:** `pilot/cards/khoaguin__pima-indians-diabetes-database.md`
- **Location in documentation:** README.md, split list
- **Dataset revision audited:** `3515e6998654696a82b011e9fd2d58f8cda0cbc3`
- **Documentation revision audited:** `3515e6998654696a82b011e9fd2d58f8cda0cbc3`

#### Evidence

- **Source:** https://huggingface.co/datasets/khoaguin/pima-indians-diabetes-database `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 10 train + 10 test

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0123 — row count

#### Claim

> **Private data**: Each private data contains 123-125 rows for training, and 32-33 rows for testing.

#### Where it appears

- **Card:** `pilot/cards/khoaguin__pima-indians-diabetes-database.md`
- **Location in documentation:** README.md, split list
- **Dataset revision audited:** `3515e6998654696a82b011e9fd2d58f8cda0cbc3`
- **Documentation revision audited:** `3515e6998654696a82b011e9fd2d58f8cda0cbc3`

#### Evidence

- **Source:** https://huggingface.co/datasets/khoaguin/pima-indians-diabetes-database `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** ambiguous
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 123-125 train; 32-33 test

#### Reasoning

The documentation asserts something checkable in principle, but the statement is approximate, self-contradictory, or missing the precision a checker would need. Any future verdict would depend on an interpretation the publisher has not pinned down.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Ranges, not exact counts. Also describes four named splits; the published config exposes a single train split.

### CLM-0124 — non-mvp (outside MVP taxonomy)

#### Claim

> This directory contains split datasets of Pima Indians Diabetes Database

#### Where it appears

- **Card:** `pilot/cards/khoaguin__pima-indians-diabetes-database.md`
- **Location in documentation:** README.md, para 1
- **Dataset revision audited:** `3515e6998654696a82b011e9fd2d58f8cda0cbc3`
- **Documentation revision audited:** `3515e6998654696a82b011e9fd2d58f8cda0cbc3`

#### Evidence

- **Source:** https://huggingface.co/datasets/khoaguin/pima-indians-diabetes-database `README.md` at the pinned revision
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

Points at Kaggle for the original. No column list, no units, no missing-value policy.
