"""Ingest one operator's curation batch into an organization's hosted store.

**The gap this closes.** The curation runbook's station 1 says a batch is one
mentor's hand over a named set of projects and versions, and that the copies
are registered before they are read. The product could ingest material into a
*local* workspace (``labcairn sources ingest``) and wrap the chain's writers
from Python, but a hosted organization had no path at all: its store is a
different file, its workspace has no source root, and nothing called
:func:`~labcairn.papers.revisions.record_revision_events` or
:func:`~labcairn.papers.edits.record_edits_from_revisions` for it. This module
is that path.

**The material enters through the product's import path.** The batch manifest
names files beneath an operator-owned material root outside the repository.
Each is copied into the organization workspace's ``materials/`` directory, and
:func:`~labcairn.application.material_ingestion.ingest_material` reads them
through the boundary, writes the ledger rows and binds them to the
organization's current task. Nothing here writes a ledger row by hand.

**The roster is checked before anything is written.** A name the file records
that the roster does not name refuses the whole batch before the first project,
version, edge or revision row is written — the runbook's rule that the chain
guesses nothing. The pre-flight reads the copied files with the product's own
document reader; the edits writer repeats the check as its own guard.

**The batch is idempotent.** A second run with the same manifest finds the
project, version and edge rows it wrote and records the same chain rows the
first run recorded. A material whose bytes changed under its path is refused:
a version names the bytes it was recorded with, and a copy that moved is not
the copy the consent named.

**Synthetic fixtures only in tests.** The command is the operator's; the
witnesses below it build generated Word files, and no real material is
ingested by this repository's suite.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select

from labcairn.application.context import ApplicationContext
from labcairn.application.material_ingestion import ingest_material
from labcairn.application.papers import (
    EdgeRequest,
    ProjectRequest,
    VersionRequest,
    record_edge,
    record_project,
    record_version,
)
from labcairn.application.sources import list_sources
from labcairn.db.models import TaskRow
from labcairn.db.repository import StoredApprovalLedger
from labcairn.hosted.errors import BatchIngestionRefusedError
from labcairn.hosted.policy import hosted_policy
from labcairn.hosted.stores import HostedStores
from labcairn.material.ooxml import read_document
from labcairn.papers.chain import edge_row, project_row, version_row
from labcairn.papers.edits import ActorClaim, record_edits_from_revisions
from labcairn.papers.revisions import list_revision_events, record_revision_events
from labcairn.papers.versions import StageCandidate, VersionStatus
from labcairn.workspace.roots import Workspace

#: The directory inside an organization workspace the batch copies into. It
#: is the workspace's only source root, and it exists only for the operator.
MATERIAL_DIRECTORY = "materials"


class _Actor(BaseModel):
    """One roster entry: what the operator says a file's name is."""

    model_config = ConfigDict(extra="forbid")

    actor_kind: str = Field(min_length=1)
    actor_id: str = Field(min_length=1)


class _ManifestProject(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str = Field(min_length=1)
    workspace_id: str = Field(min_length=1)
    subject_pseudonym: str = Field(min_length=1)
    consent_ref: str | None = None


class _ManifestVersion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version_id: str = Field(min_length=1)
    project_id: str = Field(min_length=1)
    #: The copy's path relative to the manifest's ``material_root``.
    file: str = Field(min_length=1)
    version_label_raw: str = Field(min_length=1)
    stage_candidate: StageCandidate = StageCandidate.UNKNOWN
    status: VersionStatus = VersionStatus.UNRESOLVED


class _ManifestEdge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    edge_id: str = Field(min_length=1)
    project_id: str = Field(min_length=1)
    parent_version_id: str = Field(min_length=1)
    child_version_id: str = Field(min_length=1)
    #: ``evidence``, ``human`` or ``model`` -- the contract's vocabulary.
    source: str = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)
    #: The person who decided a ``human`` edge, and when. The contract
    #: refuses the half-set case and refuses an acceptor on any other source,
    #: so the batch passes exactly what the operator recorded.
    accepted_by: str | None = None
    accepted_at: datetime | None = None
    #: By revision-event id, which comment each change answers. The file does
    #: not say, so the operator's edge record carries what they know.
    answers: dict[str, str] = Field(default_factory=dict)


