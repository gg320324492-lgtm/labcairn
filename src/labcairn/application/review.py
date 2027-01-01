"""The review workbench's reads and writes, through the layer.

**What this module is.** The workbench's three columns all read the same
round: the advisor's opinions (the left column's navigation), the
manuscript they sit in (the middle column's text), and the suggestion each
opinion carries with the verdict a reviewer has given it (the right
column's work). Phase 3 built each of those as a loop stage; the workbench
needs them **between** stages, as reads that do not run anything, and it
needs the reviewer's verdict to **persist** — a verdict that lives only in
the request that made it would be forgotten by the next render, and an
apply step that reads the approved set would have nothing to read.

So this module is the seam for that work:

* :func:`read_review_opinions` — every opinion the chain holds, with its
  stored suggestion, its stored decision and the chain's response states,
  in the shape the contract
  ``docs/plans/LC-P4-CAP-review-api-contract.md`` names. A suggestion and
  its decision are **separate fields, never merged** (ADR-0016's rule, at
  the API's surface).
* :func:`read_review_manuscript` — the version's own paragraphs, in
  document order, read under the same bound the feedback path uses.
* :func:`record_review_suggestion` — store what the model proposed, verbatim
  in the seam's vocabulary. **A proposal is a record, not a decision.**
* :func:`record_review_decision` — store the reviewer's verdict, refusing a
  verdict on nothing: an opinion the chain does not hold, or an acceptance
  with no suggestion to accept, is refused rather than recorded.
* :func:`apply_review` — run the stored, approved set through the binding's
  :func:`~labcairn.papers.binding.apply_approved_edits`, which carries the
  loop's own duplicate, staleness and consent guards. This module adds no
  guard of its own: a second spelling of the loop's guards would be a
  weaker record, not a cheaper path.

**The permission posture is the chain's.** These reads and writes reach rows
that name no resource of their own — a comment, a verdict, a suggestion are
facts about a manuscript, and the permission that governs them is the
permission on the material. So the material permission is asked where the
material is named, exactly as :mod:`labcairn.application.chain` does, and a
write whose project names no grant is refused by the same absence that
refuses the chain's writers.

**The binding's vocabulary is imported lazily.** :mod:`labcairn.papers.binding`
imports this package on its own way in, so this module imports it inside the
functions that need it — the same courtesy :mod:`labcairn.papers.binding`
extends to the store's writers.
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
from collections import OrderedDict
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Annotated, Final, Literal

import sqlalchemy as sa
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from labcairn.application import consent, records
from labcairn.application.context import ApplicationContext
from labcairn.application.export_audit import ExportAuditRecord
from labcairn.application.models import Result
from labcairn.application.project_tasks import context_for_project_task
from labcairn.application.quality_checks import RoundQualityReport, run_round_quality_checks
from labcairn.application.refusal import (
    ApplicationRefusal,
    ApplicationRefusedError,
    chain_refused,
)
from labcairn.application.round_plan import EXPORT_ROW
from labcairn.db.models import (
    EventRow,
    FeedbackEventRow,
    ModelSuggestionRunRow,
    PaperVersionRow,
    ReviewDecisionRow,
    ReviewSuggestionRow,
)
from labcairn.material.ooxml import RevisionDocument
from labcairn.papers.chain import ChainRefusal, feedback_row, material_source, project_row
from labcairn.papers.feedback import MAX_MANUSCRIPT_BYTES, list_feedback_events
from labcairn.security.capabilities import CapabilityId

if TYPE_CHECKING:
    from labcairn.material.units import ExtractionProblem
    from labcairn.papers.binding import BindingOpened, CancelCheck, Handover

#: How many parsed documents and rendered manuscripts one process keeps.
#:
#: Bounded so a long-lived service cannot grow without limit, and small
#: because the workbench reads one round at a time: eight entries cover the
#: current round, a few neighbours and the reloads between them.
_MANUSCRIPT_CACHE_SIZE: Final[int] = 8

#: Parsed documents keyed by ``(workspace root, sha256, size)``. The key is
#: only consulted after the bytes have been read and hash-checked against the
#: version, so a drifted file still refuses before the cache is reached.
_DOCUMENT_CACHE_LOCK = threading.Lock()
_DOCUMENT_CACHE: OrderedDict[tuple[str, str, int], RevisionDocument] = OrderedDict()

#: Rendered manuscripts keyed by ``(workspace root, sha256, size, project, version)``.
#: The blocks are the expensive part of a 5,000-paragraph read; caching the
#: rendered answer keeps a repeat read under a millisecond.
_MANUSCRIPT_CACHE_LOCK = threading.Lock()
_MANUSCRIPT_CACHE: OrderedDict[tuple[str, str, int, str, str], ReviewManuscript] = OrderedDict()


def clear_manuscript_caches() -> None:
    """Drop the parsed-document and rendered-manuscript caches."""
    with _DOCUMENT_CACHE_LOCK:
        _DOCUMENT_CACHE.clear()
    with _MANUSCRIPT_CACHE_LOCK:
        _MANUSCRIPT_CACHE.clear()


#: The largest artefact one export may read back.
#:
#: **A different question from the manuscript ceiling, on purpose.** The export
#: reads back the drafts the product itself wrote, through ``fs.read``; the
#: manuscript ceiling (:data:`~labcairn.security.capabilities.MAX_SOURCE_READ_BYTES`,
#: 96,000,000 bytes) bounds *supplied* material and is deliberately not a licence
#: to pull that many artefact bytes into memory on one read. The artefact door's
#: own registry admits at most 64,000,000 bytes
#: (:class:`~labcairn.security.capabilities.FsReadArgs`), and that is the number
#: here: the most an artefact read can ever be approved at, and still below the
#: manuscript ceiling. Measured on the G1-1 pilot (2026-12-07): the marked draft
#: is 8,806,259 bytes, and the capability's default of 1,000,000 refused the
#: export with ``limits_exceeded`` before a byte was read.
MAX_EXPORT_ARTEFACT_BYTES: Final[int] = 64_000_000

__all__ = [
    "ApplyReviewRequest",
    "CancelCheck",
    "DeliverableFile",
    "DeliverablesExport",
    "ExportAuditRecord",
    "ExportDeliverablesRequest",
    "PreviewEditSummary",
    "ReviewApplyResult",
    "ReviewBlock",
    "ReviewDecisionData",
    "ReviewHandover",
    "ReviewManuscript",
    "ReviewOpinion",
    "ReviewOpinions",
    "ReviewParagraph",
    "ReviewParagraphBlock",
    "ReviewPreview",
    "ReviewSuggestionData",
    "ReviewTable",
    "ReviewTableBlock",
    "ReviewTableCell",
    "ReviewTableRow",
    "ReviewUnresolved",
    "apply_review",
    "clear_manuscript_caches",
    "deliverable_content_type",
    "deliverable_filename",
    "export_deliverables",
    "preview_review_apply",
    "read_manuscript_paragraphs",
    "read_review_manuscript",
    "read_review_opinions",
    "record_review_decision",
    "record_review_suggestion",
]


class ReviewSuggestionData(Result):
    """One stored suggestion, as the workbench reads it.

    The seam's own vocabulary, verbatim: one whole plain run of one
    paragraph. The workbench shows ``old_text`` and ``new_text`` side by
    side; the apply step hands the pair to the seam unchanged.

    **And the evidence it rests on travels with it** — plan §6.2's "the
    advice and the evidence it rests on", ADR-0018 D3's ``evidence_refs``
    on the advice's typed output. The references are the chain's own
    opaque strings — ADR-0017 D5's "what decided it: the evidence rows, the
    check log, or the person" — so this surface carries them verbatim and
    interprets none of them. ``()`` is a proposal standing on its own words
    with nothing cited, which is a state and not an omission.

    **And the reason it holds travels with it, when the model gave one.**
    ``grounds`` is the model's own one-line answer to *why this replacement
    answers the comment* — the loop's prompt asks for it, parses it and
    stores it verbatim. ``None`` is an honest absence: an answer that
    ignored the instruction has no grounds, and the desk draws nothing
    rather than an empty claim. The field is never filled by LabCairn.
    """

    part: str
    paragraph: int
    old_text: str
    new_text: str
    author: str
    proposed_at: str
    evidence_refs: tuple[str, ...] = ()
    grounds: str | None = None


class ReviewDecisionData(Result):
    """One stored verdict, as the workbench reads it.

    ``decided_by`` is not here because it is not variable: every row is a
    person's review, and the chain's word for that is ``user``. The
    reviewer's own handle is ``operator``.
    """

    verdict: str
    needs_evidence: bool
    operator: str
    decided_at: str


class ReviewOpinion(Result):
    """One opinion, with its suggestion and its decision — never merged.

    **Separate facts about one opinion.** The comment and its anchor are
    the chain's facts; the suggestion is what the model proposed; the
    decision is what the reviewer did with the proposal; the response
    states are the chain's own judgements over the applied edits. A reader
    who wants the model's words reads ``suggestion``; a reader who wants
    the reviewer's reads ``decision``; neither field's presence says
    anything about the other.
    """

    feedback_id: str
    issue_key: str
    version_id: str
    comment_text: str
    author: str | None
    anchor_status: str
    anchor_reason: str | None
    #: The **1-based** paragraph the opinion anchors to, or ``None`` when it
    #: does not resolve. The chain stores the reader's 0-based index;
    #: :func:`read_review_opinions` converts it, so this field is the
    #: manuscript read's ``index`` and the desk's scroll-sync is an equality
    #: test.
    anchor_paragraph: int | None
    anchor_start: int | None
    anchor_end: int | None
    anchor_text: str | None
    comment_locator: dict[str, object] | None
    location_state: str
    suggestion: ReviewSuggestionData | None
    decision: ReviewDecisionData | None
    response_states: tuple[str, ...]


class ReviewOpinions(Result):
    """The opinion list one project/version's review round holds."""

    project_id: str
    version_id: str
    opinions: tuple[ReviewOpinion, ...]


