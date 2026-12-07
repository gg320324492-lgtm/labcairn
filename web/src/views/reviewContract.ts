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
  /** The 1-based paragraph the opinion anchors to; null when unplaced. */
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

/** One paragraph of the manuscript, 1-based, in document order. */
export interface ReviewParagraph {
  readonly index: number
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
}

/** `GET /review/manuscript` — the middle column's text. */
export interface ReviewManuscript {
  readonly project_id: string
  readonly version_id: string
  /** The version's content hash. */
  readonly sha256: string
  readonly paragraphs: readonly ReviewParagraph[]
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
export function outlineEntries(paragraphs: readonly ReviewParagraph[]): readonly OutlineEntry[] {
  const entries: OutlineEntry[] = []
  for (const paragraph of paragraphs) {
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
 * The boxes are the paragraphs' bounding boxes relative to the manuscript
 * pane — the pane's own top edge is zero — in document order. The paragraph
 * under the eye is the first one whose bottom edge is still below the top of
 * the pane: the first one on screen at the top. When none is, the caller
 * keeps the opinion it already shows, because an empty pane is not an
 * answer.
 */
export function paragraphInView(
  boxes: ReadonlyArray<{ readonly index: number; readonly top: number; readonly bottom: number }>,
): number | null {
  for (const box of boxes) {
    if (box.bottom > 0) {
      return box.index
    }
  }
  return null
}

/**
 * The first paragraph at or after the one under the reader's eye that
 * carries an opinion.
 *
 * The paragraph under the eye is `paragraphInView`'s, unchanged: the first
 * one whose bottom edge is still below the top of the pane. When that
 * paragraph carries no opinion the walk goes forward through the boxes that
 * follow it — the ones below the pane's fold included, because the reader is
 * scrolling towards them — and answers the first paragraph an opinion is
 * anchored to. `null` is the answer only when no paragraph from the eye to
 * the end of the manuscript carries one, and when the pane shows no
 * paragraph at all: an empty pane is not an answer, and the caller keeps the
 * opinion it already shows.
 *
 * The walk stops at the first paragraph that carries an opinion, whether or
 * not the caller will show it: an opinion the list holds but a filter hides
 * is still an opinion a paragraph carries, and reaching past it is the
 * caller's decision, not this function's.
 */
export function opinionParagraphInView(
  boxes: ReadonlyArray<{ readonly index: number; readonly top: number; readonly bottom: number }>,
  opinions: readonly ReviewOpinion[],
): number | null {
  const seen = paragraphInView(boxes)
  if (seen === null) {
    return null
  }
  const start = boxes.findIndex((box) => box.index === seen)
  for (let at = start; at < boxes.length; at += 1) {
    const index = boxes[at]?.index
    if (index !== undefined && opinionAnchoredAt(opinions, index) !== null) {
      return index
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