class _Manifest(BaseModel):
    """The batch manifest, as the operator writes it outside the repository."""

    model_config = ConfigDict(extra="forbid")

    batch_id: str = Field(min_length=1)
    #: The operator's material root. An absolute path outside the repository.
    material_root: str = Field(min_length=1)
    projects: list[_ManifestProject] = Field(min_length=1)
    versions: list[_ManifestVersion] = Field(min_length=1)
    edges: list[_ManifestEdge] = Field(default_factory=list)
    roster: dict[str, _Actor] = Field(min_length=1)


@dataclass(frozen=True, slots=True)
class BatchIngested:
    """What one ingestion found and wrote.

    Counts are the chain's own totals after the run, not deltas: the writers
    are idempotent, so a second run reports the same totals and writes
    nothing.
    """

    batch_id: str
    organization_id: str
    projects_recorded: int
    projects_present: int
    versions_recorded: int
    versions_present: int
    edges_recorded: int
    edges_present: int
    revision_event_count: int
    edit_action_count: int
    source_ids: tuple[str, ...]


def ingest_curation_batch(
    *,
    hosted_root: str | Path,
    organization_id: str,
    manifest_path: str | Path,
    now: datetime | None = None,
) -> BatchIngested:
    """Ingest one batch into one organization's store.

    :raises BatchIngestionRefusedError: the manifest, the material, the
        roster or the organization's provisioning makes the batch unsafe.
    :raises ApplicationRefusedError: the layer refused one of its writers.
    """
    moment = now if now is not None else datetime.now(UTC)
    manifest = _the_manifest(manifest_path)
    material_root = Path(manifest.material_root).expanduser()
    if not material_root.is_dir():
        raise BatchIngestionRefusedError(
            "batch_material_root_missing",
            f"the batch's material root {material_root} is not a directory the operator can name.",
        )
    material_root = material_root.resolve()

    stores = HostedStores(hosted_root)
    store_path = stores.store_path(organization_id)
    if not store_path.is_file():
        raise BatchIngestionRefusedError(
            "organization_not_provisioned",
            f"the hosted root holds no store for the organization "
            f"{organization_id!r}. A batch enters an organization's store, and "
            "a store that does not exist yet is provisioned before the batch, "
            "not by it.",
        )
    store = stores.store(organization_id)
    try:
        if store.session.scalar(select(TaskRow.task_id).limit(1)) is None:
            raise BatchIngestionRefusedError(
                "organization_has_no_task",
                f"the organization {organization_id!r} holds no task. Material is "
                "bound to a task, so the store that adopts the batch must hold one "
                "before the batch runs.",
            )
        root = stores.workspace_root(organization_id)
        material_dir = root / MATERIAL_DIRECTORY
        copied = _copy_material(material_root, material_dir, manifest)
        _require_roster_covers(copied, manifest.roster)
        task_id = stores.current_task(organization_id, store)
        workspace = Workspace.bind(root, task_id=task_id, source_dirs=(material_dir,))
        context = ApplicationContext(
            workspace=workspace,
            store=store,
            # **The organization's own policy, the one the service reads.**
            # The batch asks the same permission questions every other
            # material read asks, so an organization whose policy permits no
            # ``source.read`` refuses the marked-up copies here exactly as it
            # refuses them on any other surface.
            policy=hosted_policy(root),
            ledger=StoredApprovalLedger(store.session),
        )
        ingest_material(context)
        return _write_batch(context, manifest, copied, moment, organization_id)
    finally:
        store.session.close()
        stores.close()


