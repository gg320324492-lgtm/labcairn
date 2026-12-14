"""The comparison (O4): a Skill detail against its batch manifest.

**What is under test.** :mod:`labcairn.skill_library.manifest` (a manifest is
a usable document or it is refused) and
:mod:`labcairn.skill_library.compare` (a detail and a manifest compared field
by field, and the fields that differ named).

**Both sides are values, and that is the point.** A manifest is parsed from
the JSON document a batch keeps, and a detail is built field by field, so a
witness hands the comparison a pair of documents and reads what it said. The
detail built here is shaped exactly like the library's own — the counts are
the ones the chain fixture produces, asserted independently in
``tests/test_skill_library_api.py`` — and the prompt lines are rendered by the
product's own ``render_style_summary``.

**The manifests here are synthetic.** The project ids, version ids and the
consent id are this file's. No real batch is compared, and nothing here is
copied from a manuscript.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from labcairn.application.refusal import ApplicationRefusedError
from labcairn.application.skill_library import SkillCount, SkillDetail, SkillProvenance
from labcairn.skill_library.compare import (
    COMPARED_FIELDS,
    SkillQualityReport,
    compare_skill_to_manifest,
)
from labcairn.skill_library.manifest import parse_manifest, read_manifest
from labcairn.skill_library.refusals import SkillRefusal
from labcairn.skill_library.style import (
    DECISION_PATTERNS,
    EDIT_KINDS,
    PHRASING_MOVES,
    StyleProfile,
    render_style_summary,
)

pytestmark = pytest.mark.unit

_MOMENT = "2026-12-15T00:00:00Z"

#: The counts the chain fixture's marker hand produces; read from
#: ``tests/test_skill_library_api.py``'s own assertion, which is the chain's
#: independent read of the same rows.
_EDIT_KINDS = {"insert": 3, "delete": 3, "move": 0}
_PHRASING_MOVES = {"add": 0, "cut": 0, "compress": 1, "expand": 1, "reword": 1, "reorder": 0}
_DECISIONS = {
    "verdict_accepted": 0,
    "verdict_partly_accepted": 0,
    "verdict_rejected": 1,
    "verdict_pending": 0,
    "response_addressed": 1,
    "response_partially_addressed": 0,
    "response_not_addressed": 0,
    "response_pending": 0,
    "undecided": 0,
}
_PROVENANCE = {
    "decision": 2,
    "edit_action": 1,
    "feedback_event": 2,
    "revision_event": 6,
}


def _counts(vocabulary: tuple[str, ...], counts: dict[str, int]) -> list[dict[str, Any]]:
    return [{"label": label, "count": counts[label]} for label in vocabulary]


def _manifest_document(**overrides: Any) -> dict[str, Any]:
    """A manifest for the chain fixture's batch, with any field replaced."""
    document: dict[str, Any] = {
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
        "edit_kinds": _counts(EDIT_KINDS, _EDIT_KINDS),
        "phrasing_moves": _counts(PHRASING_MOVES, _PHRASING_MOVES),
        "decision_patterns": _counts(DECISION_PATTERNS, _DECISIONS),
        "provenance": [
            {"source_kind": kind, "source_count": _PROVENANCE[kind]} for kind in sorted(_PROVENANCE)
        ],
    }
    document.update(overrides)
    return document


