"""the task a workspace's revision work is about

Revision ID: 0046
Revises: 0045
Create Date: 2026-12-15

**Why this revision exists.** The multi-project home's design
(``docs/design/multi-project-home-and-workspace-binding-2026-12-14.md``
§4.4) has a workspace row name the task its revision work is about, so the
home's frame binds through the workspace rather than through an
organization-wide pointer. Revision 0043 created the row without the
column; this adds it.

**Nullable, and existing rows carry NULL.** A workspace whose revision
work has not started names no task, and a pre-0046 row says so rather than
having one invented for it. The design's own answer for a workspace with no
current task is the behaviour the service already has for a store with no
task: reads that need one answer the way they answered before.

**Additive and reversible.** No existing column changes and no material
moves; a rollback drops the column and the tree is the tree it was.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0046"
down_revision: str | None = "0045"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("workspaces") as batch:
        batch.add_column(sa.Column("current_task_id", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("workspaces") as batch:
        batch.drop_column("current_task_id")
