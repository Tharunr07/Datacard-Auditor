# Protocol 1.1: `DEFAULT_MAX_CLAIMS` resolution

Decision document for the blocker recorded in `docs/llm-evaluation-protocol.md` §6.9 and
`docs/protocol-1.1-atomic-claims-amendment.md` §11.1, at `HEAD 3680dcb`, `PROTOCOL_VERSION = "1.1"`.

**No code was changed to produce this document. `pilot/annotations/claims.csv` is unchanged. No
LLM was called. No credential was requested, read, printed or used.**

---

## 1. Problem statement

Protocol 1.1 approves six aggregate gold claims for atomic splitting. After the split, two datasets
would hold more gold claims than `DEFAULT_MAX_CLAIMS = 25`.

A generation cap below a dataset's gold claim count makes recall on that dataset **structurally
unachievable**: a perfect model that found every claim would still be scored as missing claims,
and the shortfall would be attributed to model quality when it is an artefact of the harness. That
is the specific harm. It is not that the number looks wrong; it is that the metric stops measuring
what it claims to measure.

§6.9 recorded three options and adopted none. This document investigates the constraint from the
implementation and recommends a resolution.

## 2. What `DEFAULT_MAX_CLAIMS` actually does

Traced to every consumer. It has exactly **one** effect.

| Question | Answer | Evidence |
|---|---|---|
| Prompt-output instruction? | **yes, this is the only effect** | `prompt.py:89` — `"Emit at most {max_claims} claims."` |
| Parser/validator limit? | **no** | `parse_response`, `validate_claims`, `require_atomic` contain no count check |
| Per-card or per-request? | per-request, i.e. per card | `ClaimExtractor.extract()` builds one prompt per `Documentation` |
| Rejects outputs above 25? | **no** | no truncation, slicing, or rejection anywhere |
| Truncates outputs above 25? | **no** | `grep` for `truncat`/`exceed`/`len(claims)` finds nothing in the LLM package |
| Affects evaluation accounting? | **no** | `evaluate()` never sees the number; `_key()` is `dataset + normalise(quote)` |
| Recorded for reproducibility? | **yes** | `evaluate_runner.py:370` writes `max_claims_per_dataset` |
| Read back anywhere? | **no** | one producer, one test assertion comparing it to the constant |

`ClaimExtractor.extract()` calls `build_system_prompt()` and `build_user_prompt()` with **no
argument**, so both fall back to `DEFAULT_MAX_CLAIMS`. The rendered prompt ends:

```
Emit at most 25 claims.
```

So the constraint is a **soft instruction to the model**, not a limit enforced by the harness. It
is advisory: a model may ignore it, and nothing downstream would notice.

One dead field: `ExtractionRequest.max_claims: int = 25` in `types.py:69`. No file constructs
`ExtractionRequest(...)`; the dataclass is exported but never instantiated. It has no effect and is
recorded here only so it is not mistaken for a second enforcement point.

## 3. Why a soft cap still creates a ceiling problem

Because the model is instructed to comply. The instruction is unconditional and appears as the
last line of the system prompt, after the output schema. A compliant model returns at most 25
claims for `AkshayKarthick/india-weather-air-quality`, and 22 of that card's gold claims are never
looked for. Those 22 enter the recall denominator as permanent false negatives.

Three properties make this worse than an ordinary cap:

**It was already close to binding before any split.** The largest per-dataset gold count today is
**16** (`AkshayKarthick/india-weather-air-quality`), only 1.56× the cap. `25` is ~3.8× the mean of
6.6 claims per primary card and equals no register-derived quantity. It was a round default, never
validated against a per-card count. The split does not create the problem; it exposes one that was
already latent.

**It silently caps coverage rather than failing loudly.** Nothing rejects an over-cap response and
nothing flags a card whose extracted count sits exactly at 25. The artifact contains
`max_claims_per_dataset`, so a *binding* cap is detectable by inspection — but there is no field
distinguishing "the model found 25" from "the model was told 25". A cap-bound dataset and a
saturated one look identical.

**It converts a harness limit into an apparent model failure.** This is the fairness harm. The
protocol's reporting rules (§18) forbid reporting a metric that does not mean what it appears to
mean; a recall figure depressed by an undeclared 25-claim ceiling fails that even though the
ceiling is documented in the configuration.

