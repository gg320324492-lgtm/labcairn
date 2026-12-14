"""The batch-record checker: the record's shape, held by a refusal.

**What this module is.** O6 of the curation runbook
(`docs/plans/skill-curation-runbook-2026-12-14.md` §12): *"the repository's
rule is that a claim is watched. The batch record's shape is a template
today; nothing refuses a record that omits the consent id or carries a
name."* This is that check. The template is ``§Annex C``'s; this module reads
a record written to it and refuses the defects the runbook names, each with
its own reason:

* **a missing id** — a batch that names no consent, no project or no version
  is a batch nobody can look up, and §5.1 says a batch with no consent record
  does not reach station 3 at all;
* **a name** — the record is a document the repository carries, and the
  repository may not carry a person's name (§4.2, §4.3). The Latin name
  shape is the one ``scripts/identity_scan.py`` calls ``latin-name``, so the
  two mechanisms agree about what a name looks like rather than each having
  its own idea;
* **a count mismatch** — the record's own section 3 counts must agree with
  its own expected totals in section 2, and with the manifest when one is
  given. **A record that quotes the same fact twice must quote it equally**,
  which is the smallest version of the repository's rule that a claim is
  measured and not asserted.

**What it does not do.** It does not judge the curator's verdict, read the
Skill, or decide whether the batch was a good one. The verdict is a
sentence in words (§7.3: "no quality score is invented"), and the
comparison is :mod:`labcairn.skill_library.compare`'s job. This checker
holds the record's **shape** and its **internal arithmetic**, which is what a
machine can hold.

**Why the keys are a closed set.** A section the checker does not read is a
section that can hold a name or a contradiction and be reported clean. So an
unrecognised key is a finding rather than a silently skipped line — the same
rule the library's vocabularies follow (a closed set, and an unknown member
rejected rather than coerced).

**Two readings, one answer.** :func:`check_batch_record` returns the
findings, so a witness can read *all* of them and a curator can see what a
failing record failed on; :func:`require_batch_record` raises the layer's one
refusal when there are any, which is what the command calls.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Final

from pydantic import computed_field

from labcairn.application.models import Result
from labcairn.application.refusal import ApplicationRefusedError, skill_refused
from labcairn.skill_library.refusals import SkillRefusal

#: Every key a record may carry, by the section it lives in. The keys are the
#: template's own facts, so a curator writing to ``§Annex C`` writes keys
#: this checker already knows.
SECTION_KEYS: Final[dict[str, tuple[str, ...]]] = {
    "1": (
        "consent_record_id",
        "consent_date",
        "mentor_role_label",
        "signed_form_digest",
        "project_ids",
        "version_ids",
        "copies",
        "roster",
    ),
    "2": (
        "import_script",
        "expected_revision_event_count",
        "expected_feedback_event_count",
        "expected_decision_count",
        "expected_edit_action_count",
        "expected_unplaced_change_count",
        "staged_skill_id",
        "production_skill_id",
    ),
    "3": (
        "distilled_by",
        "source_project_count",
        "source_version_count",
        "feedback_event_count",
        "revision_event_count",
        "decision_count",
        "edit_action_count",
        "unplaced_change_count",
    ),
    "4": ("checklist", "differing_fields", "comparison", "verdict", "second_reader"),
    "5": (
        "published_date",
        "published_skill_id",
        "retired_date",
        "retired_skill_id",
        "retirement_reason",
        "members_told",
    ),
}

#: The keys whose value is one opaque id or a comma-separated list of them.
ID_KEYS: Final[frozenset[str]] = frozenset(
    {
        "consent_record_id",
        "project_ids",
        "version_ids",
        "staged_skill_id",
        "production_skill_id",
        "published_skill_id",
        "retired_skill_id",
    }
)

#: The keys whose value is one whole non-negative number.
COUNT_KEYS: Final[frozenset[str]] = frozenset(
    key
    for keys in SECTION_KEYS.values()
    for key in keys
    if key.startswith("expected_") or key.endswith("_count")
)

#: The statuses ``§Annex C``'s template allows.
BATCH_STATUSES: Final[frozenset[str]] = frozenset(
    {"verified", "verified with notes", "rejected", "withdrawn"}
)

#: The verdicts §7.3 names.
BATCH_VERDICTS: Final[frozenset[str]] = frozenset({"verified", "verified with notes", "rejected"})

#: The reasons a finding may carry — the runbook's three, and the three the
#: shape itself can be wrong in.
MISSING_ID: Final[str] = "batch_record_missing_id"
CARRIES_A_NAME: Final[str] = "batch_record_carries_a_name"
COUNT_MISMATCH: Final[str] = "batch_record_count_mismatch"
SHAPE_INVALID: Final[str] = "batch_record_shape_invalid"

#: A section heading, as the template writes it: ``## 3. The distillation``.
_HEADING: Final[re.Pattern[str]] = re.compile(r"^##\s+(?P<section>\d)\.\s+.+$")
#: A top-level title line: ``# Skill batch <id> — <role>, <date>``.
_TITLE: Final[re.Pattern[str]] = re.compile(
    r"^#\s+Skill batch\s+(?P<batch>[A-Za-z0-9][A-Za-z0-9._-]*)\s+[—-]\s+"
    r"(?P<role>[a-z][a-z0-9-]*),\s+(?P<date>\d{4}-\d{2}-\d{2})$"
)
#: The status line, as the template writes it.
_STATUS_LINE: Final[re.Pattern[str]] = re.compile(r"^\*\*Status:\*\*\s+(?P<status>.+?)\.?\s*$")
#: The ``Type:`` line every dated acceptance record carries.
_TYPE_LINE: Final[re.Pattern[str]] = re.compile(r"^\*\*Type:\*\*\s+(?P<type>.+?)\.?\s*$")
#: A field: ``- key: value``.
_FIELD: Final[re.Pattern[str]] = re.compile(r"^-\s+(?P<key>[a-z][a-z0-9_]*):\s*(?P<value>.*)$")

#: The Latin personal-name shape: two capitalised words side by side. **The
#: same shape** ``scripts/identity_scan.py`` calls ``latin-name``, and it is
#: narrowed the same way below.
LATIN_NAME: Final[re.Pattern[str]] = re.compile(r"\b([A-Z][a-z]{1,20})\s+([A-Z][a-z]{1,20})\b")
_WORD: Final[re.Pattern[str]] = re.compile(r"[A-Za-z][A-Za-z'-]{1,20}")


class BatchRecordFinding(Result):
    """One thing the record got wrong, and where.

    **The message never quotes a name or a sentence.** A finding about a name
    says that the shape is there; copying the name into the finding would put
    the name in the checker's own answer, and the checker's answer is
    printed.
    """

    section: str
    key: str | None
    reason: str
    message: str


class BatchRecordVerdict(Result):
    """What the checker made of a record: the batch's identity and the findings."""

    batch_id: str
    mentor_role_label: str
    #: The record's own ``Status:`` line, as written.
    status: str
    #: How many of the template's numbered sections the record carries.
    sections: int
    #: Every finding, in the order the checker found them.
    findings: tuple[BatchRecordFinding, ...]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def holds(self) -> bool:
        """Whether the record holds its shape and its arithmetic."""
        return not self.findings


