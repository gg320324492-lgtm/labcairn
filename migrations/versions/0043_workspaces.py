"""the multi-project home's workspaces, and the project bound to one

Revision ID: 0043
Revises: 0042
Create Date: 2026-12-14

**Why this revision exists.** The design
(``docs/design/multi-project-home-and-workspace-binding-2026-12-14.md``)
settles that a workspace is a **row and a directory inside the
organization's store**, and that ``paper_projects.workspace_id`` —
a free string with no foreign key until today — becomes a key into it.
The organization stays the tenancy key (D5); the workspace is the privacy
boundary inside it (W1, D2).

**Additive and reversible.** No existing column is dropped and no material
moves. The first workspace's root keeps the directory the seam already
resolves — ``workspace``, relative to the organization's own directory — so
the adoption digest is unchanged; every later workspace records
``workspaces/<id>`` and its directory is created on demand. A rollback
drops the table and the key; the ``root_dir`` column is what a tool reads
to decide which directory it may remove, and a second workspace's
directory is empty until a project is created in it.

**``organization_id`` and ``owner_account_id`` are informational text, not
foreign keys.** A local-first store has no ``organizations`` row, and the
hosted seam writes its own organization row only after the store is opened
and migrated — so a key onto either table would be unsatisfiable on the
very path that creates the first workspace. The store file is already the
organization's own (D5), which is what makes a read organization-scoped;
the column records which organization the row was created for, and the
account that created it (``NULL`` for a local-first workspace or a
backfilled row).

**The backfill is one row per distinct ``workspace_id`` the store already
holds.** A store that predates this table holds projects whose
``workspace_id`` is a label and nothing else; the migration gives each
label a row so the key the project carries names something. The oldest
label is the default workspace and keeps the legacy directory; every other
one gets ``workspaces/<id>``. A brand-new store — no projects at all — gets
one default row, because the seam resolves to a workspace and a store with
none would answer "no such workspace" for a store that has never held one.

**Idempotent.** A second run finds each label already named by a row (the
``workspace_id`` unique constraint) and adds nothing.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "0043"
down_revision: str | None = "0042"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

#: The id a store with no projects takes for its default workspace. A fixed,
#: readable label rather than a fresh UUID: such a store is the one-workspace
#: organization the migration lands on, and a stable id keeps two deployments'
#: default workspaces distinguishable in a log.
_DEFAULT_WORKSPACE_ID = "default"

#: The default workspace's directory, relative to the organization's own.
_LEGACY_ROOT = "workspace"

#: The organization label a local-first store's rows carry when the store has
#: no ``organizations`` row of its own.
_LOCAL_ORGANIZATION = "local"


def upgrade() -> None:
    op.create_table(
        "workspaces",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        # Caller-minted, so a workspace may be cited from an earlier run and
        # identity cannot depend on insertion order.
        sa.Column("workspace_id", sa.Text(), nullable=False, unique=True),
        sa.Column("organization_id", sa.Text(), nullable=False),
        # Informational: the account that created the workspace. NULL when a
        # local-first workspace or the backfill made the row, because neither
        # act is performed by an account. Not an access rule (D2).
        sa.Column("owner_account_id", sa.Text(), nullable=True),
        sa.Column("title", sa.String(300), nullable=False),
        # The workspace's directory, relative to the organization's own. The
        # default workspace keeps 'workspace'; a later one records
        # 'workspaces/<id>'. The rollback reads it to know what it may remove.
        sa.Column("root_dir", sa.Text(), nullable=False),
        # sa.String(), not sa.DateTime: the models use UtcDateTime, a
        # TypeDecorator whose impl is String because SQLite has no timestamp
        # type. Revision 0010 spells it the same way.
        sa.Column("created_at", sa.String(), nullable=False),
        sa.CheckConstraint(
            "length(workspace_id) > 0 AND length(title) > 0 AND length(root_dir) > 0",
            name="workspaces_key_present",
        ),
    )

    _backfill_workspaces()

    # SQLite has no ``ALTER TABLE ... ADD CONSTRAINT``, so the key is added
    # through the batch path: ``paper_projects`` is rebuilt with the foreign
    # key in place. ``ON DELETE RESTRICT`` is D4's decision — a project does
    # not move between workspaces, and a workspace that holds one cannot be
    # deleted.
    with op.batch_alter_table("paper_projects", schema=None) as batch_op:
        batch_op.create_foreign_key(
            "fk_paper_projects_workspace_id_workspaces",
            "workspaces",
            ["workspace_id"],
            ["workspace_id"],
            ondelete="RESTRICT",
        )


def _backfill_workspaces() -> None:
    """Give every label a store already holds one ``workspaces`` row.

    One row per distinct ``workspace_id``, oldest project first. The first
    label is the default workspace and keeps the legacy directory; every
    later one gets ``workspaces/<id>``. A store with no projects gets one
    default row. **Idempotent**: a label already named by a row — or the
    default row of a store with no projects — is not added twice, because
    the insert names ``workspace_id`` and the second run's
    ``INSERT OR IGNORE`` finds it present.
    """
    connection = op.get_bind()
    moment = datetime.now(UTC).isoformat()
    organization = (
        connection.exec_driver_sql(
            "SELECT organization_id FROM organizations LIMIT 1"
        ).scalar_one_or_none()
        or _LOCAL_ORGANIZATION
    )

    rows = connection.exec_driver_sql(
        "SELECT DISTINCT workspace_id FROM paper_projects ORDER BY workspace_id"
    ).all()

    if not rows:
        connection.exec_driver_sql(
            "INSERT OR IGNORE INTO workspaces "
            "(workspace_id, organization_id, owner_account_id, title, "
            "root_dir, created_at) VALUES (?, ?, NULL, ?, ?, ?)",
            (
                _DEFAULT_WORKSPACE_ID,
                organization,
                "My workspace",
                _LEGACY_ROOT,
                moment,
            ),
        )
        return

    # The oldest project's label is the default workspace: it is the one the
    # seam already resolved to before this table existed, so its directory
    # stays the legacy one and no material moves.
    default_label: str = connection.exec_driver_sql(
        "SELECT workspace_id FROM paper_projects ORDER BY created_at, project_id LIMIT 1"
    ).scalar_one()
    for (workspace_id,) in rows:
        is_default = workspace_id == default_label
        connection.exec_driver_sql(
            "INSERT OR IGNORE INTO workspaces "
            "(workspace_id, organization_id, owner_account_id, title, "
            "root_dir, created_at) VALUES (?, ?, NULL, ?, ?, ?)",
            (
                workspace_id,
                organization,
                "My workspace" if is_default else workspace_id,
                _LEGACY_ROOT if is_default else f"workspaces/{workspace_id}",
                moment,
            ),
        )


def downgrade() -> None:
    with op.batch_alter_table("paper_projects", schema=None) as batch_op:
        batch_op.drop_constraint(
            "fk_paper_projects_workspace_id_workspaces",
            type_="foreignkey",
        )
    op.drop_table("workspaces")
