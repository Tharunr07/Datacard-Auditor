# Protocol 1.1: atomic-claims amendment

Decision log for the amendment from evaluation protocol `1.0` to `1.1`, recorded on `2026-10-08`
at `HEAD 3680dcb`.

**`pilot/annotations/claims.csv` is unchanged.** No live LLM evaluation was performed. No API was
called and no credential was requested, read, printed or used.

---

## 1. Why 1.0 is insufficient

Protocol 1.0 defines the unit of evaluation as **one register row = one aggregate assertion**.
That unit cannot represent a documented table whose columns are each independently verifiable,
because one row asserting 14 columns is only matchable in full.

The cost is not theoretical. Under `1.0`, a model that recovered 13 of the 14 documented
`weather_daily.csv` columns scores **zero** on that claim, because the only matchable unit is the
whole enumeration and a partial recovery is not a match. One error and thirteen successes are
indistinguishable, in both directions:

- a near-perfect extraction reads as total failure, and
- a total failure reads the same way.

Three of the six motivating claims have their stored quote in a **fabricated** form — an
annotator-invented label such as `weather_daily.csv columns:` that appears nowhere in the card —
so they are not merely coarse, they are unreachable. The 1.0 unit cannot represent the underlying
truth at all, because there is no contiguous span for it.

The deeper problem is that `1.0` has no vocabulary for the distinction. A row can be *atomic* and
still quote a compound sentence; a quote can be *compound* while the row's scope is single. `1.0`
treats "compound claim" as one undifferentiated thing, so it cannot state a splitting rule, and it
therefore cannot change the unit even when the right answer is obvious.

## 2. The exact methodological change

One change:

> **The unit of evaluation becomes the atomic claim.** Where a register row aggregates
> independently verifiable child propositions, that row is no longer the scored unit; its children
> are.

Everything else is unchanged and is stated as unchanged rather than restated: matching
(protocol §5), the precision/recall/F1 formulas (§7), the three failure counters (§8), retry
accounting (§9), per-type attribution (§10), the extraction prompt and its taxonomy
(`extract-v1`), generation configuration (`gen-v1`, `max_output_tokens=16384`), transport
(`transport-v1`), all checker behaviour, all verdict mapping, and all provider code.

The amendment is about **what is counted**, not about **what is asked** or **how it is scored**.

## 3. Atomic, aggregate, compound

Three distinct terms, now defined in protocol §6.1.

| Term | Property of | Detected by | Consequence |
|---|---|---|---|
| **Atomic claim** | neither | §6.3 criteria | the scored unit |
| **Aggregate claim** | the row's **scope** | human review of the register | split per §6.3 |
| **Compound claim** | the **quote text** | `looks_compound()` | rejected on extraction as `CompoundClaimError` |

An **atomic claim** asserts one independently verifiable proposition, with one claim type and one
coherent set of parameters, adjudicable on its own. A range is not compound: `2000 - 2026` is one
proposition about an interval.

An **aggregate claim** bundles several propositions into one row. The canonical case is a
documented table flattened into a comma-separated enumeration — an artefact of annotation
convenience, not a property of the data.

A **compound claim** bundles multiple numeric facts into one sentence. This is what the existing
`require_atomic()` guard detects on the extraction side.

The two failure modes are not the same and the amendment keeps them apart. `CLM-0065` is aggregate
and its quote is not compound. `CLM-0023`/`CLM-0024` are atomic and share one compound sentence,
which is the correct representation and is **not** split (§6.10).

A further consequence, stated in §6.1: an aggregate gold row is **no longer retained** as the
evaluation unit when it consists of independently verifiable children. §6.3 rule 7 removes it from
the denominator.

## 4. Splitting criteria

Protocol §6.3 requires **all seven**. Rules 1 and 3 are the substantive constraints; 5–7 are
mechanical.

1. **Children are independently verifiable.** Each adjudicable without reference to siblings.
2. **Semantic assertion preserved.** The child's `expected_value` is the documentation's own
   statement, not a paraphrase or an inference from the parent.
