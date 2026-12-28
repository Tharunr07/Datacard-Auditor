# Human review of benchmark v1.1-corrected

Status: **waiting for a human reviewer.** No decision here has been made by a person yet. The expected verdicts in `../v1.1-corrected/` stay provisional, and no accuracy figure should be reported against them.

## How to review

1. Open `review.html` in a browser. It works offline.
2. Fill in your name, whether you had already seen checker results, and the scope rule.
3. Work through the three lists: 86 flagged claims, 38 unflagged claims with a scope or script problem, and 11 correction candidates.
4. Select **Export CSV** and save the file in `decisions/`. Use **Resume from CSV** to continue on another machine.

Leave `ai-proposals.csv`, the provisional annotations and all checker results closed until you have exported.

## The scope question

No claim in the register names a split or file. The annotation script therefore compared every claim with the whole local table. That does not fit these claims:

| Dataset | What the quote describes | What the local table holds | Claims |
|---|---|---|---|
| `codesignal/wine-quality` | the red or the white split | both splits | 0010, 0011 |
| `dhyann2815/india-crop-yield-prediction` | the train or the test split | both splits | 0046, 0047 |
| `SAMPOQ/supply-chain-10k` | the 2026-08-31 snapshot | the July and August snapshots joined | 0088, and flagged claims 0089, 0090, 0092, 0093, 0095 to 0098 |
| `AkshayKarthick/india-weather-air-quality` | `air_quality_daily.csv` or `cities.csv` | `weather_daily.csv` only | 0059, 0060, 0063, 0072, 0179 to 0203, and flagged claims 0064, 0068 to 0071 |
| `khoaguin/pima-indians-diabetes-database` | mock and private files | `diabetes.csv`, the only data file published | 0122, and flagged claim 0123 |

Recommended rule: judge each claim against the part of the data its quote describes, and use the whole dataset only when the quote names no part. If that part is not available, the claim cannot be verified. The alternative is to judge everything against the table as loaded, which makes correct documentation look wrong whenever the loader joins or omits files.

The air quality, cities and wildfire files are now available for the review. On 2026-12-28 the project owner approved downloading `air_quality_daily.csv`, `cities.csv` and the wildfire `metadata.csv` at the registry revisions. They sit in `pilot/datasets/raw/_review-files/`, which git ignores and the dataset loader does not read. The stock dataset is still not available.

| File | SHA-256 |
|---|---|
| `air_quality_daily.csv` | `a072a0c9b47d5534e3421374ae1182ddcd33f682d1ed3fff1dbd60211b08cf72` |
| `cities.csv` | `b21222072aeda9571c6250d4223999ef5d62f322eff3b57ea8d5d70895e4aab0` |
| `metadata.csv` | `a3c6e444e8b37bf5dde56ada55d6efa9533c7fac8826b600d89b4e6c86f3a2f6` |

Three more unflagged claims are listed for other reasons: 0051 (the script looked for a column called "all columns"), 0220 (its type test had no case for timestamps) and 0222 (whether ISO-8601 text counts as a datetime).

## Files

| File | Purpose |
|---|---|
| `review.html` | The page the reviewer uses. Built from `review.template.html`. |
| `review-items.json` | The same claims and measurements as data. |
| `build_review_pack.py` | Recomputes the measurements and rebuilds both files. Reads no checker code or output. |
| `claim-scopes.csv` | Proposed file, split or rows for each claim that does not use the whole table. For the evaluation command; not part of the review. |
| `ai-proposals.csv` | AI-generated suggestions, for comparison after the review. Not a human review. |
| `decisions/` | One exported CSV per human reviewer. |

Nothing in `../v1.1-corrected/` or `pilot/` is changed by this review. Accepted decisions should go into a new benchmark version.
