from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from .core import (
    STATUS_FAILED,
    download_all,
    make_loader,
    write_manifests,
    write_summary,
)
from .hints import (
    DEFAULT_HINTS_PATH,
    HintsError,
    load_hints,
)
from .registry import (
    DEFAULT_RAW_ROOT,
    DEFAULT_REGISTRY_PATH,
    RegistryError,
    load_registry,
)

_MARKER = "pyproject.toml"


def find_project_root(start: Path | None = None) -> Path:
    """Walk up from ``start`` looking for the directory holding ``pyproject.toml``.

    Lets the CLI be run from anywhere in the repo without passing paths every time.
    """
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / _MARKER).is_file():
            return candidate
    return Path.cwd()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m datacard_auditor.download",
        description=(
            "Download the Hugging Face datasets listed in the pilot registry. "
            "Reads registry.csv only; never writes to it."
        ),
    )
    parser.add_argument(
        "--registry",
        type=Path,
        default=None,
        help=f"registry CSV to read (default: <project root>/{DEFAULT_REGISTRY_PATH})",
    )
    parser.add_argument(
        "--raw-root",
        type=Path,
        default=None,
        help=f"directory to store datasets in (default: <project root>/{DEFAULT_RAW_ROOT})",
    )
    parser.add_argument(
        "--hints",
        type=Path,
        default=None,
        help=(
            "JSON file of per-dataset load instructions for datasets a plain "
            f"load_dataset() cannot fetch correctly (default: <project root>/{DEFAULT_HINTS_PATH})"
        ),
    )
    parser.add_argument(
        "--only",
        action="append",
        default=[],
        metavar="DATASET_NAME",
        help="restrict the run to this dataset; repeatable",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="print the resolved plan and exit without downloading",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="replace existing downloads (without this flag existing data is never touched)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    root = find_project_root()
    registry_path = args.registry or root / DEFAULT_REGISTRY_PATH
    raw_root = args.raw_root or root / DEFAULT_RAW_ROOT
    hints_path = args.hints if args.hints is not None else root / DEFAULT_HINTS_PATH

    try:
        records = load_registry(registry_path)
    except RegistryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    try:
        hints = load_hints(hints_path)
    except HintsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.only:
        wanted = set(args.only)
        records = [record for record in records if record.dataset_name in wanted]
        missing = wanted - {record.dataset_name for record in records}
        if missing:
            print(f"error: not in registry: {sorted(missing)}", file=sys.stderr)
            return 2

    if args.list:
        print(f"registry: {registry_path}")
        print(f"raw root: {raw_root}")
        print(f"datasets: {len(records)}")
        for record in records:
            revision = record.revision or "NO PIN (registry does not establish one)"
            print(f"  {record.dataset_name} -> {raw_root / record.slug}  rev={revision}")
        return 0

    results = download_all(records, raw_root, make_loader(hints), force=args.force)

    write_manifests(raw_root, results)
    summary_path = write_summary(raw_root, results)

    for result in results:
        line = f"{result.status:<28} {result.dataset_name}"
        if result.status == STATUS_FAILED:
            line += f"  [{result.error_type}: {result.error}]"
        print(line)

    failures = [result for result in results if result.status == STATUS_FAILED]
    counts: dict[str, int] = {}
    for result in results:
        counts[result.status] = counts.get(result.status, 0) + 1

    print("\nsummary:")
    for status in sorted(counts):
        print(f"  {status}: {counts[status]}")
    print(f"  summary file: {summary_path}")

    if failures:
        print(
            json.dumps([{"dataset": f.dataset_name, "error": f.error} for f in failures], indent=2)
        )
    return 1 if failures else 0


__all__ = ["build_parser", "download_all", "find_project_root", "main"]
