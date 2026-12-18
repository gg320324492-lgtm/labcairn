"""The edit contract, the plan, and the splice that writes one element.

**What this module is for.** `LC-P3-02` §5.1 asks whether the product can put
an approved change into an **existing** manuscript without damaging what it
did not touch. This module answers that for the option the record adopts:
locate one element's bytes, replace them, change nothing else in the
package. :mod:`labcairn.editing.fidelity` is the measurement that says
whether that claim holds, and :mod:`labcairn.editing.reserialize`,
:mod:`labcairn.editing.library` and :mod:`labcairn.editing.rebuild` are the
options it is compared against.

**Bytes in, bytes out — no path, no file.** Every function here takes a
manuscript's bytes and returns bytes. That is not tidiness.
`src/labcairn/workspace/outputs.py` is the only place in the product that
writes a file, the path-length question around it is §7 of the work orders,
and this ticket owns neither. A seam that returns bytes cannot open a file
at all, so *"the refusal happens before any file is touched"* stops being a
claim about an order of operations and becomes a property of the type.

**Why the located unit is a run and not a character range.** A range that
ended in the middle of a run would have the seam invent a run boundary the
file does not have — and an invented boundary is a structural change to the
region the edit was said not to touch. So an edit names the **whole text of
one plain run**, or of a **contiguous sequence of them**, and a change that
would cut a run in half is refused rather than approximated. The sequence is
what a real manuscript forces: superscripts, subscripts, a bolded phrase and
the runs a reviewer's tracked change left behind all split one sentence across
several runs, and refusing those paragraphs would refuse most of a marked
paper. The seam replaces each run of the sequence in place, so the structure
between them — an existing ``w:ins``, a comment boundary — is carried, not
cut out with the passage.

**Why two forms and not one.** A marked draft records the change as a
tracked revision, so the host can see who proposed it and take it back; a
clean draft writes it in as ordinary text, which is what execution plan §4's
*"the clean draft matches the approved edits"* speaks of. Both come from one
plan, so the difference between them is the mark and nothing else.
"""

from __future__ import annotations

import io
import re
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from labcairn.editing.survey import (
    DOCUMENT_PART,
    TAG_CLASS,
    UNEDITABLE_CLASSES,
    PackageSurvey,
    Span,
    Spans,
    StructureClass,
    element_spans,
    element_text,
    inside_field,
    survey,
)

__all__ = [
    "ApprovedEdit",
    "DraftForm",
    "EditRefusedError",
    "Plan",
    "PlanSegment",
    "Refusal",
    "clean_payload",
    "draft_bytes",
    "marked_payload",
    "package_bytes_with_part",
    "plan_edit",
    "read_part",
    "splice",
    "surgical_bytes",
]

#: The date form ``w:date`` carries: ISO-8601 with an offset. Checked rather
#: than trusted, because a date Word cannot parse is a repair prompt with our
#: author name on it.
_DATE: Final[re.Pattern[str]] = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$"
)

#: Every spelling of the revision-id attribute the byte scan will treat as
#: taken. A document may carry ``w:id`` and ``w14:id``; both are integers
#: Word keeps unique, and a collision ties two changes together.
_ID_ATTRIBUTE: Final[re.Pattern[bytes]] = re.compile(rb'[A-Za-z0-9]+:id="(-?\d+)"')

_PRESERVE: Final[str] = 'xml:space="preserve"'

#: Word's rendered-page cache marker. It carries no text and Word rebuilds it
#: on open, but it still sits inside the run as a child element. It is the
#: only non-text child a plain run may carry besides its properties.
_PAGE_BREAK_MARKER: Final[str] = "w:lastRenderedPageBreak"


class DraftForm(StrEnum):
    """The two exports one approved edit produces."""

    MARKED = "marked"
    CLEAN = "clean"


@dataclass(frozen=True)
class Refusal:
    """Why the write-back produces no bytes, and what a person does instead.

    ``reason`` is the code a support-matrix row carries; ``handover`` is the
    sentence the operator is given, because §5.7 item 3 says *"refused **or
    handed to a person**"*. A refusal with no next sentence is a dead end,
    and a dead end is how an operator learns to work around a gate.
    """

    reason: str
    detail: str
    handover: str


