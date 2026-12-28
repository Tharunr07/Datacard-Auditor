# Benchmark v1.1-corrected (Priority 4)

## Status

**The 258 expected verdicts are provisional.** A script produced them and no person has reviewed them yet, so they must not be used to report accuracy. The review is prepared in `evaluation/benchmark/human-review-v1.1/`.

This document records the creation of a corrected benchmark version and an independent expected-verdict annotation pass. **No benchmark evaluation was run.** No checker outputs were compared with human labels. No frozen benchmark file was modified.

## Original benchmark (preserved, frozen)

The original/frozen benchmark is the Protocol 1.1 pilot benchmark recorded in `docs/gold-register-finalisation-log.md`.

| File | SHA-256 (verified) |
|---|---|
| `pilot/annotations/claims.csv` | `0c9a6454cf6b0a85c9fe2a591ff05ba049e6cc63f74a467c6cd04eed65f79b44` |
| `pilot/annotations/claims.split-manifest.csv` | `5e7af859cff3280ffad2dc916da55cba09da40dd0af498e219f057e9970b610b` |
| `pilot/datasets/registry.csv` | `df1581fb651b31635b99bc3b75f7aed8a0cfa14295f4e92af3189e25553d48f0` |
| `evaluation/llm/extraction-results.json` | `e74543eb732504f3a01b11c3bfd9005b6de78940cc94778d1d96ec27bab82ada` |
| `evaluation/llm/extraction-results.csv` | `eaa9bc9889f5f3f4b44c0b50ce70cb2d093fac32ff9c6470db197c4bfbeacee0` |
| `evaluation/oracle/results.json` | `78f2a7715411f024059d10458ed7ce93575d000509cf5f27b47560968d0a6d04` |
| `evaluation/oracle/results.csv` | `ade450fa2437f21d791c11d3d6cbdc7690294c74b06cc1afd2735184ab54f171` |

The frozen register contains 258 claim rows (header + 258 = 259 lines) and is the post-Protocol-1.1 atomic register. It was not modified.

## New corrected benchmark version

Version: `v1.1-corrected`

Location: `evaluation/benchmark/v1.1-corrected/`

Files created:

- `claims.corrected.csv` ? corrected copy of the frozen register (same claim IDs preserved). SHA-256 recorded in `manifest.json`.
- `corrections.csv` ? every candidate correction, including reviewed-but-not-applied candidates.
- `expected-verdicts.annotation.csv` ? independent expected-verdict annotations for every claim.
- `review-queue.csv` ? claims requiring manual/second review.
- `build_expected_verdicts.py` ? the evidence-gathering script used to produce annotations (no checker imports, no checker outputs).
- `manifest.json` ? hashes/provenance for the new version and the original frozen inputs.

The corrected version is traceable to the original by `manifest.json` (`based_on` hashes) and by `corrections.csv`.

## Corrections

Candidate corrections inspected: 13 (2 accepted, 11 reviewed-not-applied).

### Accepted corrections (2)

| ID | Claim | Field | Original | Corrected | Reason |
|---|---|---|---|---|---|
| COR-0001 | CLM-0023 (`avihayamor/US_flight-delay-2024`, row count) | `expected_value` | `100000 rows; 35 columns` | `100000` | Malformed bundled value: row-count claim included column-count text belonging to split sibling CLM-0024. The atomic row-count expectation is 100000 rows only. |
| COR-0002 | CLM-0024 (`avihayamor/US_flight-delay-2024`, column presence/types) | `referenced_column` | `35 named columns` | `` (empty) | Malformed column field: quote states a column count but names no columns; "35 named columns" is free text that incorrectly implies named columns were listed. |

No correction was made to improve system performance. CLM-0023's corrected expected value remains `100000` (the value stated by the documentation), even though the materialized local dataset contains 10,000 rows; this mismatch is captured by the expected-verdict annotation, not by altering the reference answer.

### Reviewed but not applied (11)

CLM-0146, CLM-0170, CLM-0178, CLM-0192, CLM-0193, CLM-0196, CLM-0238, CLM-0242, CLM-0246, CLM-0248, CLM-0249.

These column presence/types claims store prose descriptions (or category/value enumerations) in `expected_value` rather than an explicit data type token. They were flagged as candidates because the expected field is not a type. They were **not** applied because the same pattern appears elsewhere in the frozen register and changing only these would alter semantics inconsistently. They remain visible in `corrections.csv` with `status=reviewed_not_applied`.

## Independent expected-verdict annotation

### Procedure

