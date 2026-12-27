/**
 * The review-API contract, as the workbench reads it.
 *
 * These types mirror the shapes agreed in
 * `docs/plans/LC-P4-CAP-review-api-contract.md` (v1, 2026-11-23): the
 * opinion list the left column draws, the manuscript the middle column
 * draws, and the decision a person records in the right column. The service
 * serves the `/review` routes (`src/labcairn/api/routes.py`), and
 * `reviewClient.ts` reads them; `fixtures/review-sample.json` stays as the
 * labelled fallback for a workspace that has no review round, so that
 * fixture must still satisfy these types — a shape it drifts from is a shape
 * the workbench would misread when it draws the fallback. These shapes stay
 * whichever side answered.
 */

/** Where an opinion's anchor stands, in the binding's own words. */
export type AnchorStatus = 'resolved' | 'unknown' | 'position'

/** Whether an opinion is placed, needs evidence, or sits at an uncertain location. */
export type LocationState = 'located' | 'needs_evidence' | 'uncertain_location'

/** The four verdicts a person may record on one opinion. */
export type ReviewVerdict = 'accepted' | 'partly_accepted' | 'rejected' | 'pending'

/** How far the chain says an opinion has been answered. */
export type ResponseState = 'addressed' | 'partially_addressed' | 'not_addressed' | 'pending'

/**
 * Where in the DOCX the comment was written.
 *
 * The contract names this "the DocxLocator JSON" and does not pin its
 * fields, so the workbench reads it as the opaque record it is: carried and
 * shown as provenance, never interpreted here.
 */
export type CommentLocator = Readonly<Record<string, unknown>>

/** The rewrite the model proposes for one run of text. */
export interface ReviewSuggestion {
  /** The document part the rewrite touches. */
  readonly part: string
  /** The 1-based paragraph the rewrite touches. */
  readonly paragraph: number
  /** The whole run's text the seam would rewrite. */
  readonly old_text: string
  /** The text the seam would write in its place. */
  readonly new_text: string
  /** Who proposed it — a model handle, `model:…`. */
  readonly author: string
  /** When it was proposed. */
  readonly proposed_at: string
  /**
   * The evidence the proposal rests on, in the chain's own vocabulary.
   *
   * **ADR-0018 D3's `evidence_refs` — "the evidence it rests on" — carried on
   * the advice, and ADR-0017 D5's definition of the same field: "what decided
   * it — the evidence rows, the check log, or the person". The references are
   * opaque strings the chain already knows how to resolve; this surface does
   * not interpret them, and an empty list is the suggestion standing on its
   * own words with nothing cited.
   */
  readonly evidence_refs: readonly string[]
  /**
   * The model's own one-line reason for the replacement, when it gave one.
   *
   * The loop asks every model for a `GROUNDS:` line beside the replacement
   * and stores what came back verbatim. `null` — or an absent field on a
   * record written before the contract carried it — is the honest absence:
   * an answer that ignored the instruction has no reason, and the desk says
   * nothing rather than inventing one.
   */
  readonly grounds: string | null
}

/** One person's verdict on one opinion, as the service records it. */
export interface ReviewDecision {
  readonly verdict: ReviewVerdict
  /** The human's handle; `decided_by` stays `user`. */
  readonly operator: string
  /** When the service wrote the decision. */
  readonly decided_at: string
  /** Whether the verdict waits on evidence. */
  readonly needs_evidence: boolean
}

/** One advisor's opinion, with everything the other two columns need. */
export interface ReviewOpinion {
  readonly feedback_id: string
  /** May be empty until a person names one. */
  readonly issue_key: string
  /** The version the comment was written against. */
  readonly version_id: string
  /** The advisor's words. */
  readonly comment_text: string
  readonly author: string | null
  readonly anchor_status: AnchorStatus
  /** Why the anchor is unknown, when it is. */
  readonly anchor_reason: string | null
  /**
   * The canonical 1-based paragraph the opinion anchors to; null when unplaced.
   *
   * It is the reader's own coordinate — every ``w:p`` in the document,
   * table cells and blank paragraphs included — so a stored anchor keeps
   * naming the paragraph it was written against. The desk maps it to the
   * visible block it belongs to with `blockForAnchor` before drawing a
   * number or scrolling.
   */
  readonly anchor_paragraph: number | null
  /** Half-open span into the anchored text. */
  readonly anchor_start: number
  readonly anchor_end: number
  /** The baseline text the span is into; null when none. */
  readonly anchor_text: string | null
  readonly comment_locator: CommentLocator | null
  readonly location_state: LocationState
  /** Null when no suggestion exists yet. */
  readonly suggestion: ReviewSuggestion | null
  /** Null when the opinion has not been reviewed yet. */
  readonly decision: ReviewDecision | null
  readonly response_states: readonly ResponseState[]
}

