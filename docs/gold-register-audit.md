# Gold register audit

**This is not a benchmark result.** It is an annotation-quality audit of
`pilot/annotations/claims.csv` against the 20 documentation cards it was derived from. No model
was evaluated and no model-quality claim is made anywhere in this document.

**No methodology was changed.** `extract-v1` (`PROMPT_VERSION`), protocol `1.0`, `gen-v1`
(`max_output_tokens=16384`), `transport-v1`, the taxonomy, `registry.csv`, gold annotations,
`claims.csv`, matching rules, `normalise()`, `require_verbatim_quote()`, deterministic checkers,
verdict mapping and metric definitions are all untouched. No fuzzy matching was introduced and no
matching or normalisation behaviour was altered.

**No live API call was made.** No credential was requested, read, printed or used. No evaluation
artifact was modified. No new file was created under `evaluation/llm/`. `claims.csv` was opened
read-only and is byte-identical.

**`claims.csv` was NOT modified.** Every change below is a *proposal* in
[`pilot/annotations/claims.repair-proposal.csv`](../pilot/annotations/claims.repair-proposal.csv),
covering all 125 claims. Applying it is a separate, deliberate step.

## 1. Method

Reachability is decided with the project's own semantics, exactly as
`docs/llm-evaluation-protocol.md` §5 defines matching:

- a claim is matchable only when `normalise(quote)` equals `normalise(quote)` of a gold claim;
- a quote is only producible by a model when it appears in the card under `normalise()`, or is a
  `' / '`-join whose every fragment appears, which is the single elision convention
  `require_verbatim_quote()` tolerates.

Naive substring matching was explicitly **not** used to decide reachability. It was used only to
*surface a candidate region* for a human to inspect; a repair is proposed only when the proposed
text is a **byte-exact contiguous substring of the card** whose folded form equals the folded
stored quote. Every one of the 32 repairs was then re-verified by loading the card again and
confirming the proposed quote is literally present under `normalise()`.

Three defects in my own first implementation were found and fixed during this audit, each of which
had silently hidden genuinely repairable claims:

1. Building an inner table-cell span by splitting on `|` and rejoining destroyed character
   offsets, producing spans that started or ended one character late. Regions are now located by
   offset.
2. Folding removes backticks, so the first contributing folded character maps to the offset
   *after* a leading backtick, yielding `source_cik\` | ...` instead of `` `source_cik` | ...``.
   Dropped characters are now tracked and absorbed into the span at both boundaries.
3. Treating any space-delimited `-` as a list bullet silently deleted genuine sentence dashes
   ("Dataset - 2024", "flights — they have no arrival time"). Bullet removal is now restricted to
   offset 0.

Markdown link handling was also corrected: an earlier version kept the URL target instead of the
label, and a subsequent fix left a literal `](` in the folded output.

## 2. Audit totals

| Category | Count | Meaning |
|---|---:|---|
| **Total gold claims** | **125** | as stored |
| A — reachable as stored | **64** | matchable today; no change needed |
| B — mechanically repairable | **32** | a contiguous card span carries the same assertion |
| C — supported, span wrong | **17** | content is in the card, span/convention is wrong |
| D — genuinely unreachable | **12** | no card text supports the claim |

A + B + C + D = 125. Reachable **as stored: 64**. Unreachable **as stored: 61** (B + C + D).

### Proposed actions

| Action | Count |
|---|---:|
| `KEEP` | 64 |
| `REPAIR_QUOTE` | 32 |
| `REPAIR_SPAN` | 0 |
| `REMOVE_UNREACHABLE` | 12 |
| `REVIEW_REQUIRED` | 17 |

No `REPAIR_SPAN` was proposed: every mechanical repair resolved to a different quote string, so
`REPAIR_QUOTE` is the correct action in all 32 cases.

## 3. Category B: the 32 mechanical repairs

Every one is high confidence, byte-verified against the card, and leaves claim type, parameters,
`expected_value`, `testability` and `doc_location` untouched. The repair restores the publisher's
own glyphs and markup; it does not restate the claim.

