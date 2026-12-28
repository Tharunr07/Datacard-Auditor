"""Explicit value-based type inference for column-schema claims.

Data cards state column types in prose, and a column's storage dtype is not its
meaning: pandas will happily turn ``00123`` into ``123``, and an ``int64`` column can
hold categories. Inference here therefore works from the values themselves, never
from a library's automatic dtype guess.

Normalized types
----------------
``text``, ``integer``, ``decimal``, ``date``.

Exact inference rules
---------------------
Missing cells are ignored for inference but counted separately. A cell is absent
when it is ``None``, NaN/NaT, or an empty/whitespace-only string. Surrounding
whitespace is ignored when reading a present value.

``integer``
    Every non-empty value is a strict integer representation
    ``[+-]?(0|[1-9][0-9]*)``. ``12``, ``0`` and ``-5`` qualify. Leading zeros
    disqualify a value: ``00123`` is an identifier, not the integer 123.
``decimal``
    Every non-empty value is a numeric representation with explicit decimal
    precision: ``[+-]?((0|[1-9][0-9]*)\\.[0-9]+|\\.[0-9]+)``, optionally in
    scientific notation, or a float object. ``1.5``, ``-0.25`` and ``1e-05``
    qualify; ``1`` does not, so integer and decimal stay distinguishable. A float
    object is decimal even when integral (``1.0``), because its representation is
    fractional. Thousands separators and currency symbols are not accepted.
``date``
    Every non-empty value is an unambiguous ISO-8601 calendar date ``YYYY-MM-DD``
    (validated as a real date) or an ISO datetime beginning with one
    (``YYYY-MM-DD[T ]HH:MM[:SS[.ffffff]]``), or a Python date/datetime object.
    Numeric values are never read as dates.
``text``
    Every non-empty value is a string. Text is the storage-level type: a numeric
    or date string is also text, while ``integer``/``decimal``/``date`` are lexical
    refinements of it. A column of plain strings is ``text``.

A column's inferred label is the single refinement shared by every value
(``integer``, ``decimal`` or ``date``), else ``text`` when every value is a string,
else ``mixed``. An entirely empty column is ``empty`` and has no inferable type.
Boolean, container and other non-scalar values are outside the four normalized
types and force ``mixed`` rather than a confident label.

Ambiguous date formats (``01/02/2020``, ``2020/1/2``, ``Jan 2, 2020``) are flagged
rather than read as dates, so a date check can report uncertainty instead of a false
contradiction. A value that is date-shaped but invalid (``2020-02-30``) is flagged
the same way.
"""

from __future__ import annotations

import math
import numbers
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from datacard_auditor._compat import StrEnum

from .base import Column

# --- normalized types ---------------------------------------------------------


class NormalizedType(StrEnum):
    """The four supported types plus the two no-type outcomes."""

    TEXT = "text"
    INTEGER = "integer"
    DECIMAL = "decimal"
    DATE = "date"
    MIXED = "mixed"
    EMPTY = "empty"


SUPPORTED_TYPE_KINDS: tuple[str, ...] = (
    "text",
    "integer",
    "decimal",
    "date",
    # A documented "numeric" column may be either integral or fractional; it is a
    # family, not a fifth normalized type, and mixed integer/decimal values do not
    # satisfy it.
    "numeric",
)

_UNSUPPORTED_TYPE_TOKENS = frozenset(
    {
        "array",
        "binary",
        "bool",
        "boolean",
        "booleano",
        "bytes",
        "category",
        "categorical",
        "complex",
        "currency",
        "date32",
        "date64",
        "datetime",
        "dict",
        "duration",
        "email",
        "enum",
        "geometry",
        "image",
        "interval",
        "json",
        "large_string",
        "list",
        "map",
        "object",
        "ordinal",
        "percentage",
        "struct",
        "time",
        "timestamp",
        "union",
        "url",
        "uuid",
    }
)

_TYPE_ALIASES: dict[str, str] = {
    # text
    "char": "text",
    "character": "text",
    "str": "text",
    "string": "text",
    "text": "text",
    "texto": "text",
    "varchar": "text",
    # integer
    "entero": "integer",
    "int": "integer",
    "int32": "integer",
    "int64": "integer",
    "integer": "integer",
    # decimal
    "decimal": "decimal",
    "double": "decimal",
    "float": "decimal",
    "float32": "decimal",
    "float64": "decimal",
    "flotante": "decimal",
    "real": "decimal",
    # numeric family
    "number": "numeric",
    "numeric": "numeric",
    "numerico": "numeric",
    "numérico": "numeric",
    # date
    "date": "date",
    "fecha": "date",
}

