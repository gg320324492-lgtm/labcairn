"""The title a manuscript version carries, derived from its material.

**One derivation, two readers.** The home's project cards and the task
switcher name the same material, and they must not name it two ways. The
title is the manuscript's own first paragraph, read from the current
extraction of the version's source; when the material has no extracted text
yet it falls back to the version's own label, then to the ingested file's
display name. ``title_source`` says which of the four answers produced the
title.

**Why a task's title is derived rather than stored.** A task's stored
``title`` is the name it was created with — ``pilot`` in the hosted pilot
workspace — and a name written down at creation is a second place to keep a
manuscript's name in step with the file it came from. The switcher shows the
title of the newest manuscript version bound to the task, so a task bound to
a manuscript is named by that manuscript's content, and a task bound to no
manuscript keeps its stored title.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Final

from sqlalchemy import select
from sqlalchemy.orm import Session

from labcairn.application.context import ApplicationContext
from labcairn.db.models import PaperVersionRow, SourceRow, SourceTextRow

#: The closed vocabulary for a derived title's source.
TITLE_FROM_CONTENT: Final[str] = "content_first_paragraph"
TITLE_FROM_VERSION_LABEL: Final[str] = "version_label"
TITLE_FROM_SOURCE_NAME: Final[str] = "source_display_name"
TITLE_ABSENT: Final[str] = "none"

#: The cap on a paragraph-derived title, in characters. A paragraph is not a
#: title; the card shows the opening of one, with an ellipsis when it was cut,
#: so a long opening does not become a wall of text on the card.
_TITLE_MAX_CHARS: Final[int] = 120

#: Markdown syntax at the opening of a paragraph: an ATX heading marker
#: (one to six `#` followed by whitespace or the end of the line), a list
#: marker (bullet or ordered, followed by whitespace), and the optional
#: closing run of `#` characters an ATX heading may carry.
_ATX_HEADING: Final[re.Pattern[str]] = re.compile(r"^#{1,6}(?=[ \t]|$)")
_LIST_MARKER: Final[re.Pattern[str]] = re.compile(r"^(?:[-+*]|[0-9]{1,9}[.)])[ \t]+")
_ATX_CLOSING: Final[re.Pattern[str]] = re.compile(r"[ \t]+#+[ \t]*$")


def _locator_number(value: int | None) -> int:
    """A locator's numeric position; an absent one sorts before a numbered row.

    The locator columns are nullable by schema, so a row may carry no page or
    line number. That is a missing position, not a measured zero; the explicit
    ``None`` test keeps the reading order total without folding an unknown
    measurement into a number.
    """
    return 0 if value is None else value


def _reading_order(row: SourceTextRow, index: int) -> tuple[object, ...]:
    """Where one extracted text row stands in its material's reading order.

    The locator kinds are different shapes, so each gets its own key. For a
    DOCX the main document part comes before the other parts, the accepted
    view before the rejected one, a whole paragraph before a span inside it,
    and the element path's indices give the document order. The path is kept
    as a nested tuple so its components are compared with other path
    components and never with a row index; the numeric indices are compared
    as numbers, because ``w:p[10]`` sorts before ``w:p[2]`` as text.
    """
    if row.locator_kind == "docx":
        path = tuple(int(part) for part in re.findall(r"\[(\d+)\]", row.docx_element_path or ""))
        return (
            0,
            0 if row.docx_part == "word/document.xml" else 1,
            0 if row.docx_view == "accepted" else 1,
            0 if row.docx_char_start is None else 1,
            path,
            index,
        )
    if row.locator_kind == "pdf":
        return (1, _locator_number(row.page), index)
    if row.locator_kind == "text":
        return (2, _locator_number(row.line_start), index)
    if row.locator_kind == "pptx":
        return (3, _locator_number(row.pptx_slide), _locator_number(row.pptx_position), index)
    if row.locator_kind in {"csv", "xlsx"}:
        return (4, _locator_number(row.row_number), index)
    if row.locator_kind == "meeting":
        return (5, _locator_number(row.meeting_record_index), index)
    return (9, index)


def _title_candidate(row: SourceTextRow) -> bool:
    """Whether one extracted row may supply the manuscript's title.

    A DOCX package carries comments in ``word/comments.xml`` as rows of
    their own. The title is the manuscript's own opening, so only the main
    document part is a candidate; other parts stay in the extraction for
    citation and search but never name the card.
    """
    if row.locator_kind == "docx":
        return row.docx_part == "word/document.xml"
    return True


def _first_paragraph(rows: Sequence[SourceTextRow]) -> str | None:
    """The first non-empty extracted paragraph, in reading order.

    A PDF row is one page whose text keeps the page's line breaks; its title
    is the first non-empty line of the first page, not every line on the page
    joined together. Markdown, XLSX and the other locator kinds keep their
    whole-row paragraph behavior.
    """
    candidates = [
        (index, row)
        for index, row in enumerate(rows)
        if (row.text or "").strip() and _title_candidate(row)
    ]
    if not candidates:
        return None
    _, first = min(candidates, key=lambda item: _reading_order(item[1], item[0]))
    if first.locator_kind == "pdf":
        for line in (first.text or "").splitlines():
            if line.strip():
                return line.strip()
        return None
    return first.text


def _without_markdown_title_markers(text: str) -> str:
    """The opening text with Markdown title syntax removed.

    Extracted Markdown keeps the author's line as written, so a manuscript
    opening with `# Title` stores the marker too. A title names the words
    rather than the syntax: leading list markers (including one wrapping a
    heading, as in `- # Title`) and one ATX heading marker are removed, while
    a paragraph without such a marker is left as written apart from
    surrounding whitespace.
    """
    remaining = text.strip()
    while True:
        marker = _LIST_MARKER.match(remaining)
        if marker is None:
            break
        remaining = remaining[marker.end() :].lstrip()
    heading = _ATX_HEADING.match(remaining)
    if heading is not None:
        remaining = remaining[heading.end() :].lstrip()
        remaining = _ATX_CLOSING.sub("", remaining).strip()
    return remaining


def _title_excerpt(text: str) -> str:
    """One line of the opening text, capped so it reads as a title."""
    cleaned = _without_markdown_title_markers(text)
    collapsed = re.sub(r"\s+", " ", cleaned).strip()
    if not collapsed:
        return ""
    if len(collapsed) <= _TITLE_MAX_CHARS:
        return collapsed
    return collapsed[: _TITLE_MAX_CHARS - 1].rstrip() + "…"


def _content_title(context: ApplicationContext, version_id: str) -> str | None:
    """The opening paragraph of the version's extracted material, if any."""
    from labcairn.db.materials import current_texts

    session = context.store.session
    version = session.get(PaperVersionRow, version_id)
    if version is None:
        return None
    source = session.scalar(select(SourceRow).where(SourceRow.source_id == version.source_id))
    if source is None:
        return None
    rows = current_texts(session, source_content_sha256=source.content_sha256)
    first = _first_paragraph(rows)
    if first is None or not first.strip():
        return None
    excerpt = _title_excerpt(first)
    return excerpt or None