| Error class | Count | Example (gold → repair) |
|---|---:|---|
| Inline-code markers stripped | 14 | ``source_cik \| string \| …`` → `` `source_cik` \| string \| … `` |
| Dash/arrow glyph written as ASCII | 8 | ``2020-01-01 -> 2026-10-04`` → ``2020-01-01 → 2026-10-04`` |
| Bold markers stripped | 4 | `Quality filters: …` → `- **Quality filters**: …` |
| Leading markdown bullet omitted | 4 | `Removed cancelled flights…` → `- Removed cancelled flights…` |
| Accented letter written unaccented | 2 | ``Numérico`` → ``Numerico`` |
| Markdown link markup stripped | 1 | `…generated using this raw template.` → `…generated using [this raw template](…)` |

Worked examples, with card evidence:

**CLM-0062 / CLM-0063 — the arrow glyph.** Gold records `2020-01-01 -> 2026-10-04`. The card
line is `| \`weather_daily.csv\` | 123,450 | 2020-01-01 → 2026-10-04 |` at U+2192. The model
quoted the card correctly; the annotator normalised the glyph to ASCII. `normalise()` folds
whitespace and curly quotes and deliberately does not bridge glyph families, so this could never
match. Repair restores U+2192. This is the exact case that produced 0 matches on two separate
runs.

**CLM-0015–CLM-0019 — inline code stripped.** Gold reads `kind | burn or neg (paired no-fire
control)`. The card line 44 reads `| \`kind\` | \`burn\` or \`neg\` (paired no-fire control) |`.
Repair restores the backticks.

**CLM-0083 / CLM-0085 — accents dropped.** Gold reads `Numerico`; card line 41 reads
`| \`Age\` | Edad del cliente | Numérico |`. Repair restores `Numérico`. Note this is a closed
fold list of the specific characters observed, never a general NFKD accent strip, which would let
a genuinely different word pass.

**CLM-0056 — dash plus bold.** Gold `**2021-2026:** Extended using…`; card line 129
`- **2021–2026:** Extended using…`. Repair restores the en dash and the bullet.

## 4. Category C: 17 claims supported by the card but with the wrong span

These are **not** mechanical and are **not** auto-repaired. Two distinct problems.

### 4a. Internal ellipsis (5 claims)

`CLM-0055`, `CLM-0094`, `CLM-0095`, `CLM-0101`, `CLM-0102` use `...` to skip mid-sentence text.
The annotation guidelines permit elision "**between list items**", and
`require_verbatim_quote()` tolerates only a `' / '` join. A mid-sentence ellipsis is a different
convention that the pipeline does not model, so there is no mechanical rule that says which
contiguous span is correct.

`CLM-0094` is representative. Gold:

```
filing_date | date | ... Never empty - this is the column the snapshot is cut on, and rows …
```

Card line 49:

```
| `filing_date` | date | Filing date of the 10-K the relationship was read from (ISO-8601). Never empty — this is the column the snapshot is cut on, and rows without a filing on record are not published. |
```

The assertion is fully present. Choosing between the full cell, the tail from "Never empty", or a
` / ` re-elision is an annotation decision. **Action: `REVIEW_REQUIRED`.**

### 4b. Assembled across several card lines (12 claims)

`CLM-0011`, `CLM-0012`, `CLM-0031`, `CLM-0052`, `CLM-0053`, `CLM-0067`, `CLM-0071`, `CLM-0076`,
`CLM-0081`, `CLM-0082`, `CLM-0099`, `CLM-0100`. Each is a real assertion whose text appears in the
card, but across multiple lines, so no single contiguous span carries it. The gold register has no
convention for a multi-line quote.

`CLM-0071` is representative. Gold runs 117 characters and ends `on 90.1% of days in
\`india_aqi\``. Card line 129 reads:

```
CAMS is known to overestimate surface ozone over India, so O₃ is the dominant pollutant on
```

with the remainder on the following line. The claim is legitimate; the span is not quotable.
Repairing it means either splitting into one claim per line or recording a documented multi-line
convention. **Action: `REVIEW_REQUIRED`; no auto-split.**

