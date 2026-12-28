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

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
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

_EXPORTS: dict[str, str] = {
    "CONSENT_SCOPES": "labcairn.skill_library.models",
    "SKILL_SOURCE_KINDS": "labcairn.skill_library.models",
    "SKILL_STATUSES": "labcairn.skill_library.models",
    "RoundSkillSelectionRow": "labcairn.skill_library.models",
    "SkillConsentRow": "labcairn.skill_library.models",
    "SkillDecisionPatternRow": "labcairn.skill_library.models",
    "SkillEditKindRow": "labcairn.skill_library.models",
    "SkillPhrasingMoveRow": "labcairn.skill_library.models",
    "SkillRow": "labcairn.skill_library.models",
    "SkillSourceRow": "labcairn.skill_library.models",
    "SkillRefusal": "labcairn.skill_library.refusals",
    "COUNTED_CHANGE_KINDS": "labcairn.skill_library.style",
    "DECISION_PATTERNS": "labcairn.skill_library.style",
    "EDIT_KINDS": "labcairn.skill_library.style",
    "PHRASING_MOVES": "labcairn.skill_library.style",
    "REWORD_TOLERANCE_TENTHS": "labcairn.skill_library.style",
    "FeedbackDecision": "labcairn.skill_library.style",
    "MarkerChange": "labcairn.skill_library.style",
    "StyleProfile": "labcairn.skill_library.style",
    "decision_pattern": "labcairn.skill_library.style",
    "derive_style_profile": "labcairn.skill_library.style",
    "edit_kind_of": "labcairn.skill_library.style",
    "render_style_summary": "labcairn.skill_library.style",
}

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


def __getattr__(name: str) -> Any:
    """Resolve one exported name from the module that owns it."""
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = importlib.import_module(module_name)
    value = getattr(module, name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """The exported names and the loaded globals, so ``dir()`` is not a lie."""
    return sorted(set(globals()) | set(__all__))