def title_for_version(context: ApplicationContext, version_id: str) -> tuple[str | None, str]:
    """The material's first paragraph, then the version's label, then its
    file's name, then nothing."""
    session = context.store.session
    version = session.get(PaperVersionRow, version_id)
    if version is None:
        return None, TITLE_ABSENT
    content = _content_title(context, version_id)
    if content:
        return content, TITLE_FROM_CONTENT
    label = (version.version_label_raw or "").strip()
    if label:
        return label, TITLE_FROM_VERSION_LABEL
    display_name = session.scalar(
        select(SourceRow.display_name).where(SourceRow.source_id == version.source_id)
    )
    if display_name and display_name.strip():
        return display_name.strip(), TITLE_FROM_SOURCE_NAME
    return None, TITLE_ABSENT


def newest_bound_version_id(session: Session, bound_source_ids: Sequence[str]) -> str | None:
    """The newest manuscript version whose source this task binds, if any.

    A task binds *sources*, and a source becomes a manuscript version when
    the version graph records it. The newest version is ordered by
    ``created_at`` and then by ``version_id``, so two versions recorded in
    the same instant still have one answer.
    """
    source_ids = tuple(str(source_id) for source_id in bound_source_ids)
    if not source_ids:
        return None
    return session.scalar(
        select(PaperVersionRow.version_id)
        .where(PaperVersionRow.source_id.in_(source_ids))
        .order_by(PaperVersionRow.created_at.desc(), PaperVersionRow.version_id.desc())
        .limit(1)
    )


__all__ = [
    "TITLE_ABSENT",
    "TITLE_FROM_CONTENT",
    "TITLE_FROM_SOURCE_NAME",
    "TITLE_FROM_VERSION_LABEL",
    "newest_bound_version_id",
    "title_for_version",
]