class EditRefusedError(Exception):
    """The plan was refused. Raised before any byte of output exists."""

    def __init__(self, refusal: Refusal) -> None:
        super().__init__(f"{refusal.reason}: {refusal.detail}")
        self.refusal = refusal


@dataclass(frozen=True)
class ApprovedEdit:
    """One change a person has approved, addressed the way the seam addresses text.

    ``paragraph`` is the **1-based** ordinal of a ``w:p`` in document order.
    That is the seam's own coordinate, and it is **not** the reader's:
    :func:`labcairn.material.ooxml.read_document` numbers paragraphs from
    **0**, and a :class:`~labcairn.papers.feedback.FeedbackEvent` carries
    that 0-based number in ``anchor_paragraph``. The conversion is the
    caller's, and a caller that skips it writes one paragraph early.
    ``old_text`` is the **whole** text of one plain run inside it, or the
    whole text of an unbroken sequence of adjacent plain runs — the
    concatenation the accepted view reads, with no boundary falling inside a
    run.
    """

    part: str
    paragraph: int
    old_text: str
    new_text: str
    author: str
    #: ISO-8601 with an offset, the way ``w:date`` carries it. Never read
    #: from the clock: a test that stamps the wall clock cannot reproduce
    #: its own bytes an hour later.
    date: str
    #: The model's own one-line reason for the replacement, when it gave
    #: one. ``None`` is the honest absence: an answer that ignored the
    #: instruction is kept as the replacement with no grounds, never
    #: repaired with a sentence the loop wrote for it.
    grounds: str | None = None


@dataclass(frozen=True)
class PlanSegment:
    """One plain run inside the located passage.

    **A passage is a sequence of these, and the seam rewrites each in place.**
    The run's element name is kept **as written** — the seam spells everything
    it emits with the prefix the file already uses, because a prefix is how
    ``mc:Ignorable`` and ``mc:Choice Requires`` name what they mean. The
    ``w:rPr`` bytes are kept verbatim: copying them is what keeps this
    sentence's formatting while the sentence changes.
    """

    #: Byte span of this run within the part.
    start: int
    end: int
    run_tag: str
    run_properties: bytes
    #: This run's text with the escapes resolved, for the deletion payload.
    old_text: str
    #: The run's ``w:lastRenderedPageBreak`` bytes that preceded its ``w:t``,
    #: verbatim, so the rewrite carries the marker instead of dropping it.
    markers_before: bytes
    #: The run's ``w:lastRenderedPageBreak`` bytes that followed its ``w:t``.
    markers_after: bytes


@dataclass(frozen=True)
class Plan:
    """One located passage, and what will be written in its place.

    **The passage is one run or several adjacent ones.** ``segments`` are the
    plain runs the edit's text covers, in document order; ``run_start`` and
    ``run_end`` are their byte envelope, which is the span every fidelity
    comparison treats as the region the seam wrote. The rewrite replaces each
    segment in place, so the bytes between them — a reviewer's insertion, a
    comment boundary, a hyperlink wrap — are carried untouched instead of
    being cut out with the passage.
    """

    edit: ApprovedEdit
    survey: PackageSurvey
    #: Byte envelope of the located passage within the part.
    run_start: int
    run_end: int
    #: The located text with the escapes resolved, for the deletion payload.
    old_text: str
    #: Two fresh ids that collide with no id already in the part. A tuple of
    #: any length, because :func:`_free_ids` is written for "some ids" and a
    #: fixed-length annotation would let the function and the type disagree.
    revision_ids: tuple[str, ...]
    #: The plain runs the located text covers, in document order.
    segments: tuple[PlanSegment, ...]


def _refuse(reason: str, detail: str, handover: str) -> EditRefusedError:
    return EditRefusedError(Refusal(reason=reason, detail=detail, handover=handover))


