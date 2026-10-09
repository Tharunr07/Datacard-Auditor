---
dataset_name: SAMPOQ/supply-chain-10k
platform: huggingface
card_path: pilot/cards/SAMPOQ__supply-chain-10k.md
dataset_revision: 3a57d9f072c88fefb1761d7c694e79a77dabf76d
documentation_revision: 3a57d9f072c88fefb1761d7c694e79a77dabf76d
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 12
testable: 10
ambiguous: 0
cannot_verify: 0
non_mvp: 1
derived_children: 9
---

# Claim annotations: SAMPOQ/supply-chain-10k

Per-claim annotations for `pilot/cards/SAMPOQ__supply-chain-10k.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| class/group balance | 2 |
| date range | 2 |
| missing values | 2 |
| value range | 2 |
| column presence/types | 1 |
| duplicates | 1 |
| non-mvp (outside MVP taxonomy) | 1 |
| row count | 1 |

Testability: **10 testable**, **0 ambiguous**, **0 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **1**.

## Claims

### CLM-0088 — row count

#### Claim

> **16,106 rows across 2,643 filers**, of which 3,560 resolve to a counterparty we also cover.

#### Where it appears

- **Card:** `pilot/cards/SAMPOQ__supply-chain-10k.md`
- **Location in documentation:** README.md, Overview para 1
- **Dataset revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`
- **Documentation revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`

#### Evidence

- **Source:** https://huggingface.co/datasets/SAMPOQ/supply-chain-10k `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 16106

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0089 — class/group balance

#### Claim

> **16,106 rows across 2,643 filers**, of which 3,560 resolve to a counterparty we also cover.

#### Where it appears

- **Card:** `pilot/cards/SAMPOQ__supply-chain-10k.md`
- **Location in documentation:** README.md, Overview para 1
- **Dataset revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`
- **Documentation revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`

#### Evidence

- **Source:** https://huggingface.co/datasets/SAMPOQ/supply-chain-10k `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** testable
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** source_cik; related_ticker
- **Expected value as stated:** 2643 filers; 3560 resolved

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0090 — date range

#### Claim

> The files here are a **mirror, refreshed weekly**, covering filings through **2026-08-31**.

#### Where it appears

- **Card:** `pilot/cards/SAMPOQ__supply-chain-10k.md`
- **Location in documentation:** README.md, 'Which copy to cite'
- **Dataset revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`
- **Documentation revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`

#### Evidence

- **Source:** https://huggingface.co/datasets/SAMPOQ/supply-chain-10k `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** date range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `date_range_check`
- **Referenced column(s):** filing_date
- **Expected value as stated:** <= 2026-08-31

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0091 — column presence/types

#### Claim

> Columns table: source_ticker, source_cik, source_name, relation_type, related_name, related_ticker, filing_date, filing_accession, collected_at

#### Where it appears

- **Card:** `pilot/cards/SAMPOQ__supply-chain-10k.md`
- **Location in documentation:** README.md, 'Columns'
- **Dataset revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`
- **Documentation revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`

#### Evidence

- **Source:** https://huggingface.co/datasets/SAMPOQ/supply-chain-10k `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** 9 columns
- **Expected value as stated:** 9 columns with declared types

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

#### Superseded by atomic children (Protocol 1.1, Section 6.3)

This aggregate parent is **no longer a scored claim**. It was split into 9 atomic children (`CLM-0214` through `CLM-0222`), one per documented unit. The Phase 1 annotation above is retained as the human-readable audit record of what the publisher documents; the parent row itself has been removed from the register and must not be counted.

Every child carries `parent_claim_id` pointing back to this claim, together with its own verbatim quote, claim type, parameters and documented source span in `pilot/annotations/claims.split-manifest.csv`.

### CLM-0092 — value range

#### Claim

> source_cik | string | SEC Central Index Key of the filer, zero-padded to 10 digits.

#### Where it appears

- **Card:** `pilot/cards/SAMPOQ__supply-chain-10k.md`
- **Location in documentation:** README.md, 'Columns'
- **Dataset revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`
- **Documentation revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`

#### Evidence

- **Source:** https://huggingface.co/datasets/SAMPOQ/supply-chain-10k `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** source_cik
- **Expected value as stated:** 10 chars, zero-padded

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0093 — value range

#### Claim

> relation_type | enum | 'customer' if the filer sells to the counterparty, 'supplier' if it buys from it.

