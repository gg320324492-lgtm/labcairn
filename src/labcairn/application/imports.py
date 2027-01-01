"""The import state machine: one uploaded manuscript, from bytes to a review round.

**One operation, eight recorded steps.** A person choosing a file in the
workbench is asking for the whole chain — the bytes copied into the workspace,
a task that holds them, a paper project, the ledger's ingestion, a version, the
comments extracted, the opinions located and the review round listed. The
chain used to be assembled by the desktop shell out of separate CLI calls, so
a failure halfway left no record of where it stopped and a second click started
again from the top. This module is the chain as one operation with a persisted
job: every step carries its own state, error code and diagnostic id, the ids
are derived from the workspace and the file's hash, and a retry resumes the
steps that did not succeed.

**The ids are derived, not minted.** ``import_id``, ``project_id`` and
``version_id`` come from the workspace id and the content hash, so the same
bytes imported twice are the same import, the same project and the same
version. A repeated click, a page refresh or a service restart finds the job
file under ``<workspace>/.labcairn/imports/`` and continues it rather than
making a second project.

**The job file is the state.** It lives inside the workspace the import is
for, so a hosted organization's import is recorded in that organization's own
directory and never in a local workspace. The file is written atomically after
every step, so a crash leaves the last completed step rather than a torn file.
"""

from __future__ import annotations

import hashlib
import re
import threading
import uuid
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from labcairn.application import records
from labcairn.application.approvals import register_access_grant
from labcairn.application.context import ApplicationContext, store_refusals
from labcairn.application.material_ingestion import ingest_material
from labcairn.application.papers import (
    ProjectRequest,
    VersionRequest,
    record_project,
    record_version,
)
from labcairn.application.refusal import ApplicationRefusal, ApplicationRefusedError
from labcairn.application.review import read_review_opinions
from labcairn.application.round_plan import IMPORT_ROW
from labcairn.application.tasks import create_task
from labcairn.application.trajectory import list_review_rounds
from labcairn.application.workspaces import (
    ensure_workspace_for_project,
    record_current_task,
    require_workspace,
    resolve_selection_workspace,
)
from labcairn.core.ids import parse_task_id
from labcairn.db.models import PaperVersionRow, TaskRow, WorkspaceRow
from labcairn.db.repository import list_stages, load_paper_project
from labcairn.papers.feedback import record_feedback
from labcairn.runtime.lifecycle import StageStatus, TaskGoal
from labcairn.security.capabilities import MAX_SOURCE_READ_BYTES
from labcairn.security.permissions import Grant
from labcairn.sources.source import SourceReadability
from labcairn.workspace.roots import Workspace

#: The extensions the import accepts, matching the desktop shell's own list.
SUPPORTED_EXTENSIONS: Final[tuple[str, ...]] = (".docx", ".pptx", ".xlsx", ".md", ".pdf")

#: The steps, in the order they run.
IMPORT_STEPS: Final[tuple[str, ...]] = (
    "copy",
    "task",
    "project",
    "ingest",
    "version",
    "extract",
    "locate",
    "round",
)

#: The ways a person can hand a file to the product, as the import screen says.
IMPORT_INPUT_METHODS: Final[tuple[str, ...]] = ("browser", "cli", "desktop")

_IMPORT_ID = re.compile(r"^imp-[0-9a-f]{16}$")
_LOCKS: dict[str, threading.Lock] = {}
_LOCKS_GUARD = threading.Lock()

StepState = Literal["pending", "running", "succeeded", "failed"]
JobState = Literal["queued", "running", "succeeded", "failed"]