Note `CLM-0071` also contains a glyph the pipeline does not fold: the card writes a subscript
three (`O₃`) and gold writes `O3`. This is recorded in the audit but does not change the verdict,
since the claim is unreachable on the line break regardless.

## 5. Category D: 12 claims with no supporting card text

No replacement quote was invented for any of these. Where an exact supporting span exists
elsewhere in the same documentation it was used as the repair; where none exists, the claim is
marked unreachable.

### 5a. Annotator's description of absent documentation (6 claims, high confidence)

`CLM-0022`, `CLM-0033`, `CLM-0034`, `CLM-0087`, `CLM-0125`, and `CLM-0103`. Five have the quote
`(no prose documentation; card body is empty apart from the license)`. That is the annotator
describing the **absence** of documentation, not publisher text. Their cards contain only YAML
frontmatter. No model output can match such a quote, and none should.

These are not annotation errors in the sense of a wrong transcription. The information is real —
those datasets genuinely have no prose documentation — but it belongs under `documentation
presence`, which is outside the MVP taxonomy. Recording it as a quoted claim was a category
error in Phase 1. **Action: `REMOVE_UNREACHABLE`, recommend reannotation under documentation
presence rather than deletion of the finding.**

`CLM-0103` is the same pattern: `(card body is almost entirely unreadable mojibake; only links,
the column table skeleton, and the BibTeX block are intact)` on the `ddzyx` card. That card is
refused by the extractor under protocol §3, so its claims are inert regardless.

### 5b. Annotator-supplied labels absent from the card (6 claims, medium confidence)

`CLM-0013`, `CLM-0065`, `CLM-0066`, `CLM-0091`, `CLM-0105`, `CLM-0106`. Each gold quote prefixes
a summary label the publisher never wrote:

| Claim | Gold prefix | Card |
|---|---|---|
| `CLM-0065` | `weather_daily.csv columns:` | `### weather_daily.csv` then a two-column table |
| `CLM-0066` | `air_quality_daily.csv columns:` | `### air_quality_daily.csv` then a table |
| `CLM-0013` | `Each example contains:` | per-column rows only |
| `CLM-0091` | `Columns table:` | table rows only |
| `CLM-0105` | `Original Features table:` | table rows only |
| `CLM-0106` | `Engineered Features table:` | table rows only |

Every *content* token in these quotes does occur somewhere in the card — confirmed token by token —
but never in the annotator's phrasing. These claims are paraphrases dressed as quotes. A model
that emitted them would be rejected by `require_verbatim_quote()` with `QuoteNotFoundError`, which
is the pipeline behaving correctly: a paraphrase is not evidence.

**Action: `REMOVE_UNREACHABLE`.** The underlying facts are recoverable as one claim per table
row, which is what the model emits. That reannotation is a scope decision and is not made here.

`CLM-0011` was initially classified here and then reclassified into category C. It is a
`' / '`-joined YAML claim (`splits: - name: white / num_examples: 4898`) whose fragments sit on
card lines 34, 37 and 38 as separate lines. At least one fragment is genuinely present, so the
claim is a multi-line quote rather than a paraphrase, and removing it would discard a sound
assertion. It is now `REVIEW_REQUIRED`, low confidence, with the fragments named in `evidence`.

## 6. Projected ceilings

Computed with the same `normalise()` + `' / '`-elision semantics as the protocol.

| | Before | After high-confidence repairs + removals |
|---|---:|---:|
| MVP-eligible gold | 106 | 106 |
| MVP-eligible reachable | **58** | **85** |
| **MVP recall ceiling** | **0.5472** | **0.8019** |
| Raw reachable | 64 / 125 | 96 / 125 |
| **Raw recall ceiling** | **0.5120** | **0.7680** |

The documented protocol ceiling is `106/125 = 0.8480`, which accounts only for the 19 non-MVP
claims the prompt cannot emit. It does not account for unreachable quotes, which is the gap this
audit quantifies.

Reading the numbers:

- **+27 MVP claims become matchable** from the 32 mechanical repairs.
- Removing the 12 unreachable claims raises the *denominator* honesty as well as the ceiling: raw
  reachability moves from 0.5120 to 0.7680.