def _a_detail(**overrides: Any) -> SkillDetail:
    """A detail shaped like the library's own, with any field replaced.

    **The prompt lines are rendered from the counts the detail ends up with**,
    not from the fixture's — so a witness that changes one count changes the
    lines too, and a prompt difference is never an artefact of the fixture
    disagreeing with itself.
    """
    families: dict[str, dict[str, int]] = {
        "edit_kinds": dict(_EDIT_KINDS),
        "phrasing_moves": dict(_PHRASING_MOVES),
        "decision_patterns": dict(_DECISIONS),
    }
    values: dict[str, Any] = {
        "skill_id": "01930000-0000-7000-8000-000000000001",
        "organization_id": "org-1",
        "display_name": "advisor-2",
        "version": 1,
        "status": "active",
        "source_project_count": 1,
        "source_version_count": 2,
        "feedback_event_count": 2,
        "revision_event_count": 6,
        "decision_count": 2,
        "edit_action_count": 1,
        "selected_round_count": 0,
        "distilled_by": "account-1",
        "distilled_by_display_name": "Operator",
        "created_at": _MOMENT,
        "archived_at": None,
        "unplaced_change_count": 0,
        "provenance": tuple(
            SkillProvenance(source_kind=kind, source_count=_PROVENANCE[kind])
            for kind in sorted(_PROVENANCE)
        ),
    }
    values.update(overrides)
    for family in families:
        entries = values.get(family)
        if entries is not None:
            families[family] = {entry.label: entry.count for entry in entries}
    profile = StyleProfile(
        edit_kinds=tuple(families["edit_kinds"].items()),
        phrasing_moves=tuple(families["phrasing_moves"].items()),
        decision_patterns=tuple(families["decision_patterns"].items()),
        unplaced_change_count=int(values["unplaced_change_count"]),
    )
    for family in families:
        if family not in overrides:
            values[family] = tuple(
                SkillCount(label=label, count=count) for label, count in families[family].items()
            )
    values.setdefault(
        "prompt_summary",
        render_style_summary(str(values["display_name"]), int(values["version"]), profile),
    )
    return SkillDetail.model_validate(values)


# --------------------------------------------------------------------------- #
# the manifest is a usable document, or it is refused
# --------------------------------------------------------------------------- #


def test_a_manifest_that_matches_the_batch_parses() -> None:
    """The document the batch keeps parses into the model the comparison reads."""
    manifest = parse_manifest(_manifest_document())

    assert manifest.consent_record_id == "consent-2026-12-15-01"
    assert manifest.mentor_role_label == "mentor-a"
    assert manifest.source_project_count == 1
    assert {entry.label: entry.count for entry in manifest.edit_kinds} == _EDIT_KINDS


def test_a_manifest_that_omits_the_consent_id_is_refused() -> None:
    """A batch with no consent record does not reach station 3, so a manifest for it is not one."""
    document = _manifest_document()
    del document["consent_record_id"]

    with pytest.raises(ApplicationRefusedError) as refused:
        parse_manifest(document)
    assert refused.value.reason is not None
    assert "consent_record_id" in refused.value.detail


def test_a_manifest_with_a_persons_name_is_refused() -> None:
    """The manifest is a document the repository may carry, so a name is not a display name."""
    with pytest.raises(ApplicationRefusedError) as refused:
        parse_manifest(_manifest_document(display_name="Prof. Lin"))

    assert "role pseudonym" in refused.value.detail


def test_a_manifest_with_a_partial_vocabulary_is_refused() -> None:
    """A family with a label missing is a family the comparison cannot read whole."""
    document = _manifest_document()
    document["edit_kinds"] = [entry for entry in document["edit_kinds"] if entry["label"] != "move"]

    with pytest.raises(ApplicationRefusedError) as refused:
        parse_manifest(document)
    assert "move" in refused.value.detail


def test_a_manifest_file_that_is_not_json_is_refused_and_says_which_file(
    tmp_path: Any,
) -> None:
    """A comparison against a broken document is refused, not run against nothing."""
    path = tmp_path / "manifest.json"
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(ApplicationRefusedError) as refused:
        read_manifest(path)
    assert path.name in refused.value.detail


def test_the_manifest_refusal_is_the_library_s_own_reason() -> None:
    """The vocabulary is the library's, so a caller branches on one name."""
    with pytest.raises(ApplicationRefusedError) as refused:
        parse_manifest({"format": "labcairn.skill-manifest/1"})

    assert refused.value.reason.value == SkillRefusal.SKILL_MANIFEST_INVALID.value


# --------------------------------------------------------------------------- #
# the comparison itself
# --------------------------------------------------------------------------- #


def test_a_matching_detail_and_manifest_agree_on_every_field() -> None:
    """The clean answer: every compared field agrees and nothing is reported."""
    report = compare_skill_to_manifest(_a_detail(), parse_manifest(_manifest_document()))

    assert report.agrees
    assert set(report.agreed_fields) == {*COMPARED_FIELDS, "prompt_summary"}
    assert report.differing_fields == ()
    assert report.consent_record_id == "consent-2026-12-15-01"


