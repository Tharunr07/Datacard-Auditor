---
dataset_name: avihayamor/US_flight-delay-2024
platform: huggingface
card_path: pilot/cards/avihayamor__US_flight-delay-2024.md
dataset_revision: 12f59eedda47052143417d72a04c142b9805e4f1
documentation_revision: 12f59eedda47052143417d72a04c142b9805e4f1
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 10
testable: 5
ambiguous: 4
cannot_verify: 1
non_mvp: 1
---

# Claim annotations: avihayamor/US_flight-delay-2024

Per-claim annotations for `pilot/cards/avihayamor__US_flight-delay-2024.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| class/group balance | 2 |
| missing values | 2 |
| column presence/types | 1 |
| date range | 1 |
| duplicates | 1 |
| non-mvp (outside MVP taxonomy) | 1 |
| row count | 1 |
| value range | 1 |

Testability: **5 testable**, **4 ambiguous**, **1 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **1**.

## Claims

### CLM-0023 — row count

#### Claim

> **Size:** 100,000 rows sampled, 35 columns

#### Where it appears

- **Card:** `pilot/cards/avihayamor__US_flight-delay-2024.md`
- **Location in documentation:** README.md, 'Dataset Overview'
- **Dataset revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`
- **Documentation revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`

#### Evidence

- **Source:** https://huggingface.co/datasets/avihayamor/US_flight-delay-2024 `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** row count
- **Testability:** testable
- **Applicable checker (not yet implemented):** `row_count_check`
- **Referenced column(s):** n/a
- **Expected value as stated:** 100000 rows; 35 columns

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Row and column count stated together as one compound claim; split into two atomic claims here.

### CLM-0024 — column presence/types

#### Claim

> **Size:** 100,000 rows sampled, 35 columns

#### Where it appears

- **Card:** `pilot/cards/avihayamor__US_flight-delay-2024.md`
- **Location in documentation:** README.md, 'Dataset Overview'
- **Dataset revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`
- **Documentation revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`

#### Evidence

- **Source:** https://huggingface.co/datasets/avihayamor/US_flight-delay-2024 `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** 35 named columns
- **Expected value as stated:** 35 columns

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0025 — missing values

#### Claim

> Removed rows with missing `arr_delay` values

#### Where it appears

- **Card:** `pilot/cards/avihayamor__US_flight-delay-2024.md`
- **Location in documentation:** README.md, 'Data Cleaning Decisions'
- **Dataset revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`
- **Documentation revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`

#### Evidence

- **Source:** https://huggingface.co/datasets/avihayamor/US_flight-delay-2024 `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** missing values
- **Testability:** testable
- **Applicable checker (not yet implemented):** `missing_values_check`
- **Referenced column(s):** arr_delay
- **Expected value as stated:** 0 missing

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0026 — duplicates

#### Claim

> No duplicate rows were found

#### Where it appears

- **Card:** `pilot/cards/avihayamor__US_flight-delay-2024.md`
- **Location in documentation:** README.md, 'Data Cleaning Decisions'
- **Dataset revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`
- **Documentation revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`

#### Evidence

- **Source:** https://huggingface.co/datasets/avihayamor/US_flight-delay-2024 `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** duplicates
- **Testability:** testable
- **Applicable checker (not yet implemented):** `duplicates_check`
- **Referenced column(s):** all rows
- **Expected value as stated:** 0 duplicate rows

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0027 — value range

#### Claim

> Removed extreme outliers: delays below -100 or above +300 minutes (less than 0.3% of data)

#### Where it appears

- **Card:** `pilot/cards/avihayamor__US_flight-delay-2024.md`
- **Location in documentation:** README.md, 'Data Cleaning Decisions'
- **Dataset revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`
- **Documentation revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`

#### Evidence

- **Source:** https://huggingface.co/datasets/avihayamor/US_flight-delay-2024 `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** arr_delay
- **Expected value as stated:** -100 <= arr_delay <= 300

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

States the retained interval after removing outliers.

### CLM-0028 — missing values

#### Claim

> Removed cancelled flights (`cancelled == 0`) - they have no arrival time

#### Where it appears

- **Card:** `pilot/cards/avihayamor__US_flight-delay-2024.md`
- **Location in documentation:** README.md, 'Data Cleaning Decisions'
- **Dataset revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`
- **Documentation revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`

