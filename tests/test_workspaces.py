"""The multi-project home's workspaces: the read, the write, the binding.

**What is under test.** ``docs/design/multi-project-home-and-workspace-binding-2026-12-14.md``
turns the project's free-string ``workspace_id`` into a key and gives the
home a read that names the groups it draws. This file watches the four
properties the implementing card promised:

=================================  =======================================
the property                       the witness
=================================  =======================================
the read carries the contract      ``GET /workspaces`` serves exactly
                                   ``workspace_id``, ``title``,
                                   ``created_at`` and ``project_count``,
                                   and the count is the projects that
                                   name the workspace
the organization boundary          two organizations' lists name only
                                   their own workspaces, and neither can
                                   see the other's
the write                          ``create_workspace`` adds a workspace
                                   the read then shows, holding nothing;
                                   a duplicate id and a malformed id are
                                   both refused
the binding                        a workspace that holds a project cannot
                                   be deleted (``ON DELETE RESTRICT``) and
                                   an empty one can
the migration                      a store at revision 0042 backfills one
                                   row per distinct label, the oldest
                                   keeping the legacy directory; a fresh
                                   store gets one default row
=================================  =======================================

**The organization fixture is the hosted harness's own.** The two
organizations are two real store files, which is the property the boundary
witness needs: a filter that forgot to scope would still pass on one store
and fail here.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from alembic import command as alembic_command
from hosted_support import HostedHarness
from hosted_support import hosted as _hosted
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from store_support import db_path as _db_path
from store_support import env as _shared_env
from store_support import migrated_db as _migrated_db

from labcairn.application.context import ApplicationContext
from labcairn.application.papers import ProjectRequest, record_project
from labcairn.application.refusal import ApplicationRefusedError
from labcairn.application.workspaces import create_workspace
from labcairn.core.ids import TaskId
from labcairn.db.migrations import alembic_config
from labcairn.db.models import WorkspaceRow
from labcairn.db.repository import StoredApprovalLedger, TaskStore
from labcairn.security.policy import Permission, PermissionPolicy, Rule

pytestmark = pytest.mark.integration

env = _shared_env
hosted = _hosted
db_path = _db_path
migrated_db = _migrated_db

#: The fields the frontend record's §5 contract names, exactly.
CONTRACT_FIELDS = {"workspace_id", "title", "created_at", "project_count"}


def _context_for(harness: HostedHarness, organization: object) -> ApplicationContext:
    """The organization's context, over its own store, for a direct write."""
    organization_id = organization.organization_id  # type: ignore[attr-defined]
    task_id = organization.task_id  # type: ignore[attr-defined]
    store: TaskStore = harness.stores.store(organization_id)
    return ApplicationContext(
        workspace=harness.stores.workspace(organization_id, TaskId(task_id)),
        store=store,
        policy=PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")]),
        ledger=StoredApprovalLedger(store.session),
    )


# --------------------------------------------------------------------------- #
# the read, and the organization boundary
# --------------------------------------------------------------------------- #


def test_each_organization_lists_only_its_own_workspaces(hosted: HostedHarness) -> None:
    """The read carries the contract, and a workspace is its organization's."""
    first = hosted.get("/workspaces", hosted.first.session)
    assert first.status_code == 200, first.text
    rows = first.json()
    assert rows, "the organization has at least the workspace its project names"
    for row in rows:
        assert set(row) == CONTRACT_FIELDS

    by_id = {row["workspace_id"]: row for row in rows}
    seeded = by_id["first-workspace"]
    assert seeded["project_count"] == 1
    assert seeded["title"]
    # The seeded project's label is the only one with a project; the store's
    # default workspace holds none.
    assert sum(row["project_count"] for row in rows) == 1

    second = hosted.get("/workspaces", hosted.second.session)
    assert second.status_code == 200, second.text
    second_ids = {row["workspace_id"] for row in second.json()}
    assert "second-workspace" in second_ids
    assert "first-workspace" not in second_ids
    assert second_ids.isdisjoint(set(by_id) - {"default"})


# --------------------------------------------------------------------------- #
# the write
# --------------------------------------------------------------------------- #