def test_a_count_that_differs_is_named_with_both_values_and_the_gap() -> None:
    """The report says which field, what the manifest said, what the detail says."""
    manifest = parse_manifest(_manifest_document(revision_event_count=7))

    report = compare_skill_to_manifest(_a_detail(), manifest)

    assert not report.agrees
    (difference,) = report.differing_fields
    assert difference.field == "revision_event_count"
    assert difference.manifest_value == "7"
    assert difference.detail_value == "6"
    assert difference.difference == -1
    assert "revision_event_count" not in report.agreed_fields


def test_a_label_that_moved_is_a_difference_in_the_family() -> None:
    """One edit-kind count that moved makes the edit_kinds family disagree."""
    document = _manifest_document()
    for entry in document["edit_kinds"]:
        if entry["label"] == "insert":
            entry["count"] = 4
    report = compare_skill_to_manifest(_a_detail(), parse_manifest(document))

    assert [entry.field for entry in report.differing_fields] == ["edit_kinds.insert"]
    assert report.differing_fields[0].difference == -1
    assert "edit_kinds" not in report.agreed_fields


def test_a_family_with_a_label_missing_is_reported_not_passed_over() -> None:
    """A label present on one side only is a difference, not an agreement."""
    detail = _a_detail(
        edit_kinds=tuple(entry for entry in _a_detail().edit_kinds if entry.label != "move")
    )

    report = compare_skill_to_manifest(detail, parse_manifest(_manifest_document()))

    assert [entry.field for entry in report.differing_fields] == ["edit_kinds.move"]
    assert report.differing_fields[0].manifest_value == "0"
    assert report.differing_fields[0].detail_value == "absent"


def test_a_label_outside_the_vocabulary_is_reported_as_a_drift() -> None:
    """A fourth edit kind nothing expected is the vocabulary drift §7.1 names."""
    detail = _a_detail(edit_kinds=(*_a_detail().edit_kinds, SkillCount(label="transpose", count=2)))

    report = compare_skill_to_manifest(detail, parse_manifest(_manifest_document()))

    assert [entry.field for entry in report.differing_fields] == ["edit_kinds.transpose"]
    assert "edit_kinds" not in report.agreed_fields


def test_a_prompt_line_a_model_composed_is_a_difference_and_is_not_copied() -> None:
    """The prompt must hold counts and the pseudonym; a sentence shows up as differing.

    **The report must not become a second place the sentence is kept**, so
    the difference names the line's number and its label word, and the
    witness asserts the composed words do not appear anywhere in the report.
    """
    composed = "The marker prefers a gentler tone throughout the discussion."
    detail = _a_detail(
        prompt_summary=(*_a_detail().prompt_summary[:1], composed),
    )

    report = compare_skill_to_manifest(detail, parse_manifest(_manifest_document()))

    assert [entry.field for entry in report.differing_fields] == ["prompt_summary.line2"]
    rendered = json.dumps(report.model_dump(), default=str)
    assert "gentler" not in rendered
    assert "prompt_summary" not in report.agreed_fields


def test_the_report_carries_no_sentence_from_the_manuscript() -> None:
    """Every value the report prints is a label, a count or a field name."""
    report = compare_skill_to_manifest(
        _a_detail(), parse_manifest(_manifest_document(revision_event_count=99))
    )
    dumped = report.model_dump()
    for difference in dumped["differing_fields"]:
        for value in (difference["manifest_value"], difference["detail_value"]):
            assert len(value) <= 40
            assert " " not in value or difference["field"] != "prompt_summary.line2"


def test_agreement_is_derived_and_cannot_disagree_with_the_list() -> None:
    """``agrees`` is computed from the differences, so it cannot be stored wrong.

    **It appears in the serialised report and cannot be supplied to it.** A
    document that said ``agrees: true`` beside a differing field would be
    two facts that disagree; this model refuses that pair instead of holding
    it, because ``agrees`` is computed and the model forbids unknown inputs.
    """
    differing = compare_skill_to_manifest(
        _a_detail(version=2), parse_manifest(_manifest_document())
    )
    dumped = differing.model_dump()
    assert dumped["agrees"] is False
    assert [entry["field"] for entry in dumped["differing_fields"]] == ["version"]

    with pytest.raises(ValueError):
        SkillQualityReport.model_validate(dict(dumped, agrees=True))

    agreeing = compare_skill_to_manifest(_a_detail(), parse_manifest(_manifest_document()))
    assert agreeing.agrees is True
