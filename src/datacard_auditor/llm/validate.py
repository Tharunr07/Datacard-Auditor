"""Deterministic validation of model output.

Everything here is enforced in code rather than requested in the prompt. A prompt is a request;
these are guarantees.

The load-bearing check is :func:`require_verbatim_quote`. A quote that cannot be located in the
documentation is a fabricated quote, and one fabricated quote invalidates the extraction.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections.abc import Iterable

from .errors import (
    CompoundClaimError,
    InferredScopeError,
    MalformedOutputError,
    MissingParameterError,
    QuoteNotFoundError,
    UnsupportedClaimTypeError,
)
from .types import (
    APPROXIMATIONS,
    COUNT_UNITS,
    DUPLICATE_EXPECTATIONS,
    MVP_CLAIM_TYPES,
    REQUIRED_PARAMETERS,
    TESTABILITIES,
    ExtractedClaim,
)

_REPLACEMENT = "�"
_MOJIBAKE = re.compile(r"[�]")
_CJK = re.compile(r"[　-鿿＀-￯]")
_WHITESPACE = re.compile(r"\s+")

_NUMBER = re.compile(r"\d")
_COMPOUND_MARKERS = (" and ", "; ", ", and ", " as well as ")


def normalise(text: str) -> str:
    """Fold whitespace and typographic variants so quoting is robust, not literal.

    Encoding is preserved deliberately: ``NFC`` keeps a corrupted byte sequence corrupted, so
    corruption cannot be silently repaired by normalisation.
    """
    text = unicodedata.normalize("NFC", text or "")
    # Typographic variants are folded so a model that reproduces a quote with curly quotes is
    # not penalised. Escapes are spelled out because the characters themselves are invisible.
    for source, target in (
        ("\u00a0", " "),  # no-break space
        ("\u2018", "'"),  # left single quote
        ("\u2019", "'"),  # right single quote
        ("\u201c", '"'),  # left double quote
        ("\u201d", '"'),  # right double quote
    ):
        text = text.replace(source, target)
    return _WHITESPACE.sub(" ", text).strip()


def detect_corruption(text: str) -> dict:
    """Characterise encoding damage in a documentation body.

    Phase 1 found ``ddzyx/european-football-matches-top5`` stored as mojibake (UTF-8 read as
    CP936), with column names surviving but all prose destroyed.
    """
    if not text:
        return {"corrupted": False, "replacement_chars": 0, "cjk_chars": 0, "ratio": 0.0}
    replacement = len(_MOJIBAKE.findall(text))
    cjk = len(_CJK.findall(text))
    total = max(len(text), 1)
    ratio = (replacement + cjk) / total
    return {
        "corrupted": replacement > 0 or ratio > 0.05,
        "replacement_chars": replacement,
        "cjk_chars": cjk,
        "ratio": round(ratio, 4),
    }


def require_verbatim_quote(quote: str, documentation: str, *, corrupted: bool = False) -> None:
    """Reject a quote that does not appear in the documentation.

    Args:
        quote: The model's ``quote`` field.
        documentation: The documentation the model was shown.
        corrupted: When the documentation is known corrupted, compare with corruption
            characters removed, since a model may quote only the readable fragment.

    Raises:
        QuoteNotFoundError: if the quote cannot be located.
    """
    haystack = normalise(documentation)
    needle = normalise(quote)
    if corrupted:
        haystack = normalise(_MOJIBAKE.sub("", haystack))
        needle = normalise(_MOJIBAKE.sub("", needle))
    if not needle:
        raise QuoteNotFoundError("quote is empty")
    if needle in haystack:
        return
    # Tolerate a model that reproduces a long quote with elision, which the annotation
    # guidelines permit, provided each fragment is itself present.
    if " / " in needle:
        fragments = [normalise(part) for part in needle.split(" / ") if normalise(part)]
        if fragments and all(part in haystack for part in fragments):
            return
    raise QuoteNotFoundError(f"quote not found verbatim in documentation: {quote[:80]!r}")


def looks_compound(quote: str) -> bool:
    """Heuristic: does this quote bundle more than one numeric assertion?

    A single assertion with a range ("2000 - 2026", "123-125 rows") carries one or two numbers
    and no conjunction, so it is not compound. Two numbers joined by "and", or a semicolon,
    usually means two facts were merged.
    """
    lowered = f" {normalise(quote).lower()} "
    if not any(marker in lowered for marker in _COMPOUND_MARKERS):
        return False
    return len(_NUMBER.findall(quote)) >= 2


def require_atomic(quote: str) -> None:
    if looks_compound(quote):
        raise CompoundClaimError(
            f"quote appears to bundle several assertions, split it: {quote[:80]!r}"
        )


def require_supported_type(claim_type: str) -> None:
    if claim_type not in MVP_CLAIM_TYPES:
        raise UnsupportedClaimTypeError(
            f"claim type {claim_type!r} is outside the MVP taxonomy {MVP_CLAIM_TYPES}"
        )


def require_parameters(claim_type: str, claim: ExtractedClaim) -> None:
    for parameter in REQUIRED_PARAMETERS.get(claim_type, ()):
        if not getattr(claim, parameter, None):
            raise MissingParameterError(f"claim type {claim_type!r} requires {parameter!r}")


def require_valid_enums(claim: ExtractedClaim) -> None:
    if claim.testability not in TESTABILITIES:
        raise MalformedOutputError(f"unknown testability {claim.testability!r}")
    if claim.count_unit and claim.count_unit not in COUNT_UNITS:
        raise MalformedOutputError(f"unknown count_unit {claim.count_unit!r}")
    if claim.approximation and claim.approximation not in APPROXIMATIONS:
        raise MalformedOutputError(f"unknown approximation {claim.approximation!r}")
    if claim.duplicate_expectation and claim.duplicate_expectation not in DUPLICATE_EXPECTATIONS:
        raise MalformedOutputError(f"unknown duplicate_expectation {claim.duplicate_expectation!r}")


def require_stated_scope(
    claim: ExtractedClaim, documentation: str, *, corrupted: bool = False
) -> None:
    """Reject a ``config`` or ``split`` the documentation does not name.

    This is the mechanical form of "do not infer". Phase 3 could not distinguish a
    config-scoped claim because the schema had no field for it; now that it does, a value that
    appears nowhere in the documentation is refused rather than recorded.
    """
    haystack = normalise(documentation).lower()
    for field_name in ("config", "split"):
        value = getattr(claim, field_name, "")
        if not value:
            continue
        if normalise(value).lower() not in haystack:
            raise InferredScopeError(
                f"{field_name} {value!r} does not appear in the documentation, so it was "
                "inferred rather than stated"
            )


def _claims_payload(raw: str) -> list:
    """Decode the response envelope and return its raw claim items."""
    if not raw or not raw.strip():
        raise MalformedOutputError("model returned an empty response")
    text = raw.strip()
    fence = "```"
    if text.startswith(fence):
        text = text.split(fence)[1]
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.rsplit(fence, 1)[0].strip()

    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise MalformedOutputError(f"response is not valid JSON: {exc}") from exc

    if not isinstance(payload, dict) or "claims" not in payload:
        raise MalformedOutputError("response must be an object with a 'claims' list")
    items = payload["claims"]
    if not isinstance(items, list):
        raise MalformedOutputError("'claims' must be a list")
    return items


_REQUIRED_ITEM_FIELDS = ("quote", "doc_location", "claim_type", "testability", "expected_value")


def _claim_from_item(index: int, item: object) -> ExtractedClaim:
    """Build one draft, raising :class:`MalformedOutputError` for that item only."""
    if not isinstance(item, dict):
        raise MalformedOutputError(f"claim {index} is not an object")
    missing = [key for key in _REQUIRED_ITEM_FIELDS if not isinstance(item.get(key), str)]
    if missing:
        raise MalformedOutputError(f"claim {index} has non-string or missing {missing}")
    if not item["quote"].strip():
        raise MalformedOutputError(f"claim {index} has an empty quote")
    if not item["doc_location"].strip():
        raise MalformedOutputError(f"claim {index} has an empty doc_location")
    if not item["expected_value"].strip():
        raise MalformedOutputError(f"claim {index} has an empty expected_value")
    return ExtractedClaim(
        quote=item["quote"],
        doc_location=item["doc_location"],
        claim_type=item["claim_type"],
        testability=item["testability"],
        expected_value=item["expected_value"],
        referenced_column=item.get("referenced_column", "") or "",
        count_unit=item.get("count_unit") or None,
        approximation=item.get("approximation") or None,
        duplicate_expectation=item.get("duplicate_expectation") or None,
        config=item.get("config") or "",
        split=item.get("split") or "",
        notes=item.get("notes", "") or "",
    )


def parse_response(raw: str) -> list[ExtractedClaim]:
    """Parse raw model text into :class:`ExtractedClaim` objects.

    Tolerates a fenced code block around the JSON, which models add unprompted.

    Raises:
        MalformedOutputError: if the text is not JSON, lacks a ``claims`` list, or contains
            an item that is not an object with the required string fields.
    """
    return [_claim_from_item(index, item) for index, item in enumerate(_claims_payload(raw))]


def parse_response_lenient(raw: str) -> tuple[list[ExtractedClaim], list[str]]:
    """Parse as many drafts as possible, isolating per-item defects.

    A malformed item is recorded and skipped; a malformed *envelope* (not JSON, no
    ``claims`` list) still raises, because nothing can be recovered from it.

    Returns:
        ``(claims, rejected)`` where ``rejected`` describes each skipped item.
    """
    claims: list[ExtractedClaim] = []
    rejected: list[str] = []
    for index, item in enumerate(_claims_payload(raw)):
        try:
            claims.append(_claim_from_item(index, item))
        except MalformedOutputError as exc:
            rejected.append(str(exc))
    return claims, rejected


def _validate_one(claim: ExtractedClaim, documentation: str, *, corrupted: bool = False) -> None:
    """Apply every structural guardrail to one parsed claim."""
    require_supported_type(claim.claim_type)
    require_atomic(claim.quote)
    require_verbatim_quote(claim.quote, documentation, corrupted=corrupted)
    require_valid_enums(claim)
    require_parameters(claim.claim_type, claim)
    require_stated_scope(claim, documentation, corrupted=corrupted)


def validate_claims(
    claims: Iterable[ExtractedClaim],
    documentation: str,
    *,
    corrupted: bool = False,
) -> list[ExtractedClaim]:
    """Apply every structural guardrail to a parsed claim list.

    Strict: the first invalid claim aborts the whole extraction. Use
    :func:`validate_claims_individually` when one bad claim must not discard the rest.
    """
    validated: list[ExtractedClaim] = []
    for claim in claims:
        _validate_one(claim, documentation, corrupted=corrupted)
        validated.append(claim)
    return validated


def validate_claims_individually(
    claims: Iterable[ExtractedClaim],
    documentation: str,
    *,
    corrupted: bool = False,
) -> tuple[list[ExtractedClaim], list[str]]:
    """Validate claim by claim, recording each rejection instead of aborting.

    Returns:
        ``(accepted, rejected)``. An unexpected exception from one claim is caught
        too: malformed model output must never crash the audit.
    """
    accepted: list[ExtractedClaim] = []
    rejected: list[str] = []
    for index, claim in enumerate(claims):
        try:
            _validate_one(claim, documentation, corrupted=corrupted)
        except Exception as exc:
            rejected.append(
                f"claim {index} ({claim.claim_type!r} at {claim.doc_location!r}): "
                f"{type(exc).__name__}: {exc}"
            )
            continue
        accepted.append(claim)
    return accepted, rejected


__all__ = [
    "detect_corruption",
    "looks_compound",
    "normalise",
    "parse_response",
    "parse_response_lenient",
    "require_atomic",
    "require_parameters",
    "require_stated_scope",
    "require_supported_type",
    "require_valid_enums",
    "require_verbatim_quote",
    "validate_claims",
    "validate_claims_individually",
]
