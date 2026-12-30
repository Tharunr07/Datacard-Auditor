# Provisional evaluation results

> **Provisional: no person has checked these labels. A script made them, so the figures show how often the tool agrees with that script. They are not a measured accuracy.**

DataCard Auditor agreed with the script on **130 of 134 claims (97.0%)**. The 95% interval, which allows for claims coming from the same dataset, is 91.1% to 100.0%.

| | All claims (134) | Column claims (108) | Other claims a checker can test (10) |
|---|---:|---:|---:|
| DataCard Auditor | 97.0% | 98.1% | 80.0% |
| Always answering Confirmed | 85.8% | 100.0% | 70.0% |
| Always giving the most common label | 85.8% | 100.0% | 70.0% |

Of the 3 claims labelled as contradicted, it found 2. It called 2 claims contradicted, and 2 of those calls match the label.

## What this does and does not show

- A person still has to check a random 40 of these labels. The result after that check replaces this one.
- An AI coding tool (opencode-agent) also judged these claims. It agreed with the script's label on 97.8% of 134. It could read this repository, so it may have seen the labels. This is a second machine opinion, not a review.
- 124 of the benchmark's claims are left out. They were flagged as unclear or had a known problem, and no person has settled them. The scored claims are the easier ones, so the score may be higher than on the full set.
- 108 of the scored claims are about columns. Always answering Confirmed does at least as well as the tool on those, so they say little about its skill.
- The checkers were built using these same datasets. The score does not show how the tool does on new ones.
- The comparison with asking an LLM directly has not been run.

## By claim type

| Claim type | Correct |
|---|---:|
| column presence/types | 106 of 108 |
| non-mvp (outside MVP taxonomy) | 11 of 11 |
| all other types together | 13 of 15 |

Run started 2026-12-28T08:44:03+00:00 on benchmark `v1.2-provisional`.
