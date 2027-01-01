"""Paper projects and their review rounds.

**What this module is.** The paper-project listing the home and the import
screen read, and the review-round addresses one round is named by. The
multi-source learning line that used to index revision trajectories here was
removed on 2026-12-26; the listing and the round reads are shared with the
home workbench and the review desk and stayed.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import datetime
from typing import Final

from sqlalchemy import select

from labcairn.application import consent
from labcairn.application.context import ApplicationContext
from labcairn.application.models import Result
from labcairn.application.project_tasks import context_for_task, project_task_id, project_task_ids
from labcairn.application.refusal import (
    ApplicationRefusal,
    ApplicationRefusedError,
)
from labcairn.application.skill_library import read_round_skill_ids
from labcairn.db.models import (
    PaperProjectRow,
    PaperVersionRow,
    VersionEdgeRow,
)
from labcairn.papers.chain import (
    material_relative_path,
    project_version_rows,
)
from labcairn.papers.versions import EdgeSource
from labcairn.security.capabilities import CapabilityId

#: The default result size, for the same reason the guidance retrieval pins
#: one: a query nobody narrowed cannot stream the whole index into a card.
DEFAULT_LIMIT: Final[int] = 20

#: The two kinds of entry the index holds. **The vocabulary is closed** —
#: the schema's CHECK repeats it — because an entry that is neither a
#: comment nor an edit is a row nobody can render.
COMMENT_KIND: Final[str] = "comment"
EDIT_KIND: Final[str] = "edit"

#: The id prefix. Derived ids carry it, the way the chain's own ids do.
_ID_PREFIX: Final[str] = "trj-"

#: The longest display name the retrieval hands back. The memory stores a
#: rule's *statement* and no separate name; the display name is cut from the
#: statement's first line rather than invented.
_NAME_CEILING: Final[int] = 80


# -- the results ------------------------------------------------------------ #


class PaperProjectListed(Result):
    """One paper project, as a caller that would index its trajectory sees it.

    The subject's pseudonym is the row's own — never a name (the same rule
    :class:`~labcairn.db.models.PaperProjectRow` states). ``consent_ref``
    names the grant that governs the material; it grants nothing by being
    present, and the ingest still asks the policy per version.
    """

    project_id: str
    workspace_id: str
    subject_pseudonym: str
    consent_ref: str | None
    created_at: datetime


class ReviewRoundListed(Result):
    """One revision round, named by its ids and nothing else.

    **A round is an address, not a content.** The pair ``project_id`` and
    ``version_id`` says which paper and which revision of it a surface is
    working on; the words of the paper, the advisor's comments and the
    tracked changes live behind the versions' material and are reached
    through the service's own review routes, which apply the policy. A
    listing that carried a paragraph would be a listing that leaked the
    material it was supposed to name.

    ``created_at`` is when the version was recorded, so a reader can tell
    which of several rounds is the recent one without asking.

    ``skill_id`` is the Skills library's selection for this round, or
    ``None``. **It is an address and not the skill**: what the skill says is
    reached through the library's own read, which asks the organization
    asking, so a round's listing names a selection without carrying another
    organization's style.

    ``task_id`` is the task the project's round belongs to, when the store
    records one. **It scopes a round to the task whose work it is**: the
    workbench reads it so an entered round from one task can never drive
    another task's rail, and an unbound legacy project answers ``None``.
    """

    project_id: str
    version_id: str
    created_at: str
    skill_id: str | None
    task_id: str | None = None


class ReviewRoundHandover(Result):
    """One seam refusal handed to a person, as a closed round carries it.

    The dossier manifest is the record; this is the read a fresh mount uses
    so a round whose approved edits were all handed over still says why no
    edit was written.
    """

    feedback_id: str
    reason: str
    detail: str
    handover: str


class ReviewRoundCurrent(Result):
    """The newest round the workspace holds, with its material address.

    **The listing stays addresses, and the apply needs one.** ``GET
    /review/rounds`` names a round and deliberately no file; the apply body
    needs the root and the key the round's material was ingested under, and
    a surface cannot derive them. This read carries that address for the one
    round the workbench draws, and the round's own applied state beside it,
    so a rail can say whether *this* round has been applied without reading
    a plan that accumulates every earlier round's steps.

    **The address is the permitted version's.** The round is the first row
    of :func:`list_review_rounds`, which asks the permission on each
    version's own material; a round the policy denies is not named here
    either. ``source_root_id`` and ``source_key`` are the two spellings
    :func:`~labcairn.application.model_suggestions.suggestion_material_address`
    returns — the same resource the approval ask and the apply body must
    name.

    **``applied`` is the round's own fact, not the plan's.** An apply closes
    the round by writing a human version edge from the input version to the
    output version, so the edge is the round-scoped answer: no earlier
    round's apply can make this field true, and no later read of the plan
    can make it false. The output version is not a round the listing names,
    so the input version stays the newest row and the parent edge is the
    fact to read.
    """

    project_id: str
    version_id: str
    source_root_id: str
    source_key: str
    applied: bool
    #: The Skills library's selection for this round, as in
    #: :class:`ReviewRoundListed`.
    skill_id: str | None
    #: The version the round's apply published, when it has been applied.
    applied_output_version_id: str | None = None
    #: The dossier manifest the round's apply wrote, when it can be read.
    applied_dossier_artifact_id: str | None = None
    #: How many suggestions the apply wrote, when the dossier can be read.
    applied_count: int | None = None
    #: The seam refusals the apply recorded, when the dossier can be read.
    #: A round whose approved edits were all handed to a person carries them
    #: here, so a fresh mount can say why nothing was written.
    applied_handovers: tuple[ReviewRoundHandover, ...] = ()
    #: The task this round belongs to, when the store records one.
    task_id: str | None = None


def list_paper_projects(
    context: ApplicationContext,
    *,
    workspace_id: str | None = None,
) -> tuple[PaperProjectListed, ...]:
    """The paper projects the store holds, oldest first.

    **``workspace_id`` narrows the listing to one workspace's projects.**
    The filter is a column on the project's own row; the workspace itself is
    resolved from the store by the caller, never from a path. ``None`` keeps
    the store-wide listing every earlier caller reads.

    **A listing of what ingesting can be asked about.** The CLI's
    ``sources ingest`` reads a whole workspace's material and then offers
    to index each paper project's revision trajectory; this is the read
    that says which projects those are. The rows name no resource of their
    own — the material is named per version, and the ingest asks the
    permission there — so this listing is not a capability question.

    :raises ApplicationRefusedError: the task's own store session is not
        usable.
    """
    query = select(PaperProjectRow)
    if workspace_id is not None:
        query = query.where(PaperProjectRow.workspace_id == workspace_id)
    rows: Sequence[PaperProjectRow] = context.store.session.scalars(
        query.order_by(PaperProjectRow.created_at, PaperProjectRow.project_id)
    ).all()
    return tuple(
        PaperProjectListed(
            project_id=row.project_id,
            workspace_id=row.workspace_id,
            subject_pseudonym=row.subject_pseudonym,
            consent_ref=row.consent_ref,
            created_at=row.created_at,
        )
        for row in rows
    )


def list_review_rounds(context: ApplicationContext) -> tuple[ReviewRoundListed, ...]:
    """The revision rounds this workspace holds, **newest first**.

    **A round is an address, and this listing is addresses.** The service
    could not tell the workbench which round it was working on: the projects
    were in the store and nothing exposed them, so a surface that wanted a
    round had to name one it had been told about by something other than the
    service — which is how a surface ends up addressing a sample round
    forever. This is that read.

    **The material is not named, and the permission is asked anyway.** A
    round's ids say which paper and which revision of it; the words behind
    them are reached through the review routes, which apply the policy. The
    permission is still asked per version, on the version's own material,
    because a version the policy denies is dropped from the listing rather
    than named in it — the same rule the ingest follows, and the same rule
    ADR-0003 C5 asks a bulk listing to keep.

    **Newest first, because the recent one is the one a person is
    working on.** The order is the version's own recording time, and the
    project and version ids break a tie, so the same workspace answers the
    same way twice.

    :raises ApplicationRefusedError: the task's own store session is not
        usable.
    """
    projects = list_paper_projects(context)
    task_ids = project_task_ids(context, (project.project_id for project in projects))
    dated: list[tuple[datetime, str, str]] = []
    for project in projects:
        for version in _permitted_versions(context, project.project_id):
            dated.append((version.created_at, project.project_id, version.version_id))
    dated.sort(reverse=True)
    selections = read_round_skill_ids(context)
    return tuple(
        ReviewRoundListed(
            project_id=project_id,
            version_id=version_id,
            created_at=created_at.isoformat(),
            skill_id=selections.get((project_id, version_id)),
            task_id=task_ids.get(project_id),
        )
        for created_at, project_id, version_id in dated
    )


def current_review_round(context: ApplicationContext) -> ReviewRoundCurrent:
    """The newest permitted round, with the material address the apply needs.

    **The round is the listing's first row**, so this read and the listing
    cannot name two different rounds: the same permission is asked, on the
    same material, in the same order. The address is resolved through
    :func:`~labcairn.application.model_suggestions.suggestion_material_address`,
    which is the spelling the approval ask and the apply body share — a
    second derivation here would be a second address to keep in step.

    **``applied`` reads the round's own edge.** The apply writes a version
    edge from the input version to the output version, so the row is the
    round-scoped answer to "was *this* round applied?"; the plan's ``apply``
    and ``export`` steps accumulate across rounds and cannot answer it.

    :raises ApplicationRefusedError: the workspace holds no round, or the
        newest round's material cannot be named.
    """
    rounds = list_review_rounds(context)
    if not rounds:
        raise ApplicationRefusedError(
            ApplicationRefusal.SOURCE_NOT_FOUND,
            "this workspace holds no revision round to address.",
        )
    newest = rounds[0]
    return review_round_address(context, project_id=newest.project_id, version_id=newest.version_id)


def review_round_address(
    context: ApplicationContext, *, project_id: str, version_id: str
) -> ReviewRoundCurrent:
    """One **named** round's material address, whether or not it is the newest.

    **The listing can only draw the newest round; a project chooser needs an
    older one.** ``GET /review/round`` resolved the first row of
    :func:`list_review_rounds`, so a surface that wanted to enter a project
    whose recent version was not the workspace's most recent one had no way
    to ask for it: the opinions and manuscript reads already take a
    ``(project_id, version_id)`` pair, and only the frame's entry into an
    older pair was missing. This read is that entry.

    **The permission is asked on the named version's own material**, exactly
    as the listing asks it. A version the policy denies, a version of
    another project, and a version the store does not hold are one answer —
    :data:`~labcairn.application.refusal.ApplicationRefusal.SOURCE_NOT_FOUND`
    — because telling the three apart would disclose which of them exists
    (ADR-0003 C5).

    **``applied`` is the round's own edge**, read the same way
    :func:`current_review_round` reads it for the newest round; the apply
    writes a human version edge from the input version, and that parent row
    is the round-scoped fact.

    :raises ApplicationRefusedError: the pair names no permitted round, or
        the version's material cannot be named.
    """
    permitted = _permitted_versions(context, project_id)
    if version_id not in {version.version_id for version in permitted}:
        raise ApplicationRefusedError(
            ApplicationRefusal.SOURCE_NOT_FOUND,
            f"the workspace holds no permitted round {version_id!r} of project {project_id!r}.",
        )

    from labcairn.application.model_suggestions import suggestion_material_address

    root_id, source_key = suggestion_material_address(context, version_id)
    # **The apply's edge, from the round's own end.** The apply writes a human
    # version edge whose parent is the input version and whose child is the
    # output version; the listing does not name the output version, so the
    # input version stays the newest round and this parent row is the fact.
    # The human source and the operator's acceptance are what separate it
    # from a proposal edge; a proposal an operator has not accepted is not an
    # apply.
    output_version_id, dossier_artifact_id, applied_count, applied_handovers = (
        _applied_round_details(context, project_id=project_id, version_id=version_id)
    )
    return ReviewRoundCurrent(
        project_id=project_id,
        version_id=version_id,
        source_root_id=root_id,
        source_key=source_key,
        applied=output_version_id is not None,
        skill_id=read_round_skill_ids(context).get((project_id, version_id)),
        applied_output_version_id=output_version_id,
        applied_dossier_artifact_id=dossier_artifact_id,
        applied_count=applied_count,
        applied_handovers=applied_handovers,
        task_id=project_task_id(context, project_id),
    )


def _applied_round_details(
    context: ApplicationContext, *, project_id: str, version_id: str
) -> tuple[str | None, str | None, int | None, tuple[ReviewRoundHandover, ...]]:
    """The output version, dossier, applied count and handovers of a closed round.

    **The edge is the round's own applied fact; the dossier is the manifest
    that binds its deliverables.** The manifest is read through the same
    artefact door as the export and quality reads, and the newest human edge
    wins if a round was applied more than once, so the applied screen loads
    the files of the latest closed binding. A manifest that cannot be read
    leaves its two fields unset without hiding the applied state itself.
    """
    edge = context.store.session.scalars(
        select(VersionEdgeRow)
        .where(
            VersionEdgeRow.project_id == project_id,
            VersionEdgeRow.parent_version_id == version_id,
            VersionEdgeRow.source == EdgeSource.HUMAN.value,
        )
        .order_by(VersionEdgeRow.created_at.desc(), VersionEdgeRow.edge_id.desc())
        .limit(1)
    ).first()
    if edge is None:
        return None, None, None, ()
    # **The dossier belongs to the project's task, not the selected one.**
    # A card listing reads every project while the workspace is bound to one
    # task, so listing the current task's artefacts would miss the manifest
    # of a round whose apply wrote under its own project's task. Resolve the
    # project's task and read its artefacts; a project with no recorded task
    # keeps the current context, which is the legacy single-task case.
    artifact_context = context
    project_task = project_task_id(context, project_id)
    if project_task is not None and project_task != str(context.task_id):
        try:
            artifact_context = context_for_task(context, project_task)
        except ApplicationRefusedError:
            return edge.child_version_id, None, None, ()
    try:
        from labcairn.application.artifacts import list_artifacts, read_artifact
        from labcairn.reports.receipt import ArtifactKind

        artifacts = list_artifacts(artifact_context)
    except ApplicationRefusedError:
        return edge.child_version_id, None, None, ()
    for view in reversed(artifacts):
        receipt = view.receipt
        if receipt.kind != ArtifactKind.MANIFEST:
            continue
        try:
            content = read_artifact(artifact_context, receipt.receipt_id)
        except ApplicationRefusedError:
            continue
        try:
            payload = json.loads(content.content.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
        if not isinstance(payload, dict):
            continue
        if (
            payload.get("project_id") != project_id
            or payload.get("input_version_id") != version_id
            or payload.get("edge_id") != edge.edge_id
        ):
            continue
        responses = payload.get("responses")
        count = len(responses) if isinstance(responses, list) else None
        handovers = _handovers_from_manifest(payload.get("handovers"))
        return edge.child_version_id, receipt.receipt_id, count, handovers
    return edge.child_version_id, None, None, ()


def _handovers_from_manifest(raw: object) -> tuple[ReviewRoundHandover, ...]:
    """The handover entries a dossier manifest carries, read defensively.

    **The manifest is the authority, and a malformed entry is skipped rather
    than invented.** The binding writes every entry with the four fields the
    round read carries; a manifest that cannot be read leaves the list empty,
    the same way it leaves the dossier id unset.
    """
    if not isinstance(raw, list):
        return ()
    entries: list[ReviewRoundHandover] = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        feedback_id = entry.get("feedback_id")
        reason = entry.get("reason")
        detail = entry.get("detail")
        handover = entry.get("handover")
        if (
            not isinstance(feedback_id, str)
            or not isinstance(reason, str)
            or not isinstance(detail, str)
            or not isinstance(handover, str)
        ):
            continue
        entries.append(
            ReviewRoundHandover(
                feedback_id=feedback_id,
                reason=reason,
                detail=detail,
                handover=handover,
            )
        )
    return tuple(entries)


def round_applied(context: ApplicationContext, *, project_id: str, version_id: str) -> bool:
    """Whether *version_id* has been closed by a human apply edge.

    The edge's parent is the round's input version, so its existence is the
    round-scoped answer; a proposal edge or an earlier round's apply does not
    count.
    """
    return (
        context.store.session.execute(
            select(VersionEdgeRow.edge_id)
            .where(
                VersionEdgeRow.project_id == project_id,
                VersionEdgeRow.parent_version_id == version_id,
                VersionEdgeRow.source == EdgeSource.HUMAN.value,
            )
            .limit(1)
        ).first()
        is not None
    )


def round_applied_summary(
    context: ApplicationContext, *, project_id: str, version_id: str
) -> tuple[bool, int | None, int]:
    """Whether a round is closed, how many edits landed, and how many were handed over.

    **A closed round is not the same as a round that wrote something.** A
    human apply edge can close a round whose approved edits were all handed
    over because the document's package is outside the seam's support matrix;
    the dossier manifest then records zero responses and the handover list.
    The card reads both facts so it does not label a zero-write round as an
    applied change.

    The count is ``None`` when the manifest cannot be read, because an
    unknown count is not zero; the handover count is the manifest's own list
    length.
    """
    output_version_id, _dossier_artifact_id, applied_count, handovers = _applied_round_details(
        context, project_id=project_id, version_id=version_id
    )
    return output_version_id is not None, applied_count, len(handovers)


def _permitted_versions(
    context: ApplicationContext, project_id: str
) -> tuple[PaperVersionRow, ...]:
    """The project's versions whose material the reader may reach.

    **The permission is asked once per version, on the material.** A denied
    version is dropped, not refused: the ingest of the versions a reader
    *may* see goes on, and the report says how many were skipped.
    """
    session = context.store.session
    versions = project_version_rows(session, project_id)
    paths = {
        version.version_id: material_relative_path(session, version.version_id)
        for version in versions
    }
    resources = tuple(context.resource_for(path) for path in paths.values() if path is not None)
    permitted = {
        resource.resolved_key
        for resource in consent.evaluate_each(
            context,
            capability=CapabilityId.SOURCE_INVENTORY,
            arguments={},
            resources=resources,
        )
    }
    return tuple(
        version
        for version in versions
        if (path := paths[version.version_id]) is not None
        and context.resource_for(path).resolved_key in permitted
    )
