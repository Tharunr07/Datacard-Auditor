# Gold Register: Resolution of the 12 REMOVE_UNREACHABLE Claims

Scope: annotation scope only. This document records what the correct annotation scope is for the 12 claims that `docs/gold-register-audit.md` classified as category D, "genuinely unreachable". Nothing here has been applied. `pilot/annotations/claims.csv` is unchanged.

## 1. What was reviewed

The 12 claims come from the `action=REMOVE_UNREACHABLE` rows of `pilot/annotations/claims.repair-proposal.csv`. Each was re-opened against the pinned card transcription in `pilot/cards/`, and each proposed quote below was validated with `require_verbatim_quote()` from `src/datacard_auditor/llm/validate.py`, the same function the evaluation imports.

| Property | Value |
|---|---|
| Claims reviewed | 12 |
| Group A (absence claims) | 6 |
| Group B (flattened table enumerations) | 6 |
| `claims.csv` gold total | 125 (unchanged) |
| Decisions recorded | 11 REANNOTATE_NEW_SCOPE, 1 REMOVE |

**One clarification on the group labels given in the request.** The request describes Group B as claims whose "gold quote contains publisher/table labels that do not actually appear in the card". That is accurate for 5 of the 6. `CLM-0013`'s label `Each example contains:` *does* appear, at L37 of the wildfire card. Its defect is different: the label is present but the enumeration that follows it is a 11-row table, so no single contiguous span carries the assertion. The underlying problem and the resolution are the same, so it is reported under Group B.

## 2. Reachability is a text-matching property, not a checker property

Before the per-claim review, one framing correction. Under protocol 5 a claim is reachable when `normalise(quote)` occurs in the normalised card (with the ` / ` multi-table rule). Whether a *checker* exists for the claim's type is a separate question.

All 12 claims fail the text match, and all 12 also fail `require_verbatim_quote()`. That is the defect: a quote that cannot be found in the documentation. For the five Group A claims that reach `documentation presence` there is a second, independent limitation — no checker exists for that type — which is why retyping them cannot make them MVP-scored. Section 7 separates the two.

## 3. GROUP A — the six documentation-absence claims

| claim_id | dataset | claim type | testability |
|---|---|---|---|
| `CLM-0022` | `supersam7/bike_sharing` | non-mvp (outside MVP taxonomy) | cannot-verify |
| `CLM-0033` | `sanjaycusat/telco-customer-churn3` | non-mvp (outside MVP taxonomy) | cannot-verify |
| `CLM-0034` | `d0r1h/customer_churn` | non-mvp (outside MVP taxonomy) | cannot-verify |
| `CLM-0087` | `clement520/LoanDefault-zh` | non-mvp (outside MVP taxonomy) | cannot-verify |
| `CLM-0125` | `DElmazi/Student_Performance` | non-mvp (outside MVP taxonomy) | cannot-verify |
| `CLM-0103` | `ddzyx/european-football-matches-top5` | non-mvp (outside MVP taxonomy) | cannot-verify |

### 3.1 Is the absence real?

Yes, for five of six. Measured card sizes:

| claim_id | card chars | non-empty lines | body content |
|---|---:|---:|---|
| `CLM-0022` | 79 | 7 | license + 3 tags |
| `CLM-0033` | 27 | 3 | license only |
| `CLM-0034` | 27 | 3 | license only |
| `CLM-0087` | 27 | 3 | license only |
| `CLM-0125` | 129 | 11 | license, task_categories, language, tags, size_categories |
| `CLM-0103` | 3364 | 95 | readable CJK prose + typed column table |

The stored quotes are annotator parentheticals — `(no prose documentation; card body is empty apart from the license)` — not text from any card. `require_verbatim_quote()` raises `QuoteNotFoundError` on all six. That is why they are unreachable: the quote does not exist.

### 3.2 Should they become Phase-2 documentation-presence claims, or be removed?

`documentation presence` and `documentation integrity` are both real members of the Phase-2 expanded taxonomy (`ClaimType.DOCUMENTATION_PRESENCE`, `DOCUMENTATION_INTEGRITY`, both in `NEW_TYPES`, neither in the 7 `MVP_TYPES`). The five genuine-absence claims are exactly what that type was created for: a real, checkable-in-principle observation that the documentation exists but says nothing about the data.