def test_creation_adds_a_workspace_the_read_then_shows(hosted: HostedHarness) -> None:
    """A created workspace appears in the read and holds nothing."""
    context = _context_for(hosted, hosted.first)
    created = create_workspace(context, workspace_id="second-group", title="Second group")
    assert created.root_dir == "workspaces/second-group"

    response = hosted.get("/workspaces", hosted.first.session)
    assert response.status_code == 200, response.text
    by_id = {row["workspace_id"]: row for row in response.json()}
    assert by_id["second-group"]["title"] == "Second group"
    assert by_id["second-group"]["project_count"] == 0


def test_a_second_write_with_the_same_id_is_refused(hosted: HostedHarness) -> None:
    context = _context_for(hosted, hosted.first)
    create_workspace(context, workspace_id="once", title="Once")
    with pytest.raises(ApplicationRefusedError):
        create_workspace(context, workspace_id="once", title="Twice")


def test_an_id_that_cannot_be_a_workspace_id_is_refused(hosted: HostedHarness) -> None:
    context = _context_for(hosted, hosted.first)
    with pytest.raises(ApplicationRefusedError):
        create_workspace(context, workspace_id="../escape", title="Escape")


# --------------------------------------------------------------------------- #
# the workspace-scoped reads
# --------------------------------------------------------------------------- #

#: The three reads design §4.2 names, one path per shape the home groups by.
SCOPED_READS = (
    "/workspaces/{workspace}/projects/cards",
    "/workspaces/{workspace}/projects",
    "/workspaces/{workspace}/conversations",
)


def _record_a_project(hosted: HostedHarness, workspace_id: str, project_id: str) -> None:
    """Put one more project in the first organization, in its own workspace."""
    context = _context_for(hosted, hosted.first)
    if workspace_id not in {"first-workspace", "default"}:
        create_workspace(context, workspace_id=workspace_id, title=workspace_id)
    record_project(
        context,
        ProjectRequest(
            project_id=project_id,
            workspace_id=workspace_id,
            subject_pseudonym=f"{project_id}-subject",
        ),
    )


def test_scoped_reads_serve_one_workspace_in_the_store_wide_shape(
    hosted: HostedHarness,
) -> None:
    """Each read narrows to the named workspace and keeps the global shape.

    ``first-workspace`` holds the seeded project and conversation;
    ``other-group`` is made here and holds a project of its own; ``default``
    holds nothing. Three answers, so a filter that did nothing and a filter
    that dropped everything are both red.
    """
    _record_a_project(hosted, "other-group", "other-project")

    cards = hosted.get("/workspaces/first-workspace/projects/cards", hosted.first.session)
    assert cards.status_code == 200, cards.text
    first_cards = cards.json()
    assert [card["project_id"] for card in first_cards] == ["first-project"]

    # The card's shape is the store-wide card's shape, measured against the
    # route itself rather than a copied field list.
    store_wide = hosted.get("/projects/cards", hosted.first.session)
    assert store_wide.status_code == 200, store_wide.text
    by_id = {card["project_id"]: card for card in store_wide.json()}
    assert first_cards[0] == by_id["first-project"]
    assert set(first_cards[0]) == set(by_id["first-project"])

    other_cards = hosted.get("/workspaces/other-group/projects/cards", hosted.first.session)
    assert other_cards.status_code == 200, other_cards.text
    assert [card["project_id"] for card in other_cards.json()] == ["other-project"]

    empty_cards = hosted.get("/workspaces/default/projects/cards", hosted.first.session)
    assert empty_cards.status_code == 200, empty_cards.text
    assert empty_cards.json() == []

    projects = hosted.get("/workspaces/first-workspace/projects", hosted.first.session)
    assert projects.status_code == 200, projects.text
    assert [row["project_id"] for row in projects.json()] == ["first-project"]
    assert set(projects.json()[0]) == set(hosted.get("/projects", hosted.first.session).json()[0])

    other_projects = hosted.get("/workspaces/other-group/projects", hosted.first.session)
    assert [row["project_id"] for row in other_projects.json()] == ["other-project"]

    conversations = hosted.get("/workspaces/first-workspace/conversations", hosted.first.session)
    assert conversations.status_code == 200, conversations.text
    assert [row["conversation_id"] for row in conversations.json()] == [
        hosted.first.conversation_id
    ]
    assert conversations.json()[0] == hosted.get("/conversations", hosted.first.session).json()[0]

    other_conversations = hosted.get("/workspaces/other-group/conversations", hosted.first.session)
    assert other_conversations.status_code == 200, other_conversations.text
    assert other_conversations.json() == []

    empty_conversations = hosted.get("/workspaces/default/conversations", hosted.first.session)
    assert empty_conversations.json() == []


