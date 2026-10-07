"""Provider connectivity check.

Verifies that the configured provider accepts the credential and can reach the configured model,
using the smallest possible request. It is deliberately separate from the evaluation so a
misconfigured endpoint fails in seconds instead of after 19 documentation extractions.

Three properties this module guarantees:

1. **No dataset documentation is sent.** The probe prompt is a fixed string with no content
   from ``pilot/``. A source-level test asserts no pilot path is read here.
2. **The credential is never printed or persisted.** Only the variable *name* is reported, and
   the probe response is reduced to a boolean plus a length.
3. **No silent fallback.** An authentication, model-access or transport failure is a hard
   non-zero exit. Nothing retries against another provider or model.
"""

from __future__ import annotations

import argparse
import sys

from datacard_auditor.llm.errors import ProviderError
from datacard_auditor.llm.providers import (
    ENV_API_KEY,
    ConfigurationError,
    build_client,
)

# Fixed, content-free probe. Never parameterised with documentation.
PROBE_PROMPT = "Reply with the single word: ready"

# Reasoning models emit thinking tokens before the answer, and those tokens are billed against
# ``max_tokens``. Too small a budget here yields an empty ``content`` field and looks exactly
# like a broken credential, so the probe allows room for both.
PROBE_MAX_TOKENS = 512


def check(environ: dict[str, str] | None = None) -> tuple[bool, str]:
    """Attempt one minimal authenticated call.

    Returns:
        ``(ok, detail)``. ``detail`` names the credential *variable* and never its value.
    """
    try:
        client = build_client(environ)
    except ConfigurationError as exc:
        return False, str(exc)

    redacted = client.config.redacted()
    where = (
        f"provider={redacted['provider']} dialect={redacted['api_style']} "
        f"model={redacted['model']} endpoint={client.config.endpoint} "
        f"credential_var={redacted['api_key_env']}"
    )

    from datacard_auditor.llm.types import LlmMessage

    try:
        text = client.complete(
            [LlmMessage(role="user", content=PROBE_PROMPT)],
            max_tokens=PROBE_MAX_TOKENS,
        )
    except ProviderError as exc:
        return False, f"{where}\n  connectivity check failed: {exc}"

    return True, f"{where}\n  authenticated and model reachable; probe returned {len(text)} chars"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m datacard_auditor.llm.connectivity",
        description="Minimal authenticated provider check. Sends no dataset documentation.",
    )
    parser.parse_args(argv)

    ok, detail = check()
    for line in detail.splitlines():
        print(line, file=sys.stdout if ok else sys.stderr)

    if ok:
        print("Connectivity check passed.")
        return 0
    print(
        "The evaluation was not started. Fix the credential, model id or endpoint; there is no "
        "fallback to another provider or model.",
        file=sys.stderr,
    )
    return 1


__all__ = ["ENV_API_KEY", "PROBE_MAX_TOKENS", "PROBE_PROMPT", "check", "main"]


if __name__ == "__main__":
    sys.exit(main())
