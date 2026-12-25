"""Reading a Word document's revision history without damaging it.

This is LC-P2-07's deliverable. A `.docx` with tracked changes holds the
original and the edited text **at the same time**, in one file, and the
whole of the mentor-trajectory line rests on being able to tell them apart
and to say who changed what.

**Why this is written here and not taken from a library.** The upstream
study records what three libraries do with the same file
(``docs/research/upstream-study/``):

* ``python-docx`` — the project's own dependency — reads ``w:t`` only, so a
  deleted run reads as empty and **the text the advisor deleted never
  reaches the output**;
* Docling drops the same runs for the same reason, and anchors comments at
  paragraph granularity;
* ``docx2python`` reads comments, and **loses every comment in the document**
  when the number of range markers and the number of comment elements
  differ.

The measurement in ``docs/acceptance/LC-P2-07-fidelity-baseline.md`` puts
numbers on all three: no text arm reports a revision as an event, none
recovers a deletion, and one loses eight of fourteen comments. The reader
here is written against ECMA-376 / ISO-IEC 29500 and is held to that
measurement.

**What it refuses to do.**

* **It never writes.** The bytes are opened, read and closed. There is no
  "accept all revisions" operation, because that is a destructive
  transformation that produces a different document — ADR-0014 D6 forbids
  it, and the first-party ``docx`` skill's ``accept_changes.py`` is exactly
  the thing that rule is about.
* **It never guesses.** A revision with no ``w:author`` has an unknown
  author, not an empty one; a revision with no ``w:date`` has an unknown
  date, not the file's mtime. A comment whose range does not pair is
  reported with its body and an **unknown anchor**, with the reason named.
  The design's rule is the project's own: *"we could not look" is not
  "there was nothing there"*.
* **It never expands entities.** A part that declares a DTD is refused, and
  the refusal is recorded. Entity expansion is a denial-of-service vector,
  and the standard library's XML parser is not the place to trust.

**The two views.** A Word document reads two ways, and ADR-0014 D4 names
them: *accepted* is the text as if every revision were accepted, *rejected*
is the text as if every revision were rejected. The reader produces both,
and a :class:`~labcairn.sources.locators.DocxLocator` names which one a
character range is in — because the same range means different characters in
each, and an address that could mean either is not an address.

**Where the deleted text goes.** It is not in the accepted view, and it is
not nowhere: a ``w:del`` element's text in the rejected view is the deleted
text, and it is a first-class event with its own locator, its own author and
date, and its own hash. For a project whose thesis is *"the deletion is the
signal"*, losing it is losing the thesis.
"""

from __future__ import annotations

import hashlib
import re
import sys
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from types import ModuleType
from typing import Final, Literal, final
from xml.etree import ElementTree

from labcairn.material.units import (
    ExtractedUnit,
    ExtractionProblem,
    ExtractionResult,
    register,
)
from labcairn.sources.locators import DocxLocator
from labcairn.sources.source import SourceKind

__all__ = [
    "CommentEvent",
    "DocumentBlock",
    "DocumentCell",
    "DocumentRow",
    "DocumentTable",
    "DocxAdapter",
    "RevisionDocument",
    "RevisionEvent",
    "read_document",
]

#: The WordprocessingML namespace.
W: Final[str] = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

#: The namespace-qualified names this module reads.
_TAG: Final[dict[str, str]] = {
    "paragraph": f"{{{W}}}p",
    "insertion": f"{{{W}}}ins",
    "deletion": f"{{{W}}}del",
    "move_from": f"{{{W}}}moveFrom",
    "move_to": f"{{{W}}}moveTo",
    "text": f"{{{W}}}t",
    "deleted_text": f"{{{W}}}delText",
    "tab": f"{{{W}}}tab",
    "break": f"{{{W}}}br",
    "carriage_return": f"{{{W}}}cr",
    "comment_start": f"{{{W}}}commentRangeStart",
    "comment_end": f"{{{W}}}commentRangeEnd",
    "comment_reference": f"{{{W}}}commentReference",
    "comment": f"{{{W}}}comment",
    "paragraph_properties": f"{{{W}}}pPr",
    "paragraph_style": f"{{{W}}}pStyle",
    "outline_level": f"{{{W}}}outlineLvl",
    "style": f"{{{W}}}style",
    "style_name": f"{{{W}}}name",
    "based_on": f"{{{W}}}basedOn",
    "body": f"{{{W}}}body",
    "table": f"{{{W}}}tbl",
    "row": f"{{{W}}}tr",
    "cell": f"{{{W}}}tc",
    "sdt": f"{{{W}}}sdt",
    "sdt_content": f"{{{W}}}sdtContent",
    "custom_xml": f"{{{W}}}customXml",
}

#: The two views ADR-0014 D4 names. A Word document reads two ways, and an
#: address must say which one -- see :class:`~labcairn.sources.locators.DocxLocator`.
DocxView = Literal["accepted", "rejected"]

#: The four tracked-change kinds, and the view each contributes to.
#:
#: An insertion and a move destination are in the **accepted** view; a
#: deletion and a move source are in the **rejected** view. That is what
#: "accepting" and "rejecting" mean, and it is the whole of the distinction
#: between the two texts.
_ACCEPTED_KINDS: Final[frozenset[str]] = frozenset({"ins", "moveTo"})
_REJECTED_KINDS: Final[frozenset[str]] = frozenset({"del", "moveFrom"})

#: The package parts this reader looks in.
_DOCUMENT_PART: Final[str] = "word/document.xml"
_COMMENTS_PART: Final[str] = "word/comments.xml"
_STYLES_PART: Final[str] = "word/styles.xml"

#: The reason a comment's anchor carried while the vocabulary had only two
#: words and a position was reported as ``unknown``: a position is *where*
#: the comment sits, not a passage it covers. The reader reports positions
#: as ``status="position"`` now and no longer mints this reason, but the
#: rows already written under the two-word vocabulary carry it, so every
#: reader of those rows must know the name. **Distil reads it still** --
#: the scope of a distilled rule says what the reader said, and the older
#: rows are part of what it has to say it about.
POSITION_ANCHOR_REASON: Final[str] = "the comment's range is a position, not a passage of text"


