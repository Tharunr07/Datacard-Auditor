---
dataset_name: codesignal/wine-quality
platform: huggingface
card_path: pilot/cards/codesignal__wine-quality.md
dataset_revision: a90690dd91e947252ac664b495fb043ca545da23
documentation_revision: a90690dd91e947252ac664b495fb043ca545da23
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 3
testable: 2
ambiguous: 0
cannot_verify: 0
non_mvp: 0
derived_children: 12
---

# Claim annotations: codesignal/wine-quality

Per-claim annotations for `pilot/cards/codesignal__wine-quality.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| row count | 2 |
| column presence/types | 1 |

Testability: **2 testable**, **0 ambiguous**, **0 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **0**.

## Claims

### CLM-0010 — row count

#### Claim

> splits: - name: red / num_examples: 1599

#### Where it appears

- **Card:** `pilot/cards/codesignal__wine-quality.md`
- **Location in documentation:** README.md, YAML dataset_info.splits
- **Dataset revision audited:** `a90690dd91e947252ac664b495fb043ca545da23`
- **Documentation revision audited:** `a90690dd91e947252ac664b495fb043ca545da23`

#### Evidence

- **Source:** https://huggingface.co/datasets/codesignal/wine-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 1599

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0011 — row count

#### Claim

> splits: - name: white / num_examples: 4898

#### Where it appears

- **Card:** `pilot/cards/codesignal__wine-quality.md`
- **Location in documentation:** README.md, YAML dataset_info.splits
- **Dataset revision audited:** `a90690dd91e947252ac664b495fb043ca545da23`
- **Documentation revision audited:** `a90690dd91e947252ac664b495fb043ca545da23`

#### Evidence

- **Source:** https://huggingface.co/datasets/codesignal/wine-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 4898

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0012 — column presence/types

#### Claim

> dataset_info.features: fixed acidity, volatile acidity, citric acid, residual sugar, chlorides, free sulfur dioxide, total sulfur dioxide, density, pH, sulphates, alcohol, quality

#### Where it appears

- **Card:** `pilot/cards/codesignal__wine-quality.md`
- **Location in documentation:** README.md, YAML dataset_info.features
- **Dataset revision audited:** `a90690dd91e947252ac664b495fb043ca545da23`
- **Documentation revision audited:** `a90690dd91e947252ac664b495fb043ca545da23`

#### Evidence

- **Source:** https://huggingface.co/datasets/codesignal/wine-quality `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** 12 features
- **Expected value as stated:** 12 columns

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

quality declared int64, the other 11 float64.

#### Superseded by atomic children (Protocol 1.1, Section 6.3)

This aggregate parent is **no longer a scored claim**. It was split into 12 atomic children (`CLM-0126` through `CLM-0137`), one per documented unit. The Phase 1 annotation above is retained as the human-readable audit record of what the publisher documents; the parent row itself has been removed from the register and must not be counted.

Every child carries `parent_claim_id` pointing back to this claim, together with its own verbatim quote, claim type, parameters and documented source span in `pilot/annotations/claims.split-manifest.csv`.
