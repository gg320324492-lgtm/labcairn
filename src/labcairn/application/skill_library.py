"""The Skills library's operations: distil, read, archive, select.

**What this module is.** The application layer's half of Phase 5 workstream
5.4. A Skill is a revision style distilled from papers a mentor marked up; a
paper uploaded later selects one, and the agent's prompt carries its summary.
The tables are :mod:`labcairn.skill_library.models`, the derivation is
:mod:`labcairn.skill_library.style`, and this module is the only thing that
reads or writes the first through the second.

**What is asked before anything is read.** Distilling reads a marked-up
manuscript's chain, so it asks the same two questions every other operation
that touches material asks, and it asks them *before* the first row is read:

* **the policy**, on each version's own material, for the capability a
  listing asks under — and all of them, not the first that passes, so a
  project one of whose versions is denied is refused rather than distilled
  in part;
* **the grant the project names**, in force, for ``store_read`` / ``read`` on
  that project — the check :func:`labcairn.application.papers.record_version`
  and the review binding both run. **The grant's purpose is the open
  question.** The five purposes are a closed set and none of them says
  "derive a reusable style"; the provisional default is that the read purpose
  covers a distillation, because that is the grant every existing project
  carries. The owner decides whether a purpose of its own is needed, and the
  answer is one constant here.

**Whose hand, and by what.** The marker's tracked changes are the ones the
chain records with actor kind ``advisor`` — the chain's own role vocabulary,
never the name a file carries. A change with no recorded actor, or one
recorded against a student or a model, is not the marker's advice and is not
counted. A Skill with no marker change in it is refused.

**What is stored.** Counts over closed vocabularies, a version, a status,
and one provenance row per chain row the counts came from. The words the
derivation measured stay in the chain. Nothing here writes a sentence of the
manuscript or a person's name into a skill row, and the display name is
shaped as a role pseudonym before it is stored.

**Visibility.** Every read and write names the organization asking, and a
skill of another organization is answered as a skill that is not there. That
is the provisional default for the plan's open question: **a Skill is shared
within its organization and with nobody else.**

**Whose skill a row is.** The owner decided on 2026-12-13 that a Skill is
shared within its organization, so the page has to say whose style each row
is: every summary and detail carries ``distilled_by`` — the account id the
row's own column holds — and ``distilled_by_display_name``, read from the
account table. A row whose ``distilled_by`` names no account is sent with an
empty display name rather than a guessed one: a page that cannot read the
author draws the row unattributed, which is the only answer that cannot be
wrong about whose style it is.

**And the writes commit.** A distillation is one unit — the skill row, its
counts and its provenance land together or not at all — so the operation
commits, and a caller that wants it inside a larger unit wraps it in the
store's own ``unit(...)``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from labcairn.accounts.models import AccountRow, OrganizationMemberRow, OrganizationRow
from labcairn.application import chain as chain_layer
from labcairn.application import consent
from labcairn.application.context import ApplicationContext
from labcairn.application.models import Result
from labcairn.application.refusal import (
    ApplicationRefusedError,
    chain_refused,
    consent_refusal_name,
    skill_refused,
)
from labcairn.application.skill_consent import require_consent
from labcairn.core.ids import new_id
from labcairn.db.models import PaperVersionRow, ReviewDecisionRow
from labcairn.db.repository import list_access_grants, load_paper_project
from labcairn.papers.chain import ChainRefusal, project_row
from labcairn.security.capabilities import CapabilityId
from labcairn.security.permissions import may_use
from labcairn.skill_library.models import (
    MAX_SKILL_SUMMARY,
    RoundSkillSelectionRow,
    SkillDecisionPatternRow,
    SkillEditKindRow,
    SkillPhrasingMoveRow,
    SkillRow,
    SkillSourceRow,
)
from labcairn.skill_library.refusals import SkillRefusal
from labcairn.skill_library.roles import (
    MAX_ROLE_LABEL as MAX_DISPLAY_NAME,
)
from labcairn.skill_library.roles import (
    ROLE_WORDS,
    is_role_label,
)
from labcairn.skill_library.style import (
    DECISION_PATTERNS,
    EDIT_KINDS,
    PHRASING_MOVES,
    FeedbackDecision,
    MarkerChange,
    StyleProfile,
    decision_pattern,
    derive_style_profile,
    render_style_summary,
)

#: The chain's actor kind whose hand a Skill is. A role, from the chain's own
#: vocabulary — never the author string a file records.
MARKER_ACTOR_KIND: Final[str] = "advisor"

#: The permission and the purpose the grant a project names must cover for a
#: distillation. **Provisional**: see the module docstring.
DISTILLATION_PERMISSION: Final[str] = "store_read"
DISTILLATION_PURPOSE: Final[str] = "read"

#: The role vocabulary and its shape live in the library's own module, and
#: are re-exported here because this module is where a caller expects them.
#: **One list, two callers**: a Skill's display name and a consent's role
#: label are the same kind of name, and a second list would be a second
#: answer. (The names are imported above with the rest of the module's
#: imports; they are re-exported by being names of this module.)

#: The feedback grades that are comments. An ``inferred`` row is a candidate
#: nobody read, and "a candidate is not a comment".
_COMMENT_GRADES: Final[frozenset[str]] = frozenset({"observed", "human_verified"})

_STATUS_DRAFT: Final[str] = "draft"
_STATUS_ACTIVE: Final[str] = "active"
_STATUS_ARCHIVED: Final[str] = "archived"


# --------------------------------------------------------------------------- #
# the results
# --------------------------------------------------------------------------- #


class SkillCount(Result):
    """One label of a closed vocabulary and how many rows carried it."""

    label: str
    count: int


class SkillProvenance(Result):
    """How many chain rows of one kind a skill's counts came from."""

    source_kind: str
    source_count: int


