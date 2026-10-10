"""Command line for the deterministic audit API server."""

from __future__ import annotations

import argparse
import contextlib

from .server import make_server


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m datacard_auditor.api",
        description=(
            "Serve the deterministic audit API over loopback HTTP. "
            "Read-only except POST /api/audits, which writes one fresh timestamped "
            "directory per audit and never overwrites. No credentials are read or used."
        ),
    )
    parser.add_argument(
        "--host", default="127.0.0.1", help="interface to bind (default: 127.0.0.1, loopback only)"
    )
    parser.add_argument("--port", type=int, default=8000, help="port to listen on")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    server = make_server(args.host, args.port)
    print(f"serving deterministic audit API on http://{args.host}:{args.port} (Ctrl+C to stop)")
    with contextlib.suppress(KeyboardInterrupt):
        server.serve_forever()
    return 0


__all__ = ["build_parser", "main"]


if __name__ == "__main__":
    raise SystemExit(main())
