"""The home conversation's reply: one turn in, one gated model call, one turn out.

**What this module is.** The home workbench's record
(``docs/acceptance/home-workbench-backend-2026-12-10.md``) deferred the agent's
turn because the product had no conversation transport; that deferral is this
card's subject. A reader's turn is recorded by
:func:`labcairn.application.home.send_conversation_message`; this module is what
answers it. It resolves the conversation's model through the service's registry,
takes the consent gates the repository already has, asks — through a transport
the service supplies — and records the answer as the thread's next turn, which
the existing read path serves.

**It builds no gate and spends no approval of its own.** The order is
:func:`labcairn.application.model_request.request_model`'s and it is inherited
rather than re-implemented: the budget's preflight, then the transmit gate over
the material the answer is about, then the single-use ``model.request``
approval, and only a permitted request reaches the wire. **A refusal before the
wire costs the reader nothing**: the transmit gate runs before the approval is
spent, so a missing grant leaves the approval usable after the remedy.

**The answer is a turn, and the turn is the record.** The reply's row sits in
``conversation_messages`` under the conversation's next ``seq``, spoken by
``agent``, carrying the registry id the answer was asked under. There is **no
second copy** of the answer: the wire record is already the event log's
exchange record (digests and counts, never text), and the words live in the
workspace's own store the way the reader's do.

**The reader's words are consented as an excerpt set.** The turn's text is what
leaves the machine, and the approval's digest covers it: the same approval does
not authorise a different question. The material the approval addresses is the
**task's own area** — the conversation is about a project's record rather than
a manuscript's bytes, and the thread names the project by id, so no manuscript
is read to answer a conversation. The purpose a conversation transmits under is
its own (``conversation``), so a grant written for the suggestion desk's
``transmit`` purpose does not silently cover a conversation and the reverse is
equally true.

**What a refusal looks like to the caller.** A model this service cannot
resolve, a store that names no model, no transport wired, a missing or spent
approval, a grant that does not reach the destination, and an empty answer are
each raised as :class:`~labcairn.application.refusal.ApplicationRefusedError`
with its own reason. The reader's row is kept either way — the sentence was
spoken, and a record that dropped it because nothing answered would lose what
the reader said — and no ``agent`` row is written.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final, Protocol

from labcairn.application.approvals import ApprovalUse
from labcairn.application.context import ApplicationContext
from labcairn.application.home import (
    KIND_TEXT,
    ROLE_AGENT,
    ConversationMessage,
    next_conversation_seq,
    register_conversation_model,
)
from labcairn.application.model_refusals import ModelRefusal
from labcairn.application.model_request import ModelInvocation, request_model
from labcairn.application.refusal import (
    ApplicationRefusal,
    ApplicationRefusedError,
    model_refused,
)
from labcairn.core.ids import ApprovalId, new_id
from labcairn.core.providers.protocol import ModelRequest
from labcairn.core.providers.usage import Unknown, UnknownReason
from labcairn.db.models import ConversationMessageRow
from labcairn.providers.adapter import ExchangeRecord, OutboundDisclosure, prompt_digest
from labcairn.providers.registry import RegistryModel
from labcairn.security.capabilities import CapabilityId, ModelRequestArgs
from labcairn.security.permissions import Grant

__all__ = [
    "CONVERSATION_PURPOSE",
    "ConversationReply",
    "ConversationReplyBackend",
    "ConversationReplyTransport",
    "conversation_reply_use",
    "conversation_request_text",
    "reply_to_conversation",
]

#: The purpose a conversation's transmit is granted under.
#:
#: **``transmit`` is the closed vocabulary's word for "this may leave the
#: machine", and a conversation's grant is the same kind of grant.** What tells
#: a conversation's authorisation from the suggestion desk's is not the purpose
#: but the **subject** (the task the thread is in) and the **destination** (the
#: model's own endpoint): a grant written for one task's desk does not answer
#: another task's conversation, and a grant for one endpoint does not answer a
#: request to another.
CONVERSATION_PURPOSE: Final[str] = "transmit"


class ConversationReplyTransport(Protocol):
    """The one call a conversation makes.

    The same seam a suggestion run sends through, narrowed to what a
    conversation needs: one request out, one answer text back. The service
    builds it from the model the registry resolved, so the transport's own
    settings — protocol, endpoint, ceiling, credential — follow that entry
    rather than an authorisation record written for another purpose.
    """

    model_id: str

    def send(self, request: ModelRequest) -> str:
        """One request out, one answer back. Raises on failure."""
        ...


@dataclass(frozen=True, slots=True)
class ConversationReplyBackend:
    """The service's assembly point for a conversation reply.

    **A main-line service wires no factory.** Nothing in this build constructs
    one, so a conversation answers only when a host supplies this backend —
    which is what keeps the real provider path wired but unexercised, and what
    the acceptance record says. ``grants`` are the material-purpose grants the
    request is judged against; they are data an operator's record supplies, not
    something this module mints.

    ``transport_factory`` is called with the resolved registry entry so a
    service that reads a credential per request can build a wire transport from
    that entry's own settings. A backend with no factory is the unauthorised
    state: the reply path refuses it with ``model_suggestion_no_provider``.
    """

    transport_factory: Callable[[RegistryModel], ConversationReplyTransport] | None = None
    grants: Sequence[Grant] = ()


@dataclass(frozen=True, slots=True)
class ConversationReply:
    """One agent turn, as it was recorded.

    ``answer`` is the model's words, ``model_id`` the registry id they were
    asked under, ``destination`` the endpoint the transmit gate permitted, and
    ``event_id`` the exchange record's event — ids and addresses only, so a
    record committed to the repository can name the reply without repeating it.
    """

    message: ConversationMessage
    model_id: str
    destination: str
    event_id: str


def conversation_reply_use(
    context: ApplicationContext,
    *,
    model: RegistryModel,
    prompt: str,
    text: str,
) -> ApprovalUse:
    """What an approval for one conversation's reply covers.

    **The one derivation**, the way the suggestion desk's is: the route that
    asks for consent builds it from the same function the reply path spends the
    approval with, so the question the person answered and the request that is
    made are the same request. The digest covers the composed prompt — standing
    instructions, the project's address and the skill's summary — **and the
    reader's words**, because those are the bytes that leave the machine; an
    approval for one turn does not authorise another's question.

    The resource is the task's own area: a conversation is about a project's
    record, and no manuscript is read to answer it.
    """
    area = context.task_area()
    return ApprovalUse(
        capability=CapabilityId.MODEL_REQUEST,
        arguments=ModelRequestArgs(
            provider=model.protocol.value,
            model=model.model_id,
            path=area.declared_key,
            excerpts=(conversation_request_text(prompt, text),),
            purpose=CONVERSATION_PURPOSE,
        ).model_dump(),
        root_id=area.root_id,
        resource_key=area.declared_key,
    )


def conversation_request_text(prompt: str, text: str) -> str:
    """The bytes one conversation turn sends: the prompt, then the reader's words.

    Named once so the consent derivation and the wire call compose the same
    string; a second spelling would let the approved question differ from the
    sent one.
    """
    return f"{prompt}\n\n{text}"


def reply_to_conversation(
    context: ApplicationContext,
    *,
    conversation_id: str,
    model: RegistryModel,
    prompt: str,
    text: str,
    approval_id: ApprovalId,
    backend: ConversationReplyBackend | None,
    now: datetime | None = None,
) -> ConversationReply:
    """Ask the model one conversation's turn, and record its answer.

    **A service with no backend refuses and asks nothing.** The refusal is
    ``model_suggestion_no_provider`` — the model path's own name for "this
    service cannot reach a wire" — and the reader's turn stays recorded with no
    answer beside it. An invented reply would claim a model answered when
    nothing was asked.

    :param model: the registry entry the conversation's turn resolved to.
    :param prompt: the composed agent prompt (see
        :func:`labcairn.application.home.agent_prompt`).
    :param text: the reader's words, and the only excerpt the request sends.
    :param approval_id: the approval the call is spent against. A missing or
        spent approval is the ledger's refusal, not this module's.
    :raises ApplicationRefusedError: no transport; no approval; the grant does
        not reach the destination or the material; the answer was empty.
    """
    if backend is None or backend.transport_factory is None:
        raise ApplicationRefusedError(
            ApplicationRefusal.MODEL_SUGGESTION_NO_PROVIDER,
            "this service has no conversation transport wired, so there is "
            "nothing to ask. A reply is refused rather than simulated: an answer "
            "written here would be one no model gave.",
        )
    transport = backend.transport_factory(model)
    if transport is None:
        raise ApplicationRefusedError(
            ApplicationRefusal.MODEL_SUGGESTION_NO_PROVIDER,
            f"no transport could be built for the registered model {model.id!r}: "
            "its credential source or endpoint is not usable here.",
        )
    provider_name = model.protocol.value
    destination = model.base_url or ""
    if not destination:
        raise ApplicationRefusedError(
            ApplicationRefusal.MODEL_SUGGESTION_NO_PROVIDER,
            f"the registered model {model.id!r} names no destination, so there "
            "is nowhere a request could be sent.",
        )

    use = conversation_reply_use(context, model=model, prompt=prompt, text=text)
    moment = now if now is not None else datetime.now(UTC)
    request_text = conversation_request_text(prompt, text)

    def send() -> ModelInvocation:
        answer = transport.send(ModelRequest(prompt=request_text))
        exchange = ExchangeRecord(
            provider=provider_name,
            model=model.model_id,
            transcript_step="conversation-turn",
            prompt_digest=prompt_digest(request_text),
            tool_names=(),
            outbound=OutboundDisclosure().reveal_for(ModelRequest(prompt=request_text)),
            provider_attempts=1,
            observed_at=moment,
            usage_input=Unknown(UnknownReason.PROVIDER_OMITTED),
            usage_output=Unknown(UnknownReason.PROVIDER_OMITTED),
        )
        return ModelInvocation(
            answer=answer,
            provider=provider_name,
            model=model.model_id,
            exchanges=(exchange.to_wire(),),
            # **No credential, because this seam holds none.** The transport
            # is whatever a host built, and this module never sees a key; the
            # fingerprint says so rather than claiming a credential it cannot
            # name.
            credential_fingerprint="not-held-by-the-layer",
        )

    answered = request_model(
        context,
        approval_id,
        list(backend.grants),
        use=use,
        # **The subject is the task, and the material is the task's area.** A
        # conversation is about a project's record rather than a manuscript's
        # bytes, so the grant an operator writes is "this task's material may
        # go to this endpoint", and it is not a grant for any other task.
        subject_ref=str(context.task_id),
        destination=destination,
        material_ref=use.resource_key,
        purpose=CONVERSATION_PURPOSE,
        at=moment,
        send=send,
    )
    if not answered.answer.strip():
        # The wire carried the request and the approval is spent, but nothing
        # came back that a reader could read: an empty reply is not an answer.
        raise model_refused(
            ModelRefusal.ANSWER_EMPTY,
            f"the model {model.id!r} answered the conversation's turn with "
            "nothing, so no agent turn was recorded.",
        )
    message = _record_agent_turn(
        context,
        conversation_id=conversation_id,
        model_id=model.id,
        text=answered.answer,
        moment=moment,
    )
    return ConversationReply(
        message=message,
        model_id=model.id,
        destination=destination,
        event_id=answered.exchange_event_id,
    )


def _record_agent_turn(
    context: ApplicationContext,
    *,
    conversation_id: str,
    model_id: str,
    text: str,
    moment: datetime,
) -> ConversationMessage:
    """Write the agent's turn under the conversation's next ``seq``.

    **The conversation's timestamp is not moved here.** The turn was sent at
    the reader's moment; the reply lands beside it, and a send that starts and
    finishes in one request has one time. A thread sorted by the send's time
    still names the right thread as newest.
    """
    row = ConversationMessageRow(
        message_id=str(new_id()),
        conversation_id=conversation_id,
        seq=next_conversation_seq(context, conversation_id),
        role=ROLE_AGENT,
        kind=KIND_TEXT,
        text=text,
        model_id=model_id,
        created_at=moment,
    )
    context.store.session.add(row)
    register_conversation_model(
        context,
        conversation_id=conversation_id,
        model_id=model_id,
        provider="",
        provider_model="",
        turn_id=row.message_id,
        moment=moment,
    )
    context.store.session.commit()
    return ConversationMessage(
        message_id=row.message_id,
        seq=row.seq,
        role=row.role,
        kind=row.kind,
        text=row.text,
        model_id=row.model_id,
        created_at=row.created_at,
    )
