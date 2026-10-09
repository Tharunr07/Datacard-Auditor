---
dataset_name: ddzyx/european-football-matches-top5
platform: huggingface
card_path: pilot/cards/ddzyx__european-football-matches-top5.md
dataset_revision: cf73f78d246b1e3f2b79674e9e2f90618db05897
documentation_revision: cf73f78d246b1e3f2b79674e9e2f90618db05897
annotation_method: manual
extraction_tooling: none (no LLM, no automated extraction)
verification_status: not_verified
claim_count: 3
testable: 0
ambiguous: 2
cannot_verify: 0
non_mvp: 0
derived_children: 13
---

# Claim annotations: ddzyx/european-football-matches-top5

Per-claim annotations for `pilot/cards/ddzyx__european-football-matches-top5.md`. Each section follows the structure of
`pilot/annotations/claim-annotation.template.md`.

**No claim here has been verified.** No deterministic checker and no LLM has been run.
`verification_status: not_verified` applies to every claim below. Testability records whether
a future checker *could* adjudicate the claim, not what the outcome would be.

## Summary

| Claim type | Count |
|---|---|
| column presence/types | 1 |
| date range | 1 |
| non-mvp (outside MVP taxonomy) | 1 |
| value range | 1 |

Testability: **0 testable**, **2 ambiguous**, **0 cannot-verify**.
Non-MVP (outside the 7 MVP claim types): **0**.

## Claims

### CLM-0100 — column presence/types

#### Claim

> `fixture_id` | Integer ; `date` | String ; `season` | Integer ; `league` | String ; `home_team` | String ; `away_team` | String ; `fulltime_home_goals` | Integer ; `fulltime_away_goals` | Integer ; `halftime_home_goals` | Integer ; `halftime_away_goals` | Integer ; `result` | String ; `referee` | String ; `data_source` | String

#### Where it appears

- **Card:** `pilot/cards/ddzyx__european-football-matches-top5.md`
- **Location in documentation:** README.md, data-field table (column names and types legible; descriptions corrupted)
- **Dataset revision audited:** `cf73f78d246b1e3f2b79674e9e2f90618db05897`
- **Documentation revision audited:** `cf73f78d246b1e3f2b79674e9e2f90618db05897`

#### Evidence

- **Source:** https://huggingface.co/datasets/ddzyx/european-football-matches-top5 `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** column presence/types
- **Testability:** testable
- **Applicable checker (not yet implemented):** `column_schema_check`
- **Referenced column(s):** 13 columns
- **Expected value as stated:** 13 columns

#### Reasoning

The documentation states a concrete expectation about the data, and a checker could evaluate it directly against the downloaded revision. Nothing has been run yet, so the claim is neither confirmed nor contradicted here.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Card is mojibake: UTF-8 text decoded as CP936/GBK. Column names and types survive; all prose descriptions are unreadable.

#### Superseded by atomic children (Protocol 1.1, Section 6.3)

This aggregate parent is **no longer a scored claim**. It was split into 13 atomic children (`CLM-0223` through `CLM-0235`), one per documented unit. The Phase 1 annotation above is retained as the human-readable audit record of what the publisher documents; the parent row itself has been removed from the register and must not be counted.

Every child carries `parent_claim_id` pointing back to this claim, together with its own verbatim quote, claim type, parameters and documented source span in `pilot/annotations/claims.split-manifest.csv`.

### CLM-0101 — value range

#### Claim

> `result` | String | ... `H`: , `D`: , `A`: 

#### Where it appears

- **Card:** `pilot/cards/ddzyx__european-football-matches-top5.md`
- **Location in documentation:** README.md, data-field table
- **Dataset revision audited:** `cf73f78d246b1e3f2b79674e9e2f90618db05897`
- **Documentation revision audited:** `cf73f78d246b1e3f2b79674e9e2f90618db05897`

#### Evidence

- **Source:** https://huggingface.co/datasets/ddzyx/european-football-matches-top5 `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** value range
- **Testability:** ambiguous
- **Applicable checker (not yet implemented):** `value_range_check`
- **Referenced column(s):** result
- **Expected value as stated:** {H, D, A}

#### Reasoning

The documentation asserts something checkable in principle, but the statement is approximate, self-contradictory, or missing the precision a checker would need. Any future verdict would depend on an interpretation the publisher has not pinned down.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Value set partly legible but each description is corrupted, so the meanings of H/D/A cannot be read.

### CLM-0102 — date range

#### Claim

> `date` | String | ... ISO 8601 UTC

#### Where it appears

- **Card:** `pilot/cards/ddzyx__european-football-matches-top5.md`
- **Location in documentation:** README.md, data-field table
- **Dataset revision audited:** `cf73f78d246b1e3f2b79674e9e2f90618db05897`
- **Documentation revision audited:** `cf73f78d246b1e3f2b79674e9e2f90618db05897`

#### Evidence

- **Source:** https://huggingface.co/datasets/ddzyx/european-football-matches-top5 `README.md` at the pinned revision
- **Retrieved on:** 2026-10-06
- **Method:** manual read of the publisher's documentation; quote transcribed verbatim

#### Type and testability

- **Claim type:** date range
- **Testability:** ambiguous
- **Applicable checker (not yet implemented):** `date_range_check`
- **Referenced column(s):** date
- **Expected value as stated:** ISO 8601 UTC

#### Reasoning

The documentation asserts something checkable in principle, but the statement is approximate, self-contradictory, or missing the precision a checker would need. Any future verdict would depend on an interpretation the publisher has not pinned down.

#### Verdict rationale

Not assessed. Verification is a later phase; no checker or model has been run.

#### Notes

Format assertion survives; the surrounding description is corrupted.