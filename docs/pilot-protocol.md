# Pilot protocol

Ground rules for the Phase 1 pilot: 20 public tabular datasets, transcribed into cards,
annotated claim by claim, with defects recorded as findings.

## Layout

```
pilot/
  cards/         one transcribed card per dataset
  datasets/      registry.csv (one row per dataset) + registry.schema.md
  annotations/   per-claim verdicts, from claim-annotation.template.md
  findings/      per-defect records, from finding.template.md
docs/            this file and pilot-level notes
```

## The one rule that matters

**Do not invent dataset information.** Every value must be traceable to a URL someone
actually opened on a recorded date. If a field cannot be confirmed, write `UNKNOWN`,
`UNVERIFIED`, `UNVERSIONED`, `UNDATED`, or `N/A` (defined in `registry.schema.md`) — never
a plausible guess.

This is the whole point of the pilot. An auditor that fills gaps with reasonable-sounding
values is worse than one that reports gaps, because the guess becomes indistinguishable
from a real reading. A correct `UNVERIFIED` is a successful audit result.

## Separation of concerns

Three artifact types, three jobs:

| Artifact | Contains | Never contains |
|----------|----------|-----------------|
| Card | What the publisher claims | Auditor opinion |
| Annotation | Whether a specific claim holds, and the evidence | Judgement about dataset usefulness |
| Finding | A specific defect, with impact and remedy | General impressions |

Keeping these apart is what lets a later phase (deterministic checkers, LLM review) reuse
the pilot as ground truth. If a finding cannot be traced to a card location and a quote,
it is not ready to be recorded.

## Scope limits for Phase 1

Out of scope by instruction, and not started: the LLM auditor, deterministic checkers,
the web app, the browser extension.

Consequence: every annotation and finding in the pilot is produced by a human reading
sources. `source:` on a finding is `manual_review` or `annotation_review` only. If a
Phase 1 artifact ever claims to come from an automated check, it is wrong.

## Workflow

1. Select a dataset; confirm it is tabular and publicly documented.
2. Fill one `registry.csv` row from the source. Unconfirmed fields get a sentinel.
3. Transcribe the card into `pilot/cards/<slug>.md`, pinned to both revisions.
4. For each material claim in the card, write an annotation with evidence.
5. Record each defect as a finding, cross-linked to the annotation that surfaced it.

Steps 4 and 5 are the pilot's real output. Steps 1–3 are setup.

## Current status

| Artifact | Count |
|----------|-------|
| Registry rows | **20** of 20 (all Hugging Face; Kaggle outstanding) |
| Cards transcribed | 0 of 20 |
| Annotations | 0 |
| Findings | 0 |

Dataset selection is complete and every registry field was read from the Hugging Face API;
see `../pilot/datasets/provenance.md`. Step 1 of the workflow is done, step 2 is done for
these 20 rows. Steps 3–5 — card transcription, claim annotation, findings — have not begun.

Downloading the datasets is automated: see `downloading-pilot-datasets.md`.
