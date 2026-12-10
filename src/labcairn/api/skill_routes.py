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

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel, Field

from labcairn.accounts.service import CurrentAccount
from labcairn.api.accounts_routes import signed_in
from labcairn.api.request_context import context as _context
from labcairn.application.context import ApplicationContext
from labcairn.application.skill_library import (
    RoundSkillSelection,
    SkillDetail,
    SkillSummary,
    archive_skill,
    clear_round_skill,
    distil_skill,
    list_skills,
    read_skill,
    select_round_skill,
)

router = APIRouter(tags=["skills"])


class DistilSkillBody(BaseModel):
    """What a distillation is asked for: a role pseudonym and the papers."""

    display_name: str = Field(min_length=1, max_length=64)
    project_ids: list[str] = Field(min_length=1)
    #: Empty means every version of every named project.
    version_ids: list[str] = Field(default_factory=list)


class RoundSkillBody(BaseModel):
    """The round, and the skill it selects."""

    project_id: str = Field(min_length=1)
    version_id: str = Field(min_length=1)
    skill_id: str = Field(min_length=1)


@router.get("/skills", response_model=list[SkillSummary])
def get_skills(
    context: Annotated[ApplicationContext, Depends(_context)],
    current: Annotated[CurrentAccount, Depends(signed_in)],
) -> list[SkillSummary]:
    """The signed-in organization's skills, newest version of each, by name."""
    return list(list_skills(context, organization_id=current.organization.organization_id))


@router.post("/skills", response_model=SkillDetail, status_code=status.HTTP_201_CREATED)
def post_skill(
    context: Annotated[ApplicationContext, Depends(_context)],
    current: Annotated[CurrentAccount, Depends(signed_in)],
    body: DistilSkillBody,
) -> SkillDetail:
    """Distil a Skill from the marker hand in the named papers' versions.

    **It changes something, so the session token covers it.** A skill is
    derived from material the policy and the project's grant must both
    permit; the layer asks both before it reads a row.
    """
    return distil_skill(
        context,
        organization_id=current.organization.organization_id,
        display_name=body.display_name,
        project_ids=body.project_ids,
        version_ids=body.version_ids,
        distilled_by=current.account_id,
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