/** `GET /review/opinions` — the left column's list. */
export interface ReviewOpinions {
  readonly project_id: string
  readonly version_id: string
  readonly opinions: readonly ReviewOpinion[]
}

/** One visible paragraph of the manuscript, in document order. */
export interface ReviewParagraph {
  /**
   * The canonical 1-based paragraph index — the anchor coordinate.
   *
   * It counts every ``w:p`` in the document, including table cells and
   * blank paragraphs, so an opinion's `anchor_paragraph` still names the
   * paragraph it was written against.
   */
  readonly index: number
  /** The visible continuous 1-based block number the desk draws. */
  readonly number: number
  readonly text: string
  /**
   * The Word heading level the file gave the paragraph, 1 to 9, or null for
   * body text.
   *
   * It is what the service read from the paragraph's own properties, so a
   * paragraph whose text reads like a heading but is not styled as one is
   * null and stays out of the outline.
   */
  readonly heading_level: number | null
  /** Whether the paragraph is a table or figure caption. */
  readonly caption: boolean
}

/** One table cell's text and the canonical paragraphs it holds. */
export interface ReviewTableCell {
  readonly text: string
  readonly paragraphs: readonly number[]
}

/** One table row, as the cells the file writes in it. */
export interface ReviewTableRow {
  readonly cells: readonly ReviewTableCell[]
}

/** One table in the manuscript, drawn as a table rather than as lines. */
export interface ReviewTable {
  /** The block's key: the canonical 1-based index of its first paragraph. */
  readonly index: number
  /** The visible continuous 1-based block number. */
  readonly number: number
  readonly rows: readonly ReviewTableRow[]
  /** Every canonical paragraph index inside the table. */
  readonly paragraphs: readonly number[]
}

/** A paragraph block in the manuscript's document order. */
export interface ReviewParagraphBlock {
  readonly block_kind: 'paragraph'
  readonly paragraph: ReviewParagraph
}

/** A table block in the manuscript's document order. */
export interface ReviewTableBlock {
  readonly block_kind: 'table'
  readonly table: ReviewTable
}

/** One visible block of the manuscript, discriminated on `block_kind`. */
export type ReviewBlock = ReviewParagraphBlock | ReviewTableBlock

/** `GET /review/manuscript` — the middle column's blocks. */
export interface ReviewManuscript {
  readonly project_id: string
  readonly version_id: string
  /** The version's content hash. */
  readonly sha256: string
  readonly blocks: readonly ReviewBlock[]
  /** The format the blocks were read from, when the service names it. */
  readonly source_kind?: string | null
  /** The explicit gap when the format cannot carry comments or could not be read. */
  readonly notice?: string | null
}

/** The key a block is measured and scrolled by: its canonical first index. */
export function blockKey(block: ReviewBlock): number {
  return block.block_kind === 'paragraph' ? block.paragraph.index : block.table.index
}

/** The visible continuous number the desk draws for a block. */
export function blockNumber(block: ReviewBlock): number {
  return block.block_kind === 'paragraph' ? block.paragraph.number : block.table.number
}

/** Every canonical paragraph index a block holds. */
export function blockParagraphs(block: ReviewBlock): readonly number[] {
  return block.block_kind === 'paragraph' ? [block.paragraph.index] : block.table.paragraphs
}

/**
 * The visible block an opinion's canonical anchor names.
 *
 * **The anchor is canonical; the block is what the desk draws.** A
 * paragraph block matches by equality, a table block by membership in its
 * `paragraphs`. An anchor on a blank paragraph — which the desk does not
 * draw — belongs to the next visible block, or the previous one when the
 * blank sits after the last block, so an old anchor is placed at the
 * nearest visible structure rather than silently dropped.
 */
