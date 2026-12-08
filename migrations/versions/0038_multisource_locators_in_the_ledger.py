"""the ledger admits the two locator kinds P4-MS added

Revision ID: 0038
Revises: 0037
Create Date: 2026-12-08

**Why this revision exists.** Phase 4's multi-source line added two locator
kinds -- ``pptx`` (0026) and ``meeting`` (0028) -- and each got its own
index table. Neither got a place in the evidence ledger: ``to_text_row``
dispatched on five concrete locator types and raised ``TypeError: no row
shape`` for the other two, and behind that the schema had no columns and no
vocabulary to hold them. So ``sources ingest`` reported a deck and a
transcript as **failed**, and ``task create`` refused the workspace with
``material_incomplete`` -- while the deck and meeting routes read both files
happily through their own indexes. The measurement is in
``docs/acceptance/P4-G3-multisource-exercises-2026-12-08.md`` §2.4.

**Two walls, and this revision is both.** A missing branch in
``to_text_row`` is a code change; the missing columns and vocabulary are
this migration. Fixing one without the other would move the failure from a
``TypeError`` to a CHECK violation, which is the same refusal wearing a
different message.

**The address is the locator's own fields, and nothing is inferred.** A
deck address is the 1-based slide, the object's 1-based position within it
and the object's kind -- the three fields ``PptxLocator`` carries, and the
three ``0026``'s index already stores. A meeting address is the record's
shape (``entry`` or ``paragraph``), its 1-based ordinal and, for an entry
only, the container's timestamp. The meeting rules are ``0028``'s own
(``meeting_index_entry_is_timed`` and its paragraph twin) repeated here,
because a ledger row that says "paragraph" and carries a time is a row no
reader produced.

**The five existing shape checks are widened, and that widening is
load-bearing.** Each of them is exhaustive: it names every typed column and
says the ones a kind does not use are NULL. Without the new NULL clauses a
row could claim to be a PDF page *and* a slide *and* a transcript entry at
once -- a row no conforming code can produce and none can consume. The DOCX
check set that precedent in 0009 and this revision follows it.

**``sources.kind`` widens by two as well.** ``SourceKind`` has carried
``pptx`` and ``meeting_text`` since P4-MS, and the ledger's vocabulary never
learned them; a source row cannot name a kind the table refuses. The live
constraint is named ``ck_sources_rebuilt_source_kind_vocabulary`` -- 0004
built it through a ``sources_rebuilt`` table -- so the short name passed to
batch mode keeps that spelling rather than minting a second one.

**``source_anchors`` widens with it.** The anchor registry's
``locator_key`` vocabulary is generated from a closed list of kinds in
``db/models.py``; an anchor citing a deck or a transcript would otherwise be
a key the registry refuses. ``0028`` wrote meeting hits whose locator keys
are exactly this shape.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import sqlalchemy as sa
from alembic import op

revision: str = "0038"
down_revision: str | None = "0037"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

#: The two kinds' typed columns, in the order they are added and dropped.
#: ``sa.types.TypeEngine[Any]`` rather than ``[object]``: the concrete types
#: are ``Integer`` and ``String``, and a type checker holds an invariant
#: ``TypeEngine[object]`` too wide to accept them.
_PPTX_COLUMNS: tuple[tuple[str, sa.types.TypeEngine[Any]], ...] = (
    ("pptx_slide", sa.Integer()),
    ("pptx_position", sa.Integer()),
    ("pptx_object_kind", sa.String(16)),
)
_MEETING_COLUMNS: tuple[tuple[str, sa.types.TypeEngine[Any]], ...] = (
    ("meeting_record_format", sa.String(16)),
    ("meeting_record_index", sa.Integer()),
    ("meeting_timestamp", sa.String(64)),
)

#: The clause every non-pptx and non-meeting shape check gains, so a row of
#: one kind cannot carry another kind's columns.
_NEW_KINDS_NULL = (
    "AND pptx_slide IS NULL AND pptx_position IS NULL "
    "AND pptx_object_kind IS NULL AND meeting_record_format IS NULL "
    "AND meeting_record_index IS NULL AND meeting_timestamp IS NULL"
)

_DOCX_NULL = (
    "AND docx_part IS NULL AND docx_element_path IS NULL AND docx_view IS NULL "
    "AND docx_char_start IS NULL AND docx_char_end IS NULL"
)


def _kind_glob_check(kinds: tuple[str, ...]) -> str:
    """The anchor registry's key vocabulary, generated from its kinds.

    Generated rather than written out for the reason ``db/models.py`` gives:
    the prefix length is the kind's spelling length and is not constant
    (``pdf`` is 3, ``text``, ``xlsx``, ``docx`` and ``pptx`` are 4,
    ``meeting`` is 7), so a hand-written ``k=3:`` silently refuses most of
    them.
    """
    return " OR ".join(f"locator_key GLOB 'k={len(kind)}:{kind}|*'" for kind in kinds)


def _pdf_shape(extra: str) -> str:
    return (
        "locator_kind <> 'pdf' OR (page IS NOT NULL AND line_start IS NULL "
        "AND line_end IS NULL AND section IS NULL AND row_number IS NULL "
        "AND column_name IS NULL AND sheet_name IS NULL AND cell_ref IS NULL "
        + _DOCX_NULL
        + extra
        + ")"
    )


def _text_shape(extra: str) -> str:
    # No space before ``extra``: it already begins with one, and a second
    # space here makes the constraint text differ from ``db/models.py``'s by
    # a byte -- which the migration rehearsal's byte-for-byte DDL comparison
    # catches, because a rebuilt table is not the table the owner had.
    return (
        "locator_kind <> 'text' OR (line_start IS NOT NULL AND page IS NULL "
        "AND row_number IS NULL AND column_name IS NULL AND sheet_name IS NULL "
        "AND cell_ref IS NULL AND docx_part IS NULL AND docx_element_path IS NULL "
        "AND docx_view IS NULL AND docx_char_start IS NULL AND docx_char_end IS NULL" + extra + ")"
    )


def _csv_shape(extra: str) -> str:
    return (
        "locator_kind <> 'csv' OR (row_number IS NOT NULL AND column_name IS NOT NULL "
        "AND page IS NULL AND line_start IS NULL AND line_end IS NULL "
        "AND section IS NULL AND sheet_name IS NULL AND cell_ref IS NULL "
        + _DOCX_NULL
        + extra
        + ")"
    )


def _xlsx_shape(extra: str) -> str:
    return (
        "locator_kind <> 'xlsx' OR (sheet_name IS NOT NULL AND cell_ref IS NOT NULL "
        "AND page IS NULL AND line_start IS NULL AND line_end IS NULL "
        "AND section IS NULL AND row_number IS NULL AND column_name IS NULL "
        + _DOCX_NULL
        + extra
        + ")"
    )


def _docx_shape(extra: str) -> str:
    return (
        "locator_kind <> 'docx' OR (docx_part IS NOT NULL "
        "AND docx_element_path IS NOT NULL AND docx_view IS NOT NULL "
        "AND docx_view IN ('accepted', 'rejected') "
        "AND ((docx_char_start IS NULL AND docx_char_end IS NULL) "
        "OR (docx_char_start IS NOT NULL AND docx_char_end IS NOT NULL "
        "AND docx_char_end >= docx_char_start)) "
        "AND page IS NULL AND line_start IS NULL AND line_end IS NULL "
        "AND section IS NULL AND row_number IS NULL AND column_name IS NULL "
        "AND sheet_name IS NULL AND cell_ref IS NULL" + extra + ")"
    )


def _pptx_shape() -> str:
    return (
        "locator_kind <> 'pptx' OR (pptx_slide IS NOT NULL "
        "AND pptx_position IS NOT NULL AND pptx_object_kind IS NOT NULL "
        "AND pptx_object_kind IN ('title', 'body', 'notes', 'table', 'image') "
        "AND page IS NULL AND line_start IS NULL AND line_end IS NULL "
        "AND section IS NULL AND row_number IS NULL AND column_name IS NULL "
        "AND sheet_name IS NULL AND cell_ref IS NULL "
        + _DOCX_NULL
        + " AND meeting_record_format IS NULL AND meeting_record_index IS NULL "
        "AND meeting_timestamp IS NULL)"
    )


def _meeting_shape() -> str:
    return (
        "locator_kind <> 'meeting' OR (meeting_record_format IS NOT NULL "
        "AND meeting_record_format IN ('entry', 'paragraph') "
        "AND meeting_record_index IS NOT NULL AND meeting_record_index >= 1 "
        "AND (meeting_record_format <> 'entry' OR meeting_timestamp IS NOT NULL) "
        "AND (meeting_record_format <> 'paragraph' OR meeting_timestamp IS NULL) "
        "AND page IS NULL AND line_start IS NULL AND line_end IS NULL "
        "AND section IS NULL AND row_number IS NULL AND column_name IS NULL "
        "AND sheet_name IS NULL AND cell_ref IS NULL "
        + _DOCX_NULL
        + " AND pptx_slide IS NULL AND pptx_position IS NULL "
        "AND pptx_object_kind IS NULL)"
    )


def upgrade() -> None:
    with op.batch_alter_table("source_texts", schema=None) as batch_op:
        for name, type_ in _PPTX_COLUMNS + _MEETING_COLUMNS:
            batch_op.add_column(sa.Column(name, type_, nullable=True))

        batch_op.drop_constraint("source_texts_kind_vocabulary", type_="check")
        batch_op.create_check_constraint(
            "source_texts_kind_vocabulary",
            "locator_kind IN ('pdf', 'text', 'csv', 'xlsx', 'docx', 'pptx', 'meeting')",
        )

        # The five existing shape checks widen to name the new columns NULL.
        for short, body in (
            ("source_texts_pdf_shape", _pdf_shape(" " + _NEW_KINDS_NULL)),
            ("source_texts_text_shape", _text_shape(" " + _NEW_KINDS_NULL)),
            ("source_texts_csv_shape", _csv_shape(" " + _NEW_KINDS_NULL)),
            ("source_texts_xlsx_shape", _xlsx_shape(" " + _NEW_KINDS_NULL)),
            ("source_texts_docx_shape", _docx_shape(" " + _NEW_KINDS_NULL)),
        ):
            batch_op.drop_constraint(short, type_="check")
            batch_op.create_check_constraint(short, body)

        batch_op.create_check_constraint("source_texts_pptx_shape", _pptx_shape())
        batch_op.create_check_constraint("source_texts_meeting_shape", _meeting_shape())

    with op.batch_alter_table("source_anchors", schema=None) as batch_op:
        batch_op.drop_constraint("source_anchors_locator_key_vocabulary", type_="check")
        batch_op.create_check_constraint(
            "source_anchors_locator_key_vocabulary",
            _kind_glob_check(("pdf", "text", "csv", "xlsx", "docx", "pptx", "meeting")),
        )

    with op.batch_alter_table("sources", schema=None) as batch_op:
        batch_op.drop_constraint("rebuilt_source_kind_vocabulary", type_="check")
        batch_op.create_check_constraint(
            "rebuilt_source_kind_vocabulary",
            "kind IN ('pdf', 'markdown', 'text', 'csv', 'xlsx', 'docx', "
            "'pptx', 'meeting_text', 'other')",
        )


def downgrade() -> None:
    with op.batch_alter_table("sources", schema=None) as batch_op:
        batch_op.drop_constraint("rebuilt_source_kind_vocabulary", type_="check")
        batch_op.create_check_constraint(
            "rebuilt_source_kind_vocabulary",
            "kind IN ('pdf', 'markdown', 'text', 'csv', 'xlsx', 'docx', 'other')",
        )

    with op.batch_alter_table("source_anchors", schema=None) as batch_op:
        batch_op.drop_constraint("source_anchors_locator_key_vocabulary", type_="check")
        batch_op.create_check_constraint(
            "source_anchors_locator_key_vocabulary",
            _kind_glob_check(("pdf", "text", "csv", "xlsx", "docx")),
        )

    with op.batch_alter_table("source_texts", schema=None) as batch_op:
        batch_op.drop_constraint("source_texts_meeting_shape", type_="check")
        batch_op.drop_constraint("source_texts_pptx_shape", type_="check")
        for short, body in (
            ("source_texts_pdf_shape", _pdf_shape("")),
            ("source_texts_text_shape", _text_shape("")),
            ("source_texts_csv_shape", _csv_shape("")),
            ("source_texts_xlsx_shape", _xlsx_shape("")),
            ("source_texts_docx_shape", _docx_shape("")),
        ):
            batch_op.drop_constraint(short, type_="check")
            batch_op.create_check_constraint(short, body)

        batch_op.drop_constraint("source_texts_kind_vocabulary", type_="check")
        batch_op.create_check_constraint(
            "source_texts_kind_vocabulary",
            "locator_kind IN ('pdf', 'text', 'csv', 'xlsx', 'docx')",
        )

        for name, _type in reversed(_PPTX_COLUMNS + _MEETING_COLUMNS):
            batch_op.drop_column(name)