class _Parsed(Result):
    """The record as the checker read it, before any rule is applied."""

    batch_id: str
    mentor_role_label: str
    status: str
    sections: tuple[str, ...]
    fields: dict[str, str]
    shape_findings: tuple[BatchRecordFinding, ...]


def _parse(text: str) -> _Parsed:
    """Read the record against the template's own line shapes."""
    batch_id: str | None = None
    role: str | None = None
    status: str | None = None
    record_type: str | None = None
    sections: list[str] = []
    fields: dict[str, str] = {}
    shape: list[BatchRecordFinding] = []
    section: str | None = None

    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.rstrip()
        heading = _HEADING.match(line)
        if heading is not None:
            section = heading.group("section")
            if section in SECTION_KEYS:
                sections.append(section)
            continue
        if line.startswith("# "):
            title = _TITLE.match(line) if batch_id is None else None
            if batch_id is not None:
                shape.append(
                    BatchRecordFinding(
                        section="-",
                        key=None,
                        reason=SHAPE_INVALID,
                        message=(
                            f"line {number}: a record has one '# Skill batch …' title, "
                            "and this is a second first-level heading."
                        ),
                    )
                )
                continue
            if title is None:
                raise _refuse(
                    SHAPE_INVALID,
                    f"line {number}: the title must read "
                    "'# Skill batch <batch-id> — <role label>, <YYYY-MM-DD>'; "
                    f"it reads {line!r}.",
                )
            batch_id = title.group("batch")
            role = title.group("role")
            continue
        status_line = _STATUS_LINE.match(line)
        if status_line is not None:
            status = status_line.group("status").strip()
            continue
        type_line = _TYPE_LINE.match(line)
        if type_line is not None:
            record_type = type_line.group("type").strip()
            continue
        field = _FIELD.match(line)
        if field is None:
            continue
        key = field.group("key")
        value = field.group("value").strip()
        if section is None or section not in SECTION_KEYS:
            shape.append(
                BatchRecordFinding(
                    section=section or "-",
                    key=key,
                    reason=SHAPE_INVALID,
                    message=f"line {number}: the key {key!r} is in no numbered section.",
                )
            )
            continue
        if key not in SECTION_KEYS[section]:
            shape.append(
                BatchRecordFinding(
                    section=section,
                    key=key,
                    reason=SHAPE_INVALID,
                    message=(
                        f"line {number}: section {section} has no key {key!r}; the "
                        f"template's keys are {list(SECTION_KEYS[section])}."
                    ),
                )
            )
            continue
        if key in fields:
            shape.append(
                BatchRecordFinding(
                    section=section,
                    key=key,
                    reason=SHAPE_INVALID,
                    message=f"line {number}: the key {key!r} appears twice.",
                )
            )
            continue
        fields[key] = value

    if batch_id is None or role is None:
        raise _refuse(
            SHAPE_INVALID,
            "the record carries no '# Skill batch <id> — <role label>, <date>' title, "
            "so there is no batch it is a record of.",
        )
    if record_type is None or "acceptance record" not in record_type:
        raise _refuse(
            SHAPE_INVALID,
            "the record carries no '**Type:** a dated acceptance record' line; every "
            "record under docs/acceptance/ says what it is.",
        )
    if status is None:
        raise _refuse(
            SHAPE_INVALID,
            "the record carries no '**Status:**' line; a batch record says whether it "
            "was verified, verified with notes, rejected or withdrawn.",
        )
    return _Parsed(
        batch_id=batch_id,
        mentor_role_label=role,
        status=status,
        sections=tuple(sections),
        fields=fields,
        shape_findings=tuple(shape),
    )


