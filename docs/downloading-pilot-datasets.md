# Downloading the pilot datasets

Fetches the Hugging Face datasets listed in `pilot/datasets/registry.csv` into
`pilot/datasets/raw/`, one directory per dataset, pinned to the exact revision recorded in
the registry.

This step only downloads. It does not parse data, extract claims, or run checks.

## 1. Install the Hugging Face dependency

The downloader uses the [`datasets`](https://huggingface.co/docs/datasets) library. It is an
optional extra, so it is not installed with the base package — the test suite and
`--list` work without it.

Using the project virtualenv from the repository root:

```powershell
uv pip install -e ".[hf]"
```

Or, with plain pip inside an activated venv:

```powershell
python -m pip install -e ".[hf]"
```

This pulls in `datasets` along with `huggingface_hub` and `pyarrow`.

All 20 registry rows are public and ungated, so **no Hugging Face token is required**. If
you later add a gated dataset, authenticate first:

```powershell
huggingface-cli login
```

## 2. Inspect the plan before downloading

```powershell
python -m datacard_auditor.download --list
```

Prints each dataset, its destination directory, and the revision it will pin to, without
creating anything.

## 3. Download

```powershell
python -m datacard_auditor.download
```

From anywhere inside the repository — the CLI walks up to the directory containing
`pyproject.toml` to resolve default paths.

### Useful flags

| Flag | Effect |
|---|---|
| `--list` | Show the resolved plan and exit. No network, no directories. |
| `--only DATASET_NAME` | Restrict the run to one dataset. Repeatable. |
| `--force` | Replace existing downloads. Without it, existing data is never touched. |
| `--registry PATH` | Read a different registry CSV. |
| `--raw-root PATH` | Write to a different output directory. |

Single dataset:

```powershell
python -m datacard_auditor.download --only scikit-learn/iris
```

**Exit codes:** `0` all datasets succeeded or were safely skipped, `1` one or more
downloads failed, `2` the registry could not be read or `--only` named an unknown dataset.

## 4. Where datasets are stored

```
pilot/datasets/raw/
  scikit-learn__adult-census-income/     dataset data (Arrow/JSON + state files)
  scikit-learn__iris/
  ...
  _meta/
    scikit-learn__iris.manifest.json     per-dataset result
  download-status.csv                    run summary, one row per dataset
```

The Hugging Face id `owner/name` becomes the directory `owner__name` — the `/` is replaced
with `__` so each dataset maps to exactly one flat directory.

`pilot/datasets/raw/` is in `.gitignore`. Downloaded data is not committed; it is
regenerated from the registry.

## 5. How failures are reported

A dataset that cannot be downloaded does **not** stop the run. The error is captured and the
remaining datasets continue.

Three places record the outcome:

1. **Console** — one line per dataset, with the exception type and message on failure:

   ```
   failed                        owner/broken  [ConnectionError: read timed out]
   downloaded                    owner/fine
   ```

2. **`download-status.csv`** — one row per dataset with `status`, `revision`,
   `revision_source`, `destination`, `error_type`, `error`.

3. **`_meta/<slug>.manifest.json`** — the same fields for that dataset, plus `recorded_at`.

Statuses:

| Status | Meaning |
|---|---|
| `downloaded` | Fetched and saved. |
| `skipped_existing` | Destination already exists. Not overwritten. |
| `skipped_unsupported_platform` | `platform` is not `huggingface`. Never attempted. |
| `failed` | The loader raised. `error_type` and `error` hold the cause. |

## 6. How dataset revisions are handled

The registry records a 40-character commit SHA in `dataset_revision`. When present, it is
passed straight to `datasets.load_dataset(repo_id, revision=<sha>)`, so the download is
pinned to that immutable commit rather than whatever `main` happens to point at today.
Re-running the downloader months later therefore retrieves the same bytes the pilot audited.

Every result records which revision was used and where it came from:

| `revision_source` | Meaning |
|---|---|
| `registry` | The SHA in the registry was used. |
| `default_branch` | The registry did not establish a revision, so the platform default was used. |

The fallback only triggers when `dataset_revision` is blank or one of the registry
sentinels (`UNKNOWN`, `UNVERIFIED`, `UNVERSIONED`, `UNDATED`, `N/A`). It is recorded
explicitly rather than passed over silently — an unpinned download is not the same evidence
as a pinned one. All 20 current rows carry a full SHA, so all use `registry`.

`documentation_revision` is **not** downloaded. On Hugging Face the data card is committed
in the same repository as the data, so for every registry row it equals `dataset_revision`
and the card is already fetched along with the dataset.

## 7. Re-running safely

The downloader is idempotent. Running it twice does not re-download and does not damage
anything already present:

- Destination exists → `skipped_existing`, loader is never invoked.
- Registry is read-only. It is never written, amended, or "corrected" by a download.
- `--force` is the only way to replace data, and it is never implicit.

To re-download everything from scratch:

```powershell
python -m datacard_auditor.download --force
```

## Tests

```powershell
python -m pytest tests/test_download.py
```

No test performs a real download. The loader is injected as a dependency, so the network is
never touched and the `datasets` package is never imported during the test run.
