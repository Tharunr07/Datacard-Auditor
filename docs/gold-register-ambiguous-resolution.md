# Gold register ambiguous resolution

**This is annotation maintenance, not model evaluation.** No LLM was called, no extraction
was run, and nothing here is a benchmark result or a statement about model quality.

**`claims.csv` was NOT modified.** It was opened read-only and is byte-identical to the
post-single-span-repair state (`5a928ac265b5d80c5a5e15bfa400ff7b23b6d4fb6e4aefaac099d6fa48e86303`). Every proposal lives in
[`pilot/annotations/claims.ambiguous-resolution.csv`](../pilot/annotations/claims.ambiguous-resolution.csv).

## Scope

The 3 claims the 17-claim review classified `AMBIGUOUS`: `CLM-0011`, `CLM-0031`, `CLM-0076`.
Each required an annotator judgement, not a mechanical fix, so each is analysed here against
the register's own internal evidence.

Explicitly not touched: the 6 `SPLIT_CLAIM` proposals, the 12 `REMOVE_UNREACHABLE` claims,
the 9 `NOT_CONTIGUOUS` claims, `registry.csv`, `extract-v1`, protocol 1.0, the taxonomy,
`normalise()`, `require_verbatim_quote()`, matching rules, checkers, verdict mapping, and
metric definitions.

## Decisions

| Claim | Decision | Confidence |
|---|---|---|
| `CLM-0011` | **REPAIR_QUOTE** | high |
| `CLM-0031` | **REANNOTATE** | high |
| `CLM-0076` | **REPAIR_QUOTE** | medium |

A governing rule was applied throughout: **a span that merely matches is not sufficient.** If a
candidate span drops the subject of an assertion, or adopts one side of an unresolved conflict,
it is rejected even though it would validate.

---

## CLM-0011 — wine-quality white split example count

**Current claim.**

- Type: `row count` · `expected_value`: `4898` · checker: `row_count_check`
- `doc_location`: README.md, YAML dataset_info.splits · `referenced_column`: (empty)
- Current quote: `splits: - name: white / num_examples: 4898`

**Documentation evidence.** Card `codesignal/wine-quality`, lines 34–40:

```
L34   splits:
L35   - name: red
L36     num_bytes: 153504
L37     num_examples: 1599
L38   - name: white
L39     num_bytes: 470208
L40     num_examples: 4898
```

**Is the assertion 'the white split has 4898', or the bare value 4898?**

**The white split's count.** Two independent pieces of register-internal evidence fix this:

1. **The sister claim.** `CLM-0010` is a `row count` claim with `expected_value` 1599 and the
   same `doc_location`. 1599 is the *red* split (L35–L37). So the register pairs the two
   splits as {red: 1599, white: 4898}. The subject is not incidental — it is what distinguishes
   this claim from `CLM-0010`.
2. **Gold's own quote.** It joined `- name: white` to `num_examples: 4898`, so the annotator
   asserted the subject explicitly. The claim was never about a context-free number.

**Proposed span.**

`- name: white num_bytes: 470208 num_examples: 4898` — card lines 38–40.

This is the **minimum contiguous run carrying both the subject and the value.** `num_bytes:
470208` sits between them on L39 and cannot be skipped, so no shorter span holds both.

**Rejected alternatives.**

- **`num_examples: 4898` alone (L40).** Validates, and matches — but rejected. It drops the
  subject, leaving a context-free number indistinguishable from any other count on the card.
  Matching is not the test; fidelity to the assertion is.
- **L34–L40 (`splits:` … both splits).** Validates, but sweeps in the red split, asserting
  1599 as well. That broadens the claim beyond its recorded content.

**Can the claim keep its id, type and parameters?** Yes, unchanged: `CLM-0011`, `row count`,
`expected_value` 4898, `row_count_check`, `doc_location` `README.md, YAML dataset_info.splits`,
`referenced_column` empty, `testability` testable. Only the quote representation changes.

**Validation.** `require_verbatim_quote()` **PASS** against card lines 38–40. **Decision: `REPAIR_QUOTE`. Confidence: high.**

---

## CLM-0031 — highest-delay airlines

**Current claim.**

- Type: `class/group balance` · `expected_value`: `B6, NK highest mean arr_delay` · checker: `class_balance_check`
- `doc_location`: README.md, Q1 Insight · `referenced_column`: op_unique_carrier
- `testability`: ambiguous — `Approximate means (~9-16) with a tilde; not a checkable value.`
- Current quote: `B6 (JetBlue) and NK (Spirit) have the highest average delays (~9-16 minutes late)`

**Documentation evidence.** Card `avihayamor/US_flight-delay-2024`, line 75:

```
**Insight:** B6 (JetBlue) and NK (Spirit) have the highest average delays (~9–6 minutes late).
```

