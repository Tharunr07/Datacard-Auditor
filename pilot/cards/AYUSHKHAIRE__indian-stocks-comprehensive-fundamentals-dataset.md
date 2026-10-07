# Card: AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset

Transcription of the publisher's dataset documentation. This file records what
the publisher states; auditor judgement belongs in `pilot/annotations/` and
defects in `pilot/findings/`.

| | |
|---|---|
| Dataset | `AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset` |
| Platform | huggingface |
| Dataset URL | https://huggingface.co/datasets/AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset |
| Documentation URL | https://huggingface.co/datasets/AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset |
| Dataset revision | `68c73e1239af3f96cfee6bd487e828bd7514535a` |
| Documentation revision | `68c73e1239af3f96cfee6bd487e828bd7514535a` |
| Retrieved | 2026-10-06 |
| Registry format | json |
| Registry licence | cc0-1.0 |
| Local copy | json materialised as Arrow via `save_to_disk` |

## Publisher documentation (verbatim)

Reproduced byte-for-byte from `README.md` at the revision above. Encoding
artefacts in the source are preserved as-is rather than silently corrected.

```markdown
---
language:
- en

pretty_name: Indian Stocks Comprehensive Fundamentals Dataset
license: cc0-1.0

tags:
- research
- finance
- india
- business

task_categories:
- tabular-regression
- time-series-forecasting
---

# Indian Stocks Comprehensive Fundamentals Dataset

> From screener.in | 5752 Stocks | 517.16 MB+ Data | Weekly Updates



--- 
# Highlights :
- Total Number of stocks : 5752
- Dataset Size           : 517.16 MB

---
## Status :
- last updated on *Sunday, 04 Oct 2026 21:24:42 +0000*

---
## Usage Notes :
* They are stored in 5752 individual files.
* `[stockname].json` means all data related to that stock.
* For example, `titan.json` contains all available fundamental data for Titan.
 
---

# 📊 Dataset Schema & File Structure

This dataset contains deep fundamental financial data for Indian companies listed on the NSE and BSE. The data is scraped directly from **Screener.in** and is structured into structured JSON nodes representing separate financial dimensions.

---

## 📁 Folder Structure

The dataset is organized alphabetically.

Each folder contains companies whose names begin with the corresponding letter. For example:

- `[A]` → companies starting with `A`
- `[B]` → companies starting with `B`

## 📁 JSON Root Nodes

Each company file contains a root object broken down into **7 primary keys**:

| Key | Data Type | Description |
| --- | --- | --- |
| `ratios` | `Object` | Core baseline metrics (Market Cap, P/E, ROCE, etc.) representing the current market snapshot. |
| `peers` | `Object` | Sector peer comparison metrics organized in a column-vector array format. |
| `quarters` | `Object` | Sequential, quarter-by-quarter core financial results. |
| `profit_loss` | `Object` | Multi-year historical Annual Profit & Loss statements. |
| `balance_sheet` | `Object` | Historical asset, liability, and equity capital tracking across fiscal years. |
| `cash_flows` | `Object` | Historical tracking of Operating, Investing, and Financing cash movements. |
| `share_holding_pattern` | `Object` | Quarterly ownership distribution percentages across stakeholder classes. |

- Note : Peers can be empty if information is unavailable .
---

## Detailed Data Node Breakdown

### 1. `ratios` (Market Snapshot)
A flat key-value dictionary containing current standard trading and valuation metrics.
* **Example Keys:** `Market Cap`, `Current Price`, `Stock P/E`, `Dividend Yield`, `ROCE`, `ROE`, `Face Value`.

### 2. `peers` (Sector Competitors)
Contains lists grouped under metric headers representing how the company compares against its direct sector rivals.
* **Format:** Columnar lists mapping indices across arrays.
* **Key Fields:** `Name`, `CMP Rs.`, `P/E`, `Mar Cap Rs.Cr.`, `Sales Qtr Rs.Cr.`, `ROCE %`.

### 3. Financial Statement Blocks (`quarters` / `profit_loss` / `balance_sheet` / `cash_flows` / `other_ratios`)
These keys follow a consistent, relational layout optimized for time-series reconstruction:
* **Time Vector (`quarters` or `year`):** An array containing chronological reporting timelines (e.g., `["Mar 2025", "Jun 2025", "Sep 2025"]`).
* **Data Payload (`data`):** A nested object where each financial line item is a key containing an array of metrics matching the chronological time vector index-for-index.

> 📝 Time Series Mapping Example
> 
> To extract a metric sequence, align the time vector array directly with the targeted data array by index:
> * **Period Vector:** `["Mar 2025", "Jun 2025", "Sep 2025"]`
> * **Sales Data Vector:** `["13,477", "14,564", "16,534"]`

### 4. `share_holding_pattern` (Ownership Tracking)
Tracks changes in shareholder composition over successive quarters.
* **Time Vector:** `year` (Contains quarter intervals like `"Dec 2025"`, `"Mar 2026"`).
* **Stakeholder Classes:** `Promoters +`, `FIIs +`, `DIIs +`, `Public +`, `Government +`.
* **Volume Metric:** Includes `No. of Shareholders` to track retail investor density shifts.

---

## Data Cleaning Notes for Users

* **Dataset Naming:** We replace special characters like `&` with `_`. 
* **Currency Denominations:** Numerical values representing financial totals (Sales, Expenses, Market Cap) are stated in **Indian Rupees (INR) Crores** `(1 Crore = 10,000,000 INR)` unless explicitly marked as absolute `Rs.` or percent `%`.
* **String Formatting:** Raw metrics contain local visual formatting such as commas (`11,257`), currency tags (`₹`), and trailing percentages (`11%`). Users will need to strip these symbols when casting fields to floats or integers for analysis.
* **Missing Values:** Certain fields may be absent for companies with limited reporting histories or unavailable disclosures on the source platform.



---

## Citation

If you use this dataset in research or projects, please cite the dataset repository.

**Repository:** https://huggingface.co/datasets/AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset

## License

This dataset is released under the **CC0-1.0** license.
```
