"""User-supplied CSV uploads for the local audit application.

Transport is **JSON text**, not multipart: the browser reads the chosen file and
posts its text alongside the documentation. No upload is ever written to a
temporary file by this module, so there is nothing to leak or clean up; parsing
happens entirely in memory.

Parsing rules (all enforced here, never merely requested in the UI):

* only ``.csv`` filenames are accepted;
* the text is capped at :data:`MAX_CSV_CHARS`, :data:`MAX_CSV_ROWS` data rows and
  :data:`MAX_CSV_COLUMNS` columns;
* an empty file, a file containing NUL or Unicode replacement characters (a sign
  of decoding damage), a missing/empty/duplicate header, a ragged row, or a
  ``csv`` syntax error is rejected with a human-readable :class:`UploadError`;
* a leading UTF-8 BOM is removed; nothing else is rewritten;
* cells are kept verbatim. Only an exactly empty cell becomes ``None`` (missing),
  and a column is converted to ``int``/``float`` only when *every* non-empty
  value is an unambiguous strict integer/decimal under the same rules the
  column-type checker uses. A column with leading-zero identifiers therefore
  stays text: ``00123`` is never turned into ``123``.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from dataclasses import dataclass

from datacard_auditor.checkers.base import Column, Table
from datacard_auditor.checkers.column_types import NormalizedType, infer_column_type

MAX_CSV_CHARS = 512_000
MAX_CSV_ROWS = 50_000
MAX_CSV_COLUMNS = 500
MAX_DATASET_NAME_CHARS = 200
MAX_FILENAME_CHARS = 200

CSV_EXTENSIONS: tuple[str, ...] = (".csv",)
DOCUMENTATION_EXTENSIONS: tuple[str, ...] = (".md", ".markdown", ".txt")

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


class UploadError(ValueError):
    """A client-correctable upload problem. The API maps it to ``400``."""

    def __init__(self, message: str, *, code: str = "invalid_upload") -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _extension(name: str) -> str:
    base = name.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    dot = base.rfind(".")
    return base[dot:].lower() if dot >= 0 else ""


def validate_filename(name: str, *, extensions: tuple[str, ...], label: str) -> str:
    """Validate a *metadata* filename: no paths, bounded length, allowed extension."""
    clean = (name or "").strip()
    if not clean:
        raise UploadError(f"{label} filename is required")
    if len(clean) > MAX_FILENAME_CHARS:
        raise UploadError(f"{label} filename is longer than {MAX_FILENAME_CHARS} characters")
    if "/" in clean or "\\" in clean:
        raise UploadError(f"{label} filename must not contain a path: {clean!r}")
    if _CONTROL.search(clean):
        raise UploadError(f"{label} filename contains control characters")
    if _extension(clean) not in extensions:
        allowed = ", ".join(extensions)
        raise UploadError(
            f"unsupported {label} file type {_extension(clean) or '(none)'!r}; supported: {allowed}"
        )
    return clean


def validate_dataset_name(name: str) -> str:
    """A display label only: never used to build a filesystem path."""
    clean = (name or "").strip()
    if not clean:
        raise UploadError("dataset name is required")
    if len(clean) > MAX_DATASET_NAME_CHARS:
        raise UploadError(f"dataset name is longer than {MAX_DATASET_NAME_CHARS} characters")
    if _CONTROL.search(clean):
        raise UploadError("dataset name contains control characters")
    return clean


@dataclass(frozen=True)
class ParsedCsv:
    """A validated upload: the table plus the metadata a report records."""

    table: Table
    rows: int
    columns: int
    chars: int
    sha256: str
    filename: str


def _normalise_header(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip()).casefold()


def _convert_column(values: list) -> list:
    """Convert a column only when its non-empty values are unambiguously numeric.

    Values with surrounding whitespace are left untouched: inference ignores that
    whitespace, but converting would silently rewrite what the user uploaded.
    """
    if any(isinstance(value, str) and value != value.strip() for value in values):
        return values
    column = Column(name="upload", physical_dtype="string", values=tuple(values))
    inference = infer_column_type(column)
    if inference.inferred is NormalizedType.INTEGER:
        return [int(value) if value is not None else None for value in values]
    if inference.inferred is NormalizedType.DECIMAL:
        return [float(value) if value is not None else None for value in values]
    return values


def parse_csv_text(
    text: str, *, filename: str = "upload.csv", dataset: str = "upload"
) -> ParsedCsv:
    """Validate and parse uploaded CSV text into a :class:`Table`.

    ``dataset`` is the display label recorded on the table (and therefore in
    checker evidence); it is never used as a path.

    Raises:
        UploadError: for an unsupported filename, an empty/oversized file, invalid
            text, or malformed CSV structure.
    """
    filename = validate_filename(filename, extensions=CSV_EXTENSIONS, label="CSV")
    if not isinstance(text, str):
        raise UploadError("CSV content must be text")

    if text.startswith("\ufeff"):
        text = text[1:]
    if not text.strip():
        raise UploadError("CSV file is empty")
    if len(text) > MAX_CSV_CHARS:
        raise UploadError(f"CSV is {len(text)} characters; the limit is {MAX_CSV_CHARS}")
    if "\x00" in text:
        raise UploadError("CSV contains NUL characters; it is not valid text")
    if "\ufffd" in text:
        raise UploadError("CSV contains Unicode replacement characters; it is not valid UTF-8 text")

    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        header = next(reader)
    except StopIteration:  # pragma: no cover - empty text is rejected above
        raise UploadError("CSV file is empty") from None
    except csv.Error as exc:
        raise UploadError(f"malformed CSV header: {exc}") from None

    if not header or all(not name.strip() for name in header):
        raise UploadError("CSV header row is missing")
    if len(header) > MAX_CSV_COLUMNS:
        raise UploadError(f"CSV has {len(header)} columns; the limit is {MAX_CSV_COLUMNS}")

    seen: dict[str, str] = {}
    for name in header:
        if not name.strip():
            raise UploadError("CSV header contains an empty column name")
        if _CONTROL.search(name):
            raise UploadError(f"CSV header {name!r} contains control characters")
        key = _normalise_header(name)
        if key in seen:
            raise UploadError(
                f"duplicate CSV header {name!r} (also {seen[key]!r}); "
                "rename one column before uploading"
            )
        seen[key] = name

    raw_rows: list[list[str]] = []
    try:
        for row in reader:
            if not row:
                # A blank line carries no data; trailing newlines are normal.
                continue
            if len(row) != len(header):
                raise UploadError(
                    f"CSV row {len(raw_rows) + 2} has {len(row)} fields; "
                    f"the header has {len(header)}"
                )
            raw_rows.append(row)
            if len(raw_rows) > MAX_CSV_ROWS:
                raise UploadError(
                    f"CSV has more than {MAX_CSV_ROWS} data rows; split it before uploading"
                )
    except csv.Error as exc:
        raise UploadError(f"malformed CSV: {exc}") from None

    data: dict[str, list] = {}
    for index, name in enumerate(header):
        values = [row[index] if row[index] != "" else None for row in raw_rows]
        data[name] = _convert_column(values)

    return ParsedCsv(
        table=Table.from_dict(dataset, data),
        rows=len(raw_rows),
        columns=len(header),
        chars=len(text),
        sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        filename=filename,
    )


__all__ = [
    "CSV_EXTENSIONS",
    "DOCUMENTATION_EXTENSIONS",
    "MAX_CSV_CHARS",
    "MAX_CSV_COLUMNS",
    "MAX_CSV_ROWS",
    "MAX_DATASET_NAME_CHARS",
    "MAX_FILENAME_CHARS",
    "ParsedCsv",
    "UploadError",
    "parse_csv_text",
    "validate_dataset_name",
    "validate_filename",
]