# --------------------------------------------------------------------------- #
# the model
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class RevisionEvent:
    """One tracked change, as the file records it.

    **The author and the date are optional, and their absence is the
    answer.** Word permits a ``w:ins`` with no ``w:author`` and no
    ``w:date``, and Phase 1's ``SourceReadability`` already separates "we
    could not look" from "there was nothing there"; this is the same
    distinction one level down, and it is the design's rule that a missing
    author is ``UNKNOWN`` rather than a guess.
    """

    #: ``ins``, ``del``, ``moveFrom`` or ``moveTo``.
    kind: str
    #: The changed text: what was inserted, or what was deleted.
    text: str
    #: The revision's author, or ``None`` when the file records none.
    author: str | None
    #: The revision's timestamp, or ``None`` when the file records none.
    date: datetime | None
    #: Word's ``w:id`` for the revision, or ``None`` when the file records
    #: none. It pairs a move's source with its destination.
    element_id: str | None
    #: The locator that addresses this revision, and resolves to ``text``.
    locator: DocxLocator
    #: The index of the paragraph the revision sits in, or ``None`` when no
    #: paragraph holds it. A table row's mark (``w:trPr/w:ins``, ``w:trPr/w:del``)
    #: is such a case: Word writes it on the row's properties, outside every
    #: paragraph, and an index invented for it would name a place the file
    #: does not give it.
    paragraph: int | None
    #: The revision's place in the paragraph's **rejected** (baseline) text.
    #: A deletion covers the text it removed; an insertion is a *point*,
    #: because an insertion contributes nothing to the baseline. Both are
    #: ``None`` together with :attr:`paragraph` when the revision sits
    #: outside every paragraph -- there is then no baseline text for it to
    #: have a place in, and a coordinate that names no text is a coordinate
    #: nobody can check.
    baseline_start: int | None
    baseline_end: int | None
    #: Whether this revision is nested inside another one. Word permits it
    #: and a reader that flattens it cannot tell "inserted then deleted"
    #: from "inserted".
    nested: bool
    #: The hash of ``text`` at the time it was read, so a later read can
    #: tell whether the same address still holds the same text.
    text_sha256: str


@dataclass(frozen=True)
class CommentAnchor:
    """Where a comment is anchored, or why it is not.

    The five failure modes are named rather than lumped: a range that
    starts and never ends, a range that ends and never started, a
    comment with no range at all, a range that starts in one
    paragraph and ends in another, and a range that closes where it
    opens. They are different facts and a
    reader that reports them as one loses the distinction between a
    document that is damaged and a document that is merely unusual.
    """

    #: ``"resolved"``, ``"unknown"`` or ``"position"``.
    status: str
    #: Why the anchor is unknown, or ``None`` when it resolved or was
    #: placed on a position. **A position is placed, not unknown** -- the
    #: reader found where the comment sits, and there is no failure to
    #: explain.
    reason: str | None
    #: The paragraph the anchor is in, or ``None`` when it is not known.
    paragraph: int | None
    #: The anchored range in the paragraph's rejected (baseline) text. For
    #: a position anchor, the offset the range closes at -- ``start`` and
    #: ``end`` are the same number, because the range closes where it
    #: opens, and the place is kept rather than dropped.
    start: int | None
    end: int | None
    #: The text the comment covers, in the baseline.
    #:
    #: **Carried, and not inferred from elsewhere.** This is the text the
    #: offsets above name: ``baseline_paragraphs[paragraph][start:end]``, cut
    #: from the same baseline the offsets are into, so the two agree by
    #: construction and a reader can check that they do. It is the first link
    #: of LC-P2-09's feedback chain, and an empty one is a chain that cannot
    #: be traversed.
    #:
    #: **``None`` whenever the anchor covers no text, and each such anchor
    #: is a fact rather than a failure.** There is no range to name text
    #: when the anchor is unknown, and the reason says which of the shapes
    #: it was; a range that starts in one paragraph and ends in another has
    #: two offsets into two different texts, so no single slice is the text
    #: the comment covers; and a range that closes where it opens covers a
    #: position, not a passage -- reported as a position, with the place it
    #: names kept and no passage claimed.
    text: str | None


@dataclass(frozen=True)
class CommentEvent:
    """One comment, as the file records it.

    **A comment with an unusable anchor is still a comment.** Its body,
    author and date are in the file, and dropping them because the anchor
    did not pair is the failure the upstream study found in a library and
    this reader exists to avoid.
    """

    comment_id: str
    author: str | None
    date: datetime | None
    text: str
    #: The locator that addresses the comment element in the comments part,
    #: and resolves to ``text``.
    locator: DocxLocator
    anchor: CommentAnchor
    text_sha256: str


@dataclass(frozen=True)
class DocumentCell:
    """One table cell's text and the paragraphs it holds.

    ``paragraphs`` are the reader's canonical 0-based indices into
    :attr:`RevisionDocument.paragraphs`, so an anchor stored against a cell
    paragraph still names the cell it was written in.
    """

    text: str
    paragraphs: tuple[int, ...]


@dataclass(frozen=True)
class DocumentRow:
    """One table row, as the cells the file writes in it."""

    cells: tuple[DocumentCell, ...]


@dataclass(frozen=True)
class DocumentTable:
    """One table in the document body, with its rows and paragraph indices."""

    rows: tuple[DocumentRow, ...]
    paragraphs: tuple[int, ...]


@dataclass(frozen=True)
class DocumentBlock:
    """One top-level block of the document body: a paragraph or a table.

    ``paragraph`` is the canonical 0-based index for a paragraph block and
    ``None`` for a table block; ``table`` is the table for a table block and
    ``None`` for a paragraph block. The two are mutually exclusive, and the
    ``kind`` says which one is present.
    """

    kind: Literal["paragraph", "table"]
    paragraph: int | None = None
    table: DocumentTable | None = None


@dataclass(frozen=True)
class RevisionDocument:
    """Everything the reader found in one document.

    ``problems`` is not an afterthought: an adapter that can only report
    success is indistinguishable from one that silently dropped a comment,
    and the difference between those two is the whole point of the type.
    """

    revisions: tuple[RevisionEvent, ...] = ()
    comments: tuple[CommentEvent, ...] = ()
    #: The document's text with every revision accepted.
    accepted_text: str = ""
    #: The document's text with every revision rejected — the original.
    rejected_text: str = ""
    #: The accepted text of each paragraph, in document order.
    paragraphs: tuple[str, ...] = ()
    #: The rejected text of each paragraph, in document order.
    baseline_paragraphs: tuple[str, ...] = ()
    #: The heading level of each paragraph, in document order: ``1`` to
    #: ``9`` where the paragraph's own properties make it a heading, and
    #: ``None`` where they do not. Parallel to :attr:`paragraphs`.
    heading_levels: tuple[int | None, ...] = ()
    #: Whether each paragraph is a caption, in document order. Parallel to
    #: :attr:`paragraphs`. A caption is read from the paragraph's own style
    #: (Word's Caption style and its localised names), with a conservative
    #: label-pattern fallback for documents that type captions in body
    #: style; it is a presentation hint and never changes an anchor.
    caption_flags: tuple[bool, ...] = ()
    #: The document body's top-level blocks, in document order: paragraphs
    #: and tables. A table's cell paragraphs are not separate blocks, so a
    #: reader can draw the table as a table rather than as one line per
    #: cell. The paragraph indices inside the blocks are the canonical
    #: 0-based indices into :attr:`paragraphs`.
    blocks: tuple[DocumentBlock, ...] = ()
    problems: tuple[ExtractionProblem, ...] = ()


# --------------------------------------------------------------------------- #
# reading
# --------------------------------------------------------------------------- #


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _local_name(tag: str) -> str:
    """The tag's name without its namespace."""
    return tag.rsplit("}", 1)[-1]


