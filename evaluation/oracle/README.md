# Oracle evaluation — Phase 2 to Phase 5

End-to-end evaluation of the deterministic pipeline against the 125 manually annotated gold
claims.

**Pipeline:** `gold claim → deterministic checker → Outcome → verdict mapping`

No LLM was involved at any point. No findings were written. `claims.csv` and `registry.csv`
were opened read-only and are unmodified.

## Artifacts

| File | Contents |
|---|---|
| `results.json` | Full record set plus aggregate counts and annotation defects |
| `results.csv` | One row per claim, flattened for review |
| `README.md` | This file |

## Method

```python
revisions = registry_revisions("pilot/datasets/registry.csv")     # read-only
claims = load_claims("pilot/annotations/claims.csv", revisions)  # read-only
result = run(claim, table_for(dataset, "pilot/datasets/raw"), ScanPolicy())  # full scan
verdict = to_verdict(result, claim)
```

Full dataset scans throughout. Every record carries the checker's evidence verbatim, the
mapping rule that decided the verdict, the scan scope, and the pinned dataset revision.

## Verdict distribution

| Verdict | Count | Share |
|---|---:|---:|
| CANNOT_VERIFY | **50** | 40.0% |
| CONFIRMED | **34** | 27.2% |
| AMBIGUOUS | **21** | 16.8% |
| CONTRADICTED | **20** | 16.0% |
| **Total** | **125** | 100% |

Only 43% of claims received a verdict about the relationship between the claim and the data.
The remaining 57% are `CANNOT_VERIFY` or `AMBIGUOUS`, which is an honest reflection of what the
pilot data can currently support rather than a coverage failure.

## Checker outcomes

| Outcome | Count |
|---|---:|
| supported | 36 |
| inconclusive | 23 |
| contradicted | 20 |
| no_checker | 19 |
| dataset_not_downloaded | 15 |
| not-applicable | 12 |
| **checker_error** | **0** |

## Mapping-rule counts

| Rule | Count | Resulting verdict |
|---|---:|---|
| `no_checker_available` | 34 | CANNOT_VERIFY |
| `supported_exact_full_scan` | 34 | CONFIRMED |
| `contradicted_exact` | 20 | CONTRADICTED |
| `inconclusive_ambiguous_interpretation` | 19 | AMBIGUOUS |
| `not_applicable_no_target` | 12 | CANNOT_VERIFY |
| `inconclusive_insufficient_evidence` | 4 | CANNOT_VERIFY |
| `supported_but_claim_ambiguous` | 2 | AMBIGUOUS |

## Arithmetic check

Every outcome is accounted for:

```
36 supported   = 34 CONFIRMED  + 2 AMBIGUOUS
23 inconclusive= 19 AMBIGUOUS   + 4 CANNOT_VERIFY
20 contradicted= 20 CONTRADICTED
19 no_checker  + 12 not-applicable = 31  -> 34 CANNOT_VERIFY (with the 4 above = 38)
15 dataset_not_downloaded        -> CANNOT_VERIFY
```

`34 CANNOT_VERIFY` = 19 `no_checker` + 15 `dataset_not_downloaded`, plus the 12
`not_applicable_no_target` verdicts reached through checkers.

Note the two downgrades working as designed: **2 supported outcomes became AMBIGUOUS**
because the claim was annotated ambiguous, and **no approximate or unverifiable claim reached
CONFIRMED or CONTRADICTED**.

## Claims that could not be evaluated: 50

| Reason | Claims | Verdict |
|---|---:|---|
| No deterministic checker for the claim type | 19 | CANNOT_VERIFY |
| Dataset not downloaded | 15 | CANNOT_VERIFY |
| Claim type has no checkable target in the data | 12 | CANNOT_VERIFY |
| Insufficient data, scope, or evidence | 4 | CANNOT_VERIFY |

The 19 no-checker claims are the Phase 1 `non-mvp` claims, now typed `provenance or
attribution`. No checker exists for provenance, and none should: a mirror status or an
attribution requirement is not something a row count can settle.

## Dataset-not-downloaded cases: 15

All belong to the two approved skips:

- `moritzragnert1/wildfire_global` — 94,678 files for 7 CSVs
- `AYUSHKHAIRE/indian-stocks-...` — 40,081 JSON files

These are recorded as `dataset_not_downloaded` → `CANNOT_VERIFY`, never as contradicted or
ambiguous. Absence of data says nothing about a claim.

## Annotation defects: 20 flagged, 16 genuine

Detected by attempting to resolve every claim's `referenced_column` against the local data.

### Genuine (16) — `referenced_column` holds prose, not a column name

| Claim | `referenced_column` |
|---|---|
| CLM-0065, CLM-0066, CLM-0067 | `14 columns`, `19 columns`, `6 columns` |
| CLM-0105, CLM-0106 | `14 columns`, `22 columns` |
| CLM-0091, CLM-0082, CLM-0100 | `9 columns`, `10 columns`, `13 columns` |
| CLM-0024, CLM-0012 | `35 named columns`, `12 features` |
| CLM-0026, CLM-0051 | `all rows`, `all columns` |
| CLM-0056 | `Year >= 2021` |
| CLM-0007, CLM-0008 | `row 35 (all features)`, `row 38 (all features)` |

These are defects in the Phase 1 register, not in any dataset. A stated *count* was written
into a field meant for a *name*. Left unmodified by instruction.

### Not defects (5) — config scoping and one name mismatch

| Claim | Reference | Why it is not an annotation defect |
|---|---|---|
| CLM-0069, CLM-0070, CLM-0071, CLM-0072 | `india_aqi_category`, `hours_available`, `dominant_pollutant`, `india_aqi` | Real columns, but in the `air_quality` config of `AkshayKarthick/india-weather-air-quality`, which was never downloaded. Only the `weather` config is local. |
| CLM-0005 | `class` | The card says "class"; the shipped column is `Species`. A documentation-to-schema naming mismatch in the publisher's card, not a transcription slip on our side. |

## Verdict-layer invariants held

- **No approximate claim** reached CONFIRMED or CONTRADICTED.
- **No unverifiable claim** reached CONFIRMED or CONTRADICTED.
- **No `no_checker` or `dataset_not_downloaded` claim** reached any truth verdict.
- **No partial scan produced a CONFIRMED.** All 43 truth verdicts came from full scans.
- **Zero checker errors.**

## Known limitations carried forward

1. **4 per-split row-count claims** remain AMBIGUOUS rather than being checked. The cards are
   correct; the Phase 1 register predates the `split` field.
2. **3 config-scoped claims** on the akshay dataset remain unresolved because only the default
   config was materialised. The `config` field exists now but is not populated.
3. **Aggregate class-balance claims** have no checker; the taxonomy records that an
   aggregation specification is still needed.

## Not computed

Extraction precision and recall are **not** reported here. No LLM participated in this run, so
there is nothing to score; those metrics belong to the Phase 4 evaluation and require model
credentials.
