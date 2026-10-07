# Pilot cards

One Markdown data card per dataset in the pilot, transcribed from the dataset's published
documentation.

- **Naming:** `<dataset-slug>.md`, where the slug matches the `card_path` recorded in
  `pilot/annotations/` and `pilot/findings/`. Example pattern: `adult-census-income.md`.
- **Transcription only.** The card records what the publisher claims. Auditor judgement
  belongs in `pilot/annotations/`; defects belong in `pilot/findings/`. Keeping these
  separate is what makes a finding traceable to a specific claim.
- Pin the card to a dataset revision and a documentation revision. A card read from
  `main` is not a stable artifact.
- Record access limits (gated, login required, API-only, rate-limited) rather than guessing
  at content behind them.

**Target: 20 cards. Current count: 0.**

The 20 datasets are selected and recorded in `../datasets/registry.csv` — see
`../datasets/provenance.md` for how each was verified. Transcribing their cards is the next
step. Candidate domains span multiple areas, drawn from Hugging Face, with a few
India-specific datasets. No card content is pre-filled; transcription requires reading each
source.
