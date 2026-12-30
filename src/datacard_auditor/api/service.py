"""Deterministic audit service behind the HTTP API.

Runs the existing deterministic checkers over a registry dataset's gold claims and maps the
outcomes to verdicts. This module contains no HTTP handling, no LLM calls, and no credential
handling: it orchestrates ``checkers.registry.run`` and ``verdict.mapping.to_verdict``,
both imported unchanged.

A claim whose type has no deterministic checker is recorded honestly via a synthesized
``no_checker`` result mapped with ``checker_implemented=False`` — never as CONFIRMED or
CONTRADICTED, which Phase 2 forbids without an implemented checker.
"""

from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path

from datacard_auditor._compat import UTC
from datacard_auditor.audit import audit_extracted_claims
from datacard_auditor.checkers import table_io
from datacard_auditor.checkers.base import Table
from datacard_auditor.checkers.registry import checker_for
from datacard_auditor.download.registry import load_registry
from datacard_auditor.llm.evaluate_runner import default_run_dir
from datacard_auditor.llm.pipeline import (
    ClaimExtractor,
    FailureKind,
    RunStatus,
)
from datacard_auditor.llm.providers import (
    ConfigurationError,
    LlmConfig,
    MissingCredentialError,
    build_client,
)
from datacard_auditor.llm.types import Documentation
from datacard_auditor.schema import Claim, load_claims, registry_revisions
from datacard_auditor.upload_reports import (
    build_report,
    load_report,
    new_audit_id,
    persist_report,
)
from datacard_auditor.upload_reports import (
    list_reports as list_stored_reports,
)
from datacard_auditor.upload_reports import (
    report_bytes as stored_report_bytes,
)
from datacard_auditor.uploads import (
    DOCUMENTATION_EXTENSIONS,
    UploadError,
    parse_csv_text,
    validate_dataset_name,
    validate_filename,
)
from datacard_auditor.verification import verify_claim

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_GOLD_CSV = PROJECT_ROOT / "pilot" / "annotations" / "claims.csv"
DEFAULT_CARDS_DIR = PROJECT_ROOT / "pilot" / "cards"
DEFAULT_REGISTRY_CSV = PROJECT_ROOT / "pilot" / "datasets" / "registry.csv"
DEFAULT_RAW_ROOT = PROJECT_ROOT / "pilot" / "datasets" / "raw"
DEFAULT_RUNS_BASE = PROJECT_ROOT / "evaluation" / "llm"
DEFAULT_UPLOADS_BASE = PROJECT_ROOT / "evaluation" / "uploads"

REPORT_JSON_NAME = "deterministic-audit.json"
REPORT_CSV_NAME = "deterministic-audit.csv"
CSV_COLUMNS = (
    "claim_id",
    "dataset",
    "claim_type",
    "verdict",
    "expected_value",
    "observed_value",
    "checker",
    "reason",
)

MAX_DOCUMENTATION_CHARS = 200000
MAX_NOTES_CHARS = 1000
MIN_EXTRACTION_ATTEMPTS = 1
MAX_EXTRACTION_ATTEMPTS = 10


class ApiError(Exception):
    """A client-visible failure: HTTP status, machine code, human message."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def _jsonable(value: object) -> object:
    """Convert dataclasses, enums, dates and tuples into JSON-safe structures."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, datetime):
        return value.isoformat(timespec="seconds")
    if hasattr(value, "isoformat"):
        return value.isoformat()  # type: ignore[union-attr]
    if isinstance(value, (tuple, list)):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if is_dataclass(value):
        return {key: _jsonable(item) for key, item in asdict(value).items()}
    return str(value)


def _gold_claims(
    gold_csv: Path = DEFAULT_GOLD_CSV, registry_csv: Path = DEFAULT_REGISTRY_CSV
) -> list[Claim]:
    return load_claims(gold_csv, registry_revisions(registry_csv))


def _claims_for_dataset(dataset: str, gold_csv: Path = DEFAULT_GOLD_CSV) -> list[Claim]:
    return [c for c in _gold_claims(gold_csv) if c.dataset == dataset]


def _registry_names(registry_csv: Path = DEFAULT_REGISTRY_CSV) -> set[str]:
    return {r.dataset_name for r in load_registry(registry_csv)}