class ImportStep(BaseModel):
    """One step of an import, with what happened when it ran."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    state: StepState = "pending"
    detail: str | None = None
    error_code: str | None = None
    diagnostic_id: str | None = None
    started_at: str | None = None
    finished_at: str | None = None


class ImportJob(BaseModel):
    """The persisted state of one import, from upload to review round."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    import_id: str
    project_id: str
    version_id: str
    filename: str
    project_name: str
    workspace_id: str
    workspace_path: str
    source_root: str
    target_name: str
    target_path: str
    source_sha256: str
    state: JobState
    steps: tuple[ImportStep, ...]
    task_id: str | None = None
    source_id: str | None = None
    source_kind: str | None = None
    source_readability: str | None = None
    comment_count: int = 0
    opinion_count: int = 0
    located_count: int = 0
    uncertain_count: int = 0
    round_created_at: str | None = None
    notice: str | None = None
    #: Whether this response matched an import that had already succeeded.
    #: The same bytes in the same workspace are one import; a repeated
    #: request returns the existing job with this flag set rather than
    #: creating a second project or version.
    duplicate: bool = False
    error_code: str | None = None
    error_message: str | None = None
    diagnostic_id: str | None = None
    created_at: str
    updated_at: str


class ImportContext(BaseModel):
    """What the import screen shows before a file is chosen."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    workspace_id: str
    workspace_path: str
    source_root: str
    workspace_ready: bool
    target_name: str
    target_path: str
    project_name: str
    supported_extensions: tuple[str, ...]
    #: The largest file the import reads, so the preview can refuse an
    #: oversized file before uploading its bytes.
    max_source_bytes: int
    input_methods: tuple[str, ...]
    cli_command: str
    remedy: str | None = None
    diagnostic_id: str | None = None
    #: Whether these bytes already succeeded in this workspace, and the
    #: project they belong to, so the preview can say so before the upload.
    duplicate: bool = False
    duplicate_project_name: str | None = None


class ImportList(BaseModel):
    """The imports this workspace holds, newest first."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    imports: tuple[ImportJob, ...]


def _clean_filename(filename: str) -> str:
    """The file's base name, with either separator treated as a separator."""
    normalized = filename.replace("\\", "/").strip()
    return PurePosixPath(normalized).name