class SkillSummary(Result):
    """One skill as a list draws it: what it is called, and its counts.

    **Addresses, labels and counts.** The id, the organization, the role
    pseudonym, the version and the status say which skill this is; the six
    source counts say how much it was distilled from. Nothing here is a
    sentence of anybody's manuscript.
    """

    skill_id: str
    organization_id: str
    display_name: str
    version: int
    status: str
    source_project_count: int
    source_version_count: int
    feedback_event_count: int
    revision_event_count: int
    decision_count: int
    edit_action_count: int
    #: How many rounds currently select this skill.
    selected_round_count: int
    #: The account whose distillation produced this version, as the row's
    #: own column records it.
    distilled_by: str
    #: That account's display name, or an empty string when the account
    #: table holds no row for the id.
    distilled_by_display_name: str
    created_at: datetime
    archived_at: datetime | None


class SkillVersionEntry(Result):
    """One version of one style, as a history draws it.

    **A role label, never a person.** ``distilled_by_role`` is the organization
    membership role (``owner``/``member``) of the account that distilled the
    version, or ``NULL`` when no membership can be named. The account's
    display name is deliberately absent: a history is about which version,
    not who typed it.

    ``summary`` is the operator's note recorded beside the version, or
    ``NULL`` when none was recorded. It is content, drawn verbatim, and is
    never the style's counts.
    """

    skill_id: str
    version: int
    status: str
    summary: str | None
    distilled_by_role: str | None
    created_at: datetime
    archived_at: datetime | None


class SkillDetail(SkillSummary):
    """One skill in full: its style counts, its provenance, its prompt lines.

    ``edit_kinds``, ``phrasing_moves`` and ``decision_patterns`` carry the
    **whole vocabulary**, zero counts included, so a reader is never left to
    guess whether a label was not counted or does not exist. The tables store
    only the counts that are not zero.
    """

    edit_kinds: tuple[SkillCount, ...]
    phrasing_moves: tuple[SkillCount, ...]
    decision_patterns: tuple[SkillCount, ...]
    #: Counted changes the reader could not place in a paragraph.
    unplaced_change_count: int
    provenance: tuple[SkillProvenance, ...]
    #: The lines a prompt carries for this skill.
    prompt_summary: tuple[str, ...]


#: The format marker a downloaded skill's document carries. A consumer reads
#: it and knows which shape the document is; a document without it would be a
#: JSON file with no way to say what it is.
SKILL_EXPORT_FORMAT: Final[str] = "labcairn.skill/1"


class SkillDownload(Result):
    """One skill as a portable document: the marker, the moment, the skill.

    **The skill is the detail exactly.** The download is the same bytes a
    reader already asked for by id — not a narrowed export shape — so a
    consumer of the file and a caller of the detail route read one model,
    and a field added to the detail appears in the file without a second
    place to remember.
    """

    #: The literal :data:`SKILL_EXPORT_FORMAT`.
    format: str
    #: When the document was produced, in UTC.
    exported_at: datetime
    skill: SkillDetail


class RoundSkillSelection(Result):
    """The skill one round selected, and whose selection it was."""

    project_id: str
    version_id: str
    skill_id: str
    organization_id: str
    selected_by: str
    selected_at: datetime


# --------------------------------------------------------------------------- #
# what was distilled from
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class _Sources:
    """What the chain held about the marker's hand, in the named versions."""

    changes: tuple[MarkerChange, ...]
    decisions: tuple[FeedbackDecision, ...]
    #: ``(source_kind, source_id)`` for every chain row a count came from.
    provenance: tuple[tuple[str, str], ...]
    source_project_ids: frozenset[str]
    source_version_ids: frozenset[str]


# --------------------------------------------------------------------------- #
# the reads
# --------------------------------------------------------------------------- #


def list_skills(
    context: ApplicationContext,
    *,
    organization_id: str,
    include_archived: bool = False,
) -> tuple[SkillSummary, ...]:
    """The organization's published skills — the newest version of each — by name.

    **Newest version of each name.** A name is one skill and a version is a
    row; the list shows the row a reader would select, and an older version
    a round still holds is reachable by its id.

    **A draft is not listed.** Publishing is the curator's verification, and
    a member's list is the published set: a draft version is reachable by its
    id for the curator who distilled it, and nowhere else. The newest
    *published* version of a name is the one the list shows, so a draft
    distilled after an active version does not hide the active one.

    **Archived rows are opt-in.** The default list is the selectable set. A
    caller that asks for include_archived gets the newest archived row of
    each name beside the newest active one, so a retired record stays
    reachable without hiding an older active version of the same name.

    **An organization with no skills is an empty list, not a refusal.**
    """
    session = context.store.session
    statuses = (_STATUS_ACTIVE, _STATUS_ARCHIVED) if include_archived else (_STATUS_ACTIVE,)
    published = (
        SkillRow.organization_id == organization_id,
        SkillRow.status.in_(statuses),
    )
    newest = (
        select(
            SkillRow.display_name.label("display_name"),
            SkillRow.status.label("status"),
            func.max(SkillRow.version).label("version"),
        )
        .where(*published)
        .group_by(SkillRow.display_name, SkillRow.status)
        .subquery()
    )
    rows = session.scalars(
        select(SkillRow)
        .join(
            newest,
            (SkillRow.display_name == newest.c.display_name)
            & (SkillRow.status == newest.c.status)
            & (SkillRow.version == newest.c.version),
        )
        .where(*published)
        .order_by(SkillRow.display_name, SkillRow.version)
    ).all()
    names = _author_names(context, [row.distilled_by for row in rows])
    return tuple(_the_summary(session, row, names) for row in rows)