def test_scoped_reads_refuse_a_workspace_this_store_does_not_hold(
    hosted: HostedHarness,
) -> None:
    """A misaddressed workspace is refused, and another organization's is absent.

    The two cases are one refusal on purpose: the second organization's
    workspace is not a special case in this store, it is simply a row this
    store does not hold. The control at the end is the second organization
    reading its own workspace, so the witness is not satisfied by every read
    refusing.
    """
    for template in SCOPED_READS:
        missing = hosted.get(template.format(workspace="no-such-workspace"), hosted.first.session)
        assert missing.status_code == 403, (template, missing.text)
        assert missing.json()["reason"] == "workspace_not_found"

        foreign = hosted.get(template.format(workspace="second-workspace"), hosted.first.session)
        assert foreign.status_code == 403, (template, foreign.text)
        assert foreign.json()["reason"] == "workspace_not_found"

    cards = hosted.get("/workspaces/second-workspace/projects/cards", hosted.second.session)
    assert cards.status_code == 200, cards.text
    assert [card["project_id"] for card in cards.json()] == ["second-project"]


# --------------------------------------------------------------------------- #
# the binding
# --------------------------------------------------------------------------- #


def test_a_workspace_that_holds_a_project_cannot_be_deleted(hosted: HostedHarness) -> None:
    """``ON DELETE RESTRICT``: the key is what makes D4 true in the schema."""
    store = hosted.stores.store(hosted.first.organization_id)
    with pytest.raises(IntegrityError):
        store.session.execute(
            delete(WorkspaceRow).where(WorkspaceRow.workspace_id == "first-workspace")
        )
        store.session.flush()
    store.session.rollback()


def test_an_empty_workspace_can_be_deleted(hosted: HostedHarness) -> None:
    """The restriction is the project, not the workspace: an empty one goes."""
    context = _context_for(hosted, hosted.first)
    create_workspace(context, workspace_id="empty-group", title="Empty")
    store = hosted.stores.store(hosted.first.organization_id)
    store.session.execute(delete(WorkspaceRow).where(WorkspaceRow.workspace_id == "empty-group"))
    store.session.commit()
    remaining: list[WorkspaceRow] = list(
        store.session.scalars(
            WorkspaceRow.__table__.select().where(WorkspaceRow.workspace_id == "empty-group")
        ).all()
    )
    assert remaining == []


# --------------------------------------------------------------------------- #
# the migration
# --------------------------------------------------------------------------- #


def test_a_store_at_0042_backfills_one_row_per_distinct_label(db_path: Path) -> None:
    """One row per label, the oldest keeping the legacy directory."""
    alembic_command.upgrade(alembic_config(db_path), "0042")
    connection = sqlite3.connect(db_path)
    try:
        connection.execute(
            "INSERT INTO organizations (organization_id, display_name, created_at) "
            "VALUES ('org-1', 'Org one', '2026-01-01T00:00:00+00:00')"
        )
        for project_id, label, created_at in (
            ("p-old", "older-ws", "2026-01-01T00:00:00+00:00"),
            ("p-new", "newer-ws", "2026-01-02T00:00:00+00:00"),
        ):
            connection.execute(
                "INSERT INTO paper_projects "
                "(project_id, workspace_id, subject_pseudonym, consent_ref, created_at) "
                "VALUES (?, ?, 'subject', NULL, ?)",
                (project_id, label, created_at),
            )
        connection.commit()
    finally:
        connection.close()

    alembic_command.upgrade(alembic_config(db_path), "head")

    connection = sqlite3.connect(db_path)
    try:
        roots = dict(connection.execute("SELECT workspace_id, root_dir FROM workspaces").fetchall())
        organizations = {
            row[0]
            for row in connection.execute("SELECT organization_id FROM workspaces").fetchall()
        }
    finally:
        connection.close()
    assert roots == {"older-ws": "workspace", "newer-ws": "workspaces/newer-ws"}
    assert organizations == {"org-1"}


def test_a_fresh_store_has_one_default_workspace(migrated_db: Path) -> None:
    """A store with no projects still resolves to a workspace."""
    connection = sqlite3.connect(migrated_db)
    try:
        rows = connection.execute("SELECT workspace_id, title, root_dir FROM workspaces").fetchall()
    finally:
        connection.close()
    assert rows == [("default", "My workspace", "workspace")]
