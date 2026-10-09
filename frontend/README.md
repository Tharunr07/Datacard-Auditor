# DataCard Auditor frontend

Dependency-free static interface (HTML + CSS + vanilla JS). No `package.json`, no build step,
no npm packages — a deliberate choice: the repository has no frontend stack to reuse and no
HTTP API to integrate, so the smallest honest interface is static files.

## Run it

Serve the directory (any static server; examples):

```powershell
# Python (stdlib only)
python -m http.server 8080 --directory frontend
# then open http://localhost:8080/index.html
```

Opening files directly (`file://`) works for pages, but `fetch()` of `data/*.json`
requires HTTP in some browsers — prefer the server above.

## Architecture

| Area | Location |
|---|---|
| Pages (dashboard, wizard, progress, results, claim, reports, history, settings) | `frontend/*.html` |
| Design system | `frontend/assets/styles.css` |
| Shared app (nav, mock banner, store, badges) | `frontend/assets/app.js` |
| Service layer (mock default-ON + real stub) | `frontend/assets/api.js` |
| Input validation (reads `data/config.json`) | `frontend/assets/validation.js` |
| Derived data (generated, never hand-edited) | `frontend/data/*.json` |
| Data generator (reads repo artifacts) | `frontend/tools/build_data.py` |

## Data honesty

- `register.json`, `methodology.json` — generated from `claims.csv`, `registry.csv`, and code
  constants. `tests/test_frontend.py` re-derives the figures and fails on drift.
- `oracle-sample.json` — 10 real rows from committed `evaluation/oracle/results.csv`,
  labeled as repository records.
- `sample-run.json` — fully synthetic, `"mock": true`; every consumer shows the Mock badge.
- `config.json` — constraints derived from `table_io.py`, the download CLI, and `evaluate.py`
  (documented inline per field).

## Backend integration status

**No HTTP API exists** in this repository (backend = Python CLI + library). Every UI action
needing a server is therefore mock-only; `assets/api.js` lists the seven missing endpoints and
its real-mode stub fails closed naming each one. Replace `RealService` with `fetch()` calls if
an API is ever added — the call sites already expect its interface.

## Checks

```powershell
.env/Scripts/python.exe -m pytest tests/test_frontend.py -q
node --check frontend/assets/app.js
node --check frontend/assets/api.js
node --check frontend/assets/validation.js
```

No secrets anywhere: tests assert no credential variable values, no key-like strings, and that
mock labeling is present on every mock-data consumer.
