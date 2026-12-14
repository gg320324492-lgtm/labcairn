"""The batch-record checker (O6): a record's shape and arithmetic, refused when wrong.

**What is under test.** :mod:`labcairn.skill_library.batch_record`: the text of
a batch record written to the runbook's ``§Annex C`` template, checked for the
three defects the runbook names — a missing id, a name, a count that
disagrees — and for the shape a record has to hold before any of those can be
read.

**The record is synthetic.** Its batch id, project ids, version ids and
consent id are this file's; no real batch is described and nothing here is
copied from a record under ``docs/acceptance/``.

**Every witness breaks one rule and reads the finding**, so each rule is held
by a failure rather than by a sentence in the module's docstring.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from labcairn.application.refusal import ApplicationRefusedError
from labcairn.skill_library.batch_record import (
    CARRIES_A_NAME,
    COUNT_MISMATCH,
    MISSING_ID,
    check_batch_record,
    require_batch_record,
)
from labcairn.skill_library.manifest import parse_manifest, read_manifest
from labcairn.skill_library.refusals import SkillRefusal

pytestmark = pytest.mark.unit

#: A record written to §Annex C's template, for a synthetic batch.
_RECORD = """\
# Skill batch batch-2026-12-15-01 — mentor-a, 2026-12-15

**Type:** a dated acceptance record for one curation batch.
**Status:** verified.

## 1. The batch
- consent_record_id: consent-2026-12-15-01
- consent_date: 2026-12-14
- mentor_role_label: mentor-a
- signed_form_digest: sha256:9f2c
- project_ids: proj-1
- version_ids: ver-1, ver-2
- copies: mat-1 / sha256:aa11, mat-2 / sha256:bb22
- roster: roster-v3; advisor 1, student 1

## 2. The manifests and the import
- import_script: import-2026-12-15 / 1
- expected_revision_event_count: 6
- expected_feedback_event_count: 2
- expected_decision_count: 2
- expected_edit_action_count: 1
- expected_unplaced_change_count: 0
- staged_skill_id: 01930000-0000-7000-8000-00000000aa01
- production_skill_id: 01930000-0000-7000-8000-00000000aa02

## 3. The distillation
- distilled_by: operator-a
- source_project_count: 1
- source_version_count: 2
- feedback_event_count: 2
- revision_event_count: 6
- decision_count: 2
- edit_action_count: 1
- unplaced_change_count: 0

## 4. The verification
- checklist: passed
- differing_fields: none
- comparison: equal
- verdict: verified
- second_reader: none

