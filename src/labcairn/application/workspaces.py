"""The multi-project home's workspaces: the read, and the write the CLI makes.

**A workspace is an organization's row and directory** (design
``docs/design/multi-project-home-and-workspace-binding-2026-12-14.md``,
decision W1). The organization stays the tenancy key — the store a context
holds is already that organization's own file (D5) — so a read of the store
is organization-scoped by construction and never takes an organization id
from a request.

**The read carries addresses and counts, no material.** ``GET /workspaces``
answers the fields the home groups its cards by: the workspace's id, the
title it draws as a heading, when the row was created, and how many projects
name it. The home reads only ``workspace_id`` and ``title``; ``created_at``
and ``project_count`` are carried so the served body matches the generated
type without a later edit.

**A selection is recorded on the workspace it is about** (design §4.4).
``POST /task/select`` moves the service's binding and then points one row's
``current_task_id`` at the task, so the home's frame and the service's
health answer name the same task. A body that names a workspace writes that
row; one that names none writes the default row, the workspace the service
is started in.

**Creation is CLI-first** (D1). There is deliberately no create route: an
owner's standing instruction is that a workspace comes into being through
``labcairn workspaces create``, and a surface that could mint one would be a
second way to make the thing the design gives one way of making.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import func, select

from labcairn.application.context import ApplicationContext
from labcairn.application.models import Result
from labcairn.application.refusal import ApplicationRefusal, ApplicationRefusedError
from labcairn.db.models import PaperProjectRow, WorkspaceRow

#: The closed shape a workspace id must have. The same rule the organization
#: id follows: a caller-minted key, and the filesystem path is composed from
#: the row rather than concatenated from the id.
_WORKSPACE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$")

#: The default workspace's directory, relative to the organization's own.
#: Revision 0043 gives only that row the legacy directory (design §6.3), so
#: the value is how the default workspace is recognised without a
#: ``root_kind`` column.
_LEGACY_ROOT_DIR = "workspace"


class WorkspaceListed(Result):
    """One workspace, as the home's workspace groups draw it.

    **Addresses and counts, not material.** ``workspace_id`` is the group's
    key and matches ``ProjectCard.workspace_id``; ``title`` is the heading;
    ``project_count`` says how many projects name it. No directory, no
    account and no material is carried.

    **``current_task_id`` is the task the workspace's revision work is
    about** (design §4.4), and it is ``None`` for a workspace whose revision
    work has not started. It is an address the frame binds through, not a
    claim about the service's current binding: the service holds one
    binding, and the row that names the workspace it is started in is where
    a selection is recorded.
    """

    workspace_id: str
    title: str
    created_at: datetime
    project_count: int
    current_task_id: str | None = None


class WorkspaceCreated(Result):
    """The workspace a ``labcairn workspaces create`` wrote.

    The directory is named for the operator's benefit — it is relative to
    the organization's own directory, and the matrix says where the material
    will live — and is not an address the service will resolve from a
    request.
    """

    workspace_id: str
    title: str
    root_dir: str
    created_at: datetime


def ensure_workspace_for_project(
    context: ApplicationContext,
    workspace_id: str,
    *,
    now: datetime | None = None,
) -> None:
    """Make ``workspace_id`` name a row before a project names it.

    **A project's label is how a workspace comes to exist for an existing
    workflow.** The migration backfills a row for every label a store
    already holds; this does the same for a label first named after the
    migration, so ``papers project-add`` keeps working for a caller that has
    not run ``workspaces create``. The row is the ordinary managed one —
    ``workspaces/<id>`` — because the default workspace already holds the
    legacy directory, and nothing here moves material.

    It is a flush, not a commit: the caller's transaction writes the project
    and the workspace together or not at all.
    """
    session = context.store.session
    if (
        session.scalar(
            select(WorkspaceRow.workspace_id).where(WorkspaceRow.workspace_id == workspace_id)
        )
        is not None
    ):
        return
    session.add(
        WorkspaceRow(
            workspace_id=workspace_id,
            organization_id="local",
            owner_account_id=None,
            title=workspace_id,
            root_dir=f"workspaces/{workspace_id}",
            created_at=now if now is not None else datetime.now(UTC),
        )
    )
    session.flush()


def list_workspaces(context: ApplicationContext) -> tuple[WorkspaceListed, ...]:
    """This store's workspaces, oldest first, with their project counts.

    **Organization-scoped by the store, not by a filter.** The context's
    session is the organization's own store file, so every row it reads is
    that organization's; two organizations are two files and neither read
    can see the other's. The count is one grouped query rather than a read
    per workspace.

    :raises ApplicationRefusedError: the task's own store session is not
        usable.
    """
    session = context.store.session
    counts = dict(
        session.execute(
            select(PaperProjectRow.workspace_id, func.count()).group_by(
                PaperProjectRow.workspace_id
            )
        ).all()
    )
    rows: Sequence[WorkspaceRow] = session.scalars(
        select(WorkspaceRow).order_by(WorkspaceRow.created_at, WorkspaceRow.workspace_id)
    ).all()
    return tuple(
        WorkspaceListed(
            workspace_id=row.workspace_id,
            title=row.title,
            created_at=row.created_at,
            project_count=int(counts.get(row.workspace_id, 0)),
            current_task_id=row.current_task_id,
        )
        for row in rows
    )


def resolve_selection_workspace(
    context: ApplicationContext, workspace_id: str | None, task_id: str
) -> WorkspaceRow | None:
    """The workspace a selection is recorded on, or ``None`` when there is none.

    **A selection that names a workspace is about that workspace.** The row
    is resolved from this store through :func:`require_workspace`, so an id
    no row carries is refused — a workspace another organization holds is
    simply a row this store does not hold — and the refusal happens before
    the selection moves anything.

    **A selection that names none is about the workspace the service was
    started in**, unless a row already names the task. The service holds one
    binding and the workbench sends no workspace id, so the row that
    describes its own workspace is where the value goes: the default row,
    whose directory is the one the service binds (the legacy ``workspace``
    root, design §6.3; the oldest row when a hand-built store has none).

    **A task some other row already names is left where it is.** The
    workbench selects a workspace's task only after reading it from that
    workspace's row, so writing the default row there would make two rows
    claim one task — and the home would then open the wrong workspace's
    frame. The selection is already recorded on the row that named it, and
    the row that named it is the answer.

    **A project's own task names its workspace.** When no row names the
    task yet, the project whose import job or bound material names it is the
    workspace the selection is about: an unnamed selection from the top bar
    after a project import still points that project's workspace row at the
    task it already owns. A task no project claims keeps the default rule.

    :raises ApplicationRefusedError: ``workspace_id`` names no row of this
        store.
    """
    session = context.store.session
    if workspace_id is not None:
        return require_workspace(context, workspace_id)
    named: WorkspaceRow | None = session.scalars(
        select(WorkspaceRow).where(WorkspaceRow.current_task_id == task_id)
    ).first()
    if named is not None:
        return named
    from labcairn.application.project_tasks import workspace_id_for_task

    project_workspace = workspace_id_for_task(context, task_id)
    if project_workspace is not None:
        row = session.scalar(
            select(WorkspaceRow).where(WorkspaceRow.workspace_id == project_workspace)
        )
        if row is not None:
            return row
    return session.scalars(
        select(WorkspaceRow).order_by(
            WorkspaceRow.root_dir != _LEGACY_ROOT_DIR,
            WorkspaceRow.created_at,
            WorkspaceRow.workspace_id,
        )
    ).first()


def record_current_task(
    context: ApplicationContext, row: WorkspaceRow | None, task_id: str
) -> None:
    """Point *row* at the task a successful selection bound the service to.

    **Called after the selection succeeded, never before.** The selector (or
    the hosted seam) has already refused a task this store does not hold, so
    the value written here names a task that existed at the moment it was
    written. A selection is a change to the workspace's pointer, and this is
    the row's half of that pointer — the file the hosted seam writes and the
    row the home reads must say the same task.

    ``row`` is ``None`` for a store that holds no workspace row at all; the
    selection stands on its own there and there is nothing to point.
    """
    if row is None:
        return
    row.current_task_id = task_id
    context.store.session.commit()


def require_workspace(context: ApplicationContext, workspace_id: str) -> WorkspaceRow:
    """The row ``workspace_id`` names, or a refusal that it names nothing.

    **The workspace is resolved from the store, never composed into a
    path.** A scoped read is allowed to narrow to a row this store holds;
    an id that no row carries is refused by name, and no directory is built
    from a caller's string. A malformed id is simply an id no row carries,
    so it meets the same refusal.

    The store is already the organization's own file, so a row found here is
    this organization's row (design D5); the boundary witness is two
    organizations' stores, not a filter on this query.

    :raises ApplicationRefusedError: no row carries the id.
    """
    row = context.store.session.scalar(
        select(WorkspaceRow).where(WorkspaceRow.workspace_id == workspace_id)
    )
    if row is None:
        raise ApplicationRefusedError(
            ApplicationRefusal.WORKSPACE_NOT_FOUND,
            f"this store holds no workspace named {workspace_id!r}",
        )
    return row


def create_workspace(
    context: ApplicationContext,
    *,
    workspace_id: str,
    title: str,
    organization_id: str = "local",
    owner_account_id: str | None = None,
    now: datetime | None = None,
) -> WorkspaceCreated:
    """Write one workspace row for this store.

    **The id is checked against a closed shape before it is written.** A key
    that cannot be a workspace id is refused by name rather than stored and
    discovered later, and the refusal is the same one a forged path would
    meet: the id is a label the store resolves, never a path a caller
    composes.

    **A second write with the same id is refused.** The id is minted once,
    and a workspace that overwrote another would make two directories wear
    one name.

    **The directory is the row's, not the request's.** The default workspace
    keeps ``workspace``; every other one records ``workspaces/<id>`` and its
    directory is created on demand, when a project is created in it. The
    command records the row and the path it will use; it does not move
    material (D3/D4).

    :raises ApplicationRefusedError: the id is not a workspace id, or the
        store already holds it.
    """
    if not _WORKSPACE_ID.match(workspace_id):
        raise ApplicationRefusedError(
            ApplicationRefusal.ARGUMENTS_INVALID,
            f"the workspace id {workspace_id!r} is not a workspace id. A workspace "
            "id is 1 to 128 ASCII letters, digits, underscores or hyphens, and "
            "begins with a letter or a digit.",
        )
    moment = now if now is not None else datetime.now(UTC)
    session = context.store.session
    taken = session.scalar(
        select(WorkspaceRow.workspace_id).where(WorkspaceRow.workspace_id == workspace_id)
    )
    if taken is not None:
        raise ApplicationRefusedError(
            ApplicationRefusal.PAPER_ALREADY_RECORDED,
            f"the store already holds a workspace with the id {workspace_id!r}. "
            "A workspace id is minted once: a second write with it would be a "
            "second workspace wearing one name, and a reader could not tell "
            "which of the two the store is talking about.",
        )
    root_dir = f"workspaces/{workspace_id}"
    row = WorkspaceRow(
        workspace_id=workspace_id,
        organization_id=organization_id,
        owner_account_id=owner_account_id,
        title=title,
        root_dir=root_dir,
        created_at=moment,
    )
    session.add(row)
    session.commit()
    return WorkspaceCreated(
        workspace_id=row.workspace_id,
        title=row.title,
        root_dir=row.root_dir,
        created_at=row.created_at,
    )
