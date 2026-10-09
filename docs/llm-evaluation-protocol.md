# LLM extraction evaluation protocol

Version **1.1**. This document defines how LLM claim extraction is measured against the
Phase 1 gold annotations, so that a reported figure can be reproduced or challenged.

## Version history

| Version | Meaning |
|---|---|
| `1.0` | The original specification. The unit of evaluation was **one gold row = one aggregate assertion**. Every measurement taken under `1.0` remains valid and is reported against `1.0`. Nothing in `1.0` is retracted. |
| `1.1` | The unit of evaluation becomes the **atomic assertion**. Where a gold row aggregates independently verifiable child propositions — typically a documented table flattened into a comma-separated enumeration — that row is no longer the scored unit; its children are. Section 6 defines atomic, aggregate and compound claims, the splitting rules, the quote rule, parent/child lineage, and the revised counting and ceiling definitions. |

`1.1` is primarily a methodology change about **what is being counted**. It does not change
matching (Section 5), scoring (Sections 7–10), the taxonomy, or any checker; those are unchanged
and are stated as unchanged rather than restated.

`1.1` **does** carry changes to the extraction prompt: the advisory cap `DEFAULT_MAX_CLAIMS` moved
from 25 to 52 and then to 57 (§6.9, §13.1), so the `prompt_version` moved through `extract-v2` to
`extract-v3`. Those are the only prompt changes; each is mechanical, and no evaluation result has
been produced under either version.

**`1.1` does not freeze the register.** `pilot/annotations/claims.csv` currently holds **258**
claims — the 125 of Phase 1, less the approved removal, plus 146 atomic children from twelve
Section 6.3 splits. Section 4's totals and table describe the register **as applied and audited**,
not as projected. Section 6.8 records how it was reached: `CLM-0031`, the sole open claim, was
resolved by repairing its quote to the pinned source wording, so the register is frozen.

It defines *what is measured and how*. **This protocol contains no evaluation results.** Live
evaluations may be conducted using this protocol; their results are recorded separately in
evaluation artifacts and the evaluation status documentation. This protocol forbids reporting a
number that was not produced by a real model call.

## Contents