3. **No undocumented fact introduced.** A figure present in `registry.csv` but absent from the card
   may not become a child.
4. **Each child has a real verbatim quote** from the pinned card, passing
   `require_verbatim_quote()`.
5. **Split granularity is the documentation's, not the sentence's.** Split at the unit the card
   uses — one table row, one YAML key, one list item. Not because a sentence has several words or
   numbers.
6. **No fuzzy matching, no reconstructed prose.** Never assembled from fragments or reworded.
7. **The parent does not remain a scored claim.**

`require_atomic()` is used as **evidence**, not as the rule. It rejects the whole-table quote for
4 of the 6 motivating claims with `CompoundClaimError`; it passes for the other 2 only because
those descriptions lack the numeric conjunctions the heuristic looks for. A heuristic passing is
not a methodology decision, so consistency across all six comes from rule 5 and from the existing
`SPLIT_CLAIM` precedent, not from the heuristic.

### Quote rule (§6.4)

Each child carries its own exact quote; siblings' quotes need not be contiguous; no quote may
contain unsupported information; and **the child's meaning must be carried by the child's own
quote**. A child whose assertion needs text outside its quote is not a valid child — it is the
parent's assertion.

## 5. Lineage requirements

Protocol §6.5:

- the parent's `claim_id` is retained on every child as `parent_claim_id`;
- **child identifiers continue the existing `CLM-nnnn` sequence**;
- existing ids are never reassigned or reused;
- ids are **stable across reruns**, derived deterministically from the parent id and the child's
  position in the card;
- every child resolves to exactly one parent, and a child is never itself a parent.

### The rejected alternative

A format such as `CLM-0126.a` was considered and **rejected**.

The schema documents `claim_id` as `CLM-nnnn` (`src/datacard_auditor/schema/claim.py:48`), and
`tests/test_annotations.py:123` matches `^### CLM-\d{4}` against the per-dataset annotation files.
A dotted form breaks that pinned assertion and diverges from the documented shape, for no
methodological gain: lineage is already queryable through a metadata column, and a suffix in the
identifier buys nothing that `parent_claim_id` does not.

This is the least disruptive deterministic format the existing schema permits. The rejection is
recorded so it is not re-proposed.

## 6. Scoring and counting implications

**Formulas are unchanged.** `precision`, `recall` and `F1` are computed by exactly the arithmetic
in §7. Only the composition of `G` changes.

Protocol §6.6 requires five reported quantities instead of three:

| Quantity | Definition |
|---|---|
| `total_atomic_claims` | every scored claim, children counted individually |
| `mvp_atomic_claims` | atomic claims whose migrated type is in `MVP_TYPES` |
| `non_mvp_atomic_claims` | the difference of the two above |
| `parent_claims` | split rows, retained as lineage, **not** scored |
| `split_expansion_count` | `total_atomic_claims` − unscored rows before the split |

- The removed parent is in **no** denominator: raw, MVP, or per-type.
- Claims outside the MVP taxonomy **remain non-MVP**; splitting does not promote them.
- `documentation_presence` and `documentation_integrity` **remain non-MVP**. They sit in
  `NEW_TYPES` and have no checker. Only a later protocol can promote a type, and that would also
  require a checker and a prompt taxonomy change.

## 7. Ceiling calculation

```
raw_ceiling = reachable atomic claims / total atomic claims
mvp_ceiling = reachable MVP atomic claims / total MVP atomic claims
```

Two reporting constraints (§6.7):

1. A **projected** ceiling is not a model score and must be labelled a **register-audit
   projection**. It becomes live only when `claims.csv` contains the claims and the audit is
   re-run.
2. A ceiling is a **property of the register**, not of any model.

A projected MVP fraction that rises after a split is **not** evidence the register became easier.
The denominator grew by claims reachable by construction, each derived from a verified span, while
the task got harder: one aggregate extraction becomes 14 column extractions. The two fractions are
not comparable.

## 8. Why this is not prompt tuning

