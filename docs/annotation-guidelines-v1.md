# Annotation guidelines v1

How to produce claims that satisfy `docs/claim-taxonomy-v1.md` and
`schemas/claim.schema.json`.

Phase 1 produced 125 claims by hand. These guidelines formalise what that pass did, so later
passes are consistent with it.

## The annotation pass

1. Read the publisher's documentation at the pinned revision. Do not read a description of it.
2. Record every **factual assertion about the data** as an atomic claim.
3. Quote it verbatim. Never paraphrase.
4. Record where it appears, precisely enough to re-find it.
5. Judge testability. Do **not** judge truth.
6. Leave the verdict unset.

## Atomicity

One assertion per claim. Split when a statement bundles two.

Phase 1 example — `avihayamor` states:

> "**Size:** 100,000 rows sampled, 35 columns"

Split into two claims: a `row count` claim (100,000) and a `column presence/types` claim
(35 columns). Merged, a checker could only ever confirm or contradict the pair.

Split also when qualifiers apply to different parts: "16,106 rows across 2,643 filers" is a
row count *and* a group balance.

## Quoting

- **Verbatim.** Preserve wording, capitalisation, and punctuation.
- **Never correct the source.** If the publisher writes `cancelled == 0` to mean "remove
  cancelled flights", quote it and flag the contradiction in `notes`. Silently fixing it
  destroys the evidence.
- **Never repair corruption.** `O�,�` for ozone is quoted as found. A repaired quote is a
  fabrication.
- **Quotes may be elided with `/`** between list items, as Phase 1 did, but must not be
  reworded.
- An absent statement has no quote. Record it under `documentation presence`, where the absence
  itself is the finding.

## Documentation location

`README.md, '<heading>'` or `README.md, YAML <path>`. Good:

- `README.md, 'Dataset Summary' table`
- `README.md, YAML dataset_info.splits`
- `README.md, 'Engineered Features'`

A location that does not let someone find the quote again is too vague.

## Choosing a claim type

Use the narrowest type that fits. Full definitions in the taxonomy doc.

| The claim is about | Use |
|---|---|
| How many things there are | `row count` — and state the unit |
| What columns exist and what type | `column presence/types` |
| Whether values are absent | `missing values` |
| The span of a date/time column | `date range` |
| How a category or group distributes | `class/group balance` |
| Repeated rows or entities | `duplicates` — and state the expectation |
| The permitted values or bounds of a column | `value range` |
| Whether values were generated or imputed | `synthetic or generated data` |
| Origin, mirror status, attribution, extraction | `provenance or attribution` |
| Whether documentation exists at all | `documentation presence` |
| Whether documentation is legible | `documentation integrity` |
| A column computed from other columns | `derived value formula` |

If none fit, do **not** force one. Record the reason in `notes` and raise a taxonomy change.
Phase 1's 19 `non-mvp` claims were exactly this case, and they became the five new types.

## Judging testability

Ask: *could a deterministic checker produce an observation that settles this?*

**`testable`** — concrete expectation, named target, artifact available.
- "Total Records | 21,750" → `row count`, 21,750
- "`thr` | 3 = normal; 6 = fixed defect; 7 = reversable defect" → `value range`, {3,6,7}

**`ambiguous`** — two reasonable readings give different observations.
- "**Instances**: ~300 patients" — approximate, and actually 303
- "123-125 rows for training" — an interval where a count is implied
- "Removed cancelled flights (`cancelled == 0`)" — contradicts its own rationale

**`cannot-verify`** — no checker has a target.
- "Extended using state-crop-specific linear trend extrapolation" — provenance, not a table property
- "One class is linearly separable from the other 2" — model geometry
- "Raw metrics contain commas (`11,257`)" — a data-quality fact, not a value bound

Testability is **not** a severity. A badly wrong claim and a vague claim are both `ambiguous`.

## Recording parameters

Phase 2 requires three. They are not optional decoration — each exists because omitting it made
a checker target undefined.

| Parameter | Required for | Rule |
|---|---|---|
| `count_unit` | `row count` | Ask "what is being counted?" If the payload is documents or files, say so. |
| `approximation` | `date range`, `value range` | Exact unless hedged or interval-for-a-scalar. |
| `duplicate_expectation` | `duplicates` | Say whether duplicates are absent, present by design, or a specific count. |

**`count_unit`** — Phase 1's most consequential gap. `AYUSHKHAIRE` states "5752" meaning 5,752
JSON files. Without a unit, `row_count_check` has no target.

**`approximation`** — an interval that *is* the claim is exact. `Year range 2000 - 2026` and
`ca is 0-3` are exact. A hedge (`~300`) or an interval standing in for one number
(`123-125 rows`) is approximate.

**`duplicate_expectation`** — `SAMPOQ` states duplicates are intentional. A checker that flags
any duplicate would false-positive. Expected count, or "present by design", not a boolean.

## Recording `notes`

`notes` is where the judgement goes, since the verdict field is not available yet. Useful for:

- The contradiction, quoted both ways.
- The column-name mapping being undefined.
- Why the claim is not checkable, in one clause.
- A disclosure that contradicts another claim.

Phase 1 example: `dhyann2815` claims `Missing Values | 0` and separately discloses gap-filling.
Neither is checkable against the other, so the tension goes in `notes` on both.

## What not to do

| Do not | Because |
|---|---|
| Invent a claim the publisher did not make | The audit record must contain only what is stated |
| Paraphrase a quote | The wording is the evidence |
| Repair corrupted text | A repaired quote is a fabrication |
| Record a verdict | Verification is a separate phase and a separate record |
| Force a type that does not fit | Raise a taxonomy change instead |
| Omit an inconvenient claim | A contradiction between two disclosures is a finding |
| Fill a gap with a plausible value | `UNKNOWN` / `UNVERIFIED` are correct results |
| Infer an expectation the publisher did not state | Absence is a finding, not a claim |

## Self-check before saving

1. Does the quote appear verbatim in the documentation at that location?
2. Is it one assertion?
3. Does the type fit, or is it the nearest of a bad fit?
4. Is testability defensible under the bar above?
5. Are all required parameters for this type present?
6. If the claim type had no checker, is testability `cannot-verify` or `ambiguous`?
7. Does `notes` capture anything a reader would otherwise miss?

## After annotation

Verdicts are recorded separately, in `schemas/verdict.schema.json`, and only by a checker.
`CONFIRMED` and `CONTRADICTED` require `checker.implemented == true`, so neither is
constructible until Phase 3 lands. That is intentional: it stops a verdict appearing without
code behind it.

Structural checks run in `tests/test_annotations.py`; schema checks in `tests/test_schema.py`.
