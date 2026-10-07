"""One real LLM provider adapter.

Implements :class:`~datacard_auditor.llm.types.LlmClient` so the extraction pipeline runs
unchanged against a live model.

Design constraints:

* credentials come from an **environment variable** only. No key is hardcoded, logged, or
  persisted; :class:`LlmConfig` never stores the secret, only the *name* of the variable.
* the model id is required from configuration rather than defaulted, so a request is never
  sent with a model identifier nobody has verified.
* no SDK dependency: the Messages API is a single HTTP call, so the adapter is testable by
  stubbing a transport function.
* the adapter only ever receives the prompt the pipeline built from documentation text. It
  has no access to tables, checker results, or verdicts.

``tests/test_llm_provider.py`` uses a stub transport, so the suite never needs an API key.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field

from .errors import ExtractionError, ProviderError
from .types import LlmMessage

DEFAULT_BASE_URL = "https://api.anthropic.com"
ANTHROPIC_VERSION = "2023-06-01"

ENV_API_KEY = "DATACARD_LLM_API_KEY"
ENV_MODEL = "DATACARD_LLM_MODEL"
ENV_BASE_URL = "DATACARD_LLM_BASE_URL"
ENV_TIMEOUT = "DATACARD_LLM_TIMEOUT"
ENV_API_STYLE = "DATACARD_LLM_API_STYLE"
ENV_MAX_OUTPUT_TOKENS = "DATACARD_LLM_MAX_OUTPUT_TOKENS"
ENV_MIN_REQUEST_INTERVAL = "DATACARD_LLM_MIN_REQUEST_INTERVAL"

# Minimum seconds between provider requests.
#
# Groq's free tier allows 8,000 tokens per minute across the organisation. The largest pilot card
# produces a ~2,900-token prompt (system prompt plus the verbatim documentation block), and a
# reasoning model bills its thinking tokens against the same allowance, so one request can carry
# 4,000-5,000 tokens. That permits fewer than two calls a minute, so requests fired back to back
# exhaust the window partway through the 19 cards and the remainder fail on 429.
#
# 60 s puts a worst-case 5,000-token request at ~5,000 tokens/minute, comfortably inside 8,000,
# and is a round conservative figure rather than a tuned one: the point is that all 19 cards get
# a fair attempt, not that the run is fast. Set to 0 to disable.
DEFAULT_MIN_REQUEST_INTERVAL = 60.0

# Identifies the transport configuration, separately from the generation and protocol
# configurations. Two runs differing only in request pacing are different transport settings.
TRANSPORT_CONFIG_VERSION = "transport-v1"

# Output budget per extraction call. The live Groq run returned JSON truncated mid-object at
# char 374 and char 9046, which is an exhausted output budget rather than a model failure: a
# reasoning model bills its thinking tokens against the same allowance, leaving too little room
# for the claims payload. 4000 was the previous implicit default in the client signature.
DEFAULT_MAX_OUTPUT_TOKENS = 16384

# Identifies the generation configuration so a result can be told apart from one produced under a
# different budget. Bump alongside any change to DEFAULT_MAX_OUTPUT_TOKENS or the retry policy.
GENERATION_CONFIG_VERSION = "gen-v1"

# Request/response dialects. The base URL alone does not say which one to speak: Anthropic's
# Messages API and the OpenAI-compatible chat-completions API differ in path, auth header and
# response shape. The style is therefore explicit, either from the environment or derived from
# the configured host, and is recorded in the result metadata.
API_STYLE_ANTHROPIC = "anthropic"
API_STYLE_OPENAI = "openai"

# Hosts known to speak the Anthropic Messages dialect. Anything else is treated as
# OpenAI-compatible, which is the de facto standard for hosted inference endpoints.
#
# The default was inverted deliberately. An allowlist of OpenAI-compatible hosts meant any newly
# configured provider fell through to the Anthropic dialect and produced a request that could not
# succeed, so switching providers required a code change. Treating the *Anthropic* dialect as the
# exception instead means an unrecognised OpenAI-compatible endpoint works as configured, while an
# operator who genuinely needs the Messages API can still say so via DATACARD_LLM_API_STYLE.
#
# This selects a request shape for the host the operator configured, never a different host: no
# fallback to another provider or model can happen here.
ANTHROPIC_HOSTS = ("api.anthropic.com",)


class ConfigurationError(ExtractionError):
    """Required configuration is absent or unusable."""


class MissingCredentialError(ConfigurationError):
    """The credential environment variable is unset or empty.

    Raised at construction, not at request time, so a live run fails immediately and loudly
    instead of silently producing nothing.
    """


@dataclass(frozen=True)
class LlmConfig:
    """Provider configuration.

    Holds the *name* of the environment variable holding the credential, never the credential
    itself.
    """

    model: str
    api_key_env: str = ENV_API_KEY
    base_url: str = DEFAULT_BASE_URL
    timeout: float = 120.0
    temperature: float | None = None
    api_style: str = API_STYLE_ANTHROPIC
    max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS
    min_request_interval: float = DEFAULT_MIN_REQUEST_INTERVAL

    @property
    def endpoint(self) -> str:
        base = self.base_url.rstrip("/")
        if self.api_style == API_STYLE_OPENAI:
            # OpenAI-compatible hosts publish the version segment in the base URL
            # (https://api.groq.com/openai/v1, https://host/v1), so only the path is appended.
            # An operator who supplies the full path already gets no duplicate segment.
            if base.endswith("/chat/completions"):
                return base
            return f"{base}/chat/completions"
        if base.endswith("/messages"):
            return base
        return f"{base}/v1/messages"

    @property
    def provider(self) -> str:
        """Provider label recorded in results, derived from the configured host.

        A label, not routing: nothing switches behaviour on it. Falling back to the host keeps a
        newly configured provider correctly identified in metadata without a code change.
        """
        host = _host_of(self.base_url)
        for needle, label in (
            ("groq", "groq"),
            ("anthropic", "anthropic"),
            ("openai", "openai"),
        ):
            if needle in host:
                return label
        # Strip a leading "api." so metadata reads "together" rather than "api.together.xyz".
        bare = host[4:] if host.startswith("api.") else host
        bare = bare.split(".", 1)[0]
        return bare or "unknown"

    @classmethod
    def from_env(cls, environ: dict[str, str] | None = None) -> LlmConfig:
        """Build configuration from the environment.

        Raises:
            ConfigurationError: if the model is not set, so no invented identifier is sent.
            MissingCredentialError: if the credential variable is unset or blank.
        """
        env = os.environ if environ is None else environ

        model = (env.get(ENV_MODEL) or "").strip()
        if not model:
            raise ConfigurationError(
                f"{ENV_MODEL} is not set. Set it to a model id you have verified against your "
                "provider, for example an OpenAI-compatible or Anthropic model. It is "
                "deliberately not defaulted so a request is never sent with an unverified "
                "identifier."
            )

        api_key_env = (env.get("DATACARD_LLM_API_KEY_ENV") or ENV_API_KEY).strip()
        key = (env.get(api_key_env) or "").strip()
        if not key:
            raise MissingCredentialError(
                f"{api_key_env} is not set. Export your provider credential, for example "
                f"{api_key_env}=... , or run with --dry-run to exercise the pipeline "
                "without a live call. Tests use a stub transport and need no credential."
            )

        raw_timeout = (env.get(ENV_TIMEOUT) or "").strip()
        try:
            timeout = float(raw_timeout) if raw_timeout else 120.0
        except ValueError as exc:
            raise ConfigurationError(f"{ENV_TIMEOUT} must be a number") from exc

        base_url = (env.get(ENV_BASE_URL) or DEFAULT_BASE_URL).strip()
        api_style = (env.get(ENV_API_STYLE) or "").strip().lower() or _infer_api_style(base_url)

        raw_max_output = (env.get(ENV_MAX_OUTPUT_TOKENS) or "").strip()
        try:
            max_output_tokens = int(raw_max_output) if raw_max_output else DEFAULT_MAX_OUTPUT_TOKENS
        except ValueError as exc:
            raise ConfigurationError(
                f"{ENV_MAX_OUTPUT_TOKENS} must be an integer, got {raw_max_output!r}"
            ) from exc
        if max_output_tokens < 1:
            raise ConfigurationError(f"{ENV_MAX_OUTPUT_TOKENS} must be positive")

        raw_interval = (env.get(ENV_MIN_REQUEST_INTERVAL) or "").strip()
        try:
            min_request_interval = (
                float(raw_interval) if raw_interval else DEFAULT_MIN_REQUEST_INTERVAL
            )
        except ValueError as exc:
            raise ConfigurationError(
                f"{ENV_MIN_REQUEST_INTERVAL} must be a number, got {raw_interval!r}"
            ) from exc
        if min_request_interval < 0:
            raise ConfigurationError(f"{ENV_MIN_REQUEST_INTERVAL} must not be negative")

        if api_style not in (API_STYLE_ANTHROPIC, API_STYLE_OPENAI):
            raise ConfigurationError(
                f"{ENV_API_STYLE} must be {API_STYLE_ANTHROPIC!r} or {API_STYLE_OPENAI!r}, "
                f"got {api_style!r}"
            )

        scheme, _, remainder = base_url.partition("://")
        if not remainder:
            raise ConfigurationError(
                f"{ENV_BASE_URL} must be an absolute URL including https://, got {base_url!r}"
            )
        if scheme.lower() not in ("http", "https"):
            raise ConfigurationError(f"{ENV_BASE_URL} must use http or https, got {base_url!r}")

        return cls(
            model=model,
            api_key_env=api_key_env,
            base_url=base_url,
            timeout=timeout,
            api_style=api_style,
            max_output_tokens=max_output_tokens,
            min_request_interval=min_request_interval,
        )

    def transport_config(self) -> dict:
        """Request-pacing settings recorded in result metadata.

        Separate from :meth:`generation_config` and from the protocol block: pacing decides whether
        every card got a fair attempt, while generation decides what the model was asked to
        produce. A run that completed 19/19 under pacing is comparable to another only if both
        used the same pacing.
        """
        return {
            "transport_config_version": TRANSPORT_CONFIG_VERSION,
            "min_request_interval_seconds": self.min_request_interval,
            "retry_after_backoff": True,
        }

    def generation_config(self) -> dict:
        """Generation settings recorded in result metadata.

        Kept separate from ``extraction_config`` because these values govern the provider call,
        not the scoring: two runs differing only in ``max_output_tokens`` are different
        generations even though the extraction protocol is identical.
        """
        return {
            "generation_config_version": GENERATION_CONFIG_VERSION,
            "max_output_tokens": self.max_output_tokens,
            "temperature": self.temperature,
            "api_style": self.api_style,
            "rate_limit_backoff": True,
        }

    def redacted(self) -> dict:
        """Configuration for logging. Contains no secret by construction."""
        return {
            "provider": self.provider,
            "api_style": self.api_style,
            "model": self.model,
            "base_url": self.base_url,
            "timeout": self.timeout,
            "api_key_env": self.api_key_env,
            "credential_present": True,
        }

    def __post_init__(self) -> None:
        if self.max_output_tokens < 1:
            raise ConfigurationError("max_output_tokens must be positive")
        if self.min_request_interval < 0:
            raise ConfigurationError("min_request_interval must not be negative")


def _host_of(base_url: str) -> str:
    """Extract the bare host from a base URL, lowercased."""
    return base_url.split("//", 1)[-1].split("/", 1)[0].lower()


def _infer_api_style(base_url: str) -> str:
    """Choose a request dialect for the host the operator configured.

    Picks a wire format, never a destination. An unrecognised host is assumed OpenAI-compatible,
    so a newly configured provider works without a code change; ``DATACARD_LLM_API_STYLE``
    overrides this for anything unusual. The destination is always exactly what was configured,
    so a typo in ``DATACARD_LLM_BASE_URL`` still surfaces as a connection error rather than a
    silent request to somebody else's endpoint.
    """
    host = _host_of(base_url)
    if any(host == known or host.endswith(f".{known}") for known in ANTHROPIC_HOSTS):
        return API_STYLE_ANTHROPIC
    return API_STYLE_OPENAI


Transport = Callable[[str, dict, dict, float], dict]


class RequestGate:
    """Enforces a minimum interval between provider requests.

    A client-side gate rather than a larger backoff, because ``Retry-After`` only helps *after* a
    429: the request still consumes the attempt budget and the card still fails once the attempts
    are exhausted. Pacing proactively keeps the run inside the token window so every card gets a
    genuine attempt.

    The clock and sleep functions are injected so tests can verify the arithmetic deterministically
    without waiting in real time.
    """

    def __init__(
        self,
        min_interval: float = DEFAULT_MIN_REQUEST_INTERVAL,
        *,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.min_interval = max(0.0, min_interval)
        self._monotonic = monotonic
        self._sleep = sleep
        self._last_call: float | None = None
        self.waits: list[float] = []

    def wait(self) -> float:
        """Block until the next request may be sent. Returns the delay actually applied."""
        if self.min_interval <= 0:
            self._last_call = self._monotonic()
            return 0.0

        now = self._monotonic()
        delay = 0.0 if self._last_call is None else self.min_interval - (now - self._last_call)
        if delay > 0:
            self.waits.append(delay)
            self._sleep(delay)
            # Advance from the post-sleep clock so a sleep that overshoots does not drift.
            self._last_call = self._monotonic()
        else:
            self._last_call = now
        return max(0.0, delay)


# Cloudflare in front of Groq rejects the default ``Python-urllib/x.y`` User-Agent with
# ``HTTP 403 error code: 1010`` before the request reaches the API, so the credential is
# never even evaluated. Sending an explicit, honest User-Agent fixes it: this identifies the
# client rather than impersonating a browser.
USER_AGENT = "datacard-auditor/0.1 (+https://github.com/datacard-auditor; llm-evaluation)"


def _http_transport(url: str, headers: dict, body: dict, timeout: float) -> dict:
    """Minimal Messages API call, so no vendor SDK is required."""
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"content-type": "application/json", **headers},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


@dataclass
class AnthropicClient:
    """Provider adapter implementing ``LlmClient`` over HTTP.

    Speaks the Anthropic Messages dialect or the OpenAI-compatible chat-completions dialect,
    selected by :attr:`LlmConfig.api_style`. One adapter serves both so the extraction
    pipeline stays untouched by which provider is configured.
    """

    config: LlmConfig
    api_key: str = field(repr=False, default="")
    transport: Transport = _http_transport
    # Set in __post_init__ from config unless a caller injects its own (tests do).
    gate: RequestGate | None = field(default=None, repr=False)

    @classmethod
    def from_env(cls, environ: dict[str, str] | None = None, **kwargs) -> AnthropicClient:
        config = LlmConfig.from_env(environ)
        env = os.environ if environ is None else environ
        return cls(
            config=config,
            api_key=(env.get(config.api_key_env) or "").strip(),
            **kwargs,
        )

    def __post_init__(self) -> None:
        if self.gate is None:
            self.gate = RequestGate(self.config.min_request_interval)

    def complete(
        self,
        messages: list[LlmMessage],
        *,
        max_tokens: int | None = None,
    ) -> str:
        """Return the model's text response.

        Args:
            messages: The prompt. Documentation text only; never dataset contents.
            max_tokens: Output budget. Defaults to the configured value rather than a literal,
                so the budget that produced a result is the one recorded in its metadata.

        Raises:
            ProviderError: on transport failure, an HTTP error, or an unusable payload.
        """
        if not self.api_key:
            raise MissingCredentialError(
                f"{self.config.api_key_env} is not set; refusing to call the provider"
            )
        if not messages:
            raise ProviderError("no messages to send")

        body, headers = self._build_request(
            messages,
            self.config.max_output_tokens if max_tokens is None else max_tokens,
        )

        # Paced here, once per outgoing request, so every card waits the configured interval
        # before entering the provider's token window. Applied before the transport call and
        # therefore also covers retries.
        assert self.gate is not None, "gate is initialised in __post_init__"
        self.gate.wait()

        try:
            payload = self.transport(self.config.endpoint, headers, body, self.config.timeout)
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", "replace")[:400]
            except Exception:
                detail = "<unreadable body>"
            if exc.code in (408, 429) or exc.code >= 500:
                raise ProviderError(
                    f"HTTP {exc.code} from {self.config.endpoint}: {detail}",
                    retry_after=_retry_after(exc, detail),
                ) from exc
            raise ProviderError(f"HTTP {exc.code} from {self.config.endpoint}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise ProviderError(f"could not reach {self.config.endpoint}: {exc.reason}") from exc

        return _extract_text(payload, self.config.api_style)

    def _build_request(self, messages: list[LlmMessage], max_tokens: int) -> tuple[dict, dict]:
        """Build the request body and auth headers for the configured dialect."""
        system_parts, chat = [], []
        for message in messages:
            if message.role == "system":
                system_parts.append(message.content)
            else:
                chat.append({"role": message.role, "content": message.content})
        if not chat:
            raise ProviderError("no user message to send")

        if self.config.api_style == API_STYLE_OPENAI:
            # The OpenAI dialect has no system field: the system prompt is a message.
            ordered = (
                [{"role": "system", "content": "\n\n".join(system_parts)}] if system_parts else []
            )
            body: dict = {
                "model": self.config.model,
                "max_tokens": max_tokens,
                "messages": [*ordered, *chat],
            }
            if self.config.temperature is not None:
                body["temperature"] = self.config.temperature
            headers = {
                "authorization": f"Bearer {self.api_key}",
                "content-type": "application/json",
                "user-agent": USER_AGENT,
            }
            return body, headers

        body = {"model": self.config.model, "max_tokens": max_tokens, "messages": chat}
        if system_parts:
            body["system"] = "\n\n".join(system_parts)
        if self.config.temperature is not None:
            body["temperature"] = self.config.temperature
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": ANTHROPIC_VERSION,
            "user-agent": USER_AGENT,
        }
        return body, headers


def _retry_after(exc: urllib.error.HTTPError, detail: str, *, cap: float = 75.0) -> float | None:
    """Read the provider's own rate-limit delay, in seconds.

    Prefers the standard ``Retry-After`` header, then the phrasing Groq uses
    (``Please try again in 21.54s``). Capped, because a hostile or buggy value must not stall
    the run for an arbitrary period.
    """
    header = exc.headers.get("Retry-After") if exc.headers is not None else None
    if header:
        try:
            return max(0.0, min(float(header.strip()), cap))
        except ValueError:
            pass

    match = re.search(r"try again in\s+([0-9]*\.?[0-9]+)\s*m?s", detail, re.IGNORECASE)
    if match:
        seconds = float(match.group(1))
        # "in 712.5ms" means half a second, not twelve minutes.
        if re.search(r"in\s+[0-9]*\.?[0-9]+\s*ms", detail, re.IGNORECASE):
            seconds /= 1000.0
        return max(0.0, min(seconds, cap))
    return None


def _extract_text(payload: object, api_style: str = API_STYLE_ANTHROPIC) -> str:
    """Pull the assistant text out of a response payload.

    Raises ProviderError on any shape the extraction parser cannot use, so a provider
    returning an error envelope is reported rather than parsed into an empty claim list.
    """
    if not isinstance(payload, dict):
        raise ProviderError(f"unexpected response type: {type(payload).__name__}")

    error = payload.get("error")
    if error:
        raise ProviderError(f"provider error: {error}")
    if payload.get("type") == "error":
        raise ProviderError(f"provider error: {payload.get('error')}")

    if api_style == API_STYLE_OPENAI:
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ProviderError(f"response had no choices: {sorted(payload)}")
        first = choices[0]
        if not isinstance(first, dict):
            raise ProviderError("first choice was not an object")
        message = first.get("message")
        if not isinstance(message, dict):
            raise ProviderError("choice carried no message object")
        text = message.get("content")
        if text is None:
            # Reasoning models can return null content alongside a refusal or tool call.
            raise ProviderError("response message carried no content")
        if not isinstance(text, str):
            raise ProviderError(f"response content was {type(text).__name__}, not text")
        joined = text.strip()
        if not joined:
            raise ProviderError("response contained no text")
        return joined

    content = payload.get("content")
    if not isinstance(content, list):
        raise ProviderError("response has no content blocks")
    texts = [
        block.get("text", "")
        for block in content
        if isinstance(block, dict) and block.get("type") == "text"
    ]
    joined = "".join(texts).strip()
    if not joined:
        raise ProviderError("response contained no text")
    return joined


def build_client(environ: dict[str, str] | None = None, **kwargs) -> AnthropicClient:
    """Construct the configured provider client.

    Raises ConfigurationError or MissingCredentialError when the environment is unusable, so
    a live run fails immediately rather than quietly returning nothing.
    """
    return AnthropicClient.from_env(environ, **kwargs)


__all__ = [
    "ANTHROPIC_HOSTS",
    "ANTHROPIC_VERSION",
    "API_STYLE_ANTHROPIC",
    "API_STYLE_OPENAI",
    "DEFAULT_BASE_URL",
    "DEFAULT_MAX_OUTPUT_TOKENS",
    "DEFAULT_MIN_REQUEST_INTERVAL",
    "ENV_API_KEY",
    "ENV_API_STYLE",
    "ENV_BASE_URL",
    "ENV_MAX_OUTPUT_TOKENS",
    "ENV_MIN_REQUEST_INTERVAL",
    "ENV_MODEL",
    "ENV_TIMEOUT",
    "GENERATION_CONFIG_VERSION",
    "TRANSPORT_CONFIG_VERSION",
    "USER_AGENT",
    "AnthropicClient",
    "ConfigurationError",
    "LlmConfig",
    "MissingCredentialError",
    "RequestGate",
    "build_client",
]
