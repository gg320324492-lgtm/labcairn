"""The comparison a curator runs at station 4: a detail against a manifest.

**What this module is.** O4 of the curation runbook
(`docs/plans/skill-curation-runbook-2026-12-14.md` §12): *"a read that
compares a ``SkillDetail`` with a manifest and says which fields differ.
Until it exists, the curator compares the fields by hand and records the
result."* This is that read. It is pure — two values in, one report out — so
a witness can hand it a pair of documents and read what it said, without a
store, a session or a distillation.

**What is compared, field by field.** Every field §7.1's checklist names,
and each one is either *exactly equal* or *the same set/label with a count
that differs*:

===========================  =============================================
manifest field               the detail's field
===========================  =============================================
``display_name``             ``display_name``
``version``                  ``version``
``status``                   ``status``
``source_project_count``     ``source_project_count``
``source_version_count``     ``source_version_count``
``feedback_event_count``     ``feedback_event_count``
``revision_event_count``     ``revision_event_count``
``decision_count``           ``decision_count``
``edit_action_count``        ``edit_action_count``
``unplaced_change_count``    ``unplaced_change_count``
``edit_kinds``               ``edit_kinds``
``phrasing_moves``           ``phrasing_moves``
``decision_patterns``        ``decision_patterns``
``provenance``               ``provenance``
===========================  =============================================

**And the two properties §7.1 says must hold even when every count
matches**, checked here rather than left to the reader:

* **the provenance reaches only the batch's versions** — the detail's
  provenance rows are counts by kind, so this comparison holds the counts;
  the rows' ids are the library's own and are held by the API's witnesses.
  What this module can and does hold is the weaker, still useful property
  that the detail carries a row for every kind the manifest expects;
* **the prompt summary holds only counts and the pseudonym** — re-rendered
  from the detail's own counts and compared to the detail's own lines, so a
  sentence a model composed shows up as a differing field.

**What is deliberately not compared.** The ids, the organization, the
timestamps, the selection count and the author's display name are minted by
the store; a manifest that predicted them would be a manifest predicting an
id. A reader who wants them reads the detail.

**The verdict is not a score.** ``§7.3`` says no quality score is invented
and no model judges the style: this report says *which facts differ*, and
the curator writes the verdict in words. :attr:`SkillQualityReport.agrees` is
the only judgement here, and it is the plain one — no field differs.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Final

from pydantic import computed_field

from labcairn.application.models import Result
from labcairn.application.skill_library import SkillCount, SkillDetail
from labcairn.skill_library.manifest import ManifestCount, SkillManifest
from labcairn.skill_library.style import (
    DECISION_PATTERNS,
    EDIT_KINDS,
    PHRASING_MOVES,
    StyleProfile,
    render_style_summary,
)

#: The fields the comparison reads, in the order §7.1's checklist lists them.
COMPARED_FIELDS: Final[tuple[str, ...]] = (
    "display_name",
    "version",
    "status",
    "source_project_count",
    "source_version_count",
    "feedback_event_count",
    "revision_event_count",
    "decision_count",
    "edit_action_count",
    "unplaced_change_count",
    "edit_kinds",
    "phrasing_moves",
    "decision_patterns",
    "provenance",
)


class FieldDifference(Result):
    """One field that does not agree, with both sides and the count gap.

    ``manifest_value`` and ``detail_value`` are **counts and labels or a
    scalar**, and never a sentence: the worst a mismatched prompt line says
    is its line number and its label word, which is what §7.1 asks a reader
    to notice ("a sentence, a paraphrase, or a line a model composed") without
    this report becoming a second place a sentence is kept.
    """

    field: str
    manifest_value: str
    detail_value: str
    #: For the counted fields only, ``detail - manifest``. Zero for a field
    #: that is compared as one value; ``None`` where a difference has no
    #: single arithmetic sign (a label present on one side and absent on
    #: the other), or for a field that holds no counts at all.
    difference: int | None = None


class SkillQualityReport(Result):
    """One comparison's answer: the fields that agree, and the ones that do not."""

    #: The manifest's own facts, echoed so a reader knows what was compared
    #: without opening the manifest again.
    consent_record_id: str
    display_name: str
    version: int
    #: The fields that agree, in :data:`COMPARED_FIELDS` order.
    agreed_fields: tuple[str, ...]
    #: The fields that do not, in :data:`COMPARED_FIELDS` order.
    differing_fields: tuple[FieldDifference, ...]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def agrees(self) -> bool:
        """Whether every compared field agreed.

        **A property, not a field.** A boolean stored beside the list of
        differences is a second fact that could disagree with the first;
        this one cannot.
        """
        return not self.differing_fields