def read_part(data: bytes, name: str) -> bytes:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            return archive.read(name)
    except (zipfile.BadZipFile, KeyError, OSError) as exc:
        raise _refuse(
            "package_unreadable",
            f"the package gives no {name} to plan against: {type(exc).__name__}: {exc}",
            "re-import the manuscript; nothing was written",
        ) from exc


def _free_ids(part: bytes, wanted: int) -> tuple[str, ...]:
    """``wanted`` revision ids, smallest first, colliding with none in the part."""
    taken = {int(match) for match in _ID_ATTRIBUTE.findall(part)}
    out: list[str] = []
    candidate = 1
    while len(out) < wanted:
        if candidate not in taken:
            out.append(str(candidate))
        candidate += 1
    return tuple(out)


def _children(parent: Span, spans: Spans) -> tuple[Span, ...]:
    """The elements whose parent **is this element**, not one like it.

    **Depth and containment, both.** Every run spells ``w:r``, so a check on
    the parent's *tag* would make one run a child of another run somewhere
    else in the document as soon as the two overlap by bytes — which a text
    box guarantees: the box's run sits inside the body run that carries the
    drawing. Tag equality alone then reads the box's text node as the body
    sentence's, and the seam edits a figure's caption believing it wrote a
    paragraph. ``depth == parent.depth + 1`` plus containment makes the
    relation a fact about this tree, not about a name.
    """
    return tuple(
        span
        for span in spans.every
        if parent.holds(span) and span.depth == parent.depth + 1 and span is not parent
    )


def run_text_nodes(run: Span, spans: Spans) -> tuple[Span, ...]:
    """The ``w:t`` nodes of one run, direct children only, in document order.

    **Only ``w:t``.** ``w:delText`` sits inside a ``w:del`` and belongs to
    the rejected view; treating it as a run's text would let an edit replace
    words the file says are already deleted, which is the read side's
    two-view rule thrown away on the way to the write.
    """
    return tuple(child for child in _children(run, spans) if child.tag == "w:t")


def run_text(part: bytes, run: Span, spans: Spans) -> str:
    """The text a run carries, its escapes resolved."""
    return "".join(element_text(part, span) for span in run_text_nodes(run, spans))


def run_is_plain(run: Span, spans: Spans) -> bool:
    """Whether the run is its properties, one text node and page-break markers.

    **What is allowed.** Word writes ``w:lastRenderedPageBreak`` inside a run
    at every page boundary it has rendered. The marker carries no text, Word
    rebuilds it on open, and a run carrying it is still ordinary text that the
    splice can replace — provided the marker is carried through the rewrite
    (see :func:`marked_payload` and :func:`clean_payload`). No other tag is
    admitted.

    **What disqualifies a run.** A second text node means a break or a tab
    sits between them, and a ``w:tab``, ``w:br`` or ``w:cr`` child says the
    same thing in the file's own words. Any child other than ``w:rPr``,
    ``w:t`` and ``w:lastRenderedPageBreak`` disqualifies the run, because the
    splice would drop it, and dropping a tab or a break is a change to a
    region the edit did not name.
    """
    if len(run_text_nodes(run, spans)) != 1:
        return False
    allowed = {"w:rPr", "w:t", _PAGE_BREAK_MARKER}
    return all(child.tag in allowed for child in _children(run, spans))