## 5. Publication and retirement
- published_date: 2026-12-15
- published_skill_id: 01930000-0000-7000-8000-00000000aa02
- retired_date: none
- retired_skill_id: none
- retirement_reason: none
- members_told: mentor-a / email / 2026-12-15
"""


def _manifest_document() -> dict[str, Any]:
    return {
        "format": "labcairn.skill-manifest/1",
        "display_name": "advisor-2",
        "version": 1,
        "status": "active",
        "source_project_count": 1,
        "source_version_count": 2,
        "feedback_event_count": 2,
        "revision_event_count": 6,
        "decision_count": 2,
        "edit_action_count": 1,
        "unplaced_change_count": 0,
        "project_ids": ["proj-1"],
        "version_ids": ["ver-1", "ver-2"],
        "consent_record_id": "consent-2026-12-15-01",
        "mentor_role_label": "mentor-a",
        "edit_kinds": [
            {"label": "insert", "count": 3},
            {"label": "delete", "count": 3},
            {"label": "move", "count": 0},
        ],
        "phrasing_moves": [
            {"label": "add", "count": 0},
            {"label": "cut", "count": 0},
            {"label": "compress", "count": 1},
            {"label": "expand", "count": 1},
            {"label": "reword", "count": 1},
            {"label": "reorder", "count": 0},
        ],
        "decision_patterns": [
            {"label": "verdict_accepted", "count": 0},
            {"label": "verdict_partly_accepted", "count": 0},
            {"label": "verdict_rejected", "count": 1},
            {"label": "verdict_pending", "count": 0},
            {"label": "response_addressed", "count": 1},
            {"label": "response_partially_addressed", "count": 0},
            {"label": "response_not_addressed", "count": 0},
            {"label": "response_pending", "count": 0},
            {"label": "undecided", "count": 0},
        ],
        "provenance": [
            {"source_kind": "decision", "source_count": 2},
            {"source_kind": "edit_action", "source_count": 1},
            {"source_kind": "feedback_event", "source_count": 2},
            {"source_kind": "revision_event", "source_count": 6},
        ],
    }


def _reasons(text: str, **kwargs: Any) -> list[str]:
    return [finding.reason for finding in check_batch_record(text, **kwargs).findings]


# --------------------------------------------------------------------------- #
# the clean record
# --------------------------------------------------------------------------- #


def test_a_record_written_to_the_template_holds() -> None:
    """Every section, every id, every count in agreement: nothing is reported."""
    verdict = check_batch_record(_RECORD)

    assert verdict.holds, [finding.model_dump() for finding in verdict.findings]
    assert verdict.batch_id == "batch-2026-12-15-01"
    assert verdict.mentor_role_label == "mentor-a"
    assert verdict.status == "verified"
    assert verdict.sections == 5


def test_the_same_record_against_its_manifest_holds() -> None:
    """The record's counts and ids are the manifest's: two statements, one fact."""
    verdict = check_batch_record(_RECORD, manifest=parse_manifest(_manifest_document()))

    assert verdict.holds, [finding.model_dump() for finding in verdict.findings]


# --------------------------------------------------------------------------- #
# the three defects the runbook names
# --------------------------------------------------------------------------- #


def test_a_record_that_omits_the_consent_id_is_refused() -> None:
    """§5.1: a batch with no consent record does not reach station 3 at all."""
    without = _RECORD.replace("- consent_record_id: consent-2026-12-15-01\n", "")

    verdict = check_batch_record(without)

    assert not verdict.holds
    assert [(finding.section, finding.key, finding.reason) for finding in verdict.findings] == [
        ("1", "consent_record_id", MISSING_ID)
    ]


def test_a_record_that_omits_a_count_is_refused() -> None:
    """A count that was never recorded cannot be compared with anything."""
    without = _RECORD.replace("- revision_event_count: 6\n", "")

    verdict = check_batch_record(without)

    assert [finding.key for finding in verdict.findings] == ["revision_event_count"]
    assert verdict.findings[0].reason == MISSING_ID


#: A synthetic personal-name shape, **assembled at run time**. The words are
#: separate string literals so the repository's own source carries no adjacent
#: pair for ``scripts/identity_scan.py`` to read as a name; the record the
#: checker sees is the only place the shape exists, which is exactly what the
#: witness needs to hand it.
_SYNTHETIC_GIVEN = "Rowan"
_SYNTHETIC_FAMILY = "Whitlock"
_SYNTHETIC_NAME = f"{_SYNTHETIC_GIVEN} {_SYNTHETIC_FAMILY}"


def test_a_record_that_carries_a_persons_name_is_refused() -> None:
    """The repository may not carry a name, and the finding does not repeat it."""
    # The template has no field for a name, so the name is put into a field
    # that exists — the shape is what the checker reads, and the record still
    # has to be refused whether that field should have held it or not.
    with_name = _RECORD.replace(
        "- distilled_by: operator-a", f"- distilled_by: operator-a, {_SYNTHETIC_NAME}"
    )

    verdict = check_batch_record(with_name)

    assert [finding.reason for finding in verdict.findings] == [CARRIES_A_NAME]
    # The finding says the shape is there and never repeats the name: the
    # checker's own answer is printed, so a name in it would be a name in a
    # log.
    assert _SYNTHETIC_GIVEN not in json.dumps(verdict.model_dump())
    assert _SYNTHETIC_FAMILY not in json.dumps(verdict.model_dump())


def test_an_ordinary_capitalised_pair_is_not_a_name() -> None:
    """Two capitalised words written lower-case elsewhere are not a name."""
    ordinary = _RECORD.replace(
        "- roster: roster-v3; advisor 1, student 1",
        "- roster: roster-v3; advisor 1, student 1; the draft section was read"
        " by Draft Section review",
    )

    assert check_batch_record(ordinary).holds


def test_a_count_the_record_states_two_ways_is_refused() -> None:
    """Section 2 expects one number and section 3 records another."""
    two_ways = _RECORD.replace("- decision_count: 2\n", "- decision_count: 3\n")

    verdict = check_batch_record(two_ways)

    assert [finding.key for finding in verdict.findings] == ["decision_count"]
    assert verdict.findings[0].reason == COUNT_MISMATCH
    assert "2" in verdict.findings[0].message and "3" in verdict.findings[0].message


def test_a_record_count_that_disagrees_with_its_manifest_is_refused() -> None:
    """The record and the manifest are two statements of one fact."""
    manifest = parse_manifest(_manifest_document() | {"revision_event_count": 7})

    verdict = check_batch_record(_RECORD, manifest=manifest)

    assert {finding.key for finding in verdict.findings} == {
        "expected_revision_event_count",
        "revision_event_count",
    }
    assert all(finding.reason == COUNT_MISMATCH for finding in verdict.findings)


def test_a_record_that_cites_another_consent_than_its_manifest_is_refused() -> None:
    """Two consent ids are two consents, and the consent is what authorises the batch."""
    other = _RECORD.replace(
        "- consent_record_id: consent-2026-12-15-01",
        "- consent_record_id: consent-2026-12-15-02",
    )

    verdict = check_batch_record(other, manifest=parse_manifest(_manifest_document()))

    assert [(finding.section, finding.key, finding.reason) for finding in verdict.findings] == [
        ("1", "consent_record_id", MISSING_ID)
    ]


# --------------------------------------------------------------------------- #
# the shape, before a fact can be read
# --------------------------------------------------------------------------- #


def test_a_document_that_is_not_a_batch_record_is_refused_not_checked() -> None:
    """No title, no type line, no status line: it is not a record with findings."""
    with pytest.raises(ApplicationRefusedError) as refused:
        check_batch_record("# Some other record\n\n**Type:** a dated acceptance record.\n")

    assert refused.value.reason.value == SkillRefusal.SKILL_BATCH_RECORD_INVALID.value
    assert "title" in refused.value.detail


def test_a_record_with_a_section_missing_is_refused() -> None:
    """A section that is absent is a fact a reader cannot tell from one that agrees."""
    without = _RECORD.split("## 4. The verification")[0] + "## 5. Publication and retirement\n"

    verdict = check_batch_record(without)

    assert "batch_record_shape_invalid" in {finding.reason for finding in verdict.findings}


def test_a_key_the_template_does_not_have_is_a_finding() -> None:
    """An unknown key is a fact the checker does not read, so it is not skipped."""
    extra = _RECORD.replace(
        "- roster: roster-v3; advisor 1, student 1",
        "- roster: roster-v3; advisor 1, student 1\n- mentor_name: withheld",
    )

    verdict = check_batch_record(extra)

    assert [(finding.section, finding.key) for finding in verdict.findings] == [
        ("1", "mentor_name")
    ]


def test_a_status_outside_the_template_vocabulary_is_refused() -> None:
    """A status a reader cannot classify is not a verification."""
    odd = _RECORD.replace("**Status:** verified.", "**Status:** mostly fine.")

    verdict = check_batch_record(odd)

    assert [finding.key for finding in verdict.findings] == ["status"]


def test_a_count_that_is_prose_is_refused_rather_than_parsed() -> None:
    """A compound line is prose to this reader, and prose cannot be compared."""
    compound = _RECORD.replace(
        "- revision_event_count: 6", "- revision_event_count: 6 (from two versions)"
    )

    verdict = check_batch_record(compound)

    assert [finding.key for finding in verdict.findings] == ["revision_event_count"]
    assert verdict.findings[0].reason == COUNT_MISMATCH


# --------------------------------------------------------------------------- #
# the two readings, and the command's own
# --------------------------------------------------------------------------- #


def test_the_refusing_read_names_the_first_finding_and_the_checker_names_them_all() -> None:
    """A command exits once; a witness reads everything the record got wrong."""
    broken = _RECORD.replace("- consent_record_id: consent-2026-12-15-01\n", "").replace(
        "- decision_count: 2\n", "- decision_count: 9\n"
    )

    verdict = check_batch_record(broken)
    assert len(verdict.findings) > 1

    with pytest.raises(ApplicationRefusedError) as refused:
        require_batch_record(broken)
    assert refused.value.reason.value == SkillRefusal.SKILL_BATCH_RECORD_REFUSED.value
    assert verdict.findings[0].message in refused.value.detail


def test_the_clean_record_passes_the_refusing_read() -> None:
    """The reading the command uses agrees with the reading the witnesses use."""
    verdict = require_batch_record(_RECORD, manifest=parse_manifest(_manifest_document()))

    assert verdict.batch_id == "batch-2026-12-15-01"


def test_a_record_file_that_cannot_be_read_is_the_manifest_reader_s_refusal(
    tmp_path: Any,
) -> None:
    """A path with no file is refused by the reader, with the path in the message."""
    with pytest.raises(ApplicationRefusedError) as refused:
        read_manifest(tmp_path / "missing.json")

    assert "missing.json" in refused.value.detail


def test_the_checker_refuses_the_library_s_own_reason() -> None:
    """The vocabulary is the library's, so a caller branches on one name."""
    verdict = check_batch_record(_RECORD.replace("- verdict: verified", "- verdict: maybe"))

    assert [finding.key for finding in verdict.findings] == ["verdict"]
    assert verdict.findings[0].reason == "batch_record_shape_invalid"
    assert _reasons(_RECORD) == []