def _refuse(reason: str, message: str) -> ApplicationRefusedError:
    return skill_refused(SkillRefusal.SKILL_BATCH_RECORD_INVALID, f"{reason}: {message}")


def _the_ids(value: str) -> tuple[str, ...]:
    """One id, or a comma-separated list of ids."""
    return tuple(part.strip() for part in value.split(",") if part.strip())


def check_batch_record(text: str, *, manifest: Any | None = None) -> BatchRecordVerdict:
    """Check a record against the template, and against its manifest.

    :raises ApplicationRefusedError: the text is not a batch record at all —
        no title, no type line, no status line. A document that says none of
        those is not a record with findings; it is not a record.
    """
    parsed = _parse(text)
    findings: list[BatchRecordFinding] = list(parsed.shape_findings)

    if parsed.status not in BATCH_STATUSES:
        findings.append(
            BatchRecordFinding(
                section="-",
                key="status",
                reason=SHAPE_INVALID,
                message=f"the status {parsed.status!r} is not one of {sorted(BATCH_STATUSES)}.",
            )
        )
    missing_sections = [number for number in SECTION_KEYS if number not in parsed.sections]
    if missing_sections:
        findings.append(
            BatchRecordFinding(
                section="-",
                key=None,
                reason=SHAPE_INVALID,
                message=(
                    f"the record has {len(parsed.sections)} of the template's "
                    f"{len(SECTION_KEYS)} numbered sections; missing {missing_sections}. "
                    "A reader cannot tell a fact that is absent from a fact that agrees."
                ),
            )
        )

    findings.extend(_missing_ids(parsed.fields))
    findings.extend(_names(text))

    verdict = parsed.fields.get("verdict", "")
    if verdict and verdict not in BATCH_VERDICTS:
        findings.append(
            BatchRecordFinding(
                section="4",
                key="verdict",
                reason=SHAPE_INVALID,
                message=(
                    f"the section 4 verdict {verdict!r} is not one of {sorted(BATCH_VERDICTS)}."
                ),
            )
        )

    findings.extend(_count_agreements(parsed.fields))
    if manifest is not None:
        findings.extend(_manifest_agreements(parsed.fields, manifest))

    return BatchRecordVerdict(
        batch_id=parsed.batch_id,
        mentor_role_label=parsed.mentor_role_label,
        status=parsed.status,
        sections=len(parsed.sections),
        findings=tuple(findings),
    )


