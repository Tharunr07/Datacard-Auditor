# Gold Register Finalisation Log

Audit trail for the Protocol 1.1 gold-register transformation, recorded at `HEAD 3680dcb`.

**This is an audit trail, not a model evaluation report.** No live LLM evaluation was performed.
No reachability figure below is a model score; every figure is a property of the register under
Protocol §5 text matching.

Every number in this document was recomputed from `pilot/annotations/claims.csv` and
`pilot/annotations/claims.split-manifest.csv` as they stand. Earlier projections in the decision
documents below are superseded wherever they differ; the measured register governs.

## 1. Purpose and scope

This log records the Protocol 1.1 transformation of the canonical gold register: the unit of
evaluation changed from one register row to the **atomic claim** (protocol §6.1–§6.3), twelve
aggregate parents were replaced by 146 atomic children, two quotes were repaired, five claims
were retyped to `documentation presence`, and one claim was removed. It exists because the
quote-repair notes in `claims.csv` reference it.

## 2. Starting register

The Phase 1 register held **125** manually annotated claims. The decisions applied here were
recorded in:

- `docs/gold-register-audit.md` — the original audit (64/125 reachable as stored);
- `docs/gold-register-repair-log.md`, `docs/gold-register-review-repair-log.md`,
  `docs/gold-register-single-span-repair-log.md` — the quote-repair passes;
- `docs/gold-register-ambiguous-resolution.md` and
  `pilot/annotations/claims.ambiguous-resolution.csv` — `CLM-0011` and `CLM-0076` repairs,
  `CLM-0031` reannotation decision;
- `docs/gold-register-noncontiguous-resolution.md` and
  `pilot/annotations/claims.noncontiguous-proposals.csv` — the six `SPLIT_CLAIM` decisions;
- `docs/gold-register-unreachable-resolution.md` and
  `pilot/annotations/claims.unreachable-resolution.csv` — the twelve unreachable-claim decisions;
- `docs/protocol-1.1-atomic-claims-amendment.md` — the Protocol 1.1 methodology;
- `docs/protocol-1.1-max-claims-resolution.md` — the advisory-cap analysis.

## 3. Approved quote repairs

Claim IDs, types and parameters are unchanged; only the quote span was repaired, and each repair
passes `require_verbatim_quote()` against its pinned card.

| Claim | Type | Previous quote | Repaired quote |
|---|---|---|---|
| `CLM-0011` | `row count` (`4898`) | `splits: - name: white / num_examples: 4898` | `- name: white num_bytes: 470208 num_examples: 4898` |
| `CLM-0076` | `column presence/types` (`7 keys`) | `Each company file contains a root object broken down into **7 primary keys**: ratios, peers, quarters, profit_loss, balance_sheet, cash_flows, share_holding_pattern` | `Each company file contains a root object broken down into **7 primary keys**:` |

Meaning is preserved in both cases: `CLM-0011` asserts the white split's example count, and
`CLM-0076` asserts the count of seven root keys, not the enumeration of their names (which the
card documents in separate rows and the register records separately as `CLM-0077`/`CLM-0078`).

## 4. Documentation-presence reannotations

Five stub-card claims were retyped from `non-mvp (outside MVP taxonomy)` to the Phase-2
`documentation presence` type, with the card's verbatim body as the quote. No registry-only
row/column or file counts were carried over.

| Claim | Dataset | Quote |
|---|---|---|
| `CLM-0022` | `supersam7/bike_sharing` | `license: mit` + three tags |
| `CLM-0033` | `sanjaycusat/telco-customer-churn3` | `license: apache-2.0` |
| `CLM-0034` | `d0r1h/customer_churn` | `license: apache-2.0` |
| `CLM-0087` | `clement520/LoanDefault-zh` | `license: apache-2.0` |
| `CLM-0125` | `DElmazi/Student_Performance` | full frontmatter body |

These remain **non-MVP**: `documentation presence` is a `NEW_TYPES` member, not one of the seven
MVP types, and no checker is implemented for it (`applicable_checker` is
`none (no checker implemented)`). They were deliberately **not** forced into
`column presence/types` or any MVP category — doing so would assert a schema the cards do not
document. They can only ever receive a `CANNOT_VERIFY` verdict.

## 5. Approved removal

`CLM-0103` was removed. Its quote asserted the card body was "almost entirely unreadable
mojibake" with "the BibTeX block intact". Measured against the pinned card:

- the card decodes as valid UTF-8 with 0 `U+FFFD` replacement characters and 0 mojibake
  sequences;