## 4. Affected datasets and exact projected counts

All six splits, per dataset. No other dataset changes.

| Dataset | Current gold | Split parents | Children | Projected | Cap 25 |
|---|---:|---:|---:|---:|---|
| `AkshayKarthick/india-weather-air-quality` | 16 | 2 | 33 | **47** | **exceeds by 22** |
| `nezahatkorkmaz/heart-disease-dataset` | 12 | 2 | 36 | **46** | **exceeds by 21** |
| `moritzrengert1/wildfire_global` | 9 | 1 | 11 | 19 | within |
| `SAMPOQ/supply-chain-10k` | 12 | 1 | 9 | 20 | within |

Composition of the two affected cards after the split:

| Dataset | Claim-type mix after split | Share from the split |
|---|---|---:|
| `AkshayKarthick/india-weather-air-quality` | 34 `column presence/types`, 3 `row count`, 3 `class/group balance`, 3 `value range`, 2 `date range`, 1 `missing values`, 1 non-MVP | 33/47 = 70.2% |
| `nezahatkorkmaz/heart-disease-dataset` | 36 `column presence/types`, 6 `value range`, 1 `row count`, 1 `missing values`, 1 `class/group balance`, 1 non-MVP | 36/46 = 78.3% |

Every projected claim comes from **one** documentation card per dataset — a single verbatim
README body at a pinned revision (`4ae144aee3fe`, `d36f5537c920`). The cards carry 46 and 38
table rows respectively, so the claims are quotable from the card's own text. There is no second
document and no external source.

All six split parents are MVP-typed, so the MVP effect is `15 → 49` and `11 → 45`.

### The token budget is not the binding constraint

Measured from the one preserved live artifact (10 claims, `openai/gpt-oss-120b`): mean serialized
claim ≈ 352 chars ≈ 88 tokens.

| Projected claims | Approx. output tokens | Against `DEFAULT_MAX_OUTPUT_TOKENS = 16384` |
|---:|---:|---|
| 47 | ~4,135 | within |
| 46 | ~4,047 | within |

Raising the claim cap therefore does not immediately hit the token ceiling on this provider. The
`16384` budget is shared with reasoning tokens, and the comment at `providers.py:62` records real
truncation in the earlier run, so it is a live constraint rather than a formality — but it is not
what blocks the split. This matters because it means the options below do not need to be weighed
against an immediate output-capacity wall.

## 5. The three options §6.9 recorded

Evaluated against the actual implementation rather than in the abstract.

### Option 1 — raise `DEFAULT_MAX_CLAIMS`

| Dimension | Assessment |
|---|---|
| Effect on `extract-v1` | **changes it.** `prompt.py:89` is inside `SYSTEM_PROMPT`; changing the rendered number changes the prompt text |
| Effect on `prompt_version` | requires bump to `extract-v2` |
| Reproducibility | fine, if versioned |
| Recall ceiling | restored to 1.0 per dataset |
| Fairness | restored |
| One-request-per-card | preserved |
| Prompt tuning? | **no**, if the value is derived from the register rather than chosen to flatter a score |
| Needs protocol amendment | no, §6.9 already lists it |
| Changes the extraction task? | no — same task, larger allowance |

The objection recorded last time was that this "silently modifies `extract-v1`". That objection is
correct only if it happens silently. Setting the number from the register's own largest projected
per-card count, and recording the derivation, is not prompt tuning and not silent.

Remaining drawback: it changes the prompt, so `extract-v1` cannot stay frozen, and any result
produced under the old cap is not comparable with one produced under the new. That is a real cost,
borne by this repository's own history.

### Option 2 — treat a cap-bound dataset as reported-but-incomplete

Follow the existing `refused_corrupted` pattern (§3): exclude the dataset from the scored set and
report it separately with a reason.

| Dimension | Assessment |
|---|---|
| Effect on `extract-v1` | none |
| Effect on `prompt_version` | none |
| Reproducibility | fine |
| Recall ceiling | per-dataset ceiling reported as `< 1.0` for the two cards |
| Fairness | the model is not penalised, but **neither is it credited** with the 22 and 21 claims it might well have found |
| One-request-per-card | preserved |
| Prompt tuning? | no |
| Needs protocol amendment | yes — a new reporting category |
| Changes the extraction task? | no |

