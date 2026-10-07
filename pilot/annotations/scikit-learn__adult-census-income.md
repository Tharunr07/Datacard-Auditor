---
dataset_name: scikit-learn/adult-census-income
platform: huggingface
card_path: pilot/cards/scikit-learn__adult-census-income.md
dataset_revision: fbeef6ec0e6fd88a5028b94683144000a6b380d5
documentation_revision: fbeef6ec0e6fd88a5028b94683144000a6b380d5
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 3
testable: 0
ambiguous: 1
cannot_verify: 2
non_mvp: 0
---

# Claim annotations: scikit-learn/adult-census-income

Per-claim annotations for `pilot/cards/scikit-learn__adult-census-income.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| class/group balance | 1 |
| date range | 1 |
| value range | 1 |

Testability: **0 testable**, **1 ambiguous**, **2 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **0**.

## Claims

### CLM-0001 — value range

#### Claim

> A set of reasonably clean records was extracted using the following conditions: ((AAGE>16) && (AGI>100) && (AFNLWGT>1) && (HRSWK>0))

#### Where it appears

- **Card:** `pilot/cards/scikit-learn__adult-census-income.md`
- **Location in documentation:** README.md, body para 2
- **Dataset revision audited:** `fbeef6ec0e6fd88a5028b94683144000a6b380d5`
- **Documentation revision audited:** `fbeef6ec0e6fd88a5028b94683144000a6b380d5`

#### Evidence

- **Source:** https://huggingface.co/datasets/scikit-learn/adult-census-income `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** ambiguous
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** age; fnlwgt
- **Expected value as stated:** age>16 and fnlwgt>1

#### Reasoning

The documentation asserts something checkable in principle, but the statement is approximate, self-contradictory, or missing the precision a checker would need. Any future verdict would depend on an interpretation the publisher has not pinned down.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Document names CPS variables AAGE/AGI/AFNLWGT/HRSWK, but the shipped columns are age/fnlwgt etc. Mapping is not stated.

### CLM-0002 — date range

#### Claim

> This data was extracted from the 1994 Census bureau database by Ronny Kohavi and Barry Becker

#### Where it appears

- **Card:** `pilot/cards/scikit-learn__adult-census-income.md`
- **Location in documentation:** README.md, body para 2
- **Dataset revision audited:** `fbeef6ec0e6fd88a5028b94683144000a6b380d5`
- **Documentation revision audited:** `fbeef6ec0e6fd88a5028b94683144000a6b380d5`

#### Evidence

- **Source:** https://huggingface.co/datasets/scikit-learn/adult-census-income `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** date range
- **Testability:** cannot-verify
- **Applicable checker (not yet implemented):** `date_range_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 1994

#### Reasoning

The statement is not a property of the shipped table. It describes provenance, a modelling property, a derivation method, or the absence of documentation, and the MVP checkers have no defined target for it.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Collection year of the source, not a range on any column. No date column exists to check it against.

### CLM-0003 — class/group balance

#### Claim

> The prediction task is to determine whether a person makes over $50K a year.

#### Where it appears

- **Card:** `pilot/cards/scikit-learn__adult-census-income.md`
- **Location in documentation:** README.md, body para 2
- **Dataset revision audited:** `fbeef6ec0e6fd88a5028b94683144000a6b380d5`
- **Documentation revision audited:** `fbeef6ec0e6fd88a5028b94683144000a6b380d5`

#### Evidence

- **Source:** https://huggingface.co/datasets/scikit-learn/adult-census-income `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** cannot-verify
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** >50000 USD

#### Reasoning

The statement is not a property of the shipped table. It describes provenance, a modelling property, a derivation method, or the absence of documentation, and the MVP checkers have no defined target for it.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Defines a target threshold, not a stated class distribution. MVP has no claim type for target definition.
