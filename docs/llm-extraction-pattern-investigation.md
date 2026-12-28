# LLM extraction pattern investigation

**This is not a benchmark result.** It is a diagnosis of two infrastructure-limited runs, both of
which were truncated by the provider's daily token quota. No live API call was made to produce
this document; every figure below was computed from artifacts already on disk.

**No methodology was changed.** `extract-v1`, protocol `1.0`, `gen-v1` (`max_output_tokens=16384`),
`transport-v1`, the taxonomy, `claims.csv`, gold annotations, matching rules, checkers, verdict
mapping and metric definitions are all untouched. No fuzzy matching was introduced and no
matching behaviour was altered. Where this document identifies a defect, it is reported, not
applied.

**The definitive 19/19 evaluation remains pending.**

## 1. What was investigated, and why

Two live runs are on disk:

| Run | Coverage | Artifact |
|---|---|---|
| "4/19" | 4 of 19 cards completed | `evaluation/llm/extraction-results.json` |
| "133050Z" | 6 of 19 cards completed | `evaluation/llm/2026-10-07T133050Z/extraction-results.json` |

Both produced **0 matched claims**. Both were dominated by `column presence/types` extractions
that read like column-dictionary or file-shape lines. The question is whether that pattern is
evidence about the model, or an artifact of what the two runs happened to extract.

## 2. Evidence from the 4/19 run

10 claims, all from `affnanation/medical-insurance-charges-dataset`, **0 matched**.

| Model claim type | Quote |
|---|---|
| column presence/types | `- **age**: Age of the primary beneficiary (numeric)` |
| column presence/types | `- **sex**: Insurance contractor gender (\`male\`, \`female\`)` |
| value range | `- **sex**: Insurance contractor gender (\`male\`, \`female\`)` |
| column presence/types | `- **smoker**: Smoking status (\`yes\`, \`no\`)` |
| value range | `- **smoker**: Smoking status (\`yes\`, \`no\`)` |
| value range | `- **region**: The beneficiary's residential area in the US (...)` |

The card body (lines 42–48 of the card) reads:

```
- **age**: Age of the primary beneficiary (numeric)
- **sex**: Insurance contractor gender (`male`, `female`)
```

The gold register records the same facts **without the leading `- ` bullet**:

- `CLM-0116` `**age**: Age of the primary beneficiary (numeric)`
- `CLM-0117` `**sex**: Insurance contractor gender (\`male\`, \`female\`)`
- `CLM-0118` `**smoker**: Smoking status (\`yes\`, \`no\`)`

Every quote is verbatim present in the card. Gold is a **strict substring** of the model's quote,
differing only by the two-character bullet. `normalise()` folds whitespace and typographic
quotes, and does not strip markdown list markers, so protocol §5 equality never fires.

Of the 10 extracted claims, **7 become exact gold matches once the leading bullet is trimmed**.
Two are duplicates of each other across types (`sex` and `smoker` each extracted twice), which is
multiset-correct but means one gold claim can absorb only one of the pair.

The remaining 3 are `- **bmi**`, `- **children**`, `- **charges**` extracted separately, against
a single gold claim `CLM-0120` that joins all three with ` / `. The card does **not** contain that
elided form; `require_verbatim_quote()` tolerates a ` / ` join when every fragment is present, but
the model split the compound and emitted three separate claims, which protocol §6 requires. Gold
recorded one elided claim; the model recorded three atomic ones. Neither is wrong on its own terms.

## 3. Evidence from the 133050Z run

32 claims from two cards, **0 matched**.

`AkshayKarthick/india-weather-air-quality` contributed 25 (20 column-dictionary rows, 3 row
counts, 2 date ranges). `affnanation` contributed 7, again with leading `- ` bullets.

Two distinct causes appear here.

**Cause A: bullet prefix (same as the 4/19 run).** 4 claims match gold exactly once the leading
bullet is trimmed: `CLM-0116`, `CLM-0117`, `CLM-0118`, `CLM-0119`.

**Cause B: the model chose a different granularity than the annotator.** The card contains both
a column-list sentence and a per-column dictionary table:

- Gold `CLM-0065` records the list form:
  `weather_daily.csv columns: date, city, temperature_2m_max, ...`
- The model recorded the dictionary form, one claim per row:
  `\`temperature_2m_max\` | Maximum air temperature at 2 m (°C)`