- it contains 493 CJK ideographs of readable prose and 13 intact typed column rows;
- the string `BibTeX` does not occur anywhere in the card.

The premise is false, and nothing is lost: `CLM-0102` on the same dataset already records the
`ISO 8601 UTC` fact from that intact row and validates today. A claim asserting unverifiable
corruption must not stay in the register.

## 6. Atomic split decisions

Twelve aggregate parents were replaced by **146** atomic children (net **+134**). Every child
quote was located in its pinned card — not reconstructed — and passes `require_verbatim_quote()`.
Every child is independently verifiable; no child quote is nested inside a sibling's; all child
quotes in a group are distinct spans.

| Parent | Dataset | Children | Source of the child spans |
|---|---|---:|---|
| `CLM-0012` | `codesignal/wine-quality` | 12 | proposal file |
| `CLM-0013` | `moritzrengert1/wildfire_global` | 11 | card rows |
| `CLM-0052` | `dhyann2815/india-crop-yield-prediction` | 10 | proposal file |
| `CLM-0053` | `dhyann2815/india-crop-yield-prediction` | 6 | proposal file |
| `CLM-0065` | `AkshayKarthick/india-weather-air-quality` | 14 | card rows |
| `CLM-0066` | `AkshayKarthick/india-weather-air-quality` | 19 | card rows |
| `CLM-0067` | `AkshayKarthick/india-weather-air-quality` | 6 | proposal file |
| `CLM-0082` | `inGeniia/german-credit-risk_credit-scoring_mlp` | 10 | proposal file |
| `CLM-0091` | `SAMPOQ/supply-chain-10k` | 9 | card rows |
| `CLM-0100` | `ddzyx/european-football-matches-top5` | 13 | proposal file |
| `CLM-0105` | `nezahatkorkmaz/heart-disease-dataset` | 14 | card rows |
| `CLM-0106` | `nezahatkorkmaz/heart-disease-dataset` | 22 | card rows |
| **Total** | | **146** | |

Six parents came from `claims.noncontiguous-proposals.csv` (`SPLIT_CLAIM`), six from
`claims.unreachable-resolution.csv` (Group B). The Chinese card's children preserve its actual
readable characters; it was not reclassified as corrupted for annotation purposes. `CLM-0067`
received the same treatment as `CLM-0065`/`CLM-0066` on its card, consistent with the earlier
split precedent. The previously approved `CLM-0012/0052/0053/0082/0100` splits were applied with
the same one-unit-per-span rule.

**No aggregate parent remains as a scored claim.** All twelve parent IDs are absent from the
register; each appears exactly once as a `parent_claim_id`.

### Lineage convention actually implemented

- Children continue the `CLM-nnnn` sequence as `CLM-0126` … `CLM-0271`: parents ascending by
  `claim_id`, children in card order within each parent.
- Every child row carries a `parent_claim_id` column naming exactly one parent.
- No existing claim ID was reassigned or reused; a child is never itself a parent.
- The full parent→child map, per-child assertion, source quote, type, parameters and validation
  result live in `pilot/annotations/claims.split-manifest.csv` (146 rows).
- Retained Phase 1 annotation sections for the parents are annotated in the per-dataset
  `pilot/annotations/*.md` files as superseded; the manifest, not the narrative, is the lineage
  of record.

## 7. Cap derivation and prompt version

| Prompt version | `DEFAULT_MAX_CLAIMS` | Status |
|---|---:|---|
| `extract-v1` | 25 | historical |
| `extract-v2` | 52 | superseded, never used for a recorded run |
| `extract-v3` | **57** | current |

Derivation, measured from the register as applied:

```
largest per-card atomic gold count            52   (register-derived)
explicit engineering margin                    5   (judgment — NOT a register fact)
DEFAULT_MAX_CLAIMS                         52 + 5 = 57
```

The 52 belongs to `AkshayKarthick/india-weather-air-quality`
(`16 − 3 + 14 + 19 + 6`). The **+5 margin is engineering judgment**, not a register fact, and
must never be reported as one. The advisory cap is unenforced — no parser, validator or scorer
reads it — and each transition changed only that number, verified structurally by
`test_only_the_cap_line_differs_from_a_lower_cap`. Because the rendered prompt text differs,
results under different prompt versions **must not be presented as directly comparable** without
qualifying the version change.

## 8. Current register audit

Measured from the canonical register with the project's own validation. **These are register
audits, not model scores.**

