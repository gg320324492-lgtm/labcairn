"""Which task a paper project belongs to, and the context bound to it.

**A project is not a task, but a round's work is about one task.** The
import state machine creates a task for every manuscript it brings in, and
the project's material is ingested and bound to that task. The home's project
card and the apply round both need that task's id: the card opens the
revision frame bound to the project's own task, and an apply publishes its
output version, artefacts and dossier under the project's task rather than
whichever task the workspace's selection happens to name.

**The binding is resolved from the store's own records, never guessed from
the workspace's current selection.** The import job under the workspace's
``.labcairn/imports`` directory names the task for a project it imported;
otherwise a task that holds the project's material source is the project's
task. A store that holds a single task has only that task to offer. When no
record names a task, the answer is ``None`` rather than the service's
current task.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace

from sqlalchemy import select

from labcairn.application.context import ApplicationContext
from labcairn.application.refusal import ApplicationRefusal, ApplicationRefusedError
from labcairn.core.ids import parse_task_id
from labcairn.db.models import PaperProjectRow, PaperVersionRow, TaskRow
from labcairn.workspace.roots import Workspace, WorkspaceError


def _import_job_tasks(context: ApplicationContext, project_ids: set[str]) -> dict[str, str]:
    """The task each project's newest succeeded import job names.

    The job files live in the workspace the import wrote to; a job names both
    the project and the task it created, which is the exact record the
    project card and the apply round need.
    """
    from labcairn.application.imports import list_imports

    try:
        listed = list_imports(context).imports
    except Exception:
        return {}
    found: dict[str, str] = {}
    for job in listed:
        if (
            job.project_id in project_ids
            and job.task_id is not None
            and job.project_id not in found
        ):
            found[job.project_id] = job.task_id
    return found


def project_task_ids(
    context: ApplicationContext,
    project_ids: Iterable[str],
    *,
    single_task_fallback: bool = True,
) -> dict[str, str]:
    """The task ids the named projects are bound to, where the store says so.

    **The import job is the exact record.** A project imported by the state
    machine names its task in the persisted job; the task's own bound source
    list is the next witness. A project whose material is held by exactly one
    task resolves to it; two tasks holding the same material is ambiguous and
    answers nothing rather than picking one. A store that holds only one task
    has only that task to offer, which keeps a single-task legacy workspace
    working without pretending a selection is a project binding.
    """
    wanted = set(project_ids)
    if not wanted:
        return {}
    session = context.store.session
    tasks = list(
        session.scalars(select(TaskRow).order_by(TaskRow.created_at, TaskRow.task_id)).all()
    )
    existing = {task.task_id for task in tasks}
    resolved = {
        project_id: task_id
        for project_id, task_id in _import_job_tasks(context, wanted).items()
        if task_id in existing
    }
    missing = wanted - set(resolved)
    if not missing:
        return resolved

    rows = session.execute(
        select(PaperVersionRow.project_id, PaperVersionRow.source_id).where(
            PaperVersionRow.project_id.in_(missing)
        )
    ).all()
    sources: dict[str, set[str]] = {}
    for project_id, source_id in rows:
        sources.setdefault(project_id, set()).add(source_id)

    for project_id in sorted(missing):
        source_ids = sources.get(project_id, set())
        if source_ids:
            candidates = [task for task in tasks if source_ids.intersection(task.bound_source_ids)]
            if len(candidates) == 1:
                resolved[project_id] = candidates[0].task_id
                continue
            exact = [task for task in candidates if set(task.bound_source_ids) == source_ids]
            if len(exact) == 1:
                resolved[project_id] = exact[0].task_id
                continue
        elif single_task_fallback and len(tasks) == 1:
            resolved[project_id] = tasks[0].task_id
    return resolved


def project_task_id(context: ApplicationContext, project_id: str) -> str | None:
    """The task one project belongs to, or ``None`` when no record names one."""
    return project_task_ids(context, (project_id,)).get(project_id)


def workspace_id_for_task(context: ApplicationContext, task_id: str) -> str | None:
    """The workspace of the project whose own task is ``task_id``, if any.

    Used when an unnamed task selection has to decide which workspace row it
    is recorded on. Only an exact project-to-task record counts; the
    single-task fallback is not a project binding and is deliberately left
    out.
    """
    session = context.store.session
    project_ids = list(
        session.scalars(
            select(PaperProjectRow.project_id).order_by(
                PaperProjectRow.created_at, PaperProjectRow.project_id
            )
        ).all()
    )
    resolved = project_task_ids(context, project_ids, single_task_fallback=False)
    for project_id in project_ids:
        if resolved.get(project_id) == task_id:
            row = session.scalar(
                select(PaperProjectRow.workspace_id).where(PaperProjectRow.project_id == project_id)
            )
            return str(row) if row is not None else None
    return None


def context_for_task(context: ApplicationContext, task_id: str) -> ApplicationContext:
    """The same context bound to ``task_id``'s own output area.

    The workspace root and source roots stay the same; only the task whose
    output area the round writes into changes. A task the store does not hold
    is refused before a workspace is bound.
    """
    if str(context.task_id) == task_id:
        return context
    session = context.store.session
    if session.scalar(select(TaskRow.task_id).where(TaskRow.task_id == task_id)) is None:
        raise ApplicationRefusedError(
            ApplicationRefusal.TASK_NOT_FOUND,
            f"the store holds no task with the id {task_id!r}.",
        )
    roots = tuple(root.path for root in context.workspace.source_roots)
    try:
        workspace = Workspace.bind(
            context.workspace.selected_root,
            task_id=parse_task_id(task_id),
            source_dirs=roots,
        )
    except (ValueError, WorkspaceError) as error:
        raise ApplicationRefusedError(
            ApplicationRefusal.TASK_NOT_FOUND,
            f"the task {task_id!r} could not be bound to the workspace: {error}",
        ) from error
    return replace(context, workspace=workspace)


def context_for_project_task(context: ApplicationContext, project_id: str) -> ApplicationContext:
    """The context bound to the project's own task, or a refusal.

    **Never the workspace's current task.** An apply or an export whose
    project has no recorded task binding is refused rather than allowed to
    write into whichever task the selection happens to name: output under
    another project's task would be a dossier about one project filed under
    another's work.
    """
    task_id = project_task_id(context, project_id)
    if task_id is None:
        raise ApplicationRefusedError(
            ApplicationRefusal.TASK_NOT_FOUND,
            f"the project {project_id!r} is not bound to a task, so the round "
            "cannot name the task its output and dossier belong to.",
        )
    return context_for_task(context, task_id)


__all__ = [
    "context_for_project_task",
    "context_for_task",
    "project_task_id",
    "project_task_ids",
    "workspace_id_for_task",
]