**That gold list sentence does not exist anywhere in the card.** Confirmed by direct read: the
card has `### weather_daily.csv` followed by a two-column table, and the substring
`weather_daily.csv columns:` appears nowhere. The same holds for `CLM-0066` and `CLM-0067`. The
annotator supplied a summarising phrase the publisher never wrote, so no model output could match
it, regardless of quality.

**Cause C: arrow glyph.** Gold `CLM-0062` records
`` `weather_daily.csv` | 123,450 | 2020-01-01 -> 2026-10-04 ``. The card line is:

```
| `weather_daily.csv` | 123,450 | 2020-01-01 → 2026-10-04 |
```

at U+2192. Gold uses ASCII `->`. `normalise()` applies NFC plus whitespace folding and does not
bridge glyph families, and protocol §5 states normalisation deliberately does not repair encoding.
The model quoted the card correctly; gold normalised the glyph during annotation.

## 4. Classification of the column-description / file-shape extractions

| Example | Classification |
|---|---|
| `- **age**: Age of the primary beneficiary (numeric)` | **Valid claim under `extract-v1`.** Correct type, verbatim quote. Fails only on convention: gold omits the `- ` bullet. |
| `\`date\` | Local date (Asia/Kolkata)` | **Valid `column presence/types`.** Verbatim. Gold has no claim at this span; the same columns appear in gold `CLM-0065` in list form. Convention. |
| `\`temperature_2m_max\` | Maximum air temperature at 2 m (°C)` | **Valid.** Verbatim, correct type. The card supports both this and the list form. Convention/granularity. |
| `` `weather_daily.csv` | 123,450 | 2020-01-01 → 2026-10-04 `` | **Valid `row count`**, and the row count is gold `CLM-0058`. Fails because gold clipped the span at `123,450` and the model carried the date columns. Span choice. |
| `` `weather_daily.csv` | 123,450 | 2020-01-01 → 2026-10-04 `` as `date range` | **Valid.** Gold `CLM-0062` is the same fact with `→` written `->`. Glyph convention. |
| `- **bmi**: ...` / `- **children**: ...` / `- **charges**: ...` | **Valid and correctly atomic.** Gold joined them into one elided claim. Atomicity convention. |
| `` `pm10_mean` | 24-hour mean PM10 (µg/m3) `` | **Valid.** Verbatim. Gold has no claim at this span. Convention. |

**Nothing here is fabricated, out-of-taxonomy, or malformed.** Every one of the 32 claims passed
`require_verbatim_quote`, `require_atomic`, `require_supported_type` and `require_parameters`. Zero
`unsupported_claim_types` and zero malformed responses were recorded in either run. The type
`column presence/types` is inside the MVP taxonomy the prompt offers.

## 5. Attribution of the zero-match result

**Not model fabrication.** Every extracted quote is genuinely in the documentation.

**Largely annotation/matching convention**, on three specific, mechanically identifiable defects:

1. **Leading `- ` bullet** (11 claims across both runs). Gold omits the bullet; normalisation does
   not strip it. Smallest, most mechanical defect.
2. **Annotator-supplied summarising phrases** (at least 14 gold claims): `weather_daily.csv
   columns: ...`, `Columns table: ...`, `Features table: ...`, `Original Features table: ...`,
   `Column table: ...`, `Season Distribution: ...`, `States Covered: ...`, `Quality filters: ...`.
   These read as legitimate documentation but **are not in the cards**. They are unmatchable by
   construction, and the pipeline is correct to reject model output that tried to reproduce them.
3. **Glyph and typography normalisation** by the annotator: `→` written `->`, `—` written `-`,
   `–` written `-`, `Numérico` written `Numerico`, backticks stripped.

Compounding these: **granularity mismatch** (dictionary rows versus column lists) and
**span-clipping** (gold stops at `123,450`, the model carried the full row).

**Also insufficient sample coverage.** This is decisive and independent of the above. The two runs
recovered only two of twenty cards, and those two are not a random sample. Per-card gold
reachability under protocol §5 as written:

| Card | Gold claims | Reachable |
|---|---:|---:|
| affnanation/medical-insurance-charges-dataset | 6 | **6** |
| AkshayKarthick/india-weather-air-quality | 16 | **8** |

