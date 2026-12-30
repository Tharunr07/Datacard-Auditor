# DataCard Auditor frontend

Dependency-free static interface (HTML + CSS + vanilla JS). No `package.json`, no build step,
no npm packages. The pages are static files that can call the local API.

## Run it

```powershell
python -m datacard_auditor.web            # website and API together, already connected
python -m datacard_auditor.web --ask-key  # the same, and asks for a model key
```

Any static server also works, with sample data until an API is connected in Settings:

```powershell
python -m http.server 8080 --directory frontend
```

Opening files directly (`file://`) works for pages, but `fetch()` of `data/*.json`
requires HTTP in some browsers — prefer the server above.

## Architecture

| Area | Location |
|---|---|
| Pages (home, demo, CSV audit, benchmark datasets, saved audits, results, claim, progress, reports, claim extraction, settings) | `frontend/*.html` |
| Design system | `frontend/assets/styles.css` |
| Shared app (navigation, sample-data banner, claim list, verdict filters) | `frontend/assets/app.js` |
| Service layer (sample data by default, or the local API) | `frontend/assets/api.js` |
| Input validation (reads `data/config.json`) | `frontend/assets/validation.js` |
| Derived data (generated, never hand-edited) | `frontend/data/*.json` |
| Data generator (reads repo artifacts) | `frontend/tools/build_data.py` |

## Data honesty

- `register.json`, `methodology.json` — generated from `claims.csv`, `registry.csv`, and code
  constants. `tests/test_frontend.py` re-derives the figures and fails on drift.
- `oracle-sample.json` — 10 real rows from committed `evaluation/oracle/results.csv`,
  labeled as repository records.
- `sample-run.json` — fully synthetic, `"mock": true`; every consumer labels it as sample data.
- `demo-run.json` — the real pipeline run on the made-up dataset in `demo/`, with hand-written
  claims. Refresh it with `python -m datacard_auditor.demo --write`; a test fails if it is stale.
- `evaluation.json` — the accuracy results shown on the home page. It says `pending` until
  `python -m datacard_auditor.verdict_eval.report` writes results, and carries a
  warning while the labels are unchecked.
- `config.json` — constraints derived from `table_io.py`, the download CLI, and `evaluate.py`
  (documented inline per field).

## Backend integration status

A loopback deterministic audit API exists (`python -m datacard_auditor.api`, default
`http://127.0.0.1:8000`; contract in `docs/backend-http-api.md`). Select
**Use the local API** in Settings to call it, or add `?api=real` to a page address; every failure
surfaces as an error state, never as mock data. `POST /api/extractions` runs the real
extraction pipeline server-side (unscored drafts only; needs server credentials) and has its
own `extraction.html` page, which needs the API. `upload.html` drives
`POST /api/upload-audits`: the browser reads a local CSV and documentation file as text, the
server verifies the extracted claims deterministically and stores a downloadable JSON/CSV
report under `evaluation/uploads/`. Multipart uploads and non-CSV dataset formats remain
unsupported. Sample data stays the default and stays labeled.

## Checks

```powershell
.venv/Scripts/python.exe -m pytest tests/test_frontend.py tests/test_demo.py -q
node --check frontend/assets/app.js
node --check frontend/assets/api.js
node --check frontend/assets/validation.js
```

No secrets anywhere: tests assert no credential variable values, no key-like strings, and that
mock labeling is present on every mock-data consumer.