def _the_manifest(manifest_path: str | Path) -> _Manifest:
    path = Path(manifest_path).expanduser()
    try:
        payload = path.read_text(encoding="utf-8")
    except OSError as error:
        raise BatchIngestionRefusedError(
            "batch_manifest_unreadable",
            f"the batch manifest {path} could not be read: {error}.",
        ) from error
    try:
        return _Manifest.model_validate(json.loads(payload))
    except json.JSONDecodeError as error:
        raise BatchIngestionRefusedError(
            "batch_manifest_invalid",
            f"the batch manifest {path} is not JSON: {error}.",
        ) from error
    except ValidationError as error:
        raise BatchIngestionRefusedError(
            "batch_manifest_invalid",
            f"the batch manifest {path} does not have the batch's shape: {error}.",
        ) from error


def _copy_material(
    material_root: Path, material_dir: Path, manifest: _Manifest
) -> Mapping[str, Path]:
    """Copy every named copy into the workspace, and say where each landed.

    A destination that already holds different bytes is refused: the version
    rows pin the bytes they were recorded with, and silently replacing a copy
    would make the ledger and the file disagree under one path.
    """
    material_dir.mkdir(parents=True, exist_ok=True)
    copied: dict[str, Path] = {}
    for version in manifest.versions:
        relative = PurePosixPath(version.file)
        if relative.is_absolute() or ".." in relative.parts or not relative.parts:
            raise BatchIngestionRefusedError(
                "batch_material_outside_root",
                f"the version {version.version_id!r} names the copy {version.file!r}, "
                "and a copy the material root does not contain is not one the batch "
                "may read.",
            )
        source = (material_root / Path(*relative.parts)).resolve()
        if not source.is_relative_to(material_root):
            raise BatchIngestionRefusedError(
                "batch_material_outside_root",
                f"the version {version.version_id!r} names the copy {version.file!r}, "
                "which resolves outside the material root.",
            )
        if not source.is_file():
            raise BatchIngestionRefusedError(
                "batch_material_missing",
                f"the version {version.version_id!r} names the copy {version.file!r}, "
                "and the material root holds no such file.",
            )
        destination = material_dir / Path(*relative.parts)
        if destination.exists():
            if destination.read_bytes() != source.read_bytes():
                raise BatchIngestionRefusedError(
                    "batch_material_changed",
                    f"the workspace already holds a copy at {relative.as_posix()!r} "
                    "with different bytes. A version names the bytes it was recorded "
                    "with, and a batch does not replace a copy under the same name.",
                )
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        copied[relative.as_posix()] = destination
    return copied


def _require_roster_covers(copied: Mapping[str, Path], roster: Mapping[str, _Actor]) -> None:
    """The roster names every author, before the first row is written.

    The edits writer repeats this check as its own guard; doing it here too is
    what makes the refusal leave **nothing** behind. A batch that wrote three
    of its five versions and then refused over a name would be a half import,
    and the runbook's rule is that the whole operation stops before anything
    is written.
    """
    for relative, path in copied.items():
        document = read_document(path.read_bytes())
        for revision in document.revisions:
            author = revision.author
            if author is None:
                raise BatchIngestionRefusedError(
                    "batch_roster_missing_author",
                    f"the copy {relative!r} records a tracked change with no author. "
                    "A roster cannot name an author the file does not give, so the "
                    "batch stops before anything is written.",
                )
            if author not in roster:
                raise BatchIngestionRefusedError(
                    "batch_roster_missing_actor",
                    f"the roster names no actor for {author!r}, recorded in "
                    f"{relative!r}. The chain does not guess who made a change: a "
                    "default is how a model's change becomes the advisor's, so the "
                    "batch stops before anything is written.",
                )


