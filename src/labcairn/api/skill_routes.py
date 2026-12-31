"""The Skills library's routes: the list, the detail, the distillation, the selection.

The route layer is thin on purpose, exactly like :mod:`labcairn.api.routes`:
it parses a body, calls one operation of
:mod:`labcairn.application.skill_library`, and renders the result. The rules
are in the layer.

**Every route here acts for a signed-in person.** The library is the hosted
product's: a Skill belongs to an organization, and the organization is the
signed-in account's. A request with no session is refused by the account
service, and a request whose session is expired or revoked is refused the
same way -- there is no anonymous reading of a library, because there is no
organization an anonymous reader could be reading.

**The organization is never a parameter.** It is read from the session, so a
caller cannot ask for another organization's library by naming it.
"""

from __future__ import annotations

from typing import Annotated, cast

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel, Field

from labcairn.accounts.service import AccountRefusedError, CurrentAccount
from labcairn.api.accounts_routes import signed_in
from labcairn.api.request_context import context as _context
from labcairn.application.context import ApplicationContext
from labcairn.application.skill_consent import (
    SkillConsent,
    record_consent,
    withdraw_consent,
)
from labcairn.application.skill_library import (
    RoundSkillSelection,
    SkillDetail,
    SkillDownload,
    SkillSummary,
    SkillVersionEntry,
    archive_skill,
    clear_round_skill,
    distil_skill,
    list_skill_versions,
    list_skills,
    publish_skill,
    read_skill,
    read_skill_download,
    select_round_skill,
)
from labcairn.skill_library.models import MAX_SKILL_SUMMARY

router = APIRouter(tags=["skills"])


class DistilSkillBody(BaseModel):
    """What a distillation is asked for: a role pseudonym and the papers."""

    display_name: str = Field(min_length=1, max_length=64)
    project_ids: list[str] = Field(min_length=1)
    #: Empty means every version of every named project.
    version_ids: list[str] = Field(default_factory=list)
    #: The operator's note about this version, when they typed one. Content,
    #: not a label: the version history draws it verbatim.
    summary: str | None = Field(default=None, max_length=MAX_SKILL_SUMMARY)


class ConsentBody(BaseModel):
    """The mentor's consent, as the operator records it.

    **Roles, a day, ids and a digest.** No field holds a sentence or a
    person's name; the signed form stays outside the repository and the
    ``storage_ref`` says where the operator keeps it.
    """

    consent_record_id: str = Field(min_length=1, max_length=128)
    mentor_role_label: str = Field(min_length=1, max_length=64)
    scope: str = Field(min_length=1, max_length=32)
    #: The day the mentor signed, ``YYYY-MM-DD``.
    date: str = Field(min_length=10, max_length=10)
    recorded_by: str = Field(min_length=1, max_length=64)
    project_ids: list[str] = Field(min_length=1)
    version_ids: list[str] = Field(min_length=1)
    signed_form_digest: str = Field(min_length=64, max_length=64)
    storage_ref: str = Field(min_length=1)


class RoundSkillBody(BaseModel):
    """The round, and the skill it selects."""

    project_id: str = Field(min_length=1)
    version_id: str = Field(min_length=1)
    skill_id: str = Field(min_length=1)


@router.get("/skills", response_model=list[SkillSummary])
def get_skills(
    context: Annotated[ApplicationContext, Depends(_context)],
    current: Annotated[CurrentAccount, Depends(signed_in)],
    include_archived: bool = False,
) -> list[SkillSummary]:
    """The signed-in organization's skills, newest version of each, by name.

    Archived rows are omitted by default; include_archived=true adds the
    newest archived row of each name so a retired record stays reachable.
    """
    return list(
        list_skills(
            context,
            organization_id=current.organization.organization_id,
            include_archived=include_archived,
        )
    )


