"""The revision style a marked-up paper carries: derived, and rendered.

**What this module is.** The pure half of the Skills library. It turns the
chain's facts about a marker's hand into a :class:`StyleProfile` — counts over
closed vocabularies — and renders a profile as the lines a prompt carries. It
reads no store, opens no file and mints no id, so every rule in it is
testable against values and nothing else.

**And what it is not.** It is not a model and it does not paraphrase. A
Skill is a *style*, and the thing the library may keep is the shape of the
hand — how many insertions against how many deletions, how often a paragraph
was compressed rather than reworded, how the feedback was decided on. The
manuscript's words are read to count their lengths and are not kept: a
:class:`MarkerChange` carries a length, never text, and the profile's labels
come from the vocabularies below and from nowhere else.

**Whose hand.** The caller decides which changes are the marker's, by the
chain's own ``actor_kind`` and never by the name a file records. This module
takes what it is given.

The three families
------------------

*Edit kinds* count the marker's tracked changes one by one: an insertion, a
deletion, a move. A change that carries no judgement — a cursor left behind by
an operation at a point, or a run whose formatting changed and whose text did
not — is not a change, and is not counted.

*Phrasing moves* count the **paragraphs** the marker touched, once each. A
paragraph that lost words and gained fewer is a compression; one that gained
more than it lost is an expansion; one that lost and gained about the same is a
reword; a paragraph that only gained is an addition and one that only lost is
a cut; a paragraph the marker moved text into or out of is a reorder. The
measure is characters, and the comparison is integer arithmetic against a
tolerance named in one place.

*Decision patterns* count the marker's feedback, one label each: the review's
verdict where a reviewer has decided, otherwise the chain's response state,
otherwise ``undecided``. The labels are prefixed with the vocabulary they
come from, because the review's ``pending`` and the chain's ``pending`` are
two different facts and one word must not stand for both.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Final

#: The kinds of edit a tracked change can be, in the library's own words.
#: ``moveFrom`` and ``moveTo`` are one act seen from two ends and count once
#: each as a move.
EDIT_KINDS: Final[tuple[str, ...]] = ("insert", "delete", "move")

#: The move a touched paragraph shows, in the order the detail view draws
#: them: what the marker added, what they took away, what they rewrote.
PHRASING_MOVES: Final[tuple[str, ...]] = ("add", "cut", "compress", "expand", "reword", "reorder")

#: What the product records as the decision on one piece of feedback.
#: ``verdict_*`` is the review's own vocabulary
#: (:class:`labcairn.papers.binding.ReviewVerdict`); ``response_*`` is the
#: chain's response state, the vocabulary the ``response_links`` table's own
#: constraint holds; ``undecided`` is the absence of both.
DECISION_PATTERNS: Final[tuple[str, ...]] = (
    "verdict_accepted",
    "verdict_partly_accepted",
    "verdict_rejected",
    "verdict_pending",
    "response_addressed",
    "response_partially_addressed",
    "response_not_addressed",
    "response_pending",
    "undecided",
)

#: The change kinds that are changes. ``formatting_only`` and
#: ``empty_marker`` carry no judgement about the writing and are not counted;
#: a whitespace-only change is a change (a space was inserted) and is.
COUNTED_CHANGE_KINDS: Final[frozenset[str]] = frozenset({"with_text", "whitespace_only"})

#: How much longer one side of a replacement must be than the other, in
#: tenths, before it is a compression or an expansion rather than a reword.
#: One tenth either way: a replacement whose lengths are within ten percent
#: of each other says the same thing in other words.
REWORD_TOLERANCE_TENTHS: Final[int] = 1

_INSERT: Final[str] = "ins"
_DELETE: Final[str] = "del"
_MOVE_FROM: Final[str] = "moveFrom"
_MOVE_TO: Final[str] = "moveTo"


@dataclass(frozen=True, slots=True)
class MarkerChange:
    """One tracked change by the marker, as the profile reads it.

    **No words.** ``text_length`` is the length of the inserted or the
    deleted text in characters; the text itself stays in the chain. A profile
    derived from these values cannot carry the manuscript, whatever the
    caller hands in.
    """

    revision_event_id: str
    version_id: str
    #: ``ins``, ``del``, ``moveFrom`` or ``moveTo``, as the file records it.
    kind: str
    #: One of :data:`labcairn.papers.chain.REVISION_CHANGE_KINDS`.
    change_kind: str
    #: The paragraph the change sits in, or ``None`` when the reader could
    #: not place it in one.
    paragraph: int | None
    text_length: int


@dataclass(frozen=True, slots=True)
class FeedbackDecision:
    """What was decided about one piece of the marker's feedback."""

    feedback_id: str
    pattern: str


@dataclass(frozen=True, slots=True)
class StyleProfile:
    """The style summary: counts over the three closed vocabularies.

    **Every label is from a vocabulary in this module and every value is a
    count.** That is the whole of the "structured fields, not prose" rule: a
    profile has no field a sentence could be written into.
    """

    edit_kinds: tuple[tuple[str, int], ...]
    phrasing_moves: tuple[tuple[str, int], ...]
    decision_patterns: tuple[tuple[str, int], ...]
    #: Counted changes the reader could not place in a paragraph. They are
    #: edits and they are counted as such; they are in no paragraph's move.
    unplaced_change_count: int