def read_skill(context: ApplicationContext, *, skill_id: str, organization_id: str) -> SkillDetail:
    """One skill in full, if the organization asking may see it.

    :raises ApplicationRefusedError: the store holds no skill with this id
        for this organization — which is also the answer for a skill another
        organization holds.
    """
    session = context.store.session
    row = _the_skill(session, skill_id, organization_id)
    return _the_detail(session, row, _author_names(context, [row.distilled_by]))


def list_skill_versions(
    context: ApplicationContext, *, skill_id: str, organization_id: str
) -> tuple[SkillVersionEntry, ...]:
    """Every version of the style the named id belongs to, newest first.

    **A name is one skill and a version is a row.** The id names one row; the
    history is every row of that organization under the same display name,
    ordered by version descending, draft and archived versions included. The
    first entry is the row the id names when it is the newest — a detail
    opened for an older version still reads the whole chain around it.

    **The organization boundary is the detail's.** An id another organization
    holds is answered as one that is not there, and the versions of that id
    are not read at all.

    :raises ApplicationRefusedError: the store holds no skill with this id
        for this organization.
    """
    session = context.store.session
    row = _the_skill(session, skill_id, organization_id)
    rows = session.scalars(
        select(SkillRow)
        .where(
            SkillRow.organization_id == organization_id,
            SkillRow.display_name == row.display_name,
        )
        .order_by(SkillRow.version.desc())
    ).all()
    roles = _author_roles(context, organization_id, [version.distilled_by for version in rows])
    return tuple(
        SkillVersionEntry(
            skill_id=version.skill_id,
            version=version.version,
            status=version.status,
            summary=version.summary,
            distilled_by_role=roles.get(version.distilled_by),
            created_at=version.created_at,
            archived_at=version.archived_at,
        )
        for version in rows
    )


def read_skill_download(
    context: ApplicationContext, *, skill_id: str, organization_id: str
) -> SkillDownload:
    """One skill as the portable document the download route serves.

    **It reads exactly what the detail reads.** The organization boundary is
    :func:`read_skill`'s — a skill another organization holds is answered as
    one that is not there — and the ``skill`` member is the value that read
    returns, not a copy of it.

    :raises ApplicationRefusedError: the store holds no skill with this id
        for this organization.
    """
    return SkillDownload(
        format=SKILL_EXPORT_FORMAT,
        exported_at=_moment(None),
        skill=read_skill(context, skill_id=skill_id, organization_id=organization_id),
    )


def read_round_skill(
    context: ApplicationContext, *, project_id: str, version_id: str, organization_id: str
) -> SkillDetail | None:
    """The skill this round selected, if it is the asking organization's.

    **The answer for another organization's selection is ``None``.** The
    prompt path asks this question for whatever organization the request
    carries, and a style must not reach an agent through a round another
    organization selected it on.

    **An archived skill is ``None`` too.** Retiring a style stops it being
    consulted; the selection row stays, because what the round selected is
    part of the round's record.
    """
    session = context.store.session
    row = session.scalars(
        select(SkillRow)
        .join(RoundSkillSelectionRow, RoundSkillSelectionRow.skill_id == SkillRow.skill_id)
        .where(
            RoundSkillSelectionRow.project_id == project_id,
            RoundSkillSelectionRow.version_id == version_id,
            SkillRow.organization_id == organization_id,
            SkillRow.status == _STATUS_ACTIVE,
        )
    ).first()
    if row is None:
        return None
    return _the_detail(session, row, _author_names(context, [row.distilled_by]))


def read_round_skill_ids(context: ApplicationContext) -> Mapping[tuple[str, str], str]:
    """Which skill each round selected, keyed by ``(project_id, version_id)``.

    **The address only.** A round's read names the skill a round selected so
    a surface can draw the chip and ask for the skill; the skill's summary
    is reached through :func:`read_skill`, which asks the organization.
    """
    rows = context.store.session.execute(
        select(
            RoundSkillSelectionRow.project_id,
            RoundSkillSelectionRow.version_id,
            RoundSkillSelectionRow.skill_id,
        )
    ).all()
    return {
        (str(project_id), str(version_id)): str(skill_id)
        for project_id, version_id, skill_id in rows
    }


# --------------------------------------------------------------------------- #
# the distillation
# --------------------------------------------------------------------------- #


