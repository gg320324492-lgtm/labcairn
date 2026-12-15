"""The Skills library's own reasons for refusing.

**Why the vocabulary lives below the application layer.** The library's
operations raise :class:`~labcairn.application.refusal.ApplicationRefusedError`
and the layer's table names the reason; the operations and the table both
import this module, so putting it inside the operations would make the import
run in a circle. It is the arrangement
:mod:`labcairn.guidance.refusals` and :mod:`labcairn.papers.chain` already use.

**One reason for "not there" and "not yours".** A skill another organization
holds is answered exactly as a skill nobody holds is. A caller that could tell
the two apart by the refusal could learn which opaque ids exist, and the
library's whole visibility rule is that an organization's styles are not
another organization's business.
"""

from __future__ import annotations

from enum import StrEnum


class SkillRefusal(StrEnum):
    """Why a Skills library operation refused."""

    #: The store holds no skill with this id **for the organization asking**.
    #: An archived skill is still found; a skill of another organization is
    #: not, and the two are deliberately the same answer.
    SKILL_NOT_FOUND = "skill_not_found"
    #: The organization named is not one the store holds.
    ORGANIZATION_NOT_FOUND = "organization_not_found"
    #: The display name is not shaped like a role pseudonym. The library
    #: stores what a style is called, and a person's name is not a role.
    SKILL_NAME_NOT_A_ROLE = "skill_name_not_a_role"
    #: The note offered beside a version is longer than the column, or holds
    #: something that is not a single line. The note is the operator's own
    #: sentence and stays bounded; a refused note is not silently truncated.
    SKILL_SUMMARY_INVALID = "skill_summary_invalid"
    #: A version was named that the project does not hold.
    SKILL_VERSION_NOT_IN_PROJECT = "skill_version_not_in_project"
    #: A version's material is not in the ledger, so there is nothing whose
    #: permission could be asked.
    SKILL_MATERIAL_NOT_FOUND = "skill_material_not_found"
    #: The marker's hand left no tracked change in the versions named, so
    #: there is no style to distil. A skill without a source is not a skill.
    SKILL_WITHOUT_SOURCE = "skill_without_source"
    #: The skill exists and is archived, and an archived skill is not
    #: selected. The record stays for its provenance.
    SKILL_NOT_ACTIVE = "skill_not_active"
    #: The round named holds no selection to clear.
    SKILL_SELECTION_NOT_FOUND = "skill_selection_not_found"
    #: A distillation was asked for over versions no consent covers. The
    #: mentor's consent is recorded before the first read of a chain, and a
    #: batch no consent covers does not reach the distillation.
    SKILL_CONSENT_REQUIRED = "skill_consent_required"
    #: No consent carries the id the operator named.
    SKILL_CONSENT_NOT_FOUND = "skill_consent_not_found"
    #: A consent with this id is already recorded. A record is an event and
    #: is not rewritten; a renewal is a new record with its own id.
    SKILL_CONSENT_DUPLICATE = "skill_consent_duplicate"
    #: A consent field is missing, malformed or outside its vocabulary.
    SKILL_CONSENT_INVALID = "skill_consent_invalid"
    #: The consent names a version one of its named projects does not hold.
    #: A version not named is not covered, and a version nobody holds is not
    #: a version the mentor could have signed for.
    SKILL_CONSENT_VERSION_NOT_IN_PROJECT = "skill_consent_version_not_in_project"
    #: The Skill is not in draft, and only a draft is published. A record is
    #: not rewritten, and publishing an archived version would resurrect it.
    SKILL_NOT_DRAFT = "skill_not_draft"
    #: The document offered as a batch's manifest is not one: a section is
    #: missing, a vocabulary is not the whole vocabulary, or a field holds a
    #: value the comparison cannot use. **A comparison against a document
    #: that lost a section would report agreement with nothing**, so the
    #: manifest is refused before it becomes the left side of an answer.
    SKILL_MANIFEST_INVALID = "skill_manifest_invalid"
    #: The text offered as a batch record is not one: it carries no title, no
    #: type line or no status line. **A document that says none of those is
    #: not a record with findings; it is not a record.**
    SKILL_BATCH_RECORD_INVALID = "skill_batch_record_invalid"
    #: The record is a batch record, and it failed the check: a missing id, a
    #: name, or a count that disagrees. The message names the first finding;
    #: the checker's own report names all of them.
    SKILL_BATCH_RECORD_REFUSED = "skill_batch_record_refused"
