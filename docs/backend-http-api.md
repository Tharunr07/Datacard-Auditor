# Backend HTTP API contract

Normative request/response contract for `python -m datacard_auditor.api`. Written **before**
implementation; the implementation and `tests/test_http_api.py` conform to this document, not
the reverse.

## 0. Framework decision

Standard-library `http.server` (`ThreadingHTTPServer`) only. `pyproject.toml` declares zero
runtime dependencies, and nothing in these nine endpoints needs routing, validation, or
serialization beyond what the stdlib plus the existing codebase already provide. Adding
FastAPI/Flask/uvicorn would trade a new dependency and a new failure surface for no capability.
Revisit only if the API outgrows exact-path routing with JSON bodies.

## 1. Transport and security posture

- Binds `127.0.0.1` by default (`--host` may override; `--port` defaults to `8000`).
- No authentication: the loopback bind *is* the access control, and no endpoint reads, writes,
  logs, or returns a credential. The deterministic audit path never constructs an LLM client.
- CORS: responses carry `Access-Control-Allow-Origin: *` (with methods/headers) and `OPTIONS`
  answers `204`, so a locally opened frontend page can call the loopback API. This is safe
  precisely because no credentials are involved: browsers do not send cookies without an
  explicit credentials mode, which the frontend never uses.
- JSON only, UTF-8. Request bodies capped at 1 MiB (`413` beyond).
- No filesystem paths accepted anywhere. Datasets are named by registry `dataset_name` and
  resolved server-side; run ids match `^\d{4}-\d{2}-\d{2}T\d{6}Z$`; claim ids match
  `^CLM-\d{4}$`. Anything else is `400`. Resolved artifact paths are verified to stay inside
  the runs directory before reading.
- Error bodies never contain absolute filesystem paths or environment values.

## 2. What the API can and cannot do

Genuinely supported (implemented by reusing existing code, no duplicated logic):

| Capability | Reused code |
|---|---|
| Registry dataset listing | `download.registry.load_registry` |
| Card presence check | `llm.evaluate_runner.read_documentation` |
| Deterministic per-claim checking | `checkers.registry.run` (per-claim dispatch) |
| Verdict mapping | `verdict.mapping.to_verdict` (`checker_implemented=False` where no checker ran) |
| Materialized table loading | `checkers.table_io.table_for` (lazy `datasets` import, unchanged) |
| Fresh timestamped run directories | `llm.evaluate_runner.default_run_dir` pattern |

Explicitly **unsupported**, each with a documented error, never a fabricated success:

| Requested | Response | Reason |
|---|---|---|
| LLM extraction over HTTP (`"method": "llm"`) | `501 extraction_not_supported` | Requires operator-run CLI with server-side credentials; exposing model calls over HTTP would put secret handling in the browser path |
| Arbitrary file upload (dataset bytes) | `400`/`422` | Backend loads pinned local materializations only (`table_io`); there is no upload ingestion path to reuse |
| Any dataset not in `registry.csv` | `404 unknown_dataset` | Registry is the closed world; nothing outside it is scored |
| A registry dataset with no materialized data | `422 dataset_not_materialized` | Checkers need the downloaded table; the API never fetches |
| Rewriting history (overwrite an existing report) | `409 report_exists` | Same rule as `EvaluationArtifactExistsError` |

## 2b. LLM extraction endpoint (added after the deterministic API)

`POST /api/extractions` runs the **existing** extraction pipeline
(`pipeline.ClaimExtractor` + provider abstraction) and nothing else. It produces
**unscored claim drafts** — never verdicts, never checker outcomes.

Request (JSON object, ≤1 MiB):
`{"documentation": {"dataset": "<name>", "text": "<verbatim documentation ≤200000 chars>"}, "model": "<optional override id>", "max_attempts": <1..10, default 3>}`.
`allow_corrupted` is fixed `false` per protocol; corrupted documentation is refused, not scored.

Behavior: the server builds the provider client from its own environment
(`providers.build_client()`); a missing credential or model aborts with `503`
(`credential_not_configured` / `model_not_configured`) **before any request**, and nothing is
persisted. Otherwise `ClaimExtractor.extract()` runs with its built-in retries, validation,
and quote/atomicity guards, and the result is returned as-is:
`200 {"extraction": {status, claims[] (each `claim_id` + validated payload), attempts,
errors[], failure_kind, model, protocol_version, prompt_version}}`.
A refused corrupted-documentation run is `422 documentation_refused`; any other pipeline
failure is returned as a `FAILED` record with its `failure_kind`, never as a fabricated
success. Responses contain no verdicts, no observed values, no checker outcomes, no secrets.

