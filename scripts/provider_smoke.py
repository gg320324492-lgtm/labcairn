#!/usr/bin/env python3
"""Run the real-provider smoke that LC-P1-03's acceptance requires.

**This spends money.** It sends live requests to a provider endpoint and it
exists because the work order says *"real smoke on at least one provider"*, not
because a mock said so. Run it only with the project owner's authorisation and
a credential issued for the purpose.

Set these before running::

    export LABCAIRN_PROVIDER_SMOKE_KEY='...'
    export LABCAIRN_PROVIDER_SMOKE_PROTOCOL='openai'   # openai | anthropic | openai_compatible
    export LABCAIRN_PROVIDER_SMOKE_MODEL='gpt-4.1-mini'
    export LABCAIRN_PROVIDER_SMOKE_BASE_URL='...'      # required for openai_compatible
    export LABCAIRN_PROVIDER_SMOKE_TIMEOUT='30'        # optional

**These names are the ones the CI job sets.** The ``provider-smoke``
workflow exports ``LABCAIRN_PROVIDER_SMOKE_*`` and
``provider-smoke.yml``'s own missing-variable check reads those names, so
a script that read a different spelling would find the credential (whose
name always matched) and nothing else: the protocol would fall back to
``openai`` and the model would be empty, and the job would fail on a
model it had been told. The names are read from one place here and
``tests/test_provider_smoke_names.py`` holds the two in step.

Design choices that are not incidental:

- **No credential fallback.** If ``LABCAIRN_PROVIDER_SMOKE_KEY`` is unset the
  script refuses. It does not look at other environment variables, because a
  credential merely present on a developer's machine is not one issued for
  spending — that is the rule the skipped test states, and this script is where
  it becomes real.
- **The credential is never printed.** ``Credential.reveal()`` is confined to
  one module and an exhaustive test enforces it; this script never calls it. The
  output carries the endpoint fingerprint instead, which is derived from the URL
  and the model, not from the key.
- **The output is paste-ready.** A smoke result goes into an issue; a
  ProbeRecord's ``to_wire`` form is what gets pasted.

Usage::

    uv run python scripts/provider_smoke.py
    uv run python scripts/provider_smoke.py --dry-run   # validate config, send nothing
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Mapping
from typing import Final
from typing import Protocol as TypingProtocol

from labcairn.core.providers.protocol import ModelRequest
from labcairn.providers.consent import OutboundConsent
from labcairn.providers.credentials import Credential, ProviderSettings


class _SmokeProcedure(TypingProtocol):
    """The shape of the smoke procedure, as this script calls it.

    A :class:`~typing.Protocol` and not a ``Callable``: the procedure is
    called with keyword arguments -- ``credential`` and ``consent`` -- and
    a plain ``Callable`` cannot say that they exist. **The ``consent``
    parameter is in this signature because the real procedure requires
    one**, and a signature that omitted it would be a signature that
    described a call that cannot be made.
    """

    def __call__(
        self,
        settings: ProviderSettings,
        *,
        environ: Mapping[str, str] | None = ...,
        credential: Credential | None = ...,
        consent: OutboundConsent,
    ) -> Mapping[str, object]: ...


#: What ``_build_settings`` returns: the triple, or nothing.
type _Built = tuple[_SmokeProcedure, ProviderSettings, Credential]

KEY_VAR: Final = "LABCAIRN_PROVIDER_SMOKE_KEY"
PROTOCOL_VAR: Final = "LABCAIRN_PROVIDER_SMOKE_PROTOCOL"
MODEL_VAR: Final = "LABCAIRN_PROVIDER_SMOKE_MODEL"
BASE_URL_VAR: Final = "LABCAIRN_PROVIDER_SMOKE_BASE_URL"
TIMEOUT_VAR: Final = "LABCAIRN_PROVIDER_SMOKE_TIMEOUT"

EXIT_OK: Final = 0
EXIT_NOT_CONFIGURED: Final = 2
EXIT_UNREACHABLE: Final = 3


class _TheOwnersOwnRun:
    """The consent the live smoke procedure runs under.

    **The procedure is outside the workspace's approval ledger.** The smoke is
    run by the owner, with a credential they supplied for the purpose, and the
    running of the command *is* the decision: ADR-0006 statement 3 asks that a
    probe be consented to, and here the consent is the owner's act of running
    it.

    **It is not a second gate.** The probe asks this port before every request
    it makes, exactly as it does in the product, and a port that said no would
    stop the request before it was built.

    The same port the tested procedure runs under
    (``tests/test_real_provider_smoke.py``) -- one rule, two callers, rather
    than two spellings of one rule that could drift apart.
    """

    def require(self, request: ModelRequest) -> None:
        """Allow the request: the owner asked for this run."""


def _fail(code: int, message: str, *detail: str) -> int:
    print(f"\n{code}: {message}", file=sys.stderr)
    for line in detail:
        print(f"   {line}", file=sys.stderr)
    return code


def _build_settings() -> tuple[_Built | None, int | None]:
    """Construct ProviderSettings from the environment, or explain what is missing.

    The first element is the ``(smoke_test, settings, credential)`` triple and
    the second is the exit code: exactly one of them is set. The names are
    imported inside the function -- the import is deferred so that a missing
    configuration is reported in this script's own words rather than in an
    import error -- and the annotation says what they are.
    """
    from labcairn.providers.credentials import (
        Credential,
        Protocol,
        ProviderSettings,
    )
    from labcairn.providers.pydantic_models import smoke_test

    if not os.environ.get(KEY_VAR):
        return None, _fail(
            EXIT_NOT_CONFIGURED,
            f"{KEY_VAR} is not set, so there is no credential to use.",
            "This script will not fall back to another environment variable: a key",
            "happening to exist on this machine is not one issued for spending.",
        )

    protocol_raw = os.environ.get(PROTOCOL_VAR, "openai").strip().lower()
    try:
        protocol = Protocol(protocol_raw)
    except ValueError:
        return None, _fail(
            EXIT_NOT_CONFIGURED,
            f"{PROTOCOL_VAR}={protocol_raw!r} is not a protocol.",
            "Expected one of: " + ", ".join(p.value for p in Protocol),
        )

    model = os.environ.get(MODEL_VAR, "").strip()
    if not model:
        return None, _fail(
            EXIT_NOT_CONFIGURED,
            f"{MODEL_VAR} is not set.",
            "A probe needs a model name; guessing one would test an endpoint we",
            "never meant to test.",
        )

    base_url = os.environ.get(BASE_URL_VAR, "").strip() or None
    if protocol is Protocol.OPENAI_COMPATIBLE and not base_url:
        return None, _fail(
            EXIT_NOT_CONFIGURED,
            f"{BASE_URL_VAR} is required for the openai_compatible protocol.",
            "A custom endpoint without its URL has nothing to probe.",
        )

    try:
        timeout = float(os.environ.get(TIMEOUT_VAR, "30"))
    except ValueError:
        return None, _fail(EXIT_NOT_CONFIGURED, f"{TIMEOUT_VAR} is not a number.")

    credential = Credential.of(os.environ[KEY_VAR], source=KEY_VAR)
    settings = ProviderSettings(
        protocol=protocol,
        model=model,
        base_url=base_url,
        credential_env=KEY_VAR,
        timeout_s=timeout,
    )
    return (smoke_test, settings, credential), None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate configuration and print what would be sent. Sends nothing.",
    )
    args = parser.parse_args()

    print("LabCairn — real-provider smoke (LC-P1-03 acceptance)")
    print("This sends live requests and costs money.\n")

    built, error = _build_settings()
    if error is not None:
        return error
    if built is None:
        # Unreachable: ``_build_settings`` sets exactly one of the two. The
        # checker cannot see that, so the branch is written out rather than
        # silenced with a ``type: ignore`` that nothing then checks.
        return EXIT_NOT_CONFIGURED
    smoke_test, settings, credential = built

    print(f"  protocol   : {settings.protocol.value}")
    print(f"  model      : {settings.model}")
    print(f"  base_url   : {settings.base_url or '(provider default)'}")
    print(f"  credential : {credential.source} (value never printed)")

    if args.dry_run:
        print("\nDRY RUN — nothing was sent.")
        return EXIT_OK

    print("\nSending live capability probes. This costs money.\n")
    try:
        # **The consent is passed, and it was not.** The procedure asks the
        # port before every request it makes, and the port it asks is
        # required -- calling it without one raised ``TypeError`` on every
        # real run, which is to say the script that exists to prove a
        # provider works could never work. The dry run reached the print and
        # returned, so the failure was invisible until the run that spent
        # money was the one that failed.
        result = smoke_test(settings, credential=credential, consent=_TheOwnersOwnRun())
    except Exception as exc:
        print(f"\nProbe failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        print(
            "\nThis says the endpoint was not usable from here. It does not say\n"
            "whether the model supports the capability, only that nothing came back.",
            file=sys.stderr,
        )
        return EXIT_UNREACHABLE

    print("Paste-ready result:\n")
    print("```json")
    print(json.dumps(dict(result), indent=2, ensure_ascii=False, default=str))
    print("```")

    print(
        "\nWhat this does NOT establish:",
        file=sys.stderr,
    )
    for line in (
        "  - it does not verify that budgets account for real spend; Phase 1 has",
        "    no price table, so the result carries no cost figure and a",
        "    max_cost_usd ceiling would fail closed against it",
        "  - it does not exercise multi-turn tool calling, retry, or cancellation",
        "    over a real network",
        "  - it verifies how this endpoint responded today, not that LabCairn is",
        "    correct in production",
    ):
        print(line, file=sys.stderr)
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
