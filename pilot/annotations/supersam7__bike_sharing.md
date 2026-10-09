---
dataset_name: supersam7/bike_sharing
platform: huggingface
card_path: pilot/cards/supersam7__bike_sharing.md
dataset_revision: 20979349d5ca16c8124c34308394ff21f0f12909
documentation_revision: 20979349d5ca16c8124c34308394ff21f0f12909
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 1
testable: 0
ambiguous: 0
cannot_verify: 1
non_mvp: 1
---

# Claim annotations: supersam7/bike_sharing

Per-claim annotations for `pilot/cards/supersam7__bike_sharing.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| documentation presence | 1 |

Testability: **0 testable**, **0 ambiguous**, **1 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **1**.

## Claims

### CLM-0022 — documentation presence

#### Claim

> license: mit
> tags:
> - bike rental data
> - transportation
> - urban mobility

#### Where it appears

- **Card:** `pilot/cards/supersam7__bike_sharing.md`
- **Location in documentation:** README.md, entire file
- **Dataset revision audited:** `20979349d5ca16c8124c34308394ff21f0f12909`
- **Documentation revision audited:** `20979349d5ca16c8124c34308394ff21f0f12909`

#### Evidence

- **Source:** https://huggingface.co/datasets/supersam7/bike_sharing `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** documentation presence
- **Testability:** cannot-verify
- **Applicable checker (not yet implemented):** `none (no checker implemented)`
- **Referenced column(s):** n/a
- **Expected value as stated:** n/a

#### Reasoning

This is a Phase-2 `documentation presence` observation: the card exists but contains no prose
about the data, only license and tag metadata. The quoted span is the card's entire body, so the
absence is self-evidencing. It remains non-MVP and has no checker.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

79-byte card: license: mit plus tags bike rental data / transportation / urban mobility. Zero factual claims to test. A blank card is the finding.
