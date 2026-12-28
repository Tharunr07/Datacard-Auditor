"""LLM-assisted claim extraction from dataset documentation.

Scope, enforced by construction:

* the model is shown **documentation text only** (:class:`Documentation` has no field for
  data);
* it extracts claims only, never verdicts;
* every structural guarantee — verbatim quoting, atomicity, MVP taxonomy, required parameters,
  and stated-only config/split — is checked in code, not merely requested in the prompt;
* deterministic checkers remain the only component that inspects data.

Phase 4 implements extraction and evaluation. Verdict mapping is deliberately absent.
"""

from .errors import (
    CompoundClaimError,
    DocumentationCorruptedError,
    ExtractionError,
    InferredScopeError,
    MalformedOutputError,
    MissingParameterError,
    ProviderError,
    QuoteNotFoundError,
    UnsupportedClaimTypeError,
)
from .evaluation import EvaluationReport, GoldClaim, evaluate, evaluate_against_register, load_gold
from .pipeline import ClaimExtractor, ExtractionResult, RunStatus
from .prompt import build_system_prompt, build_user_prompt, checker_for
from .types import (
    CHECKER_FOR_CLAIM_TYPE,
    MVP_CLAIM_TYPES,
    REQUIRED_PARAMETERS,
    Documentation,
    ExtractedClaim,
    ExtractionRequest,
    LlmClient,
    LlmMessage,
)
from .validate import (
    detect_corruption,
    looks_compound,
    normalise,
    parse_response,
    parse_response_lenient,
    validate_claims,
    validate_claims_individually,
)

__all__ = [
    "CHECKER_FOR_CLAIM_TYPE",
    "MVP_CLAIM_TYPES",
    "REQUIRED_PARAMETERS",
    "ClaimExtractor",
    "CompoundClaimError",
    "Documentation",
    "DocumentationCorruptedError",
    "EvaluationReport",
    "ExtractedClaim",
    "ExtractionError",
    "ExtractionRequest",
    "ExtractionResult",
    "GoldClaim",
    "InferredScopeError",
    "LlmClient",
    "LlmMessage",
    "MalformedOutputError",
    "MissingParameterError",
    "ProviderError",
    "QuoteNotFoundError",
    "RunStatus",
    "UnsupportedClaimTypeError",
    "build_system_prompt",
    "build_user_prompt",
    "checker_for",
    "detect_corruption",
    "evaluate",
    "evaluate_against_register",
    "load_gold",
    "looks_compound",
    "normalise",
    "parse_response",
    "parse_response_lenient",
    "validate_claims",
    "validate_claims_individually",
]
