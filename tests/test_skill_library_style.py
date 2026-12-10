"""The style derivation's rules, against values and nothing else.

**What is under test.** :mod:`labcairn.skill_library.style` turns a marker's
tracked changes and the decisions on their feedback into counts over closed
vocabularies. It reads no store and opens no file, so every rule in it is a
rule about values, and every witness here is a value in and a count out.

**Why these are the witnesses.** Each test breaks one rule on purpose and
reads what the profile says, so the rule is held by a failure rather than by
a sentence: a paragraph that lost more than it gained is a compression, a
change that carries no judgement is not a change, a change with no paragraph
is an edit and no move, and a kind or a verdict this build does not know is
refused rather than dropped.
"""

from __future__ import annotations

import pytest

from labcairn.skill_library.style import (
    DECISION_PATTERNS,
    EDIT_KINDS,
    PHRASING_MOVES,
    FeedbackDecision,
    MarkerChange,
    decision_pattern,
    derive_style_profile,
    edit_kind_of,
    render_style_summary,
)

pytestmark = pytest.mark.unit


def _change(
    kind: str,
    *,
    length: int,
    paragraph: int | None = 0,
    version_id: str = "ver-1",
    change_kind: str = "with_text",
    event_id: str | None = None,
) -> MarkerChange:
    """One change, as the profile reads it. No words: only a length."""
    return MarkerChange(
        revision_event_id=event_id or f"{version_id}:{kind}:{paragraph}:{length}",
        version_id=version_id,
        kind=kind,
        change_kind=change_kind,
        paragraph=paragraph,
        text_length=length,
    )


def _moves(changes: tuple[MarkerChange, ...]) -> dict[str, int]:
    return dict(derive_style_profile(changes, ()).phrasing_moves)


def test_a_paragraph_that_lost_more_than_it_gained_was_compressed() -> None:
    """The same paragraph, with a deletion and an insertion, shows one move.

    The measure is characters, and the tolerance is one tenth either way:
    a replacement whose two sides are within ten percent of each other says
    the same thing in other words.
    """
    assert _moves((_change("del", length=30), _change("ins", length=10))) == {"compress": 1}
    assert _moves((_change("del", length=10), _change("ins", length=30))) == {"expand": 1}
    assert _moves((_change("del", length=20), _change("ins", length=20))) == {"reword": 1}
    # Eleven against ten is within the tenth; twelve against ten is not.
    assert _moves((_change("del", length=10), _change("ins", length=11))) == {"reword": 1}
    assert _moves((_change("del", length=10), _change("ins", length=12))) == {"expand": 1}
    # **And the same tenth on the other side.** The tolerance is what makes
    # a reword a reword; without it every replacement whose two sides differ
    # by a character or two would be a compression or an expansion.
    assert _moves((_change("del", length=11), _change("ins", length=10))) == {"reword": 1}
    assert _moves((_change("del", length=12), _change("ins", length=10))) == {"compress": 1}


def test_a_paragraph_that_only_gained_was_added_to_and_one_that_only_lost_was_cut() -> None:
    assert _moves((_change("ins", length=8),)) == {"add": 1}
    assert _moves((_change("del", length=8),)) == {"cut": 1}


def test_a_paragraph_text_was_moved_out_of_is_a_reorder() -> None:
    """A move is one act seen from two ends, and it is the move of both paragraphs.

    The first paragraph would read as a compression on its lengths alone —
    it lost five characters and gained two — and the move is what it shows
    instead: text did not stay where it was.
    """
    changes = (
        _change("moveFrom", length=12),
        _change("moveTo", length=12, paragraph=1),
        _change("del", length=5),
        _change("ins", length=2),
    )
    profile = derive_style_profile(changes, ())
    assert profile.phrasing_moves == (("reorder", 2),)
    assert profile.edit_kinds == (("insert", 1), ("delete", 1), ("move", 2))


def test_the_same_paragraph_in_two_versions_is_two_paragraphs() -> None:
    """A move is counted per paragraph *of a version*, not per paragraph index."""
    changes = (
        _change("ins", length=4, version_id="ver-1"),
        _change("ins", length=6, version_id="ver-2"),
        _change("del", length=9, version_id="ver-2"),
    )
    assert _moves(changes) == {"add": 1, "compress": 1}