They are therefore **retyped, not removed**, and **not forced into an MVP type**. The proposed quote is the card's actual body, which makes the absence self-evidencing: the span shows there is nothing else. Per claim:

| claim_id | decision | proposed quote | passes `require_verbatim_quote()` |
|---|---|---|---|
| `CLM-0022` | REANNOTATE_NEW_SCOPE | `'license: mit\ntags:\n- bike rental data\n- transportation` | yes |
| `CLM-0033` | REANNOTATE_NEW_SCOPE | `'license: apache-2.0'` | yes |
| `CLM-0034` | REANNOTATE_NEW_SCOPE | `'license: apache-2.0'` | yes |
| `CLM-0087` | REANNOTATE_NEW_SCOPE | `'license: apache-2.0'` | yes |
| `CLM-0125` | REANNOTATE_NEW_SCOPE | `'license: cc-by-4.0\ntask_categories:\n- feature-extractio` | yes |

Two assertions were deliberately **dropped** from the claim text rather than carried over:

- `CLM-0033`, `CLM-0034`, `CLM-0087`, `CLM-0125` carry row and column counts in `notes` (e.g. "7,043-row, 21-column dataset"). Those figures come from `pilot/datasets/registry.csv`, not from the card. Asserting them as documentation claims would reintroduce exactly the defect being fixed.
- `CLM-0125`'s note says the dataset "ships two separate CSVs". Also registry-only, also dropped.

The claim count does not change for these five: each is one claim before and after, with a new type and a real quote.

### 3.3 `CLM-0103` — REMOVE, because its premise is false

`CLM-0103` claims the card body is "almost entirely unreadable mojibake" with "only links, the column table skeleton, and the BibTeX block" intact. Measured:

| Check | Result |
|---|---|
| Card decodes as valid UTF-8 | yes |
| U+FFFD replacement characters | 0 |
| Mojibake sequences (`ï¿½`) | 0 |
| CJK ideographs present | 493 |
| `BibTeX` occurs in the card | False |
| Typed column rows intact | 13 |

The card is Chinese-language documentation. It is readable, correctly encoded, and its column table is fully intact. The quote's own reference to "the BibTeX block" describes a section that does not exist in this card at all.

Two consequences. First, the stated observation is not a finding — it is a decoding misdiagnosis, so there is nothing to reannotate. Second, nothing is lost by removing it: `CLM-0102` on the same dataset already records `ISO 8601 UTC` from the intact CJK row `` | `date` | String | 比赛开赛时间（ISO 8601 UTC） | ``, and that claim passes `require_verbatim_quote()` today.

A claim asserting unverifiable corruption must not stay in the register: it is permanently unmatchable and its reason for existing is false.

## 4. GROUP B — the six flattened table enumerations

For 5 of the 6 the gold quote also carries a label prefix that is an annotator invention rather than card text. The underlying defect is common to all six: a documented table was flattened into a comma-separated enumeration that no contiguous span can reproduce.

| claim_id | dataset | gold label prefix | occurs in card? |
|---|---|---|---|
| `CLM-0013` | `moritzrengert1/wildfire_global` | `Each example contains:` | yes |
| `CLM-0065` | `AkshayKarthick/india-weather-air-quality` | `weather_daily.csv columns:` | no |
| `CLM-0066` | `AkshayKarthick/india-weather-air-quality` | `air_quality_daily.csv columns:` | no |
| `CLM-0091` | `SAMPOQ/supply-chain-10k` | `Columns table:` | no |
| `CLM-0105` | `nezahatkorkmaz/heart-disease-dataset` | `Original Features table:` | no |
| `CLM-0106` | `nezahatkorkmaz/heart-disease-dataset` | `Engineered Features table:` | no |

Those five labels are annotator inventions. The cards use headings instead:

| claim_id | real heading in card |
|---|---|
| `CLM-0013` | `## Dataset Structure` then `Each example contains:` |
| `CLM-0065` | `### weather_daily.csv` |
| `CLM-0066` | `### air_quality_daily.csv` |
| `CLM-0091` | `## Columns` |
| `CLM-0105` | `## 📊 Original Features` |
| `CLM-0106` | `## 🧠 Engineered Features` |

### 4.1 The underlying content is real and fully documented

