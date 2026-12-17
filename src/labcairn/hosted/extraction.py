"""The hosted claim-extraction provider seam: interface, configuration, transport.

**What this module is.** The hosted alignment (2026-12-12) deferred hosted
claim extraction: the route refused with ``claim_extraction_no_provider``
because no provider was wired. This is the seam that lets the owner wire one
without any code change — a configuration point, a documented interface, and
a transport built from the two. **It invents no provider**: with no filled
record it resolves to ``None``, and the route's refusal is exactly what it
was.

The interface
-------------
Input: **one prompt string**. The extraction layer composes the instruction
and the material into it, and the material is what the approval covers; the
seam sends that string and nothing else.

Output: :class:`~labcairn.application.model_request.ModelInvocation` — the
call's answer, the provider and model names, the wire records (digests and
counts, never text), and the credential's *fingerprint*, never its value.
``structured`` is the schema's document, ``{"text": ..., "quote": ...}``,
exactly as the model returned it; the layer judges the quotation against the
material and refuses a proposal that is not grounded.

The configuration
-----------------
One workspace file, ``providers.json``, read the same way the suggestion
loop's wiring reads it:

* ``providers.<name>`` — the provider's dialect, model, endpoint and the
  **name** of its credential source (``credential_env`` or
  ``credential_file``). The value is never in the file.
* ``claim_extraction`` — the owner's authorisation record (provider,
  destination, subject, granted_by, granted_at, optional window/scope/id).
  The record *is* the grant: :func:`labcairn.application.approvals.
  transmit_grant_from_record` turns it into the row the transmit gate reads.

**Every way this can fail to wire resolves to ``None``**, and ``None`` is the
ordinary state: no file, no record, a draft still carrying ``TBD by owner``,
a provider name the file does not configure, a credential the environment
does not hold, an endpoint the build cannot construct. A service is never
refused because its extraction authorisation is absent — the route answers
with the same refusal it answered before this module existed.

**No credential is printed, logged or recorded.** The value leaves
:class:`~labcairn.providers.credentials.Credential` in exactly one expression,
inside ``build_model`` — the same single site every other real call uses.
This module holds the credential only long enough to hand it to that factory
and to a scrubber, and the only thing it keeps about it is its fingerprint.

**Why this module is in ``labcairn.hosted`` and not in ``labcairn.providers``.**
ADR-0006 keeps the provider namespace free of the permission layer: the
decision crosses that boundary as a caller-supplied object, never as an
import. The seam builds a :class:`~labcairn.security.permissions.Grant` and
reads grants back, so it belongs to the layer that owns consent — the
hosted assembly — and ``tests/test_capability_namespaces.py`` is what says
so.

**A schema request needs a probe.** The extraction asks for structured
output, so the transport gates it on the probe record in the store, under the
same ``(endpoint, model, protocol)`` key every other probe is filed under. An
unprobed provider is refused with ``model_schema_unprobed`` rather than
assumed to do structured output.

**The proven wire contract, and what stays unverified.** The transport below
is a configuration of the same pydantic-ai adapters the suggestion loop and
the role loop use, through the same ``PydanticAiModelProvider`` gates. What
that proves is the *wiring*: a filled record reaches the route as a backend
and the extraction runs through the layer's approval, transmit, schema and
grounding gates. What it does not prove is any particular vendor's answer —
that is measured by a real request the owner's credential pays for, and this
card makes none.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, cast

from labcairn.application.approvals import transmit_grant_from_record
from labcairn.application.extraction import ClaimExtractionBackend
from labcairn.application.model_request import ModelInvocation
from labcairn.application.probe_records import SqliteProbeCache
from labcairn.providers.authorisation import (
    PROVIDERS_FILE_NAME,
    read_claim_extraction_record,
)
from labcairn.providers.credentials import (
    ProviderSettings,
    load_credential,
    load_providers_config,
)
from labcairn.providers.probe import probe_key

if TYPE_CHECKING:
    from labcairn.application.context import ApplicationContext
    from labcairn.core.providers.protocol import ModelRequest
    from labcairn.providers.adapter import ExchangeRecord
    from labcairn.providers.capabilities import ProviderCapabilities
    from labcairn.providers.redaction import Redactor

#: The grant id this feature writes when the record does not name one. The
#: prefix keeps it apart from the suggestion loop's row for the same subject:
#: two features authorising one project are two grants, not one.
GRANT_ID_PREFIX = "grant-claim-extraction"


class _ServeSpentConsent:
    """The consent port a served request carries to the provider layer.

    The extraction route runs the transmit gate and spends the caller's
    digest-bound approval **before** the transport is called
    (:func:`labcairn.application.model_request.request_model`), and ADR-0006
    requires the provider layer to be handed that decision rather than to
    evaluate it again. This port carries the decision that was already made;
    it adds no approval and widens none.
    """

    def require(self, request: ModelRequest) -> None:
        return


def extraction_backend_for(context: ApplicationContext) -> ClaimExtractionBackend | None:
    """The hosted extraction backend, built from the workspace's record.

    ``None`` is the ordinary unauthorised state and every refusal that leads
    to it is silent — the record's fill state is the operator's to check.
    """
    path = context.workspace.selected_root / PROVIDERS_FILE_NAME
    if not path.is_file():
        return None
    record = read_claim_extraction_record(path)
    if record is None:
        return None
    try:
        config = load_providers_config(path)
    except (ValueError, OSError):
        return None
    settings = config.get(record["provider"])
    if settings is None:
        return None
    try:
        credential = load_credential(settings)
    except Exception:
        # MissingCredentialError and anything a misconfigured source raises:
        # a credential that is not there is the unauthorised state, not a
        # crash, and no value is in the message.
        return None
    grant = transmit_grant_from_record(record, grant_id_prefix=GRANT_ID_PREFIX)
    if grant is None:
        return None
    transport = build_extraction_transport(
        settings, credential, probe_cache=SqliteProbeCache(context.store.session)
    )
    if transport is None:
        return None
    try:
        capabilities = transport.capabilities
    finally:
        # The probe record is read on the service's session, and every
        # statement on this engine opens ``BEGIN IMMEDIATE`` -- a read
        # included. Left open, it would hold the write lock for the
        # backend's whole life; ended here, the lock is released before the
        # route's own unit of work runs.
        context.store.session.rollback()
    return ClaimExtractionBackend(
        send=lambda prompt: extraction_invocation(transport, prompt),
        grants=(grant,),
        capabilities=capabilities,
    )


def build_extraction_transport(
    settings: ProviderSettings,
    credential: Any,
    *,
    probe_cache: Any = None,
) -> _ExtractionTransport | None:
    """The gated transport one provider's settings build, or ``None``.

    The adapter is built with the same gates every other real call goes
    through. The probe record is handed to the gate — not merely to the
    report — so a provider the configuration declares unprobed is gated as
    unprobed: the cache is not handed over for one, and the schema gate
    refuses it the way it refuses an endpoint nobody has asked.

    **A provider this build cannot construct is the unauthorised state
    again**: no protocol whose SDK is missing, a base URL that will not
    parse, or a credential that is not there resolves to ``None``, and the
    route refuses with the same reason as a workspace with no record.
    """
    from labcairn.providers.adapter import PydanticAiModelProvider
    from labcairn.providers.pydantic_models import build_http_client, build_model, make_sniffer

    try:
        sniffer = make_sniffer()
        model = build_model(
            settings,
            credential=credential,
            http_client=build_http_client(settings, sniffer=sniffer),
        )
        adapter = PydanticAiModelProvider(
            model=model,
            consent=_ServeSpentConsent(),
            usage_capture=sniffer,
            redactor=_credential_redactor(credential),
            timeout_s=settings.timeout_s,
            max_output_tokens=settings.max_output_tokens,
            clock=lambda: 0.0,
            probe_cache=probe_cache if settings.probed else None,
            probe_key=probe_key(
                base_url=settings.sanitised_base_url(),
                model=settings.model,
                protocol=settings.protocol_label,
            ),
        )
    except Exception:
        return None
    return _ExtractionTransport(
        adapter,
        label=settings.protocol_label,
        model=settings.model,
        credential_fingerprint=str(credential.fingerprint),
    )


def _credential_redactor(credential: Any) -> Redactor:
    """A redactor carrying the credential's value, hidden in its repr.

    **This is a scrubber, not a wire.** The value reaches a
    :class:`~labcairn.providers.redaction.Redactor`, which removes it from any
    text it is asked to clean; it does not leave the process here. It is the
    same shape as ``labcairn.cli.commands.credential_redactor`` for the
    suggestion loop, and ``test_reveal_call_sites_are_exhaustive`` names both
    sites so a third cannot appear unnoticed.
    """
    from labcairn.providers.redaction import Redactor

    return Redactor((cast(str, credential.reveal()),))


class _ExtractionTransport:
    """The provider adapter, wearing the seam the extraction wiring reads.

    The seam is three members: ``send``, ``exchanges`` and ``capabilities``.
    The adapter offers all three; this class presents them under the seam's
    names and adds the label and the fingerprint the invocation record needs.
    It copies nothing that has to stay in sync — the exchange records and the
    probe record are the adapter's own.
    """

    def __init__(
        self,
        adapter: Any,
        *,
        label: str,
        model: str,
        credential_fingerprint: str,
    ) -> None:
        self._adapter = adapter
        self._label = label
        self._model = model
        self._credential_fingerprint = credential_fingerprint

    @property
    def model_id(self) -> str:
        """The model's own name, as the provider's settings spelled it."""
        return self._model

    @property
    def provider_label(self) -> str:
        """The provider's protocol label — the left half of ``created_by_id``."""
        return self._label

    @property
    def credential_fingerprint(self) -> str:
        return self._credential_fingerprint

    @property
    def capabilities(self) -> ProviderCapabilities | None:
        """The provider's probe record, or ``None`` when no probe has run.

        **A property, because the adapter's own is one.** This seam mirrors
        :class:`~labcairn.providers.adapter.PydanticAiModelProvider`, whose
        ``capabilities`` is a property; calling it here raised ``TypeError``
        on every real extraction, and the fixture transport the tests install
        hid that because it never took this path. ``cli/commands.py`` reads the
        same member by attribute for the same reason.
        """
        return cast("ProviderCapabilities | None", self._adapter.capabilities)

    def exchanges(self) -> tuple[ExchangeRecord, ...]:
        """Digests and counts, never text — the provider layer's own records."""
        return cast("tuple[ExchangeRecord, ...]", self._adapter.exchanges())

    def send(self, request: ModelRequest) -> str:
        return cast(str, self._adapter.send(request))


