"""The point-by-point response table: the deliverable that shows the loop.

**What this module is.** One of LC-P3-04's four deliverables: the table that
lays out, for every supported input opinion, where the opinion sits — its
location, the suggestion the model put forward, the verdict the reviewer
gave, the change that landed, and the state the chain holds. It is the
offline counterpart of execution plan §4's *point-by-point response* row,
and its whole claim is **completeness**: an opinion absent from the table is
an opinion silently dropped, which is the one outcome this ticket exists to
make impossible.

**The table is built from the dossier manifest, not from a caller's
summary.** The manifest is the binding's own record of what happened; a
caller-passed summary would be a second spelling of the same facts, and the
two would drift.

**Every text value is escaped, and the writer is LabCairn's own.** ADR-0013
decided the report library boundary, and this module stays inside it: the
Markdown is written here with :func:`escape_markdown` on every retrieved
string, because a comment's text is data and never instructions — a comment
that says ``# Not a heading`` must not become one in the file.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final

from labcairn.reports.render.markdown import escape_markdown

if TYPE_CHECKING:
    from labcairn.papers.binding import (
        DecisionEntry,
        OpinionEntry,
        ResponseEntry,
        SuggestionEntry,
    )

__all__ = [
    "RESPONSE_TABLE_COLUMNS",
    "render_response_table_markdown",
]


#: The characters an identifier the product minted may carry. A matched id is
#: rendered **verbatim**, because an escaped id is an id a reader cannot copy
#: back into a query — and ``escape_markdown`` escapes ``-``, which every id
#: this build mints carries. The whitelist is what keeps the verbatim id from
#: becoming structure: an id that matched could not carry a backslash, a
#: bracket or a pipe, so it cannot open a span, a link or a table cell.
_ID_PATTERN: Final[re.Pattern[str]] = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._:/-]*\Z")


def _id(value: str) -> str:
    """One product-minted identifier, checked and then verbatim.

    :raises ValueError: the value carries a character the whitelist does not
        name — which would make it a text value, and text values are escaped,
        never verbatim.
    """
    if not _ID_PATTERN.match(value):
        raise ValueError(
            f"{value!r} is not an identifier the product minted. Identifiers are "
            "rendered verbatim so a reader can copy them, and a value outside the "
            "whitelist is a text value: escape it, do not print it as an id."
        )
    return value


#: The table's columns, in the order a reader meets them. The order is part
#: of the deliverable: the same opinion reads the same way in every table
#: this build produces.
RESPONSE_TABLE_COLUMNS: Final[tuple[str, ...]] = (
    "Opinion",
    "Location",
    "Suggestion",
    "Verdict",
    "Change",
    "Chain state",
)

#: The words an empty cell carries. An empty cell is not silence — the cell
#: says why it is empty, so a blank never has to be interpreted.
NOTHING_SUGGESTED: Final[str] = "none proposed"
NO_CHANGE: Final[str] = "no change applied"


def render_response_table_markdown(manifest_json: str) -> bytes:
    """The response table, as Markdown bytes, from one dossier manifest.

    :param manifest_json: the dossier manifest's own JSON — the bytes the
        binding wrote, parsed here rather than re-derived.
    :returns: the table, UTF-8. The same manifest gives the same bytes,
        every time: the table is a pure function of the manifest.
    """
    from labcairn.papers.binding import (
        DossierManifest,
    )

    manifest = DossierManifest.model_validate_json(manifest_json)

    suggestions = {entry.feedback_id: entry for entry in manifest.suggestions}
    unadopted = {entry.feedback_id: entry for entry in manifest.unadopted_suggestions}
    decisions = {entry.feedback_id: entry for entry in manifest.decisions}
    responses = {entry.feedback_id: entry for entry in manifest.responses}

    lines: list[str] = []
    lines.append("# Point-by-point response table")
    lines.append("")
    lines.append(f"Input version: `{_id(manifest.input_version_id)}`")
    lines.append(f"Output version: `{_id(manifest.output_version_id)}`")
    lines.append(f"Marked draft receipt: `{_id(manifest.marked_receipt_id)}`")
    lines.append(f"Clean draft receipt: `{_id(manifest.clean_receipt_id)}`")
    lines.append("")
    lines.append("| " + " | ".join(RESPONSE_TABLE_COLUMNS) + " |")
    lines.append("|" + "|".join("---" for _ in RESPONSE_TABLE_COLUMNS) + "|")

    for opinion in manifest.opinions:
        suggestion = suggestions.get(opinion.feedback_id)
        unadopted_suggestion = unadopted.get(opinion.feedback_id)
        decision = decisions.get(opinion.feedback_id)
        response = responses.get(opinion.feedback_id)
        lines.append(
            "| "
            + " | ".join(
                (
                    _id(opinion.feedback_id),
                    _location_cell(opinion),
                    _suggestion_cell(suggestion, unadopted_suggestion, decision),
                    _verdict_cell(decision),
                    _change_cell(response),
                    _state_cell(response),
                )
            )
            + " |"
        )

    lines.append("")
    lines.append("## Unresolved opinions")
    lines.append("")
    if manifest.unresolved:
        for task in manifest.unresolved:
            lines.append(
                f"- `{_id(task.feedback_id)}` — {escape_markdown(task.reason)}: "
                f"{escape_markdown(task.detail)}"
            )
    else:
        lines.append("None. Every supported opinion is resolved in this table.")
    lines.append("")
    lines.append("## Handovers")
    lines.append("")
    if manifest.handovers:
        for handover in manifest.handovers:
            lines.append(
                f"- `{_id(handover.feedback_id)}` — {escape_markdown(handover.reason)}: "
                f"{escape_markdown(handover.handover)}"
            )
    else:
        lines.append("None. The seam applied every approved edit.")
    lines.append("")
    return "\n".join(lines).encode()


def _location_cell(opinion: OpinionEntry) -> str:
    """What the Location column says about one opinion.

    **The manifest's anchor is the reader's 0-based index, and this column
    is read by a person.** ``anchor_paragraph`` is stored the way the
    reader counted it — from 0 — while the Suggestion column beside it
    names the seam's 1-based ordinal. Printing the stored number would put
    "paragraph 0" in a deliverable and set it against "paragraph 1" for
    the same opinion; the conversion belongs at the display, where the
    two cells are read side by side.
    """
    paragraph = (
        f", paragraph {opinion.anchor_paragraph + 1}"
        if opinion.anchor_paragraph is not None
        else ""
    )
    return f"{opinion.location_state} (anchor {opinion.anchor_status}{paragraph})"


def _suggestion_cell(
    suggestion: SuggestionEntry | None,
    unadopted: SuggestionEntry | None,
    decision: DecisionEntry | None,
) -> str:
    """What the Suggestion column says, when the source proposed one.

    **A proposal the round did not adopt is still a proposal the model
    made.** Saying "none proposed" would erase it from the table and make
    the reviewer's verdict read as a decision about nothing. The applied
    suggestion keeps its paragraph and author; an unadopted one says it was
    not adopted and why. The author string is retrieved text — escaped; the
    paragraph number is a number, and cannot carry a span.
    """
    if suggestion is not None:
        return f"paragraph {suggestion.paragraph}, by {escape_markdown(suggestion.author)}"
    if unadopted is None:
        return NOTHING_SUGGESTED
    if decision is not None and decision.needs_evidence:
        reason = "needs evidence"
    elif decision is None:
        reason = "not reviewed"
    elif decision.verdict == "pending":
        reason = "pending"
    elif decision.verdict == "rejected":
        reason = "rejected"
    else:
        reason = "not applied"
    return (
        f"paragraph {unadopted.paragraph}, by {escape_markdown(unadopted.author)} "
        f"— not adopted ({reason})"
    )


def _verdict_cell(decision: DecisionEntry | None) -> str:
    """What the Verdict column says, when the reviewer decided."""
    if decision is None:
        return "not reviewed"
    verdict = decision.verdict + (" — needs evidence" if decision.needs_evidence else "")
    return f"{verdict}, by {decision.operator}"


def _change_cell(response: ResponseEntry | None) -> str:
    """What the Change column says, when the chain holds the change."""
    if response is None:
        return NO_CHANGE
    return response.edit_action_id


def _state_cell(response: ResponseEntry | None) -> str:
    """What the Chain state column says, when the chain holds a judgement."""
    if response is None:
        return NO_CHANGE
    return response.state
