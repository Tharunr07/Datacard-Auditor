# Registry provenance

How each field in `registry.csv` was established, and where.

**Retrieval date for every row: 2026-10-06.** All values below were read from the
Hugging Face public API during that session. Nothing was recalled from memory or copied
from search snippets.

## Endpoints used

| Purpose | Endpoint |
|---|---|
| Repository metadata, revision SHA, license, tags | `GET https://huggingface.co/api/datasets/{id}` |
| File inventory (to confirm tabular formats exist) | `GET https://huggingface.co/api/datasets/{id}/tree/main` |
| Candidate discovery (sorted by downloads) | `GET https://huggingface.co/api/datasets?search={q}&sort=downloads&direction=-1` |

Per-dataset provenance URL:

`https://huggingface.co/api/datasets/{dataset_name}`

Replace `{dataset_name}` with any `dataset_name` value in `registry.csv`.

## Field-by-field source

| Field | Established from |
|---|---|
| `dataset_name` | The `id` field of the API response. |
| `platform` | Fixed at `huggingface` — every selected dataset was resolved through the HF API. |
| `dataset_url`, `documentation_url` | Constructed from the verified `id`. Both are the same page because on Hugging Face the card (`README.md`) lives in the same git repository as the data. |
| `domain` | **Auditor-assigned**, not published by the source. Chosen from the dataset's documented subject matter to spread the pilot across domains. This is the one interpretive column in the registry. |
| `format` | The `format:` tags and the file extension inventory from `/tree/main`. Only tabular payloads are recorded. |
| `license` | `cardData.license` from the API response, cross-checked against the `license:` tag. |
| `dataset_revision` | The `sha` field — the repository commit SHA. Immutable. |
| `documentation_revision` | Same `sha`. On Hugging Face the data card is committed in the same repository, so it has no independent revision. Recorded as a separate column to keep the distinction visible for platforms where they differ. |
| `download_date` | Date the metadata above was retrieved. |
| `notes` | Auditor observations about the repository contents. |

## Why no sentinel values appear

`registry.csv` contains no `UNKNOWN`, `UNVERIFIED`, `UNVERSIONED`, `UNDATED`, or `N/A`.
Every field for all 20 rows was established from the API. Sentinels are reserved for
fields the source genuinely does not establish; forcing one in to look cautious would be
as inaccurate as guessing.

Row-level uncertainty that *is* real is recorded in `notes` instead — for example, several
cards publish no feature schema, which is a documentation finding rather than a missing
registry field.

## Selection criteria actually applied

A candidate had to satisfy all of:

1. Public and ungated — the API reported `gated` falsy and `private` falsy. Candidates
   returning HTTP 401 were discarded.
2. Permissive, unrestricted licence — `cc0-1.0`, `cc-by-4.0`, `MIT`, or `Apache-2.0`.
3. Tabular payload present — the file inventory contained at least one of
   `csv`, `tsv`, `parquet`, `xlsx`, `xls`.
4. A data card present — the repository contained a `.md` file.
5. A workable size — `size_categories` of `100K<n<1M` or smaller. This excludes candidates
   in the `10M<n<100M` and `100M<n<1B` bands, which are impractical for a pilot download.

### Excluded, and why

| Excluded | Reason |
|---|---|
| `mstz/heart-disease`, `mstz/diabetes`, `mstz/bank-marketing`, `mstz/credit-card`, `juierror/credit-card-default` | HTTP 401 — gated or requires authentication. |
| `it4lia/soil_moisture_dataset` | `cc-by-nc-nd-4.0` — non-commercial and no-derivatives. Not unrestricted. |
| `crawlfeeds/Booking-Hotel-Reviews-Dataset` | `cc-by-nc-4.0` — non-commercial. |
| `stephmnt/assets-credit-scoring-mlops` | `wtfpl`. |
| `mnemoraorg/wine-quality-6k4` | `ecl-2.0` — educational, restrictive. |
| `mstz/adult`, `mstz/iris`, `mstz/titanic`, `mstz/student_performance` | License published as bare `cc`, which is not a resolvable SPDX identifier and does not establish whether commercial or derivative use is permitted. |
| `Abcdef24/Indian-agriculture-data` | Repository contains no data files. |
| `tor24/india-electricity-consumption-mini-001`, `tor24/india-daily-traffic-count-mini-001` | No data files despite the licence being declared. |
| `notadib/usa-corn-belt-crop-yield` | **Removed from the registry 2026-10-06.** Script-based; `datasets` ≥ 4 refuses to execute loading scripts (`RuntimeError: Dataset scripts are no longer supported`). Unfixable without a different access route. Replaced by `skrishna/heart_disease_uci` after operator approval. |
| `buio/heart-disease` | Proposed as the replacement but **rejected**: declares no license in `cardData`, in tags, in its `README.md`, or in any `LICENSE` file. Would have forced `license=UNKNOWN`, breaking the registry's all-permissive-license property. Verified, then dropped. |
| `onef1shy/Crop-Yield-Prediction-MODIS` | Thousands of `.npy` files and no tabular payload. |
| `sanadf234/Heart-Disease-Prediction-dataset` | Licensed and loads, but 54,897 heart-disease rows is implausible for real clinical data and the card does not declare synthesis. Not selected. |
| `yadavsaurabh/indian-railways-runs` | `100M<n<1B`, and licensed GPL-3.0. |
| `tejhq/indian-markets` | `10M<n<100M` — exceeds the pilot size budget. |
| `ixrbhii/india-imd-rainfall-daily` | License published as `other`; format tag `imagefolder`. Not established as unrestricted. |
| `electricsheepafrica/*-synth-*` | Synthetic data, excluded from a pilot about real published cards. |
| `lotusbdr-9/adult-census-income`, `Snap997/Adult-census-income` | Duplicates of `scikit-learn/adult-census-income`. |
| `v8shanth/india-crop-yield-prediction` | Near-identical to the selected `dhyann2815/india-crop-yield-prediction`. |

## Registry change log

| Date | Change | Reason |
|---|---|---|
| 2026-10-06 | `notadib/usa-corn-belt-crop-yield` → `skrishna/heart_disease_uci` | Original row was script-based and unloadable. Replacement verified before edit: `cc-by-4.0`, 3 files, no loading script, loads to 303 rows × 14 columns, revision `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd`. Approved by operator. |

## Known gaps

- **Kaggle: 0 of an intended share.** Kaggle is unreachable from this environment — the
  public pages return a reCAPTCHA interstitial, and the REST API requires credentials that
  are not present. No Kaggle row was added, because an unverifiable URL would be a
  fabricated field. Recorded as an open blocker.
- **Indian datasets: 3 of 20**, plus `khoaguin/pima-indians-diabetes-database`, whose
  population is the Pima people of Arizona — Indian in origin, not an India-country
  dataset. Discovery was rate-limited partway through, which limited the India search.
- **Documentation depth is uneven.** Only `codesignal/wine-quality` publishes a feature
  schema in its card. The rest publish no `dataset_info.features`. This is recorded per row
  in `notes` and is expected to be the pilot's first findings.
- **Domain balance is skewed.** Healthcare holds 4 of 20 rows, three of them heart-disease
  datasets derived from the same UCI Cleveland source. Agriculture holds 1.