def _element_path(element: ElementTree.Element, root: ElementTree.Element) -> str:
    """A re-derivable path to ``element`` within ``root``.

    Each step is ``tag[n]``, where ``n`` is the 1-based index among the
    siblings that share that tag. The path names **structure** rather than
    content, so it survives a re-parse of the same tree and does not move
    when the text inside an element changes.
    """
    steps: list[str] = []
    current = element
    while current is not root:
        parent = _parent_of(current, root)
        if parent is None:
            break
        tag = _local_name(current.tag)
        index = 0
        for sibling in parent:
            if sibling.tag == current.tag:
                index += 1
                if sibling is current:
                    break
        steps.append(f"{tag}[{index}]")
        current = parent
    steps.append(f"{_local_name(root.tag)}[1]")
    steps.reverse()
    return "/" + "/".join(steps)


def _parent_of(
    element: ElementTree.Element, root: ElementTree.Element
) -> ElementTree.Element | None:
    """``element``'s parent, or ``None`` when it is the root.

    ``ElementTree`` has no parent pointer, so the tree is walked. That is
    O(n) per lookup and the walk is over one document's paragraphs, which
    is not a cost this module needs to hide.
    """
    for candidate in root.iter():
        for child in candidate:
            if child is element:
                return candidate
    return None


def _text_in(element: ElementTree.Element, view: str) -> str:
    """The text ``element`` contributes in ``view``.

    One rule, and it covers every element:

    - an insertion or a move destination contributes its text in the
      **accepted** view and nothing in the rejected one;
    - a deletion or a move source contributes its text in the **rejected**
      view and nothing in the accepted one;
    - ``w:t`` contributes in the accepted view, ``w:delText`` in the
      rejected one.

    A nested revision is decided by its **outermost** enclosing revision:
    text inside an insertion is gone when the insertion is rejected, and
    text inside a deletion is gone when the deletion is accepted. That is
    what "accept" and "reject" mean, and it is why the rule needs no
    special case for nesting.
    """
    parts: list[str] = []
    for child in element:
        tag = child.tag
        if tag in (_TAG["insertion"], _TAG["move_to"]):
            if view == "accepted":
                parts.append(_text_in(child, view))
            continue
        if tag in (_TAG["deletion"], _TAG["move_from"]):
            if view == "rejected":
                parts.append(_text_in(child, view))
            continue
        if tag == _TAG["text"]:
            parts.append(child.text or "")
            continue
        if tag == _TAG["deleted_text"]:
            if view == "rejected":
                parts.append(child.text or "")
            continue
        if tag == _TAG["tab"]:
            parts.append("\t")
            continue
        if tag in (_TAG["break"], _TAG["carriage_return"]):
            parts.append("\n")
            continue
        parts.append(_text_in(child, view))
    return "".join(parts)


def _parse_part(name: str, data: bytes) -> ElementTree.Element | None:
    """Parse one XML part, or return ``None`` after refusing it.

    **A part that declares a DTD is refused.** Entity expansion is a
    denial-of-service vector, and the standard library's parser is not the
    place to decide that a document's entities are safe. The refusal names
    the part, so the reader's problem list says which part and why.
    """
    head = data[:4096].upper()
    if b"<!DOCTYPE" in head:
        raise _RefusedPartError(
            f"{name} declares a DTD, which is refused: entity expansion is a "
            f"denial-of-service vector and this reader does not expand entities."
        )
    try:
        return ElementTree.fromstring(data)
    except ElementTree.ParseError as exc:
        raise _RefusedPartError(f"{name} is not well-formed XML: {exc}") from exc


class _RefusedPartError(Exception):
    """A part this reader will not read, and why."""


def _parse_date(value: str | None) -> datetime | None:
    """A revision's timestamp, or ``None``.

    Word writes ISO-8601 with a ``Z``. A value this reader cannot parse is
    reported as **unknown**, not as the file's mtime and not as now: an
    unreadable date is not a date.
    """
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _revision_kind(tag: str) -> str | None:
    """The tracked-change kind of a tag, or ``None``."""
    for name, needle in (
        ("ins", _TAG["insertion"]),
        ("del", _TAG["deletion"]),
        ("moveFrom", _TAG["move_from"]),
        ("moveTo", _TAG["move_to"]),
    ):
        if tag == needle:
            return name
    return None


def _scan_paragraph(
    paragraph: ElementTree.Element,
) -> tuple[
    list[tuple[ElementTree.Element, str, int, int, bool]],
    list[tuple[str, str, str, int]],
]:
    """The revisions and the comment markers of a paragraph, with their places.

    The first list holds ``(element, kind, baseline_start, baseline_end,
    nested)``; the second holds ``(kind, comment_id, element_path,
    baseline_offset)`` for the three marker kinds.

    **One walk, so the two cannot drift apart.** A revision's place and a
    comment marker's place are the same coordinate system, and a reader
    that computed them separately would let a revision claim it removed a
    passage that a comment says it never covered.

    **And the offset advances by exactly what the element contributes to
    the rejected view** — the same rule :func:`_text_in` applies:

    - a deletion contributes the text it removed;
    - an insertion contributes nothing, because an insertion is not in the
      original;
    - the text inside a revision is counted **once**, by the revision. The
      walk inside it looks for a revision nested within and adds nothing.

    Counting a revision's text twice would put every revision after the
    first at the wrong place in the baseline, and every comment marker
    after it at the wrong place too. **A coordinate that names the wrong
    place is a coordinate nobody can check** — and a comment's anchored
    text, cut at the wrong offsets, is text nobody wrote.

    **A revision nested inside another has no separate place.** Its text
    is the enclosing revision's own text, so it is reported at the
    enclosing revision's place.

    **And a revision is reported by the nearest paragraph that contains
    it** -- and by :func:`_scan_outside_paragraphs` when no paragraph
    contains it, which is the case a table row's mark belongs to. A
    run's content is not limited to text: it can carry a drawing, and a
    drawing carries a text box, and a text box holds paragraphs of its
    own -- real material holds exactly that, inside a
    ``mc:AlternateContent`` whose ``Choice`` and ``Fallback`` each carry
    one. Those inner paragraphs are paragraphs (``iter`` finds them and
    :func:`read_document` scans each one), so the outer paragraph's walk
    reports them a second time if it crosses into them. This walk does
    not: from the first nested ``w:p`` downward it still advances the
    offset -- the outer paragraph's text counts the box's text either
    way, and the two coordinate systems must agree -- but it reports no
    revision and no comment marker there. One tracked change, one
    event, and the reporter is the nearest paragraph.
    """
    revisions: list[tuple[ElementTree.Element, str, int, int, bool]] = []
    markers: list[tuple[str, str, str, int]] = []

    def walk(
        element: ElementTree.Element,
        offset: int,
        depth: int,
        enclosing: tuple[int, int] | None,
        reports: bool,
        counting: bool = False,
    ) -> int:
        """Walk ``element``'s children, returning the new baseline offset.

        ``enclosing`` is the baseline place of the revision this element
        sits inside, or ``None`` at the top level. ``reports`` is False
        once the walk has crossed into a nested paragraph: the offsets
        are still this paragraph's, but the revision and the comment
        marker belong to the nested paragraph's own scan.

        ``counting`` is True once the walk is inside a revision that
        contributes to the baseline. **The deleted words are baseline
        words** -- the rejected view is the manuscript as it read before
        the change -- so the walk keeps advancing through them, and a
        comment marker inside the deletion is recorded at the place its
        words actually sit. An insertion contributes nothing to the
        baseline, so its subtree never counts: every marker inside one
        collapses to the insertion point, which is the honest coordinate
        for a comment on text the baseline does not hold.
        """
        for child in element:
            child_reports = reports and child.tag != _TAG["paragraph"]
            kind = _revision_kind(child.tag)
            if kind is not None:
                if enclosing is None:
                    width = len(_text_in(child, "rejected")) if kind in _REJECTED_KINDS else 0
                    start = offset
                    offset += width
                    if child_reports:
                        revisions.append((child, kind, start, offset, depth > 0))
                    walk(
                        child,
                        start,
                        depth + 1,
                        (start, offset),
                        child_reports,
                        counting=kind in _REJECTED_KINDS,
                    )
                else:
                    if child_reports:
                        revisions.append((child, kind, enclosing[0], enclosing[1], depth > 0))
                    walk(
                        child,
                        offset,
                        depth + 1,
                        enclosing,
                        child_reports,
                        counting=counting and kind in _REJECTED_KINDS,
                    )
                continue
            if child_reports and child.tag == _TAG["comment_start"]:
                markers.append(
                    ("start", child.get(f"{{{W}}}id", ""), _element_path(child, paragraph), offset)
                )
                continue
            if child_reports and child.tag == _TAG["comment_end"]:
                markers.append(
                    ("end", child.get(f"{{{W}}}id", ""), _element_path(child, paragraph), offset)
                )
                continue
            if child_reports and child.tag == _TAG["comment_reference"]:
                markers.append(
                    (
                        "reference",
                        child.get(f"{{{W}}}id", ""),
                        _element_path(child, paragraph),
                        offset,
                    )
                )
                continue
            if not counting and enclosing is not None:
                # The text inside a revision is already counted by it.
                walk(child, offset, depth, enclosing, child_reports)
                continue
            if child.tag in (_TAG["text"], _TAG["deleted_text"]):
                offset += len(child.text or "")
                continue
            if child.tag == _TAG["tab"]:
                offset += 1
                continue
            if child.tag in (_TAG["break"], _TAG["carriage_return"]):
                offset += 1
                continue
            offset = walk(child, offset, depth, enclosing, child_reports, counting)
        return offset

    walk(paragraph, 0, 0, None, True)
    return revisions, markers


