# Priority 6 evaluation protocol: verdict accuracy and direct-LLM baseline

Status: **draft design, 2026-12-28. No evaluation has been run and there are no results.** The scorer and baseline code exist and are tested on made-up claims with a stubbed model.

This protocol covers whether a verdict is right. [`llm-evaluation-protocol.md`](llm-evaluation-protocol.md) covers whether claims are extracted, and stays unchanged.

## Questions

1. Given a correct claim, how often does DataCard Auditor reach the right verdict?
2. How much accuracy is lost when an LLM must extract the claim first?
3. Does the auditor beat asking an LLM directly for the verdict?

## Conditions that must be met first

No accuracy figure is produced until all of these hold:

- [ ] A person has decided the 124 claims and 11 correction candidates in `evaluation/benchmark/human-review-v1.1/`.
- [ ] A person has checked the remaining 134 labels, at least by sample. These came from the same script, and preparing the review turned up likely errors among its unflagged labels. Proposed: a random 40, judged blind; if more than one is wrong, review all 134.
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

After the review, run it on the new benchmark version. `--live` allows model calls, which may cost money:

```powershell
python -m datacard_auditor.verdict_eval --manifest <new manifest.json> --conditions A,B,C,D --live
```

The command stops before doing anything if the labels are not marked as reviewed or the code is not committed. Raw output and scores go to a new folder in `evaluation/verdicts/`. The new manifest needs `label_status`, and its `files` need `claims_corrected`, `expected_verdicts` and `claim_scopes`.
