"""The manuscript revision round, declared: four bounded stages, in order.

**This is the plan the product serves.** A task in this tree is a revision
round on a manuscript: the original is imported, a model is asked what it
suggests about the comments, the approved changes are applied, and the four
deliverables are exported. :func:`labcairn.application.stages.read_plan` answers
from this declaration, and every stage row the round's writers write is named
here — the two are one vocabulary, and
``tests/test_declared_workflow_is_executed.py`` is what keeps them one.

**Why this is not a** :class:`~labcairn.skills.declaration.SkillDeclaration`.
The report line's declaration is a typed port graph for an orchestrator that no
product path calls; a round is a different thing and forcing it through that
shape would declare ports the round does not have and artefacts
(:class:`~labcairn.skills.artifacts.ArtifactKind`) nothing constructs. What the
round needs is smaller: the names, their order, and the store rows each name
reads its progress from. That is all this module holds, and it is validated on
import so a malformed declaration fails here rather than in a plan.

**A stage and its rows.** A declared stage is a step of the plan; a row is a
name a writer writes a :class:`~labcairn.runtime.lifecycle.Stage` under. Three
stages are one row each. ``apply`` is two, because the apply is two
approval-gated effects that run and are asked for separately — the independent
copy and the publication — and a plan that collapsed them would report an apply
as done while its publication was still waiting for a human.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import Final


class RoundStage(StrEnum):
    """The round's four stages, in the order a round runs them."""

    IMPORT = "import"
    SUGGEST = "suggest"
    APPLY = "apply"
    EXPORT = "export"


#: The row the import's receipt is written under.
IMPORT_ROW: Final[str] = "import"
#: The row every ask for a model's suggestion is written under, whoever asks:
#: the desk's per-opinion approvals, the CLI's own command and the role run.
SUGGEST_ROW: Final[str] = "suggest"
#: The two rows the apply's effects run under, in the order they happen.
APPLY_COPY_ROW: Final[str] = "revision-copy"
APPLY_PUBLICATION_ROW: Final[str] = "revision-publication"
#: The row the deliverables' export is written under.
EXPORT_ROW: Final[str] = "export"

#: What the plan calls itself. The round is not the report skill and does not
#: borrow its id: a reader who saw the report's id on a revision round's plan
#: would be reading a declaration nothing in the round implements.
ROUND_PLAN_ID: Final[str] = "labcairn.manuscript-revision-round.v1"


@dataclass(frozen=True, slots=True)
class RoundStageSpec:
    """One declared stage, and the store rows its progress is read from."""

    stage: RoundStage
    rows: tuple[str, ...]


ROUND_STAGES: Final[tuple[RoundStageSpec, ...]] = (
    RoundStageSpec(RoundStage.IMPORT, (IMPORT_ROW,)),
    RoundStageSpec(RoundStage.SUGGEST, (SUGGEST_ROW,)),
    RoundStageSpec(RoundStage.APPLY, (APPLY_COPY_ROW, APPLY_PUBLICATION_ROW)),
    RoundStageSpec(RoundStage.EXPORT, (EXPORT_ROW,)),
)


def validate_round_stages(stages: Iterable[RoundStageSpec]) -> None:
    """Refuse a declaration that is not the round's four stages in its order.

    :raises ValueError: the order is not the enum's, a stage is missing or
        repeated, a stage reads no row, a row is blank, or one row is claimed
        by two stages — for then one stage's progress would be another's.
    """
    declared = tuple(stages)
    order = tuple(spec.stage for spec in declared)
    if order != tuple(RoundStage):
        raise ValueError(
            f"the round's stages are {list(RoundStage)} in that order, not {list(order)}"
        )
    claimed: dict[str, RoundStage] = {}
    for spec in declared:
        if not spec.rows:
            raise ValueError(f"the stage {spec.stage.value!r} reads no row, so it can never move")
        for row in spec.rows:
            if not row:
                raise ValueError(f"the stage {spec.stage.value!r} reads a row with no name")
            if row in claimed:
                raise ValueError(
                    f"the row {row!r} is read by both {claimed[row].value!r} and "
                    f"{spec.stage.value!r}, so the two cannot be told apart"
                )
            claimed[row] = spec.stage


def round_plan_digest() -> str:
    """The declaration's own digest: its id, its stages, their order and rows.

    The plan carries it so a reader can tell which declaration answered, and a
    declaration that changed is a different digest rather than the same plan
    with a different shape.
    """
    canonical = json.dumps(
        {
            "plan_id": ROUND_PLAN_ID,
            "stages": [
                {"stage": spec.stage.value, "rows": list(spec.rows)} for spec in ROUND_STAGES
            ],
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


validate_round_stages(ROUND_STAGES)