def _scan_outside_paragraphs(
    root: ElementTree.Element,
) -> list[tuple[ElementTree.Element, str, bool]]:
    """The revision elements no paragraph holds, in document order.

    Returns ``(element, kind, nested)``. **These are the changes a scan of
    paragraphs cannot see.** :func:`_scan_paragraph` reports a revision to
    the nearest paragraph that contains it, and a tracked change on a
    *table row* is written on the row's properties -- ``w:trPr/w:ins``,
    ``w:trPr/w:del`` -- where no paragraph contains it. Word also writes
    such a marker with no children at all, so it carries no text; the event
    the reader builds from it says *this row was inserted by this author at
    this time* and quotes nothing, which is what the file records.

    **The walk stops descending to report at a paragraph, and never starts
    reporting inside one.** Every revision element under some ``w:p`` is
    that paragraph's to report, and the paragraph loop already reports it;
    the two scans therefore split the part's revision elements on the
    question "does a paragraph contain it", which is what keeps
    :func:`read_document` reporting each element **exactly once**. A walk
    that reported here as well as in the paragraph scan would double the
    element; a walk that reported neither would lose it, and a lost revision
    is the failure no caller can see.

    Descent continues through a paragraph's subtree (a nested paragraph is
    still a paragraph, and the loop scans it) and through a revision
    element's subtree, where a further revision outside every paragraph is
    marked ``nested`` -- the same disclosure :func:`_scan_paragraph` gives
    inside a paragraph.
    """
    found: list[tuple[ElementTree.Element, str, bool]] = []
    # An explicit stack rather than recursion: a document's tree is shallow,
    # but a stack keeps the walk's cost on the tree and not on the interpreter.
    stack: list[tuple[ElementTree.Element, bool, bool]] = [(root, False, False)]
    while stack:
        element, in_paragraph, in_revision = stack.pop()
        kind = None if in_paragraph else _revision_kind(element.tag)
        if kind is not None:
            found.append((element, kind, in_revision))
            in_revision = True
        # A paragraph owns everything under it, down to a nested paragraph,
        # which the paragraph loop picks up as a paragraph of its own.
        child_in_paragraph = in_paragraph or element.tag == _TAG["paragraph"]
        children = list(element)
        for child in reversed(children):
            stack.append((child, child_in_paragraph, in_revision))
    return found


def _comment_body(comment: ElementTree.Element) -> str:
    """A comment's text, paragraph by paragraph."""
    paragraphs: list[str] = []
    for paragraph in comment.iter(_TAG["paragraph"]):
        paragraphs.append(_text_in(paragraph, "accepted"))
    return "\n\n".join(paragraphs)


@final
class _Unstated:
    """The marker for a property the file does not state.

    It is not ``None``: ``None`` is what a file says when it states *body
    text*, and the difference is what lets the reader go on to the next
    place a level can come from instead of deciding the question there.
    """


#: What :func:`_outline_level` returns for properties that say nothing.
_UNSTATED: Final[_Unstated] = _Unstated()

#: A built-in heading's identifier or name: Word's ``Heading1``, and the
#: ``heading 1`` a localised Word writes as the style's name.
_HEADING_WORD: Final[re.Pattern[str]] = re.compile(r"heading\s*([1-9])", re.IGNORECASE)


@dataclass(frozen=True)
class _ParagraphStyle:
    """What one style in the styles part says about an outline level."""

    #: The level its own ``w:pPr`` states, or :data:`_UNSTATED`.
    level: int | _Unstated | None
    #: Its ``w:name``, which is where a built-in heading's name is.
    name: str
    #: Its ``w:basedOn``, or ``""`` when it derives from nothing.
    based_on: str


def _outline_level(properties: ElementTree.Element) -> int | _Unstated | None:
    """The level ``properties`` states, or :data:`_UNSTATED` when it states none.

    ``w:outlineLvl`` counts from zero: ``0`` is heading 1 and ``8`` is
    heading 9. ``9`` is the one value that states something else — **body
    text** — and it is ``None`` rather than unstated, so a paragraph whose
    own properties say body text is body text even under a heading style.

    A value that is not a number, or a number outside the ten the schema
    gives a meaning to, states nothing: the element is passed over and the
    next place a level can come from is read, which is what a reader does
    with an attribute it cannot interpret.
    """
    element = properties.find(_TAG["outline_level"])
    if element is None:
        return _UNSTATED
    try:
        value = int(element.get(f"{{{W}}}val", ""))
    except ValueError:
        return _UNSTATED
    if 0 <= value <= 8:
        return value + 1
    return None if value == 9 else _UNSTATED


