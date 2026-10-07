---
dataset_name: DElmazi/Student_Performance
platform: huggingface
card_path: pilot/cards/DElmazi__Student_Performance.md
dataset_revision: 85a4fba73197d748e4cfd445a5e9c2ed35ca4a21
documentation_revision: 85a4fba73197d748e4cfd445a5e9c2ed35ca4a21
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 1
testable: 0
ambiguous: 0
cannot_verify: 1
non_mvp: 1
---

# Claim annotations: DElmazi/Student_Performance

Per-claim annotations for `pilot/cards/DElmazi__Student_Performance.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| non-mvp (outside MVP taxonomy) | 1 |

Testability: **0 testable**, **0 ambiguous**, **1 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **1**.

## Claims

### CLM-0125 — non-mvp (outside MVP taxonomy)

#### Claim

> (no prose documentation; card body is empty apart from frontmatter)

#### Where it appears

- **Card:** `pilot/cards/DElmazi__Student_Performance.md`
- **Location in documentation:** README.md, entire file
- **Dataset revision audited:** `85a4fba73197d748e4cfd445a5e9c2ed35ca4a21`
- **Documentation revision audited:** `85a4fba73197d748e4cfd445a5e9c2ed35ca4a21`

#### Evidence

- **Source:** https://huggingface.co/datasets/DElmazi/Student_Performance `README.md` at the pinned revision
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

129-byte card: license, task_categories, language, tags, size_categories n<1K. Zero claims for a 1,044-row, 33-column dataset that also ships two separate CSVs.