The surviving pair holds 22 of 125 gold claims, and its type mix is unrepresentative: 6 of 22
`value range` versus 28 of 103 elsewhere, and **0 `duplicates`** against 2 elsewhere. The largest
gold class by far, `value range` at 34, contributed 6 on these cards. A model that under-extracts
value ranges would look **identical** to a model that never saw a card carrying them.

**Not prompt scope.** `extract-v1` offers seven MVP types and rejects the rest, and both runs
recorded `unsupported_claim_types: 0`. The prompt was followed. Rule 2 ("one assertion per claim")
was followed, in one case against the gold convention.

**Verdict: predominantly annotation/matching convention, with insufficient coverage preventing
any model-quality conclusion.** The prompt is not implicated.

## 6. Is 27/32 `column presence/types` meaningful?

**No. It is substantially a consequence of which cards survived the quota.**

The mechanism is structural. `AkshayKarthick` presents a large per-column dictionary table; an
extractor working correctly on that card will emit one `column presence/types` claim per row.
That card alone contributed 20 of the 32. Meanwhile the cards that carry most `value range` gold
were among those quota-blocked:

| Type | Gold on the 2 surviving cards | Gold on the other 17 |
|---|---:|---:|
| column presence/types | 5 | 13 |
| value range | 6 | 28 |
| duplicates | **0** | 2 |
| missing values | 1 | 8 |
| class/group balance | 3 | 15 |

So the observed type skew is largely a property of the surviving sample, compounded by a
per-row extraction granularity that gold did not use. It is **not** evidence that the model
prefers column descriptions, and **not** evidence that it under-extracts value ranges. Drawing
either conclusion from two cards would be unsound.

One genuine, non-artifactual signal does survive: **27 of 32 extractions were `column
presence/types` while the model emitted nothing at all for `duplicates`, `missing values`, or
`class/group balance`.** Both cards do carry `missing values` and `class/group balance` gold
claims. Whether that reflects model bias or prompt framing cannot be separated on this evidence.

## 7. A finding about the ceiling itself

Applying protocol §5 exactly as written to the gold register, **48 of 106 MVP-eligible gold claims
cannot be matched by any model output whatsoever**, because their quote text does not appear in
the corresponding card under `normalise()`.

| MVP-eligible gold | Count |
|---|---:|
| Reachable as written | **58** |
| Unreachable by any output | **48** |
| **Implied MVP recall ceiling** | **0.5472** |

The protocol documents a ceiling of `106/125 = 0.848`, which accounts only for the 19 non-MVP
claims the prompt cannot emit. It does not account for unreachable quotes. Unreachable gold by
type: 18 `value range`, 13 `column presence/types`, 6 `class/group balance`, 5 `missing values`,
5 `date range`, 1 `row count`.

Worst-affected cards include `moritzrengert1/wildfire_global` (1 of 9 reachable),
`inGeniia/german-credit-risk_credit-scoring_mlp` (0 of 5), `DElmazi/Student_Performance` (0 of 1),
`supersam7/bike_sharing` (0 of 1), `clement520/LoanDefault-zh` (0 of 1), `d0r1h/customer_churn`
(0 of 1), `sanjaycusat/telco-customer-churn3` (0 of 1). Two of those are cards whose documentation
is empty apart from YAML frontmatter, where the gold quote is the annotation's own description
(`(no prose documentation; card body is empty apart from the license)`) rather than publisher text.

Per-card reachability across all 20:

| Card | Reachable / gold |
|---|---|
| affnanation/medical-insurance-charges-dataset | 6/6 |
| scikit-learn/iris | 6/6 |
| skrishna/heart_disease_uci | 9/10 |
| avihayamor/US_flight-delay-2024 | 7/10 |
| dhyann2815/india-crop-yield-prediction | 7/13 |
| SAMPOQ/supply-chain-10k | 6/12 |
| AkshayKarthick/india-weather-air-quality | 8/16 |
| AYUSHKHAIRE/indian-stocks-...-dataset | 4/8 |
| nezahatkorkmaz/heart-disease-dataset | 4/12 |
| khoaguin/pima-indians-diabetes-database | 2/3 |
| scikit-learn/adult-census-income | 3/3 |
| codesignal/wine-quality | 1/3 |
| moritzrengert1/wildfire_global | 1/9 |
| inGeniia/german-credit-risk_credit-scoring_mlp | 0/5 |
| DElmazi/Student_Performance | 0/1 |
| clement520/LoanDefault-zh | 0/1 |
| d0r1h/customer_churn | 0/1 |
| sanjaycusat/telco-customer-churn3 | 0/1 |
| supersam7/bike_sharing | 0/1 |
| ddzyx/european-football-matches-top5 | 0/4 (refused, corrupted) |

