# Priority 6 evaluation protocol: verdict accuracy and direct-LLM baseline

Status: **2026-12-28. No evaluation has been run and there are no results.** The first evaluation uses the short route described below. The scorer and baseline code exist and are tested on made-up claims with a stubbed model.

This protocol covers whether a verdict is right. [`llm-evaluation-protocol.md`](llm-evaluation-protocol.md) covers whether claims are extracted, and stays unchanged.

## Questions

1. Given a correct claim, how often does DataCard Auditor reach the right verdict?
2. How much accuracy is lost when an LLM must extract the claim first?
3. Does the auditor beat asking an LLM directly for the verdict?

## Change of plan: the short route

**Decided on 2026-12-28 by the project owner, before any checker had been scored against these labels.** The full review is 175 items. The owner chose to do only the blind check of 40. This changes what can be claimed, so it replaces the conditions in the next section for the first evaluation:

- **What is scored:** the 134 claims the script did not flag and that have no known scope or script problem. The 40 are a random sample of them.
- **What is left out:** the 86 flagged claims and the 38 with a scope or script problem. They are listed in the benchmark's `excluded.csv` and reported as excluded. None of the 11 correction candidates is applied; seven of them concern claims that stay in, with the register's original wording.
- **Labels:** the person's decision is used for each of the 40. The other 94 labels are the script's, and are always described that way. The benchmark's status is `sample-checked`, not `human-reviewed`.
- **If more than one of the 40 differs** from the script's label, the 94 are not good enough to score. The work stops there and the owner decides what to do.
- **No second reviewer.** Agreement between people is not measured.
- **Scope:** each claim is judged against the file or split its quote describes.
- **Code:** the run may use uncommitted code. Its results then record that, with a hash of the source files.

The 134 are not a fair sample of all 258. They are the claims a simple script could settle, so they are easier:

| Claim type | Claims |
|---|---:|
| Column presence/types | 108 |
| Outside the MVP taxonomy, or documentation presence (no checker exists) | 16 |
| Row count, missing values, date range, duplicates, value range | 10 |

So the results must report four figures together: all 134, the 108 column claims, the 10 other claims a checker can test, and the 40 a person judged. The headline figure planned below, non-column claims, would rest on 26 claims here, 16 of which no checker handles. It is reported but is not the headline. Each figure stands next to the trivial baselines.

The full review can still be done later. Its result would replace this one, not be merged with it.

### A provisional run came first

**Recorded on 2026-12-28, before the run.** The project owner asked to continue before doing the blind check. So the checkers are first scored on the same 134 claims with labels that no person has checked. This is a second change of plan, and it has a cost: the owner will have seen overall figures before judging the 40.

- The benchmark version is `v1.2-provisional`, with the status `provisional`. The evaluation accepts it only with `--allow-provisional`.
- Every place that shows a figure from this run says the labels were made by a script and that no person has checked them.
- Only totals are published. The answers for single claims stay in the run's own folder, which the reviewer should not open before finishing the 40.
- The checkers must not be changed because of this run. The run records a hash of the source files, so a later change can be seen.
- An AI coding tool also judged these claims, at the owner's request. Its overall agreement with the labels is reported as a second machine opinion. It had access to this repository, so it may have seen the labels, and it does not count as a review.
- When the blind check is done, the `sample-checked` result replaces this one in the README, on the results page and on the website.

## Conditions for the full evaluation

No accuracy figure for the whole benchmark is produced until all of these hold:

- [ ] A person has decided the 124 claims and 11 correction candidates in `evaluation/benchmark/human-review-v1.1/`.
- [ ] A person has checked the remaining 134 labels, at least by sample. These came from the same script, and preparing the review turned up likely errors among its unflagged labels. A random 40 are ready to judge blind in the same pack; if more than one is wrong, review all 134.
- [ ] A second person has judged a random 30 claims blind. Report raw agreement and Cohen's kappa, and settle differences by discussion.
- [ ] The decisions are published as a new benchmark version. v1.1-corrected stays as it is.
- [ ] Each claim in that version records the file or split it is judged against.
- [ ] The auditor code is committed, and its commit hash is recorded with the run.

