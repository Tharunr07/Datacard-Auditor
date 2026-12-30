"""Start the website and its API together.

    python -m datacard_auditor.web            # opens the website in your browser
    python -m datacard_auditor.web --ask-key  # asks for a model key first, without showing it

Both are served from one address on this computer. Pages from other sites are refused, because a
request to audit a CSV spends the owner's model credit.
"""

from __future__ import annotations

import argparse
import contextlib
import getpass
import os
import webbrowser
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from .api.server import ApiHandler, make_server
from .api.service import model_ready
from .llm.providers import ENV_API_KEY, ENV_BASE_URL, ENV_MIN_REQUEST_INTERVAL, ENV_MODEL

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
}
# Tells the pages that the API is at the same address, so nothing has to be set up in Settings.
MARK = b'<meta name="dca-local-api" content="same-address">'
DEFAULT_KEY_SETTINGS = {
    ENV_BASE_URL: "https://openrouter.ai/api/v1",
    ENV_MODEL: "openai/gpt-oss-120b",
    ENV_MIN_REQUEST_INTERVAL: "3.5",
}


class WebHandler(ApiHandler):
    """The API, plus the website's files."""

    def _send_cors(self) -> None:
        """The website shares this address, so no other site needs access."""

    def _from_this_site(self) -> bool:
        host = self.headers.get("Host", "")
        port = self.server.server_address[1]
        if host not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return False
        origin = self.headers.get("Origin")
        return origin is None or origin == f"http://{host}"

    def _refuse(self) -> None:
        self.close_connection = True
        self._send_error(403, "forbidden", "only this website may use this address")

    def do_POST(self) -> None:  # noqa: N802
        if self._from_this_site():
            super().do_POST()
        else:
            self._refuse()

    def do_GET(self) -> None:  # noqa: N802
        if not self._from_this_site():
            self._refuse()
            return
        path = unquote(urlparse(self.path).path)
        if path.startswith("/api/"):
            super().do_GET()
            return
        try:
            file = (FRONTEND / (path.lstrip("/") or "index.html")).resolve()
            found = file.is_relative_to(FRONTEND) and file.suffix in TYPES and file.is_file()
        except (OSError, ValueError):
            found = False
        if not found:
            self._send_error(404, "unknown_route", "no such page")
            return
        body = file.read_bytes()
        if file.suffix == ".html":
            body = body.replace(b"<head>", b"<head>\n" + MARK, 1)
        self.send_response(200)
        self.send_header("Content-Type", TYPES[file.suffix])
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with contextlib.suppress(ConnectionError):
            self.wfile.write(body)


class WebServer(ThreadingHTTPServer):
    # On Windows, reusing an address lets two programs share a port and answer in turns.
    allow_reuse_address = os.name != "nt"


def start(port: int, tries: int = 10, **paths: object) -> ThreadingHTTPServer:
    """Bind the first free port from ``port`` on."""
    for candidate in range(port, port + tries):
        try:
            return make_server(
                "127.0.0.1", candidate, handler=WebHandler, server_class=WebServer, **paths
            )
        except OSError:
            continue
    raise OSError(f"no free port from {port} to {port + tries - 1}")


def ask_key() -> None:
    """Keep a key for this process only. Settings already in the environment win."""
    print("Auditing your own CSV needs a model key (OpenRouter unless you set another provider).")
    print("Each audit sends the README to that provider, which may charge for it.")
    key = getpass.getpass("Paste your key, or press Enter to go on without one (it stays hidden): ")
    if key.strip():
        for name, value in DEFAULT_KEY_SETTINGS.items():
            os.environ.setdefault(name, value)
        os.environ[os.environ.get("DATACARD_LLM_API_KEY_ENV") or ENV_API_KEY] = key.strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m datacard_auditor.web", description="Start the website and its API."
    )
    parser.add_argument("--port", type=int, default=8080, help="first port to try (default: 8080)")
    parser.add_argument("--ask-key", action="store_true", help="ask for a model key first")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser window")
    args = parser.parse_args(argv)
    if not (FRONTEND / "index.html").is_file():
        print("The website's files are missing. Run this from a copy of the project's repository.")
        return 2
    if args.ask_key and not model_ready():
        ask_key()
    try:
        server = start(args.port)
    except OSError as exc:
        print(f"Could not start: {exc}")
        return 1
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"DataCard Auditor is running at {url}")
    print(
        "Model key: set."
        if model_ready()
        else "Model key: not set. The demo works, but auditing your own CSV needs one (--ask-key)."
    )
    print("Leave this window open. Press Ctrl+C to stop.", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    with contextlib.suppress(KeyboardInterrupt):
        server.serve_forever()
    server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