def list_datasets(
    registry_csv: Path = DEFAULT_REGISTRY_CSV,
    cards_dir: Path = DEFAULT_CARDS_DIR,
    raw_root: Path = DEFAULT_RAW_ROOT,
    gold_csv: Path = DEFAULT_GOLD_CSV,
) -> list[dict]:
    """One entry per registry row. Read-only; never touches data or the network."""
    claims = _gold_claims(gold_csv)
    counts: dict[str, int] = {}
    for claim in claims:
        counts[claim.dataset] = counts.get(claim.dataset, 0) + 1
    entries = []
    for record in load_registry(registry_csv):
        slug = record.dataset_name.replace("/", "__")
        entries.append(
            {
                "id": record.dataset_name,
                "platform": record.platform,
                "format": record.format,
                "license": record.license,
                "revision": record.dataset_revision,
                "materialized": (raw_root / slug).is_dir(),
                "card": (cards_dir / f"{slug}.md").is_file(),
                "gold_claims": counts.get(record.dataset_name, 0),
            }
        )
    return entries


def _table_for_dataset(dataset: str, raw_root: Path) -> Table:
    """Load a materialised dataset, or raise the documented client-visible error."""
    try:
        return table_io.table_for(dataset, raw_root)
    except (FileNotFoundError, ValueError):
        raise ApiError(
            422,
            "dataset_not_materialized",
            f"{dataset!r} has no materialized download, so its checkers have no table to read",
        ) from None
    except Exception as exc:
        raise ApiError(
            422, "table_load_error", f"{type(exc).__name__} while loading {dataset!r}"
        ) from None


