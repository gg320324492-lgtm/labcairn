"""The mentor's consent: recorded by the operator, held and checked by the service.

**Why the service holds it at all.** The owner's decision of 2026-12-13 gives
Skill curation to the operator and keeps the mentor's consent rule over that
curation. The runbook (``docs/plans/skill-curation-runbook-2026-12-14.md``
§5) said the gate was the curator's and the only place it was written; this
module is the service's half, so a distillation over versions no consent
covers is refused rather than trusted to somebody's memory.

**What a record is.** One row per mentor hand, naming a role label and never
a person's name: the scope (one value today), the day the mentor signed, the
curator's own role label, the exact project ids and version ids covered, the
digest of the signed form and the operator's reference to where that form is
kept. The form itself stays outside the repository, with the material.

**What it checks.** A version not named is not covered. A consent names the
exact versions its mentor marked up, so a distillation whose resolved version
set is not a subset of one active record's list is refused, even when the
project ids match.

**Withdrawal is a moment and it has an effect.** Recording when the mentor
withdrew keeps the record; the versions derived under it are retired from
selection in the same write, because a style the mentor no longer allows must
not stay selectable under a consent that no longer holds.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from datetime import UTC, date, datetime
from typing import Final

from sqlalchemy import select
from sqlalchemy.orm import Session

from labcairn.accounts.models import OrganizationRow
from labcairn.application.context import ApplicationContext
from labcairn.application.models import Result
from labcairn.application.refusal import skill_refused
from labcairn.db.models import PaperVersionRow
from labcairn.papers.chain import project_row
from labcairn.skill_library.models import CONSENT_SCOPES, SkillConsentRow, SkillRow
from labcairn.skill_library.refusals import SkillRefusal
from labcairn.skill_library.roles import is_role_label

_DATE_PATTERN: Final = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DIGEST_PATTERN: Final = re.compile(r"^[0-9a-f]{64}$")


class SkillConsent(Result):
    """One consent record as the service holds it.

    **Addresses, labels and a day.** The ids say what was signed for; the
    role labels say who in a role, never by name; the digest says which bytes
    were signed and the storage reference says where the operator keeps them.
    """

    consent_record_id: str
    organization_id: str
    mentor_role_label: str
    scope: str
    date: str
    recorded_by: str
    project_ids: tuple[str, ...]
    version_ids: tuple[str, ...]
    signed_form_digest: str
    storage_ref: str
    withdrawn_at: datetime | None
    created_at: datetime


def record_consent(
    context: ApplicationContext,
    *,
    organization_id: str,
    consent_record_id: str,
    mentor_role_label: str,
    scope: str,
    date: str,
    recorded_by: str,
    project_ids: Sequence[str],
    version_ids: Sequence[str],
    signed_form_digest: str,
    storage_ref: str,
    now: datetime | None = None,
) -> SkillConsent:
    """Record one mentor's consent, after checking what it can check.

    The record is an event: an id already recorded is refused rather than
    rewritten, because a renewal is a new record with its own day and id.

    :raises ApplicationRefusedError: a field is missing or malformed, the
        organization, a project or a version is not held, or the id is
        already recorded.
    """
    session = context.store.session
    moment = now if now is not None else datetime.now(UTC)
    _the_organization(session, organization_id)
    record_id = _non_empty(consent_record_id, "consent_record_id")
    mentor = _role_label(mentor_role_label, "mentor_role_label")
    curator = _role_label(recorded_by, "recorded_by")
    if scope not in CONSENT_SCOPES:
        raise skill_refused(
            SkillRefusal.SKILL_CONSENT_INVALID,
            f"{scope!r} is not a scope this consent can cover. The vocabulary is "
            f"{list(CONSENT_SCOPES)!r}.",
        )
    signed_on = _the_date(date)
    digest = _the_digest(signed_form_digest)
    reference = _non_empty(storage_ref, "storage_ref")
    projects = _the_ids(project_ids, "project_ids")
    versions = _the_ids(version_ids, "version_ids")
    for project_id in projects:
        if project_row(session, project_id) is None:
            raise skill_refused(
                SkillRefusal.SKILL_CONSENT_INVALID,
                f"the store holds no paper project with the id {project_id!r}. A "
                "consent to distil a style from a manuscript nobody holds is a "
                "consent about nothing.",
            )
    _require_versions_belong(session, projects, versions)
    if session.get(SkillConsentRow, (organization_id, record_id)) is not None:
        raise skill_refused(
            SkillRefusal.SKILL_CONSENT_DUPLICATE,
            f"a consent with the id {record_id!r} is already recorded for this "
            "organization. A record is an event and is not rewritten; a renewal "
            "is a new record with its own id.",
        )
    row = SkillConsentRow(
        organization_id=organization_id,
        consent_record_id=record_id,
        mentor_role_label=mentor,
        scope=scope,
        signed_on=signed_on,
        recorded_by=curator,
        project_ids=json.dumps(list(projects), separators=(",", ":")),
        version_ids=json.dumps(list(versions), separators=(",", ":")),
        signed_form_digest=digest,
        storage_ref=reference,
        withdrawn_at=None,
        created_at=moment,
    )
    session.add(row)
    session.commit()
    return _the_consent(row)


def withdraw_consent(
    context: ApplicationContext,
    *,
    organization_id: str,
    consent_record_id: str,
    now: datetime | None = None,
) -> SkillConsent:
    """Record the mentor's withdrawal and retire what was derived under it.

    **The withdrawal is stamped once.** A second call is idempotent and does
    not move the moment the mentor withdrew.

    **What it retires.** Every version distilled under this consent that is
    not already archived is archived in the same write: a style the mentor no
    longer allows must not stay selectable under a consent that no longer
    holds. The actor recorded is the consent's own ``recorded_by`` role label,
    because the retirement is the record's effect and no account performed it.

    :raises ApplicationRefusedError: the organization holds no such consent.
    """
    session = context.store.session
    moment = now if now is not None else datetime.now(UTC)
    row = session.get(SkillConsentRow, (organization_id, consent_record_id))
    if row is None:
        raise skill_refused(
            SkillRefusal.SKILL_CONSENT_NOT_FOUND,
            f"the organization holds no consent with the id {consent_record_id!r}.",
        )
    if row.withdrawn_at is None:
        row.withdrawn_at = moment
        derived = session.scalars(
            select(SkillRow).where(
                SkillRow.organization_id == organization_id,
                SkillRow.consent_record_id == consent_record_id,
                SkillRow.status != "archived",
            )
        ).all()
        for skill in derived:
            skill.status = "archived"
            skill.archived_at = moment
            skill.archived_by = row.recorded_by
        session.commit()
    return _the_consent(row)


def require_consent(
    session: Session,
    *,
    organization_id: str,
    mentor_role_label: str,
    project_ids: Sequence[str],
    version_ids: Sequence[str],
) -> SkillConsentRow:
    """The active consent that covers this batch, or the refusal that none does.

    **Coverage is subset, and the version list is the exact list.** The
    mentor's consent names the versions they marked up; a distillation whose
    resolved set holds one more version is reading a version the mentor did
    not sign for, and that is the refusal.

    :raises ApplicationRefusedError: no active consent covers the batch.
    """
    wanted_projects = frozenset(project_ids)
    wanted_versions = frozenset(version_ids)
    rows = session.scalars(
        select(SkillConsentRow).where(
            SkillConsentRow.organization_id == organization_id,
            SkillConsentRow.mentor_role_label == mentor_role_label,
            SkillConsentRow.scope == "style_distillation",
            SkillConsentRow.withdrawn_at.is_(None),
        )
    ).all()
    for row in rows:
        if wanted_projects <= frozenset(json.loads(row.project_ids)) and wanted_versions <= (
            frozenset(json.loads(row.version_ids))
        ):
            return row
    raise skill_refused(
        SkillRefusal.SKILL_CONSENT_REQUIRED,
        "no recorded consent covers this distillation. The mentor's consent is "
        f"recorded for the role {mentor_role_label!r} over the exact versions the "
        f"batch reads (projects {sorted(wanted_projects)!r}, versions "
        f"{sorted(wanted_versions)!r}), and a batch no consent covers does not "
        "reach the distillation.",
    )


def _the_organization(session: Session, organization_id: str) -> OrganizationRow:
    row = session.scalar(
        select(OrganizationRow).where(OrganizationRow.organization_id == organization_id)
    )
    if row is None:
        raise skill_refused(
            SkillRefusal.ORGANIZATION_NOT_FOUND,
            f"the store holds no organization with the id {organization_id!r}.",
        )
    return row


def _require_versions_belong(
    session: Session, project_ids: Sequence[str], version_ids: Sequence[str]
) -> None:
    held = {
        row.version_id: row.project_id
        for row in session.scalars(
            select(PaperVersionRow).where(PaperVersionRow.version_id.in_(tuple(version_ids)))
        ).all()
    }
    for version_id in version_ids:
        project_id = held.get(version_id)
        if project_id is None or project_id not in project_ids:
            raise skill_refused(
                SkillRefusal.SKILL_CONSENT_VERSION_NOT_IN_PROJECT,
                f"the consent names the version {version_id!r}, and the projects "
                f"{list(project_ids)!r} do not hold it. A version not named is not "
                "covered, and a version nobody holds is not one the mentor could "
                "have signed for.",
            )


def _the_consent(row: SkillConsentRow) -> SkillConsent:
    return SkillConsent(
        consent_record_id=row.consent_record_id,
        organization_id=row.organization_id,
        mentor_role_label=row.mentor_role_label,
        scope=row.scope,
        date=row.signed_on,
        recorded_by=row.recorded_by,
        project_ids=tuple(json.loads(row.project_ids)),
        version_ids=tuple(json.loads(row.version_ids)),
        signed_form_digest=row.signed_form_digest,
        storage_ref=row.storage_ref,
        withdrawn_at=row.withdrawn_at,
        created_at=row.created_at,
    )


def _non_empty(value: str, field: str) -> str:
    text = (value or "").strip()
    if not text:
        raise skill_refused(
            SkillRefusal.SKILL_CONSENT_INVALID,
            f"the consent field {field!r} is required and was blank.",
        )
    return text


def _role_label(value: str, field: str) -> str:
    text = _non_empty(value, field)
    if not is_role_label(text):
        raise skill_refused(
            SkillRefusal.SKILL_CONSENT_INVALID,
            f"{text!r} is not a role label for {field!r}. A consent names a role "
            "such as 'mentor-a', never a person's name.",
        )
    return text


def _the_date(value: str) -> str:
    text = _non_empty(value, "date")
    if not _DATE_PATTERN.match(text):
        raise skill_refused(
            SkillRefusal.SKILL_CONSENT_INVALID,
            f"{text!r} is not a day. The record's date is the day the mentor "
            "signed, written YYYY-MM-DD.",
        )
    try:
        date.fromisoformat(text)
    except ValueError as error:
        raise skill_refused(
            SkillRefusal.SKILL_CONSENT_INVALID,
            f"{text!r} is not a calendar day: {error}.",
        ) from error
    return text


def _the_digest(value: str) -> str:
    text = _non_empty(value, "signed_form_digest")
    if not _DIGEST_PATTERN.match(text):
        raise skill_refused(
            SkillRefusal.SKILL_CONSENT_INVALID,
            "the signed form's digest is a SHA-256 as 64 lowercase hexadecimal "
            f"characters, and {text!r} is not one.",
        )
    return text


def _the_ids(values: Sequence[str], field: str) -> tuple[str, ...]:
    ids = tuple(dict.fromkeys(value.strip() for value in values if value.strip()))
    if not ids:
        raise skill_refused(
            SkillRefusal.SKILL_CONSENT_INVALID,
            f"the consent field {field!r} names no id, and a consent that covers "
            "nothing is not a consent.",
        )
    return ids
