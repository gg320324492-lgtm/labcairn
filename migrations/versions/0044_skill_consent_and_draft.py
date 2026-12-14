"""the mentor's consent, and the draft state a Skill is published from

Revision ID: 0044
Revises: 0043
Create Date: 2026-12-15

**Why this revision exists.** The curation runbook's O2 and O3
(``docs/plans/skill-curation-runbook-2026-12-14.md`` §5, §11): the service
held no consent record to check a distillation against, and a distilled
Skill became ``active`` in the same write, so nothing could be verified
before members saw it.

**The consent table.** One row per mentor hand, named by a role label. The
covered projects and versions are JSON arrays of ids -- addresses, not
sentences -- and the schema bounds every free-text column: the role labels,
the day, the form digest and the operator's storage reference. The check
constraints mirror ``labcairn.skill_library.models`` exactly, and
``tests/test_store_migrations.py`` compares them.

**Why the status vocabulary is rebuilt.** ``skills.status`` carried a CHECK
that admitted ``active`` and ``archived`` only. ``draft`` joins it, and
SQLite cannot alter a CHECK in place, so the table is recreated in batch
mode. The rows are copied, and the ids stay their own.

**A distilled row used to be active.** Rows written before this revision
stay ``active``: the consent was not recorded then, and rewriting their
status would say a verification happened that did not.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0044"
down_revision: str | None = "0043"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "skills",
        sa.Column("consent_record_id", sa.Text(), nullable=True),
    )
    op.add_column(
        "skills",
        sa.Column("published_by", sa.Text(), nullable=True),
    )
    op.add_column(
        "skills",
        sa.Column("published_at", sa.String(), nullable=True),
    )
    with op.batch_alter_table("skills") as batch:
        batch.drop_constraint("ck_skills_status_is_known", type_="check")
        batch.create_check_constraint(
            "ck_skills_status_is_known",
            "status IN ('draft', 'active', 'archived')",
        )
    op.create_table(
        "skill_consents",
        sa.Column("organization_id", sa.Text(), nullable=False),
        sa.Column("consent_record_id", sa.Text(), nullable=False),
        sa.Column("mentor_role_label", sa.String(length=64), nullable=False),
        sa.Column("scope", sa.String(length=32), nullable=False),
        sa.Column("signed_on", sa.String(length=10), nullable=False),
        sa.Column("recorded_by", sa.String(length=64), nullable=False),
        sa.Column("project_ids", sa.Text(), nullable=False),
        sa.Column("version_ids", sa.Text(), nullable=False),
        sa.Column("signed_form_digest", sa.String(length=64), nullable=False),
        sa.Column("storage_ref", sa.Text(), nullable=False),
        sa.Column("withdrawn_at", sa.String(), nullable=True),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint(
            "organization_id",
            "consent_record_id",
            name="pk_skill_consents",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.organization_id"],
            name="fk_skill_consents_organization_id_organizations",
        ),
        sa.CheckConstraint(
            "scope IN ('style_distillation')",
            name="ck_skill_consents_scope_is_known",
        ),
        sa.CheckConstraint(
            "length(consent_record_id) > 0 AND length(mentor_role_label) > 0 "
            "AND length(recorded_by) > 0",
            name="ck_skill_consents_labels_present",
        ),
        sa.CheckConstraint(
            "length(signed_on) = 10",
            name="ck_skill_consents_signed_on_is_a_day",
        ),
        sa.CheckConstraint(
            "length(signed_form_digest) = 64",
            name="ck_skill_consents_digest_is_sha256",
        ),
        sa.CheckConstraint(
            "length(storage_ref) > 0",
            name="ck_skill_consents_storage_ref_present",
        ),
        sa.CheckConstraint(
            "length(project_ids) > 2 AND length(version_ids) > 2",
            name="ck_skill_consents_lists_present",
        ),
    )


def downgrade() -> None:
    op.drop_table("skill_consents")
    with op.batch_alter_table("skills") as batch:
        batch.drop_constraint("ck_skills_status_is_known", type_="check")
        batch.create_check_constraint(
            "ck_skills_status_is_known",
            "status IN ('active', 'archived')",
        )
    op.drop_column("skills", "published_at")
    op.drop_column("skills", "published_by")
    op.drop_column("skills", "consent_record_id")