This is honest reporting, not a resolution. It converts a silent bias into a declared one. The two
cards carrying 70–78% of their claims from the split would contribute almost nothing to the
headline figure, so the evaluation would lose most of its signal on exactly the datasets the split
was meant to make measurable.

### Option 3 — keep the cap, state the per-dataset ceiling as below 1.0

| Dimension | Assessment |
|---|---|
| Effect on `extract-v1` | none |
| Effect on `prompt_version` | none |
| Reproducibility | fine |
| Recall ceiling | declared, not removed |
| Fairness | partial — the shortfall is explained, but the model still cannot earn the claims |
| One-request-per-card | preserved |
| Prompt tuning? | no |
| Needs protocol amendment | yes |
| Changes the extraction task? | no |

Weaker than Option 2: it documents the ceiling without changing what is scored. Correct as a
fallback, insufficient as a resolution, for the same reason as Option 2 — the measurement stays
vacuous on the two cards that matter most.

**None of the three preserves `extract-v1` while restoring the ceiling.**

## 6. Additional options, tested against the implementation

Each was tested against real behaviour, not reasoned about.

### Option 4 — treat the cap as infrastructure capacity, not a semantic limit

**This is what the code already does**, and naming it is most of the value. `DEFAULT_MAX_CLAIMS`
enforces nothing: no rejection, no truncation, no accounting effect. It is one advisory sentence.
The defensible framing is that it is an **output-size hint**, and the honest fix is to stop
presenting it as a scored constraint.

Concretely: the cap is not a ceiling, so it should not be documented as one, and §6.9's framing of
a "ceiling problem" is imprecise. What exists is an *instruction the model may follow*.

This does not by itself resolve the fairness problem — a compliant model is still limited — but it
corrects the diagnosis and removes the false premise that the harness caps coverage when it does
not.

**Adopted.** Protocol 6.9.1 now records the cap as an advisory hint with the enforcement table
above, and 6.9.4 records that `ExtractionRequest.max_claims` is not a second source of truth.

### Option 5 — multiple deterministic extraction calls per card

Keep one logical extraction task per dataset, make N calls, union the claims.

| Dimension | Assessment |
|---|---|
| Effect on `extract-v1` | arguably none (same prompt, same rules) |
| Reproducibility | poor — non-deterministic sampling means a second pass finds an unpredictable subset |
| Fairness | **worse** for the default single-pass reading |
| Prompt tuning? | no |
| Changes the extraction task? | **yes** — one task becomes a best-of-N |

Tested: two passes returning the **same** claim give `extracted=2, matched=1, precision=0.500`.
The duplicate is a false positive. Since the scoring path has no deduplication and multiset matching
consumes one gold claim per extracted claim, overlap between passes is charged to precision. Two
disjoint passes are clean (`precision=1.000`), but a model asked twice does not reliably return
disjoint results.

Raising recall by retrying until the union is large enough would also make the metric a function of
how many times the model was asked. That is prompt tuning by another name, and it destroys
reproducibility. **Rejected.**

### Option 6 — chunk the documentation deterministically

Split the card into deterministic chunks, extract from each, union.

| Dimension | Assessment |
|---|---|
| Effect on `extract-v1` | none in form, but the model sees different input |
| Reproducibility | good — chunking is deterministic |
| Fairness | mixed |
| Prompt tuning? | no |
| Changes the extraction task? | **yes** — the unit of work becomes a chunk, not a card |

Tested on both affected cards: a heading-aligned split loses **0** of the column-row quotes
(42 rows → 3 in chunk A + 39 in chunk B; 36 rows → 0 + 36). Matching semantics are unchanged, since
`_key()` is `dataset + normalise(quote)` and knows nothing about chunking.

But chunking has two defects. First, a claim whose quote straddles a boundary becomes unquotable
in either chunk and is rejected with `QuoteNotFoundError` — the model is penalised for the
harness's boundary. The affected cards happen not to straddle, which makes chunking look safe here
and unsafe in general. Second, chunking changes what the task is, so results stop being comparable
with the 19 cards processed whole. **Rejected as a general mechanism.**

### Option 7 — raise only the runtime output allowance