def require_batch_record(text: str, *, manifest: Any | None = None) -> BatchRecordVerdict:
    """The verdict, or the layer's refusal naming the first finding.

    **One refusal, and the first finding in it.** The command exits once, so
    a curator who fixes the first problem and runs again sees the second;
    :func:`check_batch_record` is where a witness reads all of them.
    """
    verdict = check_batch_record(text, manifest=manifest)
    if verdict.findings:
        first = verdict.findings[0]
        raise skill_refused(
            SkillRefusal.SKILL_BATCH_RECORD_REFUSED,
            f"the batch record {verdict.batch_id} is refused ({first.reason}): {first.message}",
        )
    return verdict


def _missing_ids(fields: Mapping[str, str]) -> list[BatchRecordFinding]:
    """Every required id and count, and whether the record carries it."""
    findings: list[BatchRecordFinding] = []
    for section, keys in SECTION_KEYS.items():
        for key in keys:
            if key not in ID_KEYS and key not in COUNT_KEYS:
                continue
            value = fields.get(key, "").strip()
            if key in ID_KEYS:
                if not _the_ids(value):
                    findings.append(
                        BatchRecordFinding(
                            section=section,
                            key=key,
                            reason=MISSING_ID,
                            message=(
                                f"section {section} carries no {key}; a batch that names "
                                "no id is a batch nobody can look up."
                            ),
                        )
                    )
                continue
            if not value:
                findings.append(
                    BatchRecordFinding(
                        section=section,
                        key=key,
                        reason=MISSING_ID,
                        message=(
                            f"section {section} carries no {key}; a count that was never "
                            "recorded cannot be compared with anything."
                        ),
                    )
                )
            elif not value.isdigit():
                findings.append(
                    BatchRecordFinding(
                        section=section,
                        key=key,
                        reason=COUNT_MISMATCH,
                        message=(
                            f"section {section}'s {key} is {value!r}, and a count is a "
                            "whole number; prose cannot be compared."
                        ),
                    )
                )
    return findings


def _capitalised_only(text: str) -> frozenset[str]:
    """The tokens the record never writes in lower case.

    **A word that appears lower-cased somewhere is an ordinary word.** A word
    that is always capitalised is a candidate proper noun, and two of those
    side by side are a candidate name. This is exactly
    ``scripts/identity_scan.py``'s rule — a capitalised word that also appears
    lower-cased anywhere is written lower-cased at other times, which is what
    an ordinary word does and a name does not.
    """
    lowered: set[str] = set()
    capitalised: set[str] = set()
    for token in _WORD.findall(text):
        if token[0].isupper():
            capitalised.add(token)
        else:
            lowered.add(token.lower())
    return frozenset(word for word in capitalised if word.lower() not in lowered)


def _names(text: str) -> list[BatchRecordFinding]:
    """Every Latin personal-name shape, narrowed the way the tree narrows it.

    **A pair of ordinary words is not a name**, and "ordinary" means the
    record writes the word lower-case at least once (:func:`_capitalised_only`).
    This is the rule ``scripts/identity_scan.py`` states and applies, so the
    two mechanisms cannot drift into disagreeing about what a name is.
    """
    proper = _capitalised_only(text)
    found: list[BatchRecordFinding] = []
    reported = False
    for first, second in LATIN_NAME.findall(text):
        if first not in proper or second not in proper:
            continue
        if reported:
            continue
        reported = True
        found.append(
            BatchRecordFinding(
                section="-",
                key=None,
                reason=CARRIES_A_NAME,
                message=(
                    "the record carries a Latin personal-name shape. The repository "
                    "does not carry a person's name, and this message does not repeat "
                    "it: the record's role labels and ids are what it may hold."
                ),
            )
        )
    return found


