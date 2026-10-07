---
annotation_id: CLM-0000
dataset_name: <exact name as in pilot/datasets/registry.csv>
platform: <huggingface | kaggle>
card_path: pilot/cards/<dataset-slug>.md
claim_id: CLM-0000
claim_location: <card section, e.g. "## Composition / paragraph 2">
claim_type: <composition | demographics | licensing | provenance | collection_method |
  intended_use | quality | maintenance | privacy | compliance | other>
claim_kind: <quantitative | qualitative | boolean>
verdict: <supported | partially_supported | unsupported | unverifiable | stale>
confidence: <high | medium | low>
annotator: <name or handle>
annotated_date: <YYYY-MM-DD>
linked_findings: [<FND-0000, or empty list>]
---

<!--
Copy this file to pilot/annotations/<dataset-slug>.<claim-id>.md and replace every
placeholder. Delete this comment block before committing.

Phase 1 annotations are made by hand. No automated checker or LLM produces them yet,
so `evidence` below must be something a human actually retrieved and can reproduce.
-->

# Claim CLM-0000

## Claim

<Verbatim quote from the card. Do not paraphrase — if the card's wording matters to the
audit, the quote is the record. If the card makes no explicit claim, state that instead.>

## Where it appears

- **Card:** `pilot/cards/<dataset-slug>.md`
- **Section:** <section heading>
- **Dataset revision audited:** <SHA / version from registry>
- **Documentation revision audited:** <SHA / date from registry>

## Evidence

- **Source URL:** <absolute https:// URL actually visited>
- **Retrieved on:** <YYYY-MM-DD>
- **Quote:** <verbatim supporting or contradicting text from that source>
- **Method:** <how it was checked — row count on a downloaded file, comparison of two doc
  pages, reading a license file, etc.>

## Reasoning

<How the evidence maps to the claim. State the inference explicitly, and flag any step
that rests on assumption rather than observation.>

## Verdict rationale

<Why this verdict and not an adjacent one. For `partially_supported`, name the part that
holds and the part that does not. For `unverifiable`, name what would be needed to verify.>

## Notes

<Edge cases, conflicting sources, or follow-up. Empty is fine.>