def edit_kind_of(kind: str) -> str | None:
    """The library's name for a tracked change's kind, or ``None``.

    ``None`` means the kind is not one this build knows. A caller that gets
    ``None`` is looking at a file written by a newer reader, and a profile
    that silently dropped it would be a profile that quietly under-counts.
    """
    if kind == _INSERT:
        return "insert"
    if kind == _DELETE:
        return "delete"
    if kind in (_MOVE_FROM, _MOVE_TO):
        return "move"
    return None


def decision_pattern(verdict: str | None, response_state: str | None) -> str:
    """The label for one piece of feedback, from what the product recorded.

    **The verdict wins where there is one.** The review's verdict is a
    person's decision about a suggestion; the chain's response state is the
    chain's judgement about whether a change answered the comment. Where both
    exist the decision is the one a person made.

    :raises ValueError: a value is not in the vocabulary it claims to come
        from. The caller turns that into a refusal; this function does not
        guess a label.
    """
    if verdict is not None:
        label = f"verdict_{verdict}"
        if label not in DECISION_PATTERNS:
            raise ValueError(f"{verdict!r} is not a review verdict")
        return label
    if response_state is not None:
        label = f"response_{response_state}"
        if label not in DECISION_PATTERNS:
            raise ValueError(f"{response_state!r} is not a chain response state")
        return label
    return "undecided"


def _ordered(counts: Mapping[str, int], vocabulary: Sequence[str]) -> tuple[tuple[str, int], ...]:
    """The labels that were counted, in the vocabulary's own order."""
    return tuple((label, counts[label]) for label in vocabulary if counts.get(label))


def _move_of(inserted: int, deleted: int, moved: bool) -> str | None:
    """The move one touched paragraph shows, or ``None`` when it shows none."""
    if moved:
        return "reorder"
    if inserted and deleted:
        tenth = REWORD_TOLERANCE_TENTHS
        if deleted * 10 > inserted * (10 + tenth):
            return "compress"
        if inserted * 10 > deleted * (10 + tenth):
            return "expand"
        return "reword"
    if inserted:
        return "add"
    if deleted:
        return "cut"
    return None


def derive_style_profile(
    changes: Iterable[MarkerChange],
    decisions: Iterable[FeedbackDecision],
) -> StyleProfile:
    """The profile the marker's changes and the decisions on their feedback show.

    **Counted once each, and only what carries a judgement.** A change whose
    kind this build does not know is refused rather than dropped: a profile
    is a claim about counts, and a count that skipped a row is wrong without
    saying so.

    :raises ValueError: a change carries a kind outside the reader's
        vocabulary, or a decision a label outside the library's.
    """
    edit_counts: Counter[str] = Counter()
    paragraphs: dict[tuple[str, int], list[int]] = {}
    unplaced = 0
    for change in changes:
        if change.change_kind not in COUNTED_CHANGE_KINDS:
            continue
        edit_kind = edit_kind_of(change.kind)
        if edit_kind is None:
            raise ValueError(f"{change.kind!r} is not a kind of tracked change")
        edit_counts[edit_kind] += 1
        if change.paragraph is None:
            unplaced += 1
            continue
        # [inserted characters, deleted characters, moved or not]
        tally = paragraphs.setdefault((change.version_id, change.paragraph), [0, 0, 0])
        if edit_kind == "insert":
            tally[0] += change.text_length
        elif edit_kind == "delete":
            tally[1] += change.text_length
        else:
            tally[2] = 1

    move_counts: Counter[str] = Counter()
    for inserted, deleted, moved in paragraphs.values():
        move = _move_of(inserted, deleted, bool(moved))
        if move is not None:
            move_counts[move] += 1

    decision_counts: Counter[str] = Counter()
    for decision in decisions:
        if decision.pattern not in DECISION_PATTERNS:
            raise ValueError(f"{decision.pattern!r} is not a decision pattern")
        decision_counts[decision.pattern] += 1

    return StyleProfile(
        edit_kinds=_ordered(edit_counts, EDIT_KINDS),
        phrasing_moves=_ordered(move_counts, PHRASING_MOVES),
        decision_patterns=_ordered(decision_counts, DECISION_PATTERNS),
        unplaced_change_count=unplaced,
    )


def render_style_summary(display_name: str, version: int, profile: StyleProfile) -> tuple[str, ...]:
    """The lines a prompt carries for a selected skill.

    **Counts, labels and the skill's own pseudonym, and nothing else.** The
    lines are composed here rather than by the caller so that the one place
    that turns a profile into words is this function, and a witness can
    assert on it directly.
    """
    return (
        f"Selected revision style: {display_name} (version {version})",
        "Edit kinds (tracked changes): " + _counts(profile.edit_kinds),
        "Phrasing moves (paragraphs touched): " + _counts(profile.phrasing_moves),
        "Decision patterns (pieces of feedback): " + _counts(profile.decision_patterns),
    )


def _counts(counts: Sequence[tuple[str, int]]) -> str:
    if not counts:
        return "none"
    return ", ".join(f"{label} {count}" for label, count in counts)


__all__ = [
    "COUNTED_CHANGE_KINDS",
    "DECISION_PATTERNS",
    "EDIT_KINDS",
    "PHRASING_MOVES",
    "REWORD_TOLERANCE_TENTHS",
    "FeedbackDecision",
    "MarkerChange",
    "StyleProfile",
    "decision_pattern",
    "derive_style_profile",
    "edit_kind_of",
    "render_style_summary",
]
