# LLM evaluation status

**Status: infrastructure-limited. The unchanged 19-card primary evaluation cannot complete on
the current provider quota.**

Last live run: Groq, `openai/gpt-oss-120b`, prompt `extract-v1`, protocol `1.0`,
generation `gen-v1` (`max_output_tokens=16384`), transport `transport-v1`
(`min_request_interval_seconds=60.0`, Retry-After backoff enabled).
Elapsed 2,566s (42.8 min). Coverage 7 of 19 cards; 12 failed.

## 1. Minute-window throttling worked

`transport-v1` eliminated the per-minute token (TPM 8,000) failure mode: **minute-window 429s
fell from 7 to 0.**

Client-side request pacing, which `Retry-After` backoff could not do on its own, kept every card
inside the provider's rolling minute window. Backoff remains reactive and unchanged; pacing is
proactive and applies to every outgoing request including retries.

Truncation is also resolved: **0 malformed or truncated outputs**, after 2 in the earlier
4,000-token run.

## 2. Daily token quota prevented full coverage

The binding constraint is now the provider's **200,000 tokens/day (TPD)** limit, not the minute
window.

| Failure | Count |
|---|---:|
| Daily-quota 429 | 6 |
| HTTP 413 (single request over the per-request cap) | 1 |
| QuoteNotFoundError | 3 |
| CompoundClaimError | 1 |
| Corrupted-documentation refusal (expected) | 1 |
| Minute-window 429 | 0 |
| Malformed / truncated output | 0 |

The provider asked for waits of 41m, 11m, 10m and 2m. The backoff cap is 75s, so those waits
could never be satisfied: six cards exhausted their attempts against a ceiling pacing cannot
address.

At ~2,900-token prompts and up to 5,000-token completions, one run consumes most of a 200,000-token
daily budget. Even with perfect pacing this allows roughly **one full-coverage run per day**.

## 3. Current metrics are infrastructure-limited, not model capability

The quality figures from this run describe a throttled, quota-truncated sample and **must not be
reported as a measurement of the model's extraction ability**:

- 7 of 19 cards completed; only 6 produced any claims.
- One claim type accounts for 54 of 77 extractions with zero matches.
- 124 of 125 gold claims went unmatched, most of them in cards that never completed.

A metric computed over 6 productive cards, with 76 false positives against 1 match, reflects
coverage and quote-alignment between the model and the Phase 1 annotation conventions. It is not
evidence about what the model can extract.

Raw figures are preserved unedited in `evaluation/llm/extraction-results.json`, alongside the
`protocol`, `generation_configuration` and `transport_configuration` blocks that make the run
reproducible. No credential appears in either artifact.

## 4. A higher provider quota or tier is required

The primary evaluation set stays at 19 cards. Reaching 19/19 without altering the experiment
requires more provider quota, not more code. The viable options are:

- **a higher Groq tier** with a larger daily token allowance;
- **a smaller-output model** that fits the daily budget within one run;
- **an explicitly narrowed card set**, which would change the experiment's scope and must be
  recorded as such rather than presented as the primary evaluation.

Throttling, prompt, model, generation settings, taxonomy, gold claims, matching rules, checkers
and verdict mapping are unchanged and are not proposed for change.