def _expected_pairs(fields: Mapping[str, str]) -> list[tuple[str, str]]:
    """``expected_x`` keys and the section 3 ``x`` they must equal."""
    pairs: list[tuple[str, str]] = []
    for key in sorted(COUNT_KEYS):
        if not key.startswith("expected_"):
            continue
        actual = key.removeprefix("expected_")
        if actual in fields:
            pairs.append((key, actual))
    return pairs


def _count_agreements(fields: Mapping[str, str]) -> list[BatchRecordFinding]:
    """The record's own two statements of each count, compared.

    A count the record states once is not compared with anything here, and
    this checker does not invent a source for it: it reports the disagreement
    it can see and stays quiet about the rest. The manifest comparison is
    :func:`_manifest_agreements`'s job, and it runs when a manifest is given.
    """
    findings: list[BatchRecordFinding] = []
    for expected_key, actual_key in _expected_pairs(fields):
        expected = fields.get(expected_key, "").strip()
        actual = fields.get(actual_key, "").strip()
        if not expected.isdigit() or not actual.isdigit():
            continue
        if int(expected) != int(actual):
            findings.append(
                BatchRecordFinding(
                    section="3",
                    key=actual_key,
                    reason=COUNT_MISMATCH,
                    message=(
                        f"section 2 expects {actual_key} = {expected} and section 3 "
                        f"records {actual}. The record quotes one fact twice and quotes "
                        "it two ways."
                    ),
                )
            )
    return findings


def _manifest_agreements(fields: Mapping[str, str], manifest: Any) -> list[BatchRecordFinding]:
    """The record's counts and ids against the manifest it cites.

    ``expected_x`` in section 2 and ``x`` in section 3 are the same fact as
    the manifest's ``x``, so both are compared; a manifest attribute the
    record does not carry a key for is not compared.
    """
    findings: list[BatchRecordFinding] = []
    for key, value in sorted(fields.items()):
        if key in ID_KEYS:
            continue
        attribute = key.removeprefix("expected_")
        if attribute not in COUNT_KEYS or not hasattr(manifest, attribute):
            continue
        stripped = value.strip()
        if not stripped.isdigit():
            continue
        wanted = int(getattr(manifest, attribute))
        if int(stripped) == wanted:
            continue
        findings.append(
            BatchRecordFinding(
                section="2" if key.startswith("expected_") else "3",
                key=key,
                reason=COUNT_MISMATCH,
                message=(
                    f"the record records {key} = {stripped} and the manifest says "
                    f"{wanted}. The batch record and the batch's manifest are two "
                    "statements of one fact."
                ),
            )
        )
    for key in ("project_ids", "version_ids"):
        listed = set(_the_ids(fields.get(key, "")))
        wanted_ids = set(getattr(manifest, key))
        if listed != wanted_ids:
            findings.append(
                BatchRecordFinding(
                    section="1",
                    key=key,
                    reason=MISSING_ID,
                    message=(
                        f"the record's {key} are {sorted(listed)} and the manifest's are "
                        f"{sorted(wanted_ids)}; a batch is the set of versions its "
                        "consent names."
                    ),
                )
            )
    cited = fields.get("consent_record_id", "").strip()
    if cited and cited != manifest.consent_record_id:
        findings.append(
            BatchRecordFinding(
                section="1",
                key="consent_record_id",
                reason=MISSING_ID,
                message=(
                    "the record cites a consent the manifest does not name. The consent "
                    "is what authorises the batch, and two ids are two consents."
                ),
            )
        )
    return findings


__all__ = [
    "BATCH_STATUSES",
    "BATCH_VERDICTS",
    "CARRIES_A_NAME",
    "COUNT_KEYS",
    "COUNT_MISMATCH",
    "ID_KEYS",
    "LATIN_NAME",
    "MISSING_ID",
    "SECTION_KEYS",
    "SHAPE_INVALID",
    "BatchRecordFinding",
    "BatchRecordVerdict",
    "check_batch_record",
    "require_batch_record",
]