def _accepted_plain_runs(part: bytes, paragraph: Span, spans: Spans) -> tuple[Span, ...]:
    """The paragraph's plain runs as the accepted view reads them.

    **The view is the point.** A run inside ``w:del`` or ``w:moveFrom`` carries
    text the accepted manuscript does not show, and a run inside ``w:ins`` or
    ``w:moveTo`` is ordinary text once the change is accepted. So the sequence
    an edit's text is matched against is the paragraph's plain ``w:t`` runs in
    an accepted-view wrapper or in no wrapper at all. A run carrying no text is
    left out: it covers no character the edit can name, and counting it as a
    possible boundary would make every adjacent match ambiguous.

    **The ancestor check is not redundant with the ``w:t`` rule.** A plain
    deletion spells its text ``w:delText``, which ``run_is_plain`` already
    refuses. But a host writes ``w:del`` wrapping ``w:ins`` when one reviewer
    inserts into a passage another has deleted, and the inner run then carries
    ``w:t`` — the insertion's own spelling. That run appears in **neither**
    view: the accepted one drops it through the outer deletion and the rejected
    one through the inner insertion. Without this check the seam plans an edit
    into words no reading of the manuscript shows.

    **"Plain" is still required.** A run with a tab, a break, a second text
    node or any other child the seam does not carry cannot be replaced
    without dropping something the edit did not name. Such a run also
    contributes no text to this sequence, so a passage that crosses one
    refuses rather than approximating it. A ``w:lastRenderedPageBreak`` is
    the one non-text child admitted, and the rewrite carries it verbatim.
    """
    return tuple(
        run
        for run in spans.runs_inside(paragraph)
        if run_is_plain(run, spans)
        and not ({"w:del", "w:moveFrom"} & set(run.ancestors))
        and run_text(part, run, spans) != ""
    )


def _located_windows(
    part: bytes, runs: tuple[Span, ...], wanted: str, spans: Spans
) -> list[tuple[int, int]]:
    """Every unbroken run sequence whose concatenated text is ``wanted``.

    **Each boundary is a run boundary, and both are.** The first run's text
    starts the passage and the last run's text ends it; nothing is cut in the
    middle, because the seam's payload replaces a whole run's text node and a
    half-run boundary would be a boundary the file does not have. Returning
    every window — not the first — is what keeps ``text_ambiguous`` honest: a
    passage that fits two different sequences would have the seam choose which
    run's formatting to keep and which structure to rewrite, and that choice is
    not the edit's.
    """
    texts = [run_text(part, run, spans) for run in runs]
    windows: list[tuple[int, int]] = []
    for first in range(len(texts)):
        carried = ""
        for end in range(first, len(texts)):
            carried += texts[end]
            if carried == wanted:
                windows.append((first, end))
                break
            if len(carried) >= len(wanted):
                # Every later window starts with this prefix and is longer.
                break
    return windows