def test_a_change_that_carries_no_judgement_is_not_counted() -> None:
    """A cursor left behind, or a run whose formatting changed, is not a change."""
    profile = derive_style_profile(
        (
            _change("ins", length=0, change_kind="empty_marker"),
            _change("ins", length=0, change_kind="formatting_only"),
        ),
        (),
    )
    assert profile.edit_kinds == ()
    assert profile.phrasing_moves == ()


def test_a_whitespace_change_is_a_change() -> None:
    profile = derive_style_profile((_change("ins", length=1, change_kind="whitespace_only"),), ())
    assert profile.edit_kinds == (("insert", 1),)
    assert profile.phrasing_moves == (("add", 1),)


def test_a_change_with_no_paragraph_is_an_edit_and_no_move() -> None:
    """It is counted as an edit, and it is in no paragraph's move."""
    profile = derive_style_profile((_change("del", length=9, paragraph=None),), ())
    assert profile.edit_kinds == (("delete", 1),)
    assert profile.phrasing_moves == ()
    assert profile.unplaced_change_count == 1


def test_a_kind_this_build_does_not_know_is_refused_rather_than_dropped() -> None:
    """A count that skipped a row would be wrong without saying so."""
    assert edit_kind_of("ins") == "insert"
    assert edit_kind_of("moveTo") == "move"
    assert edit_kind_of("reformat") is None
    with pytest.raises(ValueError, match="not a kind of tracked change"):
        derive_style_profile((_change("reformat", length=3),), ())


def test_the_verdict_wins_where_there_is_one() -> None:
    assert decision_pattern("accepted", "not_addressed") == "verdict_accepted"
    assert decision_pattern(None, "partially_addressed") == "response_partially_addressed"
    assert decision_pattern(None, None) == "undecided"


def test_a_verdict_or_a_state_outside_its_vocabulary_is_refused() -> None:
    with pytest.raises(ValueError, match="not a review verdict"):
        decision_pattern("approved", None)
    with pytest.raises(ValueError, match="not a chain response state"):
        decision_pattern(None, "ignored")


def test_a_decision_label_outside_the_librarys_vocabulary_is_refused() -> None:
    with pytest.raises(ValueError, match="not a decision pattern"):
        derive_style_profile((), (FeedbackDecision(feedback_id="fb-1", pattern="maybe"),))


def test_the_profile_counts_every_decision_it_is_given() -> None:
    profile = derive_style_profile(
        (),
        (
            FeedbackDecision(feedback_id="fb-1", pattern="verdict_rejected"),
            FeedbackDecision(feedback_id="fb-2", pattern="verdict_rejected"),
            FeedbackDecision(feedback_id="fb-3", pattern="undecided"),
        ),
    )
    assert profile.decision_patterns == (("verdict_rejected", 2), ("undecided", 1))


def test_the_labels_are_drawn_from_the_closed_vocabularies_and_nothing_else() -> None:
    """Every label a profile can carry is in one of the three vocabularies."""
    profile = derive_style_profile(
        (_change("ins", length=3), _change("del", length=9), _change("moveTo", length=2)),
        (FeedbackDecision(feedback_id="fb-1", pattern="undecided"),),
    )
    labels = (
        [label for label, _ in profile.edit_kinds]
        + [label for label, _ in profile.phrasing_moves]
        + [label for label, _ in profile.decision_patterns]
    )
    assert set(labels) <= set(EDIT_KINDS) | set(PHRASING_MOVES) | set(DECISION_PATTERNS)


def test_the_rendered_summary_names_the_skill_and_carries_counts_only() -> None:
    profile = derive_style_profile(
        (_change("ins", length=2), _change("del", length=7)),
        (FeedbackDecision(feedback_id="fb-1", pattern="response_addressed"),),
    )
    lines = render_style_summary("advisor-2", 3, profile)
    assert lines == (
        "Selected revision style: advisor-2 (version 3)",
        "Edit kinds (tracked changes): insert 1, delete 1",
        "Phrasing moves (paragraphs touched): compress 1",
        "Decision patterns (pieces of feedback): response_addressed 1",
    )


def test_the_rendered_summary_says_none_where_nothing_was_counted() -> None:
    profile = derive_style_profile((_change("ins", length=0, change_kind="empty_marker"),), ())
    lines = render_style_summary("reviewer-b", 1, profile)
    assert lines[1:] == (
        "Edit kinds (tracked changes): none",
        "Phrasing moves (paragraphs touched): none",
        "Decision patterns (pieces of feedback): none",
    )
