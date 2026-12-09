"""the home workbench's conversations

Revision ID: 0039
Revises: 0038
Create Date: 2026-12-10

**Why this revision exists.** The home workbench's design gives the reader a
conversation with their own model agent, bound to a paper project
(``docs/design/home-workbench-2026-12-10.md`` section 3). The store held no
conversation at all: not the thread, and not a turn. This revision adds the
two tables the service reads and writes.

**Two tables, and the split is the point.** ``conversations`` holds an
address -- which project, when opened, when last spoken in -- and
``conversation_messages`` holds the turns. The home's conversation list is
drawn from the first table alone, so it carries ids, counts and timestamps
and never a sentence; the prose lives in the workspace's own database,
outside the checkout, which is why no record committed to the repository
repeats it.

**The vocabularies are closed.** A turn is spoken by ``reader`` or ``agent``
and is either ordinary ``text`` or the agent's ``proposal`` for a comment;
a row that could hold any other word would be a row that carries no
information. ``seq`` is per-conversation and 1-based, so a thread read twice
returns the order it was written in.

**The foreign keys cascade.** A conversation is about a project and a turn
belongs to a conversation: a thread whose project is gone is a thread about
nothing, and a turn whose conversation is gone is a turn nobody had.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0039"
down_revision: str | None = "0038"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "conversations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("conversation_id", sa.Text(), nullable=False, unique=True),
        sa.Column(
            "project_id",
            sa.Text(),
            sa.ForeignKey("paper_projects.project_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=300), nullable=True),
        # sa.String, not sa.DateTime: the models use UtcDateTime, whose impl
        # is String; revision 0001 rendered every timestamp this way.
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.CheckConstraint("length(conversation_id) > 0", name="conversations_id_present"),
    )
    op.create_index("ix_conversations_project", "conversations", ["project_id"])

    op.create_table(
        "conversation_messages",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("message_id", sa.Text(), nullable=False, unique=True),
        sa.Column(
            "conversation_id",
            sa.Text(),
            sa.ForeignKey("conversations.conversation_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("text", sa.Text(), nullable=True),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.UniqueConstraint("conversation_id", "seq", name="conversation_messages_seq_unique"),
        sa.CheckConstraint("length(message_id) > 0", name="conversation_messages_id_present"),
        sa.CheckConstraint("seq > 0", name="conversation_messages_seq_positive"),
        sa.CheckConstraint(
            "role IN ('reader', 'agent')",
            name="conversation_messages_role_vocabulary",
        ),
        sa.CheckConstraint(
            "kind IN ('text', 'proposal')",
            name="conversation_messages_kind_vocabulary",
        ),
    )
    op.create_index(
        "ix_conversation_messages_conversation",
        "conversation_messages",
        ["conversation_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_conversation_messages_conversation", table_name="conversation_messages")
    op.drop_table("conversation_messages")
    op.drop_index("ix_conversations_project", table_name="conversations")
    op.drop_table("conversations")