# Words that may follow a type token without turning the expectation into prose.
# ``numeric years`` is still a numeric declaration; ``Age of the patient (years)``
# does not start with a type token and stays descriptive.
_QUALIFIER_WORDS = frozenset(
    {
        "a",
        "an",
        "code",
        "column",
        "columns",
        "count",
        "day",
        "days",
        "entries",
        "entry",
        "field",
        "fields",
        "flag",
        "hour",
        "hours",
        "id",
        "identifier",
        "in",
        "item",
        "items",
        "minute",
        "minutes",
        "month",
        "months",
        "number",
        "of",
        "per",
        "record",
        "records",
        "row",
        "rows",
        "second",
        "seconds",
        "the",
        "type",
        "value",
        "values",
        "year",
        "years",
    }
)


@dataclass(frozen=True)
class ExpectedType:
    """A type declaration parsed from a claim's ``expected_value``.

    ``supported`` is false for a recognized type word the deterministic rules cannot
    adjudicate (``datetime``, ``enum``, ...). ``kind`` is ``"unsupported"`` then.
    """

    raw: str
    kind: str
    supported: bool


_MARKUP = "*`'\""


def _normalise_token(text: str) -> str:
    token = (text or "").strip().strip(_MARKUP).strip()
    if token.endswith("."):
        token = token[:-1].strip()
    return " ".join(token.lower().split())


def _classify_token(token: str) -> str | None:
    kind = _TYPE_ALIASES.get(token)
    if kind is not None:
        return kind
    if token in _UNSUPPORTED_TYPE_TOKENS:
        return "unsupported"
    return None


def parse_expected_type(text: str) -> ExpectedType | None:
    """Parse an *explicit* type declaration, or ``None`` for descriptive prose.

    A type token counts on its own or followed only by qualifier words such as a
    unit (``numeric years``). ``Edad del cliente``, ``Local date (Asia/Kolkata)``
    and ``Age of the patient (years)`` are descriptions and deliberately yield no
    type, so they can never act as an implicit one. Recognized but unadjudicable
    types (``datetime``, ``enum``, ``boolean``) are returned with
    ``supported=False`` so they can never be confirmed either.
    """
    token = _normalise_token(text)
    if not token:
        return None
    kind = _classify_token(token)
    if kind is not None:
        return ExpectedType(raw=text.strip(), kind=kind, supported=kind != "unsupported")
    words = token.split()
    if len(words) < 2 or not all(word in _QUALIFIER_WORDS for word in words[1:]):
        return None
    kind = _classify_token(words[0])
    if kind is None:
        return None
    return ExpectedType(raw=text.strip(), kind=kind, supported=kind != "unsupported")


# --- value reading ------------------------------------------------------------

_INTEGER_RE = re.compile(r"^[+-]?(?:0|[1-9]\d*)$")
_DECIMAL_RE = re.compile(r"^[+-]?(?:(?:0|[1-9]\d*)\.\d+|\.\d+)$")
# Scientific notation is still a numeric representation requiring a decimal
# interpretation (1e-05 is 0.00001), so it is decimal, never integer.
_EXPONENT_RE = re.compile(r"^[+-]?(?:(?:0|[1-9]\d*)(?:\.\d+)?|\.\d+)[eE][+-]?\d+$")
_ISO_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_ISO_DATETIME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?$")
# Formats we deliberately refuse to read as dates: they are ambiguous (day/month
# order) or non-ISO. Recognising that a value *looks* date-shaped is what lets a
# date check report uncertainty instead of a false contradiction.
_DATE_LIKE_RES = (
    re.compile(r"^\d{1,4}[./-]\d{1,2}[./-]\d{1,4}$"),
    re.compile(r"^\d{1,2}\s+[A-Za-z]{3,9},?\s+\d{2,4}$"),
    re.compile(r"^[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{2,4}$"),
)


@dataclass(frozen=True)
class _Reading:
    """What one non-empty cell says about its type."""

    rendered: str
    is_text: bool = False
    is_integer: bool = False
    is_decimal: bool = False
    is_date: bool = False
    date_like: bool = False


def _is_absent(value: object) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and not value.strip():
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    try:
        # NaN and NaT are not equal to themselves; pd.NA raises on truth-testing.
        if value != value:
            return True
    except (TypeError, ValueError):
        pass
    return False


def _valid_iso_date(raw: str) -> bool:
    try:
        date.fromisoformat(raw[:10])
    except ValueError:
        return False
    return True


def _looks_date_like(raw: str) -> bool:
    return any(pattern.fullmatch(raw) for pattern in _DATE_LIKE_RES)


def _reading_from_text(raw: str, *, is_text: bool) -> _Reading:
    iso_match = bool(_ISO_DATE_RE.fullmatch(raw) or _ISO_DATETIME_RE.fullmatch(raw))
    is_date = iso_match and _valid_iso_date(raw)
    return _Reading(
        rendered=raw,
        is_text=is_text,
        is_integer=bool(_INTEGER_RE.fullmatch(raw)),
        is_decimal=bool(_DECIMAL_RE.fullmatch(raw) or _EXPONENT_RE.fullmatch(raw)),
        is_date=is_date,
        date_like=not is_date and _looks_date_like(raw),
    )