def _skill_operator(
    request: Request,
    current: Annotated[CurrentAccount, Depends(signed_in)],
) -> CurrentAccount:
    """The signed-in account, if the deployment configured it as an operator.

    **Creation is the operator's curation, and the deployment says who that
    is.** The owner's decision of 2026-12-13 closes user-facing distillation
    for the trial: the Skills are curated by the operator and served from the
    server, and a member's part is to select one and download it. The
    addresses are read from ``LABCAIRN_SKILL_OPERATORS`` at start-up
    (:mod:`labcairn.skill_library.operators`); an unconfigured service lists
    none, so creation is closed rather than open.

    **The organization's role is not consulted.** ``owner`` is a membership
    role that says who may invite and revoke, and the decision gives curation
    to the service's operator, not to whichever account administers an
    organization. The refusal says whose capability it is, and it never names
    the configured addresses.
    """
    operators = cast(
        "frozenset[str]",
        getattr(request.app.state, "skill_operators", frozenset()),
    )
    if current.account.destination not in operators:
        raise AccountRefusedError(
            "skill_creation_operator_only",
            "creating a Skill is the operator's curation; a member selects and "
            "downloads the Skills the service provides",
            status=403,
        )
    return current


@router.post("/skills", response_model=SkillDetail, status_code=status.HTTP_201_CREATED)
def post_skill(
    context: Annotated[ApplicationContext, Depends(_context)],
    current: Annotated[CurrentAccount, Depends(_skill_operator)],
    body: DistilSkillBody,
) -> SkillDetail:
    """Distil a Skill from the marker hand in the named papers' versions.

    **It changes something, so the session token covers it, and it creates a
    style, so the operator's capability covers it too.** A skill is derived
    from material the policy and the project's grant must both permit; the
    layer asks both before it reads a row, and the operator check runs before
    the layer is entered at all.
    """
    return distil_skill(
        context,
        organization_id=current.organization.organization_id,
        display_name=body.display_name,
        project_ids=body.project_ids,
        version_ids=body.version_ids,
        distilled_by=current.account_id,
        summary=body.summary,
    )


@router.post("/skills/consents", response_model=SkillConsent, status_code=status.HTTP_201_CREATED)
def post_skill_consent(
    context: Annotated[ApplicationContext, Depends(_context)],
    current: Annotated[CurrentAccount, Depends(_skill_operator)],
    body: ConsentBody,
) -> SkillConsent:
    """Record one mentor's consent, as the operator read it from the form.

    **The organisation is the session's, and the operator's capability
    covers the write.** A consent is the operator's record, not a member's;
    the member never sees it and never writes one.
    """
    return record_consent(
        context,
        organization_id=current.organization.organization_id,
        consent_record_id=body.consent_record_id,
        mentor_role_label=body.mentor_role_label,
        scope=body.scope,
        date=body.date,
        recorded_by=body.recorded_by,
        project_ids=body.project_ids,
        version_ids=body.version_ids,
        signed_form_digest=body.signed_form_digest,
        storage_ref=body.storage_ref,
    )


@router.post("/skills/consents/{consent_record_id}/withdraw", response_model=SkillConsent)
def post_skill_consent_withdrawal(
    context: Annotated[ApplicationContext, Depends(_context)],
    current: Annotated[CurrentAccount, Depends(_skill_operator)],
    consent_record_id: str,
) -> SkillConsent:
    """Record the mentor's withdrawal, and retire what was derived under it.

    A withdrawal is an event with an effect: every version distilled under
    this consent that is not already archived is archived in the same write.
    """
    return withdraw_consent(
        context,
        organization_id=current.organization.organization_id,
        consent_record_id=consent_record_id,
    )


@router.post("/skills/{skill_id}/publish", response_model=SkillDetail)
def post_skill_publish(
    context: Annotated[ApplicationContext, Depends(_context)],
    current: Annotated[CurrentAccount, Depends(_skill_operator)],
    skill_id: str,
) -> SkillDetail:
    """Publish a draft, so the organization's members may list and select it.

    **The verification is the curator's, and this is its record.** A
    distillation lands in draft; publishing is the moment a person compared
    the counts and the provenance with the batch's manifest and accepted
    them.
    """
    return publish_skill(
        context,
        skill_id=skill_id,
        organization_id=current.organization.organization_id,
        published_by=current.account_id,
    )


@router.get("/skills/{skill_id}", response_model=SkillDetail)
def get_skill(
    context: Annotated[ApplicationContext, Depends(_context)],
    current: Annotated[CurrentAccount, Depends(signed_in)],
    skill_id: str,
) -> SkillDetail:
    """One skill in full: its style counts, its provenance, its prompt lines.

    A skill of another organization is answered as one that is not there.
    """
    return read_skill(
        context, skill_id=skill_id, organization_id=current.organization.organization_id
    )