1. [What is being evaluated](#1-what-is-being-evaluated)
2. [Evaluation dataset](#2-evaluation-dataset)
3. [Primary extractable set: 19 cards](#3-primary-extractable-set-19-cards)
4. [Gold reference](#4-gold-reference)
5. [Claim matching](#5-claim-matching)
6. [Atomic, aggregate and compound claims](#6-atomic-aggregate-and-compound-claims)
7. [Metrics](#7-metrics)
8. [Failure metrics](#8-failure-metrics)
9. [Retry accounting](#9-retry-accounting)
10. [Per-claim-type metrics](#10-per-claim-type-metrics)
11. [Model identifier](#11-model-identifier)
12. [Evaluation date](#12-evaluation-date)
13. [Prompt and version identifiers](#13-prompt-and-version-identifiers)
14. [Extraction configuration](#14-extraction-configuration)
15. [Recording failed API calls](#15-recording-failed-api-calls)
16. [Reproducible storage](#16-reproducible-storage)
17. [Command](#17-command)
18. [Reporting rules](#18-reporting-rules)

## 1. What is being evaluated

Does an LLM, given only a dataset's published documentation, recover the same factual claims
that a human annotator recorded?

Extraction only. The evaluation deliberately excludes:

- **verification.** No deterministic checker runs. No claim from LLM output is turned into a
  verdict. Verdicts belong to the Phase 5 pipeline and consume checker outcomes, never LLM
  output.
- **finding generation.** Nothing is written to `pilot/findings/`.
- **the large audit.** This is a 20-card measurement, not a public sweep.

## 2. Evaluation dataset

The **20 Phase 1 card transcriptions** in `pilot/cards/`, each containing the publisher's
`README.md` verbatim at the revision recorded in `pilot/datasets/registry.csv`.

Only the fenced verbatim block is shown to the model. The generated provenance header around
it is auditor-authored and is **excluded**, so the model never sees text the publisher did not
write.

Reading from the existing cards rather than re-fetching keeps the evaluation reproducible and
avoids a second network dependency.

## 3. Primary extractable set: 19 cards

`ddzyx/european-football-matches-top5` is **refused** and excluded from the primary set.

Its documentation is mojibake (UTF-8 decoded as CP936): column names survive, all prose is
destroyed. `ClaimExtractor` detects this and refuses, because building claims on unreadable
text would produce claims nobody can check.

- `allow_corrupted` is **False** by default and must stay False for the primary evaluation.
- `refused_corrupted` is reported as its own metric, never folded into `invalid_responses`,
  because a refused dataset says nothing about model quality.
- Including it would require a separately reported, separately justified run. That is not this
  protocol.

**Primary set: 19 of 20.** Recall denominators are unaffected, because gold recall is computed
per claim type over all 258 gold claims.

## 4. Gold reference

`pilot/annotations/claims.csv` — the canonical register, now **258** scored rows after the
approved repairs, documentation-presence reannotations, one removal, and twelve atomic splits.
The Phase 1 source was 125 manually annotated claims; `claims.csv` is no longer that file.

Read-only. Opened once, never written. The protocol asserts this in a test
(`test_gold_register_is_not_modified_by_the_evaluation`) and records
`gold_reference_modified: false` in every result file.

Under **1.1** the unit of evaluation is the **atomic claim** as defined in Section 6.2, not the
row. A row that aggregates independently verifiable propositions is not the scored unit; its
children are.

The table below counts the register **as it stands**. The Phase 1 figures it used to carry — 125
gold claims, 19 of them non-MVP, a `106/125 = 0.848` ceiling — remain the historical record for the
runs measured against that register. `tests/test_llm_evaluation_protocol.py` asserts the current
figures against the file, so a mismatch between this table and the register fails the suite.

**The register is frozen** (Section 6.8); this table is accurate for the register as applied.

| Gold claim type | Gold claims |
|---|---:|
| column presence/types | 147 |
| value range | 34 |
| class/group balance | 23 |
| row count | 16 |
| non-mvp (outside MVP taxonomy) | 13 |
| date range | 9 |
| missing values | 9 |
| documentation presence | 5 |
| duplicates | 2 |
| **Total** | **258** |

Of those 258, **146 are atomic children** produced by the twelve Section 6.3 splits (Section 6.6),
and **12 aggregate parents** were removed rather than retained. The 13 `non-mvp` legacy rows and
the 5 `documentation presence` rows are non-MVP, giving **240 MVP claims**.

The 18 non-MVP claims are a known asymmetry. Phase 1 recorded them before the v1 taxonomy existed;
under v1 they map to `provenance or attribution` (13) or `documentation presence` (5). The
extraction prompt offers only the seven MVP types and **rejects** anything else, so the model cannot
legitimately produce them. **Their ceiling on recall is therefore 240/258 = 0.9302, not 1.0.**

Reported recall must be stated against that ceiling as well as against 1.0, so the gap is not
mistaken for model weakness.

## 5. Claim matching

An extracted claim matches a gold claim when:

1. the `dataset` is identical, **and**
2. `normalise(quote)` is identical.

`normalise` applies NFC, folds non-breaking space and typographic quotes to ASCII, and
collapses runs of whitespace. It does **not** repair encoding damage, so a corrupted quote
cannot be silently matched.

`claim_type`, `testability`, `expected_value` and `doc_location` are **not** part of matching.
A claim matched on quote but typed differently still counts as matched for precision and
recall; the type discrepancy is visible in the per-type table instead. This keeps the headline
metrics about *whether the assertion was found*, and reserves type accuracy for Section 10.

Matching is **one-to-one, as a multiset**, not set-based.

## 6. Atomic, aggregate and compound claims

Changed in `1.1`. Under `1.0` the unit of evaluation was one register row. `1.1` makes it the
**atomic claim**. Section 6.1–6.7 are the new normative definitions; 6.8 records the register as
applied and its one unresolved claim; 6.9 covers the advisory extraction cap; 6.10 preserves the
`1.0` rule about duplicate quotes, which is unchanged.

### 6.1 Definitions

The three terms are distinct and are not interchangeable.

**Atomic claim.** One claim asserting **one independently verifiable proposition**.

- It has exactly one claim type and one coherent set of parameters. A row count is not a row
  count plus a column count; a `row count` child and a `column presence/types` child are two
  atomic claims, not one atomic claim with two types.
- Its assertion can be adjudicated on its own. Finding the child in the documentation settles
  that child's truth and says nothing about its siblings' truth.
- A range is not compound. "2000 - 2026" is one proposition about an interval; a `value range`
  child asserting `0..3` is atomic.

**Aggregate claim.** A register row that bundles several propositions into one row.

The canonical aggregate is a **documented table flattened into a comma-separated enumeration**.
A card documents columns as separate rows, each with its own name and description; an
annotator who writes `weather_daily.csv columns: date, city, temperature_2m_max, ...` has
produced one row asserting 14 propositions. The row is an artefact of annotation convenience,
not a property of the data.

**Compound claim.** An assertion whose **quote text** bundles multiple numeric facts. This is a
narrower and different thing: it is a property of one sentence, not of a row's scope.
`looks_compound()` in `src/datacard_auditor/llm/validate.py` detects it on the extraction side,
and a compound extracted quote is rejected as `CompoundClaimError`.

| | Property of | Detected by | Consequence |
|---|---|---|---|
| Aggregate | the row's **scope** | human review of the register | split per Section 6.4 |
| Compound | the **quote text** | `looks_compound()` | rejected on extraction as `CompoundClaimError` |
| Atomic | neither | Section 6.4 criteria | the scored unit |

An aggregate row is not automatically a compound quote, and a compound quote is not necessarily
an aggregate row. `CLM-0065` is aggregate and its quote is not compound; `CLM-0023` and
`CLM-0024` are atomic and share one compound sentence.

### 6.2 Why the unit changed

Independent scoring, and precise attribution when extraction fails.

Under `1.0`, a model that recovered 13 of 14 documented `weather_daily.csv` columns scored **zero**
on that claim: the only matchable unit was the whole enumeration, and a partial recovery is not a
match. One error and 13 successes are indistinguishable. Under `1.1` each column is a unit, so
13 of 14 is visible as 13 of 14, and the single miss is attributable to the one column absent.

The same reasoning applies to any aggregate: it converts a graded result into a binary one and
hides partial credit in both directions.

### 6.3 Splitting rule

A register row is split into atomic children when, and only when, **all** of the following hold.

1. **The children are independently verifiable.** Each child can be adjudicated without
   reference to its siblings.
2. **Each child's semantic assertion is preserved.** The child's `expected_value` is the
   documentation's own statement about that child, not a paraphrase or an inference from the
   parent row.
3. **No undocumented fact is introduced.** A child may assert only what the pinned card states.
   A figure obtainable from `pilot/datasets/registry.csv` but absent from the card may not
   become a child.
4. **Each child has a real verbatim quote** from the pinned card, passing
   `require_verbatim_quote()` (Section 6.5).
5. **Split granularity is the documentation's, not the sentence's.** Split at the unit the card
   uses — one table row, one YAML key, one list item. Do not split because a sentence contains
   several words, several numbers, or a conjunction. Two numbers joined by "and" inside one
   range statement is one proposition; that is what `require_atomic()` protects against on the
   extraction side and it applies symmetrically to the gold register.
6. **No fuzzy matching and no reconstructed prose.** A child quote is a contiguous span that
   occurs in the card. It is never assembled from fragments, never reworded, never reordered to
   read more smoothly.
7. **The parent does not remain as a scored claim.** A row whose propositions are now children
   is removed from the denominator. Retaining it would double-count the same propositions and
   reintroduce the aggregate as a unit the model cannot be credited for incrementally.

Rules 1 and 3 are the substantive constraints. Rules 5–7 are mechanical.

`require_atomic()` is the existing mechanical form of rule 5 and is used as evidence, not as the
rule itself: it rejects the whole-table quote for 4 of the 6 motivating claims with
`CompoundClaimError` ("quote appears to bundle several assertions, split it"), and passes for the
other 2 only because those table descriptions lack the numeric conjunctions the heuristic looks
for. A heuristic passing is not a methodology decision.

### 6.4 Quote rule for children

- Each child carries **its own** exact documentation quote. No child shares its parent's quote,
  and no child borrows a sibling's.
- The quote must pass `require_verbatim_quote()` against the pinned card, using the same function
  the evaluation imports.
- A quote may be a single row, cell or span. **Siblings' quotes need not be contiguous** — in a
  table, consecutive rows are one contiguous span, but nothing requires that they be quoted
  together or as a block.
- No quote may contain information the documentation does not support. A child quoting a row
  asserts only that row's fact.
- **The child's meaning must be carried by the child's own quote.** A child whose assertion
  requires text outside its quote is not a valid child; it is the parent's assertion.

### 6.5 Parent and child identity

Lineage is preserved so that every child traces back to exactly one original row.

- The parent's `claim_id` is retained on every child as `parent_claim_id` metadata. The parent
  row is not deleted from history: `docs/gold-register-noncontiguous-resolution.md` and
  `pilot/annotations/claims.noncontiguous-proposals.csv` record the decisions, and this section
  fixes the identifiers.
- **Child identifiers continue the existing `CLM-nnnn` sequence.** The schema documents
  `claim_id` as `CLM-nnnn` and `tests/test_annotations.py` matches `^### CLM-\d{4}` in the
  per-dataset annotation files, so a dotted or suffixed form such as `CLM-0126.a` would break a
  pinned assertion for no methodological gain. Children therefore take the next unused integers
  in sequence, in a deterministic order: parents ascending by `claim_id`, and within one parent,
  children in card order.
- Existing `claim_id` values are **never reassigned or reused**. A number already in the
  register belongs to the claim that has it.
- Child identifiers are **stable across reruns**: derived deterministically from the parent
  `claim_id` and the child's position in the card, so regenerating the expansion reproduces the
  same identifiers.
- Every child resolves to exactly one parent. A child never serves as a parent.

This is the least disruptive format the existing schema permits. A format such as
`CLM-0126.a` was considered and rejected: it encodes lineage in the identifier at the cost of
breaking a pinned `CLM-\d{4}` assertion and diverging from the documented `CLM-nnnn` shape. Lineage
belongs in a metadata column, which is where a query can filter on it.

### 6.6 Counting

Under `1.1` every report of the gold register states five numbers, not three:

| Reported quantity | Definition |
|---|---|
| `total_atomic_claims` | every scored claim, children counted individually |
| `mvp_atomic_claims` | atomic claims whose migrated type is in `MVP_TYPES` |
| `non_mvp_atomic_claims` | `total_atomic_claims` − `mvp_atomic_claims` |
| `parent_claims` | register rows that were split, retained as lineage, **not** scored |
| `split_expansion_count` | `total_atomic_claims` − unscored register rows before the split |

Additional rules:

- **The removed aggregate parent is not counted in any denominator.** Not raw, not MVP, not
  per-type. It is not scored and it is not a floor on recall.
- A parent appears in `per_claim_type` **only** through its children's types. The parent's own
  type is not reported as a gold type, because no gold claim of that row's scope remains.
- Claims explicitly outside the MVP taxonomy **remain non-MVP**. Splitting does not promote
  them; it changes how many of them there are.
- `documentation_presence` and `documentation integrity` claims **remain non-MVP** under this
  protocol. They sit in `NEW_TYPES`, they have no checker, and a split or a retype does not
  promote them. Only a later protocol version can promote a type into `MVP_TYPES`, and doing so
  would require a checker and a prompt taxonomy change as well.
- Where the same sentence legitimately backs two atomic claims (Section 6.9), those claims are
  each counted once.

### 6.7 Ceiling calculation

```
raw_ceiling      = reachable atomic claims / total atomic claims
mvp_ceiling      = reachable MVP atomic claims / total MVP atomic claims
```

where "reachable" is the Section 5 text-matching property: `normalise(quote)` occurs in the
normalised card, with the ` / ` multi-table rule.

Two constraints on how this may be reported.

1. **A projected ceiling is not a model score and must be labelled as a projection.** A figure
   computed from a proposed expansion, before `claims.csv` is updated and re-audited, is a
   **register-audit projection**. It becomes a live ceiling only when the register actually
   contains those claims and the audit has been re-run against it. Projections are never
   reported alongside a model's recall as if they were comparable.
2. **A ceiling is a property of the register, not of any model.** It says what a perfect extractor
   restricted to the MVP taxonomy could achieve against the register as annotated. It says
   nothing about whether any model achieved it.

A projected MVP fraction that rises after a split is **not** evidence that the register became
easier. The denominator grew by claims that are reachable by construction, because each was
derived from a verified verbatim span, while the task became harder: one correct aggregate
extraction is replaced by 14 correct column extractions. The fraction is not comparable across a
split and must not be presented as an improvement.

### 6.8 The register as applied, and what remains unresolved

`1.1` defines the methodology. The twelve Section 6.3 splits have now been **applied**, so the
figures in Section 4 are measured from the register, not projected.

| State | Value |
|---|---|
| `claims.csv` rows | **258** |
| MVP claims | **240** |
| non-MVP claims | **18** |
| Atomic children | **146**, across **12** parents |
| Scored aggregate parents remaining | **0** |
| Split expansion | **+134** (146 children replacing 12 parents) |
| Register lineage | `parent_claim_id` column, plus `pilot/annotations/claims.split-manifest.csv` |

The register was reached from the Phase 1 register by: two quote repairs, five reannotations to
`documentation presence`, one removal (`CLM-0103`), twelve splits, and the `CLM-0031` quote
repair below.

**The register is frozen.** `CLM-0031` was the sole open claim and is now resolved:

| Item | Value |
|---|---|
| Card | `avihayamor/US_flight-delay-2024`, revision `12f59eedda47052143417d72a04c142b9805e4f1` |
| Card and pinned source both say | `~9–6` (U+2013, no digit 1) |
| Gold said | `~9-16` (matched no source text) |
| Evidence | retrieved publisher README at the pinned revision, byte-identical to the card body; see `docs/clm-0031-evidence-review.md` |
| Disposition | **`REPAIR_QUOTE`** to the verbatim source span; type, testability and parameters unchanged |

The string `9-16` occurred nowhere except as gold's own quote. The retrieved source established
the card's wording without inference, so the repair adopts it; the suspected publisher typo was
not corrected by guessing. Full audit in `docs/gold-register-finalisation-log.md`: 258/258
reachable, 240/240 MVP.

**The definitive benchmark is unblocked**, subject to the preflight checklist in
`docs/extract-v3-benchmark-preflight.md`.

Figures from here on are register audits under protocol 5 text matching, not model scores, unless
they come from a live run recorded in `evaluation/llm/`.

### 6.9 Advisory extraction cap (`DEFAULT_MAX_CLAIMS`)

Changed in `1.1` twice, and the reason matters. The value is **57**. What follows states what the
number is, why 25 was not sufficient, why 52 was not sufficient either, and how 57 was derived.

#### 6.9.1 What the number is

`DEFAULT_MAX_CLAIMS` is an **advisory output-budget hint**. It is **not** an enforced ceiling and
**not** a scored constraint.

Traced to every consumer, it has exactly one effect: it is interpolated into the system prompt as
the single sentence `Emit at most {max_claims} claims.`

| Property | Actual behaviour |
|---|---|
| Prompt instruction | **yes — this is its only effect** |
| Enforced by the parser | **no** — `parse_response` counts nothing |
| Enforced by the validator | **no** — `validate_claims` and `require_atomic` count nothing |
| Over-cap response rejected | **no** |
| Over-cap response truncated | **no** |
| Affects evaluation accounting | **no** — matching is `dataset` + `normalise(quote)` |
| Recorded in results | **yes** — `extraction_configuration.max_claims_per_dataset` |
| Read back by any scorer | **no** |

Because it is advisory, a compliant model may stop at the stated number while a model that ignores
it is unaffected. Nothing downstream distinguishes the two cases.

`ExtractionRequest` in `src/datacard_auditor/llm/types.py` carries documentation only. It used to
carry a second `max_claims: int = 25` literal, but **no code ever constructed that dataclass**, so
it was inert and was **removed** rather than updated: a stale `25` sitting beside the approved value
would be a conflicting configuration, and there is now exactly one source of truth,
`DEFAULT_MAX_CLAIMS` in `src/datacard_auditor/llm/prompt.py`, which `ClaimExtractor.extract()`
reaches by calling `build_system_prompt()` with no argument. `tests/test_llm_extraction.py` pins
that.

#### 6.9.2 Why 25 was insufficient, and why 52 also was

Three successive registers, three successive caps. Each was insufficient for the next, and the
sequence is the reason the derivation is now derived rather than asserted.

| Register | Largest per-card gold count | Cap at the time | Problem |
|---|---:|---:|---|
| Phase 1 | 16 | 25 | held, with only 1.56× headroom — tight already |
| after six splits (projected) | 47 | 25 | **unachievable** by 22 claims |
| after twelve splits (applied) | **52** | 52 | **exactly binding** — zero headroom |

The 47 was the projected maximum for **six** splits. Applying all twelve raised the maximum to 52,
because `CLM-0067` contributes six atomic children to `AkshayKarthick/india-weather-air-quality`,
the card that is now largest. A cap equal to the largest count leaves no margin at all: a compliant
model told "at most 52" could find all 52, and nothing more, so the card's recall ceiling is
achievable only in the limit — which is the fairness problem arriving again.

| Dataset | Claims at Phase 1 | Claims now | Over 25? |
|---|---:|---:|---|
| `AkshayKarthick/india-weather-air-quality` | 16 | **52** | yes, by 27 |
| `nezahatkorkmaz/heart-disease-dataset` | 12 | 46 | yes, by 21 |
| `dhyann2815/india-crop-yield-prediction` | 13 | 27 | yes, by 2 |
| `SAMPOQ/supply-chain-10k` | 12 | 20 | no |
| `moritzrengert1/wildfire_global` | 9 | 19 | no |
| `ddzyx/european-football-matches-top5` | 4 | 15 | no |
| `codesignal/wine-quality` | 3 | 14 | no |
| `inGeniia/german-credit-risk_credit-scoring_mlp` | 5 | 14 | no |

Per-dataset counts measured from `claims.csv` as applied. The maximum, **52**, belongs to
`AkshayKarthick/india-weather-air-quality`.

25 was already within 1.56× of the largest Phase 1 card and equals no register-derived quantity: it
is roughly 3.8× the mean of 6.6 claims per primary card. It was a round default that was never
validated against a per-card gold count. The splits did not create the problem; they exposed one
that was already latent.

The harm is fairness. A compliant model instructed to stop at 25 would never be asked about 22 and
21 claims on two cards, which would enter the recall denominator as permanent false negatives. The
resulting figure would measure the harness rather than extraction. §18 rule 1 forbids reporting a
number that does not mean what it appears to mean, and a recall depressed by an undeclared
instruction fails that even though the number itself is real.

#### 6.9.3 Derivation of 57

| Component | Value | Status |
|---|---:|---|
| Largest per-card atomic gold count | **52** | **register-derived**, measured from `claims.csv` as applied |
| Engineering margin | **5** | **explicit engineering judgment — NOT a register fact** |
| `DEFAULT_MAX_CLAIMS` | **57** | 52 + 5 |

The **52** belongs to `AkshayKarthick/india-weather-air-quality` and is measured, not estimated:
its 16 Phase 1 claims minus three split parents (`CLM-0065`, `CLM-0066`, `CLM-0067`) plus
`14 + 19 + 6 = 39` atomic children gives `16 − 3 + 39 = 52`.

The **+5 is a deliberate engineering judgment.** It is a margin chosen to leave headroom above the
largest card. It is **not** derived from the register, is not a measured quantity, and must never
be reported as one. A reader who rejects the margin can substitute another and recompute; the
derivation is transparent precisely because that is possible.

The cap is reproducible from the register:

```
max over datasets of ( gold claims for that dataset )   +   engineering margin
```

At this register that is `52 + 5 = 57`.

**The margin must be re-examined whenever the register changes.** A test derives the largest
per-card count from `claims.csv` on every run and asserts
`DEFAULT_MAX_CLAIMS >= largest_per_card`, so a register revision that outgrows the cap fails the
suite instead of silently making one dataset's recall unachievable.

#### 6.9.4 What 57 does and does not claim

57 is intended to **prevent the extraction harness from instructing a compliant model to stop
before the complete atomic gold set can be emitted** for any single card in this register.

It does **not**:

- guarantee that any model emits 57 claims, or any particular number of claims;
- guarantee that all 52 claims for the largest card are emitted — reachability of each claim
  is a separate register property (Section 6.8: 258/258);
- guarantee valid claims — validation is unchanged, and every claim still faces
  `require_verbatim_quote()`, `require_atomic()`, type and parameter checks;
- change the extraction task: same documentation, same rules, same output schema, same
  one-request-per-card semantics.

The separate output budget, `DEFAULT_MAX_OUTPUT_TOKENS = 16384` (`gen-v1`), is unchanged and is a
different constraint: it bounds response tokens and is shared with reasoning-model thinking
tokens. At the projected 47 claims the payload is roughly 4,100 tokens, within that budget, so the
token ceiling is not what limited the split.

#### 6.9.5 Alternatives that were considered and rejected

Recorded so the reasoning is not repeated. Full analysis in
`docs/protocol-1.1-max-claims-resolution.md`.

| Option | Rejected because |
|---|---|
| Report a cap-bound dataset as incomplete, on the `refused_corrupted` pattern | honest, but leaves 22 and 21 claims unreachable; those cards would hold ~30% of the register and contribute ~0% of the signal |
| Keep 25 and declare the per-dataset ceiling as below 1.0 | same defect, and changes nothing in scoring |
| Multiple extraction calls per card, union the claims | overlapping passes are charged to precision as false positives, and recall becomes a function of how many times the model was asked; destroys reproducibility |
| Chunk the documentation deterministically | changes the extraction task; a quote straddling a chunk boundary is unquotable and rejected, penalising the model for the harness's boundary |

### 6.10 Duplicate quotes

The multiset matching rule is unchanged from `1.0`. Phase 1 split compound statements into atomic claims **while quoting the same sentence twice**. Four pairs in the gold register share an identical `(dataset, quote)`:

- CLM-0023 and CLM-0024 — `**Size:** 100,000 rows sampled, 35 columns` (row count, then column count)
- CLM-0088 and CLM-0089 — `**16,106 rows across 2,643 filers**, ...` (row count, then group balance)
- CLM-0165 and CLM-0179 — `| \`date\` | Local date (Asia/Kolkata) |` (one identical row documenting the same column in two different files)
- CLM-0166 and CLM-0180 — `| \`city\` | City name (join key to cities.csv) |` (one identical row documenting the same column in two different files)

Set-based matching collapsed these pairs and under-reported recall as 123/125 on the Phase 1
register. Multiset matching is therefore mandatory, and every pair must be matchable by two
separate extracted claims quoting the same sentence or row.

`1.1` does not change this. All four pairs are already atomic, so Section 6.3's splitting rule does
not apply to them: they are two propositions from one sentence or row, and one sentence or row
backing two children is the correct representation. Only an **aggregate** row is split, and a sentence
or row that genuinely states two facts is not aggregated by having its quote shared.

Consequence for the model: an atomic quote may legitimately back two claims. The prompt asks
for one assertion per claim, and the pipeline rejects a compound quote as
`CompoundClaimError`. A single extracted claim therefore matches **at most one** gold claim;
the second member of a pair is counted as a missed gold claim unless the model emits it too.

The model is not credited twice for one quote, and is not penalised for failing to split
compound statements it never split correctly — those failures surface as a false negative
against the second member of the pair.

## 7. Metrics

Let `G` = gold claims (258), `E` = extracted claims, `M` = matched pairs.

**The three formulas are unchanged by `1.1`.** Only the composition of `G` changes: under `1.1`,
`G` counts atomic claims per Section 6.6, and an unscored parent contributes nothing to it. A
model's precision and recall are computed by exactly the arithmetic below.

### Precision

```
precision = M / E        (0 when E = 0)
```

The fraction of extracted claims that correspond to a real gold claim. Penalises
over-generation, including fabricated quotes — though a fabricated quote is normally rejected
before scoring by `QuoteNotFoundError`, so it never reaches the numerator or denominator.

### Recall

```
recall = M / G        (0 when G = 0)
```

Also reported against the 240-claim MVP ceiling of Section 4.

### F1

```
f1 = 2 * precision * recall / (precision + recall)        (0 when both are 0)
```

Harmonic mean, so it is dominated by the weaker of the two. That is deliberate: an extractor
that emits one confident claim scores poorly, which is the correct signal.

### Reported precision, recall and F1 are `null` on a dry run

A dry run calls a stub and extracts nothing. Reporting `0.0` would be indistinguishable from
a model that failed completely, so the metric fields are `null` and `dry_run: true` is recorded.
A `null` is never a result.

## 8. Failure metrics

Three distinct counters, never merged:

| Metric | Definition | Recorded when |
|---|---|---|
| `unsupported_claim_types` | Extraction attempts rejected because the model emitted a claim type outside the seven MVP types | `UnsupportedClaimTypeError`. **Not retried** — a later attempt will not widen the taxonomy. |
| `invalid_responses` | Responses rejected as unusable: malformed JSON, empty body, non-verbatim quote, compound quote, unknown enum value, missing required parameter, inferred `config`/`split`, or any provider/transport failure | `MalformedOutputError`, `QuoteNotFoundError`, `CompoundClaimError`, `MissingParameterError`, `InferredScopeError`, `ProviderError` |
| `refused_corrupted` | Datasets refused before any call, because documentation is corrupted | `DocumentationCorruptedError` |

**Routing is by exception type, never by message wording.** `ClaimExtractor` records a
`FailureKind` on every result, so rewording a message cannot move a failure between buckets.
`tests/test_llm_failure_routing.py` pins this, including a case whose message deliberately
contains the words `corrupted`, `MVP taxonomy` and `unsupported` and must still be counted as
an invalid response.

A response that fails validation is rejected **whole**, not per claim. One fabricated quote
discards a batch of otherwise good claims, because a batch containing a fabricated quote has
unknown integrity.

`failed_datasets` additionally lists the dataset and the reason text for each failure.

## 9. Retry accounting

`retries` is `sum(max(0, attempts - 1))` over all datasets, where `attempts` counts provider
calls made for that dataset.

Retried: malformed JSON, empty response, provider transport failure, HTTP error, any
validation failure other than the non-retryable classes above.

Not retried: unsupported claim type, corrupted documentation.

Default `max_attempts` is **3** per dataset. Recorded in `extraction_configuration.max_attempts`.

## 10. Per-claim-type metrics

For each claim type `T`, over the union of gold and extracted types:

```
recall(T)    = matched gold claims of type T / gold claims of type T
precision(T) = extracted claims of type T that matched a gold claim of type T
               / extracted claims of type T
```

Both `gold` and `extracted` counts are reported alongside, and a `null` is used where the
denominator is zero — an undefined ratio is not `0.0`.

Precision is attributed to the type the **extractor** assigned, not the gold type, so a
mis-typed claim lowers the precision of the wrong bucket and shows up as a cross-type error.
Types present only in gold have `extracted: 0` and `precision: null`.

The per-type table is the diagnostic for systematic failure: a low-recall type indicates a
category the model under-finds, and a low-precision type indicates one it over-generates.

Under `1.1` the per-type `gold` counts are **atomic** counts per Section 6.6. A split parent
contributes no row to this table; its children contribute rows of their own types. That is the
intended effect: after splitting, a per-type table shows which column-level claims were found,
rather than one all-or-nothing row for a whole table.

## 11. Model identifier

`model_identifier`, taken from `DATACARD_LLM_MODEL` or `--model`.

It is **never defaulted**. A missing model is a hard configuration error, so no request is
ever sent with an identifier nobody has verified. A model id that does not exist surfaces as an
HTTP error from the provider, recorded in `failed_datasets` with its status and body.

Credentials come from `DATACARD_LLM_API_KEY` only (overridable via
`DATACARD_LLM_API_KEY_ENV`). No key is hardcoded, logged, or persisted; the result file
records `credential_present`, never the secret.

The extraction is **not deterministic** (`extraction_configuration.nondeterministic: true`).
Repeat runs may differ. Figures are therefore single-run observations, not reproducible
constants, and any comparison between two models should account for that.

## 12. Evaluation date

`evaluation_date`, an ISO-8601 UTC timestamp recorded at run start
(`datetime.now(UTC).isoformat(timespec="seconds")`).

Because the underlying documentation is versioned, a result should also be tied to the card
revisions it used. Each extracted record carries `dataset_revision` from the card, so the
provenance of the input is recoverable per claim.

## 13. Prompt and version identifiers

| Identifier | Value | Meaning |
|---|---|---|
| `protocol_version` | `1.1` | This specification. `1.0` measurements remain valid and are reported against `1.0`. |
| `prompt_version` | `extract-v3` | `PROMPT_VERSION`, bumped whenever `SYSTEM_PROMPT` or `build_user_prompt` changes. See the transitions below. |

`prompt_version` identifies the prompt independently of the package version, so a result can
be tied to the exact prompt that produced it. Bump it in the same commit as any prompt change;
a recorded result whose prompt version does not match the current code is not comparable.

| Prompt version | `DEFAULT_MAX_CLAIMS` | Status |
|---|---:|---|
| `extract-v1` | 25 | superseded; results recorded under it remain historical and valid (§18 rule 13) |
| `extract-v2` | 52 | superseded; never used for a recorded run (§13.2) |
| `extract-v3` | **57** | current |

### 13.1 Prompt version transitions

Three versions, one mechanical difference each: the numeric advisory cap.

| | `extract-v1` | `extract-v2` | `extract-v3` |
|---|---|---|---|
| `DEFAULT_MAX_CLAIMS` | 25 | 52 | **57** |
| System prompt sentence | `Emit at most 25 claims.` | `Emit at most 52 claims.` | `Emit at most 57 claims.` |
| Every other prompt line | identical | identical | identical |

`extract-v1` → `extract-v2` moved the cap from 25 to 52 because the largest **projected** per-card
atomic gold count was 47, so 25 would have instructed a compliant model to stop early.

`extract-v2` → `extract-v3` moved the cap from 52 to 57 because applying all **twelve** approved
splits raised the largest per-card count to 52, which left the cap exactly binding with no headroom.

**The only semantic change in each transition is the numeric advisory cap.** Nothing else in the
prompt was reworded, reordered, strengthened, weakened or tuned. The taxonomy offered, the seven
hard rules, the parameter instructions and the JSON output schema are unchanged.

The `prompt_version` bumps are **mechanical and required**: `DEFAULT_MAX_CLAIMS` is interpolated
directly into `SYSTEM_PROMPT`, so changing its value changes the rendered prompt text. Leaving the
version behind would mislabel every subsequent result.

**Explicitly unchanged by both transitions**, and required to stay unchanged:

- generation configuration: `gen-v1`, `DEFAULT_MAX_OUTPUT_TOKENS = 16384`
- transport configuration: `transport-v1`, `DEFAULT_MIN_REQUEST_INTERVAL = 60.0`
- the MVP taxonomy and the seven hard rules
- claim matching (§5), including multiset matching
- precision, recall, F1 and per-type formulas (§7, §10)
- the three failure counters (§8) and retry accounting (§9)
- all checker behaviour, all verdict mapping and verdict code
- provider code, request dialects and request pacing

No extraction result was produced under `extract-v2` or `extract-v3`. `extract-v1` results remain
historical and are **not** relabelled; see §18 rule 13.

### 13.2 Why `extract-v2` exists with no recorded run

`extract-v2` was a real release, not a placeholder: the code ran `DEFAULT_MAX_CLAIMS = 52`, the
rendered prompt said `Emit at most 52 claims.`, and the tests passed. It is superseded because
applying the six remaining approved splits made its largest-per-card figure wrong before any live
run used it.

That is the honest sequence to record: a version can be superseded without ever producing a
measurement, and doing so is cheaper than a recorded result that measured a cap-bound harness.
`extract-v2` stays on the version table permanently, so the history is complete rather than
gap-free.

## 14. Extraction configuration

Recorded verbatim in every result file:

| Field | Value | Effect |
|---|---|---|
| `max_attempts` | 3 | Retries per dataset. |
| `max_claims_per_dataset` | **57** | Advisory output-size hint rendered into the system prompt as `Emit at most 57 claims.` Advisory only: no parser, validator or scorer reads it. See §6.9. |
| `allow_corrupted_documentation` | `false` | Corrupted documentation refused. |
| `gold_csv` | `claims.csv` | Gold reference file name. |
| `cards_dir` | `cards` | Documentation source directory. |
| `nondeterministic` | `true` | Single-run figures only. |

### 14.1 Derivation of `max_claims_per_dataset` = 57

Reproducible from the canonical register as applied.

| Component | Value | Status |
|---|---:|---|
| Largest per-card atomic gold count | **52** | register-derived, measured from `claims.csv` |
| Engineering margin | **5** | **engineering judgment, NOT a register fact** |
| `max_claims_per_dataset` | **57** | 52 + 5 |

| Record | Value |
|---|---:|
| First value (`extract-v1`) | 25 |
| Second value (`extract-v2`) | 52 |
| Largest per-card atomic gold count | 52 |
| Explicit engineering margin | 5 |
| Current value (`extract-v3`) | **57** |

Computation:

```
max over datasets of ( gold claims for that dataset )   +  engineering margin
=  max( 52, 46, 27, 20, 19, ... )                     +  5
=  52                                                 +  5
=  57
```

The **52** belongs to `AkshayKarthick/india-weather-air-quality` and is measured from the
register as applied, not estimated: 16 Phase 1 claims, of which `CLM-0065`, `CLM-0066` and
`CLM-0067` are split parents expanding to 14, 19 and 6 atomic children, giving
`16 − 3 + 14 + 19 + 6 = 52`.

The `+5` is an **explicit engineering margin**. It is a judgement about headroom, not a quantity
measured from the register, and it must never be presented as register-derived. It is stated
separately so that a reader who rejects it can substitute a different margin and recompute 57 by
hand.

**The derivation is now measured, not projected.** The earlier 47 was a projection made before the
splits were applied and was recorded as one. With the register frozen, the largest per-card count
is read from `claims.csv` on every test run, and
`tests/test_llm_evaluation_protocol.py` asserts both that the cap is at least that count and that
the margin is still 5. A register revision that outgrows the cap fails the suite rather than
silently making one dataset's recall unachievable.

## 15. Recording failed API calls

A failed call never aborts the run and never silently disappears.

- Provider transport failures, HTTP errors, and unusable payloads are raised as
  `ProviderError` by the adapter, carrying the status code and a truncated body.
- The pipeline retries retryable failures, then records the final error type and message.
- A dataset whose extraction ultimately fails is listed in `failed_datasets` with
  `{dataset, reason}` and increments exactly one of the Section 8 counters.
- Claims from datasets that succeeded are kept. Partial success is normal and is reported as
  counts, not as an all-or-nothing outcome.
- **A credential or configuration failure aborts before any call and writes nothing.** The
  command exits `2` and creates no result file, so a missing key can never produce a file that
  looks like a result.

## 16. Reproducible storage

```
evaluation/llm/<UTC-timestamp>/extraction-results.json    protocol metadata, metrics, per-type, failures, records
evaluation/llm/<UTC-timestamp>/extraction-results.csv     one row per extracted claim
```

Each run writes to a **fresh timestamped directory** of the form `YYYY-MM-DDTHHMMSSZ`, which is
the only path used when `--out` is omitted. An existing `extraction-results.json` is **never
overwritten**: the write fails with `EvaluationArtifactExistsError` and leaves every existing
file untouched. Results are not covered by version control, so a result replaced in place would
be unrecoverable, and a reported figure must remain auditable against the artifact that produced
it. To keep several runs side by side, give each its own `--out` directory.

The JSON `protocol` block is the reproducibility record and contains: `protocol_version`,
`specification`, `prompt_version`, `evaluation_date`, `model_identifier`, `dry_run`,
`uses_llm`, `generates_verdicts`, `uses_deterministic_checkers`, `evaluation_dataset`,
`primary_extractable_set`, `gold_reference`, `gold_reference_modified`, `matching_method`,
`corrupted_documentation_policy`, and `extraction_configuration`.

Alongside: `metrics`, `per_claim_type`, `failed_datasets`, `false_positive`,
`false_negative`, and per-claim `records`.

`false_positive` lists every extracted claim that matched nothing, with dataset and quote
prefix. `false_negative` lists every unmatched gold claim id. A reader can audit any aggregate
figure against these lists.

To reproduce a figure: re-run the command, then check that `prompt_version`,
`protocol_version`, `gold_reference`, and `extraction_configuration` are unchanged. Model
sampling is not seeded, so expect variation; treat differences within a few points as noise.

## 17. Command

```powershell
$env:DATACARD_LLM_API_KEY = "..."      # never committed
$env:DATACARD_LLM_MODEL = "..."        # a model id you have verified; no default
python -m datacard_auditor.llm.evaluate
```

| Flag | Effect |
|---|---|
| `--model` | Override `DATACARD_LLM_MODEL`. |
| `--out` | Output directory. Defaults to a fresh `evaluation/llm/<UTC-timestamp>/` per run. An existing `extraction-results.json` is never overwritten. |
| `--max-attempts` | Retries per dataset. Default 3. |
| `--dry-run` | Stub client. Prints zeros, writes metrics as `null`, marks `dry_run: true`. |

Exit codes: `0` completed, `2` configuration or credential failure with nothing written.

The evaluation uses **no** API key when run under `--dry-run` or in the test suite. Tests stub
the provider transport, so the suite passes with no credential.

## 18. Reporting rules

1. **Never report a metric that was not produced by a model call.** No extrapolation from a
   dry run, no illustrative values.
2. **Always state the 240/258 MVP ceiling** alongside recall (Section 4). A result recorded
   against the Phase 1 register still reports its historical `106/125 = 0.848` ceiling.
3. **Always report the three failure counters separately** (Section 8).
4. **Never report a verdict derived from LLM output.** This protocol produces claims only.
5. **Always record the model identifier and prompt version** with any figure.
6. If a result file has `dry_run: true` or `null` metrics, it is not a result and must not be
   cited as one.
7. **Always state the protocol version, and never compare figures across protocol versions
   without saying so.** A `1.0` measurement and a `1.1` measurement are not comparable unless the
   register is identical; if a split happened in between, the denominators differ and the
   comparison is meaningless. Section 6.7.
8. **Never present a register-audit projection as a ceiling or a result.** A pre-split figure is a
   projection until `claims.csv` contains the claims and the audit has been re-run (Section 6.8).
9. **A ceiling is a property of the register, not of a model** (Section 6.7).
10. **Never present a projected fraction that rose after a split as an improvement.** It is not
    comparable with the pre-split fraction (Section 6.7).
11. **`extract-v1`, `extract-v2` and `extract-v3` results must never be presented as directly
    comparable benchmark results** without explicitly identifying the prompt-version change. The
    only difference between them is the advisory cap (25 → 52 → 57, §13.1), and a figure produced
    under one is not a like-for-like counterpart to a figure produced under another.
12. **Always report a run's `prompt_version`.** It identifies which advisory cap was in force and
    is required for any comparison to be meaningful.
13. **Existing results are historical and must not be rewritten or relabelled.** An artifact keeps
    the version it was recorded under permanently; it is never edited to say `extract-v3`, and a
    corrected or superseded result is a new artifact rather than an edit.
14. **Never modify an existing artifact to match current code.** Results are not covered by version
    control, so an artifact replaced in place is unrecoverable (§16).
15. **Never report a figure while a gold claim is unresolved without saying so.** No claim is
    currently unresolved; had `CLM-0031` stayed open, every recall figure would have carried one
    unmatchable claim in its denominator for a gold-register reason rather than a model reason.
16. **Never present a register-audit ceiling as a measured recall** (Section 6.7).