class ReviewParagraph(Result):
    """One visible paragraph of the manuscript, in document order.

    ``index`` is the reader's canonical 1-based paragraph number — the
    coordinate an opinion's ``anchor_paragraph`` and a suggestion's
    ``paragraph`` name. It is the same numbering the chain stores (offset
    by one), so an anchor still names the paragraph it was written against
    even when blank paragraphs and table cells are not drawn as paragraphs.

    ``number`` is the visible number the desk draws in the manuscript's
    gutter and the left column's ``¶N``. Visible blocks are numbered
    continuously from one, so a blank paragraph does not leave a gap and a
    table is one numbered block rather than one number per cell.

    ``heading_level`` is the Word heading level the paragraph's own
    properties give it — ``1`` to ``9`` — and ``None`` for body text. It is
    what the reader measured in the file, never a guess from the text, and
    it is ``None`` rather than absent: a paragraph the file does not make a
    heading is stated to be body text, not left unsaid.

    ``caption`` says the paragraph is a table or figure caption, read from
    its style or a conservative label pattern. It is a presentation hint
    and never changes an anchor.
    """

    index: int
    number: int
    text: str
    heading_level: int | None
    caption: bool


class ReviewTableCell(Result):
    """One table cell's text and the canonical paragraphs it holds."""

    text: str
    paragraphs: tuple[int, ...]


class ReviewTableRow(Result):
    """One table row, as the cells the file writes in it."""

    cells: tuple[ReviewTableCell, ...]


class ReviewTable(Result):
    """One table in the manuscript, drawn as a table rather than as lines.

    ``index`` is the block's key: the canonical 1-based paragraph index of
    the table's first paragraph. ``number`` is the visible continuous block
    number. ``paragraphs`` lists every canonical paragraph index inside the
    table, so an opinion anchored to a cell paragraph still finds the table
    block it belongs to.
    """

    index: int
    number: int
    rows: tuple[ReviewTableRow, ...]
    paragraphs: tuple[int, ...]


class ReviewParagraphBlock(Result):
    """A paragraph block in the manuscript's document order."""

    block_kind: Literal["paragraph"]
    paragraph: ReviewParagraph


class ReviewTableBlock(Result):
    """A table block in the manuscript's document order."""

    block_kind: Literal["table"]
    table: ReviewTable


#: One visible block of the manuscript, discriminated on ``block_kind``.
ReviewBlock = Annotated[
    ReviewParagraphBlock | ReviewTableBlock,
    Field(discriminator="block_kind"),
]


class ReviewManuscript(Result):
    """The manuscript's visible blocks, as the middle column renders them.

    ``source_kind`` names the format the blocks were read from, and ``notice``
    is the explicit gap when the format cannot carry comments or could not be
    read. **A non-DOCX manuscript is never drawn as a blank column**: its text
    is read into blocks where the format has text, and the notice says what
    the desk cannot show.
    """

    project_id: str
    version_id: str
    sha256: str
    blocks: tuple[ReviewBlock, ...]
    source_kind: str | None = None
    notice: str | None = None


class ReviewHandover(Result):
    """One edit the seam refused, as the apply result carries it."""

    feedback_id: str
    reason: str
    detail: str
    handover: str


class ReviewUnresolved(Result):
    """One opinion the round leaves unresolved, as the apply result carries it."""

    feedback_id: str
    reason: str
    detail: str


class ReviewApplyResult(Result):
    """What one apply round produced, flattened from the binding's close.

    **The ids are the deliverables' bindings.** The marked and the clean
    draft each name their publication receipt and their bytes' hash; the
    output version and the edge name the version-graph rows; the dossier
    artifact is the manifest that ties all of it to the input version. A
    reader who wants to know whether the response table belongs to this
    round reads the dossier and compares these ids — the same discipline
    the binding's own witnesses apply.

    **``quality`` is the round's own §7.4 report, measured at the close.**
    The checks read the dossier manifest — the same record this result's ids
    come from — so the report cannot describe a round other than the one
    this result publishes.
    """

    project_id: str
    input_version_id: str
    output_version_id: str
    edge_id: str
    marked_receipt_id: str
    marked_sha256: str
    clean_receipt_id: str
    clean_sha256: str
    dossier_artifact_id: str
    applied: tuple[str, ...]
    handovers: tuple[ReviewHandover, ...]
    unresolved: tuple[ReviewUnresolved, ...]
    quality: RoundQualityReport | None = None


class ApplyReviewRequest(BaseModel):
    """What the apply step needs, addressed the way the binding names things.

    ``model_config`` is frozen because a request is a statement about a
    moment; the extra-forbid rule is the layer's own.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    project_id: str
    input_version_id: str
    source_root_id: str
    source_key: str
    output_label: str
    window_end: str


class PreviewEditSummary(Result):
    """One approved suggestion's old→new pair, as the preview names it.

    The seam's own units, verbatim: one whole plain run of one paragraph.
    The workbench shows the pair side by side; the apply step hands the
    same pair to the seam. ``old_text`` is the run's text as the manuscript
    holds it now, and ``new_text`` is what the seam would write in its
    place — the same fields :class:`ReviewSuggestionData` carries, so the
    preview's summaries and the right column's suggestions cannot disagree.
    """

    feedback_id: str
    part: str
    paragraph: int
    old_text: str
    new_text: str
    author: str


class ReviewPreview(Result):
    """What one apply round would do, measured without doing it.

    **The counts and the digests are measured, not asserted.** ``applied``
    counts the stored suggestions the approved verdicts fold into the
    drafts; ``pending`` and ``needs_evidence`` split the stored pending
    decisions for the input version — ``pending`` counts the undecided ones
    and ``needs_evidence`` the ones marked as waiting for evidence — and
    ``rejected`` counts the rejected ones, whether or not a suggestion was
    stored beside them; ``affected_paragraphs`` is the set the approved
    suggestions name, in ascending order; and the two digests are the
    sha256 of the drafts the seam's own fold produces — the apply step's
    very loop, run onto pure copies. A reader who wants to know whether the
    preview told the truth applies the round and compares the digests;
    :mod:`tests.test_review_api` is the witness that they match.
    """

    project_id: str
    input_version_id: str
    #: How many stored suggestions the reviewer's verdicts would let through.
    applied: int
    #: Stored undecided pending decisions for the input version — suggestions
    #: held back, whether or not the model proposed one; the model deciding
    #: would be the failure the separation exists to prevent.
    pending: int
    #: Stored pending decisions marked ``needs_evidence``: still waiting on
    #: evidence, and therefore not counted as plain ``pending``.
    needs_evidence: int = 0
    #: Stored rejected decisions for the input version, with or without a
    #: stored suggestion beside them.
    rejected: int
    #: The 1-based paragraph ordinals the approved edits name, ascending.
    affected_paragraphs: tuple[int, ...]
    #: One summary per approved suggestion, in approval order.
    edits: tuple[PreviewEditSummary, ...]
    #: Approved edits the seam refused, with the refusal's own words. A
    #: preview whose ``applied`` count is zero because every approved edit
    #: was refused names them here rather than looking like a round with
    #: nothing approved.
    handovers: tuple[ReviewHandover, ...] = ()
    marked_sha256: str
    marked_size_bytes: int
    clean_sha256: str
    clean_size_bytes: int
    original_sha256: str
    original_size_bytes: int


class ExportDeliverablesRequest(BaseModel):
    """What the export step needs: which dossier, and nothing else.

    The dossier manifest is the binding's own record; naming it names the
    whole round — its task, its input version, its output version and the
    four deliverables. ``model_config`` is frozen for the same reason
    :class:`ApplyReviewRequest`'s is.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    project_id: str
    dossier_artifact_id: str