def plan_edit(data: bytes, edit: ApprovedEdit) -> Plan:
    """Locate the element an edit replaces, or refuse, producing no bytes.

    **The order of the checks is the claim.** The package is surveyed before
    a single element is located: a manuscript the seam must not rewrite at
    all — one carrying a macro part, or a change aimed at a header — is
    refused without the seam ever claiming it found the passage. Location
    comes second, and the region's own structure third. Nothing here opens a
    file, so a refusal has no side effect to undo.
    """
    if not _DATE.match(edit.date):
        raise _refuse(
            "date_not_iso_8601",
            f"the edit stamps w:date {edit.date!r}, which is not ISO-8601 with an offset",
            "a person re-stamps the edit from the injected clock",
        )

    try:
        package_survey = survey(data)
    except ValueError as exc:
        # **The package is refused, not raised over.** ``survey`` reports bytes
        # that are not a Word package — the same finding the read side calls
        # ``docx_unreadable`` — in a ``ValueError``. Letting it escape would
        # reach the operator as a traceback and be recorded as a refusal
        # nowhere, and §5.7 item 3 asks for a refusal with a name.
        raise _refuse(
            "package_unreadable",
            str(exc),
            "a person re-imports the manuscript; the write-back produced no bytes",
        ) from exc

    if edit.part != DOCUMENT_PART:
        raise _refuse(
            "part_outside_support_matrix",
            f"the edit is aimed at {edit.part} and the seam rewrites {DOCUMENT_PART} only",
            "hand the change to a person: a header, a footer and a comment body are "
            "not body paragraphs, and this run measured no part but the document",
        )

    blocked = sorted(package_survey.blocked(), key=str)
    if blocked:
        where = "; ".join(
            f"{structure.value} in {', '.join(package_survey.seen_in.get(structure, ('?',)))}"
            for structure in blocked
        )
        raise _refuse(
            "package_outside_support_matrix",
            f"the package carries {', '.join(s.value for s in blocked)} ({where}): "
            "carried through the substitute rewrite, never opened by it",
            "hand the file to a person and record the change as a remark, so a macro "
            "or a bound part is not silently rewritten",
        )

    if edit.old_text == edit.new_text:
        raise _refuse(
            "edit_changes_nothing",
            "the approved text is the text already there",
            "a person records the approval without a write",
        )

    part = read_part(data, edit.part)
    spans = element_spans(part)
    if not 1 <= edit.paragraph <= len(spans.paragraphs):
        raise _refuse(
            "paragraph_absent",
            f"the part holds {len(spans.paragraphs)} paragraphs and the edit names "
            f"number {edit.paragraph}",
            "a person re-reads the manuscript and re-addresses the edit",
        )

    paragraph = spans.paragraphs[edit.paragraph - 1]
    candidates = _accepted_plain_runs(part, paragraph, spans)

    if not candidates:
        raise _refuse(
            "paragraph_holds_no_plain_run",
            f"paragraph {edit.paragraph} holds no run carrying exactly one plain text "
            "node, so there is nothing the seam can replace",
            "hand the paragraph to a person: the seam has nothing there to replace",
        )

    windows = _located_windows(part, candidates, edit.old_text, spans)
    if not windows:
        raise _refuse(
            "text_not_located",
            f"no unbroken sequence of plain runs in paragraph {edit.paragraph} carries "
            "the whole text the edit names: the seam replaces whole runs, never part of "
            "one",
            "re-read the paragraph and re-address the edit, or hand it to a person",
        )
    if len(windows) > 1:
        raise _refuse(
            "text_ambiguous",
            f"the text occurs in {len(windows)} plain-run sequences of "
            f"paragraph {edit.paragraph}, and a seam that wrote to the first would be "
            "guessing which occurrence the reviewer meant",
            "widen the edit's text until one occurrence answers, or hand it to a person",
        )

    first, last = windows[0]
    matched = candidates[first : last + 1]
    for run in matched:
        inside = {TAG_CLASS[tag] for tag in (*run.ancestors, run.tag) if tag in TAG_CLASS}
        if inside_field(run, spans):
            inside = inside | {StructureClass.FIELDS}
        refused = sorted(inside & UNEDITABLE_CLASSES, key=str)
        if refused:
            raise _refuse(
                "target_inside_unsupported_structure",
                f"the located passage includes a run inside "
                f"{', '.join(s.value for s in refused)} at bytes {run.start}-{run.end}: "
                "the seam emits plain runs and this run never measured emitting that "
                "structure",
                f"hand paragraph {edit.paragraph} to a person so the host rewrites the "
                "structure itself",
            )

    return Plan(
        edit=edit,
        survey=package_survey,
        run_start=matched[0].start,
        run_end=matched[-1].end,
        old_text=edit.old_text,
        revision_ids=_free_ids(part, 2),
        segments=tuple(_segment(part, spans, run) for run in matched),
    )


def _segment(part: bytes, spans: Spans, run: Span) -> PlanSegment:
    """One matched run, with its properties and page-break markers kept verbatim."""
    before, after = _page_break_markers(part, run, spans)
    return PlanSegment(
        start=run.start,
        end=run.end,
        run_tag=run.tag,
        run_properties=_properties(part, run, spans),
        old_text=run_text(part, run, spans),
        markers_before=before,
        markers_after=after,
    )


def _properties(part: bytes, run: Span, spans: Spans) -> bytes:
    """The located run's ``w:rPr`` bytes, verbatim, or ``b""``."""
    for child in _children(run, spans):
        if child.tag == "w:rPr":
            return part[child.start : child.end]
    return b""


def _page_break_markers(part: bytes, run: Span, spans: Spans) -> tuple[bytes, bytes]:
    """The run's ``w:lastRenderedPageBreak`` bytes, split around its ``w:t``.

    Each marker is kept as the exact bytes it occupies in the part, so the
    rebuilt run does not re-spell Word's rendering cache marker. The split
    keeps each marker on the side of the text where the file put it. Only
    called for a run :func:`run_is_plain` accepted, which has one ``w:t``.
    """
    children = _children(run, spans)
    text_index = next(index for index, child in enumerate(children) if child.tag == "w:t")
    before = b"".join(
        part[child.start : child.end]
        for child in children[:text_index]
        if child.tag == _PAGE_BREAK_MARKER
    )
    after = b"".join(
        part[child.start : child.end]
        for child in children[text_index + 1 :]
        if child.tag == _PAGE_BREAK_MARKER
    )
    return before, after


