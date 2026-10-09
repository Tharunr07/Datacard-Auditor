---
dataset_name: inGeniia/german-credit-risk_credit-scoring_mlp
platform: huggingface
card_path: pilot/cards/inGeniia__german-credit-risk_credit-scoring_mlp.md
dataset_revision: b92e8837dc468a7bbb0e9172ea5e098217ff14ee
documentation_revision: b92e8837dc468a7bbb0e9172ea5e098217ff14ee
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 5
testable: 3
ambiguous: 0
cannot_verify: 0
non_mvp: 1
derived_children: 10
---

# Claim annotations: inGeniia/german-credit-risk_credit-scoring_mlp

Per-claim annotations for `pilot/cards/inGeniia__german-credit-risk_credit-scoring_mlp.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| column presence/types | 2 |
| class/group balance | 1 |
| non-mvp (outside MVP taxonomy) | 1 |
| value range | 1 |

Testability: **3 testable**, **0 ambiguous**, **0 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **1**.

## Claims

### CLM-0082 — column presence/types

#### Claim

> Column table: Age, Sex, Job, Housing, Saving accounts, Checking account, Credit amount, Duration, Purpose, Risk

#### Where it appears

- **Card:** `pilot/cards/inGeniia__german-credit-risk_credit-scoring_mlp.md`
- **Location in documentation:** README.md, 'Estructura del Dataset'
- **Dataset revision audited:** `b92e8837dc468a7bbb0e9172ea5e098217ff14ee`
- **Documentation revision audited:** `b92e8837dc468a7bbb0e9172ea5e098217ff14ee`

#### Evidence

- **Source:** https://huggingface.co/datasets/inGeniia/german-credit-risk_credit-scoring_mlp `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** 10 columns
- **Expected value as stated:** 10 columns

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Card is written in Spanish.

#### Superseded by atomic children (Protocol 1.1, Section 6.3)

This aggregate parent is **no longer a scored claim**. It was split into 10 atomic children (`CLM-0204` through `CLM-0213`), one per documented unit. The Phase 1 annotation above is retained as the human-readable audit record of what the publisher documents; the parent row itself has been removed from the register and must not be counted.

Every child carries `parent_claim_id` pointing back to this claim, together with its own verbatim quote, claim type, parameters and documented source span in `pilot/annotations/claims.split-manifest.csv`.

### CLM-0083 — value range

#### Claim

> `Job` | Nivel de empleo (0-3) | Numerico/Cat

#### Where it appears

- **Card:** `pilot/cards/inGeniia__german-credit-risk_credit-scoring_mlp.md`
- **Location in documentation:** README.md, 'Estructura del Dataset' table
- **Dataset revision audited:** `b92e8837dc468a7bbb0e9172ea5e098217ff14ee`
- **Documentation revision audited:** `b92e8837dc468a7bbb0e9172ea5e098217ff14ee`

#### Evidence

- **Source:** https://huggingface.co/datasets/inGeniia/german-credit-risk_credit-scoring_mlp `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** Job
- **Expected value as stated:** 0..3

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0084 — class/group balance

#### Claim

> **`Risk`** | **Variable Objetivo (Good / Bad)** | **Categorico**

#### Where it appears

- **Card:** `pilot/cards/inGeniia__german-credit-risk_credit-scoring_mlp.md`
- **Location in documentation:** README.md, 'Estructura del Dataset' table
- **Dataset revision audited:** `b92e8837dc468a7bbb0e9172ea5e098217ff14ee`
- **Documentation revision audited:** `b92e8837dc468a7bbb0e9172ea5e098217ff14ee`

#### Evidence

- **Source:** https://huggingface.co/datasets/inGeniia/german-credit-risk_credit-scoring_mlp `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** testable
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** Risk
- **Expected value as stated:** 2 classes

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0085 — column presence/types

#### Claim

> `Age` | Edad del cliente | Numerico

#### Where it appears

- **Card:** `pilot/cards/inGeniia__german-credit-risk_credit-scoring_mlp.md`
- **Location in documentation:** README.md, 'Estructura del Dataset' table
- **Dataset revision audited:** `b92e8837dc468a7bbb0e9172ea5e098217ff14ee`
- **Documentation revision audited:** `b92e8837dc468a7bbb0e9172ea5e098217ff14ee`

#### Evidence

- **Source:** https://huggingface.co/datasets/inGeniia/german-credit-risk_credit-scoring_mlp `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** Age
- **Expected value as stated:** numeric

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Shipped dataset has an extra leading 'Unnamed: 0' column not listed in the card.

### CLM-0086 — non-mvp (outside MVP taxonomy)

#### Claim

> Fuente Original: UCI Machine Learning Repository (Statlog German Credit Data).

#### Where it appears

- **Card:** `pilot/cards/inGeniia__german-credit-risk_credit-scoring_mlp.md`
- **Location in documentation:** README.md, 'Creditos'
- **Dataset revision audited:** `b92e8837dc468a7bbb0e9172ea5e098217ff14ee`
- **Documentation revision audited:** `b92e8837dc468a7bbb0e9172ea5e098217ff14ee`

#### Evidence

- **Source:** https://huggingface.co/datasets/inGeniia/german-credit-risk_credit-scoring_mlp `README.md` at the pinned revision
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

Provenance pointer with no machine-checkable consequence.