- The 17 `REVIEW_REQUIRED` claims are left untouched in the projection, so **0.8019 is a floor**,
  not a final figure. If all 17 are re-annotated faithfully, the MVP ceiling rises further.
- The MVP ceiling after repair (0.8019) approaches but does not reach the documented 0.8480,
  because 17 review items and 12 removals account for the difference.

**These are properties of the gold register, not of any model.** A projected ceiling is a statement
about what the register makes reachable. It is **not** a benchmark result and must never be
reported as a model score, a model-quality figure, or evidence about extraction ability.

## 7. Claim semantics are preserved by every proposal

Verified across all 125 proposals:

- `claim_type` unchanged: **125/125**
- `parameters_unchanged`: `expected_value`, `testability`, `doc_location`, `referenced_column`,
  `count_unit`, `approximation`, `duplicate_expectation`, `split`, `config` — **untouched in every
  proposal**
- Taxonomy: no proposal retypes a claim
- Every `REPAIR_QUOTE` verified literally present in its card under `normalise()`: **32/32**, 0
  failures
- No fuzzy match was used to accept a repair; a repair is accepted only on byte-exact equality
  after folding the specific annotation errors listed in §3

## 8. Files

| File | Status |
|---|---|
| `docs/gold-register-audit.md` | **created** — this document |
| `pilot/annotations/claims.repair-proposal.csv` | **created** — 125 rows, one per claim |
| `pilot/annotations/claims.csv` | **read-only, unmodified**, SHA-256 `ED8D8B22…F2833E5` |
| `pilot/datasets/registry.csv` | **read-only, unmodified**, SHA-256 `DF1581FB…3D48F0` |

The proposal CSV carries `claim_id`, `dataset`, `claim_type`, `action`, `category`,
`original_quote`, `proposed_quote`, `reason`, `evidence`, `confidence`,
`claim_type_unchanged` and `parameters_unchanged`, so every proposed change is reviewable on its
own without re-running the audit.

## 9. What this audit does and does not establish

**Establishes.** That 61 of 125 gold claims could not be matched by any model output under
protocol §5 as written; that 32 of those fail purely because the annotator stripped markup or
normalised glyphs; that 17 are genuine assertions recorded with an unquotable span; that 12 have no
publisher text behind them at all.

**Does not establish.** Anything about model quality. No model was run. The projected ceilings
describe the register, not a model.

**Does not do.** It does not modify `claims.csv`, does not reannotate, does not split or merge any
claim, does not change the taxonomy, and does not propose any change to matching, normalisation,
the prompt, the protocol, generation or transport configuration.

## 10. Recommendation

**The gold register must be reviewed before a definitive 19/19 run.** Not because the audit is
incomplete, but because running the primary evaluation against a register where 61 of 125 claims
are unmatchable produces a figure that cannot be interpreted — as this investigation already
showed, two runs reported 0 matched claims for reasons that had nothing to do with the model.

Recommended sequence:

1. **Apply the 32 `REPAIR_QUOTE` changes.** Mechanical, high confidence, claim semantics
   unchanged. This alone lifts the MVP ceiling from 0.5472 to ~0.79.
2. **Resolve the 17 `REVIEW_REQUIRED` items.** Each needs a human decision on span, not on
   meaning. The claim content is sound.
3. **Decide the 12 `REMOVE_UNREACHABLE` claims.** Recommended: reannotate the 6
   absent-documentation findings under `documentation presence` rather than discarding them, and
   reannotate the 6 label-prefixed paraphrases as one claim per card table row.
4. **Re-run this audit** against the updated register and record the resulting ceiling in
   `docs/llm-evaluation-protocol.md` §4 alongside the existing `106/125`.
5. **Then** run the primary evaluation on a fresh daily quota, reporting against the corrected
   ceiling.

Do not loosen `normalise()` or `require_verbatim_quote()` to accommodate the broken quotes.
Protocol §5 refuses to repair encoding so that a corrupted or fabricated quote cannot be silently
matched. The defect is in the register, and the correct fix is the register.
