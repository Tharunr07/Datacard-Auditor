# Card: SAMPOQ/supply-chain-10k

Transcription of the publisher's dataset documentation. This file records what
the publisher states; auditor judgement belongs in `pilot/annotations/` and
defects in `pilot/findings/`.

| | |
|---|---|
| Dataset | `SAMPOQ/supply-chain-10k` |
| Platform | huggingface |
| Dataset URL | https://huggingface.co/datasets/SAMPOQ/supply-chain-10k |
| Documentation URL | https://huggingface.co/datasets/SAMPOQ/supply-chain-10k |
| Dataset revision | `3a57d9f072c88fefb1761d7c694e79a77dabf76d` |
| Documentation revision | `3a57d9f072c88fefb1761d7c694e79a77dabf76d` |
| Retrieved | 2026-10-06 |
| Registry format | csv |
| Registry licence | cc-by-4.0 |
| Local copy | csv materialised as Arrow via `save_to_disk` |

## Publisher documentation (verbatim)

Reproduced byte-for-byte from `README.md` at the revision above. Encoding
artefacts in the source are preserved as-is rather than silently corrected.

```markdown
---
license: cc-by-4.0
language:
  - en
tags:
  - finance
  - supply-chain
  - sec-filings
  - edgar
  - graph
pretty_name: 10-K Supply-Chain Graph
size_categories:
  - 10K<n<100K
---

# 10-K Supply-Chain Graph

Customer and supplier relationships that US-listed companies name **in their own
SEC 10-K filings**, extracted into a directed graph. **16,106 rows
across 2,643 filers**, of which 3,560
resolve to a counterparty we also cover.

Every row carries the accession number of the filing it came from, so any single
claim can be checked against the original document on SEC EDGAR.

This data is sold by financial data vendors and has no free equivalent we know of.

## Which copy to cite

The files here are a **mirror, refreshed weekly**, covering filings through
**2026-08-31**. Hugging Face keeps every revision, so cite a
specific commit if you need byte-for-byte reproducibility — the `main` branch
moves as the extraction backfill discovers more filings.

The always-current version is [the live CSV](https://api.sampoq.com/datasets/supply-chain.csv), and the documentation
and column dictionary are at [https://www.sampoq.com/datasets/supply-chain](https://www.sampoq.com/datasets/supply-chain). Every monthly snapshot is
archived on Zenodo with a permanent DOI: [doi.org/10.5281/zenodo.22945081](https://doi.org/10.5281/zenodo.22945081).

## Columns

| Column | Type | Description |
| --- | --- | --- |
| `source_ticker` | string | Ticker of the filer that disclosed the relationship. Empty for a covered issuer with no ticker on file. |
| `source_cik` | string | SEC Central Index Key of the filer, zero-padded to 10 digits. The join key for other SEC datasets. |
| `source_name` | string | Registered name of the filer. |
| `relation_type` | enum | 'customer' if the filer sells to the counterparty, 'supplier' if it buys from it. Always from the filer's point of view. |
| `related_name` | string | The counterparty exactly as written in the filing. |
| `related_ticker` | string | Ticker of the counterparty when it resolves to a company we cover; empty when it does not (common for private and foreign counterparties). An empty value means unresolved, never absent. |
| `filing_date` | date | Filing date of the 10-K the relationship was read from (ISO-8601). Never empty — this is the column the snapshot is cut on, and rows without a filing on record are not published. |
| `filing_accession` | string | SEC accession number of that filing, e.g. 0000320193-23-000106. Resolves to the source document on EDGAR, so any row can be checked against the original. |
| `collected_at` | datetime | When the extraction ran (ISO-8601, UTC). |

## Load it

```python
import pandas as pd

edges = pd.read_csv("https://api.sampoq.com/datasets/supply-chain.csv")
edges.related_name.value_counts().head(20)       # most-named counterparties
edges[(edges.source_ticker == "NVDA") & (edges.relation_type == "supplier")]
```

## What this is not

- **It records disclosure, not the real supply chain.** A row exists because a
  filer *chose* to name a counterparty, largely driven by the SEC rule requiring
  disclosure of customers above 10% of revenue. A missing edge means nobody wrote
  it down, not that the relationship doesn't exist.
- **Direction is the filer's point of view.** The same pair can appear twice,
  from both sides, and the two filings don't always agree.
- **Extraction is automated.** Relationships are read out of filing text by a
  language model, not by a human analyst. The dataset is auditable — every row
  names its source document — rather than audited.
- **Many counterparties are unresolved.** `related_ticker` is empty when the named
  company isn't in our covered universe, which is common for private and foreign
  suppliers. Those rows are kept, because a named supplier is data even without a
  ticker. Where it *is* filled it is a string key and not necessarily a **US**
  ticker — Hon Hai resolves to `2317`, its code on the Taiwan exchange — so
  joining it against a US-only security master will silently drop rows rather
  than fail.
- **`related_name` is verbatim, and not normalised.** 11,573
  distinct strings appear across 16,106 rows, so one company can
  show up under several spellings ("Walmart", "Walmart Inc.", "Walmart, Inc.").
  That is deliberate — the string is what the filing said, and normalising it in
  place would break the audit trail back to the source document. Entity
  resolution beyond `related_ticker` is yours to do.
- **The history is thin, and the date range flatters it.** 15,822
  of the 16,106 rows come from filings in the last
  2 years. Earlier filings are in here and reach back much
  further, but they are a tail, not a panel: this is a current-state graph with
  some history, not a time series you can difference.
- **US annual filings only.** The source is the 10-K. Foreign private issuers
  filing 20-F, and anything disclosed only in a 10-Q or 8-K, are out of scope.

## Licence

CC BY 4.0 — use it commercially, redistribute it, build on it. The one condition
is credit: **Sampoq — https://www.sampoq.com**

## Citation

```
Sampoq (2026). Sampoq 10-K Supply-Chain Graph, filings through 2026-08-31.
CC BY 4.0. https://doi.org/10.5281/zenodo.22945081
```
```