| Measure | Count | Fraction |
|---|---:|---:|
| Total scored claims | 258 | — |
| MVP claims | 240 | — |
| non-MVP claims (13 legacy + 5 `documentation presence`) | 18 | — |
| Atomic children | 146 | — |
| Split parents remaining as scored claims | 0 | — |
| Split expansion | +134 | — |
| Reachable claims | 258/258 | 1.0000 |
| Reachable MVP claims | 240/240 | 1.0000 |
| Unresolved claims | 0 | — |

Per-dataset gold counts: AkshayKarthick 52, nezahatkorkmaz 46, dhyann2815 27, SAMPOQ 20,
moritzrengert1 19, ddzyx 15, codesignal 14, inGeniia 14, avihayamor 10, skrishna 10, AYUSHKHAIRE
8, scikit-learn/iris 6, affnanation 6, scikit-learn/adult-census-income 3, khoaguin 3, and five
datasets with 1 each. Largest per-card count is 52, so `DEFAULT_MAX_CLAIMS = 57` clears it with
the recorded margin of 5.

Earlier projections (207 claims, `180/189` MVP) assumed six splits and are superseded by these
measured figures.

## 9. Resolved CLM-0031

`CLM-0031` (`avihayamor/US_flight-delay-2024`, `class/group balance`, `ambiguous`) asserted that
B6 and NK have the highest average delays, with a parenthetical magnitude on which the sources
disagreed: the pinned card read `~9–6` (U+2013, no digit 1) while gold read `~9-16`.

Resolution, per `docs/clm-0031-evidence-review.md`: the publisher README was retrieved at the
exact pinned revision `12f59eedda47052143417d72a04c142b9805e4f1` (ordinary HTTPS, full TLS
verification, no credential) and is byte-identical to the card body. The source reads `~9–6`;
`9-16` occurs nowhere in it. The card transcription is therefore faithful and gold's quote was
the mis-transcription — **not** the reverse. No digit was inferred: the repair adopts the
source's wording exactly.

Applied disposition: **`REPAIR_QUOTE`** — the quote is now the verbatim source span
`**Insight:** B6 (JetBlue) and NK (Spirit) have the highest average delays (~9–6 minutes
late).` ID, type, testability and parameters are unchanged, and it passes
`require_verbatim_quote()` against the pinned card. The `notes` field retains its original
wording as the history of the dispute.

## 10. Freeze and benchmark status

**The register is FROZEN.** All 258 claims validate, all quotes match, lineage is complete, and
no claim is unresolved. This is a gold-register freeze, not an evaluation result — no model has
been run and no score is reported.

**The definitive `extract-v3` benchmark is unblocked**, subject to the preflight checklist in
`docs/extract-v3-benchmark-preflight.md` (notably its freeze conditions, which are now met).
No live LLM evaluation was performed during this task.

## 11. Integrity and validation

Verified SHA-256 hashes (recomputed, not assumed):

| File | SHA-256 |
|---|---|
| `pilot/annotations/claims.csv` | `0C9A6454CF6B0A85C9FE2A591FF05BA049E6CC63F74A467C6CD04EED65F79B44` |
| `pilot/annotations/claims.split-manifest.csv` | `5E7AF859CFF3280FFAD2DC916DA55CBA09DA40DD0AF498E219F057E9970B610B` |
| `pilot/datasets/registry.csv` | `DF1581FB651B31635B99BC3B75F7AED8A0CFA14295F4E92AF3189E25553D48F0` |
| `evaluation/llm/extraction-results.json` | `E74543EB732504F3A01B11C3BFD9005B6DE78940CC94778D1D96EC27BAB82ADA` |
| `evaluation/llm/extraction-results.csv` | `EAA9BC9889F5F3F4B44C0B50CE70CB2D093FAC32FF9C6470DB197C4BFBEACEE0` |

Suite results: `pytest` 721 passed; `ruff check .` clean; `ruff format --check .` clean; all 9
`pre-commit` hooks passed. Dry-run evaluations run inside the test suite only; no live model was
called and no credential was read.

## 12. Change history

Applied in this finalisation (all previously recorded as decisions in the documents of §2):

- two quote repairs (`CLM-0011`, `CLM-0076`);
- five `documentation presence` reannotations;
- one removal (`CLM-0103`);
- twelve atomic splits (146 children, 12 parents removed);
- `DEFAULT_MAX_CLAIMS` 52 → 57 with `PROMPT_VERSION` `extract-v2` → `extract-v3`;
- `CLM-0031` quote repaired to the pinned-source span (`~9–6`), resolving the sole open claim;
- this log.

Register frozen at `claims.csv` `0C9A6454…65F79B44`, verified by the re-audit above.

**No commit or push was performed.** All changes remain in the working tree.