def _builtin_level(word: str) -> int | None:
    """The level a built-in heading's identifier or name names, or ``None``."""
    match = _HEADING_WORD.fullmatch(word.strip())
    return None if match is None else int(match.group(1))


def _style_table(styles_root: ElementTree.Element | None) -> dict[str, _ParagraphStyle]:
    """The styles part's outline levels, by style identifier.

    A file with no styles part has an empty table, and a paragraph's own
    ``w:pStyle`` is then read for the built-in identifier alone — which is
    what Word writes and what such a file can still state.
    """
    table: dict[str, _ParagraphStyle] = {}
    if styles_root is None:
        return table
    for style in styles_root.iter(_TAG["style"]):
        properties = style.find(_TAG["paragraph_properties"])
        name = style.find(_TAG["style_name"])
        based_on = style.find(_TAG["based_on"])
        table[style.get(f"{{{W}}}styleId", "")] = _ParagraphStyle(
            level=_UNSTATED if properties is None else _outline_level(properties),
            name="" if name is None else name.get(f"{{{W}}}val", ""),
            based_on="" if based_on is None else based_on.get(f"{{{W}}}val", ""),
        )
    return table


def _style_level(style_id: str, styles: Mapping[str, _ParagraphStyle]) -> int | None:
    """The heading level the style named ``style_id`` gives a paragraph.

    A style's own ``w:outlineLvl`` comes first, then its name, then its
    identifier, and a style that states none of them is read through
    ``w:basedOn`` — which is how a section title derived from a built-in
    heading is still a heading. The walk stops at the first style it has
    already visited, so styles based on each other in a circle are read
    rather than followed for ever.
    """
    seen: set[str] = set()
    current = style_id
    while current and current not in seen:
        seen.add(current)
        style = styles.get(current)
        if style is None:
            return _builtin_level(current)
        if not isinstance(style.level, _Unstated):
            return style.level
        for word in (style.name, current):
            level = _builtin_level(word)
            if level is not None:
                return level
        current = style.based_on
    return None


def _heading_level(
    paragraph: ElementTree.Element, styles: Mapping[str, _ParagraphStyle]
) -> int | None:
    """The heading level the paragraph's own properties give it, or ``None``.

    **Read from the properties, never from the text.** A paragraph is a
    heading because its ``w:pPr`` says so — its own ``w:outlineLvl``, or the
    style its ``w:pStyle`` names — and a paragraph whose text reads like a
    heading is body text. The reader holds no opinion about what a heading
    looks like, which is also why a paragraph styled ``Title`` is not one:
    Word's outline does not hold it, and neither does this.
    """
    properties = paragraph.find(_TAG["paragraph_properties"])
    if properties is None:
        return None
    level = _outline_level(properties)
    if not isinstance(level, _Unstated):
        return level
    style = properties.find(_TAG["paragraph_style"])
    if style is None:
        return None
    return _style_level(style.get(f"{{{W}}}val", ""), styles)


#: Words that name a caption style in Word's own vocabulary. Word's built-in
#: style is ``Caption``; a localised Word may name it ``题注``.
_CAPTION_WORDS: Final[tuple[str, ...]] = ("caption", "题注")

#: A caption typed in body style usually opens with its label. The patterns
#: are deliberately narrow: a Chinese label followed by a CJK title, or an
#: English label followed by a capitalised or CJK title. A sentence such as
#: "Table 1 shows ..." starts lowercase and is not taken for a caption.
_CJK_CAPTION: Final[re.Pattern[str]] = re.compile(
    r"^(?:表|图|续表)\s*[0-9\uff10-\uff19]+(?:[.\-\uff0d—][0-9\uff10-\uff19]+)*[\s:\uff1a.、\-—]*[\u4e00-\u9fff]"
)
_LATIN_CAPTION: Final[re.Pattern[str]] = re.compile(
    r"^(?:Table|Tab\.|Figure|Fig\.)\s*[0-9]+(?:[.\-][0-9]+)*[\s:\uff1a.、\-—]+[A-Z\u4e00-\u9fff]"
)

#: A caption is a label and a title, not a paragraph of prose.
_CAPTION_MAX_CHARS: Final[int] = 200


def _is_caption_word(word: str) -> bool:
    """Whether ``word`` names a caption style."""
    lowered = word.strip().lower()
    return any(marker in lowered for marker in _CAPTION_WORDS)


def _style_is_caption(style_id: str, styles: Mapping[str, _ParagraphStyle]) -> bool:
    """Whether the style named ``style_id`` is a caption style.

    The style's own name and identifier are read first, then the chain of
    ``w:basedOn`` styles, with the same cycle guard as :func:`_style_level`.
    """
    seen: set[str] = set()
    current = style_id
    while current and current not in seen:
        seen.add(current)
        style = styles.get(current)
        if style is None:
            return _is_caption_word(current)
        if _is_caption_word(style.name) or _is_caption_word(current):
            return True
        current = style.based_on
    return False


def _looks_like_caption(text: str) -> bool:
    """Whether ``text`` opens like a table or figure caption.

    This is a presentation hint for documents that type captions in body
    style, not a fact about the document's structure: it never changes an
    anchor or the text, only whether the desk draws the paragraph as a
    caption.
    """
    stripped = text.strip()
    if not stripped or len(stripped) > _CAPTION_MAX_CHARS:
        return False
    return _CJK_CAPTION.match(stripped) is not None or _LATIN_CAPTION.match(stripped) is not None


def _caption_flag(
    paragraph: ElementTree.Element,
    styles: Mapping[str, _ParagraphStyle],
    text: str,
) -> bool:
    """Whether ``paragraph`` is a caption, from its style or its label."""
    properties = paragraph.find(_TAG["paragraph_properties"])
    if properties is not None:
        style = properties.find(_TAG["paragraph_style"])
        if style is not None and _style_is_caption(style.get(f"{{{W}}}val", ""), styles):
            return True
    return _looks_like_caption(text)


#: Containers the body may wrap paragraphs and tables in. The reader looks
#: through them so a content control does not hide a block from the desk.
_BLOCK_CONTAINERS: Final[frozenset[str]] = frozenset(
    {_TAG["sdt"], _TAG["sdt_content"], _TAG["custom_xml"]}
)


def _table_rows(table: ElementTree.Element) -> list[ElementTree.Element]:
    """The table's rows, looking through content-control wrappers."""
    rows: list[ElementTree.Element] = []
    for child in table:
        if child.tag == _TAG["row"]:
            rows.append(child)
        elif child.tag in _BLOCK_CONTAINERS:
            rows.extend(_table_rows(child))
    return rows


def _row_cells(row: ElementTree.Element) -> list[ElementTree.Element]:
    """The row's cells, looking through content-control wrappers."""
    cells: list[ElementTree.Element] = []
    for child in row:
        if child.tag == _TAG["cell"]:
            cells.append(child)
        elif child.tag in _BLOCK_CONTAINERS:
            cells.extend(_row_cells(child))
    return cells