def distil_skill(
    context: ApplicationContext,
    *,
    organization_id: str,
    display_name: str,
    project_ids: Sequence[str],
    version_ids: Sequence[str] = (),
    distilled_by: str,
    summary: str | None = None,
    now: datetime | None = None,
) -> SkillDetail:
    """Distil a Skill from the marker hand in the named papers' versions.

    **Which versions.** With no ``version_ids`` the distillation reads every
    version of every named project — the whole chain of those papers. A
    version named that none of the projects holds is refused rather than
    skipped: a skill distilled from a version the caller did not mean is a
    skill whose provenance nobody can explain.

    **A second distillation is the next version.** Distilling again under a
    name the organization already uses writes version *n+1* beside version
    *n*; nothing is rewritten, and a round that selected an earlier version
    keeps it.

    **What is refused.** A source that is not authorized — the policy denies
    a version's material, or the grant the project names is absent,
    withdrawn, expired or covers something else — and a source whose material
    rules are not met: a display name that is not a role pseudonym, a version
    the projects do not hold, a version whose material the ledger does not
    have, and a marker hand with no tracked change in it.

    :raises ApplicationRefusedError: any of the above.
    """
    session = context.store.session
    moment = _moment(now)
    _the_organization(session, organization_id)
    name = _role_pseudonym(display_name)
    note = _the_version_note(summary)
    projects = tuple(dict.fromkeys(project_id for project_id in project_ids if project_id.strip()))
    if not projects:
        raise chain_refused(
            ChainRefusal.PROJECT_NOT_FOUND,
            "a skill is distilled from papers, and no paper project was named.",
        )
    for project_id in projects:
        if project_row(session, project_id) is None:
            raise chain_refused(
                ChainRefusal.PROJECT_NOT_FOUND,
                f"the store holds no paper project with the id {project_id!r}.",
            )
    versions = _the_versions(session, projects, version_ids)
    _require_authorization(context, projects, versions, at=moment)
    # **The consent is asked before the first chain row is read.** The
    # mentor's rule is that the style is distilled only from versions they
    # signed for, and asking after the read would have derived a profile from
    # material nobody allowed.
    approval = require_consent(
        session,
        organization_id=organization_id,
        mentor_role_label=name,
        project_ids=projects,
        version_ids=tuple(version.version_id for version in versions),
    )

    sources = _read_sources(context, projects, versions)
    if not sources.changes:
        raise skill_refused(
            SkillRefusal.SKILL_WITHOUT_SOURCE,
            "the chain records no tracked change by the marker in the versions named, "
            "so there is no hand to distil. A skill without a source is not a skill.",
        )
    profile = derive_style_profile(sources.changes, sources.decisions)

    version = _next_version(session, organization_id, name)
    skill_id = str(new_id())
    session.add(
        SkillRow(
            skill_id=skill_id,
            organization_id=organization_id,
            display_name=name,
            version=version,
            status=_STATUS_DRAFT,
            summary=note,
            consent_record_id=approval.consent_record_id,
            distilled_by=distilled_by,
            archived_by=None,
            source_project_count=len(sources.source_project_ids),
            source_version_count=len(sources.source_version_ids),
            feedback_event_count=_count(sources.provenance, "feedback_event"),
            revision_event_count=_count(sources.provenance, "revision_event"),
            decision_count=_count(sources.provenance, "decision"),
            edit_action_count=_count(sources.provenance, "edit_action"),
            unplaced_change_count=profile.unplaced_change_count,
            created_at=moment,
            archived_at=None,
        )
    )
    # **The skill row is written before the rows that name it.** These
    # tables declare no ORM relationship, and the unit of work orders the
    # tables it writes by relationships and by nothing else — so left alone
    # it would insert the counts before the skill they belong to, and the
    # foreign key the schema carries would refuse. The flush makes the
    # order the schema's own.
    session.flush()
    session.add_all(
        SkillEditKindRow(skill_id=skill_id, kind=label, event_count=count)
        for label, count in profile.edit_kinds
    )
    session.add_all(
        SkillPhrasingMoveRow(skill_id=skill_id, move=label, paragraph_count=count)
        for label, count in profile.phrasing_moves
    )
    session.add_all(
        SkillDecisionPatternRow(skill_id=skill_id, pattern=label, feedback_count=count)
        for label, count in profile.decision_patterns
    )
    session.add_all(
        SkillSourceRow(skill_id=skill_id, source_kind=kind, source_id=source_id)
        for kind, source_id in sources.provenance
    )
    session.commit()
    row = _the_skill(session, skill_id, organization_id)
    return _the_detail(session, row, _author_names(context, [row.distilled_by]))


def publish_skill(
    context: ApplicationContext,
    *,
    skill_id: str,
    organization_id: str,
    published_by: str,
    now: datetime | None = None,
) -> SkillDetail:
    """Publish a draft skill, so a member can list and select it.

    **Publishing is the verification's moment.** A distillation lands in
    ``draft``, and the curator compares the counts and the provenance with
    the batch's manifest; this call is the record that the comparison was
    made. It is the one transition that makes a style visible.

    **Publishing is idempotent for an active version.** A second call returns
    the version as it stands and writes nothing. An archived version is
    refused: publishing it would resurrect a record that was retired.

    :raises ApplicationRefusedError: the organization holds no such skill, or
        the skill is archived.
    """
    session = context.store.session
    row = _the_skill(session, skill_id, organization_id)
    if row.status == _STATUS_ARCHIVED:
        raise skill_refused(
            SkillRefusal.SKILL_NOT_DRAFT,
            f"the skill {skill_id!r} is archived, and publishing it would "
            "resurrect a record that was retired. A retired version stays in "
            "the record and is not selected.",
        )
    if row.status == _STATUS_DRAFT:
        row.status = _STATUS_ACTIVE
        row.published_by = published_by
        row.published_at = _moment(now)
        session.commit()
    return _the_detail(session, row, _author_names(context, [row.distilled_by]))


