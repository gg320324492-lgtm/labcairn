"""The home workbench's reads: project cards, the agent's configuration, and
the reader's conversations.

**What this module is.** The home screen
(``docs/design/home-workbench-2026-12-10.md``) is two things: a list of paper
projects a reader can click into, and a conversation with the model agent the
reader holds a key for. The review reads already serve one round's material;
this module serves the facts *about* the projects -- what to call each one,
which round is its newest, how many opinions that round holds and how many are
still undecided -- and the conversation's own record.

**The project name is the card's main title, and the manuscript's opening is
its secondary title.** ``display_name`` is the project's own name -- for an
imported project the name the reader entered, stored as the project's
``subject_pseudonym`` -- and the card draws it first. The content-derived
``title`` is kept beside it: the manuscript's own first paragraph, read from
the current extraction of the newest permitted round's material
(``source_texts``). A round reaches this listing only after the policy permits
its material (``list_review_rounds`` asks per version), so this is an indexed
store read, not a file read, and it crosses no permission the round did not
already carry. When the material has no extracted text yet, the content title
falls back to the version's own label (``version_label_raw``, the name the
author's file carried), then to the ingested file's ``display_name``.
`title_source` says which of the four answers produced the content title, and
``None`` says the project has no version yet. A card with no display name
falls back to the content title, so every project still has one main title.

**The conversation stores speech and serves addresses.** A conversation row
names its project and its times; its turns live one row each. The *list* read
composes ids, counts and timestamps and no sentence, so the home's thread
list never carries prose. The prose itself is in the workspace's database,
outside the checkout; no record committed to the repository repeats it.

**The agent's transport is deliberately deferred.** The design says plainly
that what a conversation may send, under what consent and against what
ceiling, is a design of its own (section 3.1), and the product has no
conversation transport today. So :func:`send_conversation_message` records
the reader's turn and returns with ``reply_deferred`` true and no agent turn:
a send that invented a reply would be a product claiming a model answered
when nothing was asked. The route exists, the turn is kept, and the answer
arrives with the transport's design.

**Reads do not decide and writes do not apply.** Nothing here records a review
decision, applies an edit, or exports: an agent proposal (once the transport
exists) is a ``proposal`` turn the reader sends to the existing suggestion
route, where the per-item approval decides. This module holds no path to the
approval ledger.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from typing import Final

from sqlalchemy import func, select

from labcairn.application.context import ApplicationContext
from labcairn.application.models import Result
from labcairn.application.project_tasks import project_task_ids
from labcairn.application.refusal import ApplicationRefusedError, chain_refused
from labcairn.application.review import (
    _require_project,
    read_review_manuscript,
    read_review_opinions,
)
from labcairn.application.skill_library import SkillDetail, read_round_skill
from labcairn.application.titles import TITLE_ABSENT, title_for_version
from labcairn.application.trajectory import (
    ReviewRoundListed,
    list_paper_projects,
    list_review_rounds,
    round_applied_summary,
)
from labcairn.core.ids import new_id
from labcairn.db.models import (
    ConversationMessageRow,
    ConversationModelRegistrationRow,
    ConversationRow,
    PaperProjectRow,
    SourceProblemRow,
)
from labcairn.material.ingest import problem_means_unreadable
from labcairn.papers.chain import ChainRefusal, material_source
from labcairn.providers.authorisation import PROVIDERS_FILE_NAME, read_authorisation_record
from labcairn.providers.credentials import (
    DEFAULT_BASE_URLS,
    load_providers_config,
)
from labcairn.sources.source import SourceReadability

#: The one kind of project the home lists today. The card carries a slot for a
#: second kind rather than deciding that "project" means "paper" for ever.
PROJECT_KIND_PAPER: Final[str] = "paper"

#: The two speakers a conversation has.
ROLE_READER: Final[str] = "reader"
ROLE_AGENT: Final[str] = "agent"

#: The two kinds of turn. ``proposal`` is reserved for the agent's draft for a
#: comment once the transport lands; nothing here writes one.
KIND_TEXT: Final[str] = "text"

#: A verdict of ``pending`` is the reviewer's explicit *not decided yet*, and
#: an opinion with no verdict row is undecided for the same reason: nobody has
#: said what stands.
_PENDING: Final[str] = "pending"

#: What every conversation's prompt opens with: the design's own words for
#: what the agent may do (section 3.2), and nothing about any manuscript.
STANDING_INSTRUCTIONS: Final[tuple[str, ...]] = (
    "You are the reader's agent for a paper project in LabCairn.",
    "You read and propose. You never decide, apply, export or change a setting.",
    "Answer in the interface's language and cite what you read.",
    'If the manuscript or the record does not support an answer, say "I do not know"; '
    "never invent evidence.",
)


class ProjectCard(Result):
    """One paper project, as the home's project list draws it.

    **Addresses and counts, not material.** ``project_id`` says which project;
    ``display_name`` is the project's own name and the card's main title;
    ``title`` is the content-derived secondary title from the project's newest
    permitted version; ``latest_round`` names that version and when it was
    recorded; the two counts say how many opinions the round holds and how
    many are still undecided. **No paragraph, comment or file name is carried
    here** -- the material is reached through the review reads, which apply the
    policy on the version's own bytes.
    """

    kind: str
    project_id: str
    workspace_id: str
    #: The task this project's own round belongs to, when the store records
    #: one (an import job or a task holding the project's material). The
    #: card opens the revision frame bound to this task rather than to the
    #: workspace's current task, so two projects in one workspace cannot
    #: open each other's task. ``None`` is a legacy project with no
    #: recorded binding; the frame then falls back to the workspace row.
    task_id: str | None = None
    subject_pseudonym: str
    consent_ref: str | None
    created_at: datetime
    title: str | None
    #: One of :data:`TITLE_FROM_CONTENT`, :data:`TITLE_FROM_VERSION_LABEL`,
    #: :data:`TITLE_FROM_SOURCE_NAME` or :data:`TITLE_ABSENT`.
    title_source: str
    latest_round: ReviewRoundListed | None
    #: Whether the newest round was closed by a human apply edge. False for a
    #: round that is still unapplied and for a project with no round.
    latest_round_applied: bool
    #: Whether the newest round's material could not be read. Derived from the
    #: source's readability and its recorded problems, so a legacy row whose
    #: container was unreadable is not drawn as a clean empty manuscript.
    source_unreadable: bool
    opinion_count: int
    undecided_count: int
    #: The project's own display name: the import's project name, stored as
    #: the project's ``subject_pseudonym``. The card draws this as its main
    #: title when non-empty.
    display_name: str | None = None
    #: How many edits the closed round's dossier manifest says were written.
    #: ``None`` when the round is not closed or its manifest cannot be read;
    #: zero is a real zero-write round and is not the same as unknown.
    latest_round_applied_count: int | None = None
    #: How many approved edits the closed round's manifest handed to a person.
    latest_round_handover_count: int = 0


class AgentConfiguration(Result):
    """Whether the workspace configures a model the reader can talk to.

    **No secret and no path.** ``credential_present`` says only whether the
    configured source resolves to a non-empty value, and ``credential_source``
    is ``environment`` or ``file``; the value, the variable's name and the
    file's path are all absent. The destination is the operator's base URL, or
    the protocol's documented default when the entry names none.
    """

    configured: bool
    provider: str | None
    protocol: str | None
    model: str | None
    destination: str | None
    credential_present: bool
    credential_source: str | None


class ConversationListed(Result):
    """One conversation in the home's thread list: an address and its counts.

    ``title`` is the reader's own label when they gave one, otherwise the
    project card's derived title; ``message_count`` is how many turns the
    thread holds. **No turn's words are here** -- the list is drawn from the
    conversation row and a count, and the turns are the read's alone.
    """

    conversation_id: str
    project_id: str
    title: str | None
    message_count: int
    created_at: datetime
    updated_at: datetime


class ConversationStarted(Result):
    """A conversation the store now holds, as the route answers it."""

    conversation_id: str
    project_id: str
    title: str | None
    #: The registry id the reader chose when opening the thread, when sent.
    model_id: str | None = None
    created_at: datetime


class ConversationMessage(Result):
    """One turn: who spoke, what kind of turn it was, and its words."""

    message_id: str
    seq: int
    role: str
    kind: str
    text: str | None
    #: The registry id this turn was spoken under, when one was carried.
    model_id: str | None
    created_at: datetime


class ConversationJob(Result):
    """One asynchronous reply job for a conversation turn.

    **The job is the failed turn's record.** A provider timeout or transport
    error leaves the reader's turn in the conversation and records the failure
    here, with the error class and the refusal reason a surface renders. The
    job is persisted under the workspace's ``.labcairn/conversation-jobs``
    directory so a page refresh or a service restart can read it back.
    """

    job_id: str
    conversation_id: str
    project_id: str | None = None
    reader_message_id: str
    state: str
    elapsed_ms: int = 0
    error_class: str | None = None
    error_reason: str | None = None
    error_message: str | None = None
    reply_refusal: str | None = None
    agent_message_id: str | None = None
    agent_reply: ConversationMessage | None = None
    model_id: str | None = None
    prompt: str | None = None
    text: str | None = None
    approval_id: str | None = None
    retry_of: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None


class ConversationJobList(Result):
    """The jobs one conversation holds, newest first."""

    jobs: tuple[ConversationJob, ...]


class ConversationRead(Result):
    """One conversation with its turns, in the order they were spoken.

    **The current model is the latest registration.** ``current_model_id`` is
    the registry id of the model this conversation used most recently; the
    display name is the registry's own and is attached by the route that holds
    it. ``None`` means no turn has registered a model yet.
    """

    conversation_id: str
    project_id: str
    title: str | None
    messages: tuple[ConversationMessage, ...]
    current_model_id: str | None = None
    current_model_display_name: str | None = None
    created_at: datetime
    updated_at: datetime


class ConversationTurn(Result):
    """What one send produced.

    ``agent_reply`` is ``None`` and ``reply_deferred`` is ``True`` until the
    conversation transport is designed: the reader's turn is kept, and the
    product does not pretend a model answered it.
    """

    conversation_id: str
    reader_message: ConversationMessage
    agent_reply: ConversationMessage | None
    #: True when no agent turn was recorded — because no reply was asked, or
    #: because the reply path refused. ``reply_refusal`` says which.
    reply_deferred: bool
    #: The reply path's reason, when it refused (an *ApplicationRefusal*
    #: value), or ``None``. A service with no transport wired answers
    #: ``model_suggestion_no_provider``; a turn whose model cannot be resolved
    #: answers ``conversation_model_unresolved``; a missing approval answers
    #: ``approval_missing``; a grant that does not reach the destination
    #: answers the consent layer's own reason (``consent_no_grant`` and its
    #: siblings). **The reader's turn is recorded either way.**
    reply_refusal: str | None = None
    #: What a transport would send with this turn. **Composed, not sent**:
    #: see :func:`agent_prompt`.
    agent_prompt: AgentPrompt
    #: The asynchronous reply job this turn started, when one was started.
    #: A turn refused before a job starts carries ``None`` and its
    #: ``reply_refusal`` names the reason.
    job: ConversationJob | None = None


class AgentPrompt(Result):
    """The system prompt one conversation's turns carry.

    **This is the agent's prompt, and nothing here has sent it.** The
    product has no conversation transport, so the prompt is composed and
    returned with the turn: the reader sees what would go to the model, and
    a transport that arrives later sends this text rather than deciding
    again what the agent is told.

    **A selected Skill is part of it.** The conversation's project has a
    newest round; if that round selected a Skill the requesting organization
    owns and has not archived, the skill's summary lines follow the standing
    instructions. ``skill_id`` is ``None`` when there is no such selection,
    and the text then carries no skill section at all.
    """

    text: str
    skill_id: str | None
    skill_display_name: str | None
    skill_version: int | None


# --------------------------------------------------------------------------- #
# project cards
# --------------------------------------------------------------------------- #


def list_project_cards(
    context: ApplicationContext,
    *,
    workspace_id: str | None = None,
) -> tuple[ProjectCard, ...]:
    """Every paper project, oldest first, with the newest round's facts.

    **``workspace_id`` narrows the cards to one workspace's projects**, and
    the card's shape does not change: the workspace-scoped read is this read
    with a filter, so the two cannot drift apart. ``None`` keeps the
    store-wide listing the home's fallback still reads.

    **The newest round is the listing's first row per project**, so the card
    and ``GET /review/rounds`` cannot name two different rounds, and a round
    the policy denies is not named on a card either. A project with no
    permitted round is still listed -- a project is an address, and its
    material being out of reach does not hide that the project exists -- with
    ``latest_round=None`` and zero counts.

    **The counts are the desk's own opinions.** The read reuses
    :func:`~labcairn.application.review.read_review_opinions`, so "an opinion"
    and "undecided" mean on the card exactly what they mean on the review
    desk: an opinion with no stored verdict, or one whose verdict is
    ``pending``, is undecided.

    :raises ApplicationRefusedError: the task's own store session is not
        usable.
    """
    newest_round: dict[str, ReviewRoundListed] = {}
    for listed in list_review_rounds(context):
        newest_round.setdefault(listed.project_id, listed)

    cards: list[ProjectCard] = []
    projects = list(list_paper_projects(context, workspace_id=workspace_id))
    task_ids = project_task_ids(context, (project.project_id for project in projects))
    for project in projects:
        round_ = newest_round.get(project.project_id)
        title: str | None = None
        title_source = TITLE_ABSENT
        opinion_count = 0
        undecided_count = 0
        latest_round_applied = False
        latest_round_applied_count: int | None = None
        latest_round_handover_count = 0
        source_unreadable = False
        if round_ is not None:
            title, title_source = title_for_version(context, round_.version_id)
            opinions = read_review_opinions(
                context,
                project_id=round_.project_id,
                version_id=round_.version_id,
            ).opinions
            opinion_count = len(opinions)
            undecided_count = sum(
                1
                for opinion in opinions
                if opinion.decision is None or opinion.decision.verdict == _PENDING
            )
            (
                latest_round_applied,
                latest_round_applied_count,
                latest_round_handover_count,
            ) = round_applied_summary(
                context,
                project_id=round_.project_id,
                version_id=round_.version_id,
            )
            source_unreadable = _source_unreadable(context, round_.version_id)
        display_name = project.subject_pseudonym.strip() or None
        cards.append(
            ProjectCard(
                kind=PROJECT_KIND_PAPER,
                project_id=project.project_id,
                workspace_id=project.workspace_id,
                task_id=task_ids.get(project.project_id),
                subject_pseudonym=project.subject_pseudonym,
                consent_ref=project.consent_ref,
                created_at=project.created_at,
                title=title,
                title_source=title_source,
                latest_round=round_,
                latest_round_applied=latest_round_applied,
                source_unreadable=source_unreadable,
                opinion_count=opinion_count,
                undecided_count=undecided_count,
                display_name=display_name,
                latest_round_applied_count=latest_round_applied_count,
                latest_round_handover_count=latest_round_handover_count,
            )
        )
    return tuple(cards)


def _source_unreadable(context: ApplicationContext, version_id: str) -> bool:
    """Whether the version's material could not be read.

    The source's readability is the primary answer; the recorded problems are
    checked too because a row written before the DOCX refusal was classified
    still says ``readable`` while its problem list holds the unreadable
    container. A refused styles or comments part is not unreadable here, as
    the document's own text is still there.
    """
    source = material_source(context.store.session, version_id)
    if source is None:
        return True
    if source.readability is not SourceReadability.READABLE:
        return True
    problems = context.store.session.scalars(
        select(SourceProblemRow).where(SourceProblemRow.source_id == source.source_id)
    ).all()
    return any(problem_means_unreadable(problem.code, problem.detail) for problem in problems)


# --------------------------------------------------------------------------- #
# the agent's configuration
# --------------------------------------------------------------------------- #


def agent_configuration(context: ApplicationContext) -> AgentConfiguration:
    """Whether a model the reader can talk to is configured, and which one.

    **The entry the product would use is the one reported.** The
    authorisation record names the provider when it names one; otherwise the
    first configured entry in sorted order is reported, so a workspace with a
    single provider answers the same way however its file is ordered.

    **A credential is present, not read.** The environment variable's value
    and the file's bytes are never loaded here: an empty variable and a
    missing file both mean "not present", and nothing about either reaches
    the answer beyond that boolean and the source's kind.

    **``configured`` is the honest product of the two.** An entry with no
    reachable credential, or with no destination at all (an
    ``openai_compatible`` entry that named no ``base_url``), is not a usable
    configuration and is not reported as one.

    :raises ApplicationRefusedError: never; an unreadable or absent
        ``providers.json`` is the unauthorised state, not a failure.
    """
    path = context.workspace.selected_root / PROVIDERS_FILE_NAME
    if not path.is_file():
        return _unconfigured()

    try:
        providers = load_providers_config(path)
    except (OSError, ValueError, RuntimeError):
        # The file is there and this build cannot read it. That is the
        # operator's to fix and authorises nothing a conversation could ask.
        return _unconfigured()

    record = read_authorisation_record(path)
    provider_name = record.get("provider") if record is not None else None
    if provider_name is None or provider_name not in providers:
        provider_name = sorted(providers)[0] if providers else None
    if provider_name is None:
        return _unconfigured()

    settings = providers[provider_name]
    destination = settings.base_url or DEFAULT_BASE_URLS.get(settings.protocol)
    credential_present, credential_source = _credential_presence(settings)
    return AgentConfiguration(
        configured=credential_present and destination is not None,
        provider=provider_name,
        protocol=settings.protocol.value,
        model=settings.model,
        destination=destination,
        credential_present=credential_present,
        credential_source=credential_source,
    )


def _unconfigured() -> AgentConfiguration:
    return AgentConfiguration(
        configured=False,
        provider=None,
        protocol=None,
        model=None,
        destination=None,
        credential_present=False,
        credential_source=None,
    )


def _credential_presence(settings: object) -> tuple[bool, str | None]:
    """Whether the configured source resolves, without reading its value."""
    environment = getattr(settings, "credential_env", None)
    if environment:
        value = os.environ.get(environment)
        if value is not None and value.strip():
            return True, "environment"

    credential_file = getattr(settings, "credential_file", None)
    if credential_file is not None:
        try:
            return credential_file.is_file(), "file"
        except OSError:
            return False, "file"

    return False, None


# --------------------------------------------------------------------------- #
# conversations
# --------------------------------------------------------------------------- #


def _conversation_row(context: ApplicationContext, conversation_id: str) -> ConversationRow:
    row = context.store.session.scalar(
        select(ConversationRow).where(ConversationRow.conversation_id == conversation_id)
    )
    if row is None:
        raise chain_refused(
            ChainRefusal.PROJECT_NOT_FOUND,
            f"the store holds no conversation with the id {conversation_id!r}.",
        )
    return row


def _register_model(
    context: ApplicationContext,
    *,
    conversation_id: str,
    model_id: str,
    provider: str,
    provider_model: str,
    turn_id: str,
    moment: datetime,
) -> None:
    """Register a model for a conversation, once per distinct id.

    The first turn that uses a model writes the row; a later turn on the same
    model references it and writes nothing. The current model is the newest
    registration, so a switch is one new row and no separate pointer.
    """
    existing = context.store.session.scalar(
        select(ConversationModelRegistrationRow).where(
            ConversationModelRegistrationRow.conversation_id == conversation_id,
            ConversationModelRegistrationRow.model_id == model_id,
        )
    )
    if existing is not None:
        return
    context.store.session.add(
        ConversationModelRegistrationRow(
            conversation_id=conversation_id,
            model_id=model_id,
            provider=provider,
            provider_model=provider_model,
            registering_turn_id=turn_id,
            registered_at=moment,
        )
    )


def next_conversation_seq(context: ApplicationContext, conversation_id: str) -> int:
    """The ``seq`` the conversation's next turn takes.

    **An empty thread has no last seq**, and ``None`` from the store is a
    measured absence rather than an unknown number: the first message of a
    thread is seq 1.
    """
    last_seq = context.store.session.scalar(
        select(ConversationMessageRow.seq)
        .where(ConversationMessageRow.conversation_id == conversation_id)
        .order_by(ConversationMessageRow.seq.desc())
        .limit(1)
    )
    return int(last_seq) + 1 if last_seq is not None else 1


def register_conversation_model(
    context: ApplicationContext,
    *,
    conversation_id: str,
    model_id: str,
    provider: str,
    provider_model: str,
    turn_id: str,
    moment: datetime,
) -> None:
    """The public spelling of :func:`_register_model`, for the reply path.

    The reply module records the agent's turn under the same model the reader's
    turn registered, and a second private copy of the once-per-id rule would be
    a second place the rule could differ.
    """
    _register_model(
        context,
        conversation_id=conversation_id,
        model_id=model_id,
        provider=provider,
        provider_model=provider_model,
        turn_id=turn_id,
        moment=moment,
    )


def _current_model(
    context: ApplicationContext, conversation_id: str
) -> ConversationModelRegistrationRow | None:
    """The conversation's most recently registered model, or ``None``."""
    return context.store.session.scalar(
        select(ConversationModelRegistrationRow)
        .where(ConversationModelRegistrationRow.conversation_id == conversation_id)
        .order_by(
            ConversationModelRegistrationRow.registered_at.desc(),
            ConversationModelRegistrationRow.id.desc(),
        )
        .limit(1)
    )


