# Dataset registry — field definitions

Companion to `registry.csv`. `dataset_name` is the primary key; `pilot/annotations/`
and `pilot/findings/` reference datasets by that value plus `platform`.

**The registry is currently populated with 20 rows.** Rows were added only after each field
had been read off the cited source. See "Provenance rules" before adding more.

## Columns

| # | Column | Req | Format | What to record |
|---|--------|-----|--------|-----------------|
| 1 | `dataset_name` | yes | Free text, as published | Name exactly as the platform displays it. |
| 2 | `platform` | yes | `huggingface` \| `kaggle` | Where the dataset is hosted. |
| 3 | `dataset_url` | yes | Absolute `https://` URL | Canonical dataset page. |
| 4 | `documentation_url` | yes | Absolute `https://` URL | The card/dataset sheet/schema doc. May equal `dataset_url` only if that page *is* the documentation. |
| 5 | `domain` | yes | Lowercase slug, e.g. `healthcare`, `finance`, `agriculture` | Subject domain. Pilot aims for spread across domains; keep a few India-specific datasets if discoverable. |
| 6 | `format` | yes | `csv`, `tsv`, `parquet`, `json`, `jsonl`, `xlsx`, or `;`-separated list for multi-file | Distribution format(s) as published. |
| 7 | `license` | yes | SPDX id where possible, e.g. `CC-BY-4.0`, `MIT`, `ODC-By-1.0`; else verbatim label | License **of the data**, not of the code. |
| 8 | `dataset_revision` | yes | HF: 40-char commit SHA. Kaggle: version number or `UNVERSIONED` | Immutable pin to the exact data version audited. |
| 9 | `documentation_revision` | yes | Commit SHA, doc version, or `last-updated` date; else `UNDATED` | Pin to the exact documentation version read. |
| 10 | `download_date` | yes | `YYYY-MM-DD` (ISO 8601) | Date the artifact was retrieved for audit. |
| 11 | `notes` | no | Free text | Anomalies, ambiguity, access limits. Must not duplicate another column. |

## Provenance rules

These exist to make the "do not invent information" rule enforceable rather than aspirational.

1. **Transcribe, don't infer.** Every value comes from the URL recorded in column 3 or 4.
   Do not carry a value over from a similar dataset, from memory, or from a search snippet.
2. **Unverifiable is a valid result.** Use the sentinel below rather than a plausible guess.
   A blank or guessed cell is worse than `UNVERIFIED`, because a guess is indistinguishable
   from a verified reading later.
3. **Sentinels are exact and reserved:**

   | Sentinel | Meaning |
   |----------|---------|
   | `UNKNOWN` | Platform does not publish the field. |
   | `UNVERIFIED` | Field is published but was not confirmed during this pilot pass. |
   | `UNVERSIONED` | Artifact genuinely has no version to pin (see column 8). |
   | `UNDATED` | Documentation carries no version or date (see column 9). |
   | `N/A` | Field is not applicable to this dataset. |

4. **`download_date` is when *you* retrieved it**, not the publication date. Keep them distinct.
5. **Revisions must be immutable identifiers.** A branch name like `main` is *not* a revision;
   resolve it to a SHA at download time and record the SHA.
6. **One row per dataset.** If a dataset ships several distinct files with different licenses,
   prefer the narrowest scope and explain in `notes`.

## Status

Target: 20 rows spanning multiple domains across Hugging Face and Kaggle, including a few
India-specific datasets where available.

**Current: 20 rows, all Hugging Face.** See `provenance.md` for how each field was
established and which candidates were rejected. Kaggle rows are still outstanding — see the
known gaps in that file.
