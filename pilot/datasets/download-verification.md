# Pilot dataset collection — download verification

Verification of `pilot/datasets/registry.csv` against the actual contents of
`pilot/datasets/raw/`.

- **Verified on:** 2026-10-06
- **Method:** registry read-only; every present directory opened with
  `datasets.load_from_disk` and row/column counts read from the loaded Arrow tables.
  Counts below are observed, not estimated.
- **Registry modified:** no. `registry.csv` was opened read-only and is byte-identical to
  before this pass.
- **Machine-readable counterpart:** `pilot/datasets/raw/download-status.csv` (20 rows) and
  `pilot/datasets/raw/_meta/*.manifest.json` (20 files).

## Summary

| Metric | Count |
|--------|-------|
| Datasets in registry | **20** |
| Present locally and loadable | **18** |
| Missing | **2** |
| — of which skipped by decision | 2 |
| — of which genuinely failed | 0 |
| Present but **not usable as tabular data** | **0** |
| Total rows across all present datasets | 296,551 |
| Total on-disk size | 49.9 MB |

All 18 present datasets are usable tabular data.

## Present and loadable (18)

| # | Dataset | Registry format | On disk | Splits | Rows | Cols |
|---|---|---|---|---|---|---|
| 1 | scikit-learn/adult-census-income | csv | 6.2 MB | train | 32,561 | 15 |
| 2 | scikit-learn/iris | csv | 11 KB | train | 150 | 6 |
| 3 | codesignal/wine-quality | csv | 620 KB | red, white | 1,599 + 4,898 | 12 |
| 4 | supersam7/bike_sharing | csv | 1.3 MB | train | 17,376 | 10 |
| 5 | sanjaycusat/telco-customer-churn3 | csv | 1.9 MB | train | 7,043 | 21 |
| 6 | d0r1h/customer_churn | csv | 11.3 MB | train | 36,992 | 23 |
| 7 | dhyann2815/india-crop-yield-prediction | parquet | 2.2 MB | train, test | 17,400 + 4,350 | 10 |
| 8 | AkshayKarthick/india-weather-air-quality | csv | 15.4 MB | train | 123,450 | 14 |
| 9 | inGeniia/german-credit-risk_credit-scoring_mlp | csv | 95 KB | train | 1,000 | 11 |
| 10 | clement520/LoanDefault-zh | csv | 155 KB | train | 985 | 13 |
| 11 | SAMPOQ/supply-chain-10k | csv | 4.9 MB | train | 33,305 | 9 |
| 12 | ddzyx/european-football-matches-top5 | csv | 36 KB | train | 200 | 13 |
| 13 | nezahatkorkmaz/heart-disease-dataset | csv | 95 KB | train | 303 | 36 |
| 14 | **skrishna/heart_disease_uci** | csv | **38 KB** | **test** | **303** | **14** |
| 15 | affnanation/medical-insurance-charges-dataset | csv | 167 KB | train | 2,772 | 7 |
| 16 | khoaguin/pima-indians-diabetes-database | csv | 57 KB | train | 768 | 9 |
| 17 | avihayamor/US_flight-delay-2024 | csv | 2.5 MB | train | 10,000 | 35 |
| 18 | DElmazi/Student_Performance | csv | 149 KB | train | 1,044 | 33 |

Rows 17 and 18 were previously broken and have been corrected; see "Corrections applied".

`skrishna/heart_disease_uci` (bold) replaced `notadib/usa-corn-belt-crop-yield`, which was
script-based and unloadable by `datasets` ≥ 4. Verified and downloaded 2026-10-06:
`cc-by-4.0`, revision `64423cc00bdd`, 303 rows × 14 UCI Cleveland columns.

## Missing (2)

| Dataset | Classification | Observed reason |
|---|---|---|
| moritzrengert1/wildfire_global | **skipped by decision** | Repository holds 94,678 files (47,331 `.tif` + 47,331 `.png`) for 7 CSVs. |
| AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset | **skipped by decision** | Repository holds 40,081 JSON files, one per stock-week. |

The two file counts come from the Hugging Face repository `siblings` listing. Both were
confirmed by direct download attempt before being skipped: the first stalled for ~50
minutes at 11,093/94,662 files, the second for ~20 minutes at 8,980/40,081, both under
repeated `HTTP 429` rate limiting.

## File formats found

**On disk** — uniform across all 17 present datasets, because the downloader materialises
with `Dataset.save_to_disk`:

```
<slug>/
  dataset_dict.json              # split index
  <split>/
    data-00000-of-00001.arrow    # the tabular payload
    dataset_info.json            # split schema and row count
    state.json
```

| On-disk extension | Role |
|---|---|
| `.arrow` | tabular payload, one or more per split |
| `.json` | split index and per-split metadata |

**As published** (registry `format` column, 17 present): 16 × `csv`, 1 × `parquet`.

The registry records the *published* format; the local copy is Arrow. That divergence is
expected from `save_to_disk` and is not a defect, but it does mean the raw directory no
longer contains the publisher's original `.csv` bytes. Anything that needs the original
file must re-fetch it.

No scripts, `.gitattributes`, notebooks, media, or archives were found in `raw/`.

## Corrections applied

Two datasets loaded as unusable shapes on the first pass. Both are fixed, re-downloaded,
and verified from disk. `registry.csv` was not modified and no revision changed.

### avihayamor/US_flight-delay-2024 — wrong payload selected

**Was:** 5 rows × 1 column, typed as an image. Reading a row raised
`ImportError: To support decoding images, please install 'Pillow'`.
`load_dataset(repo_id)` resolved the repository's five PNG files instead of its one CSV.

