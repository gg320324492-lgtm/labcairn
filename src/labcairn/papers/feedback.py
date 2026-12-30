"""The feedback row: a comment found in a manuscript, with both addresses.

**What a feedback event is.** *A comment that a person wrote.* Not a claim
about the manuscript — a fact about the file's history, made by somebody.
That is why the chain has a table of its own rather than borrowing the
evidence ledger's vocabulary: a comment is not citable, and putting one
into the same denominator as a verified number would be a kind of lie.

**Two addresses, because two questions.** ``comment_locator`` names the
comment element in ``word/comments.xml`` — *what was written* — and the
anchor names the place in the body — *where it was written about*. A row
that kept only one would answer only one of them.

**And the anchor's offsets are into the baseline's text**, which is the
manuscript as it read *before* the revisions. The row therefore carries
the anchored text and its hash: the text and the offsets agree by
construction, and the hash is what makes a drifted anchor detectable.

**A comment that cannot be placed is still written.** Its body, its
author and the reason it could not be placed are all recorded, because a
comment the reader could not place is a comment a person still wrote.

**And a comment anchored on a place, not on words, is still written.** A
range that closes where it opens covers a position; the reader reports
it as unknown with the position named as its reason, and the row carries
the comment's body. What no row may claim is a resolved passage whose
integrity value hashes nothing: the door refuses that claim, and
``anchor_state`` never calls an empty one fresh.

**And a model may not write one.** A row read out of the file is
``observed`` and carries the locator the reader read. A row nobody read
is a candidate, and the chain refuses to let a candidate wear the
advisor's words.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Final

from sqlalchemy import select

from labcairn.application import consent
from labcairn.application.context import ApplicationContext
from labcairn.application.refusal import chain_refused
from labcairn.db.models import FeedbackEventRow, PaperVersionRow
from labcairn.material.ooxml import read_document
from labcairn.papers.chain import (
    ChainRefusal,
    feedback_row,
    material_relative_path,
    material_source,
    project_row,
    project_version_rows,
    version_row,
)
from labcairn.runtime.trajectory import emit_feedback_recorded
from labcairn.security.capabilities import MAX_SOURCE_READ_BYTES, CapabilityId
from labcairn.security.paths import CanonicalPath
from labcairn.sources.locators import DocxLocator

#: The ceiling on a manuscript this operation will read — **the registry's
#: ceiling, not a second one.** This is
#: :data:`labcairn.security.capabilities.MAX_SOURCE_READ_BYTES`, named here
#: because this module measures the file before reading it and because it is the
#: bound this module puts into the ``source.read`` approval it asks for; the two
#: roles are the same number and one definition.
#:
#: **A ceiling, and not a hope**: the file's size is measured before the bytes
#: are read, so a file that is too large is refused rather than read and then
#: refused. The bound is measured on the file, not trusted from a caller.
#:
#: **Why 96 MB, measured 2026-11-03**: the third pilot's late drafts are 71.4 MB
#: — the figures are embedded at full resolution — and the 64 MB ceiling refused
#: seven versions of one real manuscript, including the final English one.
#: The number is anchored to that measurement; raising it is a re-measurement,
#: not an edit, and it must stay inside the ``source.read`` argument model's
#: bound or every manuscript approval is refused at consent time.
#: ``tests/test_workspace_boundaries.py`` holds both.
MAX_MANUSCRIPT_BYTES: Final = MAX_SOURCE_READ_BYTES

#: The grades a feedback row may carry.
#:
#: **``observed`` is what the reader writes** and it is the only grade
#: this module produces. ``inferred`` and ``human_verified`` are the
#: other two of ADR-0014 D2's levels, and the schema knows them — but a
#: comment is a fact about a file, so only the reader may write one.
FEEDBACK_GRADES: frozenset[str] = frozenset({"observed", "inferred", "human_verified"})


@dataclass(frozen=True, slots=True)
class FeedbackEvent:
    """One comment, as the chain records it.

    **A fact about a file, and never a claim about the manuscript.** Every
    field here is something the reader saw or something the reader could
    not see — and "could not see" is recorded as an unknown with a reason,
    never as a guess.
    """

    feedback_id: str
    project_id: str
    version_id: str
    #: The comment's own address, or ``None`` on a row nobody read.
    comment_locator: DocxLocator | None
    anchor_paragraph: int | None
    #: The anchored range in the paragraph's baseline text. A position
    #: anchor keeps its offset -- ``start`` and ``end`` are the same
    #: number -- because the place the comment sits at is a fact the file
    #: records, and the third anchor status exists to keep it.
    anchor_start: int | None
    anchor_end: int | None
    #: ``"resolved"``, ``"unknown"`` or ``"position"``.
    anchor_status: str
    #: Why the anchor is unknown, or ``None`` when it resolved or was
    #: placed on a position.
    anchor_reason: str | None
    #: The text the anchor covers, in the baseline. ``None`` when the
    #: anchor covers no text -- a row the reader could not place, or one
    #: placed on a position. The digest of the empty string is never a
    #: substitute: a row that covers no text carries no digest either.
    anchor_text: str | None
    #: The hash of that text, or ``None`` when there is no text to hash.
    anchor_text_sha256: str | None
    comment_text: str
    comment_text_sha256: str
    author: str | None
    author_unknown_reason: str | None
    commented_at: datetime | None
    date_unknown_reason: str | None
    grade: str
    issue_key: str | None


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


#: The digest of the empty string, which rows written while the schema
#: forced a digest onto every anchor carry as the integrity value of no
#: text. The third anchor status made ``NULL`` the spelling of that fact;
#: a comparison that spelled the one fact two ways would call one thing
#: two names, so both spellings read as "no text" here.
_EMPTY_TEXT_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def _text_of(digest: str | None) -> str | None:
    """The anchored text a stored digest stands for, or ``None`` for none.

    **Rows before and after the third status spell "no text" differently,
    and a re-recording compares them as what they are.** A row whose anchor
    covers no text carries no digest now, and the rows already written carry
    the digest of the empty string; both mean no anchored text, so both
    read as ``None`` here, and re-recording a position or an unknown anchor
    that has not moved is the same row it always was.
    """
    return None if not digest or digest == _EMPTY_TEXT_SHA256 else digest


def _feedback_id(version_id: str, comment_id: str) -> str:
    """The id of the comment *comment_id* in the version *version_id*.

    **Derived, so recording the same comment twice is the same row.**
    The reader's own comment id is only unique inside one document, so
    the version is part of the key — and two rounds of the same manuscript
    hold two different comments with the same id.
    """
    digest = hashlib.sha256(f"{version_id}\x00{comment_id}".encode()).hexdigest()
    return f"fb-{digest[:16]}"


def _locator_json(locator: DocxLocator) -> str:
    """The locator as canonical JSON.

    **Canonical, so two readings of the same address produce the same
    bytes** — and so a row can be compared with another row without
    asking how each was spelled.
    """
    return json.dumps(locator.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))


def _locator_from_json(raw: str | None) -> DocxLocator | None:
    """The locator a row carries, or ``None`` when it carries none."""
    if raw is None:
        return None
    return DocxLocator.model_validate(json.loads(raw))


def _comment_order(locator: DocxLocator | None) -> tuple[int, ...]:
    """The comment's own position in ``word/comments.xml``, for ties.

    An anchored comment is ordered by its anchor paragraph and offset; two
    comments on the same place still have the file's own order. The element
    path's numeric steps are compared as numbers, in a nested tuple, so the
    path never competes with a row index.
    """
    if locator is None or locator.part != "word/comments.xml":
        return (1,)
    digits = tuple(int(part) for part in re.findall(r"\[(\d+)\]", locator.element_path))
    return (0, *digits)


def _event_reading_order(event: FeedbackEvent) -> tuple[int, int, int, tuple[int, ...], str]:
    """Where one feedback event stands in the manuscript's reading order.

    **Anchor paragraph first, then offset, then the comment's own order.**
    The database row id is derived from the version and the comment id, so
    sorting by it is hash order, not document order; the stored anchor and
    locator carry the document's order and are re-derived here. An opinion
    with no anchor still has a place in ``comments.xml`` and sorts after
    the anchored opinions by that position.
    """
    paragraph = event.anchor_paragraph
    start = event.anchor_start
    return (
        0 if paragraph is not None else 1,
        paragraph if paragraph is not None else -1,
        start if start is not None else -1,
        _comment_order(event.comment_locator),
        event.feedback_id,
    )


def event_from_row(row: FeedbackEventRow) -> FeedbackEvent:
    """The record a row is.

    **Public, because the response listing names the comments it found.**
    A listing that reported a row where the rest of the layer reports a
    record would be a listing that could not be compared with anything.
    """
    return FeedbackEvent(
        feedback_id=row.feedback_id,
        project_id=row.project_id,
        version_id=row.version_id,
        comment_locator=_locator_from_json(row.comment_locator),
        anchor_paragraph=row.anchor_paragraph,
        anchor_start=row.anchor_start,
        anchor_end=row.anchor_end,
        anchor_status=row.anchor_status,
        anchor_reason=row.anchor_reason,
        anchor_text=row.anchor_text,
        anchor_text_sha256=row.anchor_text_sha256,
        comment_text=row.comment_text,
        comment_text_sha256=row.comment_text_sha256,
        author=row.author,
        author_unknown_reason=row.author_unknown_reason,
        commented_at=row.commented_at,
        date_unknown_reason=row.date_unknown_reason,
        grade=row.grade,
        issue_key=row.issue_key,
    )


def _require_version(
    context: ApplicationContext, project_id: str, version_id: str
) -> PaperVersionRow:
    """The version the comment was written against, or a refusal.

    :raises ApplicationRefusedError: no such version, or no such project.
    """
    session = context.store.session
    if project_row(session, project_id) is None:
        raise chain_refused(
            ChainRefusal.PROJECT_NOT_FOUND,
            f"the store holds no paper project with the id {project_id!r}. A comment "
            "belongs to a manuscript, and a comment about a manuscript nobody holds is "
            "a comment about nothing.",
        )
    version = version_row(session, version_id)
    if version is None:
        raise chain_refused(
            ChainRefusal.VERSION_NOT_FOUND,
            f"the store holds no manuscript version with the id {version_id!r}. A "
            "feedback row names the version it was written against, because a comment "
            "that names no manuscript state cannot be said to have been answered by "
            "any change: there is no 'before' to have been answered against.",
        )
    if version.project_id != project_id:
        raise chain_refused(
            ChainRefusal.VERSION_NOT_FOUND,
            f"the manuscript version {version_id!r} belongs to the project "
            f"{version.project_id!r}, not to {project_id!r}. A comment is recorded "
            "against the project its manuscript belongs to.",
        )
    return version


def _material_of(context: ApplicationContext, version_id: str) -> CanonicalPath:
    """The material a version was made from, as a resource.

    :raises ApplicationRefusedError: the version names material the ledger
        does not hold, or the path is not admitted into the workspace.
    """
    relative_path = material_relative_path(context.store.session, version_id)
    if relative_path is None:
        raise chain_refused(
            ChainRefusal.SOURCE_NOT_FOUND,
            f"the manuscript version {version_id!r} names material the ledger does "
            "not hold. A chain that points at a file nobody has is a chain about "
            "nothing.",
        )
    return context.resource_for(relative_path)


def _read_material(
    context: ApplicationContext,
    version_id: str,
    *,
    resource: CanonicalPath | None = None,
) -> bytes:
    """The bytes of the manuscript a version was made from.

    **And the bytes are checked against the version's own hash.** The
    version names a manuscript, and a manuscript whose bytes have changed
    under the name is not the one the coordinates would name. A caller that
    already resolved the resource passes it so the same path is not
    canonicalised twice.
    """
    if resource is None:
        resource = _material_of(context, version_id)
    try:
        size = resource.real_path.stat().st_size
    except OSError as error:
        raise chain_refused(
            ChainRefusal.MATERIAL_UNREADABLE,
            f"the manuscript {resource.resolved_key!r} could not be read: {error}. "
            "Unreadable is not the same as empty: a comment in a file nobody can open "
            "is not a comment the chain can claim to have found.",
        ) from error
    if size > MAX_MANUSCRIPT_BYTES:
        raise chain_refused(
            ChainRefusal.MATERIAL_UNREADABLE,
            f"the manuscript {resource.resolved_key!r} is {size} bytes, and this "
            f"operation reads at most {MAX_MANUSCRIPT_BYTES}. The file is measured "
            "before it is read, so a manuscript too large to read is refused rather "
            "than read and then refused.",
        )
    try:
        data = resource.real_path.read_bytes()
    except OSError as error:
        raise chain_refused(
            ChainRefusal.MATERIAL_UNREADABLE,
            f"the manuscript {resource.resolved_key!r} could not be read: {error}. "
            "Unreadable is not the same as empty.",
        ) from error
    source = material_source(context.store.session, version_id)
    assert source is not None  # the material was resolved above
    if _sha256_bytes(data) != source.content_sha256:
        raise chain_refused(
            ChainRefusal.MATERIAL_DRIFTED,
            f"the bytes now at {resource.resolved_key!r} are not the bytes the "
            f"version {version_id!r} was made from. The version names a manuscript, "
            "and a manuscript that has changed under the name is not the one the "
            "coordinates would name; nothing was recorded against it.",
        )
    return data


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def record_feedback(
    context: ApplicationContext,
    *,
    project_id: str,
    version_id: str,
    now: datetime,
) -> tuple[FeedbackEvent, ...]:
    """Read the manuscript a version was made from, and record its comments.

    **One row per comment, including the ones that cannot be placed.** A
    comment the reader could not anchor is still a comment a person wrote,
    and it is recorded with its body, its author and the reason its
    anchor is unknown.

    **And recording the same version twice is the same rows.** The ids are
    derived from the version and the comment's own id, so a second reading
    of the same bytes finds the rows that are already there. **A row
    whose anchor no longer matches is a stale anchor, and it is refused
    rather than silently re-pointed** — the manuscript's bytes changed
    under the anchor, and re-pointing it would make the record say
    something the file does not say.

    :raises ApplicationRefusedError: the project or the version is not
        there; the material is missing, unreadable or drifted; the policy
        denied reading it; or an anchor is stale.
    """
    session = context.store.session
    _require_version(context, project_id, version_id)
    resource = _material_of(context, version_id)
    consent.evaluate(
        context,
        capability=CapabilityId.SOURCE_READ,
        arguments={"max_bytes": MAX_MANUSCRIPT_BYTES},
        resource=resource,
    )
    data = _read_material(context, version_id)
    document = read_document(data)

    recorded: list[FeedbackEvent] = []
    new_rows: list[FeedbackEventRow] = []
    for event in document.comments:
        anchor = event.anchor
        row_id = _feedback_id(version_id, event.comment_id)
        anchor_text = anchor.text
        # **A row whose anchor covers no text carries no digest.** A
        # position and an unknown anchor have no passage whose sameness a
        # digest could guard, so their digest is ``None`` -- the spelling
        # the third anchor status made legal -- and never the digest of
        # the empty string, which is the value that reads as an integrity
        # check and guards nothing.
        anchor_hash = None if anchor_text is None else _sha256(anchor_text)
        if anchor.status == "resolved" and not anchor_text:
            # **A resolved anchor covers words, or it is not resolved.** A
            # range that closes where it opens is a position, and the
            # reader reports it as one; a resolved claim that carries no
            # text would store the digest of the empty string as the
            # integrity value of an anchored passage — the claim a null
            # anchor passes an integrity check with. The comment is not
            # lost: its body is in the file, and a reader that names the
            # claim truthfully has this row stored.
            raise chain_refused(
                ChainRefusal.ANCHOR_RESOLVED_WITHOUT_TEXT,
                f"the reader resolved an anchor for the comment {event.comment_id!r} "
                "that covers no words: its range closes where it opens. A resolved "
                "anchor claims the passage was found, and a passage of no words was "
                "not found; the row is refused rather than stored with the digest of "
                "the empty string as its integrity value. The comment itself is a "
                "comment a person wrote — a reader that reports the anchor as a "
                "position, with the place it names, has this comment recorded.",
            )
        existing = feedback_row(session, row_id)
        if existing is not None:
            if _text_of(existing.anchor_text_sha256) != _text_of(anchor_hash):
                raise chain_refused(
                    ChainRefusal.ANCHOR_STALE,
                    f"the feedback {row_id!r} was recorded against text hashing to "
                    f"{existing.anchor_text_sha256}, and the manuscript now reads "
                    f"differently. The anchor is stale, and a stale anchor is "
                    "reported as stale rather than silently re-pointed.",
                )
            recorded.append(event_from_row(existing))
            continue
        row = FeedbackEventRow(
            feedback_id=row_id,
            project_id=project_id,
            version_id=version_id,
            comment_locator=_locator_json(event.locator),
            anchor_paragraph=anchor.paragraph,
            anchor_start=anchor.start,
            anchor_end=anchor.end,
            anchor_status=anchor.status,
            anchor_reason=anchor.reason,
            anchor_text=anchor_text,
            anchor_text_sha256=anchor_hash,
            comment_text=event.text,
            comment_text_sha256=event.text_sha256,
            author=event.author,
            author_unknown_reason=(
                None if event.author is not None else "the comment records no author"
            ),
            commented_at=event.date,
            date_unknown_reason=(None if event.date is not None else "the comment records no date"),
            grade="observed",
            issue_key=None,
            created_at=now,
        )
        session.add(row)
        new_rows.append(row)
        recorded.append(event_from_row(row))
    if new_rows:
        # **The row and the event land together.** The chain is replayable
        # from the stream, and a row written without its event would be a
        # link the stream cannot show. The unit is one transaction: if the
        # event cannot be written, the rows are rolled back rather than
        # left as records nobody can replay.
        with context.store.unit(context.task_id) as work:
            for row in new_rows:
                emit_feedback_recorded(
                    work,
                    feedback_id=row.feedback_id,
                    project_id=row.project_id,
                    version_id=row.version_id,
                )
    return tuple(sorted(recorded, key=_event_reading_order))


def list_feedback_events(
    context: ApplicationContext,
    *,
    project_id: str,
    version_id: str | None = None,
) -> tuple[FeedbackEvent, ...]:
    """The comments the chain holds about a project, or about one version.

    **Denied material is dropped, not refused.** ADR-0003 C5 asks a bulk
    listing to filter denied entries out of its results rather than
    refusing the call, because refusing the whole listing discloses that
    something is there and denies work the operator wanted allowed.

    **And the rows come back in the manuscript's reading order** — anchor
    paragraph, offset within it, then the comment's own order in
    ``word/comments.xml`` — so a person meets the comments in the order
    the manuscript has them, not in the hash order of their derived ids.

    :raises ApplicationRefusedError: the project is not there, or the
        arguments are not usable.
    """
    session = context.store.session
    if project_row(session, project_id) is None:
        raise chain_refused(
            ChainRefusal.PROJECT_NOT_FOUND,
            f"the store holds no paper project with the id {project_id!r}.",
        )
    versions = project_version_rows(session, project_id)
    if version_id is not None:
        versions = tuple(version for version in versions if version.version_id == version_id)
        if not versions:
            raise chain_refused(
                ChainRefusal.VERSION_NOT_FOUND,
                f"the store holds no manuscript version with the id {version_id!r} in "
                f"the project {project_id!r}.",
            )
    resources = tuple(
        context.resource_for(path)
        for path in (material_relative_path(session, version.version_id) for version in versions)
        if path is not None
    )
    permitted = consent.evaluate_each(
        context,
        capability=CapabilityId.SOURCE_INVENTORY,
        arguments={},
        resources=resources,
    )
    allowed = {resource.resolved_key for resource in permitted}
    wanted = {
        version.version_id
        for version in versions
        if (path := material_relative_path(session, version.version_id)) is not None
        and context.resource_for(path).resolved_key in allowed
    }
    rows = session.scalars(
        select(FeedbackEventRow)
        .where(FeedbackEventRow.project_id == project_id)
        .order_by(FeedbackEventRow.created_at, FeedbackEventRow.feedback_id)
    ).all()
    selected = [(row.created_at, event_from_row(row)) for row in rows if row.version_id in wanted]
    selected.sort(key=lambda item: (item[0], item[1].version_id, _event_reading_order(item[1])))
    return tuple(event for _, event in selected)


def set_issue_key(
    context: ApplicationContext,
    *,
    feedback_id: str,
    issue_key: str,
    now: datetime,
) -> FeedbackEvent:
    """Give a comment the key of the issue it is about.

    **The key is a person's judgement, and this operation takes one.** The
    same wording is not the same issue and the same issue is not the same
    wording, so a key is never derived from the text: ADR-0014's alignment
    already refused to decide an order by similarity, and a recurrence is
    recorded rather than inferred for the same reason.

    **And a key already given is not replaced.** A key that changes is a
    correction, and the project's rule is that a correction produces a new
    version rather than silently replacing what was there.

    :raises ApplicationRefusedError: the comment is not there, no key was
        given, or the comment already carries a different key.
    """
    session = context.store.session
    row = feedback_row(session, feedback_id)
    if row is None:
        raise chain_refused(
            ChainRefusal.FEEDBACK_NOT_FOUND,
            f"the store holds no feedback event with the id {feedback_id!r}.",
        )
    key = issue_key.strip()
    if not key:
        raise chain_refused(
            ChainRefusal.ISSUE_KEY_MAY_NOT_BE_INFERRED,
            f"no issue key was given for the feedback {feedback_id!r}. A key is a "
            "person's judgement about what the same problem is, and this operation "
            "never derives one: an uncategorised comment is a comment whose issue "
            "nobody has named yet.",
        )
    if row.issue_key is not None and row.issue_key != key:
        raise chain_refused(
            ChainRefusal.ISSUE_KEY_MAY_NOT_BE_INFERRED,
            f"the feedback {feedback_id!r} already carries the issue key "
            f"{row.issue_key!r}, and a key is not replaced silently: a change of "
            "judgement is a correction, and a correction is a new record rather "
            "than an overwrite of this one.",
        )
    row.issue_key = key
    session.commit()
    return event_from_row(row)


def anchor_state(
    context: ApplicationContext,
    *,
    feedback_id: str,
    now: datetime,
) -> str:
    """Whether a comment's anchor still names the text it named: ``fresh``,
    ``stale`` or ``unanchored``.

    **The hash is what makes drift detectable.** The row carries the
    anchored text and its hash; re-reading the manuscript and comparing
    the hash says whether the address still holds the same words. A
    stale anchor is **reported** as stale rather than silently
    re-pointed, because a re-pointed anchor is an address that now names
    something nobody wrote about.

    **And an empty claim is never a confirmed one.** A row that claims a
    resolved anchor and carries no anchored text cannot be confirmed by
    any read: the digest it holds is the digest of the empty string, and
    empty matching empty is the false ``fresh`` this function exists to
    refuse. Such a row is reported stale until it is re-derived against
    the file, never fresh over nothing.

    **A position is not a confirmed anchor, and it says so.** The verdicts
    answer one question -- *does this row's anchored text still sit where
    the row says it does* -- and a position row has no anchored text to
    ask about: it names the place the comment sits at, and the file
    records no words there to compare. It is therefore ``unanchored``, the
    verdict a row the reader could not place also carries, and never
    ``fresh`` -- a verdict that would claim a text had been confirmed
    where no text exists. The place the position keeps is recorded on the
    row; confirming *that* place still sits where it did is a re-reading
    of the file, not a comparison this function makes.

    :raises ApplicationRefusedError: the comment is not there, or the
        material cannot be read.
    """
    session = context.store.session
    row = feedback_row(session, feedback_id)
    if row is None:
        raise chain_refused(
            ChainRefusal.FEEDBACK_NOT_FOUND,
            f"the store holds no feedback event with the id {feedback_id!r}.",
        )
    if row.anchor_status != "resolved":
        # An unknown anchor and a position one have no anchored text to
        # confirm: the first because the reader could not place the
        # comment, the second because the place it found holds no words.
        return "unanchored"
    if not row.anchor_text:
        # A row that claims a resolved anchor and carries no anchored text
        # makes a claim no address can hold: there are no words to still be
        # there. The verdict is stale — the claim fails until the row is
        # re-derived — and never fresh, whatever the manuscript now reads.
        return "stale"
    data = _read_material(context, row.version_id)
    document = read_document(data)
    for event in document.comments:
        if _feedback_id(row.version_id, event.comment_id) != feedback_id:
            continue
        if not event.anchor.text:
            # The address names no words now, so it cannot still name the
            # words the row recorded — even though the two empty strings
            # would hash the same.
            return "stale"
        return "fresh" if _sha256(event.anchor.text) == row.anchor_text_sha256 else "stale"
    return "stale"


__all__ = [
    "FEEDBACK_GRADES",
    "MAX_MANUSCRIPT_BYTES",
    "FeedbackEvent",
    "anchor_state",
    "event_from_row",
    "list_feedback_events",
    "record_feedback",
    "set_issue_key",
]