## What is compared

| Condition | Input | What it shows |
|---|---|---|
| **A. Checkers** | The benchmark claim and the data | Verdict accuracy, without extraction errors |
| **B. Full pipeline** | The dataset card and the data | What a user of the tool gets |
| **C. Direct LLM, no data** | The claim and the card | How far wording and prior knowledge go |
| **D. Direct LLM, with data sample** | The claim, the card and a fixed data excerpt | The main baseline |
| **E. Trivial** | None | Always CONFIRMED, and always the most common label |

A against D is the main comparison. B is compared with D only with a note that D is handed the claim and B must find it.

### Same data for every condition

A and D read the same file or split, the one recorded for the claim. Proposed scopes are in `evaluation/benchmark/human-review-v1.1/claim-scopes.csv`, and `--scope-rule whole` switches to the other rule. B uses the table the default loader builds, because that is what a user of the tool gets.

A treats the annotators' testability and approximation labels as advisory, as the product does. Obeying them would give the checkers knowledge the LLM is not given.

### Direct-LLM baseline

- **Model:** the same model used for extraction in B, with its exact identifier recorded.
- **Data excerpt for D:** column names, stored types, the row count, the first 20 rows, and 50 further rows drawn with a fixed seed. No other statistics, because computing them is the checker's job. The row count makes row count claims easy for D, so report those separately.
- **Prompt:** one fixed prompt with the four verdict definitions used by the human reviewers. The model returns a verdict, one sentence of reasoning, and nothing else. The prompt is written and tested on made-up claims, never on benchmark claims.
- **Batches:** up to 20 claims from one dataset per call.
- **Repeats:** three runs per condition, reported as the mean and range.
- **Invalid output:** retried up to three times, then counted as wrong and reported separately.
- **Blinding:** the prompt contains no expected verdict, reviewer note, testability label or checker result.

An optional condition gives the model a code tool and the full table. It is a stronger baseline and worth adding if the results go in a paper.

**Size:** the plan command counts 93 calls each for C and D over three runs, and roughly 0.5 million input tokens in total. That uses four characters per token and leaves out the model's output and condition B.

## Scores

Report these for every condition:

- Accuracy over all 258 claims, with the four-by-four confusion matrix.
- Macro-F1 over the four verdicts, so a common label cannot dominate.
- **Precision and recall for CONTRADICTED.** Finding wrong documentation is the tool's purpose, and wrongly accusing a correct card is its worst error.
- Decided rate: the share of claims given CONFIRMED or CONTRADICTED, and the accuracy among those.
- For B only: a claim counts as correct when it is both extracted and given the right verdict. Missed claims count as wrong, and extra claims are reported separately.

### Per claim type

| Claim type | Claims | Share |
|---|---:|---:|
| Column presence/types | 147 | 57.0% |
| Value range | 34 | 13.2% |
| Class/group balance | 23 | 8.9% |
| Row count | 16 | 6.2% |
| Outside the MVP taxonomy | 13 | 5.0% |
| Date range | 9 | 3.5% |
| Missing values | 9 | 3.5% |
| Documentation presence | 5 | 1.9% |
| Duplicates | 2 | 0.8% |

Types with fewer than 10 claims are reported as counts, such as "7 of 9", without a percentage.

### The column-claim breakdown

Column claims are 147 of 258, and most only need a name lookup. One overall figure would mostly measure that. So always report three numbers together:

1. All 258 claims.
2. The 147 column claims, split into the 44 that state a type and the 103 with descriptive text, where only presence can be checked.
3. The 111 other claims. **This is the headline figure.**

Two datasets, India weather and Heart Disease, supply 98 claims (38%). Also report accuracy averaged by dataset.

## Uncertainty

Claims from one card are not independent. Compute 95% intervals by resampling whole datasets (10,000 resamples, fixed seed), and use the same resamples for the difference between A and D. With 20 datasets the intervals will be wide. Claim a win only if the interval for the difference excludes zero.