Byte-level, the disputed token is `~9–6` — U+007E, U+0039, **U+2013** (en dash), U+0036.
There is **no digit 1**. Gold reads `~9-16`.

**Is there enough evidence to decide which number the claim should assert? No.**

Searched the entire card for corroboration: the strings `9-16` and `~16` appear **nowhere**
else. Searched the entire gold register: `CLM-0031` is the only claim anywhere containing
`9-16`. So nothing offline supports either figure.

**Competing interpretations.**

| Reading | Consistent with | Problem |
|---|---|
| The card dropped a digit; gold's `9-16` is the publisher's intent | A range `9–16` is plausible for carrier delays; the en dash suggests a formatted range | Purely inferential — no source states it |
| The publisher wrote `9–6`; gold mis-transcribed it | Gold replaced the en dash with ASCII elsewhere too, consistent with casual normalisation | Then gold asserts a figure the card does not contain |

**Why not a quote repair.** A repair must silently pick a side in a numeric conflict the source
cannot resolve. Quoting the card adopts `9–6`, propagating a suspected typo as though it were
the publisher's stated figure; quoting gold preserves `9-16`, which the card does not contain.
Either choice would put an unverified number into the gold register.

**Why not KEEP.** Keeping gold preserves an unmatchable quote. That claim can never be scored,
so it silently depresses any future model's measured recall for a reason that has nothing to do
with the model.

**Why REANNOTATE rather than REMOVE.** The substantive assertion is *not* in dispute:
`B6 (JetBlue) and NK (Spirit) have the highest average delays` is documented verbatim, and
`testability` is already `ambiguous` with a note recording that the tilde value is not
checkable. Only the parenthetical magnitude is contested. Removing the claim would delete a
true assertion over a disputed aside.

**Recommended action.** An annotator should re-derive the claim from the publisher's README at
the revision the card already records — a real source that is simply not available offline —
and record the approximate figure with a `notes` entry flagging the disputed magnitude.

**Proposed quote:** none. Offering one would mean inventing evidence.

**Claim id and type:** retained if re-annotated; `class/group balance` with
`expected_value` `B6, NK highest mean arr_delay` is sound and should not change. **Decision: `REANNOTATE`. Confidence: high.**

---

## CLM-0076 — seven primary keys per company file

**Current claim.**

- Type: `column presence/types` · `expected_value`: `7 keys` · checker: `column_schema_check`
- `doc_location`: README.md, 'JSON Root Nodes' · `referenced_column`: 7 JSON keys
- Current quote: `Each company file contains a root object broken down into **7 primary keys**: ratios, peers, quarters, profit_loss, balance_sheet, cash_flows, share_holding_pattern`

**Documentation evidence.** Card `AYUSHKHAIRE/indian-stocks-...`, line 59:

```
Each company file contains a root object broken down into **7 primary keys**:
```

The seven names are documented **separately**, one per table row, lines 63–69:

```
L63  | `ratios`               | `Object` | ... |
L64  | `peers`                | `Object` | ... |
L65  | `quarters`             | `Object` | ... |
L66  | `profit_loss`          | `Object` | ... |
L67  | `balance_sheet`        | `Object` | ... |
L68  | `cash_flows`           | `Object` | ... |
L69  | `share_holding_pattern`| `Object` | ... |
```

**Does the claim assert the count, the enumeration, or both? The count.**

The claim's own recorded content settles it:

- `expected_value` is `7 keys` — a number
- `referenced_column` is `7 JSON keys` — a number

Neither carries a key name. By the register's own convention the seven names are seven
separate facts, and the register already records key-specific claims on this same card:
`CLM-0077` about `share_holding_pattern`, `CLM-0078` about `peers`. The enumeration in gold's
quote was elaboration beyond what the claim recorded.

**Proposed span.**

`Each company file contains a root object broken down into **7 primary keys**:` — card line 59, one contiguous line stating the count.

**Rejected alternatives.**

- **Concatenating L63–L69 into one quote.** Rejected outright: it is forbidden, and it
  fabricates a single documented unit that the card does not contain. Seven rows are not one
  span.
- **Seven separate claims (a SPLIT).** This is the correct route *if* an annotator decides the
  claim should assert the key set. It is out of scope here and blocked on the protocol 1.0
  amendment, so it is not proposed. Note that this reading is genuinely available, which is why
  confidence is medium rather than high.

**Can the claim keep its id, type and parameters?** Yes, unchanged: `CLM-0076`,
`column presence/types`, `expected_value` `7 keys`, `column_schema_check`,
`referenced_column` `7 JSON keys`.

