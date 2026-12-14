"""The import manifest: what a batch says a Skill should look like.

**What this module is.** The curator's station 4 compares a staged or a
produced :class:`~labcairn.application.skill_library.SkillDetail` against the
manifest the batch was imported with, and the comparison is what O4 names
(`docs/plans/skill-curation-runbook-2026-12-14.md` §12). This module is the
manifest's shape: the fields that are compared, parsed from the one document
the operator already keeps beside a batch's copies.

**Why the manifest is a separate document and not the Skill.** A comparison
between a value and itself always agrees. The manifest is written before the
import and the Skill is produced after it, by different code from different
inputs; the comparison is only worth running because the two are not the same
read. A manifest derived from the Skill would prove that the Skill equals
itself.

**Every field is an id, a count or a role label.** This is the same rule the
batch record's template states (`§Annex C`): the manifest is a document the
repository may carry, so it has no field for a sentence of a manuscript, a
person's name or a path under the raw material. A display name that is not a
role pseudonym is refused here, before a comparison is even attempted, so a
manifest cannot become a second place a name is kept.

**What is not compared.** ``skill_id``, the organization, the timestamps, the
selection count and the author's display name are not the batch's facts: they
are minted by the store at distillation time, and a manifest that named them
would be a manifest predicting an id. The fields this module holds are the
ones §7.1's checklist reads.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

from pydantic import Field, ValidationError, model_validator

from labcairn.application.models import Result
from labcairn.application.refusal import skill_refused
from labcairn.skill_library.refusals import SkillRefusal
from labcairn.skill_library.style import (
    DECISION_PATTERNS,
    EDIT_KINDS,
    PHRASING_MOVES,
)

#: The manifest's own format marker. A document without it is a JSON file
#: that says nothing about what it is, and a comparator handed one would be
#: comparing a guess.
SKILL_MANIFEST_FORMAT: Final[str] = "labcairn.skill-manifest/1"

#: The closed set of chain-row kinds a manifest may carry provenance for.
MANIFEST_SOURCE_KINDS: Final[tuple[str, ...]] = (
    "decision",
    "edit_action",
    "feedback_event",
    "revision_event",
)

#: The statuses a manifest may expect. **The same closed set the library's
#: own status column holds** — ``draft`` while a version is being verified,
#: ``active`` once it is published, ``archived`` once it is retired (§8.3).
#: A manifest is written before the distillation and compared at station 4,
#: so it names the status the batch expects to find; a status the schema
#: cannot hold is not one a comparison target may name.
MANIFEST_STATUSES: Final[frozenset[str]] = frozenset({"active", "archived", "draft"})

#: The display name's shape: a role word, optionally qualified by lower-case
#: segments. **The same rule the library applies** — a manifest is not a
#: second, looser definition of a role name.
ROLE_NAME: Final[re.Pattern[str]] = re.compile(
    r"^(?:advisor|reviewer|mentor|editor|chair|coauthor|lab|panel|journal)(?:-[a-z0-9]+)*$"
)


def _duplicate_labels(entries: Sequence[Any], attribute: str) -> str | None:
    """The first label that appears twice, or ``None``."""
    seen: set[str] = set()
    for entry in entries:
        label = str(getattr(entry, attribute))
        if label in seen:
            return label
        seen.add(label)
    return None


class ManifestCount(Result):
    """One label of a closed vocabulary and the count the batch expects."""

    label: str
    count: int = Field(ge=0)


class ManifestProvenance(Result):
    """How many chain rows of one kind the batch expects behind the counts."""

    source_kind: str
    source_count: int = Field(ge=0)


class SkillManifest(Result):
    """What one batch says a Skill should be, before it is distilled.

    ``edit_kinds``, ``phrasing_moves`` and ``decision_patterns`` carry the
    **whole vocabulary**, zero counts included — the same rule the detail
    follows, so that "a family is missing" and "a family was counted zero"
    are two different answers and only the first is a refusal.
    """

    format: str = SKILL_MANIFEST_FORMAT
    display_name: str = Field(min_length=1, max_length=64)
    version: int = Field(ge=1)
    status: str = "active"
    source_project_count: int = Field(ge=0)
    source_version_count: int = Field(ge=0)
    feedback_event_count: int = Field(ge=0)
    revision_event_count: int = Field(ge=0)
    decision_count: int = Field(ge=0)
    edit_action_count: int = Field(ge=0)
    unplaced_change_count: int = Field(ge=0)
    #: The project ids the batch's versions belong to. Compared through
    #: :class:`~labcairn.application.skill_library.SkillDetail`'s counts and
    #: carried here because the batch record names them (`§Annex C`).
    project_ids: tuple[str, ...] = Field(min_length=1)
    #: The version ids the batch was distilled from.
    version_ids: tuple[str, ...] = Field(min_length=1)
    #: The consent record the batch cites. **A manifest without one is a
    #: manifest for a batch the mentor has not allowed**, and §5.1 says such
    #: a batch does not reach station 3.
    consent_record_id: str = Field(min_length=1)
    #: The mentor's role label for this batch.
    mentor_role_label: str = Field(min_length=1, max_length=64)
    edit_kinds: tuple[ManifestCount, ...]
    phrasing_moves: tuple[ManifestCount, ...]
    decision_patterns: tuple[ManifestCount, ...]
    provenance: tuple[ManifestProvenance, ...]

    @model_validator(mode="after")
    def _the_manifest_describes_itself(self) -> SkillManifest:
        """The rules a schema cannot express, refused at parse time."""
        if self.format != SKILL_MANIFEST_FORMAT:
            raise ValueError(f"the format marker is {self.format!r}, not {SKILL_MANIFEST_FORMAT!r}")
        if not ROLE_NAME.fullmatch(self.display_name):
            raise ValueError(
                f"the display name {self.display_name!r} is not a role pseudonym; a "
                "manifest is a document the repository may carry"
            )
        if not ROLE_NAME.fullmatch(self.mentor_role_label):
            raise ValueError(f"the mentor label {self.mentor_role_label!r} is not a role pseudonym")
        if self.status not in MANIFEST_STATUSES:
            raise ValueError(
                f"the status {self.status!r} is not one of {sorted(MANIFEST_STATUSES)}"
            )
        for attribute, vocabulary in (
            ("edit_kinds", EDIT_KINDS),
            ("phrasing_moves", PHRASING_MOVES),
            ("decision_patterns", DECISION_PATTERNS),
        ):
            entries = getattr(self, attribute)
            labels = [str(entry.label) for entry in entries]
            if set(labels) != set(vocabulary):
                missing = sorted(set(vocabulary) - set(labels))
                unknown = sorted(set(labels) - set(vocabulary))
                raise ValueError(
                    f"{attribute} must name the whole vocabulary; missing {missing}, "
                    f"unknown {unknown}"
                )
            duplicate = _duplicate_labels(entries, "label")
            if duplicate is not None:
                raise ValueError(f"{attribute} names the label {duplicate!r} twice")
        kinds = [entry.source_kind for entry in self.provenance]
        if set(kinds) != set(MANIFEST_SOURCE_KINDS):
            missing = sorted(set(MANIFEST_SOURCE_KINDS) - set(kinds))
            unknown = sorted(set(kinds) - set(MANIFEST_SOURCE_KINDS))
            raise ValueError(
                f"provenance must name the whole vocabulary of chain kinds; missing "
                f"{missing}, unknown {unknown}"
            )
        duplicate = _duplicate_labels(self.provenance, "source_kind")
        if duplicate is not None:
            raise ValueError(f"provenance names the kind {duplicate!r} twice")
        if self.source_project_count > len(self.project_ids):
            raise ValueError(
                "the manifest names fewer projects than the count it expects: "
                f"{len(self.project_ids)} named, {self.source_project_count} expected"
            )
        if self.source_version_count > len(self.version_ids):
            raise ValueError(
                "the manifest names fewer versions than the count it expects: "
                f"{len(self.version_ids)} named, {self.source_version_count} expected"
            )
        return self


def parse_manifest(document: Mapping[str, Any]) -> SkillManifest:
    """A manifest from its JSON document, or a refusal that says which field.

    **A shape the reader cannot parse is a refusal and not an empty
    manifest.** The comparison's whole value is that a difference is
    reported; a manifest that silently lost a section would make every
    count that section carries agree with nothing, and the report would
    call a broken document a clean batch.
    """
    try:
        return SkillManifest.model_validate(dict(document))
    except ValidationError as error:
        fields = ", ".join(str(part["loc"][0]) for part in error.errors() if part["loc"])
        first = error.errors()[0]
        detail = str(first["msg"])
        raise skill_refused(
            SkillRefusal.SKILL_MANIFEST_INVALID,
            f"the manifest is not a usable comparison target ({fields or 'document'}: {detail}).",
        ) from error


def read_manifest(path: Path) -> SkillManifest:
    """The manifest at ``path``, or a refusal that says which file and why."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise skill_refused(
            SkillRefusal.SKILL_MANIFEST_INVALID,
            f"the manifest at {path} could not be read: {error.strerror or error}.",
        ) from error
    try:
        document = json.loads(text)
    except json.JSONDecodeError as error:
        raise skill_refused(
            SkillRefusal.SKILL_MANIFEST_INVALID,
            f"the manifest at {path} is not JSON: {error.msg} at line {error.lineno}.",
        ) from error
    if not isinstance(document, dict):
        raise skill_refused(
            SkillRefusal.SKILL_MANIFEST_INVALID,
            f"the manifest at {path} is a JSON {type(document).__name__}, not an object.",
        )
    return parse_manifest(document)


__all__ = [
    "MANIFEST_SOURCE_KINDS",
    "MANIFEST_STATUSES",
    "ROLE_NAME",
    "SKILL_MANIFEST_FORMAT",
    "ManifestCount",
    "ManifestProvenance",
    "SkillManifest",
    "parse_manifest",
    "read_manifest",
]
