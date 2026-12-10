"""accounts, organizations, invitations, codes and sessions

Revision ID: 0040
Revises: 0039
Create Date: 2026-12-10

**Why this revision exists.** Phase 5 workstream 5.1 makes LabCairn a hosted
product: a person signs up, an organization comes with them, other people
join it with an invite code, and every request carries a session that can
expire. None of those things had a table. This revision adds the six that
the rules need, and no column to an existing table: an account is not a task,
a task keeps its own owner string, and the two must not be folded together
before the hosted service says how a task is scoped.

**The one-organization rule is not a constraint here on purpose.**
``organization_members`` already allows several rows per account, because
that is the shape the later release needs. What makes "one" true today is
one check in ``labcairn.accounts.service``; a constraint here would turn that
policy into a migration, and the rule is the owner's to widen.

**The code and the token are hashes.** ``verification_codes.code_hash`` and
``account_sessions.token_hash`` are SHA-256 digests of the values; the
plaintext is delivered once and kept in no table. ``code_salt`` makes the
six-digit code unguessable from a copy of the database without the attempt
counter that lives beside it.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0040"
down_revision: str | None = "0039"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("organization_id", sa.Text(), nullable=False, unique=True),
        sa.Column("display_name", sa.String(length=80), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
    )

    op.create_table(
        "accounts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("account_id", sa.Text(), nullable=False, unique=True),
        sa.Column("destination", sa.Text(), nullable=False, unique=True),
        sa.Column("display_name", sa.String(length=40), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("password_changed_at", sa.String(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
    )

    op.create_table(
        "organization_members",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("organization_id", sa.Text(), nullable=False),
        sa.Column("account_id", sa.Text(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("joined_at", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.organization_id"],
            name="fk_organization_members_organization_id_organizations",
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["accounts.account_id"],
            name="fk_organization_members_account_id_accounts",
        ),
        sa.UniqueConstraint(
            "organization_id",
            "account_id",
            name="uq_organization_members_organization_id_account_id",
        ),
        sa.CheckConstraint(
            "role IN ('owner', 'member')", name="ck_organization_members_role_is_known"
        ),
    )
    op.create_index(
        "ix_organization_members_organization_id",
        "organization_members",
        ["organization_id"],
    )
    op.create_index(
        "ix_organization_members_account_id",
        "organization_members",
        ["account_id"],
    )

    op.create_table(
        "invite_codes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.Text(), nullable=False, unique=True),
        sa.Column("organization_id", sa.Text(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("created_by_account_id", sa.Text(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("expires_at", sa.String(), nullable=False),
        sa.Column("revoked_at", sa.String(), nullable=True),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.organization_id"],
            name="fk_invite_codes_organization_id_organizations",
        ),
        sa.CheckConstraint("role IN ('owner', 'member')", name="ck_invite_codes_role_is_known"),
    )
    op.create_index("ix_invite_codes_organization_id", "invite_codes", ["organization_id"])

    op.create_table(
        "invite_redemptions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("invite_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Text(), nullable=False),
        sa.Column("redeemed_at", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["invite_id"],
            ["invite_codes.id"],
            name="fk_invite_redemptions_invite_id_invite_codes",
        ),
        sa.UniqueConstraint(
            "invite_id",
            "account_id",
            name="uq_invite_redemptions_invite_id_account_id",
        ),
    )
    op.create_index("ix_invite_redemptions_invite_id", "invite_redemptions", ["invite_id"])
    op.create_index("ix_invite_redemptions_account_id", "invite_redemptions", ["account_id"])

    op.create_table(
        "verification_codes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("challenge_id", sa.Text(), nullable=False, unique=True),
        sa.Column("destination", sa.Text(), nullable=False),
        sa.Column("purpose", sa.String(length=16), nullable=False),
        sa.Column("code_salt", sa.Text(), nullable=False),
        sa.Column("code_hash", sa.Text(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("expires_at", sa.String(), nullable=False),
        sa.Column("last_sent_at", sa.String(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("resend_count", sa.Integer(), nullable=False),
        sa.Column("consumed_at", sa.String(), nullable=True),
        sa.CheckConstraint(
            "purpose IN ('signup', 'recovery')",
            name="ck_verification_codes_purpose_is_known",
        ),
    )
    op.create_index("ix_verification_codes_destination", "verification_codes", ["destination"])

    op.create_table(
        "account_sessions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.Text(), nullable=False, unique=True),
        sa.Column("account_id", sa.Text(), nullable=False),
        sa.Column("token_hash", sa.Text(), nullable=False, unique=True),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("last_seen_at", sa.String(), nullable=False),
        sa.Column("absolute_expires_at", sa.String(), nullable=False),
        sa.Column("stay_signed_in", sa.Boolean(), nullable=False),
        sa.Column("revoked_at", sa.String(), nullable=True),
    )
    op.create_index("ix_account_sessions_account_id", "account_sessions", ["account_id"])


def downgrade() -> None:
    op.drop_index("ix_account_sessions_account_id", table_name="account_sessions")
    op.drop_table("account_sessions")

    op.drop_index("ix_verification_codes_destination", table_name="verification_codes")
    op.drop_table("verification_codes")

    op.drop_index("ix_invite_redemptions_account_id", table_name="invite_redemptions")
    op.drop_index("ix_invite_redemptions_invite_id", table_name="invite_redemptions")
    op.drop_table("invite_redemptions")

    op.drop_index("ix_invite_codes_organization_id", table_name="invite_codes")
    op.drop_table("invite_codes")

    op.drop_index("ix_organization_members_account_id", table_name="organization_members")
    op.drop_index("ix_organization_members_organization_id", table_name="organization_members")
    op.drop_table("organization_members")

    op.drop_table("accounts")
    op.drop_table("organizations")
