"""The fixture-backed extraction provider, for tests only. Not a test module.

**Why this exists.** The hosted claim-extraction seam
(:mod:`labcairn.hosted.extraction`) builds a real transport from a
workspace's ``providers.json``. A witness of the *wiring* should not need a
network, a provider SDK, or a real key — so this module supplies the two
halves a test needs:

* :func:`install_fixture_transport` replaces
  ``extraction.build_extraction_transport`` with a builder that returns
  an :class:`FixtureExtractionTransport`. The rest of the seam — the record
  reader, the provider entry lookup, the credential load, the grant — runs
  unchanged, so a witness of the wiring exercises the seam's own code and
  only the wire is replaced.
* :class:`FixtureExtractionTransport` answers a prompt from a scripted
  document and records every prompt it was sent, so a witness can assert
  what left the seam (the material the approval covered) without a socket.

**It is a fixture, not a provider.** There is no transport that guesses at a
protocol, no default endpoint, and no key in this file. The real provider's
endpoint and credential are the owner's to supply; this module exists so the
seam's own paths can be measured without them.

**The credential is synthetic.** The repository forbids real credentials in
tests, so the key written by :func:`write_providers_file` is obviously fake
and is only ever compared for presence, never sent anywhere.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, cast

from labcairn.application.model_request import ModelInvocation
from labcairn.hosted.extraction import extraction_invocation
from labcairn.providers.capabilities import Capability, CapabilityOutcome, ProviderCapabilities

#: The provider name every fixture record points at, and the name the
#: ``providers`` object configures. A record naming another provider wires
#: nothing, which is what makes the name meaningful.
PROVIDER = "fixture-provider"

#: The variable the fixture provider's credential is read from. Set by the
#: tests that wire a backend; absent everywhere the refusal is the subject.
CREDENTIAL_ENV = "LABCAIRN_TEST_ONLY_EXTRACTION_KEY"

#: An obviously-fake key. Never sent: the fixture transport has no socket.
FAKE_KEY = "fixture-extraction-key-not-real"

#: The destination the fixture record names.
DESTINATION = "https://extract.fixture.example"

#: The subject the fixture record names. The grant the seam builds covers
#: this subject and this destination.
SUBJECT_REF = "proj-fixture-extract"


def capabilities_for(model: str) -> ProviderCapabilities:
    """A probe record that licenses prompted structured output, nothing else.

    The extraction asks for a schema, so an unprobed provider is refused with
    ``model_schema_unprobed`` before anything is sent. This is the record a
    provider that *did* answer a structured request would carry.
    """
    from labcairn.providers.capabilities import ALL_CAPABILITIES

    outcomes = {
        capability: (
            CapabilityOutcome.OK
            if capability is Capability.STRUCTURED_OUTPUT_PROMPTED
            else CapabilityOutcome.UNSUPPORTED
        )
        for capability in ALL_CAPABILITIES
    }
    return ProviderCapabilities.from_outcomes(
        endpoint_fingerprint="fp-" + "f" * 16,
        model=model,
        protocol="openai-chat",
        outcomes=outcomes,
        unsupported_reason=dict.fromkeys(
            ALL_CAPABILITIES, "the fixture probe asked and it did not do the thing"
        ),
    )


class FixtureExtractionTransport:
    """A scripted answer behind the seam's transport shape.

    **The three members the seam reads, and two the invocation needs.** It
    answers ``send`` from its script, offers ``capabilities`` (the probe
    record) and ``exchanges`` (one wire record per call, digests only), and
    names itself ``provider:model``. The prompts it was sent are kept so a
    witness can assert the material reached it.
    """

    def __init__(
        self,
        *,
        model: str = "fixture-model",
        answer: str,
        capabilities: ProviderCapabilities | None = None,
        credential_fingerprint: str = "fp-" + "d" * 16,
        exchanges: tuple[Mapping[str, object], ...] | None = None,
    ) -> None:
        self._model = model
        self._answer = answer
        self._capabilities = capabilities_for(model) if capabilities is None else capabilities
        self._credential_fingerprint = credential_fingerprint
        self._extra_exchanges = exchanges
        self.prompts: list[str] = []

    @property
    def model_id(self) -> str:
        return self._model

    @property
    def provider_label(self) -> str:
        return "fixture"

    @property
    def credential_fingerprint(self) -> str:
        return self._credential_fingerprint

    @property
    def capabilities(self) -> ProviderCapabilities | None:
        """The probe record, read as an attribute.

        **A property, matching the real adapter.** The production seam wraps
        :class:`~labcairn.providers.adapter.PydanticAiModelProvider`, whose
        ``capabilities`` is a property. When this fixture answered it as a
        *method*, the seam's ``transport.capabilities()`` call looked correct
        here and raised ``TypeError`` against the real adapter — so the fixture
        hid a bug that broke every real extraction. The shape now matches the
        thing it stands in for.
        """
        return self._capabilities

    def exchanges(self) -> tuple[Any, ...]:
        """One exchange record per prompt sent, in the layer's wire shape."""
        if self._extra_exchanges is not None:
            return tuple(_WireRecord(record) for record in self._extra_exchanges)
        return tuple(_wire_record(index) for index in range(len(self.prompts)))

    def send(self, request: Any) -> str:
        self.prompts.append(request.prompt)
        return self._answer


