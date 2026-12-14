"""The Skills library: a revision style distilled from marked-up papers.

**What a Skill is.** The shape of a marker's hand — the kinds of edits they
make, their phrasing moves, the decisions recorded on their feedback — kept
as counts over closed vocabularies, with a provenance row for every chain row
the counts came from. It is not a person's raw material and it holds no
person's name: the skill is called by a role pseudonym, and its sources are
named by the chain's own ids.

**Where each half lives.**

:mod:`~labcairn.skill_library.style`
    The pure derivation and the rendering. No store, no file, no id.
:mod:`~labcairn.skill_library.models`
    The tables. No column a sentence of the manuscript could be written into.
:mod:`~labcairn.skill_library.refusals`
    The library's own reasons for refusing.

The operations that read and write these tables are the application layer's,
in :mod:`labcairn.application.skill_library`, so a surface reaches the
library through the layer or not at all.
"""

from __future__ import annotations

from labcairn.skill_library.models import (
    CONSENT_SCOPES,
    SKILL_SOURCE_KINDS,
    SKILL_STATUSES,
    RoundSkillSelectionRow,
    SkillConsentRow,
    SkillDecisionPatternRow,
    SkillEditKindRow,
    SkillPhrasingMoveRow,
    SkillRow,
    SkillSourceRow,
)
from labcairn.skill_library.refusals import SkillRefusal
from labcairn.skill_library.style import (
    COUNTED_CHANGE_KINDS,
    DECISION_PATTERNS,
    EDIT_KINDS,
    PHRASING_MOVES,
    REWORD_TOLERANCE_TENTHS,
    FeedbackDecision,
    MarkerChange,
    StyleProfile,
    decision_pattern,
    derive_style_profile,
    edit_kind_of,
    render_style_summary,
)

__all__ = [
    "CONSENT_SCOPES",
    "COUNTED_CHANGE_KINDS",
    "DECISION_PATTERNS",
    "EDIT_KINDS",
    "PHRASING_MOVES",
    "REWORD_TOLERANCE_TENTHS",
    "SKILL_SOURCE_KINDS",
    "SKILL_STATUSES",
    "FeedbackDecision",
    "MarkerChange",
    "RoundSkillSelectionRow",
    "SkillConsentRow",
    "SkillDecisionPatternRow",
    "SkillEditKindRow",
    "SkillPhrasingMoveRow",
    "SkillRefusal",
    "SkillRow",
    "SkillSourceRow",
    "StyleProfile",
    "decision_pattern",
    "derive_style_profile",
    "edit_kind_of",
    "render_style_summary",
]