Already sufficient. 47 claims ≈ 4,135 tokens against a 16,384 budget. The claim cap binds long
before the token cap does. **No action needed**; recorded to prevent a later reader from treating
the two as the same problem.

### Option 8 — deduplicate multi-pass extraction

Necessary *if* Option 5 were ever adopted, since overlapping passes are charged to precision.
Not applicable on its own. **Noted, not adopted.**

## 7. Fairness and reproducibility analysis

The methodological rule for this task: do not choose an option merely because it raises the
apparent recall ceiling. Applying that rule:

| Option | Restores ceiling | Preserves the task | Reproducible | Penalises model for a harness limit |
|---|---|---|---|---|
| 1 raise the cap | yes | yes | yes | no |
| 2 report-but-incomplete | no | yes | yes | no, but the claims are unreachable |
| 3 declare the ceiling | no | yes | yes | partly |
| 5 multi-pass | partly | **no** | **no** | no |
| 6 chunking | partly | **no** | yes | **yes**, at boundaries |
| **4 + 1** | **yes** | **yes** | **yes** | **no** |

Only Option 1 both restores the ceiling and keeps the task and its reproducibility intact. Options
5 and 6 raise the ceiling by changing what the model is asked, which §18 forbids. Options 2 and 3
are honest but leave the measurement vacuous on the two cards where 70–78% of gold comes from the
split.

The fairness argument for Option 1 is not "the ceiling is low". It is: **a model must not be
scored against claims the harness told it not to look for.** After the split, 22 and 21 claims
would be invisible to a compliant extractor. Any recall figure would then describe the harness, not
the model. That is the same failure §18 rule 1 exists to prevent, arrived at from the opposite
direction — not a fabricated number, but a real number measuring the wrong thing.

Reproducibility is preserved because the new value is derived from the register and recorded in
`extraction_configuration`, which §16 already designates as the reproducibility record. A run
under the new cap and one under the old are distinguishable by `prompt_version`, exactly as §13
requires.

## 8. Recommendation

**Adopt Option 4 as the diagnosis and Option 1 as the resolution, with the value derived from the
register rather than chosen.**

**Approved and implemented.** The value is `52`: largest projected per-card atomic gold count `47`
(register-derived) plus an explicit engineering margin of `5` (judgment, not a register fact).
`prompt_version` is `extract-v2`, since `DEFAULT_MAX_CLAIMS` is rendered directly into the system
prompt.

1. **Reclassify `DEFAULT_MAX_CLAIMS` in the protocol.** State that it is an advisory output-size
   instruction that the harness does not enforce, not a scored ceiling. This corrects the record:
   §6.9 currently describes a ceiling problem where the implementation has a soft instruction.
2. **Set the value from the register.** Derive it as the largest projected per-card gold count plus
   a stated margin, and record the derivation in `docs/llm-evaluation-protocol.md` §14 alongside
   `max_claims_per_dataset`. Largest projected is 47 (`AkshayKarthick`); 36 and 46 are also above
   the current cap. A margin is a judgement, and it should be recorded as one rather than presented
   as derived.
3. **Bump `prompt_version` to `extract-v2`** and state in §13 that the bump is mechanical: one
   number in one sentence changed, the taxonomy, rules and output schema are byte-identical.
4. **Record the previous figure's non-comparability**, per §18 rule 7. Any result produced under
   `extract-v1` cannot be compared with one produced under `extract-v2`.
5. **Keep the cap visible as a configuration field**, and add the observation that an extracted
   count sitting exactly at the cap is worth reporting as possibly cap-bound.

This is not prompt tuning. The change is not chosen to improve any model's score; it is chosen so
the score measures extraction rather than the harness. The derivation is from the register, the
reasoning is reproducible, and a reader who disagrees with the margin can compute the alternative.

### Why not defer

Option 2 or 3 would let the split proceed, but they would make the two affected datasets
contribute ~30% of the register and ~0% of the measurable signal. Applying the split under Option 2
would produce a benchmark whose headline number is dominated by cards that cannot contribute. That
is worse than not splitting.

## 9. Effect of the recommendation, stated explicitly