def _write_batch(
    context: ApplicationContext,
    manifest: _Manifest,
    copied: Mapping[str, Path],
    moment: datetime,
    organization_id: str,
) -> BatchIngested:
    session = context.store.session
    projects_recorded = 0
    projects_present = 0
    for project in manifest.projects:
        if project_row(session, project.project_id) is not None:
            projects_present += 1
            continue
        record_project(
            context,
            ProjectRequest(
                project_id=project.project_id,
                workspace_id=project.workspace_id,
                subject_pseudonym=project.subject_pseudonym,
                consent_ref=project.consent_ref,
            ),
            now=moment,
        )
        projects_recorded += 1

    source_ids = _source_ids_for(context, copied)
    versions_recorded = 0
    versions_present = 0
    for version in manifest.versions:
        if version_row(session, version.version_id) is not None:
            versions_present += 1
            continue
        source_id = source_ids.get(PurePosixPath(version.file).as_posix())
        if source_id is None:
            raise BatchIngestionRefusedError(
                "batch_material_not_ingested",
                f"the copy {version.file!r} did not reach the ledger, so the "
                f"version {version.version_id!r} has nothing to name.",
            )
        record_version(
            context,
            VersionRequest(
                version_id=version.version_id,
                project_id=version.project_id,
                source_id=source_id,
                version_label_raw=version.version_label_raw,
                stage_candidate=version.stage_candidate,
                status=version.status,
            ),
            now=moment,
        )
        versions_recorded += 1

    edges_recorded = 0
    edges_present = 0
    for edge in manifest.edges:
        if edge_row(session, edge.edge_id) is not None:
            edges_present += 1
            continue
        record_edge(
            context,
            EdgeRequest(
                edge_id=edge.edge_id,
                project_id=edge.project_id,
                parent_version_id=edge.parent_version_id,
                child_version_id=edge.child_version_id,
                source=edge.source,  # type: ignore[arg-type]
                confidence=edge.confidence,
                accepted_by=edge.accepted_by,
                accepted_at=edge.accepted_at,
            ),
            now=moment,
        )
        edges_recorded += 1

    actors = {
        name: ActorClaim(actor_kind=actor.actor_kind, actor_id=actor.actor_id)
        for name, actor in manifest.roster.items()
    }
    child_edges = {item.child_version_id: item for item in manifest.edges}
    edit_action_count = 0
    for version in manifest.versions:
        child_edge = child_edges.get(version.version_id)
        if child_edge is None:
            record_revision_events(
                context,
                project_id=version.project_id,
                version_id=version.version_id,
                now=moment,
            )
            continue
        actions = record_edits_from_revisions(
            context,
            project_id=child_edge.project_id,
            version_id=child_edge.child_version_id,
            version_edge_id=child_edge.edge_id,
            actors=actors,
            answers=child_edge.answers or None,
            now=moment,
        )
        edit_action_count += len(actions)

    revision_event_count = len(
        list_revision_events(
            context,
            version_ids=tuple(version.version_id for version in manifest.versions),
        )
    )
    return BatchIngested(
        batch_id=manifest.batch_id,
        organization_id=organization_id,
        projects_recorded=projects_recorded,
        projects_present=projects_present,
        versions_recorded=versions_recorded,
        versions_present=versions_present,
        edges_recorded=edges_recorded,
        edges_present=edges_present,
        revision_event_count=revision_event_count,
        edit_action_count=edit_action_count,
        source_ids=tuple(source_ids[key] for key in sorted(source_ids)),
    )


def _source_ids_for(context: ApplicationContext, copied: Mapping[str, Path]) -> dict[str, str]:
    """The ledger's ids, keyed by the material's workspace-relative path."""
    wanted = {f"{MATERIAL_DIRECTORY}/{relative}" for relative in copied}
    found: dict[str, str] = {}
    for view in list_sources(context):
        relative = str(view.source.relative_path).replace("\\", "/")
        if relative in wanted:
            found[relative.removeprefix(f"{MATERIAL_DIRECTORY}/")] = str(view.source.source_id)
    return found