class DeliverableFile(Result):
    """One deliverable's bytes, with the digest a reader checks them against.

    ``kind`` is the deliverable's own name in execution plan §3.2's
    vocabulary — ``marked``, ``clean``, ``response_table`` or
    ``quality_report`` — and ``content`` is the bytes exactly as a reader
    would write them to disk. The sha256 is over those bytes, so a reader
    who hashes what they received compares it against a hash of the same
    thing.

    ``filename`` and ``content_type`` are the download presentation of the
    bytes: the drafts are DOCX packages even though their receipts name the
    publication files ``published.bin``, and the rendered documents are
    Markdown. The filename carries the output version so two rounds' exports
    do not collide in one download folder.
    """

    kind: str
    relative_path: str
    content: bytes
    sha256: str
    size_bytes: int
    filename: str
    content_type: str


#: The media type and extension each deliverable kind is served with.
DELIVERABLE_MEDIA_TYPES: Final[dict[str, str]] = {
    "marked": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "clean": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "response_table": "text/markdown; charset=utf-8",
    "quality_report": "text/markdown; charset=utf-8",
}
DELIVERABLE_EXTENSIONS: Final[dict[str, str]] = {
    "marked": ".docx",
    "clean": ".docx",
    "response_table": ".md",
    "quality_report": ".md",
}


def deliverable_filename(kind: str, output_version_id: str) -> str:
    """The unique download name for one deliverable of one closed round.

    The drafts are DOCX and the rendered documents are Markdown; the tail of
    the receipt path cannot say that because both drafts are published under
    ``published.bin``. The kind says what the file is and the output version
    says which round it belongs to, so a second export does not collide with
    the first in the reader's download folder.
    """
    extension = DELIVERABLE_EXTENSIONS.get(kind, "")
    token = re.sub(r"[^A-Za-z0-9._-]+", "-", output_version_id).strip("-._") or "round"
    return f"{kind}-{token}{extension}"


def deliverable_content_type(kind: str) -> str:
    """The media type of one deliverable kind."""
    return DELIVERABLE_MEDIA_TYPES.get(kind, "application/octet-stream")


class DeliverablesExport(Result):
    """The four deliverables of one closed binding, and what they bind to.

    **The four are one export because they are one round.** The manifest's
    ids are carried through unchanged — the same task, the same input
    version, the same output version, the same receipts — so a reader who
    wants to know whether the table they are holding belongs to the draft
    beside it compares the ids, and the export is the record that says what
    belongs together.
    """

    project_id: str
    dossier_artifact_id: str
    task_id: str
    input_version_id: str
    output_version_id: str
    marked_receipt_id: str
    clean_receipt_id: str
    edge_id: str
    deliverables: tuple[DeliverableFile, ...]
    audit_record: ExportAuditRecord


def _export_audit_record(
    context: ApplicationContext,
    *,
    manifest_artifact_id: str,
    manifest_sha256: str,
    project_id: str,
    input_version_id: str,
    output_version_id: str,
) -> ExportAuditRecord:
    """Read the export's audit record from the workspace's own rows."""
    session = context.store.session
    run = session.scalars(
        select(ModelSuggestionRunRow)
        .where(
            ModelSuggestionRunRow.project_id == project_id,
            ModelSuggestionRunRow.version_id.in_((input_version_id, output_version_id)),
        )
        .order_by(ModelSuggestionRunRow.finished_at.desc())
        .limit(1)
    ).first()
    parameters: dict[str, object] = {}
    approval_id: str | None = None
    model_id: str | None = None
    run_id: str | None = None
    if run is not None:
        model_id = run.model_id
        run_id = run.run_id
        parameters = {
            "mode": run.mode,
            "requests_made": run.requests_made,
            "tokens_estimated": run.tokens_estimated,
            "suggestions_recorded": run.suggestions_recorded,
            "opinions_skipped": run.opinions_skipped,
        }
        for entry in run.requests_json or ():
            if isinstance(entry, dict) and entry.get("approval_id"):
                approval_id = str(entry["approval_id"])
                break
    event = session.scalars(
        select(EventRow)
        .where(EventRow.type == "model_exchanged")
        .order_by(EventRow.seq.desc())
        .limit(1)
    ).first()
    provider: str | None = None
    prompt_digest: str | None = None
    if event is not None:
        try:
            payload = json.loads(event.payload)
        except (TypeError, ValueError):
            payload = {}
        if isinstance(payload, dict):
            provider = str(payload["provider"]) if payload.get("provider") else None
            if model_id is None and payload.get("model"):
                model_id = str(payload["model"])
            exchanges = payload.get("exchanges")
            if isinstance(exchanges, list) and exchanges and isinstance(exchanges[0], dict):
                digest = exchanges[0].get("prompt_digest")
                if digest:
                    prompt_digest = str(digest)
            if payload.get("destination"):
                parameters["destination"] = str(payload["destination"])
    return ExportAuditRecord(
        manifest_artifact_id=manifest_artifact_id,
        manifest_sha256=manifest_sha256,
        project_id=project_id,
        input_version_id=input_version_id,
        output_version_id=output_version_id,
        model_id=model_id,
        provider=provider,
        parameters=parameters,
        prompt_digest=prompt_digest,
        approval_id=approval_id,
        run_id=run_id,
    )


def _require_project(context: ApplicationContext, project_id: str) -> None:
    if project_row(context.store.session, project_id) is None:
        raise chain_refused(
            ChainRefusal.PROJECT_NOT_FOUND,
            f"the store holds no paper project with the id {project_id!r}.",
        )


def _require_version(
    context: ApplicationContext, project_id: str, version_id: str
) -> PaperVersionRow:
    row = context.store.session.get(PaperVersionRow, version_id)
    if row is None:
        raise chain_refused(
            ChainRefusal.VERSION_NOT_FOUND,
            f"the store holds no manuscript version with the id {version_id!r}.",
        )
    if row.project_id != project_id:
        raise chain_refused(
            ChainRefusal.VERSION_NOT_FOUND,
            f"the manuscript version {version_id!r} belongs to the project "
            f"{row.project_id!r}, not to {project_id!r}.",
        )
    return row


def read_review_opinions(
    context: ApplicationContext,
    *,
    project_id: str,
    version_id: str,
) -> ReviewOpinions:
    """Every opinion the chain holds, with its suggestion and its decision.

    **One read, three sources, no join through a fourth.** The comments come
    from the chain's read (which already applies the material permission and
    drops denied entries rather than refusing the listing); the suggestions
    and the decisions come from this module's own tables, read under the same
    ``feedback_id`` the comments carry; the response states are the chain's
    own. An opinion with no stored suggestion carries ``suggestion=None``; an
    opinion with no stored verdict carries ``decision=None`` — and neither
    absence is invented into a value.
    """
    from labcairn.application.chain import read_response_states
    from labcairn.papers.binding import LocationState

    _require_project(context, project_id)
    _require_version(context, project_id, version_id)
    events = list_feedback_events(context, project_id=project_id, version_id=version_id)
    if not events:
        return ReviewOpinions(project_id=project_id, version_id=version_id, opinions=())

    ids = tuple(event.feedback_id for event in events)
    session = context.store.session
    suggestion_rows = {
        row.feedback_id: row
        for row in session.scalars(
            select(ReviewSuggestionRow).where(ReviewSuggestionRow.feedback_id.in_(ids))
        ).all()
    }
    decision_rows = {
        row.feedback_id: row
        for row in session.scalars(
            select(ReviewDecisionRow).where(ReviewDecisionRow.feedback_id.in_(ids))
        ).all()
    }
    states = dict(
        zip(
            ids,
            read_response_states(context, feedback_ids=ids),
            strict=False,
        )
    )

    # **The binding's own classification, restated from the same fields.**
    # The location state is the binding's vocabulary; the mapping — a
    # resolved anchor is located, anything else is an uncertain location —
    # is the one ``binding._locate_opinions`` applies, kept in step with it
    # by reading the same anchor statuses.
    opinions: list[ReviewOpinion] = []
    for event in events:
        suggestion_row = suggestion_rows.get(event.feedback_id)
        decision_row = decision_rows.get(event.feedback_id)
        opinions.append(
            ReviewOpinion(
                feedback_id=event.feedback_id,
                issue_key=event.issue_key or "",
                version_id=event.version_id,
                comment_text=event.comment_text,
                author=event.author,
                anchor_status=event.anchor_status,
                anchor_reason=event.anchor_reason,
                # **The workbench's coordinate, converted at this boundary.**
                # The chain stores the reader's 0-based index into ``w:p``;
                # this contract promises 1-based (the manuscript read's
                # ``index``), so the desk's scroll-sync is an equality test.
                # Serving the raw number made the join match only by
                # coincidence, and made the suggestion's 1-based paragraph
                # disagree with the anchor it answers.
                anchor_paragraph=(
                    None if event.anchor_paragraph is None else event.anchor_paragraph + 1
                ),
                anchor_start=event.anchor_start,
                anchor_end=event.anchor_end,
                anchor_text=event.anchor_text,
                comment_locator=(
                    event.comment_locator.model_dump(mode="json")
                    if event.comment_locator is not None
                    else None
                ),
                location_state=(
                    LocationState.LOCATED.value
                    if event.anchor_status == "resolved"
                    else LocationState.UNCERTAIN_LOCATION.value
                ),
                suggestion=(
                    ReviewSuggestionData(
                        part=suggestion_row.part,
                        paragraph=suggestion_row.paragraph,
                        old_text=suggestion_row.old_text,
                        new_text=suggestion_row.new_text,
                        author=suggestion_row.author,
                        proposed_at=suggestion_row.proposed_at.isoformat(),
                        # **Read from the row, not from the request.** The
                        # evidence is the stored proposal's own fact (plan
                        # §6.2), so a read that invented it from nothing
                        # would show evidence nobody recorded. ``()`` when the
                        # schema carries no column: the read answers what the
                        # store holds rather than failing on a schema it did
                        # not build.
                        evidence_refs=tuple(getattr(suggestion_row, _EVIDENCE_COLUMN, ())),
                        grounds=getattr(suggestion_row, _GROUNDS_COLUMN, None),
                    )
                    if suggestion_row is not None
                    else None
                ),
                decision=(
                    ReviewDecisionData(
                        verdict=decision_row.verdict,
                        needs_evidence=decision_row.needs_evidence,
                        operator=decision_row.operator,
                        decided_at=decision_row.decided_at.isoformat(),
                    )
                    if decision_row is not None
                    else None
                ),
                response_states=tuple(states.get(event.feedback_id, ())),
            )
        )
    return ReviewOpinions(project_id=project_id, version_id=version_id, opinions=tuple(opinions))


