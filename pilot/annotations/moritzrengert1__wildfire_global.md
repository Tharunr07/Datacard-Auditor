---
dataset_name: moritzrengert1/wildfire_global
platform: huggingface
card_path: pilot/cards/moritzrengert1__wildfire_global.md
dataset_revision: 39f331e50458fba3669837d69fc2fdddbb1d1d69
documentation_revision: 39f331e50458fba3669837d69fc2fdddbb1d1d69
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 9
testable: 4
ambiguous: 1
cannot_verify: 2
non_mvp: 1
derived_children: 11
---

# Claim annotations: moritzrengert1/wildfire_global

Per-claim annotations for `pilot/cards/moritzrengert1__wildfire_global.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| value range | 5 |
| class/group balance | 2 |
| column presence/types | 1 |
| non-mvp (outside MVP taxonomy) | 1 |

Testability: **4 testable**, **1 ambiguous**, **2 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **1**.

## Claims

### CLM-0013 — column presence/types

#### Claim

> Each example contains: pre_image_path, post_image_path, dnbr_image_path, kind, severity3_label, dnbr_mean, continent, country, ecosystem_group, latitude_band, split

#### Where it appears

- **Card:** `pilot/cards/moritzrengert1__wildfire_global.md`
- **Location in documentation:** README.md, 'Dataset Structure' table
- **Dataset revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`
- **Documentation revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`

#### Evidence

- **Source:** https://huggingface.co/datasets/moritzrengert1/wildfire_global `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** cannot-verify
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** 11 fields
- **Expected value as stated:** 11 fields

#### Reasoning

The statement is not a property of the shipped table. It describes provenance, a modelling property, a derivation method, or the absence of documentation, and the MVP checkers have no defined target for it.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Payload is PNG/GeoTIFF imagery, not a table. dataset.tags include modality:image-classification. No MVP checker can read this.

#### Superseded by atomic children (Protocol 1.1, Section 6.3)

This aggregate parent is **no longer a scored claim**. It was split into 11 atomic children (`CLM-0138` through `CLM-0148`), one per documented unit. The Phase 1 annotation above is retained as the human-readable audit record of what the publisher documents; the parent row itself has been removed from the register and must not be counted.

Every child carries `parent_claim_id` pointing back to this claim, together with its own verbatim quote, claim type, parameters and documented source span in `pilot/annotations/claims.split-manifest.csv`.

### CLM-0014 — class/group balance

#### Claim

> The dataset is balanced across six continents and five ecosystem types

#### Where it appears

- **Card:** `pilot/cards/moritzrengert1__wildfire_global.md`
- **Location in documentation:** README.md, Overview para 2
- **Dataset revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`
- **Documentation revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`

#### Evidence

- **Source:** https://huggingface.co/datasets/moritzrengert1/wildfire_global `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** cannot-verify
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** continent; ecosystem_group
- **Expected value as stated:** 6 continents, 5 ecosystems, balanced

#### Reasoning

The statement is not a property of the shipped table. It describes provenance, a modelling property, a derivation method, or the absence of documentation, and the MVP checkers have no defined target for it.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Balance is asserted with no counts. Also describes imagery samples, not table rows.

### CLM-0015 — value range

#### Claim

> kind | burn or neg (paired no-fire control)

#### Where it appears

- **Card:** `pilot/cards/moritzrengert1__wildfire_global.md`
- **Location in documentation:** README.md, 'Dataset Structure' table
- **Dataset revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`
- **Documentation revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`

#### Evidence

- **Source:** https://huggingface.co/datasets/moritzrengert1/wildfire_global `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** kind
- **Expected value as stated:** {burn, neg}

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0016 — value range

#### Claim

> severity3_label | Ordinal severity: 0=low, 1=moderate, 2=high

#### Where it appears

- **Card:** `pilot/cards/moritzrengert1__wildfire_global.md`
- **Location in documentation:** README.md, 'Dataset Structure' table
- **Dataset revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`
- **Documentation revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`

#### Evidence