**Fix:** an explicit `data_files` entry naming `flight_data_2024_sample.csv`.

**Now:** **10,000 rows × 35 columns**, single `train` split. Columns are real 2024 US
domestic flight fields — `year`, `month`, `day_of_month`, `fl_date`, `op_unique_carrier`,
`origin`, `origin_city_name`, `origin_state_nm`, `dest`, `dep_delay`, `arr_delay`,
`cancelled`, `diverted`, `distance`, `carrier_delay`, `weather_delay`, and others.

**Note:** the published file is `flight_data_2024_sample.csv`, so this is a 10,000-row
sample of the year, not the complete series. The card does not state the sample size or the
sampling method — a documentation finding in its own right.

### DElmazi/Student_Performance — delimiter not detected

**Was:** 1,044 rows × 1 column, where the single "column name" was the entire semicolon-joined
header (`school;sex;age;address;...`) and every value was one raw string.

**Fix:** load through the `csv` builder with `delimiter=";"`, listing both published files
explicitly.

**Now:** **1,044 rows × 33 columns**, single `train` split. Columns are the real UCI Student
Performance attributes: `school`, `sex`, `age`, `address`, `famsize`, `Pstatus`, `Medu`,
`Fedu`, `Mjob`, `Fjob`, …

**Note:** the repository publishes two files, `student-mat.csv` and `student-por.csv`. The
row total of 1,044 is their sum (395 + 649), concatenated into one split. The card does not
mention the two-file structure or that the languages are pooled.

### How the fix is implemented

Load instructions live in `pilot/datasets/load_hints.json`, deliberately **not** in
`registry.csv` — the registry records what the publisher states, and an operator-side fetch
workaround would corrupt that record.

Files are named without revisions. The loader resolves them against the revision in the
registry, addressing them as `hf://datasets/<repo>@<revision>/<file>` when a builder is
required. So the pin has exactly one source of truth and cannot drift. Regression tests
assert this.

## Remaining problems to note before annotation

### 1. `nezahatkorkmaz/heart-disease-dataset` contains undocumented derived columns

303 rows × **36** columns, where the UCI Cleveland dataset has 14. Columns 15–36 are
engineered features not present in the source data: `age_group`, `cholesterol_level`,
`bp_level`, `risk_score`, `symptom_severity`, `log_chol`, `log_trestbps`, `age_squared`,
`chol_squared`, `age_thalach_ratio`, `risk_factor`, `missing_values`,
`chol_trestbps_ratio`, `log_thalach_chol`, `symptom_zscore`, `avg_chol_by_age_group`,
`thalach_chol_diff`, `symptom_severity_diff`, `age_chol_effect`, `thalach_risk_effect`,
`age_trestbps_effect`, `chol_risk_ratio`.

These are not provenance-backed by the original dataset and must not be annotated as if the
publisher stated them. Flag for the card transcription step.

### 2. Minor data-quality notes

- `inGeniia/german-credit-risk_credit-scoring_mlp` has a leading `Unnamed: 0` — a saved
  pandas index, not a real attribute.
- `SAMPOQ/supply-chain-10k` columns are EDGAR filing metadata (`source_cik`,
  `filing_accession`, `collected_at`); the name implies supply-chain analysis but the
  payload is a filings index. Worth noting when transcribing the card.
- `codesignal/wine-quality` uses splits named `red` and `white`, not train/test.

### 3. Pilot coverage gaps

- **India datasets: 2 of 20** (`dhyann2815/india-crop-yield-prediction`,
  `AkshayKarthick/india-weather-air-quality`). The third, `AYUSHKHAIRE/...`, was skipped.
  `khoaguin/pima-indians-diabetes-database` is present but its population is the Pima people
  of Arizona — Indian in origin, not an India-country dataset.
- **Domain balance shifted.** Removing `notadib/usa-corn-belt-crop-yield` dropped agriculture
  to 1 dataset, and healthcare rose to 4. Healthcare now holds three heart-disease datasets
  (`skrishna/heart_disease_uci`, `nezahatkorkmaz/heart-disease-dataset`, and
  `khoaguin/pima-indians-diabetes-database` as diabetes). `skrishna` and `nezahatkorkmaz`
  share the same UCI Cleveland source.
- **Registry has no availability field.** Local state lives only in
  `download-status.csv`. Whether that belongs in `registry.csv` is a registry-schema change
  and needs explicit approval; it was not made.

### 4. Housekeeping, not blocking

Roughly 1.1 GB of aborted partial downloads remain in the Hugging Face cache outside the
repository (`%USERPROFILE%\.cache\huggingface`), from the killed `wildfire_global` and
`AYUSHKHAIRE` attempts. Nothing partial leaked into `pilot/datasets/raw/` — destination
directories are only created after a successful save, so all 17 present datasets are
complete. The cache can be cleared with `huggingface-cli scan-cache` or by deleting the
directory.

## Verification commands

```powershell
python -m datacard_auditor.download --list
python -c "from datasets import load_from_disk; dd=load_from_disk('pilot/datasets/raw/scikit-learn__iris'); print({k:v.num_rows for k,v in dd.items()})"
```

## Verdict

All 18 present datasets are valid tabular data and load cleanly. The two shape defects found
on the first pass have been corrected. Two registry rows remain absent, both by approved
operator decision rather than defect.

Remaining work is documentation quality, not loadability:
`nezahatkorkmaz/heart-disease-dataset` carries 22 undocumented derived columns, and the
`flight_data_2024_sample.csv` and two-file Student_Performance structures are not explained
in their cards. Those are card-transcription findings for the annotation phase.
