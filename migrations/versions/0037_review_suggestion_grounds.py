"""a suggestion carries the model's own grounds

Revision ID: 0037
Revises: 0036
Create Date: 2026-12-07

**Why this revision exists.** The review seam records what a model proposed
and what it cited, but not why the proposal answers the comment. The loop's
prompt now asks for a one-line ``GROUNDS:`` field beside the replacement, and
this column is where the parsed answer is kept. Without it a run would parse a
reason and drop it, which is a request for information nobody can read.

**``nullable=True`` and no server default, because the absence is a fact.**
A suggestion written before this revision has no model-given grounds, and a
model that ignores the instruction produces none now. ``NULL`` says exactly
that; an empty string would look like a reason that came to nothing. Nothing
in this revision fills the column for old rows — a backfill would be LabCairn
writing the words it asked the model for.

**Direct DDL, for the reason 0036 records.** Batch mode reflects the live
schema; a column add is the one alteration batch mode is safe with.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0037"
down_revision: str | None = "0036"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("review_suggestions", sa.Column("grounds", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("review_suggestions", "grounds")