_MARKDOWN_HEADING = re.compile(r"^(#{1,6})\s+")


def _document_from_paragraphs(
    paragraphs: list[str],
    heading_levels: list[int | None] | None = None,
) -> RevisionDocument:
    """A revision document made of plain paragraphs, for a non-DOCX source."""
    from labcairn.material.ooxml import DocumentBlock, RevisionDocument

    levels = heading_levels if heading_levels is not None else [None] * len(paragraphs)
    text = "\n".join(paragraphs)
    return RevisionDocument(
        accepted_text=text,
        rejected_text=text,
        paragraphs=tuple(paragraphs),
        baseline_paragraphs=tuple(paragraphs),
        heading_levels=tuple(levels),
        caption_flags=tuple(False for _ in paragraphs),
        blocks=tuple(
            DocumentBlock(kind="paragraph", paragraph=index) for index in range(len(paragraphs))
        ),
    )


def _empty_document(problems: tuple[ExtractionProblem, ...]) -> RevisionDocument:
    from labcairn.material.ooxml import RevisionDocument

    return RevisionDocument(problems=problems)


def _text_document(data: bytes, *, markdown: bool) -> tuple[RevisionDocument, str]:
    from labcairn.material.text import decode_text

    text, problems = decode_text(data)
    if text is None:
        return _empty_document(problems), "source_unreadable"
    lines = text.splitlines()
    if not lines:
        return _empty_document(()), "empty_source"
    levels: list[int | None] | None = None
    if markdown:
        levels = []
        for line in lines:
            match = _MARKDOWN_HEADING.match(line)
            levels.append(len(match.group(1)) if match is not None else None)
    return _document_from_paragraphs(lines, levels), "non_docx_no_comments"


def _pdf_document(data: bytes) -> tuple[RevisionDocument, str]:
    from labcairn.material.pdf import PdfAdapter

    result = PdfAdapter().extract(data)
    paragraphs: list[str] = []
    for unit in result.units:
        paragraphs.extend(unit.text.splitlines())
    if not paragraphs:
        notice = "source_unreadable" if result.problems else "empty_source"
        return _empty_document(result.problems), notice
    return _document_from_paragraphs(paragraphs), "non_docx_no_comments"


def _pptx_document(data: bytes) -> tuple[RevisionDocument, str]:
    from labcairn.material.pptx import read_deck

    deck = read_deck(data)
    paragraphs: list[str] = []
    for item in deck.objects:
        paragraphs.extend(item.text.splitlines())
    if not paragraphs:
        notice = "source_unreadable" if deck.problems else "empty_source"
        return _empty_document(deck.problems), notice
    return _document_from_paragraphs(paragraphs), "non_docx_no_comments"


def _xlsx_document(data: bytes) -> tuple[RevisionDocument, str]:
    from labcairn.material.spreadsheet import SpreadsheetAdapter

    result = SpreadsheetAdapter().extract(data)
    paragraphs = [unit.text for unit in result.units if unit.text.strip()]
    if not paragraphs:
        notice = "source_unreadable" if result.problems else "empty_source"
        return _empty_document(result.problems), notice
    return _document_from_paragraphs(paragraphs), "non_docx_no_comments"


def _read_review_document(
    context: ApplicationContext,
    *,
    project_id: str,
    version_id: str,
) -> tuple[RevisionDocument, str, str, str | None, int, str]:
    """The version's document, read through the feedback path's own door.

    ``_material_of`` admits the version's material and ``_read_material``
    measures, reads and hash-checks it against the version — the same door
    ``record_feedback`` walks, so a drift refusal here is the same refusal
    the chain's writer would raise. Only after that check is the parsed
    document looked up in the bounded LRU keyed by the verified hash and
    size; a changed file is refused before the cache can answer with the
    old parse.

    **A non-DOCX source is read by its own format's reader.** The desk used
    to call the Word reader for every version, so a Markdown, PDF, PPTX or
    XLSX manuscript came back as an empty document and the middle column was
    blank. The source's kind chooses the reader, and the returned notice says
    what the desk cannot show (comments are a Word feature) or that the file
    could not be read at all.

    """
    from labcairn.material.ooxml import read_document
    from labcairn.papers.feedback import _material_of, _read_material

    _require_project(context, project_id)
    version = _require_version(context, project_id, version_id)
    resource = _material_of(context, version_id)
    consent.evaluate(
        context,
        capability=CapabilityId.SOURCE_READ,
        arguments={"max_bytes": MAX_MANUSCRIPT_BYTES},
        resource=resource,
    )
    data = _read_material(context, version_id, resource=resource)
    source = material_source(context.store.session, version_id)
    kind = source.kind.value if source is not None else "other"
    sha256 = version.source_content_sha256 or ""
    verified_sha256 = hashlib.sha256(data).hexdigest()
    key = (str(context.workspace.selected_root), verified_sha256, len(data))
    with _DOCUMENT_CACHE_LOCK:
        cached = _DOCUMENT_CACHE.get(key)
        if cached is not None:
            _DOCUMENT_CACHE.move_to_end(key)
            return cached, sha256, kind, None, len(data), verified_sha256
    if kind == "docx":
        document = read_document(data)
        if not document.paragraphs:
            notice = "source_unreadable" if document.problems else "empty_source"
        else:
            notice = None
    elif kind == "markdown":
        document, notice = _text_document(data, markdown=True)
    elif kind in {"text", "csv"}:
        document, notice = _text_document(data, markdown=False)
    elif kind == "pdf":
        document, notice = _pdf_document(data)
    elif kind == "pptx":
        document, notice = _pptx_document(data)
    elif kind == "xlsx":
        document, notice = _xlsx_document(data)
    else:
        document, notice = _empty_document(()), "unsupported_source"
    with _DOCUMENT_CACHE_LOCK:
        _DOCUMENT_CACHE[key] = document
        _DOCUMENT_CACHE.move_to_end(key)
        while len(_DOCUMENT_CACHE) > _MANUSCRIPT_CACHE_SIZE:
            _DOCUMENT_CACHE.popitem(last=False)
    return document, sha256, kind, notice, len(data), verified_sha256


def read_manuscript_paragraphs(
    context: ApplicationContext,
    *,
    project_id: str,
    version_id: str,
) -> tuple[str, ...]:
    """The version's accepted paragraphs in the reader's canonical order.

    **The canonical order, not the desk's visible blocks.** A suggestion
    source indexes this tuple by ``FeedbackEvent.anchor_paragraph``, which
    is the reader's 0-based index into every ``w:p`` in the document —
    table cells and blank paragraphs included. The desk's manuscript read
    groups and numbers blocks for display; this read stays in the
    coordinate the stored anchors use.
    """
    document, _, _, _, _, _ = _read_review_document(
        context, project_id=project_id, version_id=version_id
    )
    return document.paragraphs