def run_deterministic_audit(
    dataset: str,
    *,
    documentation: str = "",
    notes: str = "",
    gold_csv: Path = DEFAULT_GOLD_CSV,
    raw_root: Path = DEFAULT_RAW_ROOT,
    runs_base: Path = DEFAULT_RUNS_BASE,
    now: datetime | None = None,
) -> dict:
    """Audit one registry dataset with the deterministic checkers and persist the report.

    Returns the run record. Raises :class:`ApiError` for unknown datasets, missing
    materialized data, and occupied output directories. Never calls an LLM and never reads
    a credential.
    """
    if dataset not in _registry_names():
        raise ApiError(
            404, "unknown_dataset", f"unknown dataset {dataset!r}; it is not in the pilot registry"
        )
    if documentation and len(documentation) > MAX_DOCUMENTATION_CHARS:
        raise ApiError(
            400, "bad_request", "documentation exceeds the 200000-character local-read limit"
        )
    if notes and len(notes) > MAX_NOTES_CHARS:
        raise ApiError(400, "bad_request", "notes exceeds the 1000-character limit")

    claims = _claims_for_dataset(dataset, gold_csv)
    if not claims:
        raise ApiError(
            422, "no_gold_claims", f"{dataset!r} has no gold claims, so there is nothing to audit"
        )

    needs_table = any(checker_for(c) is not None for c in claims)
    table = _table_for_dataset(dataset, raw_root) if needs_table else None

    moment = now or datetime.now(UTC)
    by_id = {c.claim_id: c for c in claims}
    verdicts = []
    for claim in claims:
        try:
            verdicts.append(verify_claim(claim, table, evaluated_at=moment).verdict)
        except Exception as exc:
            raise ApiError(
                500, "internal", "verdict mapping failed; nothing was persisted"
            ) from exc

    by_verdict: dict[str, int] = {}
    claim_records = []
    for verdict in verdicts:
        claim = by_id[verdict.claim_id]
        by_verdict[verdict.verdict.value] = by_verdict.get(verdict.verdict.value, 0) + 1
        claim_records.append(
            {
                "claim_id": verdict.claim_id,
                "dataset": claim.dataset,
                "claim_type": claim.claim_type.value,
                "quote": claim.quote,
                "doc_location": claim.doc_location,
                "testability": claim.testability.value,
                "referenced_column": claim.referenced_column,
                "expected_value": verdict.expected_value,
                "observed_value": verdict.observed_value,
                "verdict": verdict.verdict.value,
                "checker": verdict.checker.checker_id,
                "reason": verdict.reason,
                "evidence": [
                    {
                        "source": e.source_url,
                        "retrieved_on": e.retrieved_on.isoformat(),
                        "quote": e.quote,
                    }
                    for e in verdict.evidence
                ],
            }
        )

    out_dir = default_run_dir(runs_base, now=moment)
    target = out_dir / REPORT_JSON_NAME
    if target.exists():
        raise ApiError(
            409, "report_exists", "this run directory is already occupied; nothing was overwritten"
        )
    out_dir.mkdir(parents=True, exist_ok=True)

    run = {
        "id": out_dir.name,
        "dataset": dataset,
        "method": "deterministic",
        "status": "completed",
        "created_at": moment.isoformat(timespec="seconds"),
        "protocol_version": "1.1",
        "gold_total": len(claims),
        "mock": False,
        "documentation_chars": len(documentation or ""),
        "documentation_sha256": (
            hashlib.sha256((documentation or "").encode("utf-8")).hexdigest()
            if documentation
            else None
        ),
        "notes": notes or "",
        "summary": {"total": len(claims), "by_verdict": by_verdict},
        "claims": claim_records,
    }
    target.write_text(json.dumps(_jsonable(run), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with (out_dir / REPORT_CSV_NAME).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(CSV_COLUMNS))
        writer.writeheader()
        for record in claim_records:
            writer.writerow({key: record.get(key) or "" for key in CSV_COLUMNS})
    return run


def _validate_extraction_request(
    documentation: Documentation, *, max_attempts: int, model: str
) -> None:
    """Shared input checks for the extraction and extraction-audit paths."""
    if not isinstance(documentation, Documentation) or not documentation.dataset.strip():
        raise ApiError(
            400, "bad_request", "field 'documentation.dataset' is required and must be a string"
        )
    if not isinstance(documentation.text, str) or not documentation.text.strip():
        raise ApiError(
            400, "bad_request", "field 'documentation.text' is required and must be non-empty"
        )
    if len(documentation.text) > MAX_DOCUMENTATION_CHARS:
        raise ApiError(400, "bad_request", "documentation exceeds the 200000-character limit")
    if (
        not isinstance(max_attempts, int)
        or isinstance(max_attempts, bool)
        or not (MIN_EXTRACTION_ATTEMPTS <= max_attempts <= MAX_EXTRACTION_ATTEMPTS)
    ):
        raise ApiError(400, "bad_request", "field 'max_attempts' must be an integer from 1 to 10")
    if model is not None and not isinstance(model, str):
        raise ApiError(400, "bad_request", "field 'model' must be a string")


def model_ready() -> bool:
    """Whether a model and a credential are set. Says nothing about whether they work."""
    try:
        LlmConfig.from_env()
    except (ConfigurationError, MissingCredentialError):
        return False
    return True


def _client_for(client: object, model: str) -> object:
    """Return the injected client, or build the configured one with an optional override."""
    if client is None:
        try:
            client = build_client()
        except MissingCredentialError as exc:
            raise ApiError(
                503, "credential_not_configured", "the server has no LLM credential configured"
            ) from exc
        except ConfigurationError as exc:
            raise ApiError(
                503, "model_not_configured", "the server has no usable model configuration"
            ) from exc
        if model:
            # Same override the CLI applies: a new id on the existing configuration,
            # never a new credential and never a default.
            client.config = LlmConfig(
                model=model,
                api_key_env=client.config.api_key_env,
                base_url=client.config.base_url,
                timeout=client.config.timeout,
                api_style=client.config.api_style,
            )
    return client


def run_llm_extraction(
    documentation: Documentation,
    *,
    model: str = "",
    max_attempts: int = 3,
    client: object = None,
) -> dict:
    """Run one LLM extraction through the existing pipeline and return its record.

    This is the same ``ClaimExtractor`` the CLI uses — same retries, same validation,
    same quote guards — driven by a caller-supplied ``Documentation``. It produces
    **unscored drafts**: no checker runs, no verdict is mapped, and no claim here can
    confirm or contradict anything.

    Args:
        documentation: Documentation text only. The production model never receives
            dataset rows, schema, statistics, checker outcomes, or verdicts, because
            the type carrying the request has nowhere to put them.
        model: Optional model-id override, as with the CLI ``--model`` flag.
        max_attempts: Bounded retries, as with the CLI ``--max-attempts`` flag.
        client: Injected model client. ``None`` (the default) builds the configured
            provider client from the server environment; tests inject a stub so no
            network or credential is ever needed.

    Raises:
        ApiError: 400 on invalid input, 422 on refused corrupted documentation,
            503 when the server has no usable model or credential configuration.
    """
    _validate_extraction_request(documentation, max_attempts=max_attempts, model=model)
    client = _client_for(client, model)

    extractor = ClaimExtractor(client, max_attempts=max_attempts)
    result = extractor.extract(documentation)
    if result.status is not RunStatus.OK and result.failure_kind is FailureKind.CORRUPTED:
        raise ApiError(
            422,
            "documentation_refused",
            "documentation is corrupted; extraction refused so no claim "
            "is built on unreadable text",
        )

    claims = []
    for draft, claim in zip(result.drafts, result.claims, strict=True):
        record = {"claim_id": claim.claim_id}
        record.update(draft.to_payload())
        claims.append(record)

    model_id = ""
    config = getattr(client, "config", None)
    if config is not None:
        model_id = getattr(config, "model", "") or ""
    return {
        "extraction": {
            "dataset": documentation.dataset,
            "status": result.status.value,
            "model": model_id,
            "attempts": result.attempts,
            "claims": claims,
            "errors": list(result.errors),
            "failure_kind": result.failure_kind.value,
        },
        "meta": {
            "protocol_version": "1.1",
            "prompt_version": "extract-v3",
            "max_attempts": max_attempts,
        },
    }


def run_extraction_audit(
    documentation: Documentation,
    *,
    client: object = None,
    table: Table | None = None,
    raw_root: Path = DEFAULT_RAW_ROOT,
    model: str = "",
    max_attempts: int = 3,
    now: datetime | None = None,
) -> dict:
    """Extract claims from documentation, then verify each against the dataset.

    The model receives ``documentation`` only; ``table`` is used afterwards by the
    deterministic checkers. Model labels (``testability``, ``approximation``) are
    recorded but cannot decide a verdict. A malformed claim is recorded as rejected
    while the remaining claims are still checked.

    Args:
        documentation: Documentation text only.
        client: Injected model client; ``None`` builds the configured provider.
        table: Already-loaded table. ``None`` loads the dataset's materialisation.
        raw_root: Where materialised datasets live when ``table`` is omitted.
        model: Optional model-id override.
        max_attempts: Bounded extraction retries.
        now: Fixed clock for reproducible run records.

    Raises:
        ApiError: 400 on invalid input, 422 when documentation is refused or the
            dataset has no materialisation, 503 without model configuration.
    """
    _validate_extraction_request(documentation, max_attempts=max_attempts, model=model)
    resolved_client = _client_for(client, model)
    audit_table = (
        table if table is not None else _table_for_dataset(documentation.dataset, raw_root)
    )
    record = audit_extracted_claims(
        documentation,
        audit_table,
        client=resolved_client,
        max_attempts=max_attempts,
        evaluated_at=now,
    )
    config = getattr(resolved_client, "config", None)
    record["extraction"]["model"] = (getattr(config, "model", "") or "") if config else ""
    record["meta"] = {
        "protocol_version": "1.1",
        "prompt_version": "extract-v3",
        "max_attempts": max_attempts,
    }
    return record


def run_upload_audit(
    *,
    dataset: str,
    csv_text: str,
    csv_filename: str,
    documentation: str,
    documentation_filename: str = "",
    client: object = None,
    model: str = "",
    max_attempts: int = 3,
    uploads_base: Path = DEFAULT_UPLOADS_BASE,
    now: datetime | None = None,
) -> dict:
    """Audit a user-uploaded CSV against user-supplied documentation.

    The documentation goes to the model; the parsed CSV goes only to the
    deterministic checkers. The report is persisted under ``uploads_base`` and
    returned in full.

    Raises:
        ApiError: 400 for invalid CSV/documentation/metadata, 503 when no model
            is configured, 409 when the generated report id is occupied.
    """
    try:
        dataset_name = validate_dataset_name(dataset)
        if documentation_filename:
            validate_filename(
                documentation_filename,
                extensions=DOCUMENTATION_EXTENSIONS,
                label="documentation",
            )
    except UploadError as exc:
        raise ApiError(400, exc.code, exc.message) from None

    documentation_obj = Documentation(dataset=dataset_name, text=documentation)
    _validate_extraction_request(documentation_obj, max_attempts=max_attempts, model=model)

    try:
        parsed = parse_csv_text(csv_text, filename=csv_filename, dataset=dataset_name)
    except UploadError as exc:
        raise ApiError(400, exc.code, exc.message) from None
    resolved_client = _client_for(client, model)
    moment = now or datetime.now(UTC)

    audit_record = audit_extracted_claims(
        documentation_obj,
        parsed.table,
        client=resolved_client,
        max_attempts=max_attempts,
        evaluated_at=moment,
    )

    config = getattr(resolved_client, "config", None)
    report = build_report(
        audit_record,
        audit_id=new_audit_id(moment),
        created_at=moment,
        source={
            "kind": "csv-upload",
            "csv_filename": parsed.filename,
            "csv_chars": parsed.chars,
            "csv_sha256": parsed.sha256,
            "rows": parsed.rows,
            "columns": parsed.columns,
            "documentation_filename": documentation_filename or "",
            "documentation_chars": len(documentation),
            "documentation_sha256": hashlib.sha256(documentation.encode("utf-8")).hexdigest(),
        },
        model_id=(getattr(config, "model", "") or "") if config else "",
        max_attempts=max_attempts,
    )
    report["meta"] = {
        "protocol_version": "1.1",
        "prompt_version": "extract-v3",
    }

    try:
        persist_report(report, uploads_base)
    except FileExistsError:
        raise ApiError(
            409, "report_exists", "this audit id is already occupied; nothing was overwritten"
        ) from None
    return report


def list_upload_audits(uploads_base: Path = DEFAULT_UPLOADS_BASE) -> list[dict]:
    return list_stored_reports(uploads_base)


def get_upload_audit(uploads_base: Path, audit_id: str) -> dict:
    try:
        return load_report(uploads_base, audit_id)
    except UploadError as exc:
        raise ApiError(400, exc.code, exc.message) from None
    except FileNotFoundError:
        raise ApiError(404, "report_not_found", f"no upload audit report {audit_id!r}") from None


def upload_report_bytes(uploads_base: Path, audit_id: str, fmt: str) -> tuple[bytes, str, str]:
    try:
        return stored_report_bytes(uploads_base, audit_id, fmt)
    except UploadError as exc:
        raise ApiError(400, exc.code, exc.message) from None
    except FileNotFoundError:
        raise ApiError(404, "report_not_found", f"no upload audit report {audit_id!r}") from None


def _read_report(runs_base: Path, run_id: str) -> dict:
    path = runs_base / run_id / REPORT_JSON_NAME
    if not path.is_file():
        raise ApiError(404, "report_not_found", f"no audit report {run_id!r}")
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def list_runs(runs_base: Path = DEFAULT_RUNS_BASE) -> list[dict]:
    """Newest first. Summaries only; use get_run for the claims array."""
    runs = []
    if not runs_base.is_dir():
        return runs
    for path in sorted(runs_base.iterdir(), reverse=True):
        report = path / REPORT_JSON_NAME
        if not path.is_dir() or not report.is_file():
            continue
        try:
            with report.open(encoding="utf-8") as handle:
                record = json.load(handle)
        except (OSError, ValueError):
            continue
        record = dict(record)
        record.pop("claims", None)
        record["claim_count"] = record.get("summary", {}).get("total", 0)
        runs.append(record)
    return runs


def get_run(runs_base: Path, run_id: str) -> dict:
    return _read_report(runs_base, run_id)


def get_claim(runs_base: Path, run_id: str, claim_id: str) -> dict:
    record = _read_report(runs_base, run_id)
    for claim in record.get("claims", []):
        if claim.get("claim_id") == claim_id:
            return {"claim": claim, "run_id": run_id, "dataset": record.get("dataset")}
    raise ApiError(404, "claim_not_found", f"claim {claim_id!r} is not part of audit {run_id!r}")


def list_reports(runs_base: Path = DEFAULT_RUNS_BASE) -> list[dict]:
    return [
        {
            "id": run["id"],
            "dataset": run.get("dataset"),
            "created_at": run.get("created_at"),
            "status": run.get("status"),
            "formats": ["json", "csv"],
        }
        for run in list_runs(runs_base)
    ]


def report_bytes(runs_base: Path, run_id: str, format: str) -> tuple[bytes, str, str]:
    """Return (body, media type, filename) for a stored report file."""
    if format not in ("json", "csv"):
        raise ApiError(
            400, "bad_request", f"unsupported report format {format!r}; supported: json, csv"
        )
    name = REPORT_JSON_NAME if format == "json" else REPORT_CSV_NAME
    path = runs_base / run_id / name
    if not path.is_file():
        raise ApiError(404, "report_not_found", f"no {format} report for audit {run_id!r}")
    return (
        path.read_bytes(),
        ("application/json" if format == "json" else "text/csv"),
        f"deterministic-audit-{run_id}.{format}",
    )