Timeouts: the provider client's configured timeout governs each call; the HTTP layer adds
none, and `ThreadingHTTPServer` isolates a slow request on its own thread. A provider-side
timeout surfaces as a `FAILED` record naming the provider error, never as invented claims.

## 3. Endpoints

Conventions: `2xx` with JSON bodies; errors as `{"error": code, "message": text}`; `GET` never
writes; only `POST /api/audits` writes, and only a **new** timestamped directory.

### `GET /api/health`
`200 {"status": "ok", "protocol_version": "1.1", "prompt_version": "extract-v3", "method": "deterministic"}`.
Powers the settings-page connectivity check. Asserts nothing about model availability.

### `GET /api/datasets`
`200 {"datasets": [...]}` — one entry per registry row: `id` (= `dataset_name`), `platform`,
`format`, `license`, `revision`, `materialized` (bool: raw dir loads), `gold_claims` (count in
the frozen register), `card` (bool: transcription present). Powers the wizard's dataset step.

### `POST /api/audits`
Request (JSON object, ≤1 MiB):
`{"dataset": "<registry dataset_name>", "method": "deterministic", "documentation": "<optional string ≤200000 chars>", "notes": "<optional string ≤1000 chars>"}`.
`method` defaults to `"deterministic"`; any other value → `501 extraction_not_supported`.
`documentation`, when present, is length-checked only; the service records its length and
SHA-256, never its content. `notes` is recorded verbatim (≤1000 chars).

Behavior: loads the dataset's gold claims; loads the materialized table (422 if absent);
runs `checkers.registry.run` per claim; claims with no checker get an honest no-checker result
mapped with `checker_implemented=False`; maps all results via `verdict.mapping.to_verdict`;
persists `deterministic-audit.json` + `deterministic-audit.csv` into a fresh
`evaluation/llm/<UTC-timestamp>/` directory (409 if occupied).

`201 {"run": {...}}` where the run record is:
`{id, dataset, method: "deterministic", status: "completed", created_at, mock: false,
summary: {total, by_verdict: {CONFIRMED, CONTRADICTED, AMBIGUOUS, CANNOT_VERIFY}},
claims: [{claim_id, dataset, claim_type, quote, doc_location, testability, referenced_column,
expected_value, observed_value, verdict, checker, reason, evidence[]}]}`.

Errors: `400 bad_request` (malformed JSON, missing/wrong-typed `dataset`, oversize body/text),
`404 unknown_dataset`, `422 dataset_not_materialized`, `501 extraction_not_supported`,
`409 report_exists`.

### `GET /api/audits`
`200 {"runs": [...]}` newest first, from `evaluation/llm/*/deterministic-audit.json`. Each entry
is the run record **without** the claims array (`claim_count` instead).

### `GET /api/audits/{id}`
`200 {"run": {...}}` full record incl. claims. `400` for malformed id, `404` when absent.

### `GET /api/audits/{id}/results`
`200 {"id", "dataset", "status", "summary", "claims"}` — the scorable payload.

### `GET /api/audits/{id}/claims/{claim_id}`
`200 {"claim": {...}}` one verdict record. `400` malformed id, `404` absent claim or run.

### `GET /api/reports`
`200 {"reports": [{id, dataset, created_at, status, formats: ["json","csv"]}]}` — one entry per
persisted deterministic audit.

### `GET /api/reports/{id}/download?format=json|csv`
Bytes of the stored report file with `Content-Disposition: attachment`. `400` for any other
format, `404` when absent. The bytes are exactly the persisted artifact.

## 4. Method/path matrix

| Method \ path | `/api/health`, `/api/datasets`, `/api/audits`, `/api/reports`, …ids… | anything else |
|---|---|---|
| `GET` | as above | `404 unknown_route` |
| `POST` | only `/api/audits` and `/api/extractions` | `405 method_not_allowed` |
| `OPTIONS` | `204` CORS preflight on any path | `204` |
| others | `405 method_not_allowed` | `404`/`405` |

`POST /api/audits` is the only writer; every other defined endpoint is read-only.

## 5. Frontend mapping

`frontend/assets/api.js` `RealService` implements these endpoints with `fetch()` against a
configurable base URL and no credential handling. Mock mode stays the default and stays labeled;
real mode fails closed (network or 4xx/5xx surfaces as the page's error state, never as mock
data). The dedicated `extraction.html` page drives `POST /api/extractions`; the audit wizard
stays deterministic-only so the two methods can never be confused. `MISSING_ENDPOINTS` now
names only what remains unsupported (LLM extraction is supported; arbitrary file upload is not).