def read_review_manuscript(
    context: ApplicationContext,
    *,
    project_id: str,
    version_id: str,
) -> ReviewManuscript:
    """The manuscript's visible blocks, in document order, in the accepted view.

    **The accepted view is the workbench's view.** The middle column shows
    the text as if every tracked change were accepted — the same view the
    feedback reader anchors into, so an anchor's offsets name the text this
    read returns.

    **The blocks are the document's real structure.** A table is one block
    with its rows and cells, not one paragraph per cell; a blank paragraph
    is not drawn and does not take a visible number; a caption carries the
    reader's caption flag. Each visible block carries both its canonical
    ``index`` (the anchor coordinate) and its continuous visible ``number``
    (what the desk draws), so the two cannot be confused.

    :raises ApplicationRefusedError: the project or the version is not
        there, the policy denied reading the material, or the bytes have
        drifted from the version's hash.
    """
    document, sha256, source_kind, notice, size, verified_sha256 = _read_review_document(
        context, project_id=project_id, version_id=version_id
    )
    key = (str(context.workspace.selected_root), verified_sha256, size, project_id, version_id)
    with _MANUSCRIPT_CACHE_LOCK:
        cached = _MANUSCRIPT_CACHE.get(key)
        if cached is not None:
            _MANUSCRIPT_CACHE.move_to_end(key)
            return cached
    blocks: list[ReviewBlock] = []
    number = 0
    for block in document.blocks:
        if block.kind == "paragraph":
            raw = block.paragraph
            if raw is None:
                continue
            text = document.paragraphs[raw]
            if text.strip() == "":
                continue
            number += 1
            blocks.append(
                ReviewParagraphBlock(
                    block_kind="paragraph",
                    paragraph=ReviewParagraph(
                        index=raw + 1,
                        number=number,
                        text=text,
                        heading_level=document.heading_levels[raw],
                        caption=document.caption_flags[raw],
                    ),
                )
            )
            continue
        table = block.table
        if table is None:
            continue
        rows = tuple(
            ReviewTableRow(
                cells=tuple(
                    ReviewTableCell(
                        text=cell.text,
                        paragraphs=tuple(index + 1 for index in cell.paragraphs),
                    )
                    for cell in row.cells
                )
            )
            for row in table.rows
        )
        if not any(cell.text.strip() for row in rows for cell in row.cells):
            continue
        number += 1
        first = table.paragraphs[0] + 1 if table.paragraphs else 0
        blocks.append(
            ReviewTableBlock(
                block_kind="table",
                table=ReviewTable(
                    index=first,
                    number=number,
                    rows=rows,
                    paragraphs=tuple(index + 1 for index in table.paragraphs),
                ),
            )
        )
    manuscript = ReviewManuscript(
        project_id=project_id,
        version_id=version_id,
        sha256=sha256,
        blocks=tuple(blocks),
        source_kind=source_kind,
        notice=notice,
    )
    with _MANUSCRIPT_CACHE_LOCK:
        _MANUSCRIPT_CACHE[key] = manuscript
        _MANUSCRIPT_CACHE.move_to_end(key)
        while len(_MANUSCRIPT_CACHE) > _MANUSCRIPT_CACHE_SIZE:
            _MANUSCRIPT_CACHE.popitem(last=False)
    return manuscript


#: The column the suggestion's evidence lives in, once the migration that
#: carries it lands. Detected, not assumed: a read that guesses the column's
#: presence either crashes on a schema that lacks it or, worse, silently
#: reports ``()`` where the store holds evidence — and a silent ``()`` is a
#: proposal shown standing on its own words with nothing cited, which reads
#: as a fact rather than as a gap.
_EVIDENCE_COLUMN: Final[str] = "evidence_refs"
_EVIDENCE_COLUMN_CACHE_KEY: Final[str] = "labcairn.review.suggestion.evidence_column"

#: The column the suggestion's grounds live in, once the migration that
#: carries it lands. Detected by the same probe as the evidence column, for
#: the same reason: a schema without it holds suggestions whose model gave no
#: grounds, and a read that guessed would either crash or report a reason
#: nobody recorded.
_GROUNDS_COLUMN: Final[str] = "grounds"
_GROUNDS_COLUMN_CACHE_KEY: Final[str] = "labcairn.review.suggestion.grounds_column"


def _suggestion_evidence_column_present(context: ApplicationContext) -> bool:
    """Whether this database's ``review_suggestions`` carries the evidence column.

    **Probed, and cached on the session rather than on the process.** The
    schema is a fact about the *database*, and two databases in one process
    — which is what a test run is — can disagree about it, so a process-level
    answer would be right for one and wrong for the other. The session is
    the object that names its own database, so the answer is cached where the
    database is named.
    """
    session = context.store.session
    cached = session.info.get(_EVIDENCE_COLUMN_CACHE_KEY)
    if cached is not None:
        return bool(cached)
    columns = {
        row[1] for row in session.execute(sa.text("PRAGMA table_info(review_suggestions)")).all()
    }
    present = _EVIDENCE_COLUMN in columns
    session.info[_EVIDENCE_COLUMN_CACHE_KEY] = present
    return present


def _suggestion_grounds_column_present(context: ApplicationContext) -> bool:
    """Whether this database's ``review_suggestions`` carries the grounds column.

    Same session-scoped probe as the evidence column: the schema is a fact
    about the database, and a test run holds several at once.
    """
    session = context.store.session
    cached = session.info.get(_GROUNDS_COLUMN_CACHE_KEY)
    if cached is not None:
        return bool(cached)
    columns = {
        row[1] for row in session.execute(sa.text("PRAGMA table_info(review_suggestions)")).all()
    }
    present = _GROUNDS_COLUMN in columns
    session.info[_GROUNDS_COLUMN_CACHE_KEY] = present
    return present


def record_review_suggestion(
    context: ApplicationContext,
    *,
    project_id: str,
    version_id: str,
    feedback_id: str,
    part: str,
    paragraph: int,
    old_text: str,
    new_text: str,
    author: str,
    proposed_at: datetime | None = None,
    evidence_refs: tuple[str, ...] = (),
    grounds: str | None = None,
) -> ReviewSuggestionData:
    """Store one suggestion the model proposed, verbatim in the seam's units.

    **A proposal is a record, not a decision.** Writing one grants nothing,
    changes nothing, and applies nothing; the verdict is
    :func:`record_review_decision`'s to take. **One suggestion per opinion**:
    a second insert under the same ``feedback_id`` refreshes the proposal,
    and the row the store holds is the proposal that stands — the same rule
    the chain's derived ids apply to re-reading a comment.

    :raises ApplicationRefusedError: the opinion is not in the chain, or the
        proposal's fields are unusable.
    """
    moment = proposed_at if proposed_at is not None else datetime.now(UTC)
    _require_project(context, project_id)
    _require_version(context, project_id, version_id)
    if feedback_row(context.store.session, feedback_id) is None:
        raise chain_refused(
            ChainRefusal.FEEDBACK_NOT_FOUND,
            f"the chain holds no comment with the id {feedback_id!r}. A suggestion "
            "answers an opinion, and a suggestion about an opinion nobody holds is "
            "a proposal about nothing.",
        )
    if paragraph < 1:
        raise ApplicationRefusedError(
            ApplicationRefusal.ARGUMENTS_INVALID,
            f"the paragraph ordinal must be 1-based and positive, not {paragraph}.",
        )
    if not part or not author:
        raise ApplicationRefusedError(
            ApplicationRefusal.ARGUMENTS_INVALID,
            "a suggestion names the part it edits and who proposed it; both were empty.",
        )
    if any(not reference for reference in evidence_refs):
        raise ApplicationRefusedError(
            ApplicationRefusal.ARGUMENTS_INVALID,
            "the evidence a suggestion rests on is a list of references, and one of them "
            f"was empty: {evidence_refs!r}. An empty reference is not evidence.",
        )

    # **A caller who asks for evidence, and a store that cannot hold it.** The
    # schema's own column is what makes the advice carry its evidence (plan
    # §6.2), and dropping the list because the column is absent would write a
    # suggestion that reads as standing on its own words with nothing cited —
    # a fact nobody said. The refusal names the gap instead: the proposal
    # without its evidence is refused, not recorded smaller.
    if evidence_refs and not _suggestion_evidence_column_present(context):
        raise ApplicationRefusedError(
            ApplicationRefusal.NOT_IMPLEMENTED,
            "this database's review_suggestions carries no evidence_refs column, so a "
            "suggestion with evidence cannot be recorded here. The column's migration is "
            "what has to change; recording the proposal without its evidence would say "
            "the advice stands on nothing when it does not.",
        )
    # **An empty grounds is no grounds.** Whitespace is not a reason, and a
    # model's stray newline must not read as one; the absence is preserved as
    # the absence. A store without the column refuses a provided reason by
    # name, the way it refuses evidence, rather than recording the proposal
    # with the grounds dropped.
    grounds = grounds.strip() if grounds is not None else None
    if grounds == "":
        grounds = None
    if grounds is not None and not _suggestion_grounds_column_present(context):
        raise ApplicationRefusedError(
            ApplicationRefusal.NOT_IMPLEMENTED,
            "this database's review_suggestions carries no grounds column, so a "
            "suggestion with grounds cannot be recorded here. The column's migration is "
            "what has to change; recording the proposal without its grounds would drop "
            "the model's own reason without saying so.",
        )

    now = datetime.now(UTC)
    existing = context.store.session.get(ReviewSuggestionRow, feedback_id)
    if existing is not None:
        # **A refreshed proposal is the same row.** The fields move; the id
        # does not, and neither does the fact that this is one opinion's
        # one standing proposal.
        existing.part = part
        existing.paragraph = paragraph
        existing.old_text = old_text
        existing.new_text = new_text
        existing.author = author
        existing.proposed_at = moment
        existing.version_id = version_id
        if evidence_refs:
            setattr(existing, _EVIDENCE_COLUMN, list(evidence_refs))
        if grounds is not None:
            setattr(existing, _GROUNDS_COLUMN, grounds)
        context.store.session.commit()
        row = existing
    else:
        row = ReviewSuggestionRow(
            feedback_id=feedback_id,
            project_id=project_id,
            version_id=version_id,
            part=part,
            paragraph=paragraph,
            old_text=old_text,
            new_text=new_text,
            author=author,
            proposed_at=moment,
            created_at=now,
        )
        if evidence_refs:
            setattr(row, _EVIDENCE_COLUMN, list(evidence_refs))
        if grounds is not None:
            setattr(row, _GROUNDS_COLUMN, grounds)
        context.store.session.add(row)
        context.store.session.commit()
    stored_refs = tuple(getattr(row, _EVIDENCE_COLUMN, ()))
    # **The store is read back, not assumed.** A column the database carries
    # and a mapper that does not know it are two facts, and the second makes
    # the write land in the instance's dictionary while the INSERT leaves the
    # column out: the caller asked for evidence and the record would come
    # back silent. Comparing what was asked for with what the row holds turns
    # that into a refusal at the write rather than a silent drop.
    if evidence_refs and stored_refs != evidence_refs:
        raise ApplicationRefusedError(
            ApplicationRefusal.NOT_IMPLEMENTED,
            "the review_suggestions row was written, but its evidence_refs came "
            f"back as {stored_refs!r} where {evidence_refs!r} was recorded. The mapper "
            "and the schema disagree about the column, and a suggestion recorded "
            "without the evidence it was given would read as standing on nothing.",
        )
    return ReviewSuggestionData(
        part=row.part,
        paragraph=row.paragraph,
        old_text=row.old_text,
        new_text=row.new_text,
        author=row.author,
        proposed_at=row.proposed_at.isoformat(),
        evidence_refs=stored_refs,
        grounds=getattr(row, _GROUNDS_COLUMN, None),
    )


