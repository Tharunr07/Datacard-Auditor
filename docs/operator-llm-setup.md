# Operator LLM Setup Guide

How to configure provider credentials — Groq, OpenRouter, or Anthropic — for the controlled
smoke test and the definitive `extract-v3` benchmark. Read this entire page before setting
anything.

**Do not paste any credential into chat, tickets, docs, or code review.** The operator sets
secrets locally, in their own shell, and never shares the values with anyone — including the
assistant running these tasks, which must never ask for them.

## 1. What the code supports (nothing guessed)

All of the following is read from `src/datacard_auditor/llm/providers.py` and
`src/datacard_auditor/llm/connectivity.py`. No model ID, endpoint, or requirement below is
invented.

| Variable | Required | Effect |
|---|---|---|
| `DATACARD_LLM_MODEL` | **yes** | Model identifier. Never defaulted: an unset value aborts before any request. |
| `DATACARD_LLM_API_KEY` | **yes** | Provider credential. Name overridable via `DATACARD_LLM_API_KEY_ENV`. |
| `DATACARD_LLM_BASE_URL` | no | Default `https://api.anthropic.com`. Must be an absolute `http(s)` URL. |
| `DATACARD_LLM_API_STYLE` | no | `anthropic` or `openai`. Unset means inferred from the host; unknown hosts are assumed OpenAI-compatible. Set it explicitly only for an unusual dialect. |
| `DATACARD_LLM_TIMEOUT` | no | Per-request seconds. Default `120.0`. |
| `DATACARD_LLM_MAX_OUTPUT_TOKENS` | no | Default `16384` (frozen `gen-v1` budget; changing it changes the generation record). |
| `DATACARD_LLM_MIN_REQUEST_INTERVAL` | no | Default `60.0` (frozen `transport-v1` pacing). |

**Model IDs are not enumerated anywhere in this repository** — deliberately. The code refuses
to default or invent one. The operator must pick a model ID from their own provider account
and verify it exists there (a nonexistent id surfaces as an HTTP error from the provider,
recorded verbatim in `failed_datasets`).

### Choosing a provider

The provider is selected purely by environment variables. No provider name appears in the
request logic, so switching is a configuration change, never a code change:

| Provider | `DATACARD_LLM_BASE_URL` | `DATACARD_LLM_API_STYLE` | Recorded label |
|---|---|---|---|
| Groq | `https://api.groq.com/openai/v1` | leave unset (inferred) | `groq` |
| OpenRouter | `https://openrouter.ai/api/v1` | leave unset (inferred) | `openrouter` |
| Anthropic | omit — it is the default | leave unset (inferred) | `anthropic` |

Both Groq and OpenRouter speak the OpenAI-compatible chat-completions dialect, so their
requests are byte-for-byte the same shape; only the host, and therefore the endpoint and the
credential account, differ. The recorded label is what appears in a result file's metadata,
so a run can be attributed to the provider that actually produced it.

**`DATACARD_LLM_BASE_URL` defaults to `https://api.anthropic.com`.** Setting only the key and
the model therefore sends the request to Anthropic, not to Groq or OpenRouter. Always set the
base URL explicitly for either of them.

**Which providers work:** any host reachable over HTTPS that speaks either the Anthropic
Messages dialect (`api.anthropic.com` exactly) or an OpenAI-compatible chat-completions
dialect (everything else, by inference). Neither OpenRouter nor any future provider requires
a code change, and no provider is ever substituted for another — a misconfigured host produces
a connection error naming the host you configured, not a silent fallback.

## 2. Setting secrets safely (PowerShell)

Session-only variables. They die with the shell, are never written to disk by these commands,
and never enter Git (`.env` files are ignored, but **do not create one anyway** — a file can
be copied, committed by mistake, or backed up; a session variable cannot).

**Groq — the existing configuration, unchanged:**