#### Evidence

- **Source:** https://huggingface.co/datasets/avihayamor/US_flight-delay-2024 `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** missing values
- **Testability:** ambiguous
- **Applicable checker (not yet implemented):** `missing_values_check`
- **Referenced column(s):** cancelled
- **Expected value as stated:** unclear

#### Reasoning

The documentation asserts something checkable in principle, but the statement is approximate, self-contradictory, or missing the precision a checker would need. Any future verdict would depend on an interpretation the publisher has not pinned down.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Self-contradictory as written: cancelled == 0 means the flight was NOT cancelled. The stated filter contradicts its own rationale.

### CLM-0029 — date range

#### Claim

> U.S. Flight Delay Dataset - 2024

#### Where it appears

- **Card:** `pilot/cards/avihayamor__US_flight-delay-2024.md`
- **Location in documentation:** README.md, H1
- **Dataset revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`
- **Documentation revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`

#### Evidence

- **Source:** https://huggingface.co/datasets/avihayamor/US_flight-delay-2024 `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** date range
- **Testability:** ambiguous
- **Applicable checker (not yet implemented):** `date_range_check`
- **Referenced column(s):** fl_date
- **Expected value as stated:** 2024-01-01..2024-12-31

#### Reasoning

The documentation asserts something checkable in principle, but the statement is approximate, self-contradictory, or missing the precision a checker would need. Any future verdict would depend on an interpretation the publisher has not pinned down.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Year appears only in the title; no explicit date range is stated.

### CLM-0030 — class/group balance

#### Claim

> Florida airports showed the highest average delays in the sample

#### Where it appears

- **Card:** `pilot/cards/avihayamor__US_flight-delay-2024.md`
- **Location in documentation:** README.md, 'Key Findings'
- **Dataset revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`
- **Documentation revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`

#### Evidence

- **Source:** https://huggingface.co/datasets/avihayamor/US_flight-delay-2024 `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** ambiguous
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** origin_state_nm
- **Expected value as stated:** FL highest mean arr_delay

#### Reasoning

The documentation asserts something checkable in principle, but the statement is approximate, self-contradictory, or missing the precision a checker would need. Any future verdict would depend on an interpretation the publisher has not pinned down.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

A ranking, not a stated balance. No numeric expectation given.

### CLM-0031 — class/group balance

#### Claim

> B6 (JetBlue) and NK (Spirit) have the highest average delays (~9-16 minutes late)

#### Where it appears

- **Card:** `pilot/cards/avihayamor__US_flight-delay-2024.md`
- **Location in documentation:** README.md, Q1 Insight
- **Dataset revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`
- **Documentation revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`

#### Evidence

- **Source:** https://huggingface.co/datasets/avihayamor/US_flight-delay-2024 `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** ambiguous
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** op_unique_carrier
- **Expected value as stated:** B6, NK highest mean arr_delay

#### Reasoning

The documentation asserts something checkable in principle, but the statement is approximate, self-contradictory, or missing the precision a checker would need. Any future verdict would depend on an interpretation the publisher has not pinned down.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Approximate means (~9-16) with a tilde; not a checkable value.

### CLM-0032 — non-mvp (outside MVP taxonomy)

#### Claim

> Flights that depart late usually arrive late (`0.90 correlation`)

#### Where it appears

- **Card:** `pilot/cards/avihayamor__US_flight-delay-2024.md`
- **Location in documentation:** README.md, 'Key Findings'
- **Dataset revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`
- **Documentation revision audited:** `12f59eedda47052143417d72a04c142b9805e4f1`

#### Evidence

- **Source:** https://huggingface.co/datasets/avihayamor/US_flight-delay-2024 `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** non-mvp (outside MVP taxonomy)
- **Testability:** cannot-verify
- **Applicable checker (not yet implemented):** `none (MVP taxonomy gap)`
- **Referenced column(s):** dep_delay
- **Expected value as stated:** 0.90 correlation

#### Reasoning

This falls outside the MVP claim taxonomy, which assumes a tabular dataset with row counts, schemas, missingness, dates, class balance, duplicates, or value ranges. The statement is recorded so the taxonomy gap is visible rather than lost.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

A correlation statistic. MVP has no claim type for derived statistics.