def record_review_decision(
    context: ApplicationContext,
    *,
    project_id: str,
    feedback_id: str,
    verdict: str,
    operator: str,
    needs_evidence: bool = False,
    decided_at: datetime | None = None,
) -> ReviewDecisionData:
    """Store the reviewer's verdict on one opinion's suggestion.

    **A verdict on nothing is refused.** The opinion must be in the chain,
    and an ``accepted`` or ``partly_accepted`` verdict must have a stored
    suggestion to accept — a reviewer who approves a proposal nobody made
    would be approval theatre, and the record would say a decision was made
    that was not.

    **A verdict that stands is one row.** A reviewer who revises their own
    verdict writes the row again under the same id; the store holds the
    verdict that stands, and the apply step reads it from here.

    :raises ApplicationRefusedError: the opinion is not in the chain, the
        verdict accepts a suggestion that does not exist, the verdict is
        not one of the four, or the operator handle is empty.
    """
    from labcairn.papers.binding import APPLIED_VERDICTS, ReviewVerdict

    moment = decided_at if decided_at is not None else datetime.now(UTC)
    _require_project(context, project_id)
    if not operator:
        raise ApplicationRefusedError(
            ApplicationRefusal.ARGUMENTS_INVALID,
            "a decision names the reviewer; the operator handle was empty.",
        )
    try:
        parsed_verdict = ReviewVerdict(verdict)
    except ValueError as error:
        raise ApplicationRefusedError(
            ApplicationRefusal.ARGUMENTS_INVALID,
            f"{verdict!r} is not one of the four review verdicts "
            f"({', '.join(member.value for member in ReviewVerdict)}).",
        ) from error
    event_row = feedback_row(context.store.session, feedback_id)
    if event_row is None:
        raise chain_refused(
            ChainRefusal.FEEDBACK_NOT_FOUND,
            f"the chain holds no comment with the id {feedback_id!r}. A verdict is "
            "about an opinion, and a verdict about an opinion nobody holds decides "
            "nothing.",
        )
    version_id = event_row.version_id
    if parsed_verdict in APPLIED_VERDICTS:
        suggestion = context.store.session.get(ReviewSuggestionRow, feedback_id)
        if suggestion is None:
            raise ApplicationRefusedError(
                ApplicationRefusal.ARGUMENTS_INVALID,
                f"the opinion {feedback_id!r} carries no stored suggestion, so there "
                f"is nothing for the verdict {parsed_verdict.value!r} to accept. "
                "Reviewing a proposal nobody made would be a decision about nothing.",
            )

    now = datetime.now(UTC)
    existing = context.store.session.get(ReviewDecisionRow, feedback_id)
    if existing is not None:
        existing.verdict = parsed_verdict.value
        existing.needs_evidence = needs_evidence
        existing.operator = operator
        existing.decided_at = moment
        existing.version_id = version_id
        context.store.session.commit()
        row = existing
    else:
        row = ReviewDecisionRow(
            feedback_id=feedback_id,
            project_id=project_id,
            version_id=version_id,
            verdict=parsed_verdict.value,
            needs_evidence=needs_evidence,
            operator=operator,
            decided_at=moment,
            created_at=now,
        )
        context.store.session.add(row)
        context.store.session.commit()
    return ReviewDecisionData(
        verdict=row.verdict,
        needs_evidence=row.needs_evidence,
        operator=row.operator,
        decided_at=row.decided_at.isoformat(),
    )


def _handover_data(handover: Handover) -> ReviewHandover:
    """One seam refusal, as the apply and preview results carry it."""
    return ReviewHandover(
        feedback_id=handover.feedback_id,
        reason=handover.reason,
        detail=handover.detail,
        handover=handover.handover,
    )


def apply_review(
    context: ApplicationContext,
    request: ApplyReviewRequest,
    *,
    cancel_check: CancelCheck | None = None,
) -> ReviewApplyResult:
    """Run the stored, approved set through the binding and close the round.

    **The decisions are read from the store, not from the request.** The
    workbench does not send verdicts with the apply call; the apply step
    reads what the reviewer wrote, which is what makes the applied set
    auditable after the fact — the store, not the request body, is the
    record of what was approved.

    **The binding's guards are the guards.** Duplicate publications,
    stale approvals, consent and the loop's own receipt discipline are
    :func:`labcairn.papers.binding.apply_approved_edits`'s, unchanged; this
    module adds none. The cancellation hook is passed through untouched: a
    surface that can ask its operator "stop this round?" names the answer as
    a :class:`CancelCheck`, and the binding asks it before each publication.

    :param cancel_check: the binding's cancellation injection, verbatim.
    :raises ApplicationRefusedError: nothing has been decided yet (there is
        no approved set and no operator to name), the round was cancelled
        (``apply_cancelled``), or the binding refused the round for the reason
        it names.
    """
    from labcairn.papers.binding import ReviewDecision, ReviewVerdict, apply_approved_edits

    _require_project(context, request.project_id)
    context = context_for_project_task(context, request.project_id)
    session = context.store.session
    decision_rows = session.scalars(
        select(ReviewDecisionRow).where(ReviewDecisionRow.project_id == request.project_id)
    ).all()
    decisions: list[ReviewDecision] = []
    for row in decision_rows:
        event_row = session.get(FeedbackEventRow, row.feedback_id)
        if event_row is None:
            continue
        decisions.append(
            ReviewDecision(
                feedback_id=row.feedback_id,
                verdict=ReviewVerdict(row.verdict),
                operator=row.operator,
                decided_at=row.decided_at,
                needs_evidence=row.needs_evidence,
            )
        )
    if not decisions:
        raise ApplicationRefusedError(
            ApplicationRefusal.ARGUMENTS_INVALID,
            f"the project {request.project_id!r} holds no review decision, so "
            "there is no approved set to apply. Applying nothing would publish a "
            "version nobody reviewed.",
        )
    opened = _open_binding_from_store(context, request)
    closed = apply_approved_edits(
        context,
        project_id=request.project_id,
        input_version_id=request.input_version_id,
        opened=opened,
        decisions=decisions,
        source_root_id=request.source_root_id,
        source_key=request.source_key,
        output_label=request.output_label,
        cancel_check=cancel_check,
        window_end=datetime.fromisoformat(request.window_end),
    )
    # **The quality report is measured from the round's own manifest, at the
    # close.** The dossier the binding just wrote is the same record this
    # result's ids come from, so the checks cannot describe another round.
    # A check that fails does not refuse the round: the round landed, and
    # the report names what does not hold — which is §7.4's own shape, a
    # record of quality rather than a second gate in front of it.

    quality = run_round_quality_checks(
        context,
        project_id=request.project_id,
        dossier_artifact_id=closed.dossier_artifact_id,
    )
    return ReviewApplyResult(
        project_id=request.project_id,
        input_version_id=request.input_version_id,
        output_version_id=closed.output_version.version_id,
        edge_id=closed.edge.edge_id,
        marked_receipt_id=closed.marked_publication.publication.receipt_id,
        marked_sha256=closed.marked_publication.publication_sha256,
        clean_receipt_id=closed.clean_publication.publication.receipt_id,
        clean_sha256=closed.clean_publication.publication_sha256,
        dossier_artifact_id=closed.dossier_artifact_id,
        applied=tuple(edit.feedback_id for edit in closed.edits),
        handovers=tuple(_handover_data(handover) for handover in closed.handovers),
        unresolved=tuple(
            ReviewUnresolved(
                feedback_id=task.feedback_id,
                reason=task.reason,
                detail=task.detail,
            )
            for task in closed.unresolved
        ),
        quality=quality,
    )