The amendment does not change `extract-v1`, `SYSTEM_PROMPT`, `build_user_prompt`, the seven MVP
types offered to the model, `gen-v1`, `max_output_tokens=16384`, or `transport-v1`.

It changes what the **register asserts**, and therefore what a correct extraction is measured
against. The prompt already asks for one assertion per claim — `build_system_prompt` says "Emit at
most {max_claims} claims" and instructs one assertion per claim — and `require_atomic()` already
rejects compound quotes. The pipeline was built for an atomic unit; the gold register had drifted
away from it. `1.1` realigns the reference data with the extraction contract rather than moving
the contract to fit the data.

Tuning the prompt to make aggregate rows easier to hit would make the measurement easier without
making it more correct, and would confound a methodology change with a capability change. That is
precisely what this amendment avoids.

## 9. Why these six claim groups are the motivating cases

| claim_id | dataset | asserted columns | documented rows |
|---|---|---:|---:|
| `CLM-0013` | moritzrengert1/wildfire_global | 11 | 11 |
| `CLM-0065` | AkshayKarthick/india-weather-air-quality | 14 | 14 |
| `CLM-0066` | AkshayKarthick/india-weather-air-quality | 19 | 19 |
| `CLM-0091` | SAMPOQ/supply-chain-10k | 9 | 9 |
| `CLM-0105` | nezahatkorkmaz/heart-disease-dataset | 14 | 14 |
| `CLM-0106` | nezahatkorkmaz/heart-disease-dataset | 22 | 22 |

They share the structure §6.3 addresses, and they are **not** arbitrary examples:

- **The content is real and complete.** In all six, every asserted column name occurs in the card
  and has its own documented row, and the documented row count exactly equals the asserted count.
  No documented column is missing. The defect is the annotation's flattening, not the publisher's
  documentation.
- **The enumeration is not a contiguous span.** The card interleaves `|` and a description between
  names, so no single span reproduces the comma-joined list.
- **Five of six also carry a fabricated label prefix.** `weather_daily.csv columns:`,
  `Columns table:`, `Original Features table:`, `Engineered Features table:`,
  `air_quality_daily.csv columns:` — none occurs in its card. `CLM-0013`'s label does occur, and
  its defect is only the non-contiguous enumeration.
- **`require_atomic()` rejects 4 of the 6** whole-table quotes.
- **`CLM-0067` is the decisive precedent.** Same card as `CLM-0065`/`CLM-0066`, same table format,
  same defect, already routed to `SPLIT_CLAIM`. Answering its two siblings differently would make
  the register inconsistent with itself.

They expand to **89 atomic claims**, net **+83**.

## 10. Status: what has and has not changed

| Item | Status |
|---|---|
| `pilot/annotations/claims.csv` | **unchanged**, 125 rows, sha256 `5a928ac2…d6fa48e86303` |
| `pilot/datasets/registry.csv` | unchanged |
| `evaluation/llm/` artifacts | unchanged |
| Protocol §4 totals (125 / 106 / `0.848`) | still accurate |
| Split decisions | recorded in `pilot/annotations/claims.noncontiguous-proposals.csv` and `docs/gold-register-unreachable-resolution.md`, **not applied** |
| Post-split totals | **projections only** |
| `CLM-0011`, `CLM-0076` | decided, **not applied** |
| `CLM-0031` | unchanged |

Protocol §6.8 states the three steps by which a split becomes live: update `claims.csv`, re-run the
register audit, then restate §4's totals and table. Until step 1, any post-split figure is a
projection.

## 11. Prerequisites before the 89-claim split can be applied

**The split is not yet ready to apply.** Two blockers, both recorded rather than resolved.

### 11.1 The per-dataset generation cap (blocking)

`DEFAULT_MAX_CLAIMS` is **25**, passed to the prompt. Applying the six splits takes two datasets
past it:

| Dataset | Claims now | After the splits | Over cap? |
|---|---:|---:|---|
| `AkshayKarthick/india-weather-air-quality` | 16 | 47 | **yes** |
| `nezahatkorkmaz/heart-disease-dataset` | 12 | 46 | **yes** |
| `moritzrengert1/wildfire_global` | 9 | 19 | no |
| `SAMPOQ/supply-chain-10k` | 12 | 20 | no |

A cap below the gold count makes recall for that dataset **unachievable** for a reason unrelated to
model quality. Three options exist in §6.9; none is adopted here:

1. raise `DEFAULT_MAX_CLAIMS` above the largest post-split dataset count — changes prompt
   behaviour, therefore `prompt_version`;
2. treat a cap-bound dataset as reported-but-incomplete, on the pattern of `refused_corrupted`;
3. keep the cap and state the per-dataset ceiling as below 1.0.

**This must be decided before the split is applied.**

### 11.2 Pinned assertions on the pre-split counts

39 lines across 7 test files reference `125`, `106` or `0.848`, including
`test_gold_counts_match_the_documented_table`, `test_recall_ceiling_is_106_of_125`,
`test_ceiling_is_106_over_125` and `test_readme_keeps_the_recall_ceiling_unchanged`. Protocol §4's
table and README's ceiling line must be restated at the same time as the register change. Those
assertions are correct **now** and are deliberately left untouched.

## 12. Constraints observed

| Constraint | Status |
|---|---|
| `claims.csv` not modified | held |
| `registry.csv` not modified | held |
| LLM evaluation artifacts not modified | held |
| extraction results not modified | held |
| extraction prompt / `extract-v1` not modified | held |
| generation configuration not modified | held |
| checker, verdict, provider code not modified | held |
| no live LLM evaluation run | held |
| no API called | held |
| no credential requested, read, printed or used | held |
| nothing committed or pushed | held |

## 13. Verification

| Check | Result |
|---|---|
| `pytest` | 690 passed |
| `ruff check .` | all checks passed |
| `ruff format --check .` | passed |
| `pre-commit run --all-files` | all 9 hooks passed |

690 tests, up from 656: 34 added, all protocol-definition assertions reading
`docs/llm-evaluation-protocol.md`. None requires a modified gold register.

Two existing assertions were updated, both because they pinned the version literal rather than the
constant:

- `tests/test_llm_provider_independence.py` compared `protocol_version` to `"1.0"`; it now compares
  to `PROTOCOL_VERSION`, so a future amendment does not break an unrelated provider test.
- `tests/test_llm_artifact_preservation.py` asserted `| protocol_version | 1.0 |` with the comment
  "the protocol version must not change"; it now asserts the document matches `PROTOCOL_VERSION`
  **and** that both `1.0` and `1.1` appear in the version history, which is the real invariant —
  the version advances only deliberately, and the prior version stays on the record.

## 14. Code changes

Only the version constant, plus two test assertions and one README line.

```python
# src/datacard_auditor/llm/evaluate_runner.py
-PROTOCOL_VERSION = "1.0"
+PROTOCOL_VERSION = "1.1"
```

**Item I review: evaluation code carries no aggregate-claim assumption.** `evaluate()` matches on
`(dataset, normalise(quote))` via `_key()`. That key contains no `claim_id` and no notion of a
parent, a child, or a row's scope. N children with N distinct quotes each match one-to-one under
the existing multiset rules. The only structural case today is the two documented same-sentence
pairs (`CLM-0023`/`0024`, `CLM-0088`/`0089`), which §6.10 explicitly does not split.

`evaluate()` reads `claim_id`, `dataset`, `claim_type`, `quote`, `expected_value` from the CSV and
ignores every other column, so the `parent_claim_id` column §6.5 introduces requires no code
change — it is read by audit queries, not by scoring.

**No code change is required for Protocol 1.1 compatibility, and none was made beyond the version
constant.** The `DEFAULT_MAX_CLAIMS` interaction in §11.1 is reported and deliberately deferred:
resolving it requires either a prompt change (out of scope for this task) or a reporting decision
(the user's to make).