def _prefix(run_tag: str) -> str:
    """``w:r`` → ``w:``: the prefix the file already uses, or ``""``."""
    return run_tag.split(":", 1)[0] + ":" if ":" in run_tag else ""


def escape(text: str) -> str:
    """Escape text for a text node: the three characters that can break one.

    A quote inside ``<w:t>`` is not special and escaping it would put a
    backslash-free but pointless ``&quot;`` in the reviewer's sentence.
    """
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _stamp(plan: Plan, prefix: str) -> str:
    return f'{prefix}author="{escape(plan.edit.author)}" {prefix}date="{escape(plan.edit.date)}"'


def marked_payload(plan: Plan, segment: PlanSegment, *, carries_new_text: bool) -> bytes:
    """One segment of the edit as a tracked change.

    **The first segment carries the new text; every other one only deletes
    its own.** Writing the new sentence once, at the passage's first run, is
    what keeps it one insertion in the host's revision pane instead of one
    per formatting split. The later runs are emptied by deleting their
    ``w:delText``, which leaves their parent — a reviewer's ``w:ins``, a
    hyperlink — exactly where the file had it.

    **The run's own properties are copied into both branches.** A reviewer
    who bolded a phrase and then approved a wording change should not get
    the bold back only after they accept it.

    **A ``w:lastRenderedPageBreak`` is carried once, not copied into both
    branches.** One original run becomes a deleted run and an inserted run;
    placing the marker in both would emit a single page-break cache position
    twice. It is carried verbatim on the accepted run — the ``w:ins`` branch
    when this segment carries the new text — keeping the accepted view's
    rendering marker where the file had it. A later segment that only deletes
    its own text has no inserted run, so its marker stays on its ``w:del``
    run rather than disappearing.
    """
    prefix = _prefix(segment.run_tag)
    run = f"{prefix}r"
    props = segment.run_properties.decode("utf-8")
    before = segment.markers_before.decode("utf-8")
    after = segment.markers_after.decode("utf-8")
    delete_id, insert_id = plan.revision_ids
    stamp = _stamp(plan, prefix)
    deleted_before, deleted_after = ("", "") if carries_new_text else (before, after)
    deleted = (
        f'<{prefix}del {stamp} {prefix}id="{delete_id}">'
        f"<{run}>{props}{deleted_before}<{prefix}delText {_PRESERVE}>"
        f"{escape(segment.old_text)}"
        f"</{prefix}delText>{deleted_after}</{run}></{prefix}del>"
    )
    if not carries_new_text:
        return deleted.encode()
    inserted = (
        f'<{prefix}ins {stamp} {prefix}id="{insert_id}">'
        f"<{run}>{props}{before}<{prefix}t {_PRESERVE}>{escape(plan.edit.new_text)}"
        f"</{prefix}t>{after}</{run}></{prefix}ins>"
    )
    return f"{deleted}{inserted}".encode()


def clean_payload(plan: Plan, segment: PlanSegment, *, carries_new_text: bool) -> bytes:
    """One segment of the edit as ordinary text, with no mark of a change.

    A segment that does not carry the new text becomes an empty run: its old
    words are gone, but its element stays where the file had it, so a wrapper
    around it is not left open or emptied.

    **A ``w:lastRenderedPageBreak`` is carried verbatim in the rebuilt run**,
    on the same side of the text where the file had it. The marker is a
    rendering cache, not text, and dropping it would change a byte of the
    run the edit did not name; carrying it keeps the paragraph's markup hole
    for hole.
    """
    prefix = _prefix(segment.run_tag)
    run = f"{prefix}r"
    props = segment.run_properties.decode("utf-8")
    before = segment.markers_before.decode("utf-8")
    after = segment.markers_after.decode("utf-8")
    if not carries_new_text:
        return f"<{run}>{props}{before}{after}</{run}>".encode()
    return (
        f"<{run}>{props}{before}<{prefix}t {_PRESERVE}>{escape(plan.edit.new_text)}"
        f"</{prefix}t>{after}</{run}>"
    ).encode()


