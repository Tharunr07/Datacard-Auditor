# Claim taxonomy v1

Formal claim types and verdicts for DataCard Auditor. Derived from the 125 claims annotated in
Phase 1 (`pilot/annotations/claims.csv`) and the eight taxonomy gaps that pass exposed.

Enforced by `src/datacard_auditor/schema/`, specified in `schemas/claim.schema.json` and
`schemas/verdict.schema.json`, and validated by `tests/test_schema.py`.

## Design rules

1. **A claim is atomic.** One assertion, one quote, one location. Compound statements are split.
2. **A claim records what the publisher says, not whether it is true.** Verdicts are separate
   records.
3. **Testability is an annotation-time judgement**, distinct from a verdict. It says whether a
   checker *could* adjudicate, not what the outcome would be.
4. **Silence is recorded.** Absence of documentation is a finding, not an empty claim list.
5. **Categories are earned.** A new type requires a Phase 1 observation that existing types
   cannot express.

## Preserved MVP types (7)

All seven remain valid and unchanged in meaning.

| Type | Parameters | Applicable checker |
|---|---|---|
| `row count` | `count_unit` (required) | `row_count_check` |
| `column presence/types` | none required | `column_schema_check` |
| `missing values` | none required | `missing_values_check` |
| `date range` | `approximation` | `date_range_check` |
| `class/group balance` | none required | `class_balance_check` |
| `duplicates` | `duplicate_expectation` (required) | `duplicates_check` |
| `value range` | `approximation` | `value_range_check` |

## New types in v1 (5)

Each closes a gap Phase 1 actually hit. Counts are claims in the pilot register.

### `synthetic or generated data` — 0 claims, 2 pilot observations

Whether published values are generated, extrapolated, imputed, or resampled rather than
observed.

- **Parameters:** none required.
- **Applicable checker:** none deterministic. A checker can detect *trends* consistent with
  synthesis but cannot establish provenance.
- **Testability rule:** never `testable`. Must be `ambiguous` or `cannot-verify`. Enforced.
- **Ambiguity rule:** a disclosed generation method is unambiguous *as a disclosure*; whether
  the disclosed method matches what was produced is not checkable.
- **Cannot-verify rule:** applies unless independent provenance exists.
- **Pilot basis:** `dhyann2815` discloses linear-trend extrapolation for 2021–2026 and
  gap-filling for 20 states, while simultaneously claiming `Missing Values | 0`. Those two
  disclosures are in tension and a row-count or missing-values checker cannot see it.

### `provenance or attribution` — 19 claims

Where the data came from, what it mirrors, who must be credited, and how it was obtained.
Absorbs Phase 1's 19 `non-mvp` claims, which were mostly provenance pointers.

- **Parameters:** none required.
- **Applicable checker:** `provenance_check` (Phase 3). Checks attribution presence and
  resolvability, not truth.
- **Testability rule:** `testable` when the claim asserts something structural and checkable —
  a licence string, an attribution block, a stated source URL. `cannot-verify` when it asserts
  real-world provenance.
- **Ambiguity rule:** a mirror claim (`SAMPOQ`: "a mirror, refreshed weekly") is testable as a
  description of the repository, ambiguous as a claim about the underlying filings.
- **Cannot-verify rule:** model or reanalysis data presented as observation (`AkshayKarthick`:
  "model and reanalysis data, not station measurements") is a valid, checkable disclosure.
- **Also carries extraction method.** `SAMPOQ` states relationships are "read out of filing text
  by a language model". A separate *extraction method* type was considered and rejected as
  unsupported scope; provenance covers it.

### `documentation presence` — 5 pilot observations

Whether the publisher supplied documentation at all, or supplied an unmodified template.

- **Parameters:** none required.
- **Applicable checker:** `documentation_presence_check`. Counts card bytes, sections, and
  unresolved template markers.
- **Testability rule:** `testable`. Absence is directly observable.
- **Ambiguity rule:** a card that exists but carries only frontmatter is `present` with no
  substantive content — both are recordable.
- **Cannot-verify rule:** n/a.
- **Pilot basis:** five cards are 28–129 bytes. `skrishna/heart_disease_uci` has a full
  attribute legend but 14 sections reading `[More Information Needed]`.

### `documentation integrity` — 1 pilot observation

Whether the documentation is legible and correctly encoded.

- **Parameters:** none required.
- **Applicable checker:** `documentation_integrity_check`. Attempts UTF-8 decode, scans for
  replacement characters and CJK mojibake ranges.
- **Testability rule:** `testable`. Corruption is measurable.
- **Ambiguity rule:** partial corruption makes affected claims `ambiguous` rather than
  `cannot-verify` when column names survive.
- **Cannot-verify rule:** if no readable fragment remains, the claim is `cannot-verify` — there
  is nothing to quote.
- **Pilot basis:** `ddzyx` is UTF-8 decoded as CP936; column names survive, all prose is
  destroyed. Four further cards (`inGeniia`, `AYUSHKHAIRE`, `nezahatkorkmaz`,
  `AkshayKarthick`) carry the same corruption inside headings and units, which makes their
  numeric ranges **unreliable as values**.

### `derived value formula` — 3 pilot observations

A claim that a column is a deterministic function of other columns.

- **Parameters:** none required. `expected_value` must contain an operator — enforced.
- **Applicable checker:** `derived_formula_check`. Recomputes per row and compares.
- **Testability rule:** `testable` when the formula is fully specified and inputs present.
- **Ambiguity rule:** an unspecified transform ("feature engineering") is `ambiguous`; a written
  formula is exact.