**Why medium and not high confidence.** `column presence/types` is naturally *set*-shaped: a
checker for that type would typically verify **which** columns exist, and L59 alone says only
how many. If the intent is set verification, L59 is insufficient and the claim should instead
become seven per-key claims. That is a granularity judgement for the annotator, not a span
problem — and it is the same fork as the blocked SPLIT proposals. The quote proposed here is
faithful to what the claim *records*; an annotator who believes the claim records the set should
take the split route instead.

**Validation.** `require_verbatim_quote()` **PASS** against card line 59. **Decision: `REPAIR_QUOTE`. Confidence: medium.**

---

## Projected register reachability

Computed from the current `claims.csv` with protocol §5 semantics and the project's own
`normalise()`. **The matching algorithm was not altered.**

| Measure | Now | Projected |
|---|---:|---:|
| Raw reachable | 104/125 = 0.8320 | **106/125 = 0.8480** |
| MVP-eligible reachable | 91/106 = 0.8585 | **93/106 = 0.8774** |
| **MVP recall ceiling** | **0.8585** | **0.8774** |

Newly reachable: **2** (CLM-0011, CLM-0076).

`CLM-0031` is counted as **unreachable** in the projection, because `REANNOTATE` applies no
quote change: the claim stays exactly as it is until an annotator re-derives it. If that
reannotation produces a valid span, the ceiling rises by one further.

### These are register properties, not model metrics

The figures above describe **what the gold register makes reachable**. They are not model
scores, not extraction quality, and not a benchmark. A claim being unreachable says nothing
about any model's ability to extract it. Protocol §4's documented `106/125 = 0.848` and the
README's statement of it remain **unchanged**; reconciling them is deferred until every queue
is resolved.

## Remaining unresolved claims

After these decisions, **19 gold claims still cannot be matched by any model output**:

| Queue | Count | Status |
|---|---:|---|
| `REANNOTATE` (from this pass) | 1 | `CLM-0031` awaiting an annotator with the publisher's README |
| `NOT_CONTIGUOUS` | 9 | unmodified; need reannotation as one claim per card line |
| `SPLIT_CLAIM` | 6 | unmodified; blocked on a protocol 1.0 amendment |
| `REMOVE_UNREACHABLE` | 12 | still present; awaiting reannotation or removal |

```
REANNOTATE      CLM-0031
NOT_CONTIGUOUS  CLM-0012 CLM-0052 CLM-0053 CLM-0067 CLM-0071 CLM-0082 CLM-0099 CLM-0100 CLM-0101
SPLIT_CLAIM     CLM-0012 CLM-0052 CLM-0053 CLM-0067 CLM-0082 CLM-0100
REMOVE          CLM-0013 CLM-0022 CLM-0033 CLM-0034 CLM-0065 CLM-0066 CLM-0087 CLM-0091 CLM-0103 CLM-0105 CLM-0106 CLM-0125
```

## File integrity

| File | SHA-256 | Status |
|---|---|---|
| `pilot/annotations/claims.csv` | `5a928ac265b5d80c5a5e15bfa400ff7b23b6d4fb6e4aefaac099d6fa48e86303` | **unchanged** (read-only) |
| `pilot/datasets/registry.csv` | `df1581fb651b31635b99bc3b75f7aed8a0cfa14295f4e92af3189e25553d48f0` | unchanged |
| `evaluation/llm/extraction-results.json` | `e74543eb732504f3a01b11c3bfd9005b6de78940cc94778d1d96ec27bab82ada` | unchanged |
| `evaluation/llm/extraction-results.csv` | `eaa9bc9889f5f3f4b44c0b50ce70cb2d093fac32ff9c6470db197c4bfbeacee0` | unchanged |

## Verification

| Check | Result |
|---|---|
| `pytest` | 656 passed |
| `ruff check .` | all checks passed |
| `ruff format --check .` | 68 files already formatted |
| `pre-commit run --all-files` | all 9 hooks passed |
| Proposed spans validated by `require_verbatim_quote()` | 2/2 PASS |
| Live API calls | none |
| Credential requested, read, printed or used | none |
| TLS or provider code changed | none |
| `claims.csv` modified | no |
| Files created under `evaluation/llm/` | none |
| Committed or pushed | nothing |

## Recommendation

**Two of the three are safe to apply; one needs a source this environment does not have.**

- **`CLM-0011` and `CLM-0076`** are ready. Both spans were sliced from the card, both pass
  `require_verbatim_quote()`, both preserve the claim's recorded meaning, and neither changes
  the gold count.
- **`CLM-0031`** cannot be resolved from local evidence and should stay open. It needs either
  the publisher's README at the recorded revision, or an explicit decision that the publisher's
  `~9–6` is taken as authoritative.

Applying the two is worthwhile but does not unblock the definitive run on its own: 17 further
claims remain unreachable. The 6 `SPLIT_CLAIM` proposals remain the largest single lever and
still require the protocol 1.0 amendment.