def _read_value(value: object) -> _Reading | None:
    """Classify one cell, or ``None`` when it is absent."""
    if _is_absent(value):
        return None
    if isinstance(value, bool):
        # Booleans are outside the four normalized types.
        return _Reading(rendered=str(value))
    if isinstance(value, (datetime, date)):
        return _Reading(rendered=str(value), is_date=True)
    if isinstance(value, str):
        return _reading_from_text(value.strip(), is_text=True)
    if isinstance(value, Decimal):
        if not value.is_finite():
            return _Reading(rendered=str(value))
        if value == value.to_integral_value():
            return _Reading(rendered=str(value), is_integer=True)
        return _Reading(rendered=str(value), is_decimal=True)
    if isinstance(value, numbers.Integral):
        return _Reading(rendered=str(value), is_integer=True)
    if isinstance(value, numbers.Real):
        if not math.isfinite(float(value)):
            return _Reading(rendered=str(value))
        # A float object is decimal even when integral (1.0) and even when its
        # string form is exponential (1e-05): its representation is fractional.
        return _Reading(rendered=str(value), is_decimal=True)
    return _Reading(rendered=str(value))


# --- column inference ---------------------------------------------------------


@dataclass(frozen=True)
class TypeInference:
    """The type facts inferred from one column's values.

    ``all_*`` say whether *every* present value is compatible with that normalized
    type. They are kept separately from ``inferred`` because a column can be
    unambiguously text while also being a valid date column (a date string is still
    a string).
    """

    inferred: NormalizedType
    present: int
    missing: int
    blank_strings: int
    all_text: bool
    all_integer: bool
    all_decimal: bool
    all_date: bool
    has_unrecognized_date_like: bool
    samples: tuple[str, ...] = ()

    def accepts(self, kind: str) -> bool:
        """Whether every present value is compatible with ``kind``.

        A ``mixed`` or ``empty`` column accepts nothing: uncertainty must never be
        read as agreement.
        """
        if self.inferred in (NormalizedType.MIXED, NormalizedType.EMPTY):
            return False
        if kind == "text":
            return self.all_text
        if kind == "integer":
            return self.all_integer
        if kind == "decimal":
            return self.all_decimal
        if kind == "date":
            return self.all_date
        if kind == "numeric":
            return self.all_integer or self.all_decimal
        raise ValueError(f"unknown normalized type: {kind!r}")


def infer_column_type(column: Column) -> TypeInference:
    """Infer a normalized type from the column's values, never from its dtype."""
    readings: list[_Reading] = []
    missing = 0
    blank = 0
    for value in column.values:
        if isinstance(value, str) and not value.strip():
            blank += 1
        reading = _read_value(value)
        if reading is None:
            missing += 1
            continue
        readings.append(reading)

    samples: list[str] = []
    for reading in readings:
        if reading.rendered not in samples:
            samples.append(reading.rendered)
        if len(samples) == 8:
            break

    if not readings:
        return TypeInference(
            inferred=NormalizedType.EMPTY,
            present=0,
            missing=missing,
            blank_strings=blank,
            all_text=False,
            all_integer=False,
            all_decimal=False,
            all_date=False,
            has_unrecognized_date_like=False,
            samples=(),
        )

    all_text = all(r.is_text for r in readings)
    all_integer = all(r.is_integer for r in readings)
    all_decimal = all(r.is_decimal for r in readings)
    all_date = all(r.is_date for r in readings)

    refinements = set()
    for r in readings:
        if r.is_integer:
            refinements.add(NormalizedType.INTEGER)
        if r.is_decimal:
            refinements.add(NormalizedType.DECIMAL)
        if r.is_date:
            refinements.add(NormalizedType.DATE)

    if all_date:
        inferred = NormalizedType.DATE
    elif all_integer:
        inferred = NormalizedType.INTEGER
    elif all_decimal:
        inferred = NormalizedType.DECIMAL
    elif all_text and not refinements:
        inferred = NormalizedType.TEXT
    else:
        inferred = NormalizedType.MIXED

    return TypeInference(
        inferred=inferred,
        present=len(readings),
        missing=missing,
        blank_strings=blank,
        all_text=all_text,
        all_integer=all_integer,
        all_decimal=all_decimal,
        all_date=all_date,
        has_unrecognized_date_like=any(r.date_like for r in readings) and not all_date,
        samples=tuple(samples),
    )


__all__ = [
    "SUPPORTED_TYPE_KINDS",
    "ExpectedType",
    "NormalizedType",
    "TypeInference",
    "infer_column_type",
    "parse_expected_type",
]
