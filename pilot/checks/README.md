# Phase 3 integration run — checker validation

Execution of the Phase 3 deterministic checkers against the 18 downloaded pilot datasets,
driven by the 125 migrated claims. **Second run**, after fixing the defects the first run
exposed.

## Constraints observed

| Constraint | How it was honoured |
|---|---|
| No LLM extraction | None involved; checkers are pure functions |
| No `VerdictStatus` generated | Output vocabulary is `Outcome` only |
| `claims.csv` unmodified | Read-only; `git diff` empty |
| `registry.csv` unmodified | Read-only; `git diff` empty |
| No final findings | `pilot/findings/` still holds only `finding.template.md` |
| `config` / `split` never inferred | Declared values are honoured; undeclared values leave the check inconclusive |

## Outcome counts

| Outcome | First run | This run | Change |
|---|---|---|---|
| supported | 30 | **36** | +6 |
| contradicted | 30 | **20** | −10 |
| inconclusive | 19 | **23** | +4 |
| not-applicable | 12 | **12** | — |
| no_checker | 19 | 19 | — |
| dataset_not_downloaded | 15 | 15 | — |
| **checker_error** | 0 | **0** | — |

## Fixes applied since the first run

### 1. Numeric sets now match numerically

`compare_set` compares numerically when the expectation is numeric, so a stated `{0, 1}`
matches stored `0.0`/`1.0`. Previously string comparison produced a false contradiction
where the data satisfied the claim.

CLM-0036 … CLM-0040 (`skrishna/heart_disease_uci`) moved from **contradicted → supported**.

### 2. Missing values are no longer categories

`is_missing` recognises null and NaN. `value_range` and `class_balance` exclude them from
distinct-value sets, and record `excluded_missing` in the evidence. `missing_values` still
counts them, because an absence is exactly what it measures.

CLM-0113 (`cholesterol_level`, 3 documented values plus a `nan`) moved from
**contradicted → supported**.

### 3. `config` and `split` added to the claim schema

Both optional, both never inferred. A claim that names a split is checked against that split
only; a claim that names an unavailable config is refused by `table_for` before any data is
read. Backward compatible: all 125 existing claims carry neither field and still load.

`row_count` gained an ambiguity rule that fixes the per-split defects without amending the
register: when a stated count matches exactly one split and not the total, the claim is
inconclusive rather than contradicted, and it says so.

CLM-0010, CLM-0011, CLM-0046, CLM-0047 moved from **contradicted → inconclusive**:

```
stated 1599 matches split(s) ['red'] but not the total 6497; the claim does not say which split it means
```

## The 20 remaining contradictions

Only **7** are genuine documentation-versus-data discrepancies.

### Genuine discrepancies (7)

| Claim | Dataset | Stated | Observed |
|---|---|---|---|
| CLM-0023 | avihayamor/US_flight-delay-2024 | 100,000 rows | 10,000 rows |
| CLM-0025 | avihayamor/US_flight-delay-2024 | 0 missing `arr_delay` | 164 missing |
| CLM-0088 | SAMPOQ/supply-chain-10k | 16,106 rows | 33,305 rows |
| CLM-0089 | SAMPOQ/supply-chain-10k | 2,643 filers | 2,832 distinct `source_cik` |
| CLM-0097 | SAMPOQ/supply-chain-10k | 11,573 distinct `related_name` | 12,989 |
| CLM-0122 | khoaguin/pima-indians-diabetes-database | 10-row mock splits | one 768-row split |
| CLM-0114 | nezahatkorkmaz/heart-disease-dataset | `age_group` has 4 values | 5, incl. undocumented `70s` |

### Annotation defects in the Phase 1 register (10)

`referenced_column` holds a *count* rather than column names — `14 columns`,
`9 columns with declared types`, `35 named columns`, `12 features`, `13 columns`,
`10 columns`. The checker correctly reports the named columns absent.

CLM-0065, CLM-0066, CLM-0067, CLM-0091, CLM-0024, CLM-0012, CLM-0100, CLM-0082, CLM-0105,
CLM-0106.

Not fixable here: `claims.csv` is out of scope for this run.

### Config limitation (3)

`AkshayKarthick/india-weather-air-quality` publishes three configs (`weather`, `air_quality`,
`cities`). The local materialisation contains only the default config, and the Phase 1 claims
declare no `config`, so the checker has no basis for knowing they refer to another config:

- CLM-0059 — 76,100 air-quality rows, checked against weather's 123,450
- CLM-0060 — 50 city rows, checked against weather's 123,450
- CLM-0063 — air-quality coverage window, checked against weather's `date` column

The schema now supports `config` and `table_for` now refuses an unavailable one. What remains
is that **these three claims predate the field** and cannot be amended in this run. Adding
`config` to them at re-annotation time converts all three to a correct refusal.

CLM-0063 remains the sharpest residual risk: a coverage window checked against a `date` column
in a different config is the collection-period confusion, arriving because the schema had no
way to express where a claim lives. It now has a way; the register does not yet use it.

## Remaining harness limitations

1. **Per-split counts stay inconclusive (4 claims).** Correct behaviour, but not a resolution.
   The cards are right; the register needs `split` populated to be checked rather than flagged.
2. **Config-scoped claims stay contradicted (3 claims).** Same cause: the register predates
   `config`.
3. **Aggregate class-balance claims have no checker.** Phase 1 recorded per-city mean AQI
   claims; the taxonomy noted an aggregation spec was still needed. None is implemented, so
   those claims remain inconclusive by design.

## Genuine data issues confirmed by this run

1. **`skrishna/heart_disease_uci` documents integer codes, stores `float64`.** Now correctly
   read as satisfying the claim, but the dtype-versus-meaning mismatch is real and worth
   reporting to the publisher.
2. **`nezahatkorkmaz/heart-disease-dataset` `age_group` omits `70s`** and both it and
   `cholesterol_level` carry `nan` with no stated missingness policy.
3. **`avihayamor/US_flight-delay-2024` claims 10× the rows it ships** and claims zero missing
   `arr_delay` when 164 are missing.
4. **`SAMPOQ/supply-chain-10k` is roughly double its stated size**, and both its distinct
   counts are low. Consistent with its self-described weekly-refreshed mirror.
5. **`khoaguin/pima-indians-diabetes-database` publishes one 768-row split** where the card
   describes four named splits.

## Not done

No verdicts, no findings, no registry or claim edits, no LLM. Every record is an observation
with structured evidence, and the contradicted bucket is reported above with its contamination
separated out.