- Source register: `evaluation/benchmark/v1.1-corrected/claims.corrected.csv` (corrected copy; frozen original unchanged).
- Evidence source: actual local materialized datasets under `pilot/datasets/raw/<slug>` (HF `save_to_disk` Arrow data), plus claim metadata/quote/expected value.
- The annotation script (`build_expected_verdicts.py`) **does not import `datacard_auditor.checkers`** and **does not read** `pilot/checks/*` or `evaluation/oracle/results.*` or any checker verdict output.
- The script computes evidence directly (row counts, column presence, null counts, duplicate row counts, date min/max, numeric min/max) and applies explicit conservative rules.
- Where evidence could not be confidently adjudicated, the claim was labeled `AMBIGUOUS` or `CANNOT_VERIFY` and `review_required=yes`.
- This is an agent-produced, evidence-based annotation pass. It is independent of checker outputs, but it is not a substitute for human second review; the review queue records items needing manual review.

### Allowed labels

- `CONFIRMED` ? evidence from the actual dataset supports the claim's expected value.
- `CONTRADICTED` ? evidence from the actual dataset contradicts the claim's expected value.
- `AMBIGUOUS` ? the claim/expectation is underspecified, approximate, interpretive, or cannot be mapped to a single deterministic check.
- `CANNOT_VERIFY` ? the claim cannot be verified from available dataset evidence (missing local materialization, non-dataset claim type, or no concrete check).

### How AMBIGUOUS vs CANNOT_VERIFY were distinguished

- `AMBIGUOUS`: data is available but the claim text/expectation is not concretely decidable (approximate/ranged count, category-balance interpretation, descriptive value-range semantics, intentional-duplicate claim where intent is not in data).
- `CANNOT_VERIFY`: data/evidence needed for verification is unavailable or the claim is outside deterministic dataset verification (missing local raw dataset, non-MVP/documentation-only claim, cannot-verify testability).

### Annotation counts

Total claims annotated: 258

| Expected verdict | Count |
|---|---:|
| CONFIRMED | 118 |
| CONTRADICTED | 38 |
| AMBIGUOUS | 58 |
| CANNOT_VERIFY | 44 |

Claims requiring review (`review_required=yes`): 86.

Review queue: `evaluation/benchmark/v1.1-corrected/review-queue.csv` (86 rows). Second-review fields are present (`second_reviewer`, `second_review_status`, `second_review_notes`) and initialized as pending.

## Dataset split/file selection (source of truth)

The existing loader (`src/datacard_auditor/checkers/table_io.py`) loads `pilot/datasets/raw/<slug>` via Hugging Face `load_from_disk`, concatenates all materialized splits, and keeps split labels. It supports only the default/local materialized config.

For this annotation pass:

- Source of truth per claim: local materialized HF dataset directory `pilot/datasets/raw/<slug>` (all materialized Arrow splits concatenated).
- No frozen claim row specifies `config` or `split` (all empty).
- The annotation records the concrete source path and split names observed per claim (`source_of_truth`, `evidence_ref`).
- No splits/files were silently combined beyond the same rule already used by the existing loader (all materialized splits). No network fetch was performed.
- Missing local materializations: `AYUSHKHAIRE/indian-stocks-comprehensive-fundamentals-dataset` and `moritzrengert1/wildfire_global` are not present under `pilot/datasets/raw/`. Claims for these datasets were annotated `CANNOT_VERIFY` with `review_required=yes` because the actual dataset could not be inspected.

Special case (documented): `avihayamor/US_flight-delay-2024` load hint notes the published CSV is a 10,000-row sample named `flight_data_2024_sample.csv`; the local HF materialization contains 10,000 rows (`train` split). The documentation quote states "100,000 rows sampled..." (CLM-0023). The corrected register keeps the documented expected value `100000` (no performance-driven rewrite); the expected verdict is `CONTRADICTED` with evidence `rows=10000`.

## Limitations / unresolved

- The annotation is evidence-based and independent of checker outputs, but produced by an agent-authored script, not by two human annotators. 86 claims are flagged for manual review.
- Class/group balance claims are conservatively labeled `AMBIGUOUS`/review-required because they require claim-specific semantic interpretation.
- Some value-range claims with non-numeric/categorical semantics are marked `AMBIGUOUS`/review-required.
- Two datasets are not materialized locally; their claims are `CANNOT_VERIFY`/review-required.
- The script uses direct data evidence (counts/nulls/min/max/presence). It does not use the project's checker implementations and does not read checker result files.
- No checker logic was changed. No prompt/protocol versions were changed. No benchmark evaluation was run.

## Verification performed

- Original frozen file hashes verified against recorded hashes from `docs/gold-register-finalisation-log.md`.
- New manifest includes SHA-256 hashes for corrected files.
- Annotation CSV validated for: one row per claim, no missing verdicts, no invalid labels, no duplicate claim IDs, evidence/source fields present.
- Tests added for benchmark-version integrity, correction traceability, annotation validation, and dataset/split references.