def preview_review_apply(
    context: ApplicationContext,
    request: ApplyReviewRequest,
) -> ReviewPreview:
    """Measure what one apply round would do, without doing any of it.

    **The preview runs the apply step's own pieces, and writes nothing.**
    The opinions are classified by the binding's own reader, the approved
    set is selected by the binding's own filter, and the drafts are folded
    by the apply step's own rewrite loop — extracted into
    :func:`labcairn.papers.binding.fold_approved_edits` so the preview and
    the apply cannot drift into two spellings of one step. What the preview
    adds is the discipline of the dry run: no file is written, no store row
    is written, and :func:`labcairn.papers.binding.apply_approved_edits` is
    never called — a preview that published would be the apply step wearing
    a preview's name.

    **The digests are the apply's digests, on purpose.** The same original
    bytes, read through the same permitted read and folded in the same
    order, give the sha256 the apply's publications will carry. A caller
    applies the round and compares; the equality is the witness that the
    preview did not lie, and :mod:`tests.test_review_api` is where it is
    witnessed.

    **The verdict counts are over the reviewer's decisions, not the model's
    suggestions.** ``pending`` and ``rejected`` count the stored decisions
    for the input version, including an opinion the model never suggested
    an edit for; an accepted decision with no stored suggestion produces no
    edit and is not counted in ``applied``. ``applied`` counts the stored
    suggestions the approved verdicts fold into the drafts, and neither
    pending nor rejected suggestions appear in ``affected_paragraphs`` nor
    in ``edits``.

    :raises ApplicationRefusedError: the project or the version is not
        there, the material is denied or unreadable, or the stored
        suggestions cannot be read.
    """
    from labcairn.editing.drafts import ApprovedEdit
    from labcairn.papers.binding import (
        LocationState,
        ModelSuggestion,
        ReviewDecision,
        ReviewVerdict,
        _approved_suggestions,
        _locate_opinions,
        fold_approved_edits,
    )
    from labcairn.security.capabilities import CapabilityId
    from labcairn.workspace.readonly import SourceMaterial

    _require_project(context, request.project_id)
    _require_version(context, request.project_id, request.input_version_id)
    session = context.store.session
    decision_rows = session.scalars(
        select(ReviewDecisionRow).where(
            ReviewDecisionRow.project_id == request.project_id,
            ReviewDecisionRow.version_id == request.input_version_id,
        )
    ).all()
    decisions: list[ReviewDecision] = []
    for row in decision_rows:
        event_row = session.get(FeedbackEventRow, row.feedback_id)
        if event_row is None:
            continue
        decisions.append(
            ReviewDecision(
                feedback_id=row.feedback_id,
                verdict=ReviewVerdict(row.verdict),
                operator=row.operator,
                decided_at=row.decided_at,
                needs_evidence=row.needs_evidence,
            )
        )
    if not decisions:
        # **The apply's own guard, mirrored.** A round nobody reviewed has no
        # approved set, and the apply refuses it rather than publishing an
        # unreviewed version. The preview shows the same refusal, because a
        # preview that answered "nothing will change, you are clear to apply"
        # about a round the apply would refuse would be a preview that lied
        # by omission.
        raise ApplicationRefusedError(
            ApplicationRefusal.ARGUMENTS_INVALID,
            f"the project {request.project_id!r} holds no review decision, so "
            "there is no approved set to preview. Applying nothing would publish a "
            "version nobody reviewed.",
        )
    verdict_by_id = {decision.feedback_id: decision for decision in decisions}

    # **The suggestions are the stored ones, read the way the apply reads
    # them.** The apply's suggestion source reads this module's own table
    # for the located opinions; the preview reads the same rows under the
    # same filter, so the two candidate sets are the same set in the same
    # order — which is what makes the folded digests comparable.
    suggestions: list[ModelSuggestion] = []
    for binding in _locate_opinions(
        context, project_id=request.project_id, version_id=request.input_version_id
    ):
        if binding.location_state is not LocationState.LOCATED:
            continue
        suggestion_row = session.get(ReviewSuggestionRow, binding.feedback_id)
        if suggestion_row is None:
            continue
        suggestions.append(
            ModelSuggestion(
                feedback_id=binding.feedback_id,
                edit=ApprovedEdit(
                    part=suggestion_row.part,
                    paragraph=suggestion_row.paragraph,
                    old_text=suggestion_row.old_text,
                    new_text=suggestion_row.new_text,
                    author=suggestion_row.author,
                    date=suggestion_row.proposed_at.isoformat(),
                ),
            )
        )

    pending = sum(
        1
        for row in decision_rows
        if row.verdict == ReviewVerdict.PENDING.value and not row.needs_evidence
    )
    needs_evidence = sum(
        1
        for row in decision_rows
        if row.verdict == ReviewVerdict.PENDING.value and row.needs_evidence
    )
    rejected = sum(1 for row in decision_rows if row.verdict == ReviewVerdict.REJECTED.value)

    material = SourceMaterial(context.workspace, context.policy)
    original_bytes = material.read_permitted(
        request.source_key,
        root_id=request.source_root_id,
        capability=CapabilityId.SOURCE_READ.value,
    )
    approved = _approved_suggestions(suggestions, verdict_by_id)
    folded = fold_approved_edits(original_bytes, approved)
    return ReviewPreview(
        project_id=request.project_id,
        input_version_id=request.input_version_id,
        applied=len(folded.applied),
        pending=pending,
        needs_evidence=needs_evidence,
        rejected=rejected,
        affected_paragraphs=tuple(sorted({s.edit.paragraph for s in folded.applied})),
        edits=tuple(
            PreviewEditSummary(
                feedback_id=suggestion.feedback_id,
                part=suggestion.edit.part,
                paragraph=suggestion.edit.paragraph,
                old_text=suggestion.edit.old_text,
                new_text=suggestion.edit.new_text,
                author=suggestion.edit.author,
            )
            for suggestion in folded.applied
        ),
        handovers=tuple(_handover_data(handover) for handover in folded.handovers),
        marked_sha256=hashlib.sha256(folded.marked_bytes).hexdigest(),
        marked_size_bytes=len(folded.marked_bytes),
        clean_sha256=hashlib.sha256(folded.clean_bytes).hexdigest(),
        clean_size_bytes=len(folded.clean_bytes),
        original_sha256=hashlib.sha256(original_bytes).hexdigest(),
        original_size_bytes=len(original_bytes),
    )