@router.get("/skills/{skill_id}/versions", response_model=list[SkillVersionEntry])
def get_skill_versions(
    context: Annotated[ApplicationContext, Depends(_context)],
    current: Annotated[CurrentAccount, Depends(signed_in)],
    skill_id: str,
) -> list[SkillVersionEntry]:
    """Every version of the style the id belongs to, newest first.

    **The organization is the session's, and the actor is a role.** A skill
    of another organization is answered as one that is not there, exactly as
    the detail is; each entry names its distiller's membership role
    (``owner``/``member``), never the person's name.
    """
    return list(
        list_skill_versions(
            context, skill_id=skill_id, organization_id=current.organization.organization_id
        )
    )


@router.get(
    "/skills/{skill_id}/download",
    response_model=SkillDownload,
    response_class=Response,
    responses={
        # The route answers bytes, so the 200 is declared with its model
        # here: a route whose response class is ``Response`` gets no schema
        # of its own, and a file with no schema in the contract is a file a
        # client has to guess the shape of.
        status.HTTP_200_OK: {"model": SkillDownload},
    },
)
def get_skill_download(
    context: Annotated[ApplicationContext, Depends(_context)],
    current: Annotated[CurrentAccount, Depends(signed_in)],
    skill_id: str,
) -> Response:
    """One skill as a file: the portable document, named after the skill.

    **The answer is an attachment, and the name is the service's.** The body
    is the JSON document :mod:`labcairn.api.typescript` is generated from, so
    the content type is declared rather than sniffed from a name; the
    ``Content-Disposition`` header is what a browser saves it under, and the
    page reads the same name instead of inventing one. ``<role>-v<version>``
    is the name because two versions of one role are two files.

    **The organization is the session's, exactly as the detail's.** A skill
    of another organization is answered as one that is not there. Archiving
    does not take a skill out of the library's downloads: the record and its
    provenance stay, and the file is what a reader came for.

    **The bytes are the contract's, and the header says so.** A plain
    ``Response`` rather than a file on disk: there is no file to point at,
    and the middleware's ``nosniff`` and ``no-store`` pair is exactly what a
    document carrying prompt lines should be served with.
    """
    document = read_skill_download(
        context, skill_id=skill_id, organization_id=current.organization.organization_id
    )
    named = f"{document.skill.display_name}-v{document.skill.version}.skill.json"
    return Response(
        content=document.model_dump_json(),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{named}"'},
    )


@router.post("/skills/{skill_id}/archive", response_model=SkillDetail)
def post_skill_archive(
    context: Annotated[ApplicationContext, Depends(_context)],
    current: Annotated[CurrentAccount, Depends(signed_in)],
    skill_id: str,
) -> SkillDetail:
    """Retire a skill from selection. The record and its provenance stay."""
    return archive_skill(
        context,
        skill_id=skill_id,
        organization_id=current.organization.organization_id,
        archived_by=current.account_id,
    )


@router.put("/review/round/skill", response_model=RoundSkillSelection)
def put_round_skill(
    context: Annotated[ApplicationContext, Depends(_context)],
    current: Annotated[CurrentAccount, Depends(signed_in)],
    body: RoundSkillBody,
) -> RoundSkillSelection:
    """Select a skill for one round, replacing whatever that round selected."""
    return select_round_skill(
        context,
        project_id=body.project_id,
        version_id=body.version_id,
        skill_id=body.skill_id,
        organization_id=current.organization.organization_id,
        selected_by=current.account.account_id,
    )


@router.delete("/review/round/skill", status_code=status.HTTP_204_NO_CONTENT)
def delete_round_skill(
    context: Annotated[ApplicationContext, Depends(_context)],
    current: Annotated[CurrentAccount, Depends(signed_in)],
    project_id: str,
    version_id: str,
) -> Response:
    """Remove the round's selection, if the signed-in organization made it."""
    clear_round_skill(
        context,
        project_id=project_id,
        version_id=version_id,
        organization_id=current.organization.organization_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