def extraction_invocation(transport: _ExtractionTransport, prompt: str) -> ModelInvocation:
    """One call through the wired transport, recorded in the layer's wire form.

    **The record is the transport's own.** Its exchange records are what the
    extraction's exchange event lands as — digests and counts, never text —
    and its answer is the call's answer. The structured document is
    recognised from the answer and handed to the layer, which judges it
    against the schema it asked for; this function does not decide whether
    the model's words are grounded.
    """
    from labcairn.core.providers.protocol import ModelRequest

    request = ModelRequest(prompt=prompt)
    before = transport.exchanges()
    answer = transport.send(request)
    after = transport.exchanges()
    fresh = after[len(before) :] if len(after) >= len(before) else after
    return ModelInvocation(
        answer=answer,
        # **``provider`` and ``model`` are the two halves the layer joins
        # into ``created_by_id``.** The layer writes ``f"{provider}:{model}"``,
        # so each half is passed once and the record names the model
        # ``<provider>:<model>`` rather than repeating either.
        provider=transport.provider_label,
        model=transport.model_id,
        exchanges=tuple(exchange.to_wire() for exchange in fresh),
        credential_fingerprint=transport.credential_fingerprint,
        structured=_document(answer),
    )


def _document(answer: str) -> Mapping[str, object] | None:
    """The model's answer as a document, or ``None`` when it is not one.

    Nothing here guesses: text that does not parse, or parses to something
    that is not an object, leaves the document absent, and the layer refuses
    with ``claim_extraction_not_grounded`` rather than this path inventing a
    judgement about what the model said.
    """
    try:
        parsed = json.loads(answer)
    except ValueError:
        return None
    if not isinstance(parsed, dict):
        return None
    return cast("Mapping[str, object]", parsed)


__all__ = [
    "GRANT_ID_PREFIX",
    "build_extraction_transport",
    "extraction_backend_for",
    "extraction_invocation",
]
