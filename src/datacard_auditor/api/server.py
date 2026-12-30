"""HTTP transport for the deterministic audit API.

Standard library only (``http.server``). Exact-path routing, JSON bodies, no
authentication: the server binds loopback by default and no endpoint reads, writes, logs,
or returns a credential. See ``docs/backend-http-api.md`` for the contract; this module
implements it and nothing else.
"""

from __future__ import annotations

import json
import logging
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

from . import service
from .service import ApiError

logger = logging.getLogger(__name__)

MAX_BODY_BYTES = 1024 * 1024

RUN_ID_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{6}Z$")
CLAIM_ID_RE = re.compile(r"^CLM-\d{4}$")


def _envelope(code: str, message: str) -> bytes:
    return (json.dumps({"error": code, "message": message}) + "\n").encode("utf-8")


class ApiHandler(BaseHTTPRequestHandler):
    """One handler instance per request. All state lives on the server object."""

    server_version = "DatacardAuditorAPI/1.0"

    @property
    def _service_paths(self) -> dict:
        return self.server.service_paths  # type: ignore[attr-defined]

    # -- plumbing ------------------------------------------------------------

    def log_message(self, fmt: str, *args: object) -> None:
        logger.info("%s - %s", self.address_string(), fmt % args)

    def _send_json(self, status: int, payload: object) -> None:
        body = (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors()
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, body: bytes, media_type: str, filename: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", media_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self._send_cors()
        self.end_headers()
        self.wfile.write(body)

    def _send_cors(self) -> None:
        # The loopback API carries no credentials and reads none, so a permissive
        # origin policy only lets a local page call it. Documented in
        # docs/backend-http-api.md; without this, file:// pages cannot fetch at all.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_error(self, status: int, code: str, message: str) -> None:
        body = _envelope(code, message)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors()
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> object:
        try:
            length = int(self.headers.get("Content-Length", ""))
        except (TypeError, ValueError) as exc:
            raise ApiError(411, "bad_request", "POST requires a Content-Length header") from exc
        if length > MAX_BODY_BYTES:
            # Drain a bounded prefix so the client observes the 413 instead of a reset.
            # Absurd claimed lengths stop early and drop the connection, so unread bytes
            # can never desynchronise a subsequent request.
            remaining = length
            while remaining > 0 and length - remaining <= MAX_BODY_BYTES + 65536:
                chunk = self.rfile.read(min(65536, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
            self.close_connection = True
            raise ApiError(413, "payload_too_large", "request body exceeds the 1 MiB limit")
        raw = self.rfile.read(length) if length else b""
        if not raw.strip():
            raise ApiError(400, "bad_request", "request body is empty")
        try:
            return json.loads(raw.decode("utf-8"))
        except UnicodeDecodeError as exc:
            raise ApiError(400, "bad_request", "request body is not valid UTF-8 text") from exc
        except ValueError as exc:
            raise ApiError(400, "bad_request", "request body is not valid JSON") from exc

    def _run_id_or_400(self, value: str) -> str:
        if not RUN_ID_RE.match(value):
            raise ApiError(400, "bad_request", f"malformed audit id {value!r}")
        return value

    def _claim_id_or_400(self, value: str) -> str:
        if not CLAIM_ID_RE.match(value):
            raise ApiError(400, "bad_request", f"malformed claim id {value!r}")
        return value

    def _upload_id_or_400(self, value: str) -> str:
        from datacard_auditor.upload_reports import AUDIT_ID_RE

        if not AUDIT_ID_RE.match(value):
            raise ApiError(400, "bad_request", f"malformed audit id {value!r}")
        return value

    # -- routing ---------------------------------------------------------------

    def do_GET(self) -> None:
        try:
            self._route_get()
        except ApiError as exc:
            self._send_error(exc.status, exc.code, exc.message)
        except BrokenPipeError:
            pass
        except Exception:
            logger.exception("unhandled error serving GET %s", self.path)
            self._send_error(500, "internal", "unexpected error")

    def do_POST(self) -> None:
        try:
            self._route_post()
        except ApiError as exc:
            self._send_error(exc.status, exc.code, exc.message)
        except BrokenPipeError:
            pass
        except Exception:
            logger.exception("unhandled error serving POST %s", self.path)
            self._send_error(500, "internal", "unexpected error")

    def _method_not_allowed(self) -> None:
        self._send_error(405, "method_not_allowed", f"method {self.command} is not supported here")

    def do_PUT(self) -> None:
        self._method_not_allowed()

    def do_DELETE(self) -> None:
        self._method_not_allowed()

    def do_PATCH(self) -> None:
        self._method_not_allowed()

    def do_OPTIONS(self) -> None:
        # CORS preflight. No credentials are involved, so any origin may proceed to the
        # loopback API; the substantive method checks still apply afterwards.
        self.send_response(204)
        self._send_cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _route_get(self) -> None:
        parts = [p for p in urlparse(self.path).path.split("/") if p]
        if any(unquote(p) in (".", "..") for p in parts):
            self._send_error(400, "bad_request", "path traversal is not accepted")
            return
        paths = self._service_paths
        if parts == ["api", "health"]:
            self._send_json(
                200,
                {
                    "status": "ok",
                    "protocol_version": "1.1",
                    "prompt_version": "extract-v3",
                    "method": "deterministic",
                    "model_ready": service.model_ready(),
                },
            )
            return
        if parts == ["api", "datasets"]:
            self._send_json(
                200,
                {
                    "datasets": service.list_datasets(
                        registry_csv=paths["registry_csv"],
                        cards_dir=paths["cards_dir"],
                        raw_root=paths["raw_root"],
                        gold_csv=paths["gold_csv"],
                    )
                },
            )
            return
        if parts == ["api", "audits"]:
            self._send_json(200, {"runs": service.list_runs(paths["runs_base"])})
            return
        if parts == ["api", "reports"]:
            self._send_json(200, {"reports": service.list_reports(paths["runs_base"])})
            return
        if parts == ["api", "upload-audits"]:
            self._send_json(200, {"audits": service.list_upload_audits(paths["uploads_base"])})
            return
        if len(parts) == 3 and parts[:2] == ["api", "upload-audits"]:
            audit_id = self._upload_id_or_400(parts[2])
            self._send_json(
                200,
                {"audit": service.get_upload_audit(paths["uploads_base"], audit_id)},
            )
            return
        if len(parts) == 4 and parts[:2] == ["api", "upload-audits"] and parts[3] == "download":
            audit_id = self._upload_id_or_400(parts[2])
            query = parse_qs(urlparse(self.path).query)
            body, media_type, filename = service.upload_report_bytes(
                paths["uploads_base"], audit_id, (query.get("format", [""])[0] or "")
            )
            self._send_file(body, media_type, filename)
            return
        if len(parts) == 3 and parts[:2] == ["api", "audits"]:
            run_id = self._run_id_or_400(parts[2])
            self._send_json(200, {"run": service.get_run(paths["runs_base"], run_id)})
            return
        if len(parts) == 4 and parts[:2] == ["api", "audits"] and parts[3] == "results":
            run_id = self._run_id_or_400(parts[2])
            record = service.get_run(paths["runs_base"], run_id)
            self._send_json(
                200,
                {
                    "id": record["id"],
                    "dataset": record.get("dataset"),
                    "status": record.get("status"),
                    "summary": record.get("summary"),
                    "claims": record.get("claims", []),
                },
            )
            return
        if len(parts) == 5 and parts[:2] == ["api", "audits"] and parts[3] == "claims":
            run_id = self._run_id_or_400(parts[2])
            claim_id = self._claim_id_or_400(parts[4])
            self._send_json(200, service.get_claim(paths["runs_base"], run_id, claim_id))
            return
        if len(parts) == 4 and parts[:2] == ["api", "reports"] and parts[3] == "download":
            run_id = self._run_id_or_400(parts[2])
            query = parse_qs(urlparse(self.path).query)
            body, media_type, filename = service.report_bytes(
                paths["runs_base"], run_id, (query.get("format", [""])[0] or "")
            )
            self._send_file(body, media_type, filename)
            return
        self._send_error(404, "unknown_route", f"no route for {self.command} {self.path}")

    def _route_post(self) -> None:
        parts = [p for p in urlparse(self.path).path.split("/") if p]
        if parts == ["api", "extractions"]:
            self._route_post_extraction()
            return
        if parts == ["api", "extraction-audits"]:
            self._route_post_extraction_audit()
            return
        if parts == ["api", "upload-audits"]:
            self._route_post_upload_audit()
            return
        if parts != ["api", "audits"]:
            if len(parts) >= 2 and parts[0] == "api":
                self._send_error(
                    405, "method_not_allowed", f"method {self.command} is not supported here"
                )
            else:
                self._send_error(404, "unknown_route", f"no route for {self.command} {self.path}")
            return
        payload = self._read_json_body()
        if not isinstance(payload, dict):
            raise ApiError(400, "bad_request", "request body must be a JSON object")
        dataset = payload.get("dataset")
        if not isinstance(dataset, str) or not dataset.strip():
            raise ApiError(400, "bad_request", "field 'dataset' is required and must be a string")
        method = payload.get("method", "deterministic")
        if method != "deterministic":
            raise ApiError(
                501,
                "extraction_not_supported",
                "only method 'deterministic' is supported over HTTP; "
                "LLM extraction stays in the operator CLI so credentials "
                "never enter the browser path",
            )
        documentation = payload.get("documentation", "")
        if documentation is not None and not isinstance(documentation, str):
            raise ApiError(400, "bad_request", "field 'documentation' must be a string")
        notes = payload.get("notes", "")
        if notes is not None and not isinstance(notes, str):
            raise ApiError(400, "bad_request", "field 'notes' must be a string")
        paths = self._service_paths
        record = service.run_deterministic_audit(
            dataset.strip(),
            documentation=documentation or "",
            notes=notes or "",
            gold_csv=paths["gold_csv"],
            raw_root=paths["raw_root"],
            runs_base=paths["runs_base"],
        )
        self._send_json(201, {"run": record})

    def _route_post_extraction(self) -> None:
        """Run one LLM extraction through the existing pipeline.

        Produces unscored drafts only. The provider client is built from the server
        environment here, so a browser never sees, sends, or stores a credential — and
        when none is configured the request fails before any model is contacted.
        """
        documentation, model, max_attempts = self._extraction_request_payload()
        record = service.run_llm_extraction(
            documentation,
            model=model,
            max_attempts=max_attempts,
        )
        self._send_json(200, record)

    def _extraction_request_payload(self):
        """Parse the shared body of the extraction and extraction-audit routes."""
        from datacard_auditor.llm.types import Documentation

        payload = self._read_json_body()
        if not isinstance(payload, dict):
            raise ApiError(400, "bad_request", "request body must be a JSON object")
        documentation = payload.get("documentation")
        if not isinstance(documentation, dict):
            raise ApiError(
                400,
                "bad_request",
                "field 'documentation' is required and must be an object with 'dataset' and 'text'",
            )
        dataset = documentation.get("dataset")
        text = documentation.get("text")
        if not isinstance(dataset, str) or not dataset.strip():
            raise ApiError(
                400, "bad_request", "field 'documentation.dataset' is required and must be a string"
            )
        if not isinstance(text, str) or not text.strip():
            raise ApiError(
                400, "bad_request", "field 'documentation.text' is required and must be non-empty"
            )
        model = payload.get("model", "")
        if model is not None and not isinstance(model, str):
            raise ApiError(400, "bad_request", "field 'model' must be a string")
        max_attempts = payload.get("max_attempts", 3)
        return (
            Documentation(dataset=dataset.strip(), text=text),
            (model or "").strip(),
            max_attempts,
        )

    def _route_post_extraction_audit(self) -> None:
        """Extract claims from documentation and verify them against the dataset.

        Same credential handling as the extraction route: the provider client is
        built server-side, and the model sees documentation only. The dataset table
        is read afterwards by the deterministic checkers.
        """
        documentation, model, max_attempts = self._extraction_request_payload()
        record = service.run_extraction_audit(
            documentation,
            model=model,
            max_attempts=max_attempts,
            raw_root=self._service_paths["raw_root"],
        )
        self._send_json(200, record)

    def _route_post_upload_audit(self) -> None:
        """Audit a user-uploaded CSV against user-supplied documentation.

        The body carries text, not a filesystem path: the browser reads the chosen
        files and posts their contents. The model still sees documentation only;
        the CSV is parsed in memory and handed to the deterministic checkers.
        """
        payload = self._read_json_body()
        if not isinstance(payload, dict):
            raise ApiError(400, "bad_request", "request body must be a JSON object")

        def text_field(name: str, *, required: bool) -> str:
            value = payload.get(name, "")
            if value is None:
                value = ""
            if not isinstance(value, str):
                raise ApiError(400, "bad_request", f"field {name!r} must be a string")
            if required and not value.strip():
                raise ApiError(400, "bad_request", f"field {name!r} is required")
            return value

        dataset = text_field("dataset", required=True)
        csv_text = text_field("csv", required=True)
        documentation = text_field("documentation", required=True)
        csv_filename = text_field("csv_filename", required=False) or "upload.csv"
        documentation_filename = text_field("documentation_filename", required=False)
        model = text_field("model", required=False)
        max_attempts = payload.get("max_attempts", 3)

        record = service.run_upload_audit(
            dataset=dataset,
            csv_text=csv_text,
            csv_filename=csv_filename,
            documentation=documentation,
            documentation_filename=documentation_filename,
            model=model,
            max_attempts=max_attempts,
            uploads_base=self._service_paths["uploads_base"],
        )
        self._send_json(201, {"audit": record})


def make_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    *,
    handler: type[ApiHandler] = ApiHandler,
    server_class: type[ThreadingHTTPServer] = ThreadingHTTPServer,
    **paths: object,
) -> ThreadingHTTPServer:
    """Build the server. ``paths`` overrides service file locations (used by tests)."""
    defaults: dict = {
        "gold_csv": service.DEFAULT_GOLD_CSV,
        "registry_csv": service.DEFAULT_REGISTRY_CSV,
        "cards_dir": service.DEFAULT_CARDS_DIR,
        "raw_root": service.DEFAULT_RAW_ROOT,
        "runs_base": service.DEFAULT_RUNS_BASE,
        "uploads_base": service.DEFAULT_UPLOADS_BASE,
    }
    defaults.update(paths)
    server = server_class((host, port), handler)
    server.service_paths = defaults  # type: ignore[attr-defined]
    return server


__all__ = ["ApiHandler", "make_server"]
