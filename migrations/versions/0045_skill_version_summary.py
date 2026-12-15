"""the operator's note beside a Skill version

Revision ID: 0045
Revises: 0044
Create Date: 2026-12-15

**Why this revision exists.** The curation runbook's O5 (version history, see
``docs/acceptance/skills-version-history-frontend-2026-12-15.md``) draws a
note beside each version. The row already carried the version, the status and
the two timestamps, but no place to record what the operator said about the
version, so the history could only ever say "none recorded".

**The column is the operator's note, not the style's summary.** The style's
profile is the three child tables of counts; this column is a bounded
sentence the operator typed at distillation. It is never written from the
chain, and the check constraint holds the same 500-character bound the model
declares in :data:`labcairn.skill_library.models.MAX_SKILL_SUMMARY`.

**Existing rows carry NULL.** A version distilled before the column existed
holds no note, and inventing one would say the operator wrote something they
did not.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0045"
down_revision: str | None = "0044"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("skills") as batch:
        batch.add_column(sa.Column("summary", sa.String(500), nullable=True))
        batch.create_check_constraint(
            "ck_skills_summary_bounded",
            "summary IS NULL OR length(summary) <= 500",
        )


def downgrade() -> None:
    with op.batch_alter_table("skills") as batch:
        batch.drop_constraint("ck_skills_summary_bounded", type_="check")
        batch.drop_column("summary")