export function blockForAnchor(
  blocks: readonly ReviewBlock[],
  anchor: number | null,
): ReviewBlock | null {
  if (anchor === null) {
    return null
  }
  for (const block of blocks) {
    if (blockParagraphs(block).includes(anchor)) {
      return block
    }
  }
  let previous: ReviewBlock | null = null
  for (const block of blocks) {
    const first = blockParagraphs(block)[0] ?? blockKey(block)
    if (first > anchor) {
      return block
    }
    previous = block
  }
  return previous
}

/** The visible number an opinion's canonical anchor is drawn with. */
export function visibleNumberForAnchor(
  blocks: readonly ReviewBlock[],
  anchor: number | null,
): number | null {
  const block = blockForAnchor(blocks, anchor)
  return block === null ? null : blockNumber(block)
}

/** The block and text an opinion's anchor sits in, for marking its range. */
export function anchorTarget(
  blocks: readonly ReviewBlock[],
  opinion: ReviewOpinion,
): { readonly block: ReviewBlock; readonly text: string } | null {
  const block = blockForAnchor(blocks, opinion.anchor_paragraph)
  if (block === null) {
    return null
  }
  if (block.block_kind === 'paragraph') {
    return { block, text: block.paragraph.text }
  }
  const anchor = opinion.anchor_paragraph
  if (anchor !== null) {
    for (const row of block.table.rows) {
      for (const cell of row.cells) {
        if (cell.paragraphs.includes(anchor)) {
          return { block, text: cell.text }
        }
      }
    }
  }
  return { block, text: '' }
}

/** One heading the outline holds: the paragraph it names and the level it sits at. */
export interface OutlineEntry {
  /** The 1-based paragraph the heading is, so a click is a lookup and not a search. */
  readonly index: number
  /** The level the file gave it, 1 to 9. */
  readonly level: number
  readonly text: string
}

/**
 * The manuscript's headings, in document order, at the levels the file gave them.
 *
 * **A paragraph with no level is not an entry, and neither is one with no
 * text.** The first is body text, which an outline has nothing to say about;
 * the second is a heading that names nothing, and an entry a reader cannot
 * tell from any other is not navigation. So a manuscript whose paragraphs
 * carry no level at all yields an empty list — which is what lets the desk
 * draw no outline at all rather than an empty one.
 *
 * The level is the file's own and is not repaired here: a document that
 * goes from level 1 to level 3 is drawn as it is, because the outline is a
 * reading of the manuscript and not an editor of it.
 */
export function outlineEntries(blocks: readonly ReviewBlock[]): readonly OutlineEntry[] {
  const entries: OutlineEntry[] = []
  for (const block of blocks) {
    if (block.block_kind !== 'paragraph') {
      continue
    }
    const paragraph = block.paragraph
    if (paragraph.heading_level === null || paragraph.text.trim() === '') {
      continue
    }
    entries.push({ index: paragraph.index, level: paragraph.heading_level, text: paragraph.text })
  }
  return entries
}

/** The four verdicts, in the order the desk offers them. */
export const REVIEW_VERDICTS: readonly ReviewVerdict[] = [
  'accepted',
  'partly_accepted',
  'rejected',
  'pending',
]

/**
 * The opinion anchored to a paragraph, if one is.
 *
 * **The join is the equality the contract promises.** `anchor_paragraph` and
 * the manuscript's `index` are both 1-based over the same document order, so
 * scroll-sync is an equality test and not a lookup by proximity. Two
 * opinions anchored to one paragraph would both match; the first in the list
 * wins, because the list is ordered and the desk draws one opinion at a time.
 */
export function opinionAnchoredAt(
  opinions: readonly ReviewOpinion[],
  paragraphIndex: number,
): ReviewOpinion | null {
  for (const opinion of opinions) {
    if (opinion.anchor_paragraph === paragraphIndex) {
      return opinion
    }
  }
  return null
}

/**
 * The paragraph under the reader's eye, from the paragraphs' own boxes.
 *
 * The boxes are the blocks' bounding boxes relative to the manuscript pane —
 * the pane's own top edge is zero — in document order. The paragraph under
 * the eye is the first one whose bottom edge is still below the reading
 * line: the top edge by default, or the pane's vertical centre when the desk
 * passes it. A paragraph that only peeks over the top edge is therefore not
 * the eye when the reader has scrolled past it.
 *
 * When none is, the answer is `null`: the pane shows no paragraph at or
 * below the reading line, and the caller decides what that means.
 */
