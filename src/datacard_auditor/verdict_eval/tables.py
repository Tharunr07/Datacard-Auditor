"""Load the part of a dataset that a claim is about.

A scope is a short string recorded per claim in the benchmark:

``""``                      the table as the default loader builds it, all splits joined
``split:train``             one split of that table
``where:column>=value``     rows of that table whose text in ``column`` sorts at or after ``value``
``file:cities.csv``         a CSV the default loader does not read, kept in ``_review-files``
``unavailable``             the publisher never shipped what the claim describes

Checkers and the LLM baseline both read through :class:`TableSource`, so they see the same data.
"""

from __future__ import annotations

import csv
import re
from collections.abc import Callable
from pathlib import Path

from datacard_auditor.checkers.base import Table
from datacard_auditor.checkers.table_io import slug_for, table_for

EXTRA_FILES_DIR = "_review-files"
UNAVAILABLE = "unavailable"
SCOPE_RULES = ("claim", "whole")

_INT = re.compile(r"[+-]?(0|[1-9]\d*)")
_FLOAT = re.compile(r"[+-]?\d+(\.\d+)?([eE][+-]?\d+)?")


class ScopeError(ValueError):
    """A scope is malformed, or names something its table does not have."""


def load_scopes(path: str | Path) -> dict[str, str]:
    """Read ``claim_id`` to scope. Claims that are not listed use the whole table."""
    with Path(path).open(encoding="utf-8", newline="") as f:
        return {r["claim_id"]: r["scope"].strip() for r in csv.DictReader(f)}


def scope_for(claim_id: str, scopes: dict[str, str], rule: str) -> str:
    if rule not in SCOPE_RULES:
        raise ScopeError(f"unknown scope rule {rule!r}; choose from {SCOPE_RULES}")
    return scopes.get(claim_id, "") if rule == "claim" else ""


def _typed(values: list[str]) -> list:
    """Give a CSV column one type. Blank cells become ``None``, and codes like 007 stay text."""
    present = [v for v in values if v != ""]
    convert: Callable = str
    if present and all(_INT.fullmatch(v) for v in present):
        convert = int
    elif present and all(_FLOAT.fullmatch(v) for v in present):
        coded = any(re.match(r"[+-]?0\d", v) for v in present)
        convert = str if coded else float
    return [None if v == "" else convert(v) for v in values]


def read_csv_table(name: str, path: Path) -> Table:
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, [])
        rows = [r for r in reader if r]
    if any(len(r) != len(header) for r in rows):
        raise ScopeError(f"{path.name} has rows of different lengths")
    columns = zip(*rows, strict=True) if rows else [()] * len(header)
    return Table.from_dict(name, {h: _typed(list(c)) for h, c in zip(header, columns, strict=True)})


def _keep_rows(table: Table, keep: list[int]) -> Table:
    return Table.from_dict(
        table.name,
        {c.name: [c.values[i] for i in keep] for c in table.columns},
        config=table.config,
        split_labels=tuple(table.split_labels[i] for i in keep) if table.split_labels else (),
    )


class TableSource:
    """Loads and caches scoped tables. Returns ``None`` when the data is not available."""

    def __init__(
        self, raw_root: str | Path, loader: Callable[[str, str | Path], Table] = table_for
    ) -> None:
        self.raw_root = Path(raw_root)
        self._loader = loader
        self._cache: dict[tuple[str, str], Table | None] = {}

    def __call__(self, dataset: str, scope: str = "") -> Table | None:
        key = (dataset, scope)
        if key not in self._cache:
            self._cache[key] = self._load(dataset, scope)
        return self._cache[key]

    def _load(self, dataset: str, scope: str) -> Table | None:
        if scope == UNAVAILABLE:
            return None
        kind, _, detail = scope.partition(":")
        if kind == "file":
            if not detail or Path(detail).name != detail:
                raise ScopeError(f"{dataset}: {scope!r} must name a file, not a path")
            path = self.raw_root / EXTRA_FILES_DIR / slug_for(dataset) / detail
            return read_csv_table(dataset, path) if path.is_file() else None
        if scope and kind not in ("split", "where"):
            raise ScopeError(f"{dataset}: unknown scope {scope!r}")

        if scope:
            whole = self(dataset)
        elif (self.raw_root / slug_for(dataset)).is_dir():
            whole = self._loader(dataset, self.raw_root)
        else:
            whole = None
        if whole is None or not scope:
            return whole

        if kind == "split":
            part = whole.subset_split(detail)
            if part is None:
                raise ScopeError(f"{dataset} has no split {detail!r}: {whole.available_splits}")
            return part
        column, op, value = detail.partition(">=")
        found = next((c for c in whole.columns if c.name == column), None)
        if not op or found is None:
            raise ScopeError(f"{dataset}: cannot apply {scope!r}")
        return _keep_rows(
            whole, [i for i, v in enumerate(found.values) if v is not None and str(v) >= value]
        )


__all__ = [
    "SCOPE_RULES",
    "UNAVAILABLE",
    "ScopeError",
    "TableSource",
    "load_scopes",
    "read_csv_table",
    "scope_for",
]