| Question | Answer |
|---|---|
| Does it change `extract-v1`? | **Yes.** One interpolated number in `SYSTEM_PROMPT` changes. Recorded, not silent. |
| Does it change `prompt_version`? | **Yes**, `extract-v1` → `extract-v2`. |
| Does it change Protocol 1.1? | **Yes**, one amendment: §6.9 reclassified, §14 records the derivation, §13 records the bump. §6.1–6.8 and §6.10 are unaffected. |
| Does it change evaluation semantics? | **No.** Matching (§5), formulas (§7), failure counters (§8), retry accounting (§9), per-type attribution (§10) are all unchanged. The ceiling becomes achievable; the metric that computes it is identical. |
| Does it change `DEFAULT_MAX_CLAIMS`? | **Yes**, and that is the point. |
| Does it change the extraction task? | **No.** Same documentation, same rules, same schema, same one-request-per-card. Only the stated allowance grows. |
| Does it change generation or transport config? | **No.** `gen-v1`, `16384`, `transport-v1` untouched. |
| Does it change the gold register? | **No.** |

## 10. Required follow-up steps

Not implemented. In order.

1. Agree the derived value and its margin, and write the derivation into §14.
2. Amend Protocol 1.1: reclassify the cap in §6.9, record the bump in §13, record the
   non-comparability rule in §18.
3. Change `DEFAULT_MAX_CLAIMS` and `PROMPT_VERSION` in `prompt.py`.
4. Update the tests that assert `max_claims_per_dataset == DEFAULT_MAX_CLAIMS`
   (`test_llm_evaluation_protocol.py:75`) — it compares against the constant, so it survives, but
   confirm it still expresses the intent.
5. Add a test that the cap is never below the largest per-card gold count in the register, so this
   blocker cannot recur silently.
6. Only then apply the six splits and re-run the register audit.

**Status: implemented, except step 5.** The approved value is `DEFAULT_MAX_CLAIMS = 52`, derived as
`47 + 5`; `PROMPT_VERSION` is `extract-v2`; protocol §6.9, §13.1, §14.1 and §18 are amended;
`ExtractionRequest.max_claims` was **removed** rather than left at a stale `25`, so
`DEFAULT_MAX_CLAIMS` in `prompt.py` is the single source of truth. Step 5 is specified below and is
deliberately outstanding.

### 10.1 Step 5, specified for the atomic-register task

The regression test required when the atomic register is applied:

```python
def test_the_advisory_cap_is_never_below_the_largest_card() -> None:
    """The cap must not fall below the register's largest per-card gold count.

    At 52 the cap clears the largest projected card (47) with the approved engineering margin. If
    a future register grows past the cap, this fails before the split is applied rather than
    producing a dataset whose recall is structurally unachievable.
    """
    gold = load_gold(GOLD_CSV)
    largest = max(Counter(c.dataset for c in gold).values())
    assert DEFAULT_MAX_CLAIMS >= largest, (
        f"advisory cap {DEFAULT_MAX_CLAIMS} is below the largest per-card gold count {largest}"
    )
```

Why it is not written now: it would pass trivially against the current register (largest card = 16,
cap = 52) and therefore assert nothing. It only becomes meaningful once the atomic register exists.
No partial fixture was invented, because a fixture asserting a projected count against an
unfinalized register would pin a number the register does not yet support, and would fail the
moment the split produced a slightly different figure.

## 11. Why no register change should happen before this is resolved

The split is what creates the problem; the cap is what makes it unfair. Applying the split first
would lock in a register where 43 claims across two datasets cannot be extracted by a compliant
model, and the ceiling would silently fall from 1.0 to ~0.93 on those cards — a fall caused by
the register, reported as if it were the model.

The dependency runs one way. Raising the cap first costs nothing and blocks nothing; splitting
first produces a number that cannot be interpreted. Protocol 1.1 §6.8 already orders this
correctly: the register changes in step 1, and any figure before that is a projection.

## 12. Constraints observed

| Constraint | Status |
|---|---|
| No code changed | held — investigation scripts live outside the repo |
| `claims.csv` unmodified | held, sha256 `5a928ac2…d6fa48e86303` |
| `registry.csv` unmodified | held |
| Evaluation artifacts unmodified | held |
| `extract-v1` unmodified | held |
| `DEFAULT_MAX_CLAIMS` unmodified | held |
| Protocol 1.1 unmodified | held |
| No live LLM evaluation | held |
| No external API called | held |
| No credential requested, read, printed or used | held |
| Nothing committed or pushed | held |