def _validate_upload(filename: str, data: bytes) -> None:
    if not filename or filename in {".", ".."}:
        raise ApplicationRefusedError(
            ApplicationRefusal.IMPORT_UNSUPPORTED_FILE,
            "the import needs a file name; the request carried none.",
        )
    suffix = PurePosixPath(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ApplicationRefusedError(
            ApplicationRefusal.IMPORT_UNSUPPORTED_FILE,
            f"the file {filename!r} has extension {suffix or '(none)'!r}; the import "
            f"accepts {', '.join(SUPPORTED_EXTENSIONS)}.",
        )
    if not data:
        raise ApplicationRefusedError(
            ApplicationRefusal.IMPORT_EMPTY,
            f"the file {filename!r} is empty; there is nothing to import.",
        )
    if len(data) > MAX_SOURCE_READ_BYTES:
        raise ApplicationRefusedError(
            ApplicationRefusal.IMPORT_TOO_LARGE,
            f"the file {filename!r} is {len(data)} bytes, and the import reads at most "
            f"{MAX_SOURCE_READ_BYTES}.",
        )


def _lock_for(import_id: str) -> threading.Lock:
    with _LOCKS_GUARD:
        lock = _LOCKS.get(import_id)
        if lock is None:
            lock = threading.Lock()
            _LOCKS[import_id] = lock
        return lock


def _imports_dir(selected_root: Path) -> Path:
    return selected_root / ".labcairn" / "imports"


def _job_path(selected_root: Path, import_id: str) -> Path:
    return _imports_dir(selected_root) / f"{import_id}.json"


def _load_job(selected_root: Path, import_id: str) -> ImportJob | None:
    path = _job_path(selected_root, import_id)
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        return None
    try:
        return ImportJob.model_validate_json(raw)
    except ValueError:
        return None


def _save_job(selected_root: Path, job: ImportJob) -> None:
    path = _job_path(selected_root, job.import_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(job.model_dump_json(indent=2), encoding="utf-8")
    temporary.replace(path)


def _default_workspace_id(context: ApplicationContext) -> str:
    """The workspace an unnamed import belongs to.

    **The legacy row is the service's own workspace.** It is chosen first
    rather than by whichever row names the current task, because importing
    updates that row's current task; resolving through the pointer would make
    a repeated import resolve a different row and derive a different import
    id. A store with no legacy row falls back to its oldest row.
    """
    row = context.store.session.scalars(
        select(WorkspaceRow).order_by(
            WorkspaceRow.root_dir != "workspace",
            WorkspaceRow.created_at,
            WorkspaceRow.workspace_id,
        )
    ).first()
    return "default" if row is None else row.workspace_id


def _requested_workspace_id(context: ApplicationContext, workspace_id: str | None) -> str:
    """The workspace id the request names, resolved against this store.

    An explicit id must name a row of this organization's store; an unnamed
    request uses the stable default workspace. Resolving here keeps the
    refusal before any file or job is written.
    """
    if workspace_id is None:
        return _default_workspace_id(context)
    return require_workspace(context, workspace_id).workspace_id


def _bind_workspace_task(
    context: ApplicationContext,
    workspace_id: str,
    task_id: str,
    *,
    moment: datetime,
) -> None:
    """Point the import's workspace row at the task the import owns.

    **The row follows the import, not the other way round.** A workspace
    whose row already named an older task used to keep that pointer after a
    second import, so opening the new project's card selected the old task.
    The imported project's own task is now the workspace's current task; the
    project card also carries the task id so an older project still opens
    its own task rather than the workspace's latest.
    """
    ensure_workspace_for_project(context, workspace_id, now=moment)
    row = resolve_selection_workspace(context, workspace_id, task_id)
    record_current_task(context, row, task_id)


def _source_root_for(context: ApplicationContext) -> Path:
    roots = context.workspace.source_roots
    if roots:
        return roots[0].path
    candidate = context.workspace.selected_root / "materials"
    candidate.mkdir(parents=True, exist_ok=True)
    return candidate


def _rebind(context: ApplicationContext, *, task_id: str, source_root: Path) -> ApplicationContext:
    roots = tuple(root.path for root in context.workspace.source_roots)
    source_dirs = roots if source_root in roots else (*roots, source_root)
    workspace = Workspace.bind(
        context.workspace.selected_root,
        task_id=parse_task_id(task_id),
        source_dirs=source_dirs,
    )
    return replace(context, workspace=workspace)


def _ensure_import_stage(
    context: ApplicationContext,
    *,
    task_id: str,
    source_root: Path,
    source_sha256: str,
    moment: datetime,
) -> None:
    """Record the completed import stage the plan's import step reads.

    **The web import and the revision loop write the same row.** The round
    plan declares `import` and reads its progress from a stage row of that
    name; an import that finished every step but wrote no row left the plan
    and the phase rail drawing a completed import as waiting. A duplicate
    request returns the job that already succeeded, so this checks for the
    completed row before writing one and never adds a second attempt for the
    same imported task.
    """
    bound = _rebind(context, task_id=task_id, source_root=source_root)
    with store_refusals():
        stages = list_stages(bound.store.session, bound.task_id)
    if any(stage.name == IMPORT_ROW and stage.status is StageStatus.COMPLETED for stage in stages):
        return
    records.record_completed_stage(
        bound,
        stage_name=IMPORT_ROW,
        output_hashes=(source_sha256,),
        now=moment,
    )


def _sha256_file(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def _unique_target_name(source_root: Path, filename: str, sha256: str) -> str:
    candidate = source_root / filename
    if not candidate.exists():
        return filename
    if candidate.is_file() and _sha256_file(candidate) == sha256:
        return filename
    stem = PurePosixPath(filename).stem
    suffix = PurePosixPath(filename).suffix
    for index in range(2, 10_000):
        name = f"{stem} ({index}){suffix}"
        path = source_root / name
        if not path.exists():
            return name
        if path.is_file() and _sha256_file(path) == sha256:
            return name
    raise ApplicationRefusedError(
        ApplicationRefusal.IMPORT_TOO_LARGE,
        f"the workspace already holds too many files named like {filename!r}.",
    )


def _step_index(job: ImportJob, name: str) -> int:
    for index, step in enumerate(job.steps):
        if step.name == name:
            return index
    raise ValueError(f"the import job has no step named {name!r}")


def _with_step(
    job: ImportJob,
    name: str,
    *,
    state: StepState,
    moment: str,
    detail: str | None = None,
    error_code: str | None = None,
    diagnostic_id: str | None = None,
) -> ImportJob:
    index = _step_index(job, name)
    current = job.steps[index]
    updated = current.model_copy(
        update={
            "state": state,
            "detail": detail if detail is not None else current.detail,
            "error_code": error_code,
            "diagnostic_id": diagnostic_id,
            "started_at": current.started_at if current.started_at is not None else moment,
            "finished_at": moment if state in {"succeeded", "failed"} else None,
        }
    )
    steps = (*job.steps[:index], updated, *job.steps[index + 1 :])
    return job.model_copy(update={"steps": steps, "updated_at": moment})


def _fail(
    selected_root: Path,
    job: ImportJob,
    step: str,
    *,
    code: str,
    message: str,
    moment: str,
) -> ImportJob:
    diagnostic_id = f"diag-{uuid.uuid4().hex[:12]}"
    failed = _with_step(
        job,
        step,
        state="failed",
        moment=moment,
        detail=message,
        error_code=code,
        diagnostic_id=diagnostic_id,
    )
    failed = failed.model_copy(
        update={
            "state": "failed",
            "error_code": code,
            "error_message": message,
            "diagnostic_id": diagnostic_id,
        }
    )
    _save_job(selected_root, failed)
    return failed


def _grant_for(project_id: str, moment: datetime) -> Grant:
    return Grant(
        grant_id=f"grant-{project_id}",
        subject_ref=project_id,
        permission="store_read",
        purpose="read",
        scope=f"{project_id}/**",
        destination=None,
        granted_by="the owner",
        granted_at=moment,
        expires_at=None,
        state="active",
        withdrawn_at=None,
        withdrawn_by=None,
        withdrawal_reason=None,
    )


def load_import_file(path: Path) -> tuple[str, bytes]:
    """Read a file the CLI was asked to import, or refuse by name.

    :raises ApplicationRefusedError: the path is not a readable file.
    """
    if not path.is_file():
        raise ApplicationRefusedError(
            ApplicationRefusal.IMPORT_FILE_MISSING,
            f"the file {path} does not exist or is not a file.",
        )
    try:
        return path.name, path.read_bytes()
    except OSError as error:
        raise ApplicationRefusedError(
            ApplicationRefusal.IMPORT_FILE_MISSING,
            f"the file {path} could not be read: {error}",
        ) from error


def import_context(
    context: ApplicationContext,
    *,
    filename: str | None = None,
    content_sha256: str | None = None,
    workspace_id: str | None = None,
) -> ImportContext:
    """What the import screen shows before a file is chosen.

    The workspace path, the source root the file will land in, the target path
    and the project name are all read from the service's own context, so the
    screen shows where the bytes will actually go rather than a path the
    browser guessed. When the workspace is missing or not initialised the
    answer says so and names the remedy instead of refusing with no detail.

    **The workspace is the one the request names.** An explicit workspace id
    is resolved against this store before the preview answers, so a stale or
    foreign id is refused rather than silently answered as the default
    workspace. The job's workspace_id is that row's id, not an invented one.

    **The target name is the one the import will use.** A same-named file is
    never overwritten, so the preview asks the same uniqueness rule the copy
    step applies. When the caller sends the file's digest the preview can
    also tell a re-upload of the same bytes from a different file with the
    same name; without one it still names the next free file when a name is
    already taken. When the digest already names a succeeded import in this
    workspace the preview says so and names the existing project.
    """
    selected_root = context.workspace.selected_root
    ws_id = _requested_workspace_id(context, workspace_id)
    workspace_exists = selected_root.is_dir()
    roots = context.workspace.source_roots
    source_root = roots[0].path if roots else selected_root / "materials"
    configured = (
        bool(roots)
        or (selected_root / ".labcairn" / "workspace.json").is_file()
        or (selected_root.parent / ".labcairn" / "policy.json").is_file()
    )
    ready = workspace_exists and configured
    remedy: str | None = None
    if not workspace_exists:
        remedy = "workspace_missing"
    elif not configured:
        remedy = "workspace_not_initialised"
    clean = _clean_filename(filename) if filename else ""
    existing: ImportJob | None = None
    if content_sha256:
        digest = hashlib.sha256(f"{ws_id}\0{content_sha256}".encode()).hexdigest()[:16]
        candidate = _load_job(selected_root, f"imp-{digest}")
        if candidate is not None and candidate.state == "succeeded":
            existing = candidate
    if existing is not None:
        target_name = existing.target_name
    else:
        target_name = (
            _unique_target_name(source_root, clean, content_sha256 or "")
            if clean and clean not in {".", ".."}
            else clean
        )
    target_path = str(source_root / target_name) if target_name else str(source_root)
    project_name = (
        existing.project_name
        if existing is not None
        else PurePosixPath(clean).stem
        if clean
        else "New project"
    )
    return ImportContext(
        workspace_id=ws_id,
        workspace_path=str(selected_root),
        source_root=str(source_root),
        workspace_ready=ready,
        target_name=target_name,
        target_path=target_path,
        project_name=project_name,
        supported_extensions=SUPPORTED_EXTENSIONS,
        max_source_bytes=MAX_SOURCE_READ_BYTES,
        input_methods=IMPORT_INPUT_METHODS,
        cli_command="labcairn import <file>",
        remedy=remedy,
        diagnostic_id=None if ready else f"diag-{uuid.uuid4().hex[:12]}",
        duplicate=existing is not None,
        duplicate_project_name=existing.project_name if existing is not None else None,
    )


def run_import(
    context: ApplicationContext,
    *,
    filename: str,
    data: bytes,
    project_name: str | None = None,
    workspace_id: str | None = None,
    task_id: str | None = None,
    now: datetime | None = None,
) -> ImportJob:
    """Run the import chain for one file, resuming a previous attempt if any.

    **The same bytes in the same workspace are the same import.** The ids are
    derived from the workspace id and the content hash, and a job that already
    succeeded is returned as it stands. A job that failed resumes at the first
    step that did not succeed, so a retry after a transient failure does not
    make a second project or a second version.

    **An import owns its task unless the caller names one.** A new import
    creates a task of its own (or targets the `task_id` the caller named), so
    importing a file into a workspace whose selected task already holds
    material never appends the new source to that task or changes its derived
    title. A retry resumes the task recorded on the job rather than making a
    second one.

    :raises ApplicationRefusedError: the file is not one the import accepts,
        the workspace is missing, or a step refused.
    """
    moment = now if now is not None else datetime.now(UTC)
    stamp = moment.isoformat()
    clean = _clean_filename(filename)
    _validate_upload(clean, data)
    selected_root = context.workspace.selected_root
    if not selected_root.is_dir():
        raise ApplicationRefusedError(
            ApplicationRefusal.IMPORT_WORKSPACE_MISSING,
            f"the workspace at {selected_root} does not exist. Initialise a workspace "
            "with `labcairn init` or point the service at one that exists.",
        )
    sha256 = hashlib.sha256(data).hexdigest()
    ws_id = _requested_workspace_id(context, workspace_id)
    digest = hashlib.sha256(f"{ws_id}\0{sha256}".encode()).hexdigest()[:16]
    import_id = f"imp-{digest}"
    project_id = f"proj-{digest}"
    version_id = f"ver-{digest}"

    with _lock_for(import_id):
        existing = _load_job(selected_root, import_id)
        if existing is not None and existing.state == "succeeded":
            if existing.task_id is not None:
                _bind_workspace_task(
                    context, existing.workspace_id, existing.task_id, moment=moment
                )
                _ensure_import_stage(
                    context,
                    task_id=existing.task_id,
                    source_root=Path(existing.source_root),
                    source_sha256=existing.source_sha256,
                    moment=moment,
                )
            return existing.model_copy(update={"duplicate": True})

        source_root = _source_root_for(context)
        if existing is not None and Path(existing.source_root).is_dir():
            source_root = Path(existing.source_root)
        target_name = (
            existing.target_name
            if existing is not None and existing.target_name
            else _unique_target_name(source_root, clean, sha256)
        )
        target_path = source_root / target_name
        name = (
            project_name or (existing.project_name if existing else "") or PurePosixPath(clean).stem
        )
        name = name.strip()[:200] or PurePosixPath(clean).stem[:200] or "New project"

        if existing is None:
            job = ImportJob(
                import_id=import_id,
                project_id=project_id,
                version_id=version_id,
                filename=clean,
                project_name=name,
                workspace_id=ws_id,
                workspace_path=str(selected_root),
                source_root=str(source_root),
                target_name=target_name,
                target_path=str(target_path),
                source_sha256=sha256,
                state="running",
                steps=tuple(ImportStep(name=step) for step in IMPORT_STEPS),
                created_at=stamp,
                updated_at=stamp,
            )
        else:
            job = existing.model_copy(
                update={
                    "state": "running",
                    "error_code": None,
                    "error_message": None,
                    "diagnostic_id": None,
                    "updated_at": stamp,
                }
            )
        _save_job(selected_root, job)

        if job.task_id is not None:
            context = _rebind(context, task_id=job.task_id, source_root=source_root)

        for step_name in IMPORT_STEPS:
            step = job.steps[_step_index(job, step_name)]
            if step.state == "succeeded":
                continue
            job = _with_step(job, step_name, state="running", moment=stamp)
            _save_job(selected_root, job)
            try:
                job, context = _run_step(
                    context,
                    job,
                    step_name,
                    data=data,
                    source_root=source_root,
                    target_path=target_path,
                    requested_task_id=task_id,
                    moment=moment,
                    stamp=stamp,
                )
            except ApplicationRefusedError as error:
                return _fail(
                    selected_root,
                    _with_saved_task(selected_root, job),
                    step_name,
                    code=error.reason.value,
                    message=error.detail,
                    moment=stamp,
                )
            except Exception as error:
                return _fail(
                    selected_root,
                    _with_saved_task(selected_root, job),
                    step_name,
                    code="internal_error",
                    message=f"{type(error).__name__}: {error}",
                    moment=stamp,
                )
            _save_job(selected_root, job)

        finished = job.model_copy(update={"state": "succeeded", "updated_at": stamp})
        _save_job(selected_root, finished)
        if finished.task_id is not None:
            _bind_workspace_task(context, finished.workspace_id, finished.task_id, moment=moment)
            _ensure_import_stage(
                context,
                task_id=finished.task_id,
                source_root=Path(finished.source_root),
                source_sha256=finished.source_sha256,
                moment=moment,
            )
        return finished


def _with_saved_task(selected_root: Path, job: ImportJob) -> ImportJob:
    """The job carrying a task id checkpointed by the step that failed."""
    if job.task_id is not None:
        return job
    saved = _load_job(selected_root, job.import_id)
    if saved is None or saved.task_id is None:
        return job
    return job.model_copy(update={"task_id": saved.task_id})


def _run_step(
    context: ApplicationContext,
    job: ImportJob,
    step_name: str,
    *,
    data: bytes,
    source_root: Path,
    target_path: Path,
    requested_task_id: str | None,
    moment: datetime,
    stamp: str,
) -> tuple[ImportJob, ApplicationContext]:
    selected_root = context.workspace.selected_root
    if step_name == "copy":
        if target_path.is_file() and _sha256_file(target_path) == job.source_sha256:
            detail = "already copied"
        else:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = target_path.with_name(target_path.name + ".importing")
            temporary.write_bytes(data)
            temporary.replace(target_path)
            detail = f"copied {len(data)} bytes"
        return _with_step(job, step_name, state="succeeded", moment=stamp, detail=detail), context

    if step_name == "task":
        session = context.store.session
        if job.task_id is not None:
            task_id = job.task_id
            detail = "existing task"
        elif requested_task_id is not None:
            task_id = requested_task_id
            detail = "existing task"
        else:
            created = create_task(
                store=context.store,
                policy=context.policy,
                workspace_root=selected_root,
                title=job.project_name[:300],
                goal=TaskGoal(
                    objective=f"Review the manuscript {job.filename}.",
                    success_criterion="The manuscript is imported and its review round is listed.",
                ),
                source_dirs=(source_root,),
                now=moment,
            )
            task_id = str(created.task.task_id)
            detail = "created task"
        existing_task = session.scalar(select(TaskRow.task_id).where(TaskRow.task_id == task_id))
        if existing_task is None:
            raise ApplicationRefusedError(
                ApplicationRefusal.TASK_NOT_FOUND,
                f"the store holds no task with the id {task_id!r}.",
            )
        context = _rebind(context, task_id=task_id, source_root=source_root)
        _save_job(selected_root, job.model_copy(update={"task_id": task_id}))
        _bind_workspace_task(context, job.workspace_id, task_id, moment=moment)
        return (
            _with_step(
                job,
                step_name,
                state="succeeded",
                moment=stamp,
                detail=detail,
            ).model_copy(update={"task_id": task_id}),
            context,
        )

    if step_name == "project":
        session = context.store.session
        register_access_grant(context, _grant_for(job.project_id, moment))
        if load_paper_project(session, job.project_id) is None:
            record_project(
                context,
                ProjectRequest(
                    project_id=job.project_id,
                    workspace_id=job.workspace_id,
                    subject_pseudonym=job.project_name[:200],
                    consent_ref=f"grant-{job.project_id}",
                ),
                now=moment,
            )
            detail = "created project"
        else:
            detail = "existing project"
        return _with_step(job, step_name, state="succeeded", moment=stamp, detail=detail), context

    if step_name == "ingest":
        ingested = ingest_material(context, now=moment)
        relative = target_path.relative_to(selected_root).as_posix()
        found = next(
            (item for item in ingested.files if item.source.relative_path == relative),
            None,
        )
        if found is None:
            failure = next(
                (item for item in ingested.failures if item.relative_path == relative),
                None,
            )
            reason = failure.reason if failure is not None else "the ledger did not report the file"
            raise ApplicationRefusedError(
                ApplicationRefusal.IMPORT_INGEST_FAILED,
                f"the file {relative!r} could not be ingested: {reason}",
            )
        source = found.source
        if source.readability is SourceReadability.UNPARSEABLE:
            reason = source.readability_disclosure or source.readability.value
            raise ApplicationRefusedError(
                ApplicationRefusal.IMPORT_INGEST_FAILED,
                f"the file {relative!r} could not be read as a manuscript: {reason}",
            )
        detail = f"ingested {source.source_id} ({source.kind.value})"
        return (
            _with_step(job, step_name, state="succeeded", moment=stamp, detail=detail).model_copy(
                update={
                    "source_id": source.source_id,
                    "source_kind": source.kind.value,
                    "source_readability": source.readability.value,
                }
            ),
            context,
        )

    if step_name == "version":
        session = context.store.session
        if session.get(PaperVersionRow, job.version_id) is None:
            if job.source_id is None:
                raise ApplicationRefusedError(
                    ApplicationRefusal.IMPORT_INGEST_FAILED,
                    "the version step has no ingested source to name.",
                )
            record_version(
                context,
                VersionRequest(
                    version_id=job.version_id,
                    project_id=job.project_id,
                    source_id=job.source_id,
                    version_label_raw=job.filename[:2000],
                ),
                now=moment,
            )
            detail = "created version"
        else:
            detail = "existing version"
        return _with_step(job, step_name, state="succeeded", moment=stamp, detail=detail), context

    if step_name == "extract":
        events = record_feedback(
            context,
            project_id=job.project_id,
            version_id=job.version_id,
            now=moment,
        )
        notice: str | None = None
        if job.source_readability is not None and job.source_readability != "readable":
            notice = "source_unreadable"
        elif job.source_kind is not None and job.source_kind != "docx":
            notice = "non_docx_no_comments"
        elif not events:
            notice = "no_comments"
        detail = f"extracted {len(events)} comments"
        return (
            _with_step(job, step_name, state="succeeded", moment=stamp, detail=detail).model_copy(
                update={"comment_count": len(events), "notice": notice}
            ),
            context,
        )

    if step_name == "locate":
        opinions = read_review_opinions(
            context,
            project_id=job.project_id,
            version_id=job.version_id,
        )
        located = sum(1 for item in opinions.opinions if item.location_state == "located")
        uncertain = len(opinions.opinions) - located
        detail = f"located {located} of {len(opinions.opinions)} opinions"
        return (
            _with_step(job, step_name, state="succeeded", moment=stamp, detail=detail).model_copy(
                update={
                    "opinion_count": len(opinions.opinions),
                    "located_count": located,
                    "uncertain_count": uncertain,
                }
            ),
            context,
        )

    if step_name == "round":
        rounds = list_review_rounds(context)
        match = next(
            (
                item
                for item in rounds
                if item.project_id == job.project_id and item.version_id == job.version_id
            ),
            None,
        )
        if match is None:
            raise ApplicationRefusedError(
                ApplicationRefusal.IMPORT_ROUND_MISSING,
                f"the review round for project {job.project_id!r} and version "
                f"{job.version_id!r} is not listed after the version was recorded.",
            )
        detail = f"round recorded at {match.created_at}"
        return (
            _with_step(job, step_name, state="succeeded", moment=stamp, detail=detail).model_copy(
                update={"round_created_at": match.created_at}
            ),
            context,
        )

    raise ValueError(f"unknown import step {step_name!r}")


def read_import(
    context: ApplicationContext,
    import_id: str,
    *,
    workspace_id: str | None = None,
) -> ImportJob:
    """One import job, by id, optionally narrowed to one workspace.

    :raises ApplicationRefusedError: the id is not an import id, the named
        workspace is not this store's, or the workspace holds no job with it.
    """
    if not _IMPORT_ID.match(import_id):
        raise ApplicationRefusedError(
            ApplicationRefusal.IMPORT_NOT_FOUND,
            f"{import_id!r} is not an import id.",
        )
    if workspace_id is not None:
        require_workspace(context, workspace_id)
    job = _load_job(context.workspace.selected_root, import_id)
    if job is None or (workspace_id is not None and job.workspace_id != workspace_id):
        raise ApplicationRefusedError(
            ApplicationRefusal.IMPORT_NOT_FOUND,
            f"the workspace holds no import with the id {import_id!r}.",
        )
    return job


def list_imports(context: ApplicationContext, *, workspace_id: str | None = None) -> ImportList:
    """Every import job this workspace holds, newest first.

    When a workspace id is named the row is resolved against this store and
    the listing is narrowed to jobs that workspace owns; an id no row carries
    is refused rather than answered with an empty list.
    """
    if workspace_id is not None:
        require_workspace(context, workspace_id)
    directory = _imports_dir(context.workspace.selected_root)
    if not directory.is_dir():
        return ImportList(imports=())
    jobs: list[ImportJob] = []
    for path in sorted(directory.glob("*.json")):
        try:
            job = ImportJob.model_validate_json(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if workspace_id is not None and job.workspace_id != workspace_id:
            continue
        jobs.append(job)
    jobs.sort(key=lambda item: (item.updated_at, item.import_id), reverse=True)
    return ImportList(imports=tuple(jobs))


__all__ = [
    "IMPORT_INPUT_METHODS",
    "IMPORT_STEPS",
    "SUPPORTED_EXTENSIONS",
    "ImportContext",
    "ImportJob",
    "ImportList",
    "ImportStep",
    "import_context",
    "list_imports",
    "load_import_file",
    "read_import",
    "run_import",
]