def _document_table(
    table: ElementTree.Element,
    raw_index: Mapping[int, int],
) -> DocumentTable:
    """One table's rows and cells, with the canonical paragraph indices.

    A cell's text joins its non-empty paragraphs with a newline; its
    ``paragraphs`` carries every paragraph inside the cell, including the
    empty ones, so an anchor stored against any of them still names the
    table.
    """
    rows: list[DocumentRow] = []
    all_paragraphs: list[int] = []
    for row in _table_rows(table):
        cells: list[DocumentCell] = []
        for cell in _row_cells(row):
            cell_paragraphs = list(cell.iter(_TAG["paragraph"]))
            indices = tuple(
                raw_index[id(paragraph)]
                for paragraph in cell_paragraphs
                if id(paragraph) in raw_index
            )
            all_paragraphs.extend(indices)
            text = "\n".join(
                accepted
                for accepted in (_text_in(paragraph, "accepted") for paragraph in cell_paragraphs)
                if accepted.strip() != ""
            )
            cells.append(DocumentCell(text=text, paragraphs=indices))
        rows.append(DocumentRow(cells=tuple(cells)))
    return DocumentTable(rows=tuple(rows), paragraphs=tuple(all_paragraphs))


def _document_blocks(
    document_root: ElementTree.Element,
    paragraphs: list[ElementTree.Element],
) -> tuple[DocumentBlock, ...]:
    """The body's top-level paragraphs and tables, in document order.

    The paragraph indices are looked up by element identity against the
    same ``w:p`` list :attr:`RevisionDocument.paragraphs` is built from, so
    a block's index and the canonical paragraph index cannot drift apart.
    """
    body = document_root.find(_TAG["body"])
    if body is None:
        return ()
    raw_index = {id(paragraph): index for index, paragraph in enumerate(paragraphs)}
    blocks: list[DocumentBlock] = []

    def visit(container: ElementTree.Element) -> None:
        for child in container:
            if child.tag == _TAG["paragraph"]:
                index = raw_index.get(id(child))
                if index is not None:
                    blocks.append(DocumentBlock(kind="paragraph", paragraph=index))
            elif child.tag == _TAG["table"]:
                blocks.append(DocumentBlock(kind="table", table=_document_table(child, raw_index)))
            elif child.tag in _BLOCK_CONTAINERS:
                visit(child)

    visit(body)
    return tuple(blocks)


def read_document(data: bytes) -> RevisionDocument:
    """Read a Word document's revisions and comments.

    **The bytes are never modified.** They are opened, read and closed; the
    caller keeps the original and this function keeps nothing of it.

    **The heading levels come from the properties.** ``heading_levels`` is
    parallel to ``paragraphs`` and is read from each paragraph's ``w:pPr``
    and the styles part — see :func:`_heading_level`. A paragraph the file
    does not make a heading is ``None``; a styles part this reader refuses
    is reported as a problem rather than passed over in silence, because
    what the styles part could not be read for is not a document without
    headings.
    """
    problems: list[ExtractionProblem] = []

    try:
        archive = zipfile.ZipFile(_BytesReader(data))
    except (zipfile.BadZipFile, OSError) as exc:
        return RevisionDocument(
            problems=(
                ExtractionProblem(
                    code="docx_unreadable",
                    detail=(
                        f"the bytes are not a Word document this reader can open: "
                        f"{type(exc).__name__}: {exc}. It is inventoried and hashed; "
                        f"no revision history is extracted, because a history we could "
                        f"not read is not an empty history."
                    ),
                ),
            )
        )

    with archive:
        names = set(archive.namelist())
        if _DOCUMENT_PART not in names:
            return RevisionDocument(
                problems=(
                    ExtractionProblem(
                        code="docx_part_absent",
                        detail=(
                            f"the archive has no {_DOCUMENT_PART}; it is not a Word "
                            f"document this reader can read. It is inventoried and "
                            f"hashed, and nothing is extracted from it."
                        ),
                    ),
                )
            )

        try:
            document_root = _parse_part(_DOCUMENT_PART, archive.read(_DOCUMENT_PART))
        except _RefusedPartError as exc:
            return RevisionDocument(
                problems=(ExtractionProblem(code="docx_part_refused", detail=str(exc)),)
            )
        assert document_root is not None

        comments_root: ElementTree.Element | None = None
        if _COMMENTS_PART in names:
            try:
                comments_root = _parse_part(_COMMENTS_PART, archive.read(_COMMENTS_PART))
            except _RefusedPartError as exc:
                problems.append(ExtractionProblem(code="docx_part_refused", detail=str(exc)))

        styles_root: ElementTree.Element | None = None
        if _STYLES_PART in names:
            try:
                styles_root = _parse_part(_STYLES_PART, archive.read(_STYLES_PART))
            except _RefusedPartError as exc:
                problems.append(ExtractionProblem(code="docx_part_refused", detail=str(exc)))

    revisions: list[RevisionEvent] = []
    comments: list[CommentEvent] = []
    accepted_paragraphs: list[str] = []
    baseline_paragraphs: list[str] = []
    heading_levels: list[int | None] = []
    caption_flags: list[bool] = []
    markers_by_comment: dict[str, list[tuple[str, int, int, str]]] = {}
    styles = _style_table(styles_root)

    paragraphs = list(document_root.iter(_TAG["paragraph"]))
    for index, paragraph in enumerate(paragraphs):
        accepted = _text_in(paragraph, "accepted")
        baseline = _text_in(paragraph, "rejected")
        accepted_paragraphs.append(accepted)
        baseline_paragraphs.append(baseline)
        heading_levels.append(_heading_level(paragraph, styles))
        caption_flags.append(_caption_flag(paragraph, styles, accepted))

        found_revisions, found_markers = _scan_paragraph(paragraph)
        for kind, comment_id, path, offset in found_markers:
            markers_by_comment.setdefault(comment_id, []).append((kind, index, offset, path))

        for element, kind, start, end, nested in found_revisions:
            view: DocxView = "accepted" if kind in _ACCEPTED_KINDS else "rejected"
            text = _text_in(element, view)
            element_path = _element_path(element, document_root)
            revisions.append(
                RevisionEvent(
                    kind=kind,
                    text=text,
                    author=element.get(f"{{{W}}}author"),
                    date=_parse_date(element.get(f"{{{W}}}date")),
                    element_id=element.get(f"{{{W}}}id"),
                    locator=DocxLocator(
                        part=_DOCUMENT_PART,
                        element_path=element_path,
                        view=view,
                        char_start=0,
                        char_end=len(text),
                    ),
                    paragraph=index,
                    baseline_start=start,
                    baseline_end=end,
                    nested=nested,
                    text_sha256=_sha256(text),
                )
            )

    # **And the changes no paragraph holds.** A table row's mark is written on
    # the row's properties, outside every paragraph, so the loop above never
    # reaches it. They come last: the paragraph pass finishes first, then the
    # document scan reports its elements in document order among themselves.
    # So ``revisions`` is paragraph-ordered and then row-ordered, not one
    # merged document sequence -- the file gives a row's mark no paragraph to
    # be counted against, and pretending otherwise would put it inside a
    # paragraph it is not in. Nothing in this reader, or in the chain's writer,
    # keys an identity on that order: the derived id is the address plus the
    # count of changes already seen *at that address*, and a row's mark is the
    # first and only change at its own. Each such event carries no paragraph and
    # no baseline place -- the two ``None``s are the file's own fact, not a gap
    # in this reader.
    for element, kind, nested in _scan_outside_paragraphs(document_root):
        marker_view: DocxView = "accepted" if kind in _ACCEPTED_KINDS else "rejected"
        text = _text_in(element, marker_view)
        revisions.append(
            RevisionEvent(
                kind=kind,
                text=text,
                author=element.get(f"{{{W}}}author"),
                date=_parse_date(element.get(f"{{{W}}}date")),
                element_id=element.get(f"{{{W}}}id"),
                locator=DocxLocator(
                    part=_DOCUMENT_PART,
                    element_path=_element_path(element, document_root),
                    view=marker_view,
                    char_start=0,
                    char_end=len(text),
                ),
                paragraph=None,
                baseline_start=None,
                baseline_end=None,
                nested=nested,
                text_sha256=_sha256(text),
            )
        )

    comments, comment_problems = _collect_comments(
        comments_root, markers_by_comment, document_root, baseline_paragraphs
    )
    problems.extend(comment_problems)

    if any(revision.nested for revision in revisions):
        problems.append(
            ExtractionProblem(
                code="docx_nested_revision",
                detail=(
                    "the document holds a revision inside another revision. The "
                    "inner one is reported separately with its own path and text; "
                    "the outer one decides what the two views contain, which is "
                    "what accepting and rejecting mean."
                ),
            )
        )

    return RevisionDocument(
        revisions=tuple(revisions),
        comments=tuple(comments),
        accepted_text="\n".join(accepted_paragraphs),
        rejected_text="\n".join(baseline_paragraphs),
        paragraphs=tuple(accepted_paragraphs),
        baseline_paragraphs=tuple(baseline_paragraphs),
        heading_levels=tuple(heading_levels),
        caption_flags=tuple(caption_flags),
        blocks=_document_blocks(document_root, paragraphs),
        problems=tuple(problems),
    )