## Limits to state with any result

- The checkers were developed while looking at this benchmark, so the scores describe familiar data. A claim about new datasets needs a held-out set. Proposed: 10 new cards, annotated by people after the code is frozen.
- The model may have seen these public datasets in training. Condition C gives a rough sense of this.
- Labels depend on the scope rule the reviewer chose. Report how many labels change under the other rule.

## Order of work

1. Finish the human review and publish the new benchmark version.
2. Let the auditor use the recorded file or split. *Built.*
3. Build the scorer, and test it on made-up verdicts with known scores. *Built.*
4. Build conditions C and D, and test them with a stubbed model. *Built.*
5. Freeze the code, prompts and this protocol.
6. Run every condition once, saving raw outputs, then score them.

Steps 2 to 4 needed no labels.

## Code

| Module | Contents |
|---|---|
| `src/datacard_auditor/verdict_eval/scoring.py` | All scores above, dataset resampling, paired comparison, the trivial baselines, and matching of full-pipeline output to benchmark claims |
| `src/datacard_auditor/verdict_eval/baseline.py` | The data excerpt, prompt, batching, retries and saved raw output for conditions C and D |
| `src/datacard_auditor/verdict_eval/tables.py` | Loading the file, split or rows a claim is about |
| `src/datacard_auditor/verdict_eval/run.py` | The command that runs and scores every condition |
| `tests/test_verdict_eval.py`, `tests/test_verdict_eval_run.py` | Tests on made-up claims only |

The numbers this protocol may still change are fields of `ScoringConfig` and `BaselineConfig`.

`load_labels` refuses a benchmark whose manifest does not say `"label_status": "human-reviewed"`. The v1.1-corrected manifest does not, so its provisional verdicts cannot be scored by accident. Set that status only when a person's decisions are in the new version.

A claim with no valid answer after three attempts counts as wrong. A batch lost to a provider error does not: that run is marked incomplete and must be repeated before scoring.

## Running it

Show the size of a run. This calls no model and shows no verdict:

```powershell
python -m datacard_auditor.verdict_eval --manifest evaluation/benchmark/v1.1-corrected/manifest.json --scopes evaluation/benchmark/human-review-v1.1/claim-scopes.csv --plan
```

For the short route, after the blind check:

```powershell
python evaluation/benchmark/human-review-v1.1/make_reviewed_version.py <decisions.csv> --short
python -m datacard_auditor.verdict_eval --manifest evaluation/benchmark/v1.2-short/manifest.json --conditions A --allow-dirty
python -m datacard_auditor.verdict_eval.report evaluation/verdicts/<run>/results.json
```

The last command writes `docs/evaluation-results.md`, the results section of the README and the figures on the website.

To add the comparison with asking an LLM directly, run this yourself in a terminal in the project folder:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\compare_with_llm.ps1
```

It asks for the API key without showing it, keeps it only while it runs, and sends nothing until you type yes. By default it uses `openai/gpt-oss-120b` through OpenRouter; `-BaseUrl` and `-Model` change that. For the 134 claims it makes 108 requests (18 each for C and D, three times), with about 0.25 million input tokens at four characters per token. Tables of numbers use more tokens than that, so allow for 0.5 million. Answers are capped at 0.9 million tokens in total.

If the provider stops part-way, for example at a daily limit, the finished runs are kept. Add `-Resume` with the folder it names to continue. The code, benchmark, model and prompts must be unchanged.

After the full review, `make_reviewed_version.py` in the review folder creates the new benchmark version. Run the evaluation on it. `--live` allows model calls, which may cost money:

```powershell
python -m datacard_auditor.verdict_eval --manifest evaluation/benchmark/v1.2-reviewed/manifest.json --conditions A,B,C,D --live
```

The command stops before doing anything if the labels are not marked as reviewed or the code is not committed. Raw output and scores go to a new folder in `evaluation/verdicts/`. The new manifest needs `label_status`, and its `files` need `claims_corrected`, `expected_verdicts` and `claim_scopes`.
