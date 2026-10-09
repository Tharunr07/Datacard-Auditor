# CLM-0031 Evidence Review

Source retrieval and evidence review for the unresolved `CLM-0031` claim, at `HEAD 3680dcb`.

**No live LLM evaluation was performed. No credential was accessed, read, printed or used. No
network access beyond the single documented retrieval below. `claims.csv` was not modified.**

## 1. The dispute

`CLM-0031` (`avihayamor/US_flight-delay-2024`, `class/group balance`, `ambiguous`) asserts that
B6 and NK have the highest average delays, with a parenthetical magnitude on which the sources
disagree:

| Source | Wording |
|---|---|
| Pinned card (`pilot/cards/avihayamor__US_flight-delay-2024.md:100`) | `~9–6` — tilde, `9`, U+2013 en dash, `6`, no digit `1` |
| Gold quote (`CLM-0031`) | `~9-16` — tilde, `9`, U+002D hyphen, `16` |

The strings `9-16` and `~16` occur nowhere in the card, the annotation record, or the oracle
results except as gold's own quote.

## 2. Retrieval authorisation and method

Retrieval was both permitted and available:

- **Policy.** The project's own records establish unauthenticated public-Hugging Face access as
  the approved route: all 20 registry rows are public and ungated (`docs/provenance.md`), and
  "no Hugging Face token is required" (`docs/downloading-pilot-datasets.md` §1). No project
  document prohibits fetching a public README; the test suite's no-network rule constrains tests,
  not evidence gathering.
- **Method.** One ordinary HTTPS `GET` with full TLS verification — no credential, no TLS bypass,
  no access-control circumvention — to the revision-pinned file URL:
  `https://huggingface.co/datasets/avihayamor/US_flight-delay-2024/resolve/12f59eedda47052143417d72a04c142b9805e4f1/README.md`
- **Result.** HTTP 200, `text/plain`, 4786 bytes.

## 3. Preserved source

| Item | Value |
|---|---|
| Dataset | `avihayamor/US_flight-delay-2024` |
| Pinned revision | `12f59eedda47052143417d72a04c142b9805e4f1` (registry `dataset_revision` and `documentation_revision`) |
| URL | `https://huggingface.co/datasets/avihayamor/US_flight-delay-2024/resolve/12f59eed…/README.md` |
| Retrieval date | 2026-10-09T12:03:49Z |
| Preserved at | `pilot/datasets/raw/avihayamor__US_flight-delay-2024/README.12f59eedda47052143417d72a04c142b9805e4f1.md` (gitignored raw-evidence area, alongside the dataset's other local artifacts) |
| SHA-256 | `1EE89F2F40583825A31803E7BDEF97B6F89134EEFE21CBB0ECBFC9776A4B9EF7` |
| Size | 4786 bytes, 123 lines |

## 4. Comparison

The retrieved README's Insight line (line 75) is **byte-identical** to the card's line 100:

```
**Insight:** B6 (JetBlue) and NK (Spirit) have the highest average delays (~9–6 minutes late).
```

Codepoints of the disputed span in both: `U+007E U+0039 U+2013 U+0036` (`~`, `9`, en dash,
`6`). Gold's span is `U+007E U+0039 U+002D U+0031 U+0036` (`~`, `9`, hyphen, `1`, `6`).

Further, the retrieved file as a whole is **byte-identical to the card body** (4786 bytes each,
mutual containment verified). The card transcription is therefore a faithful copy of the pinned
source — the discrepancy lies in gold's quote, not in the card.

This establishes the source wording **without inference**: the publisher wrote `~9–6`. Whether
the publisher *meant* `9–16` (a plausible typo, since `9–6` is a descending range) cannot be
established from any available source and was not inferred.

## 5. Limitations

- The retrieved README is **evidence for annotation, not a substitute for the card**. The model
  input remains `pilot/cards/avihayamor__US_flight-delay-2024.md`; the README was consulted only
  to adjudicate the transcription dispute.
- The evidence settles the *wording* (`~9–6`), not the *intent* behind it. A `~9–6` range is
  odd enough to suspect a publisher typo, but correcting a suspected typo would be inference,
  which is forbidden. The claim's `ambiguous` testability and its note ("not a checkable value")
  already record that the magnitude is not checkable, so the dispute does not change
  checkability either way.
- Revision identity was verified by requesting the exact pinned SHA in the URL path and by
  byte-comparison with the card; no content drift is possible between the two for this line.

## 6. Recommended disposition

**`REPAIR_QUOTE`** to the verbatim source span:

```
**Insight:** B6 (JetBlue) and NK (Spirit) have the highest average delays (~9–6 minutes late).
```

Type (`class/group balance`), testability (`ambiguous`), parameters, and `doc_location` stay as
recorded. `REMOVE` is rejected: the ranking assertion (B6/NK highest) is documented verbatim in
the source and is not in dispute. `KEEP` is rejected: the current quote matches no source text
and counts unfairly against any model.

Application is **deferred, not declined**: the repair changes an asserted number and therefore
belongs to the freeze task as its own audited register edit with re-audit, rather than being
folded into this evidence-review task. `claims.csv` is unchanged by this task.

*Update: the repair was subsequently applied in the freeze task — `CLM-0031`'s quote is now the
verbatim source span above, recorded in `docs/gold-register-finalisation-log.md` §9, and the
register is frozen.*

## 7. Freeze status

The register is still **not frozen** and the definitive `extract-v3` benchmark stays blocked —
but the blocker is now reduced to applying the recommended repair and re-auditing, rather than to
missing evidence. The evidence itself is complete.
