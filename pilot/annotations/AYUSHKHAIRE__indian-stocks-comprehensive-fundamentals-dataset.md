---
dataset_name: AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset
platform: huggingface
card_path: pilot/cards/AYUSHKHAIRE__indian-stocks-comprehensive-fundamentals-dataset.md
dataset_revision: 68c73e1239af3f96cfee6bd487e828bd7514535a
documentation_revision: 68c73e1239af3f96cfee6bd487e828bd7514535a
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 8
testable: 6
ambiguous: 0
cannot_verify: 2
non_mvp: 1
---

# Claim annotations: AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset

Per-claim annotations for `pilot/cards/AYUSHKHAIRE__indian-stocks-comprehensive-fundamentals-dataset.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| missing values | 2 |
| row count | 2 |
| class/group balance | 1 |
| column presence/types | 1 |
| date range | 1 |
| non-mvp (outside MVP taxonomy) | 1 |

Testability: **6 testable**, **0 ambiguous**, **2 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **1**.

## Claims

### CLM-0074 — row count

#### Claim

> Total Number of stocks : 5752

#### Where it appears

- **Card:** `pilot/cards/AYUSHKHAIRE__indian-stocks-comprehensive-fundamentals-dataset.md`
- **Location in documentation:** README.md, 'Highlights'
- **Dataset revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`
- **Documentation revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`

#### Evidence

- **Source:** https://huggingface.co/datasets/AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** 5752 files
- **Expected value as stated:** 5752

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0075 — row count

#### Claim

> They are stored in 5752 individual files.

#### Where it appears

- **Card:** `pilot/cards/AYUSHKHAIRE__indian-stocks-comprehensive-fundamentals-dataset.md`
- **Location in documentation:** README.md, 'Usage Notes'
- **Dataset revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`
- **Documentation revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`

#### Evidence

- **Source:** https://huggingface.co/datasets/AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** 5752 files
- **Expected value as stated:** 5752

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Restates the Highlights count. Unit is files, not rows: the payload is nested JSON, so row_count_check has no defined target.

### CLM-0076 — column presence/types

#### Claim

> Each company file contains a root object broken down into **7 primary keys**: ratios, peers, quarters, profit_loss, balance_sheet, cash_flows, share_holding_pattern

#### Where it appears

- **Card:** `pilot/cards/AYUSHKHAIRE__indian-stocks-comprehensive-fundamentals-dataset.md`
- **Location in documentation:** README.md, 'JSON Root Nodes'
- **Dataset revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`
- **Documentation revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`

#### Evidence

- **Source:** https://huggingface.co/datasets/AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** 7 JSON keys
- **Expected value as stated:** 7 keys

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0077 — class/group balance

#### Claim

> Stakeholder Classes: Promoters +, FIIs +, DIIs +, Public +, Government +

#### Where it appears

- **Card:** `pilot/cards/AYUSHKHAIRE__indian-stocks-comprehensive-fundamentals-dataset.md`
- **Location in documentation:** README.md, 'share_holding_pattern'
- **Dataset revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`
- **Documentation revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`

#### Evidence

- **Source:** https://huggingface.co/datasets/AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** testable
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** share_holding_pattern
- **Expected value as stated:** 5 classes

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0078 — missing values

#### Claim

> Note : Peers can be empty if information is unavailable .

#### Where it appears

- **Card:** `pilot/cards/AYUSHKHAIRE__indian-stocks-comprehensive-fundamentals-dataset.md`
- **Location in documentation:** README.md, 'JSON Root Nodes'
- **Dataset revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`
- **Documentation revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`

#### Evidence

- **Source:** https://huggingface.co/datasets/AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** missing values
- **Testability:** testable
- **Applicable checker (not yet implemented):** `missing_values_check`
- **Referenced column(s):** peers
- **Expected value as stated:** may be empty

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0079 — missing values

#### Claim

> Missing Values: Certain fields may be absent for companies with limited reporting histories or unavailable disclosures on the source platform.

#### Where it appears

- **Card:** `pilot/cards/AYUSHKHAIRE__indian-stocks-comprehensive-fundamentals-dataset.md`
- **Location in documentation:** README.md, 'Data Cleaning Notes for Users'
- **Dataset revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`
- **Documentation revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`

#### Evidence

- **Source:** https://huggingface.co/datasets/AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** missing values
- **Testability:** testable
- **Applicable checker (not yet implemented):** `missing_values_check`
- **Referenced column(s):** all
- **Expected value as stated:** may be absent

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0080 — date range

#### Claim

> last updated on *Sunday, 04 Oct 2026 21:24:42 +0000*

#### Where it appears

- **Card:** `pilot/cards/AYUSHKHAIRE__indian-stocks-comprehensive-fundamentals-dataset.md`
- **Location in documentation:** README.md, 'Status'
- **Dataset revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`
- **Documentation revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`

#### Evidence

- **Source:** https://huggingface.co/datasets/AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** date range
- **Testability:** cannot-verify
- **Applicable checker (not yet implemented):** `date_range_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 2026-10-04

#### Reasoning

The statement is not a property of the shipped table. It describes provenance, a modelling property, a derivation method, or the absence of documentation, and the MVP checkers have no defined target for it.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Snapshot timestamp, not a data range. No date column is described.

### CLM-0081 — non-mvp (outside MVP taxonomy)

#### Claim

> String Formatting: Raw metrics contain local visual formatting such as commas (`11,257`), currency tags, and trailing percentages (`11%`). Users will need to strip these symbols when casting fields to floats or integers.

#### Where it appears

- **Card:** `pilot/cards/AYUSHKHAIRE__indian-stocks-comprehensive-fundamentals-dataset.md`
- **Location in documentation:** README.md, 'Data Cleaning Notes for Users'
- **Dataset revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`
- **Documentation revision audited:** `68c73e1239af3f96cfee6bd487e828bd7514535a`

#### Evidence

- **Source:** https://huggingface.co/datasets/AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset `README.md` at the pinned revision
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

Values are dirty strings, so value_range_check cannot compare numerically without a cleaning step. Needs a data-quality claim type.