class _WireRecord:
    """A mapping wearing ``to_wire``, so a scripted exchange follows the seam."""

    def __init__(self, record: Mapping[str, object]) -> None:
        self._record = dict(record)

    def to_wire(self) -> Mapping[str, object]:
        return dict(self._record)


def _wire_record(step: int) -> _WireRecord:
    return _WireRecord(
        {
            "provider": "fixture",
            "model": "fixture-model",
            "transcript_step": f"claim-extraction-{step}",
            "prompt_digest": "a" * 64,
            "tool_names": [],
            "outbound": {"destination": DESTINATION, "digest": "b" * 64},
            "provider_attempts": 1,
            "usage_input": {"kind": "known", "tokens": 120},
            "usage_output": {"kind": "known", "tokens": 40},
        }
    )


def install_fixture_transport(
    monkeypatch: Any,
    *,
    answer: str = '{"text": "The control group measured 4.253.", "quote": "control,4.253"}',
) -> FixtureExtractionTransport:
    """Replace the seam's transport builder with a fixture, returning it.

    **Only the wire is replaced.** ``extraction_backend_for`` reads the
    record, resolves the provider entry, loads the credential and builds the
    grant exactly as it does in production; the builder it calls is the one
    swapped here, so a witness exercises every step that decides *whether* to
    ask and only the ask itself is answered locally.
    """
    from labcairn.hosted import extraction

    transport = FixtureExtractionTransport(answer=answer)

    def _build(settings: Any, credential: Any, *, probe_cache: Any = None) -> Any:
        del probe_cache
        transport._model = settings.model
        return transport

    monkeypatch.setattr(extraction, "build_extraction_transport", _build)
    return transport


def write_providers_file(
    root: Path,
    *,
    provider: str = PROVIDER,
    record_overrides: Mapping[str, str] | None = None,
    draft: bool = False,
) -> Path:
    """Write a ``providers.json`` with one provider and one extraction record.

    ``draft=True`` leaves the record as the owner would leave an unfilled
    one: every required field still carrying ``TBD by owner``.
    """
    from labcairn.providers.authorisation import (
        CLAIM_EXTRACTION_KEY,
        TBD_BY_OWNER,
    )

    record: dict[str, str] = {
        "provider": provider,
        "destination": DESTINATION,
        "subject_ref": SUBJECT_REF,
        "granted_by": "Dr. Chen",
        "granted_at": "2026-12-14T00:00:00+00:00",
        # ``may_use`` matches the scope against the material's root-relative
        # key (``groups.csv`` for the fixture material), not against the
        # subject: a record's default scope names *the project*, so this one
        # names the file the test's extraction reads.
        "scope": "groups.csv",
    }
    if draft:
        record = dict.fromkeys(record, TBD_BY_OWNER)
    record.update(record_overrides or {})
    document = {
        "providers": {
            provider: {
                "protocol": "openai",
                "model": "fixture-model",
                "credential_env": CREDENTIAL_ENV,
            }
        },
        CLAIM_EXTRACTION_KEY: record,
    }
    path = root / "providers.json"
    path.write_text(json.dumps(document, indent=2), encoding="utf-8")
    return path


def invocation_from(transport: FixtureExtractionTransport, prompt: str) -> ModelInvocation:
    """The seam's own invocation builder over the fixture transport."""
    return extraction_invocation(cast(Any, transport), prompt)


def a_scripted_send(
    transport: FixtureExtractionTransport,
) -> Callable[[str], ModelInvocation]:
    """:func:`ModelInvocation`-shaped sender, for tests that build their own handler."""
    return lambda prompt: invocation_from(transport, prompt)


__all__ = [
    "CREDENTIAL_ENV",
    "DESTINATION",
    "FAKE_KEY",
    "PROVIDER",
    "SUBJECT_REF",
    "FixtureExtractionTransport",
    "a_scripted_send",
    "capabilities_for",
    "install_fixture_transport",
    "invocation_from",
    "write_providers_file",
]
