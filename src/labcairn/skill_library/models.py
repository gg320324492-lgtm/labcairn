"""The Skills library's tables.

**What a Skill is here.** A revision *style* distilled from papers a mentor
marked up: the kinds of edits they make, their phrasing moves, the decisions
recorded on their feedback. Not a person's raw material, and not a person's
name. The row carries an organization, a role pseudonym, a version, a status
and counts; the style summary itself is three child tables of counts over
closed vocabularies.

**Why the style's summary is not one text column.** "Structured fields, not
prose" is a rule about what may be stored, and a schema can hold that rule or
leave it to every caller. Here it is held by the schema: no column holds a
sentence of the manuscript. The free-text columns are ids, a bounded display
name the service shapes as a role pseudonym, and closed vocabularies the
constraints below check. A profile is a claim about counts, and a count is an
integer.

**The one note column, and why it is not a hole in that rule.**
``skills.summary`` is the operator's own note about a version — the sentence
the version history draws beside the version chip. It is **not** the style's
summary and it is never derived from the chain: the distillation route
accepts it from the operator and a caller that names none records none. The
column is bounded at :data:`MAX_SKILL_SUMMARY` characters, and the check
constraint below holds that bound in the schema rather than in every writer.

**A version is a row, and a row is never rewritten.** Distilling again under
a name an organization already uses adds the next version beside the first;
a round that selected version 1 keeps the summary it selected. Only
``status`` and ``archived_at`` ever change, and they change together.

**Provenance is one row per source row.** ``skill_sources`` names the chain
row each count came from — a feedback event, a tracked change, a decision or
an applied edit — by the chain's own id. The id is an address; the words
behind it stay in the chain, where the material rules already govern them.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from labcairn.db.base import Base
from labcairn.db.models import UtcDateTime
from labcairn.skill_library.style import (
    DECISION_PATTERNS,
    EDIT_KINDS,
    PHRASING_MOVES,
)

#: The three states a skill is in. **A distillation lands in ``draft``**:
#: its provenance rows are its evidence, but publishing is the curator's
#: verification, and a member must not select or list a style nobody has
#: verified yet. ``active`` is a published version, and ``archived`` retires
#: a style from selection and keeps the record.
SKILL_STATUSES: tuple[str, ...] = ("draft", "active", "archived")

#: The one thing a mentor's consent can cover today. A closed vocabulary,
#: and the schema holds it rather than leaving the rule to every caller.
CONSENT_SCOPES: tuple[str, ...] = ("style_distillation",)

#: The longest note a version may carry. The column and the schema's check
#: hold the same bound; the application layer refuses anything longer rather
#: than letting SQLite store it and a reader discover the difference.
MAX_SKILL_SUMMARY: int = 500

#: The kinds of chain row a skill's provenance can name.
SKILL_SOURCE_KINDS: tuple[str, ...] = (
    "feedback_event",
    "revision_event",
    "decision",
    "edit_action",
)


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(value) for value in values)})"


class SkillRow(Base):
    """One version of one skill, owned by one organization."""

    __tablename__ = "skills"
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "display_name",
            "version",
            name="uq_skills_organization_id_display_name_version",
        ),
        CheckConstraint(_in("status", SKILL_STATUSES), name="ck_skills_status_is_known"),
        CheckConstraint("version >= 1", name="ck_skills_version_is_positive"),
        CheckConstraint("length(display_name) > 0", name="ck_skills_display_name_present"),
        # **A skill holds at least one tracked change**, and the schema says
        # so rather than leaving it to the service: the refusal for a source
        # with no marker hand would otherwise be a rule a later writer could
        # forget.
        CheckConstraint(
            "revision_event_count >= 1 AND feedback_event_count >= 0 "
            "AND decision_count >= 0 AND edit_action_count >= 0 "
            "AND source_project_count >= 1 AND source_version_count >= 1 "
            "AND unplaced_change_count >= 0",
            name="ck_skills_counts_are_sound",
        ),
        CheckConstraint(
            "(status = 'archived') = (archived_at IS NOT NULL)",
            name="ck_skills_archived_at_matches_status",
        ),
        # **The actor is part of the record.** The owner decided on
        # 2026-12-10 that any member of an organization may distil and
        # archive, and that the record says who did it: a permissive rule
        # without an actor is an anonymous one, and a later reader could not
        # tell a member's distillation from a bug's.
        CheckConstraint(
            "(status = 'archived') = (archived_by IS NOT NULL)",
            name="ck_skills_archived_by_matches_status",
        ),
        CheckConstraint(
            "length(distilled_by) > 0",
            name="ck_skills_distilled_by_present",
        ),
        CheckConstraint(
            f"summary IS NULL OR length(summary) <= {MAX_SKILL_SUMMARY}",
            name="ck_skills_summary_bounded",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    #: The id that crosses a module boundary and is cited by a round.
    skill_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    organization_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("organizations.organization_id"),
        nullable=False,
        index=True,
    )
    #: A role pseudonym such as ``advisor-2``. The service shapes it; a
    #: person's name is refused before it reaches this column.
    display_name: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    #: The operator's note recorded beside this version, or ``NULL`` when
    #: none was typed. **Not the style's summary** -- the profile is the
    #: three child tables -- and never written from the chain: the
    #: distillation's caller records it, and a caller that names none
    #: records none.
    summary: Mapped[str | None] = mapped_column(String(MAX_SKILL_SUMMARY), nullable=True)
    #: The consent this version was distilled under, if the store recorded
    #: one. The library is served from the deployment, and the mentor's
    #: consent is the operator's record; the id is what a withdrawal follows
    #: to the versions derived under it. A version distilled before consent
    #: was enforced holds ``NULL`` rather than an invented id.
    consent_record_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: The account whose verification published the draft, and the moment.
    #: Present exactly when a draft has been published by this revision's
    #: rule; a row that was written ``active`` before the draft state existed
    #: holds ``NULL``, because no publisher can be invented for it.
    published_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    #: The account that distilled this version. Any member of the
    #: organization may; the column is how the record says which one.
    distilled_by: Mapped[str] = mapped_column(Text, nullable=False)
    #: The account that archived it, present exactly when it is archived.
    #: A second archive call is idempotent and does not rewrite this.
    archived_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: Distinct projects and versions the sources sit in.
    source_project_count: Mapped[int] = mapped_column(Integer, nullable=False)
    source_version_count: Mapped[int] = mapped_column(Integer, nullable=False)
    #: The four input families, each counted once.
    feedback_event_count: Mapped[int] = mapped_column(Integer, nullable=False)
    revision_event_count: Mapped[int] = mapped_column(Integer, nullable=False)
    decision_count: Mapped[int] = mapped_column(Integer, nullable=False)
    edit_action_count: Mapped[int] = mapped_column(Integer, nullable=False)
    #: Counted changes the reader could not place in a paragraph. They are in
    #: the edit kinds and in no paragraph's move, and the summary says how
    #: many rather than letting the two totals disagree unexplained.
    unplaced_change_count: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    archived_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)


class SkillEditKindRow(Base):
    """How many of the marker's tracked changes were of one kind."""

    __tablename__ = "skill_edit_kinds"
    __table_args__ = (
        UniqueConstraint("skill_id", "kind", name="uq_skill_edit_kinds_skill_id_kind"),
        CheckConstraint(_in("kind", EDIT_KINDS), name="ck_skill_edit_kinds_kind_is_known"),
        CheckConstraint("event_count >= 1", name="ck_skill_edit_kinds_count_is_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    skill_id: Mapped[str] = mapped_column(
        Text, ForeignKey("skills.skill_id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    event_count: Mapped[int] = mapped_column(Integer, nullable=False)


class SkillPhrasingMoveRow(Base):
    """How many paragraphs the marker touched showed one move."""

    __tablename__ = "skill_phrasing_moves"
    __table_args__ = (
        UniqueConstraint("skill_id", "move", name="uq_skill_phrasing_moves_skill_id_move"),
        CheckConstraint(_in("move", PHRASING_MOVES), name="ck_skill_phrasing_moves_move_is_known"),
        CheckConstraint("paragraph_count >= 1", name="ck_skill_phrasing_moves_count_is_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    skill_id: Mapped[str] = mapped_column(
        Text, ForeignKey("skills.skill_id", ondelete="CASCADE"), nullable=False, index=True
    )
    move: Mapped[str] = mapped_column(String(16), nullable=False)
    paragraph_count: Mapped[int] = mapped_column(Integer, nullable=False)


class SkillDecisionPatternRow(Base):
    """How many pieces of the marker's feedback were decided one way."""

    __tablename__ = "skill_decision_patterns"
    __table_args__ = (
        UniqueConstraint("skill_id", "pattern", name="uq_skill_decision_patterns_skill_id_pattern"),
        CheckConstraint(
            _in("pattern", DECISION_PATTERNS),
            name="ck_skill_decision_patterns_pattern_is_known",
        ),
        CheckConstraint("feedback_count >= 1", name="ck_skill_decision_patterns_count_is_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    skill_id: Mapped[str] = mapped_column(
        Text, ForeignKey("skills.skill_id", ondelete="CASCADE"), nullable=False, index=True
    )
    pattern: Mapped[str] = mapped_column(String(32), nullable=False)
    feedback_count: Mapped[int] = mapped_column(Integer, nullable=False)


class SkillSourceRow(Base):
    """One chain row a skill's counts came from.

    **An address, and not a copy.** ``source_id`` is the chain's own id for a
    feedback event, a tracked change, a decision or an applied edit. What that
    row says stays in the chain's tables, under the material rules that
    already govern them; the skill keeps the id so a reader can go and look.
    """

    __tablename__ = "skill_sources"
    __table_args__ = (
        UniqueConstraint(
            "skill_id",
            "source_kind",
            "source_id",
            name="uq_skill_sources_skill_id_source_kind_source_id",
        ),
        CheckConstraint(
            _in("source_kind", SKILL_SOURCE_KINDS), name="ck_skill_sources_kind_is_known"
        ),
        CheckConstraint("length(source_id) > 0", name="ck_skill_sources_source_id_present"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    skill_id: Mapped[str] = mapped_column(
        Text, ForeignKey("skills.skill_id", ondelete="CASCADE"), nullable=False
    )
    source_kind: Mapped[str] = mapped_column(String(16), nullable=False)
    source_id: Mapped[str] = mapped_column(Text, nullable=False)


Index("ix_skill_sources_skill_id", SkillSourceRow.skill_id)


class RoundSkillSelectionRow(Base):
    """The skill one round selected.

    **A round is a project and a version**, and it selects at most one skill:
    the unique pair below is the whole of that rule. The selection names the
    ``skill_id`` — one version of one skill — so what a round selected is
    still true after the skill's organization distils the next version.

    ``organization_id`` and ``selected_by`` say whose selection it was: the
    organization that owns the skill, and the account of that organization
    that made it. A person's name is neither.
    """

    __tablename__ = "round_skill_selections"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "version_id", name="uq_round_skill_selections_project_id_version_id"
        ),
        CheckConstraint(
            "length(project_id) > 0 AND length(version_id) > 0",
            name="ck_round_skill_selections_ids_present",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[str] = mapped_column(
        Text, ForeignKey("paper_projects.project_id", ondelete="CASCADE"), nullable=False
    )
    version_id: Mapped[str] = mapped_column(
        Text, ForeignKey("paper_versions.version_id", ondelete="CASCADE"), nullable=False
    )
    skill_id: Mapped[str] = mapped_column(
        Text, ForeignKey("skills.skill_id"), nullable=False, index=True
    )
    organization_id: Mapped[str] = mapped_column(
        Text, ForeignKey("organizations.organization_id"), nullable=False
    )
    selected_by: Mapped[str] = mapped_column(Text, nullable=False)
    selected_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)


class SkillConsentRow(Base):
    """One mentor's recorded consent to distil a style from named versions.

    **The record is the operator's, and it carries roles, not names.** A
    mentor's signed form holds their name and signature and is kept outside
    the repository with the material; this row holds the role label, the
    scope, the day it was signed, the exact projects and versions it covers,
    the digest of the signed form and the operator's own reference to where
    the form lives. There is no column a person's name could be written into.

    **A version not named is not covered.** The lists are the consent's whole
    scope: a distillation over a version the list does not hold is refused,
    and a later batch over new versions is a new consent.

    **Withdrawal is a moment, not a deletion.** ``withdrawn_at`` records when
    the mentor withdrew, and the record stays. The versions derived under it
    are retired from selection in the same write.
    """

    __tablename__ = "skill_consents"
    __table_args__ = (
        CheckConstraint(_in("scope", CONSENT_SCOPES), name="ck_skill_consents_scope_is_known"),
        CheckConstraint(
            "length(consent_record_id) > 0 AND length(mentor_role_label) > 0 "
            "AND length(recorded_by) > 0",
            name="ck_skill_consents_labels_present",
        ),
        CheckConstraint("length(signed_on) = 10", name="ck_skill_consents_signed_on_is_a_day"),
        CheckConstraint(
            "length(signed_form_digest) = 64",
            name="ck_skill_consents_digest_is_sha256",
        ),
        CheckConstraint("length(storage_ref) > 0", name="ck_skill_consents_storage_ref_present"),
        CheckConstraint(
            "length(project_ids) > 2 AND length(version_ids) > 2",
            name="ck_skill_consents_lists_present",
        ),
    )

    #: The record is the organization's, so its id is unique within one only.
    organization_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("organizations.organization_id"),
        primary_key=True,
    )
    consent_record_id: Mapped[str] = mapped_column(Text, primary_key=True)
    #: A role label such as ``mentor-a``. Never a person's name.
    mentor_role_label: Mapped[str] = mapped_column(String(64), nullable=False)
    scope: Mapped[str] = mapped_column(String(32), nullable=False)
    #: The day the mentor signed, ``YYYY-MM-DD``. The runbook's ``date``.
    signed_on: Mapped[str] = mapped_column(String(10), nullable=False)
    #: The curator's role label. Never a name.
    recorded_by: Mapped[str] = mapped_column(String(64), nullable=False)
    #: The covered ids, as a JSON array of strings. Addresses only.
    project_ids: Mapped[str] = mapped_column(Text, nullable=False)
    version_ids: Mapped[str] = mapped_column(Text, nullable=False)
    signed_form_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    #: Where the operator keeps the signed form. Outside the repository.
    storage_ref: Mapped[str] = mapped_column(Text, nullable=False)
    withdrawn_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
