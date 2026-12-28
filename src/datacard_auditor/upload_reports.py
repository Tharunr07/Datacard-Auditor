"""Persistence and download of CSV-upload audit reports.

Storage
-------
One immutable directory per audit under ``evaluation/uploads`` (configurable):
``<audit id>/upload-audit.json`` and ``<audit id>/upload-audit.csv``. The uploaded
CSV itself is **never** stored: it is parsed in memory and discarded, and only the
derived claims, verdicts and evidence are kept. Reports remain as local audit
artifacts until an operator deletes the directory, matching how the existing
deterministic audit runs are kept; nothing is auto-deleted behind the user's back.

Access
------
An audit id must match :data:`AUDIT_ID_RE` and the resolved directory must stay
directly inside the configured base. A caller can therefore never read an
arbitrary filesystem path by guessing an id.

Writes are atomic (temporary file in the destination directory + ``os.replace``);
the temporary file is removed on any failure, and a half-written report
directory is removed too.
"""

from __future__ import annotations

import csv
import io
import json
import os
import re
import secrets
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

from datacard_auditor._compat import UTC

from .uploads import UploadError

REPORT_JSON_NAME = "upload-audit.json"
REPORT_CSV_NAME = "upload-audit.csv"
SUPPORTED_FORMATS: tuple[str, ...] = ("json", "csv")

AUDIT_ID_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{6}Z-[0-9a-f]{6}$")

VERDICTS: tuple[str, ...] = ("CONFIRMED", "CONTRADICTED", "AMBIGUOUS", "CANNOT_VERIFY")

CSV_COLUMNS: tuple[str, ...] = (
    "audit_id",
    "dataset",
    "claim_id",
    "claim_type",
    "verdict",
    "expected_value",
    "observed_value",
    "checker",
    "reason",
    "quote",
    "doc_location",
    "evidence",
)


def new_audit_id(now: datetime | None = None) -> str:
    """A timestamped id with a random suffix, safe as a single path component."""
    moment = now or datetime.now(UTC)
    return moment.strftime("%Y-%m-%dT%H%M%SZ") + "-" + secrets.token_hex(3)


def build_report(
    audit_record: dict,
    *,
    audit_id: str,
    created_at: datetime,
    source: dict,
    model_id: str = "",
    max_attempts: int = 3,
) -> dict:
    """Assemble the downloadable report from an actual audit record.

    Nothing is invented: claims, verdicts, observed values, reasons and evidence
    are copied from the deterministic audit, and a checker that produced nothing
    leaves the field empty.
    """
    claims = list(audit_record.get("claims", []))
    extraction = dict(audit_record.get("extraction", {}))
    rejected = list(extraction.get("rejected", []))
    by_verdict = dict(audit_record.get("summary", {}).get("by_verdict", {}))

    return {
        "id": audit_id,
        "dataset": audit_record.get("dataset", ""),
        "method": audit_record.get("method", "llm+deterministic"),
        "status": audit_record.get("status", ""),
        "created_at": created_at.isoformat(timespec="seconds"),
        "model": model_id,
        "max_attempts": max_attempts,
        "source": dict(source),
        "counts": {
            "extracted": len(claims) + len(rejected),
            "checked": len(claims),
            "rejected": len(rejected),
            "review_required": sum(1 for claim in claims if claim.get("review_required")),
            "by_verdict": {verdict: by_verdict.get(verdict, 0) for verdict in VERDICTS},
        },
        "summary": {"total": len(claims), "by_verdict": by_verdict},
        "extraction": extraction,
        "claims": claims,
    }


def render_json(report: dict) -> str:
    """Structured report. ``json.dumps`` escapes user text; no HTML is produced."""
    return json.dumps(report, indent=2, sort_keys=True) + "\n"