def compare_skill_to_manifest(detail: SkillDetail, manifest: SkillManifest) -> SkillQualityReport:
    """Compare a Skill detail to the manifest its batch was imported with.

    The answer names every field that differs and why; a field that agrees
    is named once, by name, in :attr:`SkillQualityReport.agreed_fields`.
    """
    differing: list[FieldDifference] = []

    for field in (
        "display_name",
        "version",
        "status",
        "source_project_count",
        "source_version_count",
        "feedback_event_count",
        "revision_event_count",
        "decision_count",
        "edit_action_count",
        "unplaced_change_count",
    ):
        expected = getattr(manifest, field)
        actual = getattr(detail, field)
        if expected != actual:
            difference = actual - expected if isinstance(expected, int) else None
            differing.append(
                FieldDifference(
                    field=field,
                    manifest_value=str(expected),
                    detail_value=str(actual),
                    difference=difference,
                )
            )

    differing.extend(
        _count_differences(
            "edit_kinds",
            _labelled(manifest.edit_kinds),
            _labelled(detail.edit_kinds),
            expected_vocabulary=EDIT_KINDS,
        )
    )
    differing.extend(
        _count_differences(
            "phrasing_moves",
            _labelled(manifest.phrasing_moves),
            _labelled(detail.phrasing_moves),
            expected_vocabulary=PHRASING_MOVES,
        )
    )
    differing.extend(
        _count_differences(
            "decision_patterns",
            _labelled(manifest.decision_patterns),
            _labelled(detail.decision_patterns),
            expected_vocabulary=DECISION_PATTERNS,
        )
    )
    differing.extend(
        _count_differences(
            "provenance",
            {entry.source_kind: entry.source_count for entry in manifest.provenance},
            {entry.source_kind: entry.source_count for entry in detail.provenance},
            expected_vocabulary=tuple(entry.source_kind for entry in manifest.provenance),
        )
    )

    prompt_difference = _prompt_summary_difference(detail)
    if prompt_difference is not None:
        differing.append(prompt_difference)

    # A field is agreed when nothing reported against it differs. A counted
    # family reports its labels as `edit_kinds.insert`, and the prompt its
    # lines as `prompt_summary.line2`, so the match is on the family's
    # prefix: a label that moved makes the family disagree.
    agreed = tuple(
        field
        for field in (*COMPARED_FIELDS, "prompt_summary")
        if not any(
            entry.field == field or entry.field.startswith(f"{field}.") for entry in differing
        )
    )
    return SkillQualityReport(
        consent_record_id=manifest.consent_record_id,
        display_name=manifest.display_name,
        version=manifest.version,
        agreed_fields=agreed,
        differing_fields=tuple(differing),
    )


def _labelled(entries: Sequence[SkillCount | ManifestCount]) -> dict[str, int]:
    """``{label: count}`` for either side.

    The manifest's counts and the detail's are two models with the same two
    fields — :class:`~labcairn.skill_library.manifest.ManifestCount` and
    :class:`~labcairn.application.skill_library.SkillCount` — because each is
    the shape its own reader produces. This is the one place they are read as
    one thing, and it reads only the fields they share.
    """
    return {entry.label: entry.count for entry in entries}


def _count_differences(
    field: str,
    expected: dict[str, int],
    actual: dict[str, int],
    *,
    expected_vocabulary: Sequence[str],
) -> list[FieldDifference]:
    """A label present on one side only, or a count that differs.

    **A label outside the vocabulary is reported as missing and as
    unknown**, ever as one difference: "kinds agree" over a detail that
    carries a fourth kind nothing expected is the answer that hides a
    vocabulary drift, which is exactly §7.1's defect.
    """
    found: list[FieldDifference] = []
    for label in expected_vocabulary:
        if label not in expected:
            found.append(
                FieldDifference(
                    field=f"{field}.{label}",
                    manifest_value="absent",
                    detail_value=str(actual.get(label, "absent")),
                    difference=None,
                )
            )
        elif label not in actual:
            found.append(
                FieldDifference(
                    field=f"{field}.{label}",
                    manifest_value=str(expected[label]),
                    detail_value="absent",
                    difference=None,
                )
            )
        elif expected[label] != actual[label]:
            found.append(
                FieldDifference(
                    field=f"{field}.{label}",
                    manifest_value=str(expected[label]),
                    detail_value=str(actual[label]),
                    difference=actual[label] - expected[label],
                )
            )
    for label in sorted(set(actual) - set(expected) - set(expected_vocabulary)):
        found.append(
            FieldDifference(
                field=f"{field}.{label}",
                manifest_value="absent",
                detail_value=str(actual[label]),
                difference=None,
            )
        )
    return found


def _prompt_summary_difference(detail: SkillDetail) -> FieldDifference | None:
    """Whether the detail's prompt lines are the ones its own counts render.

    **The property is §7.1's second must-check.** A prompt summary holds
    counts and the pseudonym and nothing else. Re-rendering it from the
    detail's own counts and comparing the two tuples is what makes "a line a
    model composed" a difference rather than a reader's chore.

    The values put in the report are the differing line's **number** and,
    where both sides have one, its **first label word** — never the line.
    A line that differs because it carries a sentence is reported as
    differing without the sentence being copied into the report.
    """
    profile = StyleProfile(
        edit_kinds=tuple((entry.label, entry.count) for entry in detail.edit_kinds),
        phrasing_moves=tuple((entry.label, entry.count) for entry in detail.phrasing_moves),
        decision_patterns=tuple((entry.label, entry.count) for entry in detail.decision_patterns),
        unplaced_change_count=detail.unplaced_change_count,
    )
    expected = render_style_summary(detail.display_name, detail.version, profile)
    actual = detail.prompt_summary
    if tuple(expected) == tuple(actual):
        return None
    for index, (want, got) in enumerate(zip(expected, actual, strict=False), start=1):
        if want != got:
            return FieldDifference(
                field=f"prompt_summary.line{index}",
                manifest_value=_line_label(want),
                detail_value=_line_label(got),
                difference=None,
            )
    # One side is longer than the other: the count of lines is the difference.
    return FieldDifference(
        field="prompt_summary.line_count",
        manifest_value=str(len(expected)),
        detail_value=str(len(actual)),
        difference=len(actual) - len(expected),
    )


def _line_label(line: str) -> str:
    """The word a prompt line is about, and never the line itself."""
    for prefix in (
        "Selected revision style",
        "Edit kinds",
        "Phrasing moves",
        "Decision patterns",
    ):
        if line.startswith(prefix):
            return prefix
    first = line.strip().split(" ", 1)[0]
    return first[:40] if first else "(empty)"


__all__ = [
    "COMPARED_FIELDS",
    "FieldDifference",
    "SkillQualityReport",
    "compare_skill_to_manifest",
]