def splice(part: bytes, start: int, end: int, payload: bytes) -> bytes:
    """Replace ``part[start:end]`` with ``payload`` and touch no other byte.

    **This one line is the seam's fidelity claim**, which is why it is a
    function of its own with a witness of its own: everything else in this
    module decides *where* to cut, and this decides that nothing else moves.
    """
    return part[:start] + payload + part[end:]


def package_bytes_with_part(original: bytes, name: str, replacement: bytes) -> bytes:
    """The package with one part replaced and every other entry carried verbatim.

    **Entry order, dates, compression type, attributes and the creator
    system come from the source entry's own ``ZipInfo``.** A package that
    re-sorted its parts or restamped their dates would put a difference in
    every file the edit did not name, and the fidelity report would then be
    measuring the container rather than the seam.
    """
    out = io.BytesIO()
    with (
        zipfile.ZipFile(io.BytesIO(original)) as source,
        zipfile.ZipFile(out, "w") as target,
    ):
        for info in source.infolist():
            payload = replacement if info.filename == name else source.read(info.filename)
            carried = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            carried.compress_type = info.compress_type
            carried.external_attr = info.external_attr
            carried.internal_attr = info.internal_attr
            carried.create_system = info.create_system
            carried.create_version = info.create_version
            carried.comment = info.comment
            target.writestr(carried, payload)
    return out.getvalue()


def surgical_bytes(data: bytes, edit: ApprovedEdit, form: DraftForm) -> bytes:
    """Plan the edit and write it, in one call, for a caller that has no plan yet.

    **The two-step form stays.** :func:`plan_edit` is the half that can refuse
    and the half that touches nothing, and an operator who wants to show a
    person the plan before any bytes exist uses it directly. This is the
    convenience over the pair, for the measurement harness.
    """
    return draft_bytes(data, plan_edit(data, edit), form)


def draft_bytes(data: bytes, plan: Plan, form: DraftForm) -> bytes:
    """The manuscript with the planned edit written in one of the two forms.

    **Right to left, one splice per segment.** Each segment is replaced in
    its own place, so a reviewer's insertion or a hyperlink between two
    segments is carried rather than cut out with the passage. Working from
    the end keeps every earlier segment's offsets valid while the part grows
    or shrinks.
    """
    part = read_part(data, plan.edit.part)
    payloads = marked_payload if form is DraftForm.MARKED else clean_payload
    last = len(plan.segments) - 1
    for index in range(last, -1, -1):
        segment = plan.segments[index]
        part = splice(
            part,
            segment.start,
            segment.end,
            payloads(plan, segment, carries_new_text=index == 0),
        )
    return package_bytes_with_part(data, plan.edit.part, part)


#: The refusal reasons the seam can give, and the class each names. The
#: support matrix prints this list, and ``tests/test_docx_edit_records.py``
#: reddens when a reason appears here that no witness produces: a refusal
#: nothing exercises is a refusal that will be refactored away.
REFUSALS: Final[Mapping[str, str]] = {
    "date_not_iso_8601": "the edit's own stamp is not the form the format declares",
    "part_outside_support_matrix": "the change is aimed at a part the seam does not rewrite",
    "package_outside_support_matrix": "the package carries a part class never rewritten here",
    "edit_changes_nothing": "there is no change to write",
    "package_unreadable": "the bytes are not a package the seam can plan against",
    "paragraph_absent": "the address names no paragraph",
    "paragraph_holds_no_plain_run": ("the paragraph holds nothing a run splice can replace"),
    "text_not_located": (
        "the passage is not the whole text of any run or unbroken sequence of runs"
    ),
    "text_ambiguous": ("the passage occurs more than once, so the seam would be guessing"),
    "target_inside_unsupported_structure": (
        "the passage sits inside a class the seam may carry but not write"
    ),
}