def archive_skill(
    context: ApplicationContext,
    *,
    skill_id: str,
    organization_id: str,
    archived_by: str,
    now: datetime | None = None,
) -> SkillDetail:
    """Retire a skill from selection, and keep the record.

    **Archiving is idempotent.** A skill already archived is returned as it
    stands; the moment it was first archived is not rewritten by a second
    call.

    **A draft is retired too.** A consent withdrawn before a draft was
    published archives the draft, and the record of a style nobody may use
    must be able to say so; an archive that only moved ``active`` would leave
    the draft selectable-looking in the store.

    :raises ApplicationRefusedError: the organization holds no such skill.
    """
    session = context.store.session
    row = _the_skill(session, skill_id, organization_id)
    if row.status != _STATUS_ARCHIVED:
        row.status = _STATUS_ARCHIVED
        row.archived_at = _moment(now)
        row.archived_by = archived_by
        session.commit()
    return _the_detail(session, row, _author_names(context, [row.distilled_by]))


# --------------------------------------------------------------------------- #
# the selection
# --------------------------------------------------------------------------- #


def select_round_skill(
    context: ApplicationContext,
    *,
    project_id: str,
    version_id: str,
    skill_id: str,
    organization_id: str,
    selected_by: str,
    now: datetime | None = None,
) -> RoundSkillSelection:
    """Select a skill for one round, replacing whatever that round selected.

    **A round selects at most one skill**, and selecting again replaces the
    earlier choice: the round's record then says what stands, and the
    replaced selection leaves no row behind.

    **The skill must be the organization's and active.** A skill of another
    organization is answered as one that is not there; a draft nobody has
    verified and an archived version are both refused, with the reason saying
    which state the version is in.

    :raises ApplicationRefusedError: the skill is not the organization's, is
        not active, or the round is not a version of the project.
    """
    session = context.store.session
    moment = _moment(now)
    skill = _the_skill(session, skill_id, organization_id)
    if skill.status != _STATUS_ACTIVE:
        raise skill_refused(
            SkillRefusal.SKILL_NOT_ACTIVE,
            f"the skill {skill_id!r} is {skill.status}, and a member selects only "
            "a published version. A draft is visible to the curator until it is "
            "verified, and an archived version stays in the record for its "
            "provenance.",
        )
    if project_row(session, project_id) is None:
        raise chain_refused(
            ChainRefusal.PROJECT_NOT_FOUND,
            f"the store holds no paper project with the id {project_id!r}.",
        )
    if _the_version_project(session, version_id) != project_id:
        raise skill_refused(
            SkillRefusal.SKILL_VERSION_NOT_IN_PROJECT,
            f"the project {project_id!r} holds no version with the id {version_id!r}, "
            "so there is no round to select a skill for.",
        )
    row = session.scalars(
        select(RoundSkillSelectionRow).where(
            RoundSkillSelectionRow.project_id == project_id,
            RoundSkillSelectionRow.version_id == version_id,
        )
    ).first()
    if row is None:
        row = RoundSkillSelectionRow(
            project_id=project_id,
            version_id=version_id,
            skill_id=skill_id,
            organization_id=organization_id,
            selected_by=selected_by,
            selected_at=moment,
        )
        session.add(row)
    else:
        row.skill_id = skill_id
        row.organization_id = organization_id
        row.selected_by = selected_by
        row.selected_at = moment
    session.commit()
    return _the_selection(row)


def clear_round_skill(
    context: ApplicationContext, *, project_id: str, version_id: str, organization_id: str
) -> None:
    """Remove the round's selection, if the organization made it.

    :raises ApplicationRefusedError: the round holds no selection, or the
        selection was made by another organization.
    """
    session = context.store.session
    row = session.scalars(
        select(RoundSkillSelectionRow).where(
            RoundSkillSelectionRow.project_id == project_id,
            RoundSkillSelectionRow.version_id == version_id,
        )
    ).first()
    if row is None or row.organization_id != organization_id:
        raise skill_refused(
            SkillRefusal.SKILL_SELECTION_NOT_FOUND,
            f"the round ({project_id!r}, {version_id!r}) holds no skill selection "
            "for this organization.",
        )
    session.delete(row)
    session.commit()


# --------------------------------------------------------------------------- #
# the gates
# --------------------------------------------------------------------------- #


def _moment(now: datetime | None) -> datetime:
    return now if now is not None else datetime.now(UTC)


def _the_organization(session: Session, organization_id: str) -> OrganizationRow:
    row = session.scalars(
        select(OrganizationRow).where(OrganizationRow.organization_id == organization_id)
    ).first()
    if row is None:
        raise skill_refused(
            SkillRefusal.ORGANIZATION_NOT_FOUND,
            f"the store holds no organization with the id {organization_id!r}.",
        )
    return row


def _role_pseudonym(display_name: str) -> str:
    """The display name as a role pseudonym, or the reason it is not one.

    **A structural rule, and it says what it can do.** It refuses the shapes
    a person's name takes — spaces, capitals, a given name before a family
    name, anything outside the role words — and it cannot tell a name that
    happens to fit the shape. What the library can guarantee is that every
    stored name starts with a role word and holds nothing but lowercase
    letters, digits and hyphens.
    """
    if not is_role_label(display_name):
        raise skill_refused(
            SkillRefusal.SKILL_NAME_NOT_A_ROLE,
            f"{display_name!r} is not a role pseudonym. A skill is called by a role "
            f"— one of {', '.join(ROLE_WORDS)}, then optional lowercase segments "
            f"joined by hyphens, such as 'advisor-2' — and never by a person's name.",
        )
    return display_name