**A perfect extractor would score MVP recall 0.5472, not 1.0.** Reported against that ceiling, a
subsequent run is meaningful; reported against 0.848 it is not. Note this is a property of the
gold register relative to the cards, not a property of any model.

This is recorded as a finding. Protocol §4 and the documented `106/125` ceiling are **unchanged**.

## 8. Is any prompt or taxonomy change justified?

**No.** Not on this evidence.

- The prompt was followed: 0 unsupported claim types, 0 malformed outputs, 0 fabricated quotes in
  both runs.
- The failures are dominated by defects on the **gold** side: bullet omission, annotator-supplied
  phrases absent from the cards, glyph normalisation, and granularity disagreement.
- The decisive confound is **coverage**. Two cards cannot support a claim about the model's
  extraction profile. Any prompt change made now would be tuned against two cards and could not
  be evaluated against a model-quality signal.

What would justify revisiting scope, if anything: the `column presence/types` concentration is
worth watching across a full 19/19 run, since the one per-column-dictionary card dominated it. If
a full run again shows `column presence/types` dominating while `duplicates` and `missing values`
stay at zero, that is a genuine prompt-scope question. It is not yet answerable.

Two things are worth fixing before the definitive run, and neither is a prompt or methodology
change:

1. **Correct or annotate the gold register** so quotes are verbatim card text. This is a Phase 1
   data-quality action on `claims.csv`, currently frozen, so it needs explicit approval and a
   versioned correction rather than an edit.
2. **Record the true ceiling alongside `106/125`** in the status reporting, so a future figure is
   not read against an unreachable target.

## 9. Recommendation for the definitive 19/19 run

**Run it, with reporting framed against the 0.5472 ceiling.** The experiment is sound; the
infrastructure was the problem.

Preconditions:

- **Wait for a fresh daily token budget.** Both runs died on TPD 429 with the counter between
  198,170 and 199,706 against a 200,000 limit. A full pass needs roughly 90,000–130,000 tokens and
  must begin with the day largely unused. Starting mid-day reproduces the previous failures.
- **Fix the three cheapest convention defects first**, or accept a permanently depressed score:
  the leading `- ` bullet, the glyph normalisation (`→`/`->`), and the annotator-supplied column
  list phrases. These are gold-register corrections, not methodology changes, and they require
  approval plus versioning.
- **Report the 0.5472 ceiling** next to the documented 106/125, and state both are properties of
  the gold register, not the model.

Do not:

- loosen matching, add fuzzy matching, or alter `normalise()`. Protocol §5 is deliberate: it does
  not repair encoding so a corrupted quote cannot be silently matched. Weakening it would let a
  fabricated quote score as a match.
- tune the prompt against two cards.
- describe any of this as a benchmark. 19/19 with the corrected register would be the first run
  eligible to be described as a measurement of model extraction ability; until then the record
  is two quota-truncated runs and a documented ceiling.

## 10. Method and integrity

Every figure was computed by reading existing local files only: the two artifacts,
`pilot/annotations/claims.csv`, the 20 cards, `src/datacard_auditor/llm/validate.py`,
`src/datacard_auditor/llm/evaluate_runner.py`, `src/datacard_auditor/llm/prompt.py`,
`src/datacard_auditor/llm/evaluation.py`, `docs/annotation-guidelines-v1.md` and
`docs/llm-evaluation-protocol.md`.

**No live API call was made.** No credential was requested, read, printed or used. No evaluation
artifact was modified and none was created under `evaluation/llm/`. No matching behaviour was
altered. Investigation scripts were written outside the repository.

One methodological note: an early pass measured gold reachability with naive substring
containment and reported 57 of 125 reachable. That figure was wrong, because the pipeline's
`require_verbatim_quote()` deliberately tolerates a ` / `-joined quote when every fragment is
present, and gold quotes contain such joins. All figures in this document use the pipeline's own
`normalise()` semantics plus that elision rule, which is what makes them a statement about
protocol §5 rather than about raw substrings.