```powershell
$env:DATACARD_LLM_MODEL = "<model id you verified with Groq>"
$env:DATACARD_LLM_API_KEY = "<your Groq key>"
$env:DATACARD_LLM_BASE_URL = "https://api.groq.com/openai/v1"
```

**OpenRouter:**

```powershell
$env:DATACARD_LLM_MODEL = "<model slug you verified in your OpenRouter account>"
$env:DATACARD_LLM_API_KEY = "<your OpenRouter key>"
$env:DATACARD_LLM_BASE_URL = "https://openrouter.ai/api/v1"
# Optional: state the dialect explicitly instead of relying on host inference.
# $env:DATACARD_LLM_API_STYLE = "openai"
```

The OpenRouter base URL resolves to `https://openrouter.ai/api/v1/chat/completions`, and the
credential is sent as `Authorization: Bearer …` — the header OpenRouter expects. A trailing
slash or a full `/chat/completions` path is accepted without duplicating the segment.

OpenRouter's optional `HTTP-Referer` and `X-Title` attribution headers are deliberately **not**
sent. They are non-secret but unnecessary, and adding them would make two runs differ in
transport for no recorded reason. The probe and the benchmark behave identically without them.

Rules:

- Type or paste values **only** into your own local shell. Never into chat, docs, code, URLs,
  test files, browser storage, or logs.
- Never `echo` / print them. To verify configuration, check **presence only** (step 4).
- Optional overrides (`DATACARD_LLM_BASE_URL`, `DATACARD_LLM_API_STYLE`) contain no secrets
  and may be recorded freely; the key and model id may not.

### Keeping two providers' keys side by side

`DATACARD_LLM_API_KEY_ENV` names *which* variable holds the credential, so Groq's key and
OpenRouter's key can both exist without either being retyped or overwritten:

```powershell
$env:DATACARD_LLM_API_KEY = "<your Groq key>"
$env:OPENROUTER_API_KEY = "<your OpenRouter key>"

# Use OpenRouter...
$env:DATACARD_LLM_API_KEY_ENV = "OPENROUTER_API_KEY"
$env:DATACARD_LLM_BASE_URL = "https://openrouter.ai/api/v1"
$env:DATACARD_LLM_MODEL = "<verified OpenRouter model slug>"

# ...or switch back to Groq with two lines, no source change and no retyping:
$env:DATACARD_LLM_API_KEY_ENV = "DATACARD_LLM_API_KEY"
$env:DATACARD_LLM_BASE_URL = "https://api.groq.com/openai/v1"
$env:DATACARD_LLM_MODEL = "<verified Groq model id>"
```

Unset `DATACARD_LLM_API_KEY_ENV` entirely to fall back to reading `DATACARD_LLM_API_KEY`.

### Obtaining a verified model identifier

Take the identifier from the provider's own model catalogue while signed in to your account —
never from a document, a tutorial, or an assistant, all of which can be stale or wrong.

- A **Groq** model id names one model served by Groq.
- An **OpenRouter** slug names `vendor/model-name` and identifies a route through OpenRouter to
  one vendor's catalogue entry. Variants are suffixed (for example a `:free` routing suffix);
  a variant exists only where that provider publishes it.
- An id your account cannot reach produces a provider error. It is **recorded, not substituted**:
  the run reports the failure rather than quietly falling back to a different model.

**Account-dependent, and true of both providers:** which free models are available, what the
quota and rate limits are, and which models your account can reach all depend on your provider
account and change over time. Nothing in this repository guarantees any of it, and a model that
worked yesterday may be unavailable today.

## 3. The smoke test and the benchmark share one configuration

Both paths call the same `providers.build_client()`, which reads the same variables above:

- **Smoke test:** `POST /api/extractions` → `service.run_llm_extraction()` → `build_client()`.
- **Benchmark:** `python -m datacard_auditor.llm.evaluate` → `run_evaluation()` → `build_client()`.

There is no separate credential path to configure. If the smoke test authenticates, the
benchmark will read the identical configuration. If either variable is missing, both fail
before any request (HTTP `503`; CLI exit `2`), with nothing written.