def _the_version_note(summary: str | None) -> str | None:
    """The operator's note as the row stores it, or the reason it is not one.

    **Whitespace is not a note.** An empty or whitespace-only note is stored
    as ``NULL``: a version with no note is the same fact as a note of
    nothing, and a reader should not have to tell them apart. A note is one
    line, bounded at :data:`MAX_SKILL_SUMMARY` characters; a longer one is
    refused rather than truncated, because a truncated note is a sentence
    the operator did not write.
    """
    if summary is None:
        return None
    note = summary.strip()
    if not note:
        return None
    if len(note) > MAX_SKILL_SUMMARY:
        raise skill_refused(
            SkillRefusal.SKILL_SUMMARY_INVALID,
            f"the note beside a version is at most {MAX_SKILL_SUMMARY} characters, "
            f"and this one is {len(note)}.",
        )
    if "\n" in note or "\r" in note:
        raise skill_refused(
            SkillRefusal.SKILL_SUMMARY_INVALID,
            "the note beside a version is one line, and this one carries a line break.",
        )
    return note


def _the_versions(
    session: Session, project_ids: Sequence[str], version_ids: Sequence[str]
) -> tuple[PaperVersionRow, ...]:
    """The versions the distillation reads, oldest first."""
    rows = tuple(
        session.scalars(
            select(PaperVersionRow)
            .where(PaperVersionRow.project_id.in_(tuple(project_ids)))
            .order_by(PaperVersionRow.created_at, PaperVersionRow.version_id)
        ).all()
    )
    named = tuple(dict.fromkeys(version_id for version_id in version_ids if version_id.strip()))
    if not named:
        if not rows:
            raise skill_refused(
                SkillRefusal.SKILL_VERSION_NOT_IN_PROJECT,
                f"the projects {list(project_ids)!r} hold no version, so there is "
                "nothing to distil from.",
            )
        return rows
    held = {row.version_id for row in rows}
    outside = [version_id for version_id in named if version_id not in held]
    if outside:
        raise skill_refused(
            SkillRefusal.SKILL_VERSION_NOT_IN_PROJECT,
            f"the projects {list(project_ids)!r} hold no version with the id "
            f"{outside[0]!r}. A skill names the versions it was distilled from, and a "
            "version the papers do not hold is not one of them.",
        )
    wanted = set(named)
    return tuple(row for row in rows if row.version_id in wanted)


def _require_authorization(
    context: ApplicationContext,
    project_ids: Sequence[str],
    versions: Sequence[PaperVersionRow],
    *,
    at: datetime,
) -> None:
    """The policy and the grant, asked about every version and every project.

    **All of them, before the first row is read.** A distillation that read
    a denied version and refused afterwards would have read the material it
    says it may not read.
    """
    paths = chain_layer.read_material_paths(
        context, version_ids=[row.version_id for row in versions]
    )
    absent = [row.version_id for row in versions if row.version_id not in paths]
    if absent:
        raise skill_refused(
            SkillRefusal.SKILL_MATERIAL_NOT_FOUND,
            f"the ledger holds no material for the version {absent[0]!r}, so there is "
            "nothing whose permission could be asked.",
        )
    consent.evaluate_all(
        context,
        capability=CapabilityId.SOURCE_INVENTORY,
        arguments={},
        resources=tuple(context.resource_for(path) for path in paths.values()),
    )
    for project_id in project_ids:
        _require_the_named_grant(context, project_id, at=at)


def _require_the_named_grant(context: ApplicationContext, project_id: str, *, at: datetime) -> None:
    """The grant a project names must be there, and must cover the project.

    **The same check** :func:`labcairn.application.papers.record_version` and
    the review binding run, asked here because a distillation is the third
    thing that reads a project's whole chain. A project that names no grant
    is a project no distillation may read: the permission is denied by the
    absence of a row, not by a flag.
    """
    project = load_paper_project(context.store.session, project_id)
    if project is None:
        raise chain_refused(
            ChainRefusal.PROJECT_NOT_FOUND,
            f"the store holds no paper project with the id {project_id!r}.",
        )
    consent_ref = project.consent_ref
    named = [
        grant
        for grant in list_access_grants(context.store.session)
        if consent_ref is not None and grant.grant_id == consent_ref
    ]
    decision = may_use(
        named,
        permission=DISTILLATION_PERMISSION,
        purpose=DISTILLATION_PURPOSE,
        subject_ref=project_id,
        at=at,
    )
    if not decision.allowed:
        reason = decision.reason
        assert reason is not None  # a refused check always carries a reason
        raise ApplicationRefusedError(consent_refusal_name(reason), decision.detail)


# --------------------------------------------------------------------------- #
# reading the chain
# --------------------------------------------------------------------------- #


