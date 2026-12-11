"""the model choices one conversation registers

Revision ID: 0042
Revises: 0041
Create Date: 2026-12-11

**Why this revision exists.** The reader now picks a model by its registry id
and sends that id with a turn. The choice is part of what the turn carries, so
it belongs on the message row; and a conversation registers each distinct
model once, because a thread that switched models must be able to say which
ones it used without repeating a row per turn. Existing workspaces have
conversation rows already, so both additions are migrations rather than a
fresh table.

**Absent is absent.** ``conversation_messages.model_id`` is nullable: a turn
written before the picker existed, or sent without a choice, holds ``NULL``
rather than an invented id.

**The registration is per model, not per turn.** The unique constraint is
``(conversation_id, model_id)``; the registering turn and the moment are the
first turn that used it, and a later turn on the same model writes nothing.
The conversation's current model is the most recently registered row, so a
switch adds one row and moves the read's answer without a second pointer that
could disagree with the rows.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0042"
down_revision: str | None = "0041"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "conversations",
        sa.Column("model_id", sa.String(300), nullable=True),
    )
    op.add_column(
        "conversation_messages",
        sa.Column("model_id", sa.String(300), nullable=True),
    )
    op.create_table(
        "conversation_model_registrations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "conversation_id",
            sa.Text(),
            sa.ForeignKey("conversations.conversation_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("model_id", sa.String(300), nullable=False),
        sa.Column("provider", sa.String(64), nullable=False),
        sa.Column("provider_model", sa.String(300), nullable=False),
        sa.Column(
            "registering_turn_id",
            sa.Text(),
            sa.ForeignKey("conversation_messages.message_id", ondelete="CASCADE"),
            nullable=False,
        ),
        # sa.String, not sa.DateTime: the models use UtcDateTime, whose impl
        # is String; revision 0001 rendered every timestamp this way.
        sa.Column("registered_at", sa.String(), nullable=False),
        sa.UniqueConstraint(
            "conversation_id", "model_id", name="conversation_model_registration_unique"
        ),
        sa.CheckConstraint(
            "length(model_id) > 0 AND length(provider) > 0 AND length(provider_model) > 0",
            name="conversation_model_registration_fields_present",
        ),
    )
    op.create_index(
        "ix_conversation_model_registrations_conversation",
        "conversation_model_registrations",
        ["conversation_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_conversation_model_registrations_conversation",
        table_name="conversation_model_registrations",
    )
    op.drop_table("conversation_model_registrations")
    op.drop_column("conversation_messages", "model_id")
    op.drop_column("conversations", "model_id")