- **Source:** https://huggingface.co/datasets/moritzrengert1/wildfire_global `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** severity3_label
- **Expected value as stated:** {0,1,2}

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0017 — value range

#### Claim

> ecosystem_group | forest, shrubland_chaparral, grassland_savanna, cropland, wetland

#### Where it appears

- **Card:** `pilot/cards/moritzrengert1__wildfire_global.md`
- **Location in documentation:** README.md, 'Dataset Structure' table
- **Dataset revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`
- **Documentation revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`

#### Evidence

- **Source:** https://huggingface.co/datasets/moritzrengert1/wildfire_global `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** ecosystem_group
- **Expected value as stated:** 5 values

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0018 — value range

#### Claim

> latitude_band | tropical, subtropical, temperate, boreal_polar

#### Where it appears

- **Card:** `pilot/cards/moritzrengert1__wildfire_global.md`
- **Location in documentation:** README.md, 'Dataset Structure' table
- **Dataset revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`
- **Documentation revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`

#### Evidence

- **Source:** https://huggingface.co/datasets/moritzrengert1/wildfire_global `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** testable
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** latitude_band
- **Expected value as stated:** 4 values

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

-

### CLM-0019 — class/group balance

#### Claim

> split | train / val / test (70/15/15, event-level)

#### Where it appears

- **Card:** `pilot/cards/moritzrengert1__wildfire_global.md`
- **Location in documentation:** README.md, 'Dataset Structure' table
- **Dataset revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`
- **Documentation revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`

#### Evidence

- **Source:** https://huggingface.co/datasets/moritzrengert1/wildfire_global `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** class/group balance
- **Testability:** ambiguous
- **Applicable checker (not yet implemented):** `class_balance_check`
- **Referenced column(s):** split
- **Expected value as stated:** 70/15/15

#### Reasoning

The documentation asserts something checkable in principle, but the statement is approximate, self-contradictory, or missing the precision a checker would need. Any future verdict would depend on an interpretation the publisher has not pinned down.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Percentages given, no absolute counts, and 'event-level' is undefined.

### CLM-0020 — value range

#### Claim

> Quality filters: Minimum dNBR threshold (0.15) and burn pixel fraction (10%) ensure burns are visually distinguishable in RGB.

#### Where it appears

- **Card:** `pilot/cards/moritzrengert1__wildfire_global.md`
- **Location in documentation:** README.md, 'Key Design Choices'
- **Dataset revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`
- **Documentation revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`

#### Evidence

- **Source:** https://huggingface.co/datasets/moritzrengert1/wildfire_global `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** cannot-verify
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** dnbr_mean
- **Expected value as stated:** dNBR >= 0.15; burn fraction >= 10%

#### Reasoning

The statement is not a property of the shipped table. It describes provenance, a modelling property, a derivation method, or the absence of documentation, and the MVP checkers have no defined target for it.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Describes an upstream selection filter on imagery pixels, not a column range.

### CLM-0021 — non-mvp (outside MVP taxonomy)

#### Claim

> Tight temporal window: Post-fire images are captured 5-25 days after the burn event

#### Where it appears

- **Card:** `pilot/cards/moritzrengert1__wildfire_global.md`
- **Location in documentation:** README.md, 'Key Design Choices'
- **Dataset revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`
- **Documentation revision audited:** `39f331e50458fba3669837d69fc2fdddbb1d1d69`

#### Evidence

- **Source:** https://huggingface.co/datasets/moritzrengert1/wildfire_global `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** non-mvp (outside MVP taxonomy)
- **Testability:** cannot-verify
- **Applicable checker (not yet implemented):** `none (MVP taxonomy gap)`
- **Referenced column(s):** n/a
- **Expected value as stated:** 5-25 days

#### Reasoning

This falls outside the MVP claim taxonomy, which assumes a tabular dataset with row counts, schemas, missingness, dates, class balance, duplicates, or value ranges. The statement is recorded so the taxonomy gap is visible rather than lost.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

A capture-window property of image pairs. MVP date-range check assumes a date column.