def _read_sources(
    context: ApplicationContext,
    project_ids: Sequence[str],
    versions: Sequence[PaperVersionRow],
) -> _Sources:
    """What the chain holds about the marker's hand in the versions named."""
    # Imported here rather than at module scope: `papers.feedback` imports
    # `labcairn.application` for its consent gate, so a module-level import
    # of it from the layer closes a cycle.
    from labcairn.papers.feedback import list_feedback_events

    version_ids = tuple(row.version_id for row in versions)
    project_of = {row.version_id: row.project_id for row in versions}

    # **The marker's tracked changes.** The actor comes from the chain's own
    # record of the change, and a change with no recorded actor is not
    # counted: the chain says rather than guesses, and so does the library.
    events = chain_layer.read_revision_events(context, version_ids=version_ids)
    sources = chain_layer.read_revision_sources(
        context, revision_event_ids=[event.revision_event_id for event in events]
    )
    changes = tuple(
        MarkerChange(
            revision_event_id=source.revision_event_id,
            version_id=source.version_id,
            kind=source.kind,
            change_kind=source.change_kind,
            paragraph=source.paragraph,
            text_length=len(source.text),
        )
        for source in sources
        if source.actor_kind == MARKER_ACTOR_KIND
    )
    change_versions = {change.version_id for change in changes}

    # **The marker's feedback**: every comment the chain holds for the named
    # versions, keyed to the version it was written in.
    feedback: list[tuple[str, str]] = []
    for project_id in project_ids:
        for version_id in version_ids:
            if project_of[version_id] != project_id:
                continue
            for event in list_feedback_events(
                context, project_id=project_id, version_id=version_id
            ):
                if event.grade in _COMMENT_GRADES:
                    feedback.append((event.feedback_id, version_id))
    feedback_ids = tuple(feedback_id for feedback_id, _ in feedback)
    version_of_feedback = dict(feedback)

    # **The decisions on that feedback**, each row counted once: a review
    # verdict where a reviewer decided, a chain judgement where the chain
    # holds one, and ``undecided`` for a comment that has neither.
    verdicts = (
        {
            row.feedback_id: row.verdict
            for row in context.store.session.scalars(
                select(ReviewDecisionRow).where(ReviewDecisionRow.feedback_id.in_(feedback_ids))
            ).all()
        }
        if feedback_ids
        else {}
    )
    links = chain_layer.read_response_links(context, feedback_ids=feedback_ids)
    decided = set(verdicts) | {link.feedback_id for link in links}

    decisions: list[FeedbackDecision] = [
        FeedbackDecision(feedback_id=feedback_id, pattern=decision_pattern(verdict, None))
        for feedback_id, verdict in verdicts.items()
    ]
    decisions.extend(
        FeedbackDecision(feedback_id=link.feedback_id, pattern=decision_pattern(None, link.state))
        for link in links
    )
    decisions.extend(
        FeedbackDecision(feedback_id=feedback_id, pattern=decision_pattern(None, None))
        for feedback_id in feedback_ids
        if feedback_id not in decided
    )

    # **The marker's applied edits**: the changes the chain records as the
    # marker's own, made in answer to the marker's comments.
    applied = tuple(
        edit.edit_action_id
        for edit in chain_layer.read_edits(context, feedback_ids=feedback_ids)
        if edit.actor_kind == MARKER_ACTOR_KIND
    )

    provenance: list[tuple[str, str]] = [("revision_event", c.revision_event_id) for c in changes]
    provenance.extend(("feedback_event", feedback_id) for feedback_id in feedback_ids)
    provenance.extend(("decision", feedback_id) for feedback_id in verdicts)
    provenance.extend(("decision", link.response_link_id) for link in links)
    provenance.extend(("edit_action", edit_action_id) for edit_action_id in applied)

    source_versions = change_versions | set(version_of_feedback.values())
    return _Sources(
        changes=changes,
        decisions=tuple(decisions),
        provenance=tuple(provenance),
        source_project_ids=frozenset(project_of[version_id] for version_id in source_versions),
        source_version_ids=frozenset(source_versions),
    )


# --------------------------------------------------------------------------- #
# the rows as results
# --------------------------------------------------------------------------- #


def _the_skill(session: Session, skill_id: str, organization_id: str) -> SkillRow:
    row = session.scalars(
        select(SkillRow).where(
            SkillRow.skill_id == skill_id,
            SkillRow.organization_id == organization_id,
        )
    ).first()
    if row is None:
        raise skill_refused(
            SkillRefusal.SKILL_NOT_FOUND,
            f"the store holds no skill with the id {skill_id!r} for this organization.",
        )
    return row


def _next_version(session: Session, organization_id: str, display_name: str) -> int:
    newest = session.scalar(
        select(func.max(SkillRow.version)).where(
            SkillRow.organization_id == organization_id,
            SkillRow.display_name == display_name,
        )
    )
    return 1 if newest is None else int(newest) + 1


def _count(provenance: Sequence[tuple[str, str]], kind: str) -> int:
    return sum(1 for source_kind, _ in provenance if source_kind == kind)


def _selected_round_count(session: Session, skill_id: str) -> int:
    return session.execute(
        select(func.count())
        .select_from(RoundSkillSelectionRow)
        .where(RoundSkillSelectionRow.skill_id == skill_id)
    ).scalar_one()


def _author_names(context: ApplicationContext, account_ids: Sequence[str]) -> Mapping[str, str]:
    """The display name each account id names, in one query.

    **The accounts store is a different database.** The tenant store holds no
    account table, so the names are read from
    :attr:`ApplicationContext.accounts`; a context that has none — the
    local-first workspace — answers with nothing, and every row carries an
    empty display name. The ids in the answer are the ids asked about, so a
    caller reads a missing name as ``""`` and never as a missing key.
    """
    wanted = tuple(dict.fromkeys(account_id for account_id in account_ids if account_id))
    if not wanted:
        return {}
    if context.accounts is None:
        return dict.fromkeys(wanted, "")
    found = context.accounts.session.execute(
        select(AccountRow.account_id, AccountRow.display_name).where(
            AccountRow.account_id.in_(wanted)
        )
    ).all()
    names = {str(account_id): str(display_name) for account_id, display_name in found}
    return {account_id: names.get(account_id, "") for account_id in wanted}


