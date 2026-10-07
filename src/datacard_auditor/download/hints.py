"""Per-dataset load instructions.

Some published datasets cannot be fetched correctly by a plain ``load_dataset(repo_id)``:
the repository may hold media alongside the table, or the CSV may use a delimiter the
sniffer does not detect. Those cases need explicit instructions.

Hints live outside ``registry.csv`` on purpose. The registry records what the *publisher*
states, and adding an operator-side fetch workaround to it would corrupt that record. The
registry is an audit artifact; this is configuration.

A hint may declare:

``data_files``
    Repository-relative file names, or a single glob, to load instead of everything.
``builder``
    Packaged builder to use, e.g. ``csv``. Required to pass builder options such as
    ``delimiter``.
``delimiter``
    Field delimiter to force, e.g. ``";"``.

Filenames are always resolved against the revision recorded in the registry. When a
``builder`` is used the files are addressed as ``hf://datasets/<repo>@<revision>/<file>``,
so the pin still comes from the registry and cannot drift out of sync with it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_HINTS_PATH = Path("pilot/datasets/load_hints.json")

_ALLOWED_KEYS = frozenset({"builder", "data_files", "delimiter", "reason"})


class HintsError(ValueError):
    """The hints file is absent, malformed, or contains an unusable entry."""


@dataclass(frozen=True)
class LoadHint:
    builder: str | None = None
    data_files: tuple[str, ...] = ()
    delimiter: str | None = None
    reason: str = ""

    def files_as_list(self) -> list[str]:
        return list(self.data_files)


@dataclass(frozen=True)
class Hints:
    """Hint lookup, keyed by registry ``dataset_name``."""

    entries: dict[str, LoadHint] = field(default_factory=dict)

    def get(self, dataset_name: str) -> LoadHint | None:
        return self.entries.get(dataset_name)


def parse_hints(payload: dict) -> Hints:
    entries: dict[str, LoadHint] = {}
    for name, raw in payload.items():
        if not isinstance(raw, dict):
            raise HintsError(f"hint for {name!r} must be an object")
        unknown = set(raw) - _ALLOWED_KEYS
        if unknown:
            raise HintsError(f"hint for {name!r} has unknown keys: {sorted(unknown)}")

        data_files = raw.get("data_files") or ()
        if isinstance(data_files, str):
            data_files = (data_files,)
        if not isinstance(data_files, list | tuple) or not all(
            isinstance(item, str) and item for item in data_files
        ):
            raise HintsError(f"hint for {name!r}: data_files must be a string or list of strings")

        entries[name] = LoadHint(
            builder=raw.get("builder"),
            data_files=tuple(data_files),
            delimiter=raw.get("delimiter"),
            reason=raw.get("reason", ""),
        )
    return Hints(entries=entries)


def load_hints(path: str | Path) -> Hints:
    """Read load hints.

    Returns empty hints when the file does not exist, because hints are an optimisation
    rather than a requirement. A file that exists but cannot be parsed is an error.
    """
    hints_path = Path(path)
    if not hints_path.is_file():
        return Hints()
    try:
        payload = json.loads(hints_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise HintsError(f"{hints_path} is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise HintsError(f"{hints_path} must contain a JSON object keyed by dataset name")
    return parse_hints(payload)