No label was invented to replace them. The column names in every gold quote all occur in the card, and each has its own documented table row:

| claim_id | asserted columns | names present in card | names with their own documented row |
|---|---:|---|---|
| `CLM-0013` | 11 | 11 | 11/11 |
| `CLM-0065` | 14 | 14 | 14/14 |
| `CLM-0066` | 19 | 19 | 19/19 |
| `CLM-0091` | 9 | 9 | 9/9 |
| `CLM-0105` | 14 | 14 | 14/14 |
| `CLM-0106` | 22 | 22 | 22/22 |

In all six cases the documented row count exactly equals the asserted column count. Nothing is missing from the cards. The defect is purely that the annotation flattened a table into a comma-separated enumeration, which no contiguous span can reproduce.

### 4.2 Why these require atomic splitting

Three independent lines of evidence converge on one claim per documented row:

**a. The enumeration is not contiguous.** For all six, the gold quote as a single span is not reachable and the names do not appear joined by commas. The card interleaves a `|` and a description between every name.

**b. The project's own atomicity guard rejects the aggregate.** Quoting the whole table region — heading through last row — passes `require_verbatim_quote()` for all six, but `require_atomic()` raises `CompoundClaimError` for four of them:

| claim_id | region | rows | `require_verbatim_quote` | `require_atomic` |
|---|---|---:|---|---|
| `CLM-0013` | L37-L51 | 11 | pass | pass |
| `CLM-0065` | L68-L85 | 14 | pass | **FAIL (bundles several assertions)** |
| `CLM-0066` | L86-L108 | 19 | pass | **FAIL (bundles several assertions)** |
| `CLM-0091` | L39-L51 | 9 | pass | **FAIL (bundles several assertions)** |
| `CLM-0105` | L14-L31 | 14 | pass | pass |
| `CLM-0106` | L35-L60 | 22 | pass | **FAIL (bundles several assertions)** |

The guard's own message is "quote appears to bundle several assertions, split it". Where it happens to pass (`CLM-0013`, `CLM-0105`) that is incidental — the table descriptions there lack the numeric conjunctions the heuristic looks for — not a judgement that the bundle is a single assertion.

**c. The register already decided this for structurally identical claims.** `pilot/annotations/claims.noncontiguous-proposals.csv` records 6 `SPLIT_CLAIM` decisions for the same situation:

| claim_id | dataset | expected_value | documented granularity |
|---|---|---|---|
| `CLM-0012` | `codesignal/wine-quality` | 12 columns | one row per column |
| `CLM-0052` | `dhyann2815/india-crop-yield-prediction` | 10 columns with declared dtypes | one row per column |
| `CLM-0067` | `AkshayKarthick/india-weather-air-quality` | 6 columns | one row per column |
| `CLM-0082` | `inGeniia/german-credit-risk_credit-scoring_mlp` | 10 columns | one row per column |
| `CLM-0100` | `ddzyx/european-football-matches-top5` | 13 columns | one row per column |
| `CLM-0053` | `dhyann2815/india-crop-yield-prediction` | 6 seasons with stated counts | one row per season |

`CLM-0067` is the sharpest precedent: same card as `CLM-0065` and `CLM-0066`, same table format, same flattening defect, already routed to split. Applying a different answer to its two siblings would make the register inconsistent with itself.

### 4.3 Proposed scope

One claim per documented table row. Each proposed quote in the CSV is the first row of its table; the sibling rows follow the same form and were each validated individually (89/89 rows pass `require_verbatim_quote()`).

| claim_id | net claim change | after |
|---|---:|---:|
| `CLM-0013` | +10 | 11 claims |
| `CLM-0065` | +13 | 14 claims |
| `CLM-0066` | +18 | 19 claims |
| `CLM-0091` | +8 | 9 claims |
| `CLM-0105` | +13 | 14 claims |
| `CLM-0106` | +21 | 22 claims |
| **total** | **+83** | **89 claims** |

The 6 aggregated claims become 89 atomic claims, a net increase of 83.

### 4.4 Duplication check

`CLM-0106`'s table also documents derived formulas, already claimed separately as `CLM-0107` (`risk_score`), `CLM-0108` (`symptom_severity`) and `CLM-0109` (`risk_factor`). The new per-column claims assert presence and description, not the formulas, so no claim is duplicated. Same for `CLM-0013`, whose `split` column duplicates `CLM-0019`'s 70/15/15 balance claim — the new claim asserts that the column exists, not its proportions.