def render_csv(report: dict) -> str:
    """One row per claim, written through :mod:`csv` so quoting is never hand-rolled."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(CSV_COLUMNS), extrasaction="ignore")
    writer.writeheader()
    for claim in report.get("claims", []):
        evidence = claim.get("evidence") or []
        if isinstance(evidence, list):
            evidence_text = " | ".join(
                (item.get("quote") or "") if isinstance(item, dict) else str(item)
                for item in evidence
            )
        else:
            evidence_text = str(evidence)
        writer.writerow(
            {
                "audit_id": report.get("id", ""),
                "dataset": report.get("dataset", ""),
                "claim_id": claim.get("claim_id", ""),
                "claim_type": claim.get("claim_type", ""),
                "verdict": claim.get("verdict", ""),
                "expected_value": claim.get("expected_value", ""),
                "observed_value": claim.get("observed_value", ""),
                "checker": claim.get("checker", ""),
                "reason": claim.get("reason", ""),
                "quote": claim.get("quote", ""),
                "doc_location": claim.get("doc_location", ""),
                "evidence": evidence_text,
            }
        )
    return buffer.getvalue()


def _atomic_write(path: Path, text: str) -> None:
    """Write via a same-directory temporary file so a failure leaves no partial file."""
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", suffix=path.suffix)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        Path(temporary).replace(path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def persist_report(report: dict, base: Path) -> Path:
    """Write JSON + CSV into a fresh ``<base>/<id>/`` directory.

    Raises:
        FileExistsError: the id is already occupied; nothing is overwritten.
    """
    base = Path(base)
    target = base / report["id"]
    base.mkdir(parents=True, exist_ok=True)
    target.mkdir(parents=True, exist_ok=False)
    try:
        _atomic_write(target / REPORT_JSON_NAME, render_json(report))
        _atomic_write(target / REPORT_CSV_NAME, render_csv(report))
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return target


def _safe_dir(base: Path, audit_id: str) -> Path:
    if not AUDIT_ID_RE.match(audit_id or ""):
        raise UploadError(f"malformed audit id {audit_id!r}", code="bad_audit_id")
    base_resolved = Path(base).resolve()
    target = (base_resolved / audit_id).resolve()
    if target.parent != base_resolved:
        raise UploadError("audit id escapes the report directory", code="bad_audit_id")
    return target


def load_report(base: Path, audit_id: str) -> dict:
    """Read one persisted report. Raises ``FileNotFoundError`` when absent."""
    target = _safe_dir(base, audit_id) / REPORT_JSON_NAME
    if not target.is_file():
        raise FileNotFoundError(audit_id)
    with target.open(encoding="utf-8") as handle:
        return json.load(handle)


def list_reports(base: Path) -> list[dict]:
    """Summaries (no claims array) newest first, from validated id directories."""
    base = Path(base)
    if not base.is_dir():
        return []
    summaries = []
    for path in sorted(base.iterdir(), reverse=True):
        if not path.is_dir() or not AUDIT_ID_RE.match(path.name):
            continue
        try:
            with (path / REPORT_JSON_NAME).open(encoding="utf-8") as handle:
                record = json.load(handle)
        except (OSError, ValueError):
            continue
        summaries.append(
            {
                "id": record.get("id", path.name),
                "dataset": record.get("dataset", ""),
                "status": record.get("status", ""),
                "created_at": record.get("created_at", ""),
                "counts": record.get("counts", {}),
                "formats": list(SUPPORTED_FORMATS),
            }
        )
    return summaries


def report_bytes(base: Path, audit_id: str, fmt: str) -> tuple[bytes, str, str]:
    """Return ``(body, media type, filename)`` for a stored report file."""
    if fmt not in SUPPORTED_FORMATS:
        raise UploadError(
            f"unsupported report format {fmt!r}; supported: {', '.join(SUPPORTED_FORMATS)}",
            code="bad_format",
        )
    target = _safe_dir(base, audit_id)
    name = REPORT_JSON_NAME if fmt == "json" else REPORT_CSV_NAME
    path = target / name
    if not path.is_file():
        raise FileNotFoundError(audit_id)
    return (
        path.read_bytes(),
        "application/json" if fmt == "json" else "text/csv",
        f"upload-audit-{audit_id}.{fmt}",
    )


__all__ = [
    "AUDIT_ID_RE",
    "CSV_COLUMNS",
    "REPORT_CSV_NAME",
    "REPORT_JSON_NAME",
    "SUPPORTED_FORMATS",
    "VERDICTS",
    "build_report",
    "list_reports",
    "load_report",
    "new_audit_id",
    "persist_report",
    "render_csv",
    "render_json",
    "report_bytes",
]
