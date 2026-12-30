"""The forty-seven tables that make SQLite the task authority.

Thirty-seven is not a claim to be trusted: ``tests/test_store_migrations.py``'s
parity test walks ``Base.metadata`` and the migrated schema independently, and
that is what catches a table added to one and not the other. It is written here
so a reader knows the scope of the file, and it has been wrong before -- it said
"eight" after LC-P1-08 and T01 added six tables, "fifteen" after LC-P2-08 and
LC-P2-06 added five more, "twenty-four" while the file held thirty, and
"thirty-two" by the time the feedback chain and the identifier registry had
outgrown it -- because nothing recomputed it. The count above was re-derived
from the ``__tablename__`` lines when the artifact ledger was made durable.
The count reads **forty-five** at this writing: the two review tables
(``review_suggestions``, ``review_decisions``), the trajectory index's two
(``trajectory_index_rows``, ``trajectory_fts``), the real-model loop's
``model_suggestion_runs``, the deck index's two (``ppt_index_rows``,
``ppt_fts``), the meeting-text index's two (``meeting_index_rows``,
``meeting_fts``), the pilot's in-system issue record (``pilot_issues``)
and the capability probe's record (``probe_records``) are this phase's
additions. The home workbench added the conversation pair
(``conversations``, ``conversation_messages``) in revision 0039, which
brings the count to forty-seven; the multi-project home added
``workspaces`` in revision 0043, which brings the count to forty-eight.
The number is re-derived from the ``__tablename__`` lines, never carried
forward.

Three decisions in this file are load bearing, and two of them were corrections
rather than design:

**``events.id`` and ``events.seq`` are different columns.** ``id`` is
``INTEGER PRIMARY KEY AUTOINCREMENT`` — the SQLite rowid, table-wide identity,
never used for ordering and never exposed to a client. ``seq`` is a plain
``INTEGER NOT NULL`` with ``UNIQUE(task_id, seq)``. In SQLite an
``INTEGER PRIMARY KEY`` *is* the rowid, so making ``seq`` one would have made it
unique table-wide: Task A would hold 1, 2, 5 while Task B held 3, 4, and no
client resuming with ``after_seq=<last_seen>`` could reason about one Task's
contiguous tail. ``tasks.last_event_seq`` is the counter that ``seq`` is
allocated from, inside the same transaction.

**``events.run_id`` is nullable and the requirement is enforced per event
type, by CHECK constraint.** A column-level ``NOT NULL`` would make
``task_created`` uninsertable, because a Task exists before its first Run and
can be revised between Runs (ADR-0003 C1, R-02). The constraints below are
generated from :class:`~labcairn.runtime.event.EventType` at import time, so
the closed vocabulary is enforced by the database as well as by Pydantic: an
unknown type is rejected by both, never coerced.

**Foreign keys on ``events`` are deferred.** ADR-0003 C3 requires the events to
be inserted *before* the state rows they describe, so an ``operation_intent``
event naming an ``operation_id`` whose row does not exist yet is the normal
case, not a bug. ``DEFERRABLE INITIALLY DEFERRED`` lets the insert happen first
and still checks referential integrity at COMMIT, when every row exists. The
cost is that a dangling reference is reported at commit time rather than at
insert time, which is the price of the ordering the ADR mandates.

Nothing here is a domain decision; every column traces to a frozen contract in
``labcairn.runtime`` or ``labcairn.reports``. Where a table holds a contract's
JSON document (``events.payload``), the dedicated columns beside it exist so the
event stream can be queried without deserialising.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any, Final

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

from labcairn.db.base import Base, sql_string_list
from labcairn.evidence.identifiers import (
    IdentifierProvenance,
    IdentifierScheme,
    ResolutionState,
)
from labcairn.evidence.states import (
    CheckKind,
    CheckOutcome,
    EvidenceCreator,
    EvidenceKind,
    NormalizationProfile,
    VerificationStatus,
)
from labcairn.runtime.event import EventType, event_requires_operation_context, event_requires_run
from labcairn.skills.artifacts import ArtifactKind, StageName

#: The single Phase-1 principal. See :data:`OWNER_SCOPE_NOTE`.
LOCAL_USER_ID: Final[str] = "local-user"

#: Why ``tasks.owner_id`` exists, and what it is not.
#:
#: Phase 1 is a **local, single-user** application: there is no account system,
#: no credential, and no trust boundary here. ``owner_id`` is not
#: authentication and must never be presented as one — it carries no secret and
#: authorises nothing. It exists so that two questions are answerable from the
#: schema rather than from convention: *whose* Task this is, and *what a future
#: multi-user migration has a column to populate*. When multi-user scope
#: arrives (ADR to be written; not in Phase 1), the column becomes a real
#: foreign key to a ``users`` table and the single value below becomes the
#: bootstrap principal. Until then it is a scope label, and every row written
#: by this build carries the same one.
OWNER_SCOPE_NOTE: Final[str] = (
    "Phase 1 is local single user. owner_id is a scope label, not authentication; "
    "it authorises nothing and holds no credential."
)

#: Event types that must name a Run. Generated from the frozen contract.
_RUN_SCOPED_TYPES: Final[frozenset[str]] = frozenset(
    t.value for t in EventType if event_requires_run(t)
)

#: Event types that must *not* name a Run: the Task-level pair plus the
#: annotations about material rather than attempts.
_TASK_LEVEL_TYPES: Final[frozenset[str]] = frozenset(
    t.value for t in EventType if not event_requires_run(t)
)

#: Event types that must name both a Stage and an Operation.
_OPERATION_CONTEXT_TYPES: Final[frozenset[str]] = frozenset(
    t.value for t in EventType if event_requires_operation_context(t)
)

_NON_OPERATION_CONTEXT_TYPES: Final[frozenset[str]] = frozenset(
    t.value for t in EventType if not event_requires_operation_context(t)
)

#: Event types that describe a change and therefore carry from/to state.
#: Mirrors ``runtime.event._TRANSITION_TYPES``, which is private; a behavioural
#: test asserts this set agrees with what ``Event(...)`` actually enforces, so
#: the duplication cannot drift.
_TRANSITION_TYPES: Final[frozenset[str]] = frozenset(
    t.value for t in EventType if t.name.startswith(("RUN_", "STAGE_", "OPERATION_", "APPROVAL_"))
)

#: The annotation events: no transition, and not to be used to rebuild state.
_NON_TRANSITION_TYPES: Final[frozenset[str]] = (
    frozenset(t.value for t in EventType) - _TRANSITION_TYPES
)


class UtcDateTime(TypeDecorator[datetime | None]):
    """ISO-8601 UTC text, with a naive datetime refused at the boundary.

    SQLite has no native timestamp type, and SQLAlchemy's ``DateTime`` would
    store an aware datetime without its offset and hand back a naive one —
    which is exactly the ambiguity that makes ``occurred_at`` untrustworthy.
    Storing the canonical string and **raising** on a naive value means a
    caller in the wrong timezone finds out at the write rather than discovering
    six months later that two events are four hours apart.
    """

    impl = String
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Any) -> str | None:
        if value is None:
            return None
        if not isinstance(value, datetime):
            raise TypeError(f"expected a datetime, got {type(value).__name__}")
        if value.tzinfo is None:
            raise ValueError(
                "refusing a naive datetime: the store has one timezone (UTC) and a naive "
                "value does not say which instant it means"
            )
        return value.astimezone(UTC).isoformat()

    def process_result_value(self, value: str | None, dialect: Any) -> datetime | None:
        if value is None:
            return None
        parsed = datetime.fromisoformat(value)
        return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def _list_of(values: Iterable[str]) -> str:
    return sql_string_list(list(values))


#: Characters a value may not consist of *entirely* of, for ``NonEmptyText``.
#:
#: ``NonEmptyText`` in :mod:`labcairn.sources.primitives` means *length >= 1
#: and not entirely whitespace*. ``length(trim(x)) > 0`` looks like it says
#: that and does not: SQLite's ``trim()`` removes the **space character
#: only**, so it happily accepts a tab, a newline, an NBSP and an ideographic
#: space. An earlier draft of this schema used that form, and review found 65
#: wrong-acceptances from it — one root cause across eight columns.
#:
#: Exactly the code points ``str.strip()`` removes — verified against
#: ``str.isspace()`` by ``test_the_blank_character_class_matches_python``.
#: Space is included: ``'a b'`` still matches outside the class so it is
#: accepted, while a value made entirely of spaces has nothing outside it.
#: Excluding space, as a first attempt here did, looks right and is not.
#:
#: A comment in an earlier draft said the remaining Unicode whitespace
#: "cannot be expressed in a CHECK". **That was false**, and worse than the
#: bug it documented, because it tells the next reader to stop looking: a GLOB
#: character class is one pattern term however many characters it holds. An
#: 8-point class was replaced by this one and closed the family completely.
#:
#: Written with ``chr()`` rather than escapes so the code points are visible
#: in the source instead of surviving a copy through a shell.
_NON_WHITESPACE_CODEPOINTS: Final[tuple[int, ...]] = (
    0x0009, 0x000A, 0x000B, 0x000C, 0x000D, 0x001C, 0x001D, 0x001E, 0x001F,
    0x0020, 0x0085, 0x00A0, 0x1680,
    0x2000, 0x2001, 0x2002, 0x2003, 0x2004, 0x2005, 0x2006, 0x2007, 0x2008,
    0x2009, 0x200A, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000,
)  # fmt: skip


def _whitespace_class() -> str:
    """A GLOB character class matching one whitespace code point (no negation)."""
    return "[" + "".join(chr(code) for code in _NON_WHITESPACE_CODEPOINTS) + "]"


def _has_content(column: str) -> str:
    """SQL for "this column holds at least one non-whitespace character"."""
    negated = "[" + chr(94) + _whitespace_class()[1:]
    return f"{column} GLOB '*{negated}*'"


def _no_edge_whitespace(column: str) -> str:
    """SQL for "this column neither begins nor ends with whitespace"."""
    cls = _whitespace_class()
    return f"{column} NOT GLOB '{cls}*' AND {column} NOT GLOB '*{cls}'"


def _locator_kind_glob_check() -> str:
    """SQL restricting ``locator_key`` to the kinds LabCairn can resolve.

    A rendered key opens with its length-prefixed discriminator --
    ``k=3:csv|``, ``k=4:xlsx|``, ``k=4:docx|`` -- so the prefix is
    *generated* from the kind rather than written out, for two reasons that
    each cost a bug:

    * the prefix length is the kind's spelling length and is not constant
      (``pdf`` and ``csv`` are 3, ``text``, ``xlsx`` and ``docx`` are 4). A
      hand-written ``k=3:`` accepted the first two and refused the others;
    * the length prefix is exactly what makes the key injective, so a
      constraint that ignores it is not constraining the thing the key is for.

    Generated here for the reason :func:`_a1_glob_check` generates its 21
    alternatives: a hand-written list of GLOBs is a second spelling of a
    closed set, and closed sets are where the second spelling drifts.

    **No ``?`` wildcard, and that is not an oversight.** ``locator_key GLOB
    'k=?:csv|*'`` reads better and cannot be used: SQLAlchemy reads ``:csv`` as
    a bind parameter, so all the alternatives compiled to the literal
    ``'k=?NULL|*'`` and the table accepted nothing. The parity test passed
    through it, because the migration and the ORM were mangled identically --
    a test comparing two texts cannot catch both being wrong. Only writing a
    row that must be refused catches it.

    **LC-P2-07 added ``docx``**, which is the fifth kind rather than a
    widening of the four. It is a separate kind because a Word address is
    structurally different: it names a package part and an element path
    rather than a page or a cell, and it carries the **view** the character
    range is in -- which is what makes the same range mean different
    characters in the accepted and the rejected text.
    """
    return " OR ".join(
        f"locator_key GLOB 'k={len(kind)}:{kind}|*'"
        for kind in ("pdf", "text", "csv", "xlsx", "docx", "pptx", "meeting")
    )


def _a1_glob_check(column: str) -> str:
    """Render ``XlsxCellRef``'s pattern as a SQLite GLOB disjunction.

    ``XlsxCellRef`` in :mod:`labcairn.sources.locators` is
    ``^[A-Z]{1,3}[1-9][0-9]{0,6}$``, and GLOB has no bounded repetition, so
    the pattern is expanded into one alternative per (letters, digits) pair
    — 3 x 7 = 21 terms. GLOB matches the whole string, so each alternative
    is an exact shape rather than a prefix.

    Generated rather than hand-written because a hand-written approximation
    is how ``b12`` and ``B12`` end up as two rows in the same ledger, which
    is the failure ``locators.py`` names when it explains why lowercase is
    rejected rather than upcased.
    """
    alternatives = [
        f"{column} GLOB '{'[A-Z]' * letters}{'[1-9]' + '[0-9]' * (digits - 1)}'"
        for letters in range(1, 4)
        for digits in range(1, 8)
    ]
    return " OR ".join(alternatives)


# --------------------------------------------------------------------------- #
# tasks
# --------------------------------------------------------------------------- #


class TaskRow(Base):
    """The continuing research objective, and the per-Task ``seq`` counter.

    ``last_event_seq`` is the reason this table is the natural place for the
    counter: it is the row the transaction already has a write lock on (under
    ``BEGIN IMMEDIATE``), so allocating from it cannot interleave with another
    writer's allocation for the same Task. A counter in the ``events`` table
    would need its own lock and could be raced.
    """

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    #: See :data:`OWNER_SCOPE_NOTE`. Not authentication.
    owner_id: Mapped[str] = mapped_column(Text, nullable=False, default=LOCAL_USER_ID)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    success_criterion: Mapped[str] = mapped_column(Text, nullable=False)
    #: The ids of the materials the Task is bound to, as SourceId strings.
    #: Each id is minted from the material's location, so an edited file keeps
    #: its identity; the content hash is what detects drift, and it lives on
    #: the source row and on the receipt's chain, not here.
    bound_source_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    #: Highest ``seq`` handed out for this Task. 0 means "no events yet".
    last_event_seq: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    __table_args__ = (
        CheckConstraint("last_event_seq >= 0", name="last_event_seq_non_negative"),
        CheckConstraint("revision >= 1", name="revision_positive"),
    )


# --------------------------------------------------------------------------- #
# runs
# --------------------------------------------------------------------------- #


class RunRow(Base):
    """One execution attempt against a Task. A resume is a new Run."""

    __tablename__ = "runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    task_id: Mapped[str] = mapped_column(
        Text, ForeignKey("tasks.task_id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    started_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    __table_args__ = (
        Index("ix_runs_task_id", "task_id"),
        CheckConstraint("attempt >= 1", name="attempt_positive"),
    )


# --------------------------------------------------------------------------- #
# stages
# --------------------------------------------------------------------------- #


class StageRow(Base):
    """A bounded unit of work inside a Run with declared inputs and outputs."""

    __tablename__ = "stages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    stage_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    task_id: Mapped[str] = mapped_column(
        Text, ForeignKey("tasks.task_id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[str] = mapped_column(
        Text, ForeignKey("runs.run_id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Content hashes consumed and produced. "Changed input invalidates
    #: downstream" is enforced by comparing these, never by mtime.
    input_hashes: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    output_hashes: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    blocked_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    __table_args__ = (
        Index("ix_stages_run_id", "run_id"),
        # A reason attached to something that is not blocked is a claim about
        # something that did not happen. Mirrors Stage._reason_only_when_blocked.
        CheckConstraint(
            "(status = 'blocked') = (blocked_reason IS NOT NULL)", name="reason_only_when_blocked"
        ),
    )


# --------------------------------------------------------------------------- #
# operations
# --------------------------------------------------------------------------- #


class OperationRow(Base):
    """One attempt at one side effect."""

    __tablename__ = "operations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    operation_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    task_id: Mapped[str] = mapped_column(
        Text, ForeignKey("tasks.task_id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[str] = mapped_column(
        Text, ForeignKey("runs.run_id", ondelete="CASCADE"), nullable=False
    )
    stage_id: Mapped[str] = mapped_column(
        Text, ForeignKey("stages.stage_id", ondelete="CASCADE"), nullable=False
    )
    state: Mapped[str] = mapped_column(String(32), nullable=False)
    #: A registered capability id, not free text: policy resolves by capability
    #: and a typo must fail closed rather than fall through to a default.
    capability: Mapped[str] = mapped_column(String(200), nullable=False)
    resource_key: Mapped[str] = mapped_column(String(2000), nullable=False)
    depends_on: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    args_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    __table_args__ = (
        Index("ix_operations_run_id", "run_id"),
        Index("ix_operations_stage_id", "stage_id"),
    )


# --------------------------------------------------------------------------- #
# approvals
# --------------------------------------------------------------------------- #


class ApprovalRow(Base):
    """A human decision, recorded as a row rather than a transient UI flag."""

    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    approval_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    task_id: Mapped[str] = mapped_column(
        Text, ForeignKey("tasks.task_id", ondelete="CASCADE"), nullable=False
    )
    operation_id: Mapped[str] = mapped_column(
        Text, ForeignKey("operations.operation_id", ondelete="CASCADE"), nullable=False
    )
    capability: Mapped[str] = mapped_column(String(200), nullable=False)
    resource_key: Mapped[str] = mapped_column(String(2000), nullable=False)
    args_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    state: Mapped[str] = mapped_column(String(32), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    granted_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    consumed_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    #: What the policy said at the moment of the grant. **Null until granted.**
    #: LC-P2-02 T00: the spend reads it here rather than taking it as an
    #: argument, so a caller cannot present a digest nobody recorded.
    grant_policy_digest: Mapped[str | None] = mapped_column(String(64), nullable=True)
    #: The sources the consent was bound to, and the hash each had then.
    #: **Empty is a fact** — the grant covered no source file.
    bound_sources: Mapped[list[dict[str, str]]] = mapped_column(JSON, nullable=False, default=list)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    __table_args__ = (
        Index("ix_approvals_operation_id", "operation_id"),
        CheckConstraint(
            "granted_at IS NULL OR expires_at > granted_at",
            name="expiry_after_grant",
        ),
        CheckConstraint(
            "consumed_at IS NULL OR granted_at IS NULL OR consumed_at >= granted_at",
            name="consume_after_grant",
        ),
    )


# --------------------------------------------------------------------------- #
# checkpoints
# --------------------------------------------------------------------------- #


class CheckpointRow(Base):
    """Immutable, versioned evidence that a stage boundary was crossed.

    ``through_seq`` is a per-Task ``seq``, not a rowid and not a wall clock:
    it names the highest event included, so "resume from here" is expressible
    without trusting the timestamps (ADR-0003 C1).
    """

    __tablename__ = "checkpoints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    checkpoint_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    task_id: Mapped[str] = mapped_column(
        Text, ForeignKey("tasks.task_id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[str] = mapped_column(
        Text, ForeignKey("runs.run_id", ondelete="CASCADE"), nullable=False
    )
    stage_id: Mapped[str] = mapped_column(
        Text, ForeignKey("stages.stage_id", ondelete="CASCADE"), nullable=False
    )
    through_seq: Mapped[int] = mapped_column(Integer, nullable=False)
    material_hashes: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    __table_args__ = (
        Index("ix_checkpoints_run_id", "run_id"),
        CheckConstraint("through_seq >= 1", name="through_seq_positive"),
    )


# --------------------------------------------------------------------------- #
# artifacts
# --------------------------------------------------------------------------- #


class ArtifactRow(Base):
    """One generated output and everything needed to say where it came from.

    Mirrors :class:`labcairn.reports.receipt.ArtifactReceipt`. The contract is
    frozen and owned by another task, so this table stores its fields rather
    than redefining them, and ``derived_from`` keeps the provenance chain as
    JSON so it stays comparable against the contract's own model.
    """

    __tablename__ = "artifacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    #: The receipt's ``receipt_id``. Named ``artifact_id`` here because the table
    #: is the artifact ledger; the value is the frozen contract's id verbatim.
    artifact_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    task_id: Mapped[str] = mapped_column(
        Text, ForeignKey("tasks.task_id", ondelete="CASCADE"), nullable=False
    )
    #: Nullable: an artifact may be recorded against the Task outside any Run
    #: (``artifact_recorded`` is an annotation event and carries no run_id).
    run_id: Mapped[str | None] = mapped_column(
        Text, ForeignKey("runs.run_id", ondelete="CASCADE"), nullable=True
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    relative_path: Mapped[str] = mapped_column(String(2000), nullable=False)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    produced_by: Mapped[str] = mapped_column(String(32), nullable=False)
    producer_id: Mapped[str] = mapped_column(String(200), nullable=False)
    derived_from: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    staleness: Mapped[str] = mapped_column(String(16), nullable=False, default="current")
    staleness_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    media_type: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    __table_args__ = (
        # LC-P1-11 versions artifacts rather than overwriting them, so the
        # previous bytes stay addressable. (task, path, revision) is unique.
        UniqueConstraint("task_id", "relative_path", "revision", name="uq_artifacts_revision"),
        Index("ix_artifacts_run_id", "run_id"),
        CheckConstraint("size_bytes >= 0", name="size_non_negative"),
        CheckConstraint("revision >= 1", name="revision_positive"),
        # A stale mark nobody can act on is decoration; a reason on something
        # that is not stale is a claim about something that did not happen.
        CheckConstraint(
            "(staleness = 'stale') = (staleness_reason IS NOT NULL)",
            name="staleness_reason_paired",
        ),
    )


# --------------------------------------------------------------------------- #
# events
# --------------------------------------------------------------------------- #


class EventRow(Base):
    """One immutable, append-only fact. Append-only is enforced, not merely
    documented: :mod:`labcairn.db.repository` is the only writer and it never
    issues an UPDATE or DELETE against this table.
    """

    __tablename__ = "events"

    #: Table-wide row identity. **Never** used for ordering and never exposed
    #: as a Task-local number. See the module docstring for why it cannot be.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    #: Per-Task, gapless from 1, allocated inside the same transaction from
    #: ``tasks.last_event_seq``. A plain column, not a rowid.
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    event_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    task_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("tasks.task_id", ondelete="CASCADE", deferrable=True, initially="DEFERRED"),
        nullable=False,
    )
    #: **Nullable.** Required only for the five Run-scoped families; a Task
    #: exists before its first Run and can be revised between Runs (R-02).
    run_id: Mapped[str | None] = mapped_column(
        Text,
        ForeignKey("runs.run_id", ondelete="CASCADE", deferrable=True, initially="DEFERRED"),
        nullable=True,
    )
    stage_id: Mapped[str | None] = mapped_column(
        Text,
        ForeignKey("stages.stage_id", ondelete="CASCADE", deferrable=True, initially="DEFERRED"),
        nullable=True,
    )
    operation_id: Mapped[str | None] = mapped_column(
        Text,
        ForeignKey(
            "operations.operation_id", ondelete="CASCADE", deferrable=True, initially="DEFERRED"
        ),
        nullable=True,
    )
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    from_state: Mapped[str | None] = mapped_column(String(64), nullable=True)
    to_state: Mapped[str | None] = mapped_column(String(64), nullable=True)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    #: Informational only. Never used to order anything.
    occurred_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    #: The frozen ``Event`` document, so the whole contract round-trips and a
    #: field added to it later is not lost by the columns above.
    #:
    #: Named ``document`` rather than ``payload`` deliberately. ADR-0003 C1
    #: reserves ``payload`` for the **type-specific** content an event carries,
    #: and this column holds the entire event. Two different things sharing one
    #: name is how a reader comes to believe the store keeps the C1 payload when
    #: it keeps something else.
    document: Mapped[str] = mapped_column(Text, nullable=False)

    #: ADR-0003 C1's ``payload``: JSON, validated against the type's model.
    #: Empty for every event type with no registered schema (ADR-0007).
    payload: Mapped[str] = mapped_column(Text, nullable=False, server_default="{}")

    __table_args__ = (
        # The gapless backstop. Allocation under BEGIN IMMEDIATE should make this
        # unreachable; it exists so that an allocation bug is a loud IntegrityError
        # rather than a silently interleaved log.
        UniqueConstraint("task_id", "seq", name="uq_events_task_seq"),
        Index("ix_events_run_id", "run_id"),
        Index("ix_events_task_id_type", "task_id", "type"),
        CheckConstraint("seq >= 1", name="seq_positive"),
        # --- the closed vocabulary, enforced by the database -----------------
        # An event type this build has never heard of is a newer writer.
        # Rejecting it here means a raw INSERT bypassing the ORM is refused too.
        CheckConstraint(
            f"type IN {_list_of(t.value for t in EventType)}",
            name="type_is_closed_vocabulary",
        ),
        # --- R-02: run_id required per event type, never per column ----------
        CheckConstraint(
            f"((type IN {_list_of(_RUN_SCOPED_TYPES)}) AND run_id IS NOT NULL)"
            f" OR ((type IN {_list_of(_TASK_LEVEL_TYPES)}) AND run_id IS NULL)",
            name="run_id_matches_event_type",
        ),
        # --- operation.* events name both a Stage and an Operation ----------
        CheckConstraint(
            f"((type IN {_list_of(_OPERATION_CONTEXT_TYPES)})"
            f" AND stage_id IS NOT NULL AND operation_id IS NOT NULL)"
            f" OR ((type IN {_list_of(_NON_OPERATION_CONTEXT_TYPES)})"
            f" AND operation_id IS NULL)",
            name="operation_context_matches_event_type",
        ),
        # --- an event that describes a change carries from/to; an
        #     annotation carries neither and must not be used to rebuild state
        CheckConstraint(
            f"((type IN {_list_of(_TRANSITION_TYPES)})"
            f" AND from_state IS NOT NULL AND to_state IS NOT NULL)"
            f" OR ((type IN {_list_of(_NON_TRANSITION_TYPES)})"
            f" AND from_state IS NULL AND to_state IS NULL)",
            name="transition_matches_event_type",
        ),
        # Must stay last: SQLAlchemy only accepts the __table_args__ dict in
        # final position. AUTOINCREMENT is what stops SQLite from ever reusing
        # an events.id, so a row deleted by hand cannot have its identity
        # silently handed to a different event.
        {"sqlite_autoincrement": True},
    )


# --------------------------------------------------------------------------- #
# sources
# --------------------------------------------------------------------------- #


class SourceRow(Base):
    """One ingested material file.

    Persists :class:`labcairn.sources.source.Source`, whose contract LC-P1-02
    froze and which LC-P1-05 left unstored -- the store held outputs
    (``artifacts``) but nothing held the inputs a report cites. There is no
    ``task_id``: a material belongs to the workspace, not to a Task, and it
    must outlive the Tasks that cite it.

    ``content_sha256`` is stored, never refreshed. ADR-0004 I4 says drift
    invalidates downstream rather than silently re-reading, and a hash that
    updated itself would make drift undetectable.
    """

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    #: See :data:`LOCAL_USER_ID`. Not authentication; the question it answers
    #: is whose material this is, so a future multi-user migration has a
    #: column to populate.
    owner_id: Mapped[str] = mapped_column(Text, nullable=False, default=LOCAL_USER_ID)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    display_name: Mapped[str] = mapped_column(String(2000), nullable=False)
    relative_path: Mapped[str] = mapped_column(String(2000), nullable=False, unique=True)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    readability: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Required non-empty when unreadable, absent otherwise. A disclosure
    #: nobody has to write is a disclosure nobody writes, so its absence is a
    #: schema error rather than a default.
    readability_disclosure: Mapped[str | None] = mapped_column(Text, nullable=True)
    identifiers: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    ingested_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    __table_args__ = (
        Index("ix_sources_content_sha256", "content_sha256"),
        CheckConstraint("size_bytes >= 0", name="source_size_non_negative"),
        # Closed vocabulary, mirroring ``events.type``. Without it the pairing
        # check below is one-sided: a typo like 'unreadable' would sail through
        # with no disclosure, and ADR-0004 A7 would not be enforced by the
        # database at all. An event type this build has never heard of is a
        # newer writer or a bug, and a raw INSERT bypassing the ORM is refused
        # too; the same standard applies here.
        CheckConstraint(
            "kind IN ('pdf', 'markdown', 'text', 'csv', 'xlsx', 'docx', "
            "'pptx', 'meeting_text', 'other')",
            name="source_kind_vocabulary",
        ),
        CheckConstraint(
            "readability IN ('readable', 'unreadable_no_ocr', 'unparseable')",
            name="source_readability_vocabulary",
        ),
        # ADR-0004 A7: "we could not look" is not "there was nothing there".
        # A disclosure attached to something we did read is a claim about
        # something that did not happen.
        CheckConstraint(
            "(readability <> 'readable') = (readability_disclosure IS NOT NULL)",
            name="source_disclosure_paired",
        ),
        # Paired is not the same as meaningful. A disclosure nobody can read is
        # the same failure the pairing exists to prevent, wearing a string.
        CheckConstraint(
            "readability_disclosure IS NULL OR " + _has_content("readability_disclosure"),
            name="source_disclosure_non_empty",
        ),
        # Defence in depth, not a second implementation of
        # ``require_workspace_relative``. The application validator is the
        # contract; this refuses the shapes that make a stored path dangerous
        # if a row is ever written by something that skipped it -- absolute,
        # parent-escaping, a Windows separator, or a redundant '.' segment.
        # A stored ``..`` is precisely what that validator refuses.
        CheckConstraint(
            "relative_path NOT GLOB '/*' AND relative_path NOT GLOB '*\\*' "
            "AND relative_path NOT GLOB '../*' AND relative_path NOT GLOB '*/../*' "
            "AND relative_path NOT GLOB '*/..' AND relative_path <> '..' "
            "AND relative_path NOT GLOB './*' AND relative_path NOT GLOB '*/./*' "
            "AND relative_path NOT GLOB '*/.' AND relative_path <> '.' "
            "AND " + _has_content("relative_path"),
            name="source_relative_path_workspace_relative",
        ),
        # The four shapes above are not the whole set. Also refused: a Windows
        # drive letter written with forward slashes (`C:win/path` has no
        # backslash to catch), an empty path segment (`papers/`, `papers//p.pdf`
        # both split to `''`), and surrounding whitespace — every one of which
        # require_workspace_relative rejects.
        CheckConstraint(
            "relative_path NOT GLOB '[A-Za-z]:*' "
            "AND relative_path NOT LIKE '%/' AND relative_path NOT LIKE '%//%' "
            "AND " + _no_edge_whitespace("relative_path"),
            name="source_relative_path_no_empty_segment",
        ),
        CheckConstraint(
            "length(content_sha256) = 64 AND content_sha256 NOT GLOB '*[^0-9a-f]*'",
            name="source_content_sha256_shape",
        ),
        CheckConstraint(_has_content("display_name"), name="source_display_name_non_empty"),
        CheckConstraint(_has_content("source_id"), name="source_id_non_empty"),
        CheckConstraint(_has_content("owner_id"), name="source_owner_id_non_empty"),
        # ``size_bytes`` is declared INTEGER, and SQLite will happily store the
        # string 'abc' in it, or convert '1e3' to 1000 without a trace. The
        # latter is what ``primitives.py`` calls the thing this project exists
        # to prevent: a payload written where a string belonged is accepted,
        # silently rewritten, and nothing downstream can tell.
        CheckConstraint("typeof(size_bytes) = 'integer'", name="source_size_bytes_is_integer"),
    )


# --------------------------------------------------------------------------- #
# source_problems


class SourceProblemRow(Base):
    """One disclosure about a material: why it could not be read, or what was
    found in it that a reader must know.

    Revision 0004 added this because every adapter produced these records and
    **nothing wrote them**. A disclosure with no destination is not a
    disclosure -- the same argument ``sources.readability_disclosure`` makes
    for itself.

    ``location`` is a not-null sentinel rather than a nullable column because
    SQLite compares NULLs as distinct inside a UNIQUE index, so a nullable
    location would let "the same whole-file problem, once per run" succeed.
    """

    __tablename__ = "source_problems"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[str] = mapped_column(Text, nullable=False)
    extraction_version: Mapped[str] = mapped_column(String(64), nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)
    location: Mapped[str] = mapped_column(String(2000), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "source_id",
            "extraction_version",
            "code",
            "location",
            name="uq_source_problems",
        ),
        Index("ix_source_problems_source_id", "source_id"),
        CheckConstraint("length(trim(detail)) > 0", name="source_problem_detail_non_empty"),
    )


# --------------------------------------------------------------------------- #
# source_texts
# --------------------------------------------------------------------------- #


class SourceTextRow(Base):
    """Extracted text for one addressable place in one material.

    ADR-0009. The key is ``(source_content_sha256, extraction_version,
    locator)``, and every part of it is load-bearing:

    * the **content hash** binds the text to the exact bytes it came from, so
      a modified file cannot inherit old text and ADR-0004's A2 fires;
    * the **extraction version** keeps a new extraction beside an old one
      rather than overwriting it, so an anchor written under the old version
      still resolves and the divergence becomes detectable rather than silent;
    * the **locator** separates the many addresses of one material.

    ``locator_key`` is a canonical, NOT NULL, indexable rendering of the typed
    locator columns beside it. SQLite treats NULLs as distinct inside a UNIQUE
    index, so a unique constraint over the nullable locator columns would not
    constrain even one row; this column is what makes the key enforceable. It
    is derived, never the source of truth -- ADR-0004 rejects prose locators
    precisely because they cannot be re-derived from anything, and this one is
    re-derivable from typed columns that can be.
    """

    __tablename__ = "source_texts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    #: The material's content hash at extraction time. Deliberately *not* a
    #: foreign key to ``sources.content_sha256``: text outlives the row it was
    #: extracted from, because a replaced file must not orphan the text that
    #: existing anchors still resolve against.
    source_content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    #: Which extraction produced this. Derived from the library version and an
    #: adapter revision, not a constant somebody has to remember to bump.
    extraction_version: Mapped[str] = mapped_column(String(64), nullable=False)
    locator_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Canonical rendering of the typed columns below. See the class docstring.
    locator_key: Mapped[str] = mapped_column(String(2000), nullable=False)
    page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    line_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    line_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    row_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    column_name: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    sheet_name: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    cell_ref: Mapped[str | None] = mapped_column(String(200), nullable=True)
    #: LC-P2-07. The DOCX address: which package part, which element in
    #: it, which view, and the character range within that element's text.
    #: ``view`` is a column and not an implicit default because the same
    #: range means different characters in the accepted and the rejected
    #: text, and an address that could mean either is not an address.
    docx_part: Mapped[str | None] = mapped_column(String(200), nullable=True)
    docx_element_path: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    docx_view: Mapped[str | None] = mapped_column(String(16), nullable=True)
    docx_char_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    docx_char_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    #: Phase 4 (P4-MS). The PPTX address: the 1-based slide, the object's
    #: 1-based position within that slide, and which kind of object it is.
    #: The kind is a column for the reason the DOCX view is one -- a title
    #: and a note on the same slide can carry the same words at the same
    #: position, and two addresses that resolve to different text must not
    #: share a key.
    pptx_slide: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pptx_position: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pptx_object_kind: Mapped[str | None] = mapped_column(String(16), nullable=True)
    #: Phase 4 (P4-MS). The meeting-text address: which shape of record,
    #: its 1-based ordinal within the file, and -- for a transcript entry
    #: only -- the container's own timestamp. A paragraph has no time, and
    #: inventing one would be a conclusion the bytes do not carry.
    meeting_record_format: Mapped[str | None] = mapped_column(String(16), nullable=True)
    meeting_record_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    meeting_timestamp: Mapped[str | None] = mapped_column(String(64), nullable=True)
    #: The extracted text. Wrapped in
    #: :class:`labcairn.security.untrusted.UntrustedText` on the way *out*, not
    #: on the way in: storage is not what makes material untrusted, and
    #: dropping the wrapper at the database boundary would defeat ADR-0003 C6.
    text: Mapped[str] = mapped_column(Text, nullable=False)
    text_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "source_content_sha256",
            "extraction_version",
            "locator_key",
            name="uq_source_texts_address",
        ),
        Index("ix_source_texts_sha", "source_content_sha256"),
        # Closed vocabulary, same standard as ``events.type``. Every shape
        # CHECK below is an implication keyed on ``locator_kind``, so an
        # unrecognised kind satisfies all of them vacuously and every typed
        # column can be NULL. 'banana', 'PDF' and '' must not be storable.
        # COMPUTATION is a real LocatorKind but has no extracted text -- a
        # derived number is addressed by the operator that produced it, so it
        # belongs in no row of this table.
        CheckConstraint(
            "locator_kind IN ('pdf', 'text', 'csv', 'xlsx', 'docx', 'pptx', 'meeting')",
            name="source_texts_kind_vocabulary",
        ),
        # Exactly the typed columns each locator kind defines, and no others.
        # A half-populated locator resolves to the wrong thing silently, which
        # is the failure this table exists to make impossible.
        #
        # These must be **exhaustive**: an earlier draft constrained only the
        # columns a kind *uses*, so a row could claim to be a text locator and
        # a PDF page and a CSV cell at once -- a row no conforming code can
        # produce and none can consume. Each check now names every column.
        CheckConstraint(
            "locator_kind <> 'pdf' OR (page IS NOT NULL AND line_start IS NULL "
            "AND line_end IS NULL AND section IS NULL AND row_number IS NULL "
            "AND column_name IS NULL AND sheet_name IS NULL AND cell_ref IS NULL "
            "AND docx_part IS NULL AND docx_element_path IS NULL AND docx_view IS NULL "
            "AND docx_char_start IS NULL AND docx_char_end IS NULL "
            "AND pptx_slide IS NULL AND pptx_position IS NULL "
            "AND pptx_object_kind IS NULL AND meeting_record_format IS NULL "
            "AND meeting_record_index IS NULL AND meeting_timestamp IS NULL)",
            name="source_texts_pdf_shape",
        ),
        CheckConstraint(
            "locator_kind <> 'text' OR (line_start IS NOT NULL AND page IS NULL "
            "AND row_number IS NULL AND column_name IS NULL AND sheet_name IS NULL "
            "AND cell_ref IS NULL AND docx_part IS NULL AND docx_element_path IS NULL "
            "AND docx_view IS NULL AND docx_char_start IS NULL "
            "AND docx_char_end IS NULL "
            "AND pptx_slide IS NULL AND pptx_position IS NULL "
            "AND pptx_object_kind IS NULL AND meeting_record_format IS NULL "
            "AND meeting_record_index IS NULL AND meeting_timestamp IS NULL)",
            name="source_texts_text_shape",
        ),
        CheckConstraint(
            "locator_kind <> 'csv' OR (row_number IS NOT NULL AND column_name IS NOT NULL "
            "AND page IS NULL AND line_start IS NULL AND line_end IS NULL "
            "AND section IS NULL AND sheet_name IS NULL AND cell_ref IS NULL "
            "AND docx_part IS NULL AND docx_element_path IS NULL AND docx_view IS NULL "
            "AND docx_char_start IS NULL AND docx_char_end IS NULL "
            "AND pptx_slide IS NULL AND pptx_position IS NULL "
            "AND pptx_object_kind IS NULL AND meeting_record_format IS NULL "
            "AND meeting_record_index IS NULL AND meeting_timestamp IS NULL)",
            name="source_texts_csv_shape",
        ),
        CheckConstraint(
            "locator_kind <> 'xlsx' OR (sheet_name IS NOT NULL AND cell_ref IS NOT NULL "
            "AND page IS NULL AND line_start IS NULL AND line_end IS NULL "
            "AND section IS NULL AND row_number IS NULL AND column_name IS NULL "
            "AND docx_part IS NULL AND docx_element_path IS NULL AND docx_view IS NULL "
            "AND docx_char_start IS NULL AND docx_char_end IS NULL "
            "AND pptx_slide IS NULL AND pptx_position IS NULL "
            "AND pptx_object_kind IS NULL AND meeting_record_format IS NULL "
            "AND meeting_record_index IS NULL AND meeting_timestamp IS NULL)",
            name="source_texts_xlsx_shape",
        ),
        # LC-P2-07. A DOCX address names a package part, an element path in
        # it, the view the range is in, and the range itself. The view is
        # constrained to the two ADR-0014 D4 views because a third would be
        # an address that resolves to nothing.
        #
        # The character range is optional -- absent means the whole element --
        # and both endpoints are set or neither, exactly as the PDF locator
        # requires. A one-ended range cannot be located, and inferring the
        # missing end would be the silent correction LC-P1-02 forbids.
        CheckConstraint(
            "locator_kind <> 'docx' OR (docx_part IS NOT NULL "
            "AND docx_element_path IS NOT NULL AND docx_view IS NOT NULL "
            "AND docx_view IN ('accepted', 'rejected') "
            "AND ((docx_char_start IS NULL AND docx_char_end IS NULL) "
            "OR (docx_char_start IS NOT NULL AND docx_char_end IS NOT NULL "
            "AND docx_char_end >= docx_char_start)) "
            "AND page IS NULL AND line_start IS NULL AND line_end IS NULL "
            "AND section IS NULL AND row_number IS NULL AND column_name IS NULL "
            "AND sheet_name IS NULL AND cell_ref IS NULL "
            "AND pptx_slide IS NULL AND pptx_position IS NULL "
            "AND pptx_object_kind IS NULL AND meeting_record_format IS NULL "
            "AND meeting_record_index IS NULL AND meeting_timestamp IS NULL)",
            name="source_texts_docx_shape",
        ),
        # Phase 4 (P4-MS). A PPTX address names a slide, an object's position
        # within it and the object's kind -- the three fields the deck reader
        # emits, and nothing else. The kind is constrained to the reader's
        # closed vocabulary: a sixth kind would be an address no extraction
        # produces.
        CheckConstraint(
            "locator_kind <> 'pptx' OR (pptx_slide IS NOT NULL "
            "AND pptx_position IS NOT NULL AND pptx_object_kind IS NOT NULL "
            "AND pptx_object_kind IN ('title', 'body', 'notes', 'table', 'image') "
            "AND page IS NULL AND line_start IS NULL AND line_end IS NULL "
            "AND section IS NULL AND row_number IS NULL AND column_name IS NULL "
            "AND sheet_name IS NULL AND cell_ref IS NULL "
            "AND docx_part IS NULL AND docx_element_path IS NULL AND docx_view IS NULL "
            "AND docx_char_start IS NULL AND docx_char_end IS NULL "
            "AND meeting_record_format IS NULL AND meeting_record_index IS NULL "
            "AND meeting_timestamp IS NULL)",
            name="source_texts_pptx_shape",
        ),
        # Phase 4 (P4-MS). A meeting-text address names the record's shape,
        # its 1-based ordinal and -- for an entry only -- the timestamp the
        # container recorded. The two format rules are the index's own
        # (0028): an entry is timed and a paragraph is not, because a
        # paragraph has no time and inventing one would be a conclusion the
        # bytes do not carry.
        CheckConstraint(
            "locator_kind <> 'meeting' OR (meeting_record_format IS NOT NULL "
            "AND meeting_record_format IN ('entry', 'paragraph') "
            "AND meeting_record_index IS NOT NULL AND meeting_record_index >= 1 "
            "AND (meeting_record_format <> 'entry' OR meeting_timestamp IS NOT NULL) "
            "AND (meeting_record_format <> 'paragraph' OR meeting_timestamp IS NULL) "
            "AND page IS NULL AND line_start IS NULL AND line_end IS NULL "
            "AND section IS NULL AND row_number IS NULL AND column_name IS NULL "
            "AND sheet_name IS NULL AND cell_ref IS NULL "
            "AND docx_part IS NULL AND docx_element_path IS NULL AND docx_view IS NULL "
            "AND docx_char_start IS NULL AND docx_char_end IS NULL "
            "AND pptx_slide IS NULL AND pptx_position IS NULL "
            "AND pptx_object_kind IS NULL)",
            name="source_texts_meeting_shape",
        ),
        # Every kind pins line_end and section to its own columns. text may
        # carry them; nothing else may.
        # NOTE: these two became wholly implied once the shape checks above
        # were made exhaustive. They are kept as belt and braces for
        # readability, not because they constrain anything a shape check does
        # not — a test cannot distinguish them, which is why this says so
        # rather than leaving two constraints looking load-bearing.
        CheckConstraint(
            "line_end IS NULL OR locator_kind = 'text'",
            name="source_texts_line_end_is_text",
        ),
        CheckConstraint(
            "section IS NULL OR locator_kind = 'text'",
            name="source_texts_section_is_text",
        ),
        CheckConstraint(
            "section IS NULL OR " + _has_content("section"),
            name="source_texts_section_non_empty",
        ),
        CheckConstraint(
            "column_name IS NULL OR " + _has_content("column_name"),
            name="source_texts_column_name_non_empty",
        ),
        CheckConstraint(
            "sheet_name IS NULL OR " + _has_content("sheet_name"),
            name="source_texts_sheet_name_non_empty",
        ),
        # The key column of the key table. It had no shape constraint at all,
        # so '', 'not-a-hash' and '../../etc/passwd' were storable -- and since
        # the UNIQUE is (sha, version, locator_key), two rows with '' and
        # different versions coexist as "the same content", which is the exact
        # guarantee this design rests on.
        CheckConstraint(
            "length(source_content_sha256) = 64 AND source_content_sha256 NOT GLOB '*[^0-9a-f]*'",
            name="source_texts_content_sha256_shape",
        ),
        # Declared INTEGER, but SQLite stores 'abc' and silently converts
        # '1e3' to 1000. Comparisons do not help: INTEGER sorts before TEXT,
        # so 'abc' >= 1 is TRUE and every `>= 1` check above is bypassable
        # with a string. typeof() is the only thing that distinguishes them.
        CheckConstraint(
            "(page IS NULL) OR typeof(page) = 'integer'",
            name="source_texts_page_is_integer",
        ),
        CheckConstraint(
            "(line_start IS NULL) OR typeof(line_start) = 'integer'",
            name="source_texts_line_start_is_integer",
        ),
        CheckConstraint(
            "(line_end IS NULL) OR typeof(line_end) = 'integer'",
            name="source_texts_line_end_is_integer",
        ),
        CheckConstraint(
            "(row_number IS NULL) OR typeof(row_number) = 'integer'",
            name="source_texts_row_number_is_integer",
        ),
        # XlsxCellRef's pattern, expanded into GLOB alternatives. Without it
        # 'b2', '$B$2', 'B0', 'Sheet1!A1' and 'BB2' are all storable, and this
        # table *is* the ledger locators.py warns would make seen_cells() lie.
        CheckConstraint(_a1_glob_check("cell_ref"), name="source_texts_cell_ref_a1"),
        CheckConstraint(
            _has_content("locator_key") + " AND " + _has_content("extraction_version"),
            name="source_texts_key_non_empty",
        ),
        CheckConstraint(
            "length(text_sha256) = 64 AND text_sha256 NOT GLOB '*[^0-9a-f]*'",
            name="source_texts_text_sha256_shape",
        ),
        # Bounded by what a consumer can accept: UntrustedText refuses above
        # two million characters, so a longer row could be written and then
        # never read back through the only sanctioned path.
        CheckConstraint(
            "length(text) <= 2000000",
            name="source_texts_text_length",
        ),
        CheckConstraint("page IS NULL OR page >= 1", name="source_texts_page_positive"),
        CheckConstraint("row_number IS NULL OR row_number >= 1", name="source_texts_row_positive"),
        CheckConstraint(
            "line_start IS NULL OR (line_start >= 1 "
            "AND (line_end IS NULL OR line_end >= line_start))",
            name="source_texts_line_range",
        ),
    )


# ---------------------------------------------------------------------------
# LC-P1-09 — the evidence ledger
# ---------------------------------------------------------------------------
# ADR-0004 Contract 1 types these records in Pydantic, and every invariant
# below is already a validator on ``labcairn.evidence.record``. The CHECK
# constraints are not a second opinion on those rules; they are the same rules
# where they *can* be expressed, so a row written by a SQL client, a migration,
# or a future contributor who never imports the Pydantic model is refused the
# same way. ``source_texts`` sets the precedent: closed vocabularies and a
# derived canonical column that exists so a constraint can see what a nullable
# one could not.
#
# What is deliberately NOT in the schema, and why:
#
# * **Append-only-ness of the log.** No CHECK can see that a row was not
#   rewritten; only the writer and its tests can establish that.
# * **"at least one resolving anchor".** A CHECK cannot read a join table, and
#   the alternative -- a denormalised count that could disagree with the join
#   table -- buys constraint coverage at the price of a second source of truth.
#   So ``anchor_key`` below is the trade ``source_texts.locator_key`` already
#   makes: a canonical, re-derivable rendering used *for* the constraint, with
#   the join table remaining authoritative.
# * **The state machine.** ADR-0004 Contract 2's transitions describe a record
#   moving between states over time, which is a relation between two versions of
#   a row rather than a property of one.


class SourceAnchorRow(Base):
    """One :class:`~labcairn.sources.source.SourceAnchor`, persisted.

    This is the *address* half of a citation. ``EvidenceAnchorRow`` below is the
    *reference* half -- which anchors one record cites, in what order -- and the
    two are easy to confuse, so: this table is what an anchor **is**, that one is
    who **points at** it. C1 needs this one, because a record carries
    ``anchor_ids`` as bare strings and cannot reach a locator without it.

    **The locator is one column, not eight.** ``source_texts`` stores the
    rendered ``locator_key`` *and* the typed locator columns, and nothing in
    that schema requires the two to agree. Storing both here would have been
    consistent with that precedent and wrong: :meth:`load_anchor` would have to
    pick which to rebuild the anchor from, and picking wrong does not raise --
    it yields a *different, valid* address, which C1 then resolves successfully
    against the wrong page. That is ADR-0004 A1's prohibition (no nearest-page
    fallback) arriving by a route nobody was watching.

    So ``locator_key`` is the whole locator, and the union discriminator is its
    leading component rather than a column of its own::

        k=3:pdf|p=1:4
        k=3:csv|r=2:12|c=4:mean

    ``split_locator_key`` hands the ``k`` back like any other field, so nothing
    is left that could fall out of step. ``kind`` is still a column because it is
    not a locator fact: it records what the anchor is *for* (quotation, numeric,
    structural, absence_scan) and never appears in the key.
    """

    __tablename__ = "source_anchors"

    #: Caller-minted, not a row number: a record may cite an anchor made in an
    #: earlier run, so identity cannot depend on insertion order.
    anchor_id: Mapped[str] = mapped_column(String(200), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    locator_key: Mapped[str] = mapped_column(String(2000), nullable=False)
    #: The source's hash **as it was when this anchor was made**. C1 compares
    #: it against the current hash; nothing ever refreshes it (ADR-0004 I4),
    #: which is why it is stored rather than joined through ``sources``.
    bound_source_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    excerpt_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        # Closed vocabulary, same standard as ``events.type`` and
        # ``source_texts``: an unrecognised value must be refused rather than
        # coerced, because a coerced kind reconstructs an anchor nobody made.
        CheckConstraint(
            "kind IN ('quotation', 'numeric', 'structural', 'absence_scan')",
            name="source_anchors_kind_vocabulary",
        ),
        # The locator's kind is the key's leading `k=` component, generated by
        # the length prefix's own rule rather than written out. See
        # _locator_kind_glob_check for why a `?` wildcard cannot be used here.
        CheckConstraint(
            _locator_kind_glob_check(),
            name="source_anchors_locator_key_vocabulary",
        ),
        CheckConstraint(
            "length(bound_source_sha256) = 64 AND bound_source_sha256 NOT GLOB '*[^0-9a-f]*'",
            name="source_anchors_bound_sha256_shape",
        ),
        CheckConstraint(
            "excerpt_sha256 IS NULL OR (length(excerpt_sha256) = 64 "
            "AND excerpt_sha256 NOT GLOB '*[^0-9a-f]*')",
            name="source_anchors_excerpt_sha256_shape",
        ),
        # '' as a locator_key is a storable address that resolves to nothing --
        # the defect 0005 found in source_texts.
        CheckConstraint(
            "length(locator_key) > 0 AND length(anchor_id) > 0 AND length(source_id) > 0",
            name="source_anchors_ids_present",
        ),
        # C1 resolves by id on every check, so this is the table's only hot path.
        Index("ix_source_anchors_source", "source_id"),
    )


class IdentifierRow(Base):
    """A scholarly identifier a task holds, with its provenance and its state.

    The registry LC-P1-09's acceptance review named as missing: a record could
    cite an anchor but had nowhere to put the DOI it was citing. This table is
    the shelf. Three closed vocabularies live in
    :mod:`labcairn.evidence.identifiers`, which is also where the model-level
    halves of these CHECK constraints are validated; here they are repeated for
    the same reason the evidence tables repeat theirs -- the store is a
    *boundary*, and a row written by a SQL client skips the Pydantic model
    entirely.

    The three state rules below are one idea in three rows: a resolution state
    carries the evidence of what it names. ``unresolved`` carries nothing,
    because nothing has happened; ``not_attempted`` carries the reason and
    nothing else, because a refusal with no reason is the one thing worse than
    no refusal; ``resolved`` carries who answered, what they found and when.
    """

    __tablename__ = "identifier_records"

    identifier_id: Mapped[str] = mapped_column(String(200), primary_key=True)
    task_id: Mapped[str] = mapped_column(String(200), nullable=False)
    scheme: Mapped[str] = mapped_column(String(32), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    supplied_by: Mapped[str] = mapped_column(String(32), nullable=False)
    supplied_by_id: Mapped[str] = mapped_column(String(200), nullable=False)
    resolution_state: Mapped[str] = mapped_column(String(32), nullable=False)
    resolution_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_by: Mapped[str | None] = mapped_column(String(200), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        # One identifier, one row per task: a second row for the same triple
        # would make "is it resolved" answerable two ways.
        UniqueConstraint("task_id", "scheme", "value", name="uq_identifier_task_scheme_value"),
        CheckConstraint(
            f"scheme IN {sql_string_list(v.value for v in IdentifierScheme)}",
            name="identifier_scheme_vocabulary",
        ),
        CheckConstraint(
            f"supplied_by IN {sql_string_list(v.value for v in IdentifierProvenance)}",
            name="identifier_provenance_vocabulary",
        ),
        CheckConstraint(
            f"resolution_state IN {sql_string_list(v.value for v in ResolutionState)}",
            name="identifier_resolution_vocabulary",
        ),
        CheckConstraint(
            "length(identifier_id) > 0 AND length(task_id) > 0"
            " AND length(value) > 0 AND length(supplied_by_id) > 0",
            name="identifier_fields_present",
        ),
        CheckConstraint(
            "resolution_state != 'unresolved' OR (resolution_detail IS NULL"
            " AND resolved_by IS NULL AND resolved_at IS NULL)",
            name="identifier_unresolved_carries_nothing",
        ),
        CheckConstraint(
            "resolution_state != 'not_attempted' OR (resolution_detail IS NOT NULL"
            " AND resolved_by IS NULL AND resolved_at IS NULL)",
            name="identifier_not_attempted_says_why",
        ),
        CheckConstraint(
            "resolution_state != 'resolved' OR (resolution_detail IS NOT NULL"
            " AND resolved_by IS NOT NULL AND resolved_at IS NOT NULL)",
            name="identifier_resolved_says_who",
        ),
        Index("ix_identifier_records_task", "task_id"),
    )


class EvidenceIdentifierRow(Base):
    """One identifier cited by one evidence record.

    A join table rather than a column, for the same reason ``evidence_anchors``
    is one: ``identifier_ids`` is an ordered tuple, the first identifier is the
    primary one, and ``position`` is that order, dense from 0. And like
    ``evidence_anchors``, no foreign key -- an identifier id naming nothing is
    a finding for the ledger's checks to report, not a constraint error to
    replace them.
    """

    __tablename__ = "evidence_identifiers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evidence_id: Mapped[str] = mapped_column(String(200), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    identifier_id: Mapped[str] = mapped_column(String(200), nullable=False)

    __table_args__ = (
        UniqueConstraint("evidence_id", "position", name="uq_evidence_identifiers_position"),
        UniqueConstraint("evidence_id", "identifier_id", name="uq_evidence_identifiers_identifier"),
        CheckConstraint("position >= 0", name="evidence_identifiers_position_non_negative"),
        CheckConstraint(
            "length(identifier_id) > 0 AND length(evidence_id) > 0",
            name="evidence_identifiers_ids_present",
        ),
        Index("ix_evidence_identifiers_identifier", "identifier_id"),
    )


class EvidenceAnchorRow(Base):
    """One anchor cited by one evidence record.

    A join table rather than a column, because ``anchor_ids`` is an ordered
    tuple and order carries meaning: the first anchor is the primary one, and a
    report that cites the wrong anchor first is citing something real in the
    wrong role. ``position`` is that order, dense from 0, so a gap means a bug
    rather than a choice.
    """

    __tablename__ = "evidence_anchors"

    #: Surrogate key, as ``source_problems`` uses. The natural key is the
    #: (evidence_id, position) pair below, carried as a UNIQUE constraint
    #: rather than as the primary key, so the two can differ in one place only.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evidence_id: Mapped[str] = mapped_column(String(200), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    anchor_id: Mapped[str] = mapped_column(String(200), nullable=False)

    __table_args__ = (
        # No foreign key to ``source_anchors``, even though revision 0007 now
        # creates it. Deliberate, and the reason is A12 rather than sequencing:
        # an anchor id naming nothing is precisely a fabricated source, and C1
        # is what must catch it. A foreign key would make the row unstorable
        # instead, turning a checkable failure into a constraint error the
        # caller cannot read -- and it would refuse the *write* rather than
        # report the *finding*, which are different acts.
        UniqueConstraint("evidence_id", "position", name="uq_evidence_anchors_position"),
        # Duplicates are not meaningful, and ADR-0004's validator rejects them
        # on the record. This makes the same refusal true of the rows.
        UniqueConstraint("evidence_id", "anchor_id", name="uq_evidence_anchors_anchor"),
        CheckConstraint("position >= 0", name="evidence_anchors_position_non_negative"),
        CheckConstraint(
            "length(anchor_id) > 0 AND length(evidence_id) > 0", name="evidence_anchors_ids_present"
        ),
        Index("ix_evidence_anchors_anchor", "anchor_id"),
    )


class EvidenceRecordRow(Base):
    """A claim, a number or a result, with the provenance it will be judged on.

    ADR-0004 Contract 1. The columns mirror
    :class:`~labcairn.evidence.record.EvidenceRecord` field for field, and the
    CHECK constraints are the SQL-expressible half of its validators.
    """

    __tablename__ = "evidence_records"

    evidence_id: Mapped[str] = mapped_column(String(200), primary_key=True)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False)
    task_id: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)

    #: ``None`` for a numeric record, and required to say so. In Pydantic the
    #: key must be *present* even when its value is ``None``; in a row every
    #: column is present by construction, so a nullable column is the faithful
    #: shape of that rule.
    text: Mapped[str | None] = mapped_column(Text, nullable=True)
    value: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str | None] = mapped_column(String(200), nullable=True)
    #: Never defaulted to 0.0 anywhere. An undeclared tolerance is not an
    #: exact-match requirement, and C3 returns ``indeterminate`` without one.
    tolerance: Mapped[float | None] = mapped_column(Float, nullable=True)

    #: Canonical rendering of this record's ``evidence_anchors``, so the "a
    #: located record cites something" rule is expressible in a CHECK. See the
    #: module comment on why this is a rendering rather than a count.
    anchor_key: Mapped[str] = mapped_column(Text, nullable=False)
    extracted_span: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_span_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    #: Hash of the source as read at extraction. Compared against the index,
    #: never refreshed: ADR-0004 I4 invalidates on drift rather than silently
    #: re-reading.
    source_content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False)
    created_by: Mapped[str] = mapped_column(String(32), nullable=False)
    created_by_id: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    #: Set when a newer record replaces this one. The old row is kept, not
    #: deleted, so the history of a claim stays auditable.
    superseded_by: Mapped[str | None] = mapped_column(String(200), nullable=True)

    __table_args__ = (
        UniqueConstraint("task_id", "extracted_span_sha256", name="uq_evidence_task_span"),
        Index("ix_evidence_records_status", "status"),
        Index("ix_evidence_records_task", "task_id"),
        CheckConstraint(
            f"kind IN {sql_string_list(k.value for k in EvidenceKind)}",
            name="evidence_records_kind_vocabulary",
        ),
        CheckConstraint(
            f"status IN {sql_string_list(s.value for s in VerificationStatus)}",
            name="evidence_records_status_vocabulary",
        ),
        CheckConstraint(
            f"created_by IN {sql_string_list(c.value for c in EvidenceCreator)}",
            name="evidence_records_creator_vocabulary",
        ),
        # ADR-0004 Contract 1's kind discipline. A sentence attached to a number
        # is a second claim no check will ever look at, so the two are mutually
        # exclusive rather than merely discouraged.
        CheckConstraint(
            "(kind <> 'numeric' OR (text IS NULL AND value IS NOT NULL AND unit IS NOT NULL)) "
            "AND (kind = 'numeric' OR (text IS NOT NULL AND value IS NULL "
            "AND unit IS NULL AND tolerance IS NULL))",
            name="evidence_records_kind_fields",
        ),
        # Quoted text without its hash cannot be checked for drift; a hash
        # without the text cannot be shown to anyone.
        CheckConstraint(
            "(extracted_span IS NULL) = (extracted_span_sha256 IS NULL)",
            name="evidence_records_span_all_or_nothing",
        ),
        # Everything past ``planned`` claims to have been located, so it must
        # carry what a location is made against: the quoted span and its hash,
        # the source hash it was read from, and at least one anchor. This is the
        # checkable half of ADR-0004 Contract 2 -- whether the anchor *resolves*
        # is C1's call, and deliberately not this constraint's.
        CheckConstraint(
            "status = 'planned' OR (extracted_span IS NOT NULL "
            "AND extracted_span_sha256 IS NOT NULL AND source_content_hash IS NOT NULL "
            "AND anchor_key <> '[]')",
            name="evidence_records_located_past_planned",
        ),
        CheckConstraint(
            "length(evidence_id) > 0 AND length(task_id) > 0 AND length(created_by_id) > 0",
            name="evidence_records_ids_present",
        ),
        CheckConstraint(
            "(extracted_span_sha256 IS NULL OR (length(extracted_span_sha256) = 64 "
            "AND extracted_span_sha256 NOT GLOB '*[^0-9a-f]*')) "
            "AND (source_content_hash IS NULL OR (length(source_content_hash) = 64 "
            "AND source_content_hash NOT GLOB '*[^0-9a-f]*'))",
            name="evidence_records_hash_shape",
        ),
        # A tolerance is a declared comparison width, so a negative one would be
        # a comparison no number could satisfy.
        CheckConstraint("tolerance IS NULL OR tolerance >= 0", name="evidence_records_tolerance"),
    )


class VerificationRecordRow(Base):
    """One entry in a record's append-only verification log.

    The log is a relation, not a column: it grows, it is ordered, and a report
    reads it as a sequence of dated verdicts with named checkers. ``seq`` is
    that order, dense from 1, because a gap in an audit trail is a defect.
    """

    __tablename__ = "verification_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evidence_id: Mapped[str] = mapped_column(String(200), nullable=False)
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False)
    #: Named ``check_kind``, not ``check``: ``check`` is a SQL keyword, so a
    #: CHECK constraint body referring to it -- ``check IN ('c1', ...)`` -- is a
    #: syntax error, since a body cannot quote its own column. The DDL quotes
    #: the column definition happily; it is the three constraints below that
    #: cannot. Renaming costs one word in the storage mapping and saves every
    #: future hand-written query from the same trap.
    check_kind: Mapped[str] = mapped_column(String(8), nullable=False)
    checker_id: Mapped[str] = mapped_column(String(200), nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)
    checked_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    normalization_profile: Mapped[str | None] = mapped_column(String(64), nullable=True)

    __table_args__ = (
        UniqueConstraint("evidence_id", "seq", name="uq_verification_records_seq"),
        CheckConstraint(
            f"check_kind IN {sql_string_list(c.value for c in CheckKind)}",
            name="verification_records_check_vocabulary",
        ),
        CheckConstraint(
            f"outcome IN {sql_string_list(o.value for o in CheckOutcome)}",
            name="verification_records_outcome_vocabulary",
        ),
        # ADR-0004 I2. There is no seventh state that could hold a C4 pass, so
        # the combination is unrepresentable rather than discouraged.
        CheckConstraint(
            "check_kind <> 'c4' OR outcome = 'not_checked'",
            name="verification_records_c4_never_passes",
        ),
        # "How lenient was this comparison" is a question a reader of the log
        # must be able to answer. An absent profile on C2 answers it as
        # "unknown", which is not "exact"; a profile on a check that compares
        # no text is a claim about a comparison that did not happen.
        CheckConstraint(
            "(check_kind = 'c2') = (normalization_profile IS NOT NULL)",
            name="verification_records_profile_belongs_to_c2",
        ),
        CheckConstraint(
            f"normalization_profile IS NULL OR normalization_profile IN "
            f"{sql_string_list(p.value for p in NormalizationProfile)}",
            name="verification_records_profile_vocabulary",
        ),
        CheckConstraint("seq >= 1", name="verification_records_seq_positive"),
        CheckConstraint(
            "length(evidence_id) > 0 AND length(checker_id) > 0 AND length(detail) > 0",
            name="verification_records_ids_present",
        ),
        Index("ix_verification_records_evidence", "evidence_id"),
    )


# --------------------------------------------------------------------------- #
# LC-P2-08: the paper project and the version graph
# --------------------------------------------------------------------------- #


class PaperProjectRow(Base):
    """One manuscript — the body of material a version graph hangs from.

    **A project is not a Task.** Phase 1's ``tasks`` table owns *work*; a
    paper project owns *material*, and the material outlives the work that
    read it. The same reason ``sources`` has no ``task_id``: a material
    belongs to a workspace, not to a Task, and it must outlive the Tasks
    that cite it.

    **``subject_pseudonym`` is not the author's name.** ADR-0015 D5 keeps a
    person's name apart from the material and the analysis; this table
    holds the pseudonym and points at the name held elsewhere. A row with
    a name in it would defeat that separation, and the separation is what
    makes the material shareable with an annotator who is not the author.

    **``consent_ref`` is a reference and not a permission.** It names the
    grant that LC-P2-06 will resolve; it grants nothing by being present.
    A project with no grant is **readable as a project and unreadable as
    material**, and those are two different states rather than one state
    with a missing field.
    """

    __tablename__ = "paper_projects"

    #: Caller-minted, not a row number: a project may be cited from an
    #: earlier run, so identity cannot depend on insertion order.
    project_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    #: The workspace the material lives in, as a key into ``workspaces``.
    #: A project's material is in a workspace, and the workspace is what
    #: the permission boundary is checked against. The foreign key is
    #: ``ON DELETE RESTRICT``: a workspace that holds a project cannot be
    #: deleted until the project is gone (D4 — a project does not move
    #: between workspaces, and deletion is a policy question, not a
    #: cascade).
    workspace_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("workspaces.workspace_id", ondelete="RESTRICT"),
        nullable=False,
    )
    #: A pseudonym for the subject. **Never** the author's name — see the
    #: class docstring.
    subject_pseudonym: Mapped[str] = mapped_column(String(200), nullable=False)
    #: The reference LC-P2-06 resolves to a grant. ``None`` means no grant
    #: has been recorded, and the material is not readable.
    consent_ref: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "length(project_id) > 0 AND length(workspace_id) > 0 AND length(subject_pseudonym) > 0",
            name="paper_projects_ids_present",
        ),
        CheckConstraint(
            "consent_ref IS NULL OR length(consent_ref) > 0",
            name="paper_projects_consent_ref_non_empty",
        ),
    )


class PaperVersionRow(Base):
    """One version of a manuscript — a node in the version graph.

    **There is no ``parent_id`` column, and that is the point.** The
    teacher's process contains **parallel branches**: a student sent two
    different revised drafts and the advisor replied to both. A column that
    holds one parent cannot hold two, so the parent lives in
    :class:`VersionEdgeRow` and the graph can branch.

    **``version_label_raw`` is kept verbatim and is not evidence.** It is
    whatever the author's file name said — ``最终版2.docx``, ``投稿版.docx``
    — and the design says plainly that such a name is not a statement about
    which is newer. It is kept because a person reading the archive needs to
    see what the file was called, not because it decides anything.

    **``status`` is ``unresolved`` until the version's place in the sequence
    is established.** An unresolved version is **listed**: it exists, it is
    material in the project, and hiding it because its parent is unknown
    would make the archive look complete when it is not.
    """

    __tablename__ = "paper_versions"

    version_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    project_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: The ingested file this version came from. A version with no file is
    #: not a version; the bytes are what the version *is*.
    source_id: Mapped[str] = mapped_column(
        Text, ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False
    )
    #: **The bytes as they were when the version was recorded.**
    #:
    #: The row above names the *file*, and the file's bytes move: re-ingesting
    #: it after an edit changes what the ledger holds under that id. A version
    #: that took its identity from the file would move with it — and two files
    #: with the same bytes are one version, which a moving identity cannot
    #: hold. So the hash is recorded here, once, when the version is written,
    #: and the version is that set of bytes for ever.
    #:
    #: Nullable because a column added by a later revision cannot be NOT NULL
    #: without a default that would be a lie (see revision 0012), and because
    #: the reader refuses a row that carries no hash rather than reading it as
    #: a version of unknown bytes.
    source_content_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    #: The label the author's file name gave, kept verbatim. **Not
    #: evidence of order** — see the class docstring.
    version_label_raw: Mapped[str] = mapped_column(String(2000), nullable=False)
    #: The stage the system inferred, and ``unknown`` when it inferred
    #: nothing. A closed vocabulary, because a stage that could hold any
    #: string is a stage that carries no information.
    stage_candidate: Mapped[str] = mapped_column(String(32), nullable=False)
    #: ``resolved`` or ``unresolved``.
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_paper_versions_project", "project_id"),
        CheckConstraint(
            "length(version_id) > 0 AND length(project_id) > 0 AND length(source_id) > 0",
            name="paper_versions_ids_present",
        ),
        CheckConstraint(
            "stage_candidate IN ('draft', 'advisor_reviewed', 'submitted', "
            "'camera_ready', 'unknown')",
            name="paper_versions_stage_vocabulary",
        ),
        CheckConstraint(
            "status IN ('resolved', 'unresolved')",
            name="paper_versions_status_vocabulary",
        ),
    )


class VersionEdgeRow(Base):
    """A directed relationship between two versions: parent to child.

    **Three separate facts, and conflating any two of them is the
    failure this table exists to make impossible.**

    ================ ==================================================
    ``source``        **how** the relationship was established —
                      ``evidence``, ``human`` or ``model``.
    ``confidence``    how strong the evidence is — **a number**, and not
                      a decision.
    ``accepted_by``   **who** accepted it — ``None`` until a person does.
    ================ ==================================================

    **A similarity score may never silently decide an order.** So an
    ``evidence`` edge with a confidence of 0.99 is still **unaccepted**, and
    the version graph reports it as a proposal. A ``human`` edge records
    who accepted it, and that is what makes it settled.

    **The constraint is the way round that is easy to get backwards.** An
    edge that *claims* an acceptance must name **who** accepted it — that is
    a human decision with nobody behind it, and it is refused. An edge with
    no acceptor is not refused: it is simply unaccepted, and that is the
    state a proposal is in.

    **A correction is a new version of the edge, not an overwrite.** The
    project's rule is that a human revision produces a new version rather
    than silently replacing what was there, and ``edge_version`` and
    ``superseded_by`` carry that: the previous edge stays readable.
    """

    __tablename__ = "version_edges"

    edge_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    project_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
        nullable=False,
    )
    parent_version_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_versions.version_id", ondelete="CASCADE"),
        nullable=False,
    )
    child_version_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_versions.version_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: **How** the relationship was established. ``evidence`` is a
    #: proposal; ``human`` is a decision; ``model`` is a proposal the system
    #: made and no person has accepted.
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    #: How strong the evidence is. **A number, not a decision.**
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    #: What supports the edge, as text. A reader must be able to see why.
    #:
    #: **A list of strings, not of objects.** The contract carries
    #: ``evidence_spans: tuple[str, ...]``, and the column is JSON, so the
    #: annotation is the only thing that says what a row holds. It said
    #: ``list[dict[str, Any]]`` before the version graph had a writer, and
    #: that was a description of nothing: the contract's spans are text, and
    #: a reader of this table would have been told to expect records.
    evidence_spans: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    #: **Who** accepted it. ``None`` while the edge is a proposal.
    accepted_by: Mapped[str | None] = mapped_column(String(200), nullable=True)
    accepted_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    #: The edge's own revision number, for corrections.
    edge_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    #: The edge this one corrects, when it is a correction.
    superseded_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_version_edges_child", "child_version_id"),
        Index("ix_version_edges_project", "project_id"),
        CheckConstraint(
            "length(edge_id) > 0 AND length(project_id) > 0 "
            "AND length(parent_version_id) > 0 AND length(child_version_id) > 0",
            name="version_edges_ids_present",
        ),
        # A version cannot be its own parent. That is not a self-loop to be
        # tolerated; it is a contradiction, and the schema says so rather
        # than letting the application layer decide.
        CheckConstraint(
            "parent_version_id <> child_version_id",
            name="version_edges_not_self_parent",
        ),
        CheckConstraint(
            "source IN ('evidence', 'human', 'model')",
            name="version_edges_source_vocabulary",
        ),
        CheckConstraint(
            "confidence >= 0.0 AND confidence <= 1.0",
            name="version_edges_confidence_in_range",
        ),
        CheckConstraint(
            "edge_version >= 1",
            name="version_edges_version_positive",
        ),
        # **An edge that claims an acceptance names who accepted it.** An
        # ``accepted_by`` with no acceptor is a human decision with nobody
        # behind it, and a proposal wearing a person's name is the same
        # forgery by another route. The absence of an acceptor is NOT an
        # error -- that is what a proposal looks like -- and the two are
        # told apart by this constraint rather than by the application
        # layer's discretion.
        CheckConstraint(
            "(accepted_by IS NULL AND accepted_at IS NULL) OR "
            "(accepted_by IS NOT NULL AND length(accepted_by) > 0 "
            "AND accepted_at IS NOT NULL)",
            name="version_edges_acceptance_names_an_acceptor",
        ),
    )


class VersionEdgeRejectionRow(Base):
    """The record of a refusal: a person looked at a proposed edge and said no.

    **A refusal is not the absence of a row.** The other two outcomes leave
    their own mark on the graph — an acceptance is the edge with an acceptor,
    a correction is a second edge with the proposal pointing at it — and a
    rejection leaves nothing, because there is no relationship to record. A
    proposal that was looked at and turned down would otherwise be
    indistinguishable from a proposal nobody has looked at, and the archive
    would propose it again having learned nothing from the refusal.

    **So the refusal is a row of its own**, and it says who decided, when,
    why, and about which proposal. The proposal it names stays in the graph:
    the refusal is a fact about the review, not a deletion of the thing that
    was reviewed.

    **The edge is not deleted with the refusal.** The foreign key cascades
    only if the *edge* is deleted, and nothing deletes edges — a correction
    writes a second one — so the record of a refusal outlives the review it
    is about rather than vanishing with it.
    """

    __tablename__ = "version_edge_rejections"

    #: Caller-minted, not a row number: a refusal is cited from a later run.
    rejection_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    #: The proposal that was refused. It stays in the graph.
    edge_id: Mapped[str] = mapped_column(
        Text, ForeignKey("version_edges.edge_id", ondelete="CASCADE"), nullable=False
    )
    project_id: Mapped[str] = mapped_column(
        Text, ForeignKey("paper_projects.project_id", ondelete="CASCADE"), nullable=False
    )
    #: Who decided. A refusal with nobody behind it is not a refusal anybody
    #: made.
    decided_by: Mapped[str] = mapped_column(String(200), nullable=False)
    #: When they decided.
    decided_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    #: Why, in their words. Empty is allowed; the refusal is what matters.
    reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_version_edge_rejections_edge", "edge_id"),
        CheckConstraint(
            "length(rejection_id) > 0 AND length(edge_id) > 0 "
            "AND length(project_id) > 0 AND length(decided_by) > 0",
            name="version_edge_rejections_ids_present",
        ),
    )


# --------------------------------------------------------------------------- #
# ADR-0014: the revision events a manuscript's file records
# --------------------------------------------------------------------------- #


class RevisionEventRow(Base):
    """One tracked change, as the file records it.

    **This is the third of ADR-0014's four tables, and the first one that
    has ever had a writer.** ``PaperVersion`` and ``VersionEdge`` are the
    version graph; ``DocumentSpan`` and ``RevisionEvent`` are the document
    model, and neither was ever written. The reader has produced the object
    for two years -- :class:`labcairn.material.ooxml.RevisionEvent` carries
    its kind, text, author, date, element id, locator, paragraph, baseline
    range, nesting flag and text hash -- and **nothing in ``src/`` stored
    it**, so a marked-up manuscript was a file the archive could cite but
    could not describe.

    **Why it is a table of its own and not a column on the version.** A
    marked-up manuscript holds hundreds of changes, each with its own
    address, its own text and its own author; a version holds one file.
    And ADR-0014 D8's rule is the reason the chain's tables do not grow
    these columns: *"a table where 'revision 3' means two things is a table
    nobody can read."*

    **The address is the event.** ADR-0014 D5 chose an XML path plus a
    content hash over every alternative, and D4a made the **view** part of
    the address: a ``w:del`` element's text is in the *rejected* view, so
    the same element in the two views is two addresses that resolve to two
    different texts. The columns below are that address, flattened: the
    part, the element path, the view and the character range within the
    element's text.

    **The hash is what makes drift detectable.** ``text_sha256`` is the
    hash of the anchored text at the moment it was recorded; if the text at
    that address no longer hashes to it, the anchor is **stale** and is
    reported as stale rather than silently re-pointed. This is ADR-0009's
    mechanism applied one level down.

    **A missing author is unknown, and its absence is named.** Word permits
    a ``w:ins`` with no ``w:author`` and no ``w:date``. ADR-0014 D3 says
    such a thing is ``UNKNOWN`` and never a guess, so the author and the
    date are nullable **and each absence carries the reason it is an
    absence** -- the constraint below makes that pairing structural rather
    than a convention the writer is trusted to keep.

    **And a row that was not read carries no address and no words.** The
    ``grade`` column is ADR-0014 D2's three levels, and the rule about
    them is the same one ``feedback_events`` holds: an ``inferred`` row
    read no file, so it quotes nobody and points at nothing. The address
    follows the grade, and the constraint says so.
    """

    __tablename__ = "revision_events"

    #: Caller-minted, and **derived** rather than sequential: the id is a
    #: function of the version and the element's path, so recording the
    #: same file twice finds the rows that are already there.
    revision_event_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    #: The manuscript version whose document this event was read from.
    #: **The version carries the file and the bytes** -- ``source_id`` and
    #: ``source_content_sha256`` -- so the event does not repeat them.
    version_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_versions.version_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: ``ins``, ``del``, ``moveFrom`` or ``moveTo`` -- the four kinds the
    #: reader reports. A closed vocabulary, because a kind nobody can name
    #: says nothing about what happened.
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    #: The inserted or the deleted text. **Empty is a real value**: Word
    #: records an empty tracked insertion, and one is in the corpus this
    #: table was written for. A row that read nothing carries the empty
    #: string, and the constraint says so.
    text: Mapped[str] = mapped_column(Text, nullable=False)
    #: The hash of that text at the moment it was recorded (ADR-0014 D5).
    text_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    #: The package part the element is in -- ``word/document.xml`` today,
    #: and the column is there because ADR-0014 D5 names it: a revision can
    #: live in ``word/footnotes.xml`` too.
    part: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The path of the ``w:ins`` / ``w:del`` element inside that part.
    element_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: ``accepted`` or ``rejected`` (ADR-0014 D4a). **The view is part of
    #: the address**, so it is a field and not a convention.
    view: Mapped[str | None] = mapped_column(String(32), nullable=True)
    #: The range inside the addressed element's text, in the named view.
    #: Both or neither: a one-ended range cannot be located.
    char_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    #: The paragraph the event sits in, by index into the body's paragraphs.
    paragraph: Mapped[int | None] = mapped_column(Integer, nullable=True)
    #: The range in the paragraph's **rejected** (baseline) text -- the same
    #: coordinate system the comment anchor uses, and the one that makes a
    #: deletion addressable at all.
    baseline_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    baseline_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    #: The revision's author, or ``None`` when the file records none. **An
    #: empty author is not a missing one**: the reader tells them apart,
    #: and the constraint below preserves the difference.
    author: Mapped[str | None] = mapped_column(String(200), nullable=True)
    #: Why the author is unknown. Present exactly when the author is not.
    author_unknown_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The revision's timestamp, or ``None`` when the file records none.
    occurred_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    #: Why the timestamp is unknown. Present exactly when it is not.
    date_unknown_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: Word's ``w:id`` for the element. It pairs a move's source with its
    #: destination.
    element_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    #: Whether this revision is nested inside another one. Word permits it
    #: and a reader that flattens it cannot tell "inserted then deleted"
    #: from "inserted" -- so the flattening is **detectable** here.
    nested: Mapped[bool] = mapped_column(Boolean, nullable=False)
    #: The extraction version the reader was running when the event was
    #: recorded (ADR-0014 D5). **Derived from the reader's own source**, so
    #: changing the parser changes the version without anybody remembering
    #: to bump a constant.
    parser_version: Mapped[str] = mapped_column(String(64), nullable=False)
    #: ``observed``, ``inferred`` or ``human_verified`` (ADR-0014 D2).
    grade: Mapped[str] = mapped_column(String(32), nullable=False)
    #: When the event was recorded.
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_revision_events_version", "version_id"),
        CheckConstraint(
            "length(revision_event_id) > 0 AND length(version_id) > 0 "
            "AND length(text_sha256) = 64 AND length(parser_version) > 0",
            name="revision_events_ids_present",
        ),
        CheckConstraint(
            "kind IN ('ins', 'del', 'moveFrom', 'moveTo')",
            name="revision_events_kind_vocabulary",
        ),
        CheckConstraint(
            "grade IN ('observed', 'inferred', 'human_verified')",
            name="revision_events_grade_vocabulary",
        ),
        CheckConstraint(
            "view IS NULL OR view IN ('accepted', 'rejected')",
            name="revision_events_view_vocabulary",
        ),
        # **The address belongs to a read.** A row nobody read points at
        # nothing and quotes nobody; a row that was read carries the
        # address it read. This is the rule ``feedback_events`` holds for
        # the comment's locator, and it is stated here for the same
        # reason: a row carrying an address nobody read *is* the file
        # being claimed to have said something.
        CheckConstraint(
            "(grade = 'inferred' AND part IS NULL AND element_path IS NULL "
            "AND view IS NULL) OR "
            "(grade <> 'inferred' AND part IS NOT NULL AND length(part) > 0 "
            "AND element_path IS NOT NULL AND length(element_path) > 0 "
            "AND view IS NOT NULL)",
            name="revision_events_the_address_belongs_to_a_read",
        ),
        # **And an inferred row carries no words.** It read none, so it
        # quotes none.
        CheckConstraint(
            "grade <> 'inferred' OR text = ''",
            name="revision_events_an_inferred_row_carries_no_words",
        ),
        # **A range is a range.** Both ends or neither -- a one-ended span
        # cannot be located -- and the end does not precede the start.
        CheckConstraint(
            "(char_start IS NULL AND char_end IS NULL) OR "
            "(char_start IS NOT NULL AND char_end IS NOT NULL "
            "AND char_end >= char_start)",
            name="revision_events_the_range_is_paired",
        ),
        # **The same rule for the baseline range**, which is what makes a
        # deletion addressable in the paragraph's rejected text.
        CheckConstraint(
            "(baseline_start IS NULL AND baseline_end IS NULL) OR "
            "(baseline_start IS NOT NULL AND baseline_end IS NOT NULL "
            "AND baseline_start >= 0 AND baseline_end >= baseline_start)",
            name="revision_events_the_baseline_is_a_range",
        ),
        # **A missing author is unknown, and its absence is named.** The
        # reason and the absence travel together, so "unknown" is a fact
        # on the record rather than a hole a reader has to notice.
        CheckConstraint(
            "(author IS NULL AND author_unknown_reason IS NOT NULL "
            "AND length(trim(author_unknown_reason)) > 0) OR "
            "(author IS NOT NULL AND author_unknown_reason IS NULL)",
            name="revision_events_an_author_is_named_or_its_absence_is",
        ),
        # **And the same for the timestamp.**
        CheckConstraint(
            "(occurred_at IS NULL AND date_unknown_reason IS NOT NULL "
            "AND length(trim(date_unknown_reason)) > 0) OR "
            "(occurred_at IS NOT NULL AND date_unknown_reason IS NULL)",
            name="revision_events_a_date_is_named_or_its_absence_is",
        ),
        # **A paragraph is a place.** The index is never negative.
        CheckConstraint(
            "paragraph IS NULL OR paragraph >= 0",
            name="revision_events_the_paragraph_is_a_place",
        ),
    )


# --------------------------------------------------------------------------- #
# LC-P2-06: the access grant table
# --------------------------------------------------------------------------- #


class AccessGrantRow(Base):
    """One permission, granted to somebody, for one purpose and one place.

    **This table holds only grants.** There is no row shape that means
    "denied", and there is no ``permitted`` column — because ADR-0015 D2 says
    the permission is *denied in the model*: *"There is no row, so there is
    nothing to check, so the path cannot proceed."* A column that could
    hold ``False`` could also be flipped to ``True`` by an update nobody
    audited, and the whole design is that **the answer is a fact on the
    record rather than a flag somebody flipped**.

    **The four permissions are four grant kinds**, each independently
    absent, independently withdrawn, independently expiring. They are not
    one row with four flags, because that is the shape that lets one
    withdrawal quietly leave the other three standing.

    **A grant names one purpose and one destination**, and both are
    narrower than "the material may be used". ADR-0015 D3's rule is that
    *"a grant naming provider A does not authorise provider B"*, so the
    destination is a field rather than an assumption.

    **No name, no email, no author.** ADR-0015 D5 keeps a person's identity
    apart from the material, and this table carries only the pseudonymous
    subject reference.
    """

    __tablename__ = "access_grants"

    #: Caller-minted, not a row number: a grant is cited from an earlier run
    #: and from a decision record, so identity cannot depend on insertion
    #: order.
    grant_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    #: What the grant covers: a paper project's id, or a body of material.
    subject_ref: Mapped[str] = mapped_column(Text, nullable=False)
    #: What the grant **is**. One of the four.
    permission: Mapped[str] = mapped_column(String(32), nullable=False)
    #: What the grant is **for**. The narrow axis: the same permission can
    #: be granted for reading and refused for training.
    purpose: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Which material the grant covers.
    scope: Mapped[str] = mapped_column(String(2000), nullable=False)
    #: Where the material may go. **Required for ``external_transmit`` and
    #: forbidden for the other three** -- see the constraint below.
    destination: Mapped[str | None] = mapped_column(String(200), nullable=True)
    #: Who granted it. A grant without a granter is a permission nobody
    #: conferred.
    granted_by: Mapped[str] = mapped_column(String(200), nullable=False)
    granted_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    #: When it runs out. Optional: a grant with no expiry is a standing
    #: grant, and that is a thing a person may decide on purpose.
    expires_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    #: ``active``, ``withdrawn`` or ``expired``.
    state: Mapped[str] = mapped_column(String(32), nullable=False)
    withdrawn_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    withdrawn_by: Mapped[str | None] = mapped_column(String(200), nullable=True)
    withdrawal_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("ix_access_grants_subject", "subject_ref"),
        Index("ix_access_grants_permission", "permission"),
        CheckConstraint(
            "length(grant_id) > 0 AND length(subject_ref) > 0 AND length(scope) > 0 "
            "AND length(granted_by) > 0",
            name="access_grants_ids_present",
        ),
        # The four permissions, closed. A typo like ``transmit`` instead of
        # ``external_transmit`` must not sail through as a permission
        # nobody holds -- and it must not be *coerced* into one either.
        CheckConstraint(
            "permission IN ('store_read', 'parse_annotate', 'external_transmit', 'train_reuse')",
            name="access_grants_permission_vocabulary",
        ),
        # The five purposes, closed, on the same standard.
        CheckConstraint(
            "purpose IN ('read', 'annotate', 'retrieve', 'transmit', 'train')",
            name="access_grants_purpose_vocabulary",
        ),
        CheckConstraint(
            "state IN ('active', 'withdrawn', 'expired')",
            name="access_grants_state_vocabulary",
        ),
        # **A transmit grant names one destination, and the other three
        # name none.** A transmit grant with no destination is a grant to
        # send anywhere, which is the thing D3 exists to prevent. A read
        # grant *with* a destination is a grant that says where the
        # material goes, which nothing needs.
        CheckConstraint(
            "(permission = 'external_transmit' AND destination IS NOT NULL "
            "AND length(destination) > 0) OR "
            "(permission <> 'external_transmit' AND destination IS NULL)",
            name="access_grants_destination_belongs_to_transmit",
        ),
        # **A withdrawal names who and when.** A state of ``withdrawn`` with
        # no granter is a refusal nobody made, and a permission check that
        # cannot say *who* withdrew it cannot answer the question a person
        # will ask.
        CheckConstraint(
            "(state = 'withdrawn' AND withdrawn_by IS NOT NULL "
            "AND length(withdrawn_by) > 0 AND withdrawn_at IS NOT NULL) OR "
            "(state <> 'withdrawn' AND withdrawn_by IS NULL AND withdrawn_at IS NULL)",
            name="access_grants_withdrawal_names_who_and_when",
        ),
    )


class DerivedCopyRow(Base):
    """Something made **from** material, and the grant it came from.

    **The row exists so a withdrawal can reach its copies.** ADR-0015 D4:
    *"Withdrawing a grant must invalidate what depended on it: derived
    embeddings, index entries built from the material, queued training
    runs, cached model transcripts, and any guidance rule distilled from
    it."*

    **And the design asks the question precisely** — *does withdrawing
    consent invalidate historical embeddings, caches and queued training
    runs?* (design §7, quoted in ADR-0015 §7, read 2026-11-25) — so the
    answer has to be a fact and not a promise. **A copy records the grant
    it came from**, and a check asks whether that grant is still active.

    **What this cannot do, and says so.** It cannot find copies written
    before the mechanism existed, and it cannot undo a copy that has
    already been used. **It makes the next use impossible**, which is the
    part that is enforceable.
    """

    __tablename__ = "derived_copies"

    copy_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    #: The grant this copy was made under. **The provenance**, and the
    #: whole reason the row exists.
    grant_id: Mapped[str] = mapped_column(
        Text, ForeignKey("access_grants.grant_id", ondelete="CASCADE"), nullable=False
    )
    #: What kind of copy: an index entry, an embedding, a queued run, a
    #: cached transcript, a distilled rule.
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Where the copy lives, so a withdrawal can find it.
    location: Mapped[str] = mapped_column(String(2000), nullable=False)
    #: The material the copy was made from.
    subject_ref: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_derived_copies_grant", "grant_id"),
        CheckConstraint(
            "length(copy_id) > 0 AND length(grant_id) > 0 AND length(kind) > 0 "
            "AND length(location) > 0 AND length(subject_ref) > 0",
            name="derived_copies_ids_present",
        ),
        CheckConstraint(
            "kind IN ('index_entry', 'embedding', 'queued_run', 'cached_transcript', "
            "'distilled_rule')",
            name="derived_copies_kind_vocabulary",
        ),
    )


# --------------------------------------------------------------------------- #
# LC-P2-09: the feedback chain
# --------------------------------------------------------------------------- #


class FeedbackEventRow(Base):
    """A comment found in a manuscript, with **both** of its addresses.

    **A comment is an observation, not a claim.** It records that a person
    wrote these words at this place — which is a fact about the file's
    history, made by somebody, and not a statement about the manuscript
    that the evidence ledger could check.

    **Two addresses, because they answer two questions.** ``comment_locator``
    names the comment element in ``word/comments.xml`` — *what was written* —
    and the anchor names the place in the body — *where it was written
    about*. A row that kept only one would answer only one of them, and
    ADR-0017 D1 refuses a row that does.

    **And the anchor's offsets are into the baseline's text**, which is the
    manuscript as it read *before* the revisions. That is why the row
    carries the anchored text and its hash: the hash is what makes drift
    detectable, and a stale anchor is reported as stale rather than
    silently re-pointed.

    **A missing author or a missing date is unknown, never a guess.** The
    unknown is ``None`` plus a named reason — not an empty string and not
    the file's mtime. The reader already refuses to guess, and this row
    inherits that refusal rather than re-deciding it.

    **And a candidate is not a comment.** A row read out of the file is
    ``observed`` and carries the locator the reader read. A row nobody
    read is ``inferred`` and carries **no** locator and **no** words: a
    row carrying a locator nobody read *is* the advisor being claimed to
    have said something, and the constraint below refuses one.
    """

    __tablename__ = "feedback_events"

    #: Caller-minted, so a comment may be cited from an earlier run and
    #: identity cannot depend on insertion order.
    feedback_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    #: The manuscript the comment was written in.
    project_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: **The version the comment was written against.** A comment that names
    #: no manuscript state cannot be said to have been answered by any
    #: change, because there is no "before" to have been answered against
    #: — ADR-0017 D1 refuses a feedback row without a version.
    version_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_versions.version_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: The comment's own address: a ``DocxLocator`` into
    #: ``word/comments.xml``, as JSON. **``None`` only on an inferred row**,
    #: which read no comment of its own.
    comment_locator: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: Where in the body the comment sits, and which text the offsets are
    #: into. ``None`` when the reader could not place it — and then the
    #: reason is named, because a comment the reader could not place is a
    #: comment a person still wrote.
    anchor_paragraph: Mapped[int | None] = mapped_column(Integer, nullable=True)
    anchor_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    anchor_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    #: ``"resolved"``, ``"unknown"`` or ``"position"``.
    anchor_status: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Why the anchor is unknown, or ``None`` when it resolved or was placed
    #: on a position. **A position is placed, not unknown** -- the reader
    #: found where the comment sits, and there is no failure to explain.
    anchor_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The text the anchor covers, in the baseline. **The same text the
    #: offsets are into**, so the offset and the text agree by construction.
    #: ``None`` when the anchor covers no text -- a row the reader could not
    #: place, or one placed on a position. **The digest of the empty string
    #: is not a substitute for ``None``**: a row that covers no text has no
    #: integrity value, because there is nothing whose sameness it guards.
    anchor_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The hash of that text, so a later read can tell whether the same
    #: address still holds the same words. ``None`` when the anchor covers
    #: no text.
    anchor_text_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    #: The advisor's words.
    comment_text: Mapped[str] = mapped_column(Text, nullable=False)
    #: The hash of those words.
    comment_text_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    #: The comment's author, or ``None`` when the file records none.
    author: Mapped[str | None] = mapped_column(String(200), nullable=True)
    #: Why the author is unknown.
    author_unknown_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The comment's date, or ``None`` when the file records none.
    commented_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    #: Why the date is unknown.
    date_unknown_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: ``observed``, ``inferred`` or ``human_verified`` — ADR-0014 D2's
    #: three levels, unchanged.
    grade: Mapped[str] = mapped_column(String(32), nullable=False)
    #: A **person-given** key for "the same problem". ``None`` means the
    #: comment is uncategorised, and it is never inferred from the text:
    #: the same wording is not the same issue.
    issue_key: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_feedback_events_version", "version_id"),
        Index("ix_feedback_events_project", "project_id"),
        Index("ix_feedback_events_issue_key", "issue_key"),
        CheckConstraint(
            "length(feedback_id) > 0 AND length(project_id) > 0 AND length(version_id) > 0 "
            "AND length(comment_text_sha256) > 0",
            name="feedback_events_ids_present",
        ),
        CheckConstraint(
            "grade IN ('observed', 'inferred', 'human_verified')",
            name="feedback_events_grade_vocabulary",
        ),
        CheckConstraint(
            "anchor_status IN ('resolved', 'unknown', 'position')",
            name="feedback_events_anchor_status_vocabulary",
        ),
        # **A row's anchor columns say what its status says.** A resolved
        # anchor names a place and the words there -- the digest is the
        # integrity value of that passage, and a passage of no words has no
        # digest to carry. An unknown anchor names a reason and no place,
        # and no text either: the reader could not place the comment, so
        # there is no passage whose sameness a digest would guard -- the
        # empty-string digest this check replaces was a placeholder the old
        # shape forced, not a value. And a position names the place the
        # range closes where it opens -- the paragraph and the offset are
        # kept, the words the file does not record there are not invented,
        # and the reason is absent because a position is placed, not
        # unknown: there is no failure to explain.
        CheckConstraint(
            "(anchor_status = 'resolved' AND anchor_paragraph IS NOT NULL "
            "AND anchor_start IS NOT NULL AND anchor_end IS NOT NULL "
            "AND anchor_reason IS NULL "
            "AND anchor_text IS NOT NULL AND length(anchor_text) > 0 "
            "AND anchor_text_sha256 IS NOT NULL AND length(anchor_text_sha256) > 0) OR "
            "(anchor_status = 'unknown' AND anchor_reason IS NOT NULL "
            "AND length(anchor_reason) > 0 AND anchor_start IS NULL AND anchor_end IS NULL "
            "AND anchor_text IS NULL AND anchor_text_sha256 IS NULL) OR "
            "(anchor_status = 'position' AND anchor_paragraph IS NOT NULL "
            "AND anchor_start IS NOT NULL AND anchor_end IS NOT NULL "
            "AND anchor_start = anchor_end "
            "AND anchor_reason IS NULL "
            "AND anchor_text IS NULL AND anchor_text_sha256 IS NULL)",
            name="feedback_events_anchor_shape_matches_status",
        ),
        # **The locator belongs to a read.** A row nobody read carries no
        # address, and a row that was read carries the address it read. A
        # model may not cause the system to claim the advisor said
        # something, and this is where that is refused.
        CheckConstraint(
            "(grade = 'inferred' AND comment_locator IS NULL) OR "
            "(grade <> 'inferred' AND comment_locator IS NOT NULL)",
            name="feedback_events_the_locator_belongs_to_a_read",
        ),
        # **And an inferred row carries no words either.** It read none, so
        # it quotes none.
        CheckConstraint(
            "grade <> 'inferred' OR comment_text = ''",
            name="feedback_events_an_inferred_row_carries_no_words",
        ),
        # **An issue key is a key or it is nothing.** An empty key is not a
        # key, and a key is never guessed at from the text.
        CheckConstraint(
            "issue_key IS NULL OR length(issue_key) > 0",
            name="feedback_events_issue_key_is_present",
        ),
    )


class EditActionRow(Base):
    """A change made in answer to a comment, and **who made it**.

    **The ``actor_kind`` is the whole point of the table.** ADR-0016 names
    *model → accepted change* as the third of its three promotion paths: a
    model rewrites the manuscript, the change is recorded, and it is
    attributed to the advisor. The schema would be satisfied, the report
    would cite an address, and **nothing would say the sentence was
    invented.** A row that says ``advisor`` for a model's edit is a forged
    signature, and the column is what makes it impossible to write one by
    accident.

    **And there is no default actor**, because a default is how a model's
    change becomes the advisor's.

    **A change that answers nothing is not an error.** A student may edit
    for reasons the advisor never wrote down, so ``feedback_id`` is
    nullable and says so rather than forcing every edit into a feedback it
    does not answer.
    """

    __tablename__ = "edit_actions"

    #: Caller-minted, so an edit may be cited from an earlier run.
    edit_action_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    #: The comment it answers, or ``None`` when it answers none.
    feedback_id: Mapped[str | None] = mapped_column(
        Text,
        ForeignKey("feedback_events.feedback_id", ondelete="CASCADE"),
        nullable=True,
    )
    #: The edge it is — the parent/child pair it moved.
    version_edge_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("version_edges.edge_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: **Who made it**: ``student``, ``advisor``, ``model`` or ``human``.
    actor_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    #: A named id, where there is one.
    actor_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    #: ``observed``, ``inferred`` or ``human_verified``.
    grade: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_edit_actions_feedback", "feedback_id"),
        Index("ix_edit_actions_edge", "version_edge_id"),
        CheckConstraint(
            "length(edit_action_id) > 0 AND length(version_edge_id) > 0",
            name="edit_actions_ids_present",
        ),
        CheckConstraint(
            "actor_kind IN ('student', 'advisor', 'model', 'human')",
            name="edit_actions_actor_kind_vocabulary",
        ),
        CheckConstraint(
            "grade IN ('observed', 'inferred', 'human_verified')",
            name="edit_actions_grade_vocabulary",
        ),
        # **A model is not a person and may not wear a person's id.** The
        # absence of an id on a model's row is not an error -- that is what
        # a model's change looks like -- and the two are told apart here
        # rather than by the application layer's discretion.
        CheckConstraint(
            "(actor_kind = 'model' AND actor_id IS NULL) OR (actor_kind <> 'model')",
            name="edit_actions_a_model_names_no_person",
        ),
    )


class ResponseLinkRow(Base):
    """The judgement that a change answered a comment, **and its evidence**.

    **The state is not a free choice.** ``pending`` is the default and the
    only state a row may hold without an explicit judgement; the other
    three require a decider and the evidence behind them, and **a
    judgement with no evidence behind it is refused by the schema** —
    because a status anybody can set is not a status.

    **And the four states are not the same claim.** ``not_addressed`` says
    the change did not help, ``partially_addressed`` says it helped with
    part, and only ``addressed`` says the comment was answered. The first
    two are records of something that happened: the student did something,
    and the record says it did not answer.

    **The acceptance of a change is not an answer.** A link is
    ``addressed`` only when a rule or a person says so, and the thing that
    said so is on the row. A model may put a link forward — that is a
    *candidate*, at grade ``inferred`` — but it may not decide one.
    """

    __tablename__ = "response_links"

    #: Caller-minted, so a link may be cited from an earlier run.
    response_link_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    #: The comment the link is about.
    feedback_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("feedback_events.feedback_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: The change the link is about.
    edit_action_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("edit_actions.edit_action_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: ``pending``, ``addressed``, ``partially_addressed`` or
    #: ``not_addressed``.
    state: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Whose judgement this is: ``observed``, ``human_verified`` or
    #: ``inferred``. A model's candidate is ``inferred``.
    grade: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Who put the link forward, and who decided it: ``rule``, ``user`` or
    #: ``model``. **``None`` while nobody has put the link forward at
    #: all** — a pending link may name the *proposer* (``model`` or
    #: ``user``), because the link is a question somebody asked, and a
    #: decided link names the rule or the person who decided it.
    decided_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    #: When the judgement was made.
    decided_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    #: **What decided it** — the evidence rows, the check log, or the
    #: person. Empty only while the link is pending.
    evidence_refs: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_response_links_feedback", "feedback_id"),
        Index("ix_response_links_edit", "edit_action_id"),
        CheckConstraint(
            "length(response_link_id) > 0 AND length(feedback_id) > 0 "
            "AND length(edit_action_id) > 0",
            name="response_links_ids_present",
        ),
        CheckConstraint(
            "state IN ('pending', 'addressed', 'partially_addressed', 'not_addressed')",
            name="response_links_state_vocabulary",
        ),
        CheckConstraint(
            "grade IN ('observed', 'human_verified', 'inferred')",
            name="response_links_grade_vocabulary",
        ),
        CheckConstraint(
            "decided_by IS NULL OR decided_by IN ('rule', 'user', 'model')",
            name="response_links_decided_by_vocabulary",
        ),
        # **A pending link carries no decision.** It has no moment and no
        # evidence, because nothing has been decided yet.
        CheckConstraint(
            "state <> 'pending' OR (decided_at IS NULL AND json_array_length(evidence_refs) = 0)",
            name="response_links_a_pending_link_carries_no_decision",
        ),
        # **And a decided link names its decider and its evidence.** A
        # judgement with no evidence behind it is a status anybody can
        # set, and the schema refuses it rather than the application
        # layer's discretion.
        #:
        # **The decider is compared with ``IS NOT NULL`` as well**, because
        # SQLite treats a constraint expression that is ``NULL`` as
        # satisfied. A row with no decider would make ``decided_by IN
        # (...)`` null, the conjunction null, and the whole constraint
        # vacuously true -- which is exactly the row this refuses.
        CheckConstraint(
            "state = 'pending' OR "
            "(decided_by IS NOT NULL AND decided_by IN ('rule', 'user') "
            "AND decided_at IS NOT NULL AND json_array_length(evidence_refs) > 0)",
            name="response_links_a_judgement_needs_a_decider_and_its_evidence",
        ),
        # **A model's link is a candidate and never a decision.** The
        # grade says the judgement is the system's inference, and the
        # decider says who put it forward. A rule or a person decides;
        # a model proposes.
        #:
        # **``COALESCE`` rather than a plain comparison**, for the same
        # reason: a row with no decider must not satisfy this by being
        # null.
        CheckConstraint(
            "(COALESCE(decided_by, 'none') <> 'model' AND grade <> 'inferred') OR "
            "(COALESCE(decided_by, 'none') = 'model' AND grade = 'inferred')",
            name="response_links_an_inferred_link_is_a_models_candidate",
        ),
    )


class FollowupAssessmentRow(Base):
    """A later judgement about an issue, **with its own evidence**.

    **And the design's hard line lives here.** *"The advisor's advice must
    not be recorded as correct because the student's change was accepted."*
    Acceptance is a fact about the process; the correctness of the advice
    is a claim about the science. So an assessment carries its own
    evidence, and it must be able to say **"not established"**.

    **``basis`` is where the refusal lives.** The vocabulary names what an
    assessment may rest on — and it has **no member meaning "the change
    was accepted"**, so a row that says so is refused by the schema rather
    than by a convention nobody keeps.

    **It names a feedback or an issue key, and the issue key is scoped by
    the project.** A key means "the same problem" only inside one
    manuscript's history, and two projects may each hold a key called
    ``"stats"`` without them being the same problem.
    """

    __tablename__ = "followup_assessments"

    #: Caller-minted, so an assessment may be cited from an earlier run.
    assessment_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    #: The project the issue belongs to. **Required**, because an issue key
    #: means nothing outside the project that gave it.
    project_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: The comment the assessment is about, or ``None`` when it is about a
    #: whole issue.
    feedback_id: Mapped[str | None] = mapped_column(
        Text,
        ForeignKey("feedback_events.feedback_id", ondelete="CASCADE"),
        nullable=True,
    )
    #: The issue the assessment is about, or ``None`` when it is about one
    #: comment.
    issue_key: Mapped[str | None] = mapped_column(String(200), nullable=True)
    #: What was concluded, in words.
    assessment: Mapped[str] = mapped_column(Text, nullable=False)
    #: ``established``, ``not_established`` or ``conflicted``.
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    #: **What the assessment rests on.** The vocabulary is closed, and it
    #: has no member meaning "the change was accepted".
    basis: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Who made the assessment: ``advisor``, ``student``, ``model``,
    #: ``human`` or ``rule``.
    assessor_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    #: ``observed``, ``inferred`` or ``human_verified``.
    grade: Mapped[str] = mapped_column(String(32), nullable=False)
    #: **Its own evidence.** The evidence rows, the check log, or the
    #: person — never the acceptance of a change, which is a fact about
    #: the process and not about the science.
    evidence_refs: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_followup_assessments_project", "project_id"),
        Index("ix_followup_assessments_feedback", "feedback_id"),
        Index("ix_followup_assessments_issue_key", "issue_key"),
        CheckConstraint(
            "length(assessment_id) > 0 AND length(project_id) > 0 AND length(assessment) > 0",
            name="followup_assessments_ids_present",
        ),
        CheckConstraint(
            "outcome IN ('established', 'not_established', 'conflicted')",
            name="followup_assessments_outcome_vocabulary",
        ),
        # **The vocabulary of what an assessment may rest on.** There is no
        # member here for the acceptance of a change: the change being
        # accepted says the process went on, not that the advice was
        # right, and a row that rests on it is refused here.
        CheckConstraint(
            "basis IN ('advisor_evidence', 'revised_manuscript', "
            "'independent_check', 'human_attestation')",
            name="followup_assessments_basis_vocabulary",
        ),
        CheckConstraint(
            "assessor_kind IN ('advisor', 'student', 'model', 'human', 'rule')",
            name="followup_assessments_assessor_kind_vocabulary",
        ),
        CheckConstraint(
            "grade IN ('observed', 'inferred', 'human_verified')",
            name="followup_assessments_grade_vocabulary",
        ),
        # **It names a feedback or an issue.** An assessment about nothing
        # is not an assessment.
        CheckConstraint(
            "feedback_id IS NOT NULL OR (issue_key IS NOT NULL AND length(issue_key) > 0)",
            name="followup_assessments_it_names_an_issue",
        ),
        # **And it carries its own evidence.** An assessment with no
        # evidence behind it is a conclusion anybody can reach.
        CheckConstraint(
            "json_array_length(evidence_refs) > 0",
            name="followup_assessments_an_assessment_carries_its_evidence",
        ),
    )


# --------------------------------------------------------------------------- #
# LC-P2-09: the reply -- one party's answer to another's objection
# --------------------------------------------------------------------------- #
#
# **A fifth table of the feedback work order, and the only one that is not
# the mentor's exchange.** The chain's four tables above are the mentor's
# line with a student: a comment, a change made in answer to it, the
# judgement that the change answered it, and a later assessment of the
# issue. This one holds something the mentor's line does not hold at all --
# a *reviewer's* objection and *the authors'* answer, read out of a
# response document.
#
# It is written here, beside the chain's four tables, because it is about
# the same manuscripts and because it is the table a reader of the chain
# would look in first and not find. **It is not a fifth link in that
# chain, and the schema says so**: there is no state, no decider and no
# evidence here, because a reply is not a judgement.


class ReplyRow(Base):
    """One exchange read out of a document: an objection, and the answer to it.

    **A reply is a record of what two parties said, and not a judgement.**
    The chain already answers *"did the change answer the comment"*, and it
    answers it with a state, a decider and the evidence behind the decider
    -- ``response_links`` above. **A reply carries none of those, and the
    absence is the design.** A reply is one party's answer to another
    party's objection, and the answer *is* the content: it carries the
    reasoning. **Nothing in the chain answers "what did the author say, and
    why"**, and this row does.

    **One row holds both halves, and that is what lets the schema enforce
    it.** A reply without its objection is not a reply, and a reply without
    its answer is not a reply either. **Two tables, one half each, could
    not say so**: a CHECK constraint sees one row and never another, so
    "an answer exists only where its objection exists" would be a
    convention the writer was trusted to keep. In one row it is a
    constraint the database holds.

    **And the objection is copied here rather than pointed at.** The chain
    already holds comments, and an objection is a kind of comment, so the
    obvious design would be a foreign key to ``feedback_events``. **It is
    not one, and the reason is that the objection in a reply is not a
    comment the chain holds.** A ``feedback_events`` row is the *advisor's*
    remark *in a manuscript*: it names the version it was written against
    (ADR-0017 D1 refuses a feedback row without one), and a row that was
    read carries the locator in ``word/comments.xml`` that the reader
    read. A reviewer's objection in a response letter names **no version**
    -- it is addressed to a manuscript that was submitted, and the place it
    points at is a line in a rendering the corpus does not hold.
    **Pointing at a comment would mean inventing a version and an address
    the material does not have.**

    **What that costs.** The objection's words are held here, and in other
    cases they are held in the chain's comment table as well: a second
    spelling of something the chain may also hold. The price is paid
    knowingly, and it is these three: the reply cannot be joined to
    ``feedback_events`` to say "this reply answers that comment"; it
    carries no issue key; and the chain's ``set_issue_key`` does not reach
    it. **A reply is a different kind of speech act**, and keeping the two
    apart costs the join.

    **Where the table sits.** **Neither the mentor's exchange nor the
    student's.** The two halves here are a *reviewer* and *the authors*,
    and they are the paper's own review history rather than anybody's
    tutoring. **So the permission that governs a reply is the permission
    on the material the reply was read from** -- the response document the
    version names -- and it is asked where that material is named, exactly
    as the chain's own reads are asked.

    **And the address it carries is the address it has.** The row says
    which paragraph of the document each half was read from, and the hash
    of those words, so a later read can tell whether the same paragraph
    still holds them. **It carries no address into the manuscript under
    review, because there is none to carry**: the objections in this
    family address lines in a rendering the corpus does not hold, and a
    row that named one would be inventing an address the file does not
    have. **The place the objection points at lives in the objection's own
    words and nowhere else.**

    **And the two halves are two parties.** A reply is one party's answer
    to *another's* objection, so the row says who said each half, and the
    schema refuses a row whose two halves are the same party. **The
    vocabulary is the reply's own** -- ``reviewer`` and ``author`` -- and
    not the chain's ``actor_kind``: that vocabulary answers "who acted in
    the mentor's chain", and a peer reviewer of a submitted manuscript is
    neither the mentor nor the student. **Forcing a value out of it would
    be a wrong value**, and ``human`` on both halves would be worse than
    wrong: it would say "two people spoke" and be unable to say which was
    which, which is the whole content of a reply.

    **``pairing_grade`` grades the pairing and not the words.** The words
    are always the document's -- this table has no other source for them
    -- so the chain's ``grade``, which says how a row's *content* was
    obtained, has nothing to grade here. What varies is how the *pairing*
    was established: by the document's own structure, by the system's
    proposal, or by a person who confirmed it. **It is not called
    ``grade``** because the same name meaning two things is how a reader
    comes to believe the store holds one thing when it holds another.
    """

    __tablename__ = "replies"

    #: Derived rather than caller-minted: the id is a function of the version
    #: and the two paragraphs the exchange was read from, so recording the
    #: same document twice finds the rows that are already there. A version
    #: is a fixed set of bytes, so the derivation is stable for ever.
    reply_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    #: The project the exchange belongs to. The chain's own scope: a reply
    #: about a manuscript means nothing outside the project that holds it.
    project_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: **The version whose material the reply was read from** -- the
    #: response document, not the manuscript under review. The version
    #: carries the file and the bytes, so the reply does not repeat them.
    version_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_versions.version_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: Who wrote the objection: ``reviewer`` or ``author``.
    objection_party: Mapped[str] = mapped_column(String(32), nullable=False)
    #: What the objection says, verbatim, as the document holds it.
    objection_text: Mapped[str] = mapped_column(Text, nullable=False)
    #: The hash of those words, so a later read can tell whether the same
    #: paragraph still holds them.
    objection_text_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    #: **The paragraph of the document the objection was read from** --
    #: the reader's own coordinate, in the response document. **It is not
    #: a place in the manuscript under review**, which the material does
    #: not have.
    objection_paragraph: Mapped[int] = mapped_column(Integer, nullable=False)
    #: Who wrote the answer: ``reviewer`` or ``author``.
    answer_party: Mapped[str] = mapped_column(String(32), nullable=False)
    #: What the answer says, verbatim, as the document holds it. **The
    #: answer is the point**: it carries the reasoning, and a reply that
    #: kept only the objection would throw away the half that matters.
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)
    #: The hash of those words.
    answer_text_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    #: The paragraph of the document the answer was read from.
    answer_paragraph: Mapped[int] = mapped_column(Integer, nullable=False)
    #: How the pairing was established: ``observed`` (the document states
    #: it), ``inferred`` (the system proposed it) or ``human_verified``
    #: (a person confirmed it). **The words are the document's in all
    #: three**; only the pairing is graded.
    pairing_grade: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_replies_version", "version_id"),
        Index("ix_replies_project", "project_id"),
        CheckConstraint(
            "length(reply_id) > 0 AND length(project_id) > 0 AND length(version_id) > 0",
            name="replies_ids_present",
        ),
        # **The parties are the reply's own, and the vocabulary is closed.**
        # The chain's ``actor_kind`` cannot say what these two are, and a
        # value coerced into it would be a wrong value.
        CheckConstraint(
            "objection_party IN ('reviewer', 'author')",
            name="replies_objection_party_vocabulary",
        ),
        CheckConstraint(
            "answer_party IN ('reviewer', 'author')",
            name="replies_answer_party_vocabulary",
        ),
        # **A reply is one party's answer to *another's* objection.** A row
        # whose two halves are the same party is a monologue, and the
        # schema refuses it rather than the writer's discretion.
        CheckConstraint(
            "objection_party <> answer_party",
            name="replies_the_two_halves_are_two_parties",
        ),
        CheckConstraint(
            "pairing_grade IN ('observed', 'inferred', 'human_verified')",
            name="replies_pairing_grade_vocabulary",
        ),
        # **The objection comes before the answer.** The exchange is read
        # in the order the document has it, and a row whose answer comes
        # first is not an exchange the document states.
        CheckConstraint(
            "objection_paragraph >= 0 AND answer_paragraph > objection_paragraph",
            name="replies_the_paragraphs_are_ordered",
        ),
        CheckConstraint(
            "length(objection_text_sha256) = 64 AND objection_text_sha256 NOT GLOB '*[^0-9a-f]*' "
            "AND length(answer_text_sha256) = 64 AND answer_text_sha256 NOT GLOB '*[^0-9a-f]*'",
            name="replies_the_hash_shape",
        ),
        # **A reply holds both halves or it is not a reply.** One half alone
        # is not an exchange, and this is the constraint that says so --
        # the database holding it, rather than the writer being trusted to.
        CheckConstraint(
            _has_content("objection_text") + " AND " + _has_content("answer_text"),
            name="replies_both_halves_are_present",
        ),
    )


class ReplySettlementRow(Base):
    """The judgement that an author's answer settled a reviewer's point.

    **The reply is a record, and the settlement is a judgement.**
    :class:`ReplyRow` holds what two parties said and holds no verdict --
    that absence is the design, and it stays. The settlement is the
    judgement over that record: *did the authors' answer settle the
    point, and on what evidence*. It lives in its own table for the same
    reason the reply does: **a verdict bolted onto the row that holds the
    words would let a record of what was said be read as a ruling**.

    **And it goes through the same door as ``response_links``.** A state
    other than ``pending`` needs a decider and the evidence behind it,
    and a model may put a settlement forward -- ``pending``,
    ``inferred``, ``model`` -- but may not decide one. A status anybody
    can set is not a status, so the schema refuses one.

    **And a settled judgement points at the manuscript.** The whole point
    of settling is that what the answer claims can be found in the
    manuscript's accepted text: ``settled`` carries ``claim_terms`` -- the
    words the answer claims are there -- and a ``resolved`` address, and
    a settled settlement without either is refused by the schema, not
    merely discouraged. **Acceptance says the claimed thing is findable;
    it does not say the science was right** -- that is a claim no row in
    this table can carry, and none tries.

    **And a hold names what it holds.** An answer whose claim cannot be
    found is ``held`` with the reason named on the row -- never silently
    accepted, and never a bare "no".

    **And a point is settled once.** ``reply_id`` is unique: a judgement
    is a fact, and a second judgement over the same reply is a revision
    of a fact, which the store does not hold.
    """

    __tablename__ = "reply_settlements"

    #: Caller-minted, so a settlement may be cited from an earlier run.
    settlement_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    #: The exchange the judgement is over.
    reply_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("replies.reply_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: ``pending``, ``settled``, ``held`` or ``unresolved``. Only
    #: ``pending`` says nobody has judged.
    state: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Whose judgement this is: ``observed``, ``human_verified`` or
    #: ``inferred``. A model's candidate is ``inferred``.
    grade: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Who put the settlement forward, and who decided it: ``rule``,
    #: ``user`` or ``model``. ``None`` while nobody has put it forward at
    #: all, and the proposer's name while it is pending.
    decided_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    #: When the judgement was made.
    decided_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    #: **What decided it** -- the evidence rows, the check log, or the
    #: person. Empty only while the settlement is pending.
    evidence_refs: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    #: **The words a settled judgement vouches for.** Each is a term the
    #: answer claims the manuscript contains, and the operation checked
    #: every one of them against the manuscript's accepted text before
    #: the row was written. Empty for every state but ``settled``.
    claim_terms: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    #: **Where the change the answer claims lives** -- the manuscript
    #: version that carries it. The reply names a place in the response
    #: document only; the place in the manuscript is this judgement's to
    #: give, and it is ``None`` when the judgement says the point could
    #: not be placed.
    change_version_id: Mapped[str | None] = mapped_column(
        Text,
        ForeignKey("paper_versions.version_id", ondelete="CASCADE"),
        nullable=True,
    )
    #: The paragraph of the manuscript the change lives in -- the
    #: reader's own coordinate. ``None`` with ``unknown``.
    change_paragraph: Mapped[int | None] = mapped_column(Integer, nullable=True)
    #: ``resolved`` -- the change was placed, and the two columns above
    #: say where -- or ``unknown``: **the place could not be given, and
    #: the row says so instead of guessing one.** A missing address is a
    #: value.
    anchor_status: Mapped[str] = mapped_column(String(32), nullable=False)
    #: The chain comment the judgement says this reply is about, when the
    #: decider judged them the same point. **The correspondence is part
    #: of the judgement, not an inference**: the reply carries no issue
    #: key, and nobody derived one -- a person said these two are the
    #: same point, on the evidence the row names.
    feedback_id: Mapped[str | None] = mapped_column(
        Text,
        ForeignKey("feedback_events.feedback_id", ondelete="CASCADE"),
        nullable=True,
    )
    #: What a ``held`` settlement is holding for. Named, because a hold
    #: that says only "held" is a hold nobody can lift.
    hold_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_reply_settlements_feedback", "feedback_id"),
        # **One point, one judgement.** A judgement is a fact, and a second
        # judgement over the same reply is a revision of a fact, which the
        # store does not hold.
        UniqueConstraint("reply_id", name="uq_reply_settlements_reply"),
        CheckConstraint(
            "length(settlement_id) > 0 AND length(reply_id) > 0",
            name="reply_settlements_ids_present",
        ),
        CheckConstraint(
            "state IN ('pending', 'settled', 'held', 'unresolved')",
            name="reply_settlements_state_vocabulary",
        ),
        CheckConstraint(
            "grade IN ('observed', 'human_verified', 'inferred')",
            name="reply_settlements_grade_vocabulary",
        ),
        CheckConstraint(
            "decided_by IS NULL OR decided_by IN ('rule', 'user', 'model')",
            name="reply_settlements_decider_vocabulary",
        ),
        # **A pending settlement carries no decision.** It has no moment
        # and no evidence, because nothing has been decided yet.
        CheckConstraint(
            "state <> 'pending' OR (decided_at IS NULL AND json_array_length(evidence_refs) = 0)",
            name="reply_settlements_a_pending_settlement_carries_no_decision",
        ),
        # **And a judged settlement names its decider and its evidence.**
        # The decider is compared with ``IS NOT NULL`` as well, because
        # SQLite treats a constraint expression that is ``NULL`` as
        # satisfied -- a row whose ``decided_by`` read ``NULL`` would
        # otherwise pass the ``IN`` without being in it.
        CheckConstraint(
            "state = 'pending' OR (decided_by IS NOT NULL"
            " AND decided_by IN ('rule', 'user') AND decided_at IS NOT NULL"
            " AND json_array_length(evidence_refs) > 0)",
            name="reply_settlements_a_judgement_names_its_decider_and_its_evidence",
        ),
        # **A model may not settle a point.** It may put one forward --
        # that is a candidate -- but only a rule or a person says an
        # author's answer settled it.
        CheckConstraint(
            "state = 'pending' OR decided_by <> 'model'",
            name="reply_settlements_a_model_may_not_settle",
        ),
        # **An inferred settlement is a model's candidate.** The grade and
        # the proposer agree, or the row does not hold.
        CheckConstraint(
            "(COALESCE(decided_by, 'none') <> 'model' AND grade <> 'inferred')"
            " OR (COALESCE(decided_by, 'none') = 'model' AND grade = 'inferred')",
            name="reply_settlements_an_inferred_settlement_is_a_candidates",
        ),
        CheckConstraint(
            "anchor_status IN ('resolved', 'unknown')",
            name="reply_settlements_anchor_status_vocabulary",
        ),
        # **An address is a value, never a guess.** ``resolved`` and the
        # two address columns agree in both directions: a settlement that
        # says resolved while naming no place, and one that names a place
        # while claiming it could not, are both refused by the schema.
        CheckConstraint(
            "(anchor_status = 'resolved') = (change_version_id IS NOT NULL"
            " AND change_paragraph IS NOT NULL)",
            name="reply_settlements_an_address_is_a_value_not_a_guess",
        ),
        # **A settled judgement points at the manuscript.** The whole
        # point of settling is that what the answer claims is findable in
        # the manuscript's accepted text, and a settled settlement that
        # names no place in it has settled nothing.
        CheckConstraint(
            "state <> 'settled' OR anchor_status = 'resolved'",
            name="reply_settlements_a_settled_judgement_points_at_the_manuscript",
        ),
        # **A settled judgement names what it found.** The claim terms are
        # what was checked against the manuscript, and a settled
        # settlement that checked nothing has no check behind it.
        CheckConstraint(
            "state <> 'settled' OR json_array_length(claim_terms) > 0",
            name="reply_settlements_a_settled_judgement_names_what_it_found",
        ),
        # **A hold names what it holds.** A hold that says only "held" is
        # a hold nobody can lift, and a state that is not held carrying a
        # hold reason is a reason in search of a decision.
        CheckConstraint(
            "(state = 'held') = (hold_reason IS NOT NULL AND length(trim(hold_reason)) > 0)",
            name="reply_settlements_a_hold_names_what_it_holds",
        ),
    )


class GuidanceRuleRow(Base):
    """A mentor's rule as the memory holds it: sourced, scoped, versioned.

    **A rule is a record, not an opinion.** The work order's "must not" is
    *"an advisor prefers this style"* — a sentence with no problem, no
    situation and nothing to check it against. Every column below exists
    so that a rule can be opened, traced to the comment it was learned
    from, and shown together with the cases where it did **not** hold;
    the columns that carry those are not nullable, and the constraints
    refuse a row that would store a bare preference.

    **The issue type is the closed vocabulary**, because a rule whose
    problem is outside LC-P2-10's labels cannot be measured against the
    gold set that uses them. The vocabulary is written into the CHECK as
    the thirteen values the labels module defines; a fourteenth arrives
    by a migration, not by an insert.

    **The state machine is closed**: ``candidate``, ``confirmed``,
    ``disputed``, ``withdrawn`` (ADR-0016 D8). A ``confirmed`` row names
    its confirmer — **who may not be its proposer, which the API refuses
    and this schema cannot see across rows** — and a ``disputed`` or
    ``withdrawn`` row carries the reason. A ``candidate`` row names
    neither, and the schema refuses one that does.

    **And a new statement is a new row.** The primary key is the pair of
    the rule's id and its version; editing a rule's words inserts the
    next version, and the old row keeps the state it had. Retrieval
    serves each rule's highest version and nothing else.
    """

    __tablename__ = "guidance_rules"

    #: Caller-minted, so a rule may be cited before the row that carries
    #: it is written, and identity cannot depend on insertion order.
    rule_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    #: The rule's version, from one. A new statement is a new row.
    version: Mapped[int] = mapped_column(Integer, nullable=False, primary_key=True)
    #: What problem the rule addresses, from the closed vocabulary.
    issue_type: Mapped[str] = mapped_column(String(64), nullable=False)
    #: What the rule says. A rule without a statement is a preference.
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    #: When the rule applies: the situation a reader would recognise.
    context: Mapped[str] = mapped_column(Text, nullable=False)
    #: The domain and situation it applies in.
    scope: Mapped[str] = mapped_column(Text, nullable=False)
    #: A case the rule was derived from — not invented to illustrate it.
    example: Mapped[str] = mapped_column(Text, nullable=False)
    #: ``candidate``, ``confirmed``, ``disputed`` or ``withdrawn``.
    state: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Who proposed the rule — a person, or a distillation run whose
    #: proposal lands here as a candidate (ADR-0016 D8).
    proposed_by: Mapped[str] = mapped_column(Text, nullable=False)
    #: When it was proposed.
    proposed_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    #: Who confirmed the rule. **A second reader**: the API refuses a
    #: confirmation by the proposer, and this column is what that refusal
    #: exists to protect.
    confirmed_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: When it was confirmed.
    confirmed_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    #: Why the rule was disputed or withdrawn. **A retraction without a
    #: reason is a shrug, and the schema refuses a shrug.**
    resolution_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The sharing scope: ``private`` to the project the rule was learned
    #: in, or ``group`` once a mentor has published it to the whole
    #: research group (Phase 4 §8.5 / P4-G3). **The default is the fact**:
    #: every rule that predates sharing served its own project only.
    shared_scope: Mapped[str] = mapped_column(
        String(16), nullable=False, default="private", server_default="private"
    )
    #: The mentor who published the rule to the group. **A second reader
    #: again**: the proposer cannot be the publisher, which the
    #: application layer refuses and this column is what that refusal
    #: protects. Null while the rule is private.
    published_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: When the rule was published to the group. Null while it is private,
    #: and cleared again on a retraction of the sharing.
    published_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)

    __table_args__ = (
        # **The problem comes from the closed vocabulary.** The thirteen
        # labels LC-P2-10 defines, written out so the database refuses
        # what the application would.
        CheckConstraint(
            "issue_type IN ('research_question_and_motivation',"
            "'novelty_and_contribution','introduction_and_storyline',"
            "'method_and_hypothesis','data_quality','controls_and_ablation',"
            "'statistical_conclusion','figures','sources','review_response',"
            "'language_and_format','other','unknown')",
            name="guidance_rules_the_problem_is_from_the_vocabulary",
        ),
        # **No field of a rule is empty.** The "must not" row the work
        # order forbids is a rule with nothing in it — and *empty* means
        # blank as well as absent, which is why the check trims before it
        # counts: SQLite's ``length`` counts the spaces a shrug is made of.
        CheckConstraint(
            "length(trim(statement)) > 0 AND length(trim(context)) > 0"
            " AND length(trim(scope)) > 0 AND length(trim(example)) > 0"
            " AND length(trim(proposed_by)) > 0",
            name="guidance_rules_no_field_of_a_rule_is_empty",
        ),
        # **The state machine is closed.**
        CheckConstraint(
            "state IN ('candidate','confirmed','disputed','withdrawn')",
            name="guidance_rules_the_state_machine_is_closed",
        ),
        # **A confirmed rule names its confirmer.** ADR-0016 D8: a human
        # confirms, and an unnamed confirmation is a proposal in a robe.
        CheckConstraint(
            "state != 'confirmed' OR (confirmed_by IS NOT NULL"
            " AND length(trim(confirmed_by)) > 0 AND confirmed_at IS NOT NULL)",
            name="guidance_rules_a_confirmed_rule_names_its_confirmer",
        ),
        # **A candidate names nobody.** The state machine starts at
        # ``candidate``, and a candidate carrying a confirmation is a
        # record pretending it was confirmed before it was.
        CheckConstraint(
            "state != 'candidate' OR (confirmed_by IS NULL AND confirmed_at IS NULL)",
            name="guidance_rules_a_candidate_names_nobody",
        ),
        # **A disputed or withdrawn rule carries its reason.**
        CheckConstraint(
            "state NOT IN ('disputed','withdrawn')"
            " OR (resolution_reason IS NOT NULL AND length(trim(resolution_reason)) > 0)",
            name="guidance_rules_a_resolution_carries_its_reason",
        ),
        # **And a resolution names nothing on a live rule.**
        CheckConstraint(
            "state IN ('disputed','withdrawn') OR resolution_reason IS NULL",
            name="guidance_rules_a_live_rule_carries_no_resolution",
        ),
        # **The sharing scope is closed: private to the project, or the
        # group.** (Phase 4 §8.5 / P4-G3.) A scope outside the vocabulary
        # is a word nobody can filter by.
        CheckConstraint(
            "shared_scope IN ('private', 'group')",
            name="guidance_rules_sharing_vocabulary",
        ),
        # **A publication carries its publisher and its moment.** A rule
        # shared with the group names the mentor who published it and when
        # — and a rule that is private carries neither: the publication is
        # the sharing, not a diary kept beside it.
        CheckConstraint(
            "(shared_scope = 'group') = (published_by IS NOT NULL"
            " AND length(trim(published_by)) > 0 AND published_at IS NOT NULL)",
            name="guidance_rules_a_publication_carries_its_publisher_and_moment",
        ),
    )


class GuidanceRuleSourceRow(Base):
    """The chain material a rule was learned from, by the chain's own key.

    **A rule without a source is not a rule** — that is what makes it
    checkable — **and the source is named the way the chain names
    itself**: by ``issue_key``, which is the same key the feedback
    events, the responses and the assessments carry. A source row is a
    pointer into LC-P2-09's tables, and the serve-time check (LC-P2-11
    T02) resolves the pointer against the chain's *current* state rather
    than against a snapshot taken when the rule was confirmed.

    **The database cannot count a rule's sources** — a cross-table
    ``CHECK`` is not SQLite's to give — so *"a rule carries at least one
    source"* is enforced by the API that proposes rules and witnessed in
    the tests. What the schema does enforce is that a source row is
    non-empty and belongs to a version of a rule.
    """

    __tablename__ = "guidance_rule_sources"

    #: Table-wide identity, never used for ordering.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    #: The rule and the version of it the source belongs to. A source is
    #: bound to a version because a new statement may rest on new cases.
    rule_id: Mapped[str] = mapped_column(Text, nullable=False)
    #: The version, with the rule, as a composite foreign key.
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    #: The chain's own key for the material: the feedback events and the
    #: before/after edit the rule was learned from.
    issue_key: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (
        ForeignKeyConstraint(
            ["rule_id", "version"],
            ["guidance_rules.rule_id", "guidance_rules.version"],
            ondelete="CASCADE",
        ),
        # **A source that names nothing is not a source.**
        CheckConstraint(
            "length(trim(issue_key)) > 0",
            name="guidance_rule_sources_a_source_names_its_material",
        ),
        # **And the same material is bound to a version once.** A second
        # row for the same key adds nothing a reader could check.
        UniqueConstraint(
            "rule_id",
            "version",
            "issue_key",
            name="guidance_rule_sources_one_binding_per_material",
        ),
    )


class GuidanceRuleCounterexampleRow(Base):
    """The case where a rule does not hold, bound to the rule.

    **A counterexample is not a footnote; it is part of the answer.** The
    work order's acceptance says a counterexample stops the rule being
    served unconditionally, and the mechanism is this row plus a hit type
    that carries counterexamples non-optionally: the retrieval cannot
    forget them, because they are not stored somewhere it may skip.

    **The statement is required and the source is not.** A counterexample
    a person recorded from a conversation has no ``issue_key`` to name,
    and refusing to record it would lose the one case that stops the
    rule; a counterexample that does name chain material is resolved the
    same way a rule's source is.
    """

    __tablename__ = "guidance_rule_counterexamples"

    #: Table-wide identity, never used for ordering.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    #: The rule and the version the counterexample challenges.
    rule_id: Mapped[str] = mapped_column(Text, nullable=False)
    #: The version, with the rule, as a composite foreign key.
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    #: The case: what was done, and what the rule would have said, and
    #: what actually held.
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    #: The chain material the counterexample came from, when it has one.
    issue_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: Who recorded it, and when. **A counterexample is somebody's
    #: reading, and the record says whose.**
    recorded_by: Mapped[str] = mapped_column(Text, nullable=False)
    #: When it was recorded.
    recorded_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        ForeignKeyConstraint(
            ["rule_id", "version"],
            ["guidance_rules.rule_id", "guidance_rules.version"],
            ondelete="CASCADE",
        ),
        # **A counterexample with no case in it challenges nothing.**
        CheckConstraint(
            "length(trim(statement)) > 0 AND length(trim(recorded_by)) > 0",
            name="guidance_rule_counterexamples_a_counterexample_carries_its_case",
        ),
    )


class GuidanceCheckRow(Base):
    """A check: the question a reader asks, and the criterion that answers it.

    **A check is decidable, and decidability is two things.** The
    ``question`` is what a reader asks of a piece of the manuscript, and the
    ``pass_criterion`` is the condition under which the answer is yes. **The
    two are not the same field**: a question with no criterion cannot be
    answered, and a criterion with no question decides nothing. A checklist
    that gives only a question leaves the reader to guess what would pass,
    and a check that gives only a criterion leaves the reader to guess what
    to run it on.

    **The check is a norm, and a norm lives beside the rules it decides.**
    It is not in the chain: the chain is the mentor's material, and a
    checklist written down in advance is not the mentor's material. It is
    not a counterexample either: a counterexample is a case *against* a
    rule, and a check is a test *for* one.

    **The state machine is closed, and it is the rule's.** A check is
    proposed as a ``candidate``, and only a person moves it on — a second
    reader, who may not be the proposer. **What a model proposes, a person
    confirms**, and that rule is the same here as everywhere else in this
    product: a check a model wrote is a proposal, and a rule may name only
    a check a person has confirmed.

    **A withdrawn check carries its reason**, for the reason the rule's own
    withdrawal does: a retraction that says only "no" is a retraction
    nobody can learn from.
    """

    __tablename__ = "guidance_checks"

    #: The check's identity, derived from what it says and who said it.
    check_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    #: What the reader asks of the manuscript.
    question: Mapped[str] = mapped_column(Text, nullable=False)
    #: The condition under which the answer is yes. **Different from the
    #: question, and required with it.**
    pass_criterion: Mapped[str] = mapped_column(Text, nullable=False)
    #: ``candidate``, ``confirmed`` or ``withdrawn``.
    state: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Who proposed the check — a person, or a run whose proposal lands here
    #: as a candidate.
    proposed_by: Mapped[str] = mapped_column(Text, nullable=False)
    #: When it was proposed.
    proposed_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    #: Who confirmed the check. **A second reader**: the API refuses a
    #: confirmation by the proposer, and this column is what that refusal
    #: exists to protect.
    confirmed_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: When it was confirmed.
    confirmed_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    #: Why the check was withdrawn. Null on a live check.
    resolution_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        # **A check carries its question and its criterion, and neither may
        # be empty.** Empty means blank as well as absent, so the check
        # trims before it counts.
        CheckConstraint(
            "length(trim(question)) > 0 AND length(trim(pass_criterion)) > 0"
            " AND length(trim(proposed_by)) > 0",
            name="guidance_checks_a_check_carries_its_question_and_its_criterion",
        ),
        # **The state machine is closed.**
        CheckConstraint(
            "state IN ('candidate','confirmed','withdrawn')",
            name="guidance_checks_the_state_machine_is_closed",
        ),
        # **A confirmed check names its confirmer.**
        CheckConstraint(
            "state != 'confirmed' OR (confirmed_by IS NOT NULL"
            " AND length(trim(confirmed_by)) > 0 AND confirmed_at IS NOT NULL)",
            name="guidance_checks_a_confirmed_check_names_its_confirmer",
        ),
        # **A candidate names nobody.**
        CheckConstraint(
            "state != 'candidate' OR (confirmed_by IS NULL AND confirmed_at IS NULL)",
            name="guidance_checks_a_candidate_names_nobody",
        ),
        # **A withdrawn check carries its reason.**
        CheckConstraint(
            "state != 'withdrawn' OR (resolution_reason IS NOT NULL"
            " AND length(trim(resolution_reason)) > 0)",
            name="guidance_checks_a_withdrawal_carries_its_reason",
        ),
        # **And a live check carries no resolution.**
        CheckConstraint(
            "state = 'withdrawn' OR resolution_reason IS NULL",
            name="guidance_checks_a_live_check_carries_no_resolution",
        ),
    )


class GuidanceRuleCheckRow(Base):
    """The binding: the check that decides this rule, at this version.

    **A rule and a check are two things, and this is the row that says
    they are the same.** The rule says what the advisor demands; the check
    says what a reader would run to find out whether the manuscript meets
    it. Without this row the two are two documents, and a student cannot
    tell which rule a checklist item is checking.

    **The binding is to the version, not to the rule.** A rule is a
    versioned row and a new statement is a new version, so the check that
    decides version 1's words is not automatically the check that decides
    version 2's words. The binding therefore names the pair.

    **The two foreign keys are the schema's own witnesses.** A binding to a
    check that does not exist, or to a version of a rule that does not
    exist, cannot be written: the database refuses the row.

    **And one rule names one check once**, while two rules may name the
    same check — the checklist item is generic, and several rules may be
    decided by it.
    """

    __tablename__ = "guidance_rule_checks"

    #: Table-wide identity, never used for ordering.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    #: The rule and the version the binding belongs to. A binding is to a
    #: version because a new statement may be decided by a different check.
    rule_id: Mapped[str] = mapped_column(Text, nullable=False)
    #: The version, with the rule, as a composite foreign key.
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    #: The check that decides the rule at that version.
    check_id: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (
        ForeignKeyConstraint(
            ["rule_id", "version"],
            ["guidance_rules.rule_id", "guidance_rules.version"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["check_id"],
            ["guidance_checks.check_id"],
            ondelete="CASCADE",
        ),
        # **And the same check is bound to a version once.** A second row
        # for the same pair says nothing a reader could not already read.
        UniqueConstraint(
            "rule_id",
            "version",
            "check_id",
            name="guidance_rule_checks_one_binding_per_check",
        ),
        # The reverse question -- which rules does this check decide -- is
        # asked by the check's own id, and the index is what answers it.
        Index("ix_guidance_rule_checks_check", "check_id"),
    )


class AgentRoleSpecRow(Base):
    """A role's contract, as the store holds it: versioned, typed, enforced.

    **A role is not a prompt.** The prompt is one field of this row, and
    the least load-bearing one (ADR-0018 D1): what binds a role is the
    objective, the typed input and output schemas it answers to, the
    capabilities it may exercise, the actions it may not take, the
    purposes it may read material for, the budgets and the routing it
    works under, and the conditions under which it abstains and under
    which it hands the work to a person.

    **The list columns hold JSON arrays**, because a contract's clauses
    are lists and a second table per list would be four tables to read
    one contract. The database can say ``json_valid`` and
    ``json_array_length``; **what it cannot say across a JSON column it
    leaves to the API** — that every capability named is one the security
    layer has registered, and that every forbidden action is one of the
    five the architecture closes. The API refuses those by name, and
    this schema does not pretend to check them.

    **A new contract is a new row.** The primary key is the pair of the
    role's id and the contract's version; editing a role's terms defines
    the next version, and the old row keeps the terms it had. An output
    carries the pair it was produced under, so a reader can always open
    the contract that governed it.
    """

    __tablename__ = "agent_role_specs"

    #: Caller-minted, so a role may be named before the row that defines
    #: it is written, and identity cannot depend on insertion order.
    role_id: Mapped[str] = mapped_column(Text, primary_key=True)
    #: The contract's version, with the role, as a composite primary key.
    role_version: Mapped[int] = mapped_column(Integer, primary_key=True)
    #: What the role is for, in one sentence a reader can check the
    #: role's outputs against.
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    #: The typed input model the role answers to — a name in the code,
    #: not a description of one.
    input_schema: Mapped[str] = mapped_column(Text, nullable=False)
    #: The typed output model the role produces — a name in the code,
    #: not a description of one.
    output_schema: Mapped[str] = mapped_column(Text, nullable=False)
    #: The capabilities the role may exercise, as a JSON array of
    #: capability ids. **The registered vocabulary is the security
    #: layer's, and the API checks membership; the schema checks only
    #: that this is a non-empty JSON array.**
    allowed_capabilities: Mapped[str] = mapped_column(Text, nullable=False)
    #: The actions the role may not take, as a JSON array of the five
    #: closed forbidden actions.
    forbidden_actions: Mapped[str] = mapped_column(Text, nullable=False)
    #: The purposes the role may read material for, as a JSON array.
    allowed_data_purposes: Mapped[str] = mapped_column(Text, nullable=False)
    #: The provider-routing policy the role works under — a reference,
    #: not a model id and not an endpoint (ADR-0018 C14).
    provider_routing_policy: Mapped[str] = mapped_column(Text, nullable=False)
    #: The cost ceiling, when one is priced. **A null here is not
    #: unbounded** — the API reads it as *no real call is priced for
    #: this role yet*, which a FakeProvider run does not need.
    cost_budget: Mapped[float | None] = mapped_column(Float, nullable=True)
    #: The token ceiling, which a role always has.
    token_budget: Mapped[int] = mapped_column(Integer, nullable=False)
    #: The wall-clock ceiling of one invocation.
    timeout_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    #: How a failed invocation is retried — a policy's name.
    retry_policy: Mapped[str] = mapped_column(Text, nullable=False)
    #: What happens when the retries are spent — a policy's name.
    fallback_policy: Mapped[str] = mapped_column(Text, nullable=False)
    #: The conditions under which the role abstains, as a JSON array of
    #: named conditions. **An empty array is a role that never says
    #: "I do not know"**, and the schema refuses it.
    abstain_conditions: Mapped[str] = mapped_column(Text, nullable=False)
    #: The conditions under which the role hands the work to a person,
    #: as a JSON array of named conditions.
    escalation_conditions: Mapped[str] = mapped_column(Text, nullable=False)
    #: The prompt template's version. **The prompt is a field of the
    #: contract, and the least load-bearing one** — but it is on the
    #: contract, so a replay can name the words the role was given.
    prompt_template_version: Mapped[str] = mapped_column(Text, nullable=False)
    #: A reference to a model configuration in the configuration store.
    #: **Never a model id, never an endpoint** — the tree carries no
    #: supplier's name (ADR-0018 C14), and a swap of supplier is a
    #: change of the referenced configuration, not of the contract.
    model_config_ref: Mapped[str] = mapped_column(Text, nullable=False)
    #: When the contract was defined.
    defined_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        # **A contract binds from version one.** A version zero would be
        # a contract that was never in force.
        CheckConstraint(
            "role_version >= 1",
            name="agent_role_specs_a_contract_binds_from_version_one",
        ),
        # **A contract with nothing in it binds nobody.** Every text
        # field a reader needs is required, and SQLite's length()
        # counts the spaces a shrug is made of, so each check trims.
        CheckConstraint(
            "length(trim(objective)) > 0 AND length(trim(input_schema)) > 0"
            " AND length(trim(output_schema)) > 0"
            " AND length(trim(provider_routing_policy)) > 0"
            " AND length(trim(retry_policy)) > 0 AND length(trim(fallback_policy)) > 0"
            " AND length(trim(prompt_template_version)) > 0"
            " AND length(trim(model_config_ref)) > 0",
            name="agent_role_specs_a_contract_carries_its_terms",
        ),
        # **Every list column is a well-formed JSON array, and the lists
        # that cannot be empty are not.** The vocabulary of each list is
        # the API's to check; the schema's claim is only that these are
        # arrays a reader can iterate.
        CheckConstraint(
            "json_valid(allowed_capabilities) AND json_valid(forbidden_actions)"
            " AND json_valid(allowed_data_purposes) AND json_valid(abstain_conditions)"
            " AND json_valid(escalation_conditions)",
            name="agent_role_specs_list_columns_hold_json_arrays",
        ),
        CheckConstraint(
            "json_array_length(allowed_capabilities) > 0"
            " AND json_array_length(allowed_data_purposes) > 0"
            " AND json_array_length(abstain_conditions) > 0",
            name="agent_role_specs_a_role_may_work_read_for_a_purpose_and_abstain",
        ),
        # **A role always has a ceiling.** A token budget or a timeout
        # of zero or less is a ceiling that holds nothing.
        CheckConstraint(
            "token_budget > 0 AND timeout_seconds > 0",
            name="agent_role_specs_a_role_works_under_a_ceiling",
        ),
    )


class ArtifactLedgerEntryRow(Base):
    """One artifact a skill run recorded, with the bytes the digest is over.

    **The table is append-only by construction, not by convention.** A stage
    that runs twice adds a second row; nothing updates the first. ``by_stage``
    is therefore a query over the rows — the latest entry per stage — and not a
    second table that could disagree with history about what happened.

    **``payload`` holds the canonical JSON the digest was computed over**, the
    same bytes :meth:`labcairn.core.schema.LabCairnModel.json_canonical` emits.
    Storing the model's ordinary JSON instead would still parse, but it would
    make the stored bytes and the hashed bytes two different documents, and the
    read-time check would then be checking a re-serialisation rather than what
    was written. `digest_algorithm` is stored beside it for the same reason: a
    digest is only a check against another digest from the same algorithm, and
    a durable row outlives the release that wrote it.

    **``ledger_id`` is the unit of isolation.** The orchestrator is one ledger
    per run, so a database shared by several runs stores several ledgers; the
    column is what keeps their histories from being read as one. The default
    ledger id is for callers that have one ledger per database, which is the
    arrangement the persistence witnesses use.
    """

    __tablename__ = "artifact_ledger_entries"

    #: Local insertion order. Not an artifact identity and not exposed as one;
    #: it is what makes "oldest first" and "latest per stage" answerable after
    #: the process that wrote them is gone.
    entry_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ledger_id: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    stage: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Canonical JSON of the artifact, exactly the bytes ``artifact_digest``
    #: hashes. Text, not JSON: SQLite's JSON type is a string with a CHECK, and
    #: the value must round-trip byte-for-byte.
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    digest: Mapped[str] = mapped_column(String(64), nullable=False)
    digest_algorithm: Mapped[str] = mapped_column(String(64), nullable=False)
    #: ``NULL`` means the artifact was installed by ``adopt_artifact`` rather
    #: than produced by a stage. The difference is kept, not erased.
    produced_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        CheckConstraint(
            f"kind IN {sql_string_list(value.value for value in ArtifactKind)}",
            name="artifact_ledger_entry_kind_vocabulary",
        ),
        CheckConstraint(
            f"stage IN {sql_string_list(value.value for value in StageName)}",
            name="artifact_ledger_entry_stage_vocabulary",
        ),
        CheckConstraint(
            f"produced_by IS NULL OR produced_by IN "
            f"{sql_string_list(value.value for value in StageName)}",
            name="artifact_ledger_entry_producer_vocabulary",
        ),
        CheckConstraint("length(ledger_id) > 0", name="artifact_ledger_entry_ledger_id_present"),
        CheckConstraint("length(payload) > 0", name="artifact_ledger_entry_payload_present"),
        CheckConstraint("length(digest) = 64", name="artifact_ledger_entry_digest_length"),
        CheckConstraint(
            "length(digest_algorithm) > 0",
            name="artifact_ledger_entry_algorithm_present",
        ),
        # Reads are always one ledger in insertion order. The index makes the
        # scan ordered without a sort, and it is composite because a ledger id
        # alone would still make SQLite sort the entries.
        Index(
            "ix_artifact_ledger_entries_ledger",
            "ledger_id",
            "entry_id",
        ),
    )


class ReviewSuggestionRow(Base):
    """One suggestion the review loop holds for one opinion.

    **A suggestion is a record of what the model proposed, and never a
    decision.** ADR-0016's rule, made durable: the reviewer's verdict lives
    in :class:`ReviewDecisionRow`, under the same ``feedback_id``, and the
    two are never merged into one row — reading one must not read as the
    other.

    **The edit is stored verbatim in the seam's own vocabulary** — one whole
    plain run of one paragraph, addressed the way the reader addresses text —
    because that is the unit :func:`labcairn.editing.surgical_bytes` rewrites.
    A suggestion stored in any other shape would have to be translated before
    it could be applied, and a translation is a second place to lose the
    reviewer's meaning.
    """

    __tablename__ = "review_suggestions"

    #: The opinion this suggestion answers. One suggestion per opinion: a
    #: second insert under the same id refreshes the proposal, and the row
    #: the store holds is the proposal that stands.
    feedback_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("feedback_events.feedback_id", ondelete="CASCADE"),
        nullable=False,
        primary_key=True,
    )
    project_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
        nullable=False,
    )
    version_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_versions.version_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: The package part the edit is addressed into, e.g. ``word/document.xml``.
    part: Mapped[str] = mapped_column(String(500), nullable=False)
    #: The 1-based paragraph ordinal, in the reader's own numbering.
    paragraph: Mapped[int] = mapped_column(Integer, nullable=False)
    #: The whole run's text the seam would rewrite, and what replaces it.
    old_text: Mapped[str] = mapped_column(Text, nullable=False)
    new_text: Mapped[str] = mapped_column(Text, nullable=False)
    #: Who proposed it — a model id in the product's own spelling, or the
    #: operator handle of a person who drafted one. Recorded, never judged.
    author: Mapped[str] = mapped_column(String(200), nullable=False)
    #: ISO-8601 with an offset, the way ``w:date`` carries it. Never the
    #: wall clock: a suggestion stamped from the clock cannot be reproduced.
    proposed_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    #: **What the proposal rests on** — the evidence rows, the check log, or
    #: the person (ADR-0017 D5's definition of ``evidence_refs``, carried on
    #: the advice by ADR-0018 D3 and plan §6.2). The references are the
    #: chain's own opaque strings, so this column is a list of them and
    #: nothing interprets them here. Empty is a proposal standing on its own
    #: words with nothing cited — a state, not an omission.
    evidence_refs: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    #: **The model's own one-line reason for the replacement**, when the loop's
    #: prompt got one back — stored verbatim, never written by LabCairn.
    #: ``NULL`` is an honest absence: an answer that ignored the instruction
    #: has no grounds, and the desk draws nothing rather than an empty claim.
    grounds: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_review_suggestions_project", "project_id"),
        CheckConstraint(
            "length(feedback_id) > 0 AND length(project_id) > 0 AND length(version_id) > 0",
            name="review_suggestions_ids_present",
        ),
        CheckConstraint("paragraph >= 1", name="review_suggestions_paragraph_positive"),
        CheckConstraint(
            "length(part) > 0 AND length(author) > 0",
            name="review_suggestions_part_and_author_present",
        ),
    )


class ReviewDecisionRow(Base):
    """One person's verdict on one opinion's suggestion, made in the open.

    **The verdict is the reviewer's word, and the row is where it stands.**
    The primary key is the opinion's ``feedback_id``: a reviewer who revises
    their own verdict writes the row again, and the store holds the verdict
    that stands. The apply step reads the approved set from here — so the
    second read of a decision is the same decision, not a memory of the
    request that made it.

    **``decided_by`` is not stored because it is not variable**: every row
    here is a person's review, and the chain's word for that is ``user``.
    The reviewer's own handle is ``operator``, which is what the edge's
    acceptance and the manifest's decision entry carry.
    """

    __tablename__ = "review_decisions"

    #: The opinion this verdict is about — the same id the suggestion and
    #: the chain's comment carry.
    feedback_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("feedback_events.feedback_id", ondelete="CASCADE"),
        nullable=False,
        primary_key=True,
    )
    project_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
        nullable=False,
    )
    version_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_versions.version_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: ``accepted``, ``partly_accepted``, ``rejected`` or ``pending`` —
    #: the four statuses execution plan §4 names.
    verdict: Mapped[str] = mapped_column(String(32), nullable=False)
    #: The flag that turns an opinion into an explicit unresolved task,
    #: whatever the verdict was: the opinion asks for evidence the
    #: manuscript does not carry.
    needs_evidence: Mapped[bool] = mapped_column(Boolean, nullable=False)
    #: The reviewer's own handle. The chain's decider word is ``user`` for
    #: every row here, so it is not stored — one fact, one spelling.
    operator: Mapped[str] = mapped_column(String(200), nullable=False)
    decided_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_review_decisions_project", "project_id"),
        CheckConstraint(
            "verdict IN ('accepted', 'partly_accepted', 'rejected', 'pending')",
            name="review_decisions_verdict_vocabulary",
        ),
        CheckConstraint(
            "length(feedback_id) > 0 AND length(project_id) > 0 AND length(version_id) > 0",
            name="review_decisions_ids_present",
        ),
        CheckConstraint(
            "length(operator) > 0",
            name="review_decisions_operator_present",
        ),
    )


class TrajectoryIndexRow(Base):
    """One searchable entry of a paper's revision trajectory.

    **Phase 4 (P4-MS), first source.** The chain's four tables hold the
    facts of a revision round, and this index is the one place a learner
    can ask about them without joining the chain by hand: each row carries
    **what was said or changed, and where it came from** -- the advisor's
    comment with the text it was anchored to, or a tracked change with the
    comment it answered -- together with the version and locator the entry
    was read from, which is execution plan §8.2's rule that raw material
    enters the knowledge base with its provenance intact.

    **Two kinds of entry, and the vocabulary is closed**: ``comment`` and
    ``edit``. A comment entry names the feedback event it came from; an
    edit entry names the edit action and, behind it, the revision event
    the file recorded. The CHECK refuses an entry that names neither --
    an index row about nothing is a row nobody can check.

    **And the id is derived, so re-ingesting a project is the same rows.**
    The application layer hashes the project, the kind and the chain's own
    id; a second ingestion finds the rows that are already there, the same
    rule the feedback chain's derived ids apply to re-reading a manuscript.
    """

    __tablename__ = "trajectory_index_rows"

    #: Derived by the application layer from the project, the kind and the
    #: chain's own id. Re-ingesting the same trajectory is the same row.
    trajectory_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    project_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: ``comment`` or ``edit`` -- the closed vocabulary of what this entry
    #: holds. A comment entry is the advisor's words; an edit entry is a
    #: change and the comment it answered.
    entry_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    #: The comment this entry carries, or the comment an edit entry answers.
    feedback_id: Mapped[str | None] = mapped_column(
        Text, ForeignKey("feedback_events.feedback_id", ondelete="CASCADE"), nullable=True
    )
    #: The edit row behind an ``edit`` entry, when it is one.
    edit_action_id: Mapped[str | None] = mapped_column(
        Text, ForeignKey("edit_actions.edit_action_id", ondelete="CASCADE"), nullable=True
    )
    #: The revision event behind the edit, carried so the change's own
    #: address stays reachable without a join through the edit row.
    revision_event_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The manuscript version the entry's material was read from.
    version_id: Mapped[str] = mapped_column(
        Text, ForeignKey("paper_versions.version_id", ondelete="CASCADE"), nullable=False
    )
    #: The chain's own key for the issue, when a person has given one.
    issue_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The advisor's words, for a comment entry.
    comment_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The text the comment was anchored to, when its anchor resolved.
    anchor_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The 1-based paragraph the comment sits in, when the anchor carries it.
    anchor_paragraph: Mapped[int | None] = mapped_column(Integer, nullable=True)
    #: The judgement that answered the comment, as the response link spells
    #: it -- or ``None`` while nobody has judged. **A verdict nobody gave is
    #: never invented**: absence is the honest value.
    verdict: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: ``ins``, ``del``, ``moveFrom`` or ``moveTo`` -- what an edit entry did.
    change_kind: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The words the change inserted or deleted, for an edit entry.
    change_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The searchable digest: the comment and its anchor for a comment
    #: entry, the change and its comment for an edit entry. What
    #: ``trajectory_fts`` indexes.
    text_digest: Mapped[str] = mapped_column(Text, nullable=False)
    #: -- provenance ----------------------------------------------------- #
    #: The version the entry was read from, where in it, and the content
    #: hash that makes drift detectable. §8.2: raw material carries its
    #: source version and locator, or it is not raw material any more.
    source_version_id: Mapped[str] = mapped_column(Text, nullable=False)
    source_locator: Mapped[str] = mapped_column(Text, nullable=False)
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    #: When the entry was indexed.
    ingested_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_trajectory_index_project", "project_id"),
        CheckConstraint(
            "entry_kind IN ('comment', 'edit')",
            name="trajectory_index_entry_kind_vocabulary",
        ),
        CheckConstraint(
            "length(trajectory_id) > 0 AND length(project_id) > 0",
            name="trajectory_index_ids_present",
        ),
        CheckConstraint(
            "(entry_kind = 'comment' AND feedback_id IS NOT NULL) OR "
            "(entry_kind = 'edit' AND edit_action_id IS NOT NULL)",
            name="trajectory_index_entry_names_its_source",
        ),
        CheckConstraint(
            "length(trim(text_digest)) > 0",
            name="trajectory_index_digest_present",
        ),
        CheckConstraint(
            "length(source_version_id) > 0 AND length(source_locator) > 0",
            name="trajectory_index_provenance_present",
        ),
    )


class ModelSuggestionRunRow(Base):
    """One suggestion-loop run's account: what was asked, what it cost, what stopped.

    **A budget is only a budget if the spend is recorded.** G0 §5 bounds a
    real-model loop by requests and tokens, and the loop's own stop
    conditions bound it by consecutive failures and cancellation — but a
    ceiling over an unrecorded spend bounds nothing. This row is the
    account: one per run, written when the run finishes, carrying the mode
    (``real`` or ``substitute``), the model id, the counts, and the
    per-opinion request entries as JSON.

    **The entries are counts and class names, never text.** The request
    body a loop sends is desensitised, but desensitised is not published:
    the record names what happened (which opinion, which outcome, how
    long, how many tokens) and not what was said, which is the exchange
    event's own discipline carried to this table.
    """

    __tablename__ = "model_suggestion_runs"

    #: Caller-minted, so a run may be cited before it is finished and two
    #: runs of the same version stay distinct.
    run_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    project_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
        nullable=False,
    )
    version_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_versions.version_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: ``real`` or ``substitute``. **Both surfaces carry the mode** — this
    #: row and the suggestion rows' author — so no reader has to guess
    #: which model answered.
    mode: Mapped[str] = mapped_column(String(16), nullable=False)
    #: The model the transport names. A real run's id is the authorised
    #: model; a substitute run's is the substitute label.
    model_id: Mapped[str] = mapped_column(Text, nullable=False)
    #: LabCairn-issued transport calls, counted. Retries are separate
    #: calls and each is counted.
    requests_made: Mapped[int] = mapped_column(Integer, nullable=False)
    #: The loop's own estimate, named as an estimate: the transport seam
    #: returns text, not usage, so this is characters-over-four and never
    #: dressed up as a measured figure.
    tokens_estimated: Mapped[int] = mapped_column(Integer, nullable=False)
    #: Which stop condition fired: ``request_budget``, ``token_budget``,
    #: ``consecutive_failures``, ``cancelled`` — or ``None`` when the walk
    #: finished because the opinions ran out.
    stopped_reason: Mapped[str | None] = mapped_column(String(32), nullable=True)
    #: Opinions that received a stored suggestion.
    suggestions_recorded: Mapped[int] = mapped_column(Integer, nullable=False)
    #: Opinions the run skipped: unlocatable (no text or no anchored
    #: passage), unauthorised, or never reached because a stop fired first.
    opinions_skipped: Mapped[int] = mapped_column(Integer, nullable=False)
    #: One JSON array entry per transport call: the opinion's id, the
    #: outcome kind, the duration, the token estimate and a failure class
    #: name. No request text.
    requests_json: Mapped[list[dict[str, object]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    started_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    finished_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_model_suggestion_runs_project", "project_id"),
        CheckConstraint(
            "mode IN ('real', 'substitute')",
            name="model_suggestion_runs_mode_vocabulary",
        ),
        CheckConstraint(
            "requests_made >= 0 AND tokens_estimated >= 0 "
            "AND suggestions_recorded >= 0 AND opinions_skipped >= 0",
            name="model_suggestion_runs_counts_non_negative",
        ),
        CheckConstraint(
            "length(run_id) > 0 AND length(project_id) > 0 "
            "AND length(version_id) > 0 AND length(model_id) > 0",
            name="model_suggestion_runs_ids_present",
        ),
    )


class PptIndexRow(Base):
    """One searchable object of a PowerPoint deck.

    **Phase 4 (P4-MS), second source (execution plan §8.3).** A deck's
    titles, body paragraphs, speaker notes, table rows and picture names
    become rows that carry **what the object says and where it sits** -- the
    1-based slide number, the 1-based position within the slide and the
    object kind, which together are the address §8.5 asks a hit to point
    at, plus the source fingerprint the extraction recorded so a hit is
    checkable against the file it came from.

    **Five kinds of object, and the vocabulary is closed**: ``title``,
    ``body``, ``notes``, ``table`` and ``image``. A picture's text is its
    name -- the deck's own word for the object -- and the kind column is
    what keeps that distinction readable; a row whose kind is ``image`` and
    whose text is a description of the pixels would be a conclusion the
    bytes do not carry.

    **And the id is derived, so re-ingesting a deck is the same rows.**
    The application layer hashes the project, the source file's content
    hash and the object's own fingerprint; a second ingestion finds the
    rows that are already there, the same rule the trajectory index's
    derived ids apply to re-reading a trajectory.
    """

    __tablename__ = "ppt_index_rows"

    #: Derived by the application layer from the project, the source hash
    #: and the object's fingerprint. Re-ingesting the same deck is the same
    #: row.
    object_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    project_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: The content hash of the deck the object was read from. Two decks
    #: with the same words are two decks, and the hash is what says so.
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    #: The 1-based slide number -- the number a viewer shows -- and the
    #: 1-based position within the slide, in document order.
    slide_no: Mapped[int] = mapped_column(Integer, nullable=False)
    object_position: Mapped[int] = mapped_column(Integer, nullable=False)
    #: ``title``, ``body``, ``notes``, ``table`` or ``image`` -- the closed
    #: vocabulary of what this row holds.
    object_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    #: The object's own fingerprint, as the extraction recorded it.
    object_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    #: What the object says. Never empty: an object with no words is not a
    #: row, it is nothing.
    text: Mapped[str] = mapped_column(Text, nullable=False)
    #: The media part a picture references, resolved through the slide's
    #: relationships, or ``None`` for every other kind.
    media_target: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The structured locator, as JSON -- the ``PptxLocator``'s fields -- so
    #: a hit can hand back the address without re-deriving it.
    locator_json: Mapped[str] = mapped_column(Text, nullable=False)
    #: When the object was indexed.
    ingested_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_ppt_index_project", "project_id"),
        Index("ix_ppt_index_source", "source_sha256"),
        CheckConstraint(
            "object_kind IN ('title', 'body', 'notes', 'table', 'image')",
            name="ppt_index_object_kind_vocabulary",
        ),
        CheckConstraint(
            "slide_no >= 1 AND object_position >= 1",
            name="ppt_index_positions_positive",
        ),
        CheckConstraint(
            "length(object_id) > 0 AND length(project_id) > 0",
            name="ppt_index_ids_present",
        ),
        CheckConstraint(
            "length(trim(text)) > 0",
            name="ppt_index_text_present",
        ),
        CheckConstraint(
            "length(source_sha256) = 64 AND source_sha256 NOT GLOB '*[^0-9a-f]*'",
            name="ppt_index_source_sha256_well_formed",
        ),
        CheckConstraint(
            "length(trim(object_fingerprint)) > 0 AND length(trim(locator_json)) > 0",
            name="ppt_index_address_present",
        ),
    )


class MeetingIndexRow(Base):
    """One searchable record of meeting text.

    **Phase 4 (P4-MS), third source (execution plan §8.4).** Meeting
    material that already exists as text -- a transcript someone else
    produced (SRT, WebVTT) or notes someone organised by hand (TXT,
    Markdown) -- becomes rows that carry **what the record says and where
    it sits**: the 1-based record index within the file, the container's
    timestamp when the record has one, and the record's shape (a
    transcript ``entry`` or an organised ``paragraph``), plus the source
    fingerprint the extraction recorded so a hit is checkable against the
    file it came from. Together those are the address §8.5 asks a hit to
    point at.

    **Two shapes of record, and the vocabulary is closed**: ``entry`` and
    ``paragraph``. An entry is timed -- the container's own timestamp
    spelling -- and a paragraph is not: a paragraph has no time, and
    inventing one would be a conclusion the bytes do not carry. Both
    halves of that sentence are CHECK constraints, so a row that claims a
    paragraph with a timestamp is a row the store refuses.

    **And the id is derived, so re-ingesting a file is the same rows.**
    The application layer hashes the project, the source file's content
    hash and the record's own fingerprint; a second ingestion finds the
    rows that are already there, the same rule the deck index's derived
    ids apply to re-reading a deck.
    """

    __tablename__ = "meeting_index_rows"

    #: Derived by the application layer from the project, the source hash
    #: and the record's fingerprint. Re-ingesting the same file is the
    #: same row.
    record_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    project_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: The content hash of the file the record was read from. Two files
    #: with the same words are two files, and the hash is what says so.
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    #: ``entry`` (a timestamped transcript cue) or ``paragraph`` (a block
    #: of manually organised text) -- the closed vocabulary of what this
    #: row holds.
    record_format: Mapped[str] = mapped_column(String(16), nullable=False)
    #: The record's 1-based index within the file -- the cue's order in
    #: the transcript, or the paragraph's order in the notes.
    record_index: Mapped[int] = mapped_column(Integer, nullable=False)
    #: The container's timestamp for a transcript entry, as the file
    #: spells it, or ``None`` for a paragraph.
    timestamp_label: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The record's own fingerprint, as the extraction recorded it.
    record_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    #: What the record says. Never empty: a record with no words is not a
    #: row, it is nothing.
    text: Mapped[str] = mapped_column(Text, nullable=False)
    #: The structured locator, as JSON -- the ``MeetingTextLocator``'s
    #: fields -- so a hit can hand back the address without re-deriving it.
    locator_json: Mapped[str] = mapped_column(Text, nullable=False)
    #: When the record was indexed.
    ingested_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("ix_meeting_index_project", "project_id"),
        Index("ix_meeting_index_source", "source_sha256"),
        CheckConstraint(
            "record_format IN ('entry', 'paragraph')",
            name="meeting_index_format_vocabulary",
        ),
        CheckConstraint(
            "record_index >= 1",
            name="meeting_index_positions_positive",
        ),
        CheckConstraint(
            "record_format != 'entry' OR timestamp_label IS NOT NULL",
            name="meeting_index_entry_is_timed",
        ),
        CheckConstraint(
            "record_format != 'paragraph' OR timestamp_label IS NULL",
            name="meeting_index_paragraph_is_untimed",
        ),
        CheckConstraint(
            "length(record_id) > 0 AND length(project_id) > 0",
            name="meeting_index_ids_present",
        ),
        CheckConstraint(
            "length(trim(text)) > 0",
            name="meeting_index_text_present",
        ),
        CheckConstraint(
            "length(source_sha256) = 64 AND source_sha256 NOT GLOB '*[^0-9a-f]*'",
            name="meeting_index_source_sha256_well_formed",
        ),
        CheckConstraint(
            "length(trim(record_fingerprint)) > 0 AND length(trim(locator_json)) > 0",
            name="meeting_index_address_present",
        ),
    )


class PilotIssueRow(Base):
    """One problem the pilot's team recorded, in the system's own record.

    **Phase 4 (P4-PILOT §9.4).** The real trial records each problem twice:
    once in the unified feedback form (the subjective experience, the
    description, the improvement suggestion) and once here, in the system
    -- the row the form's line points at. The row carries what the trial's
    evaluation reads: the task, the version, the opinion it concerns, the
    operation step it happened at, the error the user saw, how long the
    step took and how often it was retried, plus the severity and the
    type the team tagged it with.

    **The vocabularies are closed.** Severity is ``blocker``, ``serious``,
    ``minor`` or ``suggestion``; type is ``function``, ``interface``,
    ``performance``, ``model`` or ``documentation``. Both are the plan's
    §9.4 closed vocabularies, in this repository's English (execution plan
    §9.4, read 2026-11-25). A tag outside either is a tag nobody can
    group the trial's findings by, so the vocabulary is a constraint on
    the row and not a convention on the writer.

    **The status is the team's word, moved along its states.** A row is
    ``open`` when recorded, ``confirmed`` when a second person has seen
    it, and then ``fixed`` -- naming the version that fixed it -- or
    ``wontfix`` with a reason. The application layer moves the row along
    those states; a caller that set it outright could skip the
    confirmation the record says happened.
    """

    __tablename__ = "pilot_issues"

    #: Caller-minted, so a problem may be cited the moment it is seen.
    issue_id: Mapped[str] = mapped_column(Text, nullable=False, primary_key=True)
    project_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: What the problem is about. All three may be unknown at the moment of
    #: recording -- a login failure names no version -- and None is a fact
    #: the row keeps rather than a blank it papers over.
    task_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    version_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    feedback_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The operation step the problem happened at, e.g. ``apply``,
    #: ``export``, ``suggest``.
    step: Mapped[str] = mapped_column(String(100), nullable=False)
    #: What the user saw, in their own words, verbatim.
    error_text: Mapped[str] = mapped_column(Text, nullable=False)
    #: How long the step took, in seconds, and how often it was retried --
    #: the trial's efficiency readings (execution plan §9.3).
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    retry_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    #: §9.4's two closed vocabularies.
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    category: Mapped[str] = mapped_column(String(16), nullable=False)
    #: Who saw the problem, and when they said so.
    reported_by: Mapped[str] = mapped_column(Text, nullable=False)
    reported_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    #: The team's word on the problem, moved along the four states by the
    #: application layer, not set by a caller.
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
    #: A fixed issue names the version that fixed it and, when the fix needs
    #: watching, what the regression watch is.
    fix_version: Mapped[str | None] = mapped_column(Text, nullable=True)
    regression_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("ix_pilot_issues_project", "project_id"),
        Index("ix_pilot_issues_status", "status"),
        CheckConstraint(
            "severity IN ('blocker', 'serious', 'minor', 'suggestion')",
            name="pilot_issues_severity_vocabulary",
        ),
        CheckConstraint(
            "category IN ('function', 'interface', 'performance', 'model', 'documentation')",
            name="pilot_issues_category_vocabulary",
        ),
        CheckConstraint(
            "status IN ('open', 'confirmed', 'fixed', 'wontfix')",
            name="pilot_issues_status_vocabulary",
        ),
        CheckConstraint(
            "length(issue_id) > 0 AND length(project_id) > 0 "
            "AND length(step) > 0 AND length(reported_by) > 0",
            name="pilot_issues_ids_present",
        ),
        CheckConstraint(
            "retry_count IS NULL OR retry_count >= 0",
            name="pilot_issues_retry_non_negative",
        ),
    )


class ProbeRecordRow(Base):
    """One probe record: what one probe session observed of one endpoint.

    **ADR-0002's promise, made durable.** ADR-0002 §Contracts says probe
    results "are cached per ``(endpoint, model, protocol)`` in SQLite with a
    timestamp and are invalidated by a protocol or endpoint change". Until
    this revision the only cache was a dict in memory that no product code
    read, so a probe result was a thing a document could record and the
    product could not: ``doctor`` reported every capability as unverified
    however many times the endpoint had actually been asked.

    **The key is the identity of the observation, and the endpoint in it is
    opaque.** The endpoint is a fingerprint rather than a URL, because a URL
    can carry a credential in its query string and this row is meant to be
    readable, reportable and shareable. The unique constraint is what makes
    "invalidated by a protocol or endpoint change" true rather than merely
    intended: a record for a different protocol is a *different row*, not a
    row that overwrites this one, so the two coexist and neither claims to
    speak for the other.

    **The row holds class names, never text.** The evidence strings are
    LabCairn-authored one-liners -- an exception's class name, or a fixed
    phrase -- and never an exception message, which may echo a credential.
    The outcomes and the capabilities probed are closed vocabularies written
    into JSON, because a probe record that could hold an arbitrary string
    would be a place a secret could be put.
    """

    __tablename__ = "probe_records"

    #: Row identity, table-wide, and never the record's identity: the key
    #: below is that. See :mod:`labcairn.db.base` on the two being different.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    #: The opaque endpoint key -- a ``sha256`` hex digest, 64 characters.
    endpoint_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    #: The model that was probed.
    model: Mapped[str] = mapped_column(String(255), nullable=False)
    #: The protocol it was probed over.
    protocol: Mapped[str] = mapped_column(String(64), nullable=False)
    #: Capability value -> outcome value. The four capabilities and the
    #: four outcomes are closed vocabularies.
    outcomes: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    #: Capability value -> the LabCairn-authored one-liner that explains it.
    evidence: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    #: The capabilities a request was actually issued for. A capability absent
    #: from here was never asked about, which is not the same as having
    #: failed.
    probes_run: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    #: When the probe ran. The record's timestamp, and UTC.
    observed_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "endpoint_fingerprint",
            "model",
            "protocol",
            name="uq_probe_records_key",
        ),
        CheckConstraint(
            "length(endpoint_fingerprint) > 0 AND length(model) > 0 AND length(protocol) > 0",
            name="probe_records_key_present",
        ),
    )


# --------------------------------------------------------------------------- #
# the home workbench's conversations
# --------------------------------------------------------------------------- #


class ConversationRow(Base):
    """One conversation the reader holds with their own agent, about one project.

    **A conversation is an address, not a transcript.** The row names the
    project it is bound to and when it was opened and last spoken in; its
    turns live in :class:`ConversationMessageRow`, one row per turn. A listing
    that carried a turn would carry prose, and the home's conversation list is
    drawn from addresses, counts and timestamps.

    **The binding is to a project, not to a Task.** The agent speaks about the
    material of the project the conversation names; the task binding is the
    top bar's, and the design deliberately keeps the two apart. A conversation
    whose project the store no longer holds is deleted with the project: a
    thread that outlived its subject would be a thread about nothing.
    """

    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    #: Caller-minted identity, so a conversation may be cited from an earlier
    #: request and identity cannot depend on insertion order.
    conversation_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    project_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: A short label the reader gave the thread. ``None`` means the surface
    #: names it by the project's title, which is derived rather than stored.
    title: Mapped[str | None] = mapped_column(String(300), nullable=True)
    #: The registry id the reader chose when opening the thread. The turn
    #: that first uses a model records it in the registration table; this
    #: field keeps the opening choice even before a turn is sent.
    model_id: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        CheckConstraint("length(conversation_id) > 0", name="conversations_id_present"),
        Index("ix_conversations_project", "project_id"),
    )


class ConversationModelRegistrationRow(Base):
    """One model a conversation registered, once per distinct id.

    **A registration belongs to the conversation, not to the turn.** The turn
    that first used the model is named here so a reader can trace where the
    choice came from; a later turn on the same model references this row and
    writes nothing. The conversation's current model is the most recently
    registered row, so a switch adds one row and changes what the read says
    without a second pointer that could disagree with the history.
    """

    __tablename__ = "conversation_model_registrations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("conversations.conversation_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: The registry id the reader chose.
    model_id: Mapped[str] = mapped_column(String(300), nullable=False)
    #: The protocol the registry resolved for it, e.g. ``anthropic``.
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    #: The provider's own model name, as the registry resolved it.
    provider_model: Mapped[str] = mapped_column(String(300), nullable=False)
    #: The first turn that used this model in this conversation.
    registering_turn_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("conversation_messages.message_id", ondelete="CASCADE"),
        nullable=False,
    )
    registered_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "conversation_id", "model_id", name="conversation_model_registration_unique"
        ),
        CheckConstraint(
            "length(model_id) > 0 AND length(provider) > 0 AND length(provider_model) > 0",
            name="conversation_model_registration_fields_present",
        ),
        Index("ix_conversation_model_registrations_conversation", "conversation_id"),
    )


class ConversationMessageRow(Base):
    """One turn of a conversation: the reader's words, or the agent's.

    **The prose lives here and nowhere in the repository's records.** The
    store is the workspace's own database, outside the checkout; a record
    committed to the tree names a conversation by its ids, counts and
    timestamps and never repeats what either side said.

    **``seq`` is the order, and ``role`` is a closed vocabulary.** A turn's
    position is per-conversation and contiguous, so re-reading a thread
    returns the same order it was written in; the role is ``reader`` or
    ``agent`` because the conversation has exactly two speakers.

    ``kind`` says what a turn is: ``text`` is ordinary speech, and
    ``proposal`` is the agent's draft for a comment, which the reader sends
    to the review desk through the existing suggestion route. A proposal is
    a record of what was drafted, not a decision; nothing here applies.
    """

    __tablename__ = "conversation_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    message_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    conversation_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("conversations.conversation_id", ondelete="CASCADE"),
        nullable=False,
    )
    #: 1-based position within the conversation.
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    #: The turn's prose. Nullable because a turn may be a count or a marker
    #: rather than speech; a non-null row holds what was said.
    text: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The registry id the reader chose for this turn. ``None`` means no choice
    #: was carried: the turn predates the picker or the request omitted it.
    model_id: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        UniqueConstraint("conversation_id", "seq", name="conversation_messages_seq_unique"),
        CheckConstraint("length(message_id) > 0", name="conversation_messages_id_present"),
        CheckConstraint("seq > 0", name="conversation_messages_seq_positive"),
        CheckConstraint(
            "role IN ('reader', 'agent')",
            name="conversation_messages_role_vocabulary",
        ),
        CheckConstraint(
            "kind IN ('text', 'proposal')",
            name="conversation_messages_kind_vocabulary",
        ),
        Index("ix_conversation_messages_conversation", "conversation_id"),
    )


# --------------------------------------------------------------------------- #
# the multi-project home's workspaces
# --------------------------------------------------------------------------- #


class WorkspaceRow(Base):
    """One workspace of one organization: a row and a directory.

    **A workspace is an organizational boundary, not a second tenant.**
    Two organizations never share a store; two workspaces in one
    organization share the organization's accounts, Skills and store file,
    and each holds its own projects, conversations and material directory.
    ``owner_account_id`` and ``organization_id`` are **informational** — the
    account that created the row and the organization it was created for —
    and neither is an access rule: the store is already the organization's
    own file (D5), so a read of the store is organization-scoped by
    construction, and sharing inside the organization is organization-wide
    (D2, 2026-12-14). They are plain text rather than foreign keys because a
    local-first store has no ``organizations`` row and the hosted seam writes
    its own organization row *after* the migration has run, so a key would
    be unsatisfiable on the path that creates the first workspace.

    **``root_dir`` is the workspace's directory, relative to the
    organization's own directory.** The default workspace keeps the
    directory the seam already resolves — ``workspace`` — so the material
    does not move; every later workspace records ``workspaces/<id>`` and its
    directory is created on demand. A rollback reads the column rather than
    guessing which directory may be removed.

    **``workspace_id`` is a caller-minted id like a project's**, for the
    same reason: identity cannot depend on insertion order, and a row may
    be cited from an earlier run.
    """

    __tablename__ = "workspaces"

    #: Row identity, table-wide, never the record's identity.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    #: Caller-minted identity, so a workspace may be cited from an earlier
    #: run and identity cannot depend on insertion order.
    workspace_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    #: The organization this workspace was created for. Informational — see
    #: the class docstring.
    organization_id: Mapped[str] = mapped_column(Text, nullable=False)
    #: The account that created the workspace. ``None`` when a local-first
    #: workspace or a migration backfills one, because neither act is
    #: performed by an account. Informational, not an access rule.
    owner_account_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The label the home draws the workspace's group heading with.
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    #: The workspace's directory, relative to the organization's own
    #: directory. The default workspace keeps ``workspace``; a later one
    #: records ``workspaces/<id>``.
    root_dir: Mapped[str] = mapped_column(Text, nullable=False)
    #: The task this workspace's revision work is about, as design §4.4
    #: binds the frame. ``None`` is a workspace whose revision work has not
    #: started — the design's own reading of a workspace with no current
    #: task — and every row written before revision 0046 carries it.
    current_task_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "length(workspace_id) > 0 AND length(title) > 0 AND length(root_dir) > 0",
            name="workspaces_key_present",
        ),
    )
