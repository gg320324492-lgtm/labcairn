"""the Skills library: skills, their style counts, their sources, a round's selection

Revision ID: 0041
Revises: 0040
Create Date: 2026-12-10

**Why this revision exists.** Phase 5 workstream 5.4 adds the Skills library:
a Skill is a revision style distilled from papers a mentor marked up, and a
paper uploaded later selects one. Nothing in the schema could hold one.

**Why the style summary is six tables and not one text column.** The rule is
that a Skill stores the style and the ids of its sources, and never the
manuscript's words. A text column would leave that rule to every caller, so
the rule is in the schema instead: the only free-text columns here are ids, a
bounded display name the service shapes as a role pseudonym, and closed
vocabularies the CHECK constraints below hold. A count is an integer.

**The vocabularies are spelled out, not imported.** A migration is a frozen
record of one moment and imports nothing from the application; the lists
below mirror the models' own, and ``tests/test_store_migrations.py`` compares
the two, so a vocabulary that moves in one place and not the other fails a
test rather than drifting.

**A version is a row.** ``skills`` holds one row per version of a skill, and
the unique triple (organization, display name, version) is what makes that
true. A round selects a ``skill_id`` — one version — so what a round selected
is still true after the organization distils the next version.

**The selection is the round's, and it names an organization.** A row in
``round_skill_selections`` is one (project, version) pair's choice; the
organization and the account that made it are recorded, and neither is a
person's name.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0041"
down_revision: str | None = "0040"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "skills",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("skill_id", sa.Text(), nullable=False, unique=True),
        sa.Column("organization_id", sa.Text(), nullable=False),
        sa.Column("display_name", sa.String(length=64), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("distilled_by", sa.Text(), nullable=False),
        sa.Column("archived_by", sa.Text(), nullable=True),
        sa.Column("source_project_count", sa.Integer(), nullable=False),
        sa.Column("source_version_count", sa.Integer(), nullable=False),
        sa.Column("feedback_event_count", sa.Integer(), nullable=False),
        sa.Column("revision_event_count", sa.Integer(), nullable=False),
        sa.Column("decision_count", sa.Integer(), nullable=False),
        sa.Column("edit_action_count", sa.Integer(), nullable=False),
        sa.Column("unplaced_change_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("archived_at", sa.String(), nullable=True),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.organization_id"],
            name="fk_skills_organization_id_organizations",
        ),
        sa.UniqueConstraint(
            "organization_id",
            "display_name",
            "version",
            name="uq_skills_organization_id_display_name_version",
        ),
        sa.CheckConstraint("status IN ('active', 'archived')", name="ck_skills_status_is_known"),
        sa.CheckConstraint("version >= 1", name="ck_skills_version_is_positive"),
        sa.CheckConstraint("length(display_name) > 0", name="ck_skills_display_name_present"),
        sa.CheckConstraint(
            "revision_event_count >= 1 AND feedback_event_count >= 0 "
            "AND decision_count >= 0 AND edit_action_count >= 0 "
            "AND source_project_count >= 1 AND source_version_count >= 1 "
            "AND unplaced_change_count >= 0",
            name="ck_skills_counts_are_sound",
        ),
        sa.CheckConstraint(
            "(status = 'archived') = (archived_at IS NOT NULL)",
            name="ck_skills_archived_at_matches_status",
        ),
        # The owner's decision of 2026-12-10: any member may distil and
        # archive, and the record carries the actor.
        sa.CheckConstraint(
            "(status = 'archived') = (archived_by IS NOT NULL)",
            name="ck_skills_archived_by_matches_status",
        ),
        sa.CheckConstraint(
            "length(distilled_by) > 0",
            name="ck_skills_distilled_by_present",
        ),
    )
    op.create_index("ix_skills_organization_id", "skills", ["organization_id"])

    op.create_table(
        "skill_edit_kinds",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("skill_id", sa.Text(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("event_count", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["skill_id"], ["skills.skill_id"], name="fk_skill_edit_kinds_skill_id_skills"
        ),
        sa.UniqueConstraint("skill_id", "kind", name="uq_skill_edit_kinds_skill_id_kind"),
        sa.CheckConstraint(
            "kind IN ('insert', 'delete', 'move')", name="ck_skill_edit_kinds_kind_is_known"
        ),
        sa.CheckConstraint("event_count >= 1", name="ck_skill_edit_kinds_count_is_positive"),
    )
    op.create_index("ix_skill_edit_kinds_skill_id", "skill_edit_kinds", ["skill_id"])

    op.create_table(
        "skill_phrasing_moves",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("skill_id", sa.Text(), nullable=False),
        sa.Column("move", sa.String(length=16), nullable=False),
        sa.Column("paragraph_count", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["skill_id"],
            ["skills.skill_id"],
            name="fk_skill_phrasing_moves_skill_id_skills",
        ),
        sa.UniqueConstraint("skill_id", "move", name="uq_skill_phrasing_moves_skill_id_move"),
        sa.CheckConstraint(
            "move IN ('add', 'cut', 'compress', 'expand', 'reword', 'reorder')",
            name="ck_skill_phrasing_moves_move_is_known",
        ),
        sa.CheckConstraint(
            "paragraph_count >= 1", name="ck_skill_phrasing_moves_count_is_positive"
        ),
    )
    op.create_index("ix_skill_phrasing_moves_skill_id", "skill_phrasing_moves", ["skill_id"])

    op.create_table(
        "skill_decision_patterns",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("skill_id", sa.Text(), nullable=False),
        sa.Column("pattern", sa.String(length=32), nullable=False),
        sa.Column("feedback_count", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["skill_id"],
            ["skills.skill_id"],
            name="fk_skill_decision_patterns_skill_id_skills",
        ),
        sa.UniqueConstraint(
            "skill_id", "pattern", name="uq_skill_decision_patterns_skill_id_pattern"
        ),
        sa.CheckConstraint(
            "pattern IN ('verdict_accepted', 'verdict_partly_accepted', 'verdict_rejected', "
            "'verdict_pending', 'response_addressed', 'response_partially_addressed', "
            "'response_not_addressed', 'response_pending', 'undecided')",
            name="ck_skill_decision_patterns_pattern_is_known",
        ),
        sa.CheckConstraint(
            "feedback_count >= 1", name="ck_skill_decision_patterns_count_is_positive"
        ),
    )
    op.create_index("ix_skill_decision_patterns_skill_id", "skill_decision_patterns", ["skill_id"])

    op.create_table(
        "skill_sources",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("skill_id", sa.Text(), nullable=False),
        sa.Column("source_kind", sa.String(length=16), nullable=False),
        sa.Column("source_id", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["skill_id"], ["skills.skill_id"], name="fk_skill_sources_skill_id_skills"
        ),
        sa.UniqueConstraint(
            "skill_id",
            "source_kind",
            "source_id",
            name="uq_skill_sources_skill_id_source_kind_source_id",
        ),
        sa.CheckConstraint(
            "source_kind IN ('feedback_event', 'revision_event', 'decision', 'edit_action')",
            name="ck_skill_sources_kind_is_known",
        ),
        sa.CheckConstraint("length(source_id) > 0", name="ck_skill_sources_source_id_present"),
    )
    op.create_index("ix_skill_sources_skill_id", "skill_sources", ["skill_id"])

    op.create_table(
        "round_skill_selections",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("version_id", sa.Text(), nullable=False),
        sa.Column("skill_id", sa.Text(), nullable=False),
        sa.Column("organization_id", sa.Text(), nullable=False),
        sa.Column("selected_by", sa.Text(), nullable=False),
        sa.Column("selected_at", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["paper_projects.project_id"],
            name="fk_round_skill_selections_project_id_paper_projects",
        ),
        sa.ForeignKeyConstraint(
            ["version_id"],
            ["paper_versions.version_id"],
            name="fk_round_skill_selections_version_id_paper_versions",
        ),
        sa.ForeignKeyConstraint(
            ["skill_id"], ["skills.skill_id"], name="fk_round_skill_selections_skill_id_skills"
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.organization_id"],
            name="fk_round_skill_selections_organization_id_organizations",
        ),
        sa.UniqueConstraint(
            "project_id",
            "version_id",
            name="uq_round_skill_selections_project_id_version_id",
        ),
        sa.CheckConstraint(
            "length(project_id) > 0 AND length(version_id) > 0",
            name="ck_round_skill_selections_ids_present",
        ),
    )
    op.create_index("ix_round_skill_selections_skill_id", "round_skill_selections", ["skill_id"])


def downgrade() -> None:
    op.drop_index("ix_round_skill_selections_skill_id", table_name="round_skill_selections")
    op.drop_table("round_skill_selections")

    op.drop_index("ix_skill_sources_skill_id", table_name="skill_sources")
    op.drop_table("skill_sources")

    op.drop_index("ix_skill_decision_patterns_skill_id", table_name="skill_decision_patterns")
    op.drop_table("skill_decision_patterns")

    op.drop_index("ix_skill_phrasing_moves_skill_id", table_name="skill_phrasing_moves")
    op.drop_table("skill_phrasing_moves")

    op.drop_index("ix_skill_edit_kinds_skill_id", table_name="skill_edit_kinds")
    op.drop_table("skill_edit_kinds")

    op.drop_index("ix_skills_organization_id", table_name="skills")
    op.drop_table("skills")
