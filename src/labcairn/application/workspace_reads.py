"""The workspace-scoped listings: one workspace's projects, cards and threads.

**Why these are here and not in :mod:`labcairn.application.workspaces`.**
The workspace module is imported by the papers layer, and the home and
trajectory readers pull in the guidance and paper modules; importing them
from ``workspaces`` made those modules unimportable as a process's first
import (a cycle the layer's own import-order witness caught). This module is
imported by the API routes alone, so the dependency points one way.

**Each read names the workspace before it reads.** The resolution is
:func:`~labcairn.application.workspaces.require_workspace` — the row the
store holds, never a path composed from the request — and the narrowings
are the store-wide readers' own optional ``workspace_id``, so a card means
the same thing here and on ``GET /projects/cards``.
"""

from __future__ import annotations

from labcairn.application.context import ApplicationContext
from labcairn.application.home import (
    ConversationListed,
    ProjectCard,
    list_conversations,
    list_project_cards,
)
from labcairn.application.trajectory import PaperProjectListed, list_paper_projects
from labcairn.application.workspaces import require_workspace


def list_workspace_projects(
    context: ApplicationContext, workspace_id: str
) -> tuple[PaperProjectListed, ...]:
    """The projects one workspace holds, oldest first.

    The store-wide :func:`~labcairn.application.trajectory.list_paper_projects`
    keeps answering; this read names the workspace first, so the narrowing
    can only happen to a workspace the store really holds.

    :raises ApplicationRefusedError: the workspace is not in the store.
    """
    require_workspace(context, workspace_id)
    return list_paper_projects(context, workspace_id=workspace_id)


def list_workspace_project_cards(
    context: ApplicationContext, workspace_id: str
) -> tuple[ProjectCard, ...]:
    """The project cards one workspace holds, in the store-wide card's shape.

    It is :func:`~labcairn.application.home.list_project_cards` with a
    filter, not a second card model, so ``GET /workspaces/{id}/projects/cards``
    and ``GET /projects/cards`` cannot describe one project two ways.

    :raises ApplicationRefusedError: the workspace is not in the store.
    """
    require_workspace(context, workspace_id)
    return list_project_cards(context, workspace_id=workspace_id)


def list_workspace_conversations(
    context: ApplicationContext, workspace_id: str
) -> tuple[ConversationListed, ...]:
    """The conversations about one workspace's projects, newest first.

    A thread is bound to a project and the project names the workspace, so
    the narrow is the projects' own column; the listing's shape is the
    store-wide read's.

    :raises ApplicationRefusedError: the workspace is not in the store.
    """
    require_workspace(context, workspace_id)
    return list_conversations(context, workspace_id=workspace_id)