- **Cannot-verify rule:** applies when an input column is absent.
- **Pilot basis:** `nezahatkorkmaz` publishes
  `risk_score = age * chol / 1000 + trestbps / 100`. These are the **best-defined claims in the
  pilot** and were previously mis-filed as `value range`, which hid that the check is exact
  rather than a bound.

## Parameter definitions

### `count_unit` — required for `row count`

`rows` · `files` · `records` · `documents` · `examples`

Phase 1 found `AYUSHKHAIRE` stating "5752" for **JSON files, not rows**. Without a unit,
`row_count_check` has no defined target for a per-company document collection.

### `approximation` — for `date range` and `value range`

`exact` · `approximate`

An interval that **is** the claim is exact: `Year range 2000 - 2026` and `ca is 0-3` are both
stated precisely. A hedge, or an interval standing in for a single implied scalar, is
approximate: `~300 patients`, `123-125 rows for training`.

Consistency rule: `approximation: exact` is rejected when `expected_value` contains `~`.

### `duplicate_expectation` — required for `duplicates`

`none` · `present by design` · `count`

Phase 1 found `SAMPOQ` stating "The same pair can appear twice, from both sides". A
duplicates checker that flags any duplicate row would produce a **false positive**. A
duplicates claim therefore needs an expected *count* or an explicit "by design" marker, not a
boolean.

### `referenced_column`

The column or columns a claim concerns. Free text, because Phase 1 needed compound targets
(`Year; State; Crop`) and dataset-wide claims with none.

## Claim testability rules

| Testability | Meaning | Bar |
|---|---|---|
| `testable` | A checker could adjudicate | Concrete expectation, named target, artifact available |
| `ambiguous` | Checkable in principle, imprecise as stated | Approximate value, interval for a scalar, self-contradictory, mapping undefined |
| `cannot-verify` | No checker has a target | Provenance, model geometry, imagery, absent documentation, unavailable artifact |

The `testable` / `ambiguous` boundary: an expectation is `ambiguous` if two reasonable
interpretations would produce different observations. `~300 patients` is ambiguous;
`10,000 rows` is not. `Removed cancelled flights (cancelled == 0)` is ambiguous because the
stated filter contradicts its own rationale.

## Verdict schema

Exactly four outcomes. No fifth value exists in the enum or the JSON Schema.

| Verdict | Requires | Meaning |
|---|---|---|
| `CONFIRMED` | checker implemented, `observed_value` present, ≥1 evidence record | A checker executed and the observation matches the claim |
| `CONTRADICTED` | checker implemented, `observed_value` present, ≥1 evidence record | A checker executed and the observation conflicts with the claim |
| `AMBIGUOUS` | `reason` | Evidence does not settle it, or the claim is imprecise |
| `CANNOT_VERIFY` | `reason` ≥10 chars | No checker could adjudicate |

Rules encoded in both the dataclass and the JSON Schema:

- `CONFIRMED` and `CONTRADICTED` **require** `checker.implemented == true`. Phase 2 implements
  no checkers, so neither verdict is currently constructible. This is deliberate: it prevents
  a verdict appearing without code behind it.
- `CONFIRMED` and `CONTRADICTED` require a non-empty `observed_value` and at least one
  `evidence` record.
- `AMBIGUOUS` may be reached by reading documentation alone, so an unimplemented checker is
  permitted.
- `CANNOT_VERIFY` is a **result, not a failure**. 25 of the 125 pilot claims fall here.
  It requires a reason naming the obstacle.
- Every verdict pins `dataset_revision` to a 40-character SHA, so a verdict cannot be
  silently applied to data the pilot never audited.

## Migration from the Phase 1 register

`pilot/annotations/claims.csv` is an immutable audit record and is **not** rewritten. Legacy
`claim_type` values map on read via `LEGACY_TYPE_MAP`:

| Phase 1 value | v1 type |
|---|---|
| the 7 MVP strings | unchanged |
| `non-mvp (outside MVP taxonomy)` | `provenance or attribution` |

Parameters absent from the legacy rows are derived from text the annotator already recorded and
flagged `parameters_inferred: true`. This is a migration aid, not a general rule — new
annotations must state parameters explicitly. `tests/test_schema.py` asserts all 125 migrate
with none dropped.

## Residual gaps — deliberately not closed

Recorded rather than invented. Each is real but outside the eight gaps Phase 2 was scoped to.

| Gap | Pilot example | Why not added |
|---|---|---|
| Extraction method as a first-class type | `SAMPOQ`: LLM-based extraction | Covered by `provenance or attribution` |
| Data quality / value formatting | `AYUSHKHAIRE`: `"11,257"` with commas and `₹` | Covered by `value range` with reduced strictness |
| Intended use | multiple | No checkable target; out of MVP scope |
| Class-balance expectations | `AkshayKarthick`: per-city mean AQI | Needs an aggregation spec that Phase 3 must define first |
| Documentation absence as a *finding* vs claim | 5 blank cards | `documentation presence` covers it as a claim; severity belongs to findings |

## Versioning

`TAXONOMY_VERSION = "1.0"`, recorded on every claim and every verdict. A change to any
parameter, testability rule, or verdict precondition requires a new version and a migration
note here. Phase 1 claims remain valid under v1 and are not re-annotated.