## 5. Decision summary

| claim_id | group | decision | proposed quote | confidence |
|---|---|---|---|---|
| `CLM-0022` | A | **REANNOTATE_NEW_SCOPE** | `'license: mit\ntags:\n- bike rental data\n- ` | high |
| `CLM-0033` | A | **REANNOTATE_NEW_SCOPE** | `'license: apache-2.0'` | high |
| `CLM-0034` | A | **REANNOTATE_NEW_SCOPE** | `'license: apache-2.0'` | high |
| `CLM-0087` | A | **REANNOTATE_NEW_SCOPE** | `'license: apache-2.0'` | high |
| `CLM-0125` | A | **REANNOTATE_NEW_SCOPE** | `'license: cc-by-4.0\ntask_categories:\n- fea` | high |
| `CLM-0103` | A | **REMOVE** | `— (removal)` | high |
| `CLM-0013` | B | **REANNOTATE_NEW_SCOPE** | `'| `pre_image_path` | Pre-fire Sentinel-2 tr` | high |
| `CLM-0065` | B | **REANNOTATE_NEW_SCOPE** | `'| `date` | Local date (Asia/Kolkata) |'` | high |
| `CLM-0066` | B | **REANNOTATE_NEW_SCOPE** | `'| `date` | Local date (Asia/Kolkata) |'` | high |
| `CLM-0091` | B | **REANNOTATE_NEW_SCOPE** | `'| `source_ticker` | string | Ticker of the ` | high |
| `CLM-0105` | B | **REANNOTATE_NEW_SCOPE** | `'| `age` | Age of the patient (years) |'` | high |
| `CLM-0106` | B | **REANNOTATE_NEW_SCOPE** | `'| `age_group` | Age category (`30s`, `40s`,` | high |

| Decision | Count | Claims |
|---|---:|---|
| `REANNOTATE_NEW_SCOPE` | 11 | `CLM-0022`, `CLM-0033`, `CLM-0034`, `CLM-0087`, `CLM-0125`, `CLM-0013`, `CLM-0065`, `CLM-0066`, `CLM-0091`, `CLM-0105`, `CLM-0106` |
| `REMOVE` | 1 | `CLM-0103` |
| **total** | **12** | |

`REANNOTATE_EXISTING` and `KEEP_UNREACHABLE` are unused, and that is a finding rather than an omission:

- No claim can be fixed in place. For Group A the quote must change *and* the type must change, because the stored type has no checker and no meaningful parameters. For Group B the assertion is one-per-column and cannot survive as one claim.
- `KEEP_UNREACHABLE` would leave a permanently unmatchable claim in the denominator. It is defensible for a claim that is true but unlocatable in an offline card (that is `CLM-0031`'s situation, a separate queue). Here every case has either a correct real span or a false premise, so none warrants it.

## 6. Atomicity requirement

Yes — 6 claims require atomic splitting, all in Group B:

| claim_id | 1 aggregated claim becomes | net |
|---|---:|---:|
| `CLM-0013` | 11 | +10 |
| `CLM-0065` | 14 | +13 |
| `CLM-0066` | 19 | +18 |
| `CLM-0091` | 9 | +8 |
| `CLM-0105` | 14 | +13 |
| `CLM-0106` | 22 | +21 |
| **total** | **89** | **+83** |

Group A requires no splitting: 5 claims stay 5 claims each.

## 7. Why the GROUP A retypings cannot improve MVP reachability

This matters for interpreting the projection, so it is stated separately rather than folded into a number.

| | value |
|---|---|
| `documentation presence` in `MVP_TYPES` | no |
| `documentation presence` in `NEW_TYPES` | yes |
| `NEW_TYPES` total | 5 |
| Checkers registered in `src/datacard_auditor/checkers/` | row_count, column_schema, missing_values, date_range, class_balance, duplicates, value_range, registry |
| A checker for `documentation presence` | none |

So the five retyped claims leave the MVP denominator entirely and can only ever receive a `CANNOT_VERIFY` verdict. They raise the *raw* reachable count and nothing else. Forcing them into an MVP type such as `column presence/types` would be wrong: it would assert a schema that does not exist, on cards that document nothing.

## 8. Projected register state

**These are properties of the gold register under protocol 5 text matching. They are not model scores, and no model has been run against any projection.** A claim being unreachable says nothing about any model's ability to extract it; it means the annotation does not match the documentation as recorded.

### 8.1 Current, unchanged

| Measure | Reachable | Total | Fraction |
|---|---:|---:|---:|
| Raw | 104 | 125 | 0.8320 |
| MVP | 91 | 106 | 0.8585 |
| non-MVP | 13 | 19 | 0.6842 |

### 8.2 Projected, if all 12 decisions were applied

Arithmetic, step by step:

| Step | Effect |
|---|---|
| Start | 125 raw, 106 MVP, 19 non-MVP |
| Remove `CLM-0103` (non-MVP) | raw 125 → 124 |
| Retype 5 Group A claims (non-MVP → non-MVP `documentation presence`) | count unchanged |
| Split 6 Group B MVP claims into 89 atomic MVP claims | MVP 106 → 189, raw 124 → 207 |

| Measure | Reachable | Total | Fraction | Change |
|---|---:|---:|---:|---|
| Raw | 198 | 207 | 0.9565 | +94 claims, +82 total |
| MVP | 180 | 189 | 0.9524 | +89 claims, +83 total |
| non-MVP | 18 | 18 | 1.0000 | +5 claims, -1 total |

Reachable counts change as: the 6 Group B claims were unreachable and become 89 reachable atomic claims; the 5 Group A claims were unreachable and become reachable; the removed claim was unreachable and leaves both numerator and denominator.

### 8.3 Claim-count change

| Quantity | Change |
|---|---:|
| Raw claim count | 125 → 207 (+82) |
| MVP denominator | 106 → 189 (+83) |
| non-MVP count | 19 → 18 (-1) |

### 8.4 Interpreting the projected MVP fraction

The projected MVP fraction of 0.9524 is **not** a like-for-like improvement on 0.8585. The denominator grew by 83 claims that are, by construction, matchable — each was derived from a verified verbatim span. The fraction rises largely because reachable claims were added to both sides. It does not indicate that the register became easier for an extractor; if anything the split makes the task harder, requiring 89 correct per-column extractions where 6 aggregate ones were previously asked for.

Any change to the MVP denominator requires the protocol 1.0 amendment, which is out of scope here and has not been made.

## 9. Constraints honoured

| Constraint | Status |
|---|---|
| No live LLM or API call | held |
| No credential requested, read, printed, or used | held |
| `extract-v1` unmodified | held |
| Protocol 1.0 not modified | held |
| 6 `SPLIT_CLAIM` proposals not applied | held |
| 9 `NOT_CONTIGUOUS` claims not modified | held |
| `CLM-0031` not modified | held |
| `claims.csv` unmodified | held |
| `registry.csv` unmodified | held |
| Nothing committed or pushed | held |

This task produced two new files only:

- `pilot/annotations/claims.unreachable-resolution.csv` — 12 rows
- `docs/gold-register-unreachable-resolution.md` — this document

## 10. Still unresolved after this task

This task covers 12 of the 21 currently-unreachable claims. The remaining 9:

| Queue | Count | Claims | Blocker |
|---|---:|---|---|
| `REPAIR_QUOTE` | 2 | `CLM-0011`, `CLM-0076` | decided in `claims.ambiguous-resolution.csv`, not yet applied |
| `REANNOTATE` | 1 | `CLM-0031` | needs the publisher README at the pinned revision |
| `SPLIT_CLAIM` | 6 | `CLM-0012`, `CLM-0052`, `CLM-0053`, `CLM-0067`, `CLM-0082`, `CLM-0100` | needs the protocol 1.0 amendment |

| Scenario | Raw | MVP |
|---|---:|---:|
| This task only | 198/207 = 0.9565 | 180/189 = 0.9524 |
| This task + the 2 `REPAIR_QUOTE` fixes | 199/125 = 1.5920 | 93/106 = 0.8774 |

The second row adds only `CLM-0011` and `CLM-0076`, whose quote repairs are already decided and verified; it does not include the 6 `SPLIT_CLAIM` proposals or `CLM-0031`, both of which remain blocked.

Register properties under protocol 5 text matching. Not model results.