def _author_roles(
    context: ApplicationContext, organization_id: str, account_ids: Sequence[str]
) -> Mapping[str, str | None]:
    """The membership role each account holds in this organization.

    **A role, not a name.** The version history names the actor as the
    membership role the account holds in the skill's own organization
    (``owner``/``member``); a person's display name never crosses this
    boundary. The accounts store is a different database, so a context
    without one — the local-first workspace — answers ``None`` for every id,
    and so does an account whose membership the organization does not hold.
    """
    wanted = tuple(dict.fromkeys(account_id for account_id in account_ids if account_id))
    if not wanted:
        return {}
    if context.accounts is None:
        return dict.fromkeys(wanted, None)
    found = context.accounts.session.execute(
        select(OrganizationMemberRow.account_id, OrganizationMemberRow.role).where(
            OrganizationMemberRow.account_id.in_(wanted),
            OrganizationMemberRow.organization_id == organization_id,
        )
    ).all()
    roles = {str(account_id): str(role) for account_id, role in found}
    return {account_id: roles.get(account_id) for account_id in wanted}


def _the_summary(session: Session, row: SkillRow, names: Mapping[str, str]) -> SkillSummary:
    return SkillSummary(
        skill_id=row.skill_id,
        organization_id=row.organization_id,
        display_name=row.display_name,
        version=row.version,
        status=row.status,
        source_project_count=row.source_project_count,
        source_version_count=row.source_version_count,
        feedback_event_count=row.feedback_event_count,
        revision_event_count=row.revision_event_count,
        decision_count=row.decision_count,
        edit_action_count=row.edit_action_count,
        selected_round_count=_selected_round_count(session, row.skill_id),
        distilled_by=row.distilled_by,
        distilled_by_display_name=names.get(row.distilled_by, ""),
        created_at=row.created_at,
        archived_at=row.archived_at,
    )


def _the_detail(session: Session, row: SkillRow, names: Mapping[str, str]) -> SkillDetail:
    edit_kinds = dict(
        session.execute(
            select(SkillEditKindRow.kind, SkillEditKindRow.event_count).where(
                SkillEditKindRow.skill_id == row.skill_id
            )
        ).all()
    )
    moves = dict(
        session.execute(
            select(SkillPhrasingMoveRow.move, SkillPhrasingMoveRow.paragraph_count).where(
                SkillPhrasingMoveRow.skill_id == row.skill_id
            )
        ).all()
    )
    patterns = dict(
        session.execute(
            select(SkillDecisionPatternRow.pattern, SkillDecisionPatternRow.feedback_count).where(
                SkillDecisionPatternRow.skill_id == row.skill_id
            )
        ).all()
    )
    provenance = tuple(
        SkillProvenance(source_kind=str(kind), source_count=int(count))
        for kind, count in session.execute(
            select(SkillSourceRow.source_kind, func.count())
            .where(SkillSourceRow.skill_id == row.skill_id)
            .group_by(SkillSourceRow.source_kind)
            .order_by(SkillSourceRow.source_kind)
        ).all()
    )
    profile = StyleProfile(
        edit_kinds=tuple((label, int(edit_kinds.get(label, 0))) for label in EDIT_KINDS),
        phrasing_moves=tuple((label, int(moves.get(label, 0))) for label in PHRASING_MOVES),
        decision_patterns=tuple(
            (label, int(patterns.get(label, 0))) for label in DECISION_PATTERNS
        ),
        unplaced_change_count=row.unplaced_change_count,
    )
    return SkillDetail(
        **_the_summary(session, row, names).model_dump(),
        edit_kinds=tuple(
            SkillCount(label=label, count=count) for label, count in profile.edit_kinds
        ),
        phrasing_moves=tuple(
            SkillCount(label=label, count=count) for label, count in profile.phrasing_moves
        ),
        decision_patterns=tuple(
            SkillCount(label=label, count=count) for label, count in profile.decision_patterns
        ),
        unplaced_change_count=row.unplaced_change_count,
        provenance=provenance,
        prompt_summary=render_style_summary(row.display_name, row.version, profile),
    )


def _the_selection(row: RoundSkillSelectionRow) -> RoundSkillSelection:
    return RoundSkillSelection(
        project_id=row.project_id,
        version_id=row.version_id,
        skill_id=row.skill_id,
        organization_id=row.organization_id,
        selected_by=row.selected_by,
        selected_at=row.selected_at,
    )


def _the_version_project(session: Session, version_id: str) -> str | None:
    return session.scalar(
        select(PaperVersionRow.project_id).where(PaperVersionRow.version_id == version_id)
    )


__all__ = [
    "DISTILLATION_PERMISSION",
    "DISTILLATION_PURPOSE",
    "MARKER_ACTOR_KIND",
    "MAX_DISPLAY_NAME",
    "ROLE_WORDS",
    "SKILL_EXPORT_FORMAT",
    "RoundSkillSelection",
    "SkillCount",
    "SkillDetail",
    "SkillDownload",
    "SkillProvenance",
    "SkillSummary",
    "archive_skill",
    "clear_round_skill",
    "distil_skill",
    "list_skills",
    "read_round_skill",
    "read_round_skill_ids",
    "read_skill",
    "read_skill_download",
    "select_round_skill",
]