class _BytesReader:
    """A file-like object over a bytes buffer, for :mod:`zipfile`.

    ``zipfile`` accepts a file-like object, and the bytes are already in
    memory, so a reader that hands them over is both simpler and safer
    than writing the archive to disk to read it back.
    """

    def __init__(self, data: bytes) -> None:
        self._data = data
        self._position = 0

    def read(self, size: int = -1) -> bytes:
        if size < 0:
            size = len(self._data) - self._position
        chunk = self._data[self._position : self._position + size]
        self._position += len(chunk)
        return chunk

    def seek(self, offset: int, whence: int = 0) -> int:
        if whence == 0:
            self._position = offset
        elif whence == 1:
            self._position += offset
        else:
            self._position = len(self._data) + offset
        return self._position

    def tell(self) -> int:
        return self._position

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True


def _collect_comments(
    comments_root: ElementTree.Element | None,
    markers: dict[str, list[tuple[str, int, int, str]]],
    document_root: ElementTree.Element,
    baseline_paragraphs: list[str],
) -> tuple[list[CommentEvent], list[ExtractionProblem]]:
    """The comments, with their anchors or the reason there is none."""
    problems: list[ExtractionProblem] = []
    events: list[CommentEvent] = []

    if comments_root is None:
        if markers:
            problems.append(
                ExtractionProblem(
                    code="docx_comments_part_absent",
                    detail=(
                        "the document's body refers to comments but the archive has no "
                        "word/comments.xml. The references are reported as unknown "
                        "comments rather than as a document with no comments."
                    ),
                )
            )
        return events, problems

    for comment in comments_root.iter(_TAG["comment"]):
        comment_id = comment.get(f"{{{W}}}id", "")
        text = _comment_body(comment)
        element_path = _element_path(comment, comments_root)
        locator = DocxLocator(
            part=_COMMENTS_PART,
            element_path=element_path,
            view="accepted",
            char_start=0,
            char_end=len(text),
        )
        anchor, anchor_problems = _anchor_for(
            comment_id, markers, document_root, text, baseline_paragraphs
        )
        problems.extend(anchor_problems)
        events.append(
            CommentEvent(
                comment_id=comment_id,
                author=comment.get(f"{{{W}}}author"),
                date=_parse_date(comment.get(f"{{{W}}}date")),
                text=text,
                locator=locator,
                anchor=anchor,
                text_sha256=_sha256(text),
            )
        )

    # A reference to a comment that does not exist is a defect in the file
    # and is reported, not ignored: the reference is real and it points at
    # nothing.
    known = {event.comment_id for event in events}
    for comment_id in markers:
        if comment_id not in known:
            problems.append(
                ExtractionProblem(
                    code="docx_comment_reference_unknown",
                    detail=(
                        f"the body refers to comment {comment_id!r} and the archive "
                        f"holds no such comment. The reference is reported and the "
                        f"comment is not invented."
                    ),
                    location=f"comment {comment_id}",
                )
            )
    return events, problems


def _anchored_text(
    baseline_paragraphs: list[str],
    paragraph: int | None,
    start: int | None,
    end: int | None,
) -> str:
    """The baseline text a comment's range covers.

    **Cut from the same baseline the offsets are into**, so the offset and
    the text agree by construction and a reader can check that they do.

    **Empty when there is no single paragraph the offsets name.** A range
    that starts in one paragraph and ends in another has two offsets into
    two different texts, and no slice is the text the comment covers. The
    reader reports that case as an unknown anchor with its reason named,
    and does not call this with the borrowed end offset at all.
    """
    if paragraph is None or start is None or end is None:
        return ""
    if paragraph < 0 or paragraph >= len(baseline_paragraphs):
        return ""
    baseline = baseline_paragraphs[paragraph]
    if start < 0 or end < start or end > len(baseline):
        return ""
    return baseline[start:end]