def _message_count(context: ApplicationContext, conversation_id: str) -> int:
    session = context.store.session
    count = session.scalar(
        select(func.count())
        .select_from(ConversationMessageRow)
        .where(ConversationMessageRow.conversation_id == conversation_id)
    )
    #: COUNT answers a row even for an empty thread: 0 is the measured
    #: count, and None would be a damaged read rather than a zero.
    assert count is not None, "the store returned no count for a conversation's messages"
    return int(count)


def list_conversations(
    context: ApplicationContext,
    *,
    workspace_id: str | None = None,
) -> tuple[ConversationListed, ...]:
    """Every conversation this workspace holds, newest first.

    **The title falls back to the project's.** A thread the reader did not name
    is shown by its project's derived title, so the home's list is readable
    without asking for the project cards twice. The count is the number of
    turns stored; the message read is what returns their words.

    **``workspace_id`` narrows the listing to threads about one workspace's
    projects.** A conversation has no workspace column of its own — it is
    bound to a project, and the project names the workspace — so the filter
    is a subquery over the projects' rows. ``None`` keeps the store-wide
    listing every earlier caller reads.
    """
    query = select(ConversationRow)
    if workspace_id is not None:
        query = query.where(
            ConversationRow.project_id.in_(
                select(PaperProjectRow.project_id).where(
                    PaperProjectRow.workspace_id == workspace_id
                )
            )
        )
    rows = context.store.session.scalars(
        query.order_by(ConversationRow.updated_at.desc(), ConversationRow.conversation_id)
    ).all()
    titles = {
        card.project_id: card.title
        for card in list_project_cards(context, workspace_id=workspace_id)
    }
    return tuple(
        ConversationListed(
            conversation_id=row.conversation_id,
            project_id=row.project_id,
            title=row.title or titles.get(row.project_id),
            message_count=_message_count(context, row.conversation_id),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
        for row in rows
    )


def start_conversation(
    context: ApplicationContext,
    *,
    project_id: str,
    title: str | None,
    model_id: str | None = None,
    now: datetime | None = None,
) -> ConversationStarted:
    """Open a conversation about one project.

    **The project is required and is an address, not evidence.** The row binds
    the thread to a project the store holds; a conversation about a project
    the store does not hold would be a thread about nothing.

    :raises ApplicationRefusedError: the project is not in the store.
    """
    _require_project(context, project_id)
    moment = now if now is not None else datetime.now(UTC)
    conversation_id = str(new_id())
    context.store.session.add(
        ConversationRow(
            conversation_id=conversation_id,
            project_id=project_id,
            title=title,
            model_id=model_id,
            created_at=moment,
            updated_at=moment,
        )
    )
    context.store.session.commit()
    return ConversationStarted(
        conversation_id=conversation_id,
        project_id=project_id,
        title=title,
        model_id=model_id,
        created_at=moment,
    )


def record_agent_turn(
    context: ApplicationContext,
    *,
    conversation_id: str,
    model_id: str,
    text: str,
    moment: datetime,
) -> ConversationMessage:
    """Write the agent's turn under the conversation's next ``seq``.

    **The writer lives here because the conversation's rows do.** The reply
    path decides *whether* an answer may be recorded; how a turn is stored is
    this module's, the same way the reader's turn is, so the sequence rule and
    the once-per-id model registration are one rule for both speakers.

    **The conversation's timestamp is not moved here.** The turn was sent at
    the reader's moment; the reply lands beside it, and a send that starts and
    finishes in one request has one time.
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
    _register_model(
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


def conversation_model_choice(context: ApplicationContext, conversation_id: str) -> str | None:
    """The registry id a conversation would speak under, or ``None``.

    **The latest registration, and the row's opening choice behind it.** A
    thread's turns register the model each used; before any turn, the choice
    the reader made when opening the thread is the one the row carries. The
    reply path reads this rather than only the registrations, so a thread
    opened under a model answers under it on its first turn.

    :raises ApplicationRefusedError: the store holds no such conversation.
    """
    row = _conversation_row(context, conversation_id)
    current = _current_model(context, conversation_id)
    if current is not None:
        return current.model_id
    return row.model_id


def read_conversation(context: ApplicationContext, conversation_id: str) -> ConversationRead:
    """One conversation and its turns, in the order they were spoken.

    :raises ApplicationRefusedError: the store holds no such conversation.
    """
    row = _conversation_row(context, conversation_id)
    messages = context.store.session.scalars(
        select(ConversationMessageRow)
        .where(ConversationMessageRow.conversation_id == conversation_id)
        .order_by(ConversationMessageRow.seq)
    ).all()
    current = _current_model(context, conversation_id)
    return ConversationRead(
        conversation_id=row.conversation_id,
        project_id=row.project_id,
        title=row.title,
        current_model_id=None if current is None else current.model_id,
        current_model_display_name=None,
        messages=tuple(
            ConversationMessage(
                message_id=message.message_id,
                seq=message.seq,
                role=message.role,
                kind=message.kind,
                text=message.text,
                model_id=message.model_id,
                created_at=message.created_at,
            )
            for message in messages
        ),
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def agent_prompt(
    context: ApplicationContext,
    *,
    conversation_id: str,
    organization_id: str | None = None,
) -> AgentPrompt:
    """The system prompt a conversation's turns carry.

    **The standing instructions are the design's own** -- the agent reads and
    proposes and never decides, answers in the interface's language and cites
    what it read (``docs/design/home-workbench-2026-12-10.md`` section 3.2) --
    and they carry no material: the project is named by its id.

    **The skill is the newest round's selection, and it is the requesting
    organization's.** A request with no account session names no
    organization, and a request that names one gets that organization's
    skill or none: a style never reaches an agent through a round another
    organization selected it on.

    :raises ApplicationRefusedError: the store holds no such conversation.
    """
    row = _conversation_row(context, conversation_id)
    lines = list(STANDING_INSTRUCTIONS)
    lines.append(f"The conversation is about the paper project {row.project_id}.")
    lines.extend(_manuscript_context_lines(context, row.project_id))
    skill = _the_selected_skill(context, row.project_id, organization_id)
    if skill is not None:
        lines.extend(skill.prompt_summary)
        lines.append(
            "Consult this style when you propose a revision. It describes the kinds "
            "of edits the marker makes, not the content of any manuscript."
        )
    return AgentPrompt(
        text="\n".join(lines),
        skill_id=skill.skill_id if skill is not None else None,
        skill_display_name=skill.display_name if skill is not None else None,
        skill_version=skill.version if skill is not None else None,
    )


def _manuscript_context_lines(context: ApplicationContext, project_id: str) -> list[str]:
    """The newest permitted round's manuscript, bounded for the prompt.

    **The agent gets the text it is asked about, not a title.** The context is
    read through the review layer's own door, so the material permission and
    the hash check are the same ones the desk uses. The excerpt is bounded to
    twelve visible blocks and 400 characters each; a manuscript longer than
    that is represented by its opening, and the agent is told the numbers are
    the desk's visible paragraph numbers so a citation can be checked.
    """
    for round_ in list_review_rounds(context):
        if round_.project_id != project_id:
            continue
        try:
            manuscript = read_review_manuscript(
                context, project_id=project_id, version_id=round_.version_id
            )
        except ApplicationRefusedError:
            return [
                "The manuscript for the newest round could not be read; do not invent its contents."
            ]
        lines = [
            "The manuscript context (newest permitted round; paragraph numbers are "
            "the desk's visible numbers):"
        ]
        shown = 0
        for block in manuscript.blocks:
            if block.block_kind == "paragraph":
                text = block.paragraph.text.strip()
                number = block.paragraph.number
            else:
                text = " | ".join(
                    cell.text.strip()
                    for row in block.table.rows
                    for cell in row.cells
                    if cell.text.strip()
                )
                number = block.table.number
            if not text:
                continue
            excerpt = text if len(text) <= 400 else text[:399] + "..."
            lines.append(f"[\u00b6{number}] {excerpt}")
            shown += 1
            if shown >= 12:
                break
        if shown == 0:
            lines.append("The manuscript has no readable paragraphs.")
        return lines
    return []


def _the_selected_skill(
    context: ApplicationContext, project_id: str, organization_id: str | None
) -> SkillDetail | None:
    """The skill the project's newest permitted round selected, or ``None``."""
    if organization_id is None:
        return None
    for round_ in list_review_rounds(context):
        if round_.project_id == project_id:
            return read_round_skill(
                context,
                project_id=project_id,
                version_id=round_.version_id,
                organization_id=organization_id,
            )
    return None


def send_conversation_message(
    context: ApplicationContext,
    *,
    conversation_id: str,
    text: str,
    model_id: str | None = None,
    model_provider: str | None = None,
    model_provider_model: str | None = None,
    organization_id: str | None = None,
    now: datetime | None = None,
) -> ConversationTurn:
    """Record the reader's turn in a conversation.

    **The agent's turn is deferred, and the answer says so.** The product has
    no conversation transport: what may be sent, under what consent and
    against what ceiling is the design's own open question. Keeping the
    reader's turn while ``agent_reply`` stays ``None`` and ``reply_deferred``
    is true is the minimal honest shape -- the thread is a record, and no
    model is claimed to have read anything.

    **The prompt is composed and returned, not sent.** ``agent_prompt`` is
    what a transport would carry with this turn, the selected Skill's summary
    included; :func:`agent_prompt` says whose skill that is.

    :raises ApplicationRefusedError: the store holds no such conversation.
    """
    prompt = agent_prompt(context, conversation_id=conversation_id, organization_id=organization_id)
    row = _conversation_row(context, conversation_id)
    moment = now if now is not None else datetime.now(UTC)
    seq = next_conversation_seq(context, conversation_id)
    message = ConversationMessageRow(
        message_id=str(new_id()),
        conversation_id=conversation_id,
        seq=seq,
        role=ROLE_READER,
        kind=KIND_TEXT,
        text=text,
        model_id=model_id,
        created_at=moment,
    )
    context.store.session.add(message)
    context.store.session.flush()
    if model_id is not None:
        _register_model(
            context,
            conversation_id=conversation_id,
            model_id=model_id,
            provider=model_provider or "",
            provider_model=model_provider_model or "",
            turn_id=message.message_id,
            moment=moment,
        )
    row.updated_at = moment
    context.store.session.commit()
    return ConversationTurn(
        conversation_id=conversation_id,
        reader_message=ConversationMessage(
            message_id=message.message_id,
            seq=message.seq,
            role=message.role,
            kind=message.kind,
            text=message.text,
            model_id=message.model_id,
            created_at=message.created_at,
        ),
        agent_reply=None,
        reply_deferred=True,
        agent_prompt=prompt,
    )