#### Where it appears

- **Card:** `pilot/cards/SAMPOQ__supply-chain-10k.md`
- **Location in documentation:** README.md, 'Columns'
- **Dataset revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`
- **Documentation revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`

#### Evidence

- **Source:** https://huggingface.co/datasets/SAMPOQ/supply-chain-10k `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** relation_type
- **Expected value as stated:** {customer, supplier}

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0094 — missing values

#### Claim

> filing_date | date | ... Never empty - this is the column the snapshot is cut on, and rows without a filing on record are not published.

#### Where it appears

- **Card:** `pilot/cards/SAMPOQ__supply-chain-10k.md`
- **Location in documentation:** README.md, 'Columns'
- **Dataset revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`
- **Documentation revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`

#### Evidence

- **Source:** https://huggingface.co/datasets/SAMPOQ/supply-chain-10k `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** missing values
- **Testability:** testable
- **Applicable checker (not yet implemented):** `missing_values_check`
- **Referenced column(s):** filing_date
- **Expected value as stated:** 0 missing

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0095 — missing values

#### Claim

> related_ticker | ... empty when it does not (common for private and foreign counterparties). An empty value means unresolved, never absent.

#### Where it appears

- **Card:** `pilot/cards/SAMPOQ__supply-chain-10k.md`
- **Location in documentation:** README.md, 'Columns'
- **Dataset revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`
- **Documentation revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`

#### Evidence

- **Source:** https://huggingface.co/datasets/SAMPOQ/supply-chain-10k `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** missing values
- **Testability:** testable
- **Applicable checker (not yet implemented):** `missing_values_check`
- **Referenced column(s):** related_ticker
- **Expected value as stated:** partially empty by design

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0096 — duplicates

#### Claim

> **Direction is the filer's point of view.** The same pair can appear twice, from both sides, and the two filings don't always agree.

#### Where it appears

- **Card:** `pilot/cards/SAMPOQ__supply-chain-10k.md`
- **Location in documentation:** README.md, 'What this is not'
- **Dataset revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`
- **Documentation revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`

#### Evidence

- **Source:** https://huggingface.co/datasets/SAMPOQ/supply-chain-10k `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** duplicates
- **Testability:** testable
- **Applicable checker (not yet implemented):** `duplicates_check`
- **Referenced column(s):** source_cik; related_name
- **Expected value as stated:** duplicates expected

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Explicitly declares that duplicate entity pairs are intentional. A duplicates_check must not flag these.

### CLM-0097 — class/group balance

#### Claim

> **`related_name` is verbatim, and not normalised.** 11,573 distinct strings appear across 16,106 rows

#### Where it appears

- **Card:** `pilot/cards/SAMPOQ__supply-chain-10k.md`
- **Location in documentation:** README.md, 'What this is not'
- **Dataset revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`
- **Documentation revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`

#### Evidence

- **Source:** https://huggingface.co/datasets/SAMPOQ/supply-chain-10k `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** testable
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** related_name
- **Expected value as stated:** 11573 distinct of 16106

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0098 — date range

#### Claim

> **The history is thin, and the date range flatters it.** 15,822 of the 16,106 rows come from filings in the last 2 years.

#### Where it appears

- **Card:** `pilot/cards/SAMPOQ__supply-chain-10k.md`
- **Location in documentation:** README.md, 'What this is not'
- **Dataset revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`
- **Documentation revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`

#### Evidence

- **Source:** https://huggingface.co/datasets/SAMPOQ/supply-chain-10k `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** date range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `date_range_check`
- **Referenced column(s):** filing_date
- **Expected value as stated:** 15822 rows within 2 years

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0099 — non-mvp (outside MVP taxonomy)

#### Claim

> Extraction is automated. Relationships are read out of filing text by a language model, not by a human analyst. The dataset is auditable - every row names its source document - rather than audited.

#### Where it appears

- **Card:** `pilot/cards/SAMPOQ__supply-chain-10k.md`
- **Location in documentation:** README.md, 'What this is not'
- **Dataset revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`
- **Documentation revision audited:** `3a57d9f072c88fefb1761d7c694e79a77dabf76d`

#### Evidence

- **Source:** https://huggingface.co/datasets/SAMPOQ/supply-chain-10k `README.md` at the pinned revision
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

Discloses LLM-based extraction. MVP has no claim type for extraction provenance, which matters directly for this project's roadmap.