def _anchor_for(
    comment_id: str,
    markers: dict[str, list[tuple[str, int, int, str]]],
    document_root: ElementTree.Element,
    comment_text: str,
    baseline_paragraphs: list[str],
) -> tuple[CommentAnchor, list[ExtractionProblem]]:
    """A comment's anchor, or the reason it does not have one.

    **Five ways a comment can fail to have a nameable anchor, and each is
    named.** A range that carries no markers, a range that ends without
    starting, a range that starts without ending, a range whose two
    markers sit in different paragraphs, and a range that closes where it
    opens. They are five different facts, and a reader that reports them
    as one has thrown away the difference between a damaged document and
    an unusual one.

    **An address that names no text is not a text.** The fourth case is the
    one that looks resolvable and is not: Word writes a comment covering
    several paragraphs with its start marker in the first and its end marker
    in the last, and **each marker carries an offset within its own
    paragraph**. The two offsets are therefore offsets into two different
    texts, and the pair names no range that exists. Reporting the start
    offset with the end offset borrowed from the other paragraph would
    store an address that resolves to text nobody wrote — so the anchor is
    reported as unknown, with the reason named, and the paragraph the range
    starts in is kept.

    **And the fifth is the claim nothing backs.** A range that closes
    where it opens covers a *position* — a reviewer commenting on the
    place, not on words. Reporting it as ``resolved`` would store the
    empty string as the text the comment covers and hash that emptiness
    into an integrity value any check reading only "is there a digest"
    accepts, so the anchor is reported as unknown with its reason named,
    the way the four genuinely damaged shapes above are.
    """
    problems: list[ExtractionProblem] = []
    entries = markers.get(comment_id, [])
    starts = [e for e in entries if e[0] == "start"]
    ends = [e for e in entries if e[0] == "end"]

    if not starts and not ends:
        problems.append(
            ExtractionProblem(
                code="docx_comment_unanchored",
                detail=(
                    f"comment {comment_id!r} has no range markers, so the text it "
                    f"covers cannot be located. The comment's body, author and date "
                    f"are reported; the anchor is reported as unknown rather than "
                    f"guessed at the paragraph."
                ),
                location=f"comment {comment_id}",
            )
        )
        return (
            CommentAnchor(
                status="unknown",
                reason="the comment carries no range markers",
                paragraph=None,
                start=None,
                end=None,
                text=None,
            ),
            problems,
        )

    if not starts:
        problems.append(
            ExtractionProblem(
                code="docx_comment_range_unopened",
                detail=(
                    f"comment {comment_id!r} has a range that ends but never starts. "
                    f"The comment is reported with its body and an unknown anchor."
                ),
                location=f"comment {comment_id}",
            )
        )
        return (
            CommentAnchor(
                status="unknown",
                reason="the comment's range ends but never starts",
                paragraph=ends[0][1],
                start=None,
                end=None,
                text=None,
            ),
            problems,
        )

    if not ends:
        problems.append(
            ExtractionProblem(
                code="docx_comment_range_unclosed",
                detail=(
                    f"comment {comment_id!r} has a range that starts but never ends. "
                    f"The comment is reported with its body and an unknown anchor."
                ),
                location=f"comment {comment_id}",
            )
        )
        return (
            CommentAnchor(
                status="unknown",
                reason="the comment's range starts but never ends",
                paragraph=starts[0][1],
                start=None,
                end=None,
                text=None,
            ),
            problems,
        )

    start_entry = starts[0]
    end_entry = ends[0]
    if start_entry[1] != end_entry[1]:
        # **The range spans two paragraphs.** The end offset belongs to the
        # paragraph the range ends in, so pairing it with the start
        # paragraph's offset names a range that cannot exist. The anchor is
        # reported as unknown, and the paragraph the range *starts* in is
        # kept, because that much is a fact about the file.
        problems.append(
            ExtractionProblem(
                code="docx_comment_range_spans_paragraphs",
                detail=(
                    f"comment {comment_id!r} has a range that starts in one paragraph "
                    f"and ends in another. The anchor is reported against the "
                    f"paragraph it starts in, and the reason is named."
                ),
                location=f"comment {comment_id}",
            )
        )
        return (
            CommentAnchor(
                status="unknown",
                reason="the comment's range spans two paragraphs",
                paragraph=start_entry[1],
                start=None,
                end=None,
                text=None,
            ),
            problems,
        )

    if start_entry[2] == end_entry[2]:
        # **A range that closes where it opens is a position, not a
        # passage.** Word writes this when a reviewer comments on *the
        # place* rather than on words — an insertion point, a spot between
        # runs. The paragraph is a fact the file records and is kept, and
        # so is the offset: the range closes where it opens, so ``start``
        # and ``end`` are the same number, and the place the comment sits
        # at travels with the row instead of being dropped with the words
        # it does not cover. ``resolved`` would claim a passage was found
        # and no passage exists: the stored slice would be the empty
        # string, hashed into an integrity value that any check reading
        # only "is there a digest" accepts. And ``unknown`` would claim
        # the reader could not place the comment when the reader did: the
        # place is recorded in the file and reported here. A comment on a
        # place is still a comment, so it is reported with its body, the
        # place it names, and no text -- because the file records no words
        # there.
        problems.append(
            ExtractionProblem(
                code="docx_comment_position_anchor",
                detail=(
                    f"comment {comment_id!r} covers a position, not a passage: its "
                    f"range closes where it opens. The paragraph and the offset the "
                    f"comment sits at are reported, and the anchor carries no text "
                    f"because the file records no words there."
                ),
                location=f"comment {comment_id}",
            )
        )
        return (
            CommentAnchor(
                status="position",
                reason=None,
                paragraph=start_entry[1],
                start=start_entry[2],
                end=end_entry[2],
                text=None,
            ),
            problems,
        )

    return (
        CommentAnchor(
            status="resolved",
            reason=None,
            paragraph=start_entry[1],
            start=start_entry[2],
            end=end_entry[2],
            # **The text is cut only when one paragraph holds both ends.**
            # A range that spans paragraphs has two offsets into two
            # different texts, and no single slice is the text the comment
            # covers — so such a range is not a resolved anchor at all, and
            # it is reported above with its reason.
            text=_anchored_text(
                baseline_paragraphs,
                start_entry[1],
                start_entry[2],
                end_entry[2],
            ),
        ),
        problems,
    )


@register
class DocxAdapter:
    """One unit per paragraph, one per revision, one per comment.

    **The revisions and the comments are units, not a side-channel.** They
    are citable text: the deleted text and the advisor's remark are both
    statements the evidence ledger must be able to check against. A reader
    that reports them without giving them an address would make them
    unreferenceable, which is the same defect as not reporting them.
    """

    kind = SourceKind.DOCX

    def extract(self, data: bytes) -> ExtractionResult:
        document = read_document(data)
        units: list[ExtractedUnit] = []

        for index, paragraph in enumerate(document.paragraphs):
            locator = DocxLocator(
                part=_DOCUMENT_PART,
                element_path=_paragraph_path(index, document),
                view="accepted",
                char_start=0,
                char_end=len(paragraph),
            )
            units.append(ExtractedUnit(locator=locator, text=paragraph))

        for revision in document.revisions:
            units.append(ExtractedUnit(locator=revision.locator, text=revision.text))

        for comment in document.comments:
            units.append(ExtractedUnit(locator=comment.locator, text=comment.text))

        return ExtractionResult(units=tuple(units), problems=document.problems)

    def libraries(self) -> dict[str, str]:
        """No dependency beyond the standard library.

        The reader uses :mod:`zipfile` and :mod:`xml.etree`, both of which
        ship with Python. **Adding a DOCX library would add exactly the
        behaviour this reader exists to avoid**: one that reads ``w:t``
        only, and therefore cannot see a deletion.
        """
        return {}

    def source_modules(self) -> tuple[ModuleType, ...]:
        return (sys.modules[__name__],)


def _paragraph_path(index: int, document: RevisionDocument) -> str:
    """The path of a paragraph, derived from the document's own numbering.

    The reader does not keep the paragraph elements around, so the path is
    rebuilt from the index. That is sound because the paragraphs are
    numbered in document order and the path's step for a paragraph is its
    index among the body's paragraphs.
    """
    return f"/w:document/w:body/w:p[{index + 1}]"
