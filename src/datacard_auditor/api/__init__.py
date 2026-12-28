"""Deterministic audit HTTP API (standard library only)."""

from .server import ApiHandler, make_server
from .service import (
    ApiError,
    get_claim,
    get_run,
    get_upload_audit,
    list_datasets,
    list_reports,
    list_runs,
    list_upload_audits,
    report_bytes,
    run_deterministic_audit,
    run_extraction_audit,
    run_llm_extraction,
    run_upload_audit,
    upload_report_bytes,
)

__all__ = [
    "ApiError",
    "ApiHandler",
    "get_claim",
    "get_run",
    "get_upload_audit",
    "list_datasets",
    "list_reports",
    "list_runs",
    "list_upload_audits",
    "make_server",
    "report_bytes",
    "run_deterministic_audit",
    "run_extraction_audit",
    "run_llm_extraction",
    "run_upload_audit",
    "upload_report_bytes",
]