export function paragraphInView(
  boxes: ReadonlyArray<{ readonly index: number; readonly top: number; readonly bottom: number }>,
  readingLine = 0,
): number | null {
  for (const box of boxes) {
    if (box.bottom > readingLine) {
      return box.index
    }
  }
  return null
}

/** How `opinionParagraphInView` finds the opinion a block carries. */
export type OpinionLookup = ReadonlyMap<number, ReviewOpinion> | readonly ReviewOpinion[]

function carriesOpinion(opinions: OpinionLookup, index: number): boolean {
  if (!Array.isArray(opinions)) {
    return (opinions as ReadonlyMap<number, ReviewOpinion>).has(index)
  }
  return opinionAnchoredAt(opinions, index) !== null
}

/**
 * The nearest visible paragraph to the reader's eye that carries an opinion.
 *
 * The eye is `paragraphInView`'s, at the reading line the desk passes (the
 * pane's vertical centre). When the eye's paragraph carries no opinion the
 * walk goes forward through the visible boxes first — the ones below the
 * eye and still inside the pane — and then backward through the visible
 * boxes above it. A paragraph below the pane's fold is not the reader's
 * eye, and an opinion anchored there is not selected merely because it is
 * the next one in document order.
 *
 * `null` is the answer when the pane shows no paragraph at or below the
 * reading line, or when no visible paragraph carries an opinion. The caller
 * decides whether that clears the current opinion or leaves it alone.
 *
 * The walk stops at the first paragraph that carries an opinion, whether or
 * not the caller will show it: an opinion the list holds but a filter hides
 * is still an opinion a paragraph carries, and reaching past it is the
 * caller's decision, not this function's.
 */
export function opinionParagraphInView(
  boxes: ReadonlyArray<{ readonly index: number; readonly top: number; readonly bottom: number }>,
  opinions: OpinionLookup,
  readingLine = 0,
  paneHeight = Number.POSITIVE_INFINITY,
): number | null {
  const seen = paragraphInView(boxes, readingLine)
  if (seen === null) {
    return null
  }
  const start = boxes.findIndex((box) => box.index === seen)
  if (start < 0) {
    return null
  }
  for (let at = start; at < boxes.length; at += 1) {
    const box = boxes[at]
    if (box === undefined || box.top >= paneHeight) {
      break
    }
    if (carriesOpinion(opinions, box.index)) {
      return box.index
    }
  }
  for (let at = start - 1; at >= 0; at -= 1) {
    const box = boxes[at]
    if (box === undefined || box.bottom <= 0) {
      break
    }
    if (carriesOpinion(opinions, box.index)) {
      return box.index
    }
  }
  return null
}

/** A short summary of an opinion, for the left column's navigation. */
export function opinionSummary(opinion: ReviewOpinion, limit = 96): string {
  const text = opinion.comment_text.trim()
  if (text.length <= limit) {
    return text
  }
  return `${text.slice(0, limit - 1).trimEnd()}…`
}


/** One scientific assertion's verdict. */
export type ScientificVerdict = 'flagged' | 'clear' | 'unknown'

/** One scientific assertion's finding, anchored to a manuscript paragraph. */
export interface ScientificFinding {
  readonly finding_id: string
  readonly rule_id: string
  readonly question: string
  readonly pass_criterion: string
  readonly category: string
  readonly verdict: ScientificVerdict
  readonly severity: 'high' | 'medium' | 'low'
  readonly paragraph_index: number | null
  readonly paragraph_number: number | null
  readonly anchor_excerpt: string
  readonly extraction_confidence: number
  readonly detail: string
  readonly evidence?: readonly string[]
}

/** `GET /review/assertions` — the deterministic scientific guardrails. */
export interface ScientificAssertionReport {
  readonly project_id: string
  readonly version_id: string
  readonly sha256: string
  readonly findings: readonly ScientificFinding[]
  readonly checked_rules: readonly string[]
  readonly flagged_count: number
  readonly unknown_count: number
  readonly clear_count: number
}

/** The empty report held before a read lands and when the route is unavailable. */
export const EMPTY_ASSERTIONS: ScientificAssertionReport = {
  project_id: '',
  version_id: '',
  sha256: '',
  findings: [],
  checked_rules: [],
  flagged_count: 0,
  unknown_count: 0,
  clear_count: 0,
}
