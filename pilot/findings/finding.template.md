---
finding_id: FND-0000
dataset_name: <exact name as in pilot/datasets/registry.csv>
platform: <huggingface | kaggle>
card_path: pilot/cards/<dataset-slug>.md
title: <one line, specific>
category: <license | revision_pinning | documentation_gap | unverifiable_claim |
  schema_documentation | privacy | provenance | reproducibility | maintenance | other>
severity: <critical | high | medium | low | info>
source: <manual_review | annotation_review>
status: <open | accepted | fixed | wont_fix>
opened_date: <YYYY-MM-DD>
resolved_date: <null | YYYY-MM-DD>
owner: <name or handle>
linked_claims: [<CLM-0000, or empty list>]
---

<!--
Copy this file to pilot/findings/<FND-id>__<short-slug>.md and replace every placeholder.
Delete this comment block before committing.

A finding records a defect in the card or its documentation — not a judgement about the
dataset's usefulness. "The card omits the collection date" is a finding. "The dataset is
low quality" is not.
-->

# FND-0000: <title>

## Summary

<What is wrong, in two or three sentences. Name the specific missing, stale, or
contradicted item.>

## Location

- **Artifact:** <card section, registry row, or documentation URL>
- **Observed at revision:** <dataset revision / documentation revision>

## Evidence

- **Source URL:** <absolute https:// URL>
- **Retrieved on:** <YYYY-MM-DD>
- **Quote or observation:** <verbatim text, or the exact check performed and its result>

## Impact

<Who is misled, and how. Consider a reader deciding whether the dataset is fit for a
specific purpose, redistributable, or safe for data containing people.>

## Recommended action

<A concrete, checkable remedy — "add the collection window to the Composition section",
not "improve documentation". Note which party can act: card maintainer, platform, or auditor.>

## Resolution log

| Date | Change | By |
|------|--------|----|
| <YYYY-MM-DD> | <what was done, or why deferred> | <name> |

<!-- Add a row per state change. Keep the entry, don't overwrite it. -->