def export_deliverables(
    context: ApplicationContext,
    request: ExportDeliverablesRequest,
    *,
    resume: bool = False,
) -> DeliverablesExport:
    """The four deliverables of one closed binding, read from its manifest.

    **The manifest is the export's authority.** The dossier names the task,
    the input version, the output version and the two publication receipts;
    the drafts' bytes are read back through the artefact layer under the
    policy's own verdict, and each is hash-checked against the digest the
    manifest binds — an export whose bytes had drifted from the binding
    would carry a deliverable nobody signed for (execution plan §7.3's
    digest check, at the export's door).

    **The response table and the quality report are rendered from the
    manifest, not re-derived.** The renderers are the deliverables' own
    (LC-P3-04's), and they take the manifest's own JSON — the same bytes
    the binding wrote — so a report that says a change landed says it
    because the chain recorded it, not because the export re-counted.

    **A resumed export lands the files it completes, and re-lands the ones
    it cannot trust.** ``resume`` writes each deliverable into the task
    output area under the relative path the export names, but only after
    checking what is already there: a file whose bytes hash to the
    deliverable's own digest is left untouched, and a file that is missing,
    short, or hashes differently is written again whole. An interruption
    between two writes therefore costs one re-export, not a corrupt
    deliverable — the check is the manifest's own binding, so "already done"
    means "byte-identical to what the binding recorded", never "the file
    happens to exist". The four files land through the one atomic write
    point, so a crash mid-write leaves the old file or the new one, never a
    half-written deliverable.

    :param resume: write the deliverables into the task output area,
        skipping the ones already complete and re-exporting the rest.
    :raises ApplicationRefusedError: the project is not there, the dossier
        artefact is not there or is not a manifest, the manifest binds
        another project, or a draft's bytes no longer hash to what the
        manifest binds.
    """
    from pathlib import PurePosixPath

    from labcairn.application.artifacts import read_artifact
    from labcairn.papers.binding import DossierManifest
    from labcairn.reports.quality_report import render_quality_report_markdown
    from labcairn.reports.receipt import ArtifactKind
    from labcairn.reports.response_table import render_response_table_markdown

    _require_project(context, request.project_id)
    context = context_for_project_task(context, request.project_id)
    dossier = read_artifact(
        context, request.dossier_artifact_id, max_bytes=MAX_EXPORT_ARTEFACT_BYTES
    )
    if dossier.receipt.kind is not ArtifactKind.MANIFEST:
        raise ApplicationRefusedError(
            ApplicationRefusal.ARGUMENTS_INVALID,
            f"the artefact {request.dossier_artifact_id!r} is a "
            f"{dossier.receipt.kind.value!r} receipt, not a dossier manifest. "
            "The deliverables export reads the binding's own manifest, and "
            "another artefact names no binding to export.",
        )
    manifest = DossierManifest.model_validate_json(dossier.content.decode("utf-8"))
    if manifest.project_id != request.project_id:
        raise ApplicationRefusedError(
            ApplicationRefusal.ARGUMENTS_INVALID,
            f"the dossier {request.dossier_artifact_id!r} binds the project "
            f"{manifest.project_id!r}, not {request.project_id!r}. A dossier "
            "is exported to the project it binds, or not at all.",
        )

    marked = read_artifact(context, manifest.marked_receipt_id, max_bytes=MAX_EXPORT_ARTEFACT_BYTES)
    clean = read_artifact(context, manifest.clean_receipt_id, max_bytes=MAX_EXPORT_ARTEFACT_BYTES)
    marked_sha256 = hashlib.sha256(marked.content).hexdigest()
    clean_sha256 = hashlib.sha256(clean.content).hexdigest()
    if marked_sha256 != manifest.marked_sha256:
        raise ApplicationRefusedError(
            ApplicationRefusal.SOURCE_DRIFTED,
            f"the marked draft {manifest.marked_receipt_id!r} hashes to "
            f"{marked_sha256}, but the dossier binds {manifest.marked_sha256}. "
            "The bytes on disk are not the bytes the binding recorded, and an "
            "export of them would carry a deliverable nobody bound.",
        )
    if clean_sha256 != manifest.clean_sha256:
        raise ApplicationRefusedError(
            ApplicationRefusal.SOURCE_DRIFTED,
            f"the clean draft {manifest.clean_receipt_id!r} hashes to "
            f"{clean_sha256}, but the dossier binds {manifest.clean_sha256}. "
            "The bytes on disk are not the bytes the binding recorded, and an "
            "export of them would carry a deliverable nobody bound.",
        )

    manifest_json = dossier.content.decode("utf-8")
    response_table = render_response_table_markdown(manifest_json)
    quality_report = render_quality_report_markdown(manifest_json)
    # **The rendered deliverables are named beside the drafts they answer.**
    # They are rendered, not written — the caller decides where they land —
    # and the suggested name is the dossier's own directory, so one
    # revision's four deliverables sit together on the reader's disk too.
    base = PurePosixPath(dossier.receipt.relative_path).parent
    deliverables = (
        DeliverableFile(
            kind="marked",
            relative_path=marked.receipt.relative_path,
            content=marked.content,
            sha256=marked_sha256,
            size_bytes=len(marked.content),
            filename=deliverable_filename("marked", manifest.output_version_id),
            content_type=deliverable_content_type("marked"),
        ),
        DeliverableFile(
            kind="clean",
            relative_path=clean.receipt.relative_path,
            content=clean.content,
            sha256=clean_sha256,
            size_bytes=len(clean.content),
            filename=deliverable_filename("clean", manifest.output_version_id),
            content_type=deliverable_content_type("clean"),
        ),
        DeliverableFile(
            kind="response_table",
            relative_path=(base / "response-table.md").as_posix(),
            content=response_table,
            sha256=hashlib.sha256(response_table).hexdigest(),
            size_bytes=len(response_table),
            filename=deliverable_filename("response_table", manifest.output_version_id),
            content_type=deliverable_content_type("response_table"),
        ),
        DeliverableFile(
            kind="quality_report",
            relative_path=(base / "quality-report.md").as_posix(),
            content=quality_report,
            sha256=hashlib.sha256(quality_report).hexdigest(),
            size_bytes=len(quality_report),
            filename=deliverable_filename("quality_report", manifest.output_version_id),
            content_type=deliverable_content_type("quality_report"),
        ),
    )
    if resume:
        _resume_deliverable_writes(context, deliverables)
    # **The export is a stage of the round, and it says so.** The plan the
    # product serves reads its export step from the row written here; an export
    # that rendered four deliverables and recorded no stage would be a step the
    # plan could only draw as waiting over a round that had been exported. It is
    # written last, in one transaction, so an export that was refused — the
    # bytes drifted, the dossier binds another project — leaves no stage at all.
    records.record_completed_stage(
        context,
        stage_name=EXPORT_ROW,
        output_hashes=tuple(deliverable.sha256 for deliverable in deliverables),
        now=datetime.now(UTC),
    )
    audit_record = _export_audit_record(
        context,
        manifest_artifact_id=request.dossier_artifact_id,
        manifest_sha256=hashlib.sha256(dossier.content).hexdigest(),
        project_id=request.project_id,
        input_version_id=manifest.input_version_id,
        output_version_id=manifest.output_version_id,
    )
    return DeliverablesExport(
        project_id=request.project_id,
        dossier_artifact_id=request.dossier_artifact_id,
        task_id=manifest.task_id,
        input_version_id=manifest.input_version_id,
        output_version_id=manifest.output_version_id,
        marked_receipt_id=manifest.marked_receipt_id,
        clean_receipt_id=manifest.clean_receipt_id,
        edge_id=manifest.edge_id,
        deliverables=deliverables,
        audit_record=audit_record,
    )


def _resume_deliverable_writes(
    context: ApplicationContext,
    deliverables: tuple[DeliverableFile, ...],
) -> None:
    """Land each deliverable that is not already complete, through the write point.

    **"Already complete" is a hash comparison, not a presence check.** A file
    left behind by an interrupted export is trusted only when its bytes hash
    to the digest the binding recorded; everything else — missing, truncated,
    or carrying bytes nobody bound — is written again whole. One write point,
    one atomic replace per file: the resumed export either leaves the old
    bytes or the bound bytes, never a half-written deliverable.
    """
    from labcairn.workspace.outputs import TaskOutputArea

    area = TaskOutputArea(context.workspace)
    for deliverable in deliverables:
        path = context.workspace.path_in(
            deliverable.relative_path, context.workspace.output_root.root_id
        ).real_path
        if path.is_file():
            try:
                if hashlib.sha256(path.read_bytes()).hexdigest() == deliverable.sha256:
                    continue
            except OSError:
                pass  # unreadable is not complete: fall through and rewrite it
        area.write(deliverable.relative_path, deliverable.content)


def _open_binding_from_store(
    context: ApplicationContext, request: ApplyReviewRequest
) -> BindingOpened:
    """Open the binding, with the stored suggestions as the suggestion source.

    **The suggestions come from the store, and the store only.** The
    binding's suggestion source is a function; here it reads this module's
    own table, so what the apply step applies is what the workbench showed
    the reviewer — the same bytes, not a re-derivation.
    """
    from labcairn.editing.drafts import ApprovedEdit
    from labcairn.papers.binding import open_binding
    from labcairn.papers.feedback import FeedbackEvent

    session = context.store.session

    def stored_suggestions(event: FeedbackEvent) -> ApprovedEdit | None:
        row = session.get(ReviewSuggestionRow, event.feedback_id)
        if row is None:
            return None
        return ApprovedEdit(
            part=row.part,
            paragraph=row.paragraph,
            old_text=row.old_text,
            new_text=row.new_text,
            author=row.author,
            date=row.proposed_at.isoformat(),
        )

    return open_binding(
        context,
        project_id=request.project_id,
        version_id=request.input_version_id,
        source_root_id=request.source_root_id,
        source_key=request.source_key,
        suggest=stored_suggestions,
    )