## 4. Presence-only verification (no values exposed)

```powershell
$credVar = if ($env:DATACARD_LLM_API_KEY_ENV) { $env:DATACARD_LLM_API_KEY_ENV } else { 'DATACARD_LLM_API_KEY' }
[string]::IsNullOrEmpty($env:DATACARD_LLM_MODEL) -eq $false
[string]::IsNullOrEmpty([Environment]::GetEnvironmentVariable($credVar)) -eq $false
```

Both must print `True`. `$credVar` follows `DATACARD_LLM_API_KEY_ENV` when it is set, so the
check stays correct for both providers configured side by side; it prints only the *name* of
the variable. This is the only approved check: it reveals nothing about the values.

The base URL holds no secret, so it may be displayed to confirm which provider is selected —
it must show `https://api.groq.com/openai/v1` or `https://openrouter.ai/api/v1`, never the
Anthropic default, unless Anthropic is what you intended:

```powershell
if ($env:DATACARD_LLM_BASE_URL) { $env:DATACARD_LLM_BASE_URL } else { $env:DATACARD_LLM_BASE_URL = 'https://api.anthropic.com'; 'DEFAULT -> ' + $env:DATACARD_LLM_BASE_URL }
```

A stronger check that still exposes nothing is the connectivity probe, which sends a fixed
one-sentence prompt (no dataset content) and reports only the variable *name*:

```powershell
.venv/Scripts/python.exe -m datacard_auditor.llm.connectivity
```

Exit `0` means the provider accepted the credential and the model id resolves. The output names
the provider, dialect, model, endpoint, and credential variable it used, so it also confirms
which provider a probe actually reached. Any failure prints the cause with the value redacted;
fix the variable and retry — there is no fallback provider or model.

## 5. Smoke-test command (after §4 passes)

Start the API (loopback only), then submit exactly one documentation-only request:

```powershell
.venv/Scripts/python.exe -m datacard_auditor.api --host 127.0.0.1 --port 8000
```

```powershell
Invoke-WebRequest -Uri http://127.0.0.1:8000/api/extractions -Method Post `
  -ContentType 'application/json' `
  -Body '{"documentation": {"dataset": "smoke/manual-probe", "text": "The probe file holds 3 rows."}}'
```

Rules for the probe input: documentation text only; no dataset rows, schema, statistics,
checker outcomes, or verdicts; do not use gold claims as tuning examples. Expect HTTP `200`
with `extraction.status` `ok`, `claim_id`s shaped `LLM-0001…`, protocol `1.1`, prompt
`extract-v3`, and **no** `verdict`, `observed_value`, or credential fields. Any other outcome
is reported as-is — one attempt, no retries, no prompt tuning.

## 6. Benchmark command (only after the smoke test succeeds)

```powershell
.venv/Scripts/python.exe -m datacard_auditor.llm.evaluate
```

Runs 20 cards against the frozen 258-claim register into a fresh timestamped directory; see
`docs/extract-v3-benchmark-preflight.md` for freeze conditions and acceptance criteria. Do not
pass `--out` pointing at an existing artifact, do not rerun failed cards to improve metrics,
and label quota-limited coverage as infrastructure-limited, never definitive.

## 7. Open questions for the operator

1. **Which provider and model?** The repository cannot answer this; only the operator's account
   can. Anything here naming a specific model would be a guess. Groq and OpenRouter are both
   fully supported; pick the account you have a verified model id in.
2. **Can this machine reach the provider?** Prior runs hit TLS and quota limits on some
   endpoints. Run the §4 connectivity probe first — it fails in seconds instead of after 19
   extractions, and it names the endpoint it tried.
3. **Is the quota sufficient for the provider you chose?** A full 19-card pass needs on the
   order of 90,000–130,000 tokens; quotas and rate limits differ per account and per provider,
   and free-model availability changes over time (see `docs/llm-evaluation-status.md`).
