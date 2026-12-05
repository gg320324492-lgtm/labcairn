/**
 * What the review desk decides, as pure functions over the round's answer.
 *
 * **Why these are here and not inside the component.** Each of them answers
 * a question the desk asks on every render — which verdict stands for an
 * opinion, which rows the filter shows, where the hand goes after a
 * decision, who wrote a suggestion, what a rewrite changes, where an
 * opinion is anchored — and each is a rule a reader can check by reading
 * one small function. The component draws the answers; it does not decide
 * them.
 */

import type { ReviewOpinion, ReviewVerdict } from './reviewContract'

/** What a verdict click left behind, in the desk's own record. */
export interface DeskAction {
  /** The opinion the click was on. */
  readonly feedbackId: string
  /** The verdict the person chose. */
  readonly verdict: ReviewVerdict
  /** Whether the verdict is flagged as waiting on evidence. */
  readonly needsEvidence: boolean
}

/** A verdict as it stands: which of the four, and whether it waits on evidence. */
export interface StandingVerdict {
  readonly verdict: ReviewVerdict
  readonly needsEvidence: boolean
}

/**
 * The verdict that stands for an opinion.
 *
 * **The service's row first, and this page's record only where the service
 * holds none.** The record exists because the round's routes do not answer
 * on every machine; a page that let its own record outrank the service's
 * would show a verdict the service had since replaced.
 *
 * **A `pending` verdict that does not wait on evidence is no verdict.** It
 * is what the service is left holding when a decision is taken back, and it
 * says the opinion is still waiting — so it is read as nothing standing,
 * which is what the opinion was before any decision.
 */
export function standingVerdict(
  opinion: ReviewOpinion,
  actions: readonly DeskAction[],
): StandingVerdict | null {
  const decision = opinion.decision
  if (decision !== null && !(decision.verdict === 'pending' && !decision.needs_evidence)) {
    return { verdict: decision.verdict, needsEvidence: decision.needs_evidence }
  }
  const held = actions.find((entry) => entry.feedbackId === opinion.feedback_id)
  if (held !== undefined && !(held.verdict === 'pending' && !held.needsEvidence)) {
    return { verdict: held.verdict, needsEvidence: held.needsEvidence }
  }
  return null
}

/** Whether an opinion is still waiting for a decision. */
export function isOpen(opinion: ReviewOpinion, actions: readonly DeskAction[]): boolean {
  return standingVerdict(opinion, actions) === null
}

/** Which rows the list shows. */
export type OpinionFilter = 'all' | 'open'

/** The rows the filter shows, in the round's own order. */
export function visibleOpinions(
  opinions: readonly ReviewOpinion[],
  actions: readonly DeskAction[],
  filter: OpinionFilter,
): ReviewOpinion[] {
  return filter === 'all' ? [...opinions] : opinions.filter((opinion) => isOpen(opinion, actions))
}

/**
 * The next undecided opinion after the one named.
 *
 * The walk goes forward through the round's order and round again, so the
 * last opinion hands the position back to the first one still waiting. When
 * nothing is waiting, the answer is nothing and the desk stays where it is.
 */
export function nextOpenOpinion(
  opinions: readonly ReviewOpinion[],
  actions: readonly DeskAction[],
  afterId: string,
): ReviewOpinion | null {
  const start = opinions.findIndex((opinion) => opinion.feedback_id === afterId)
  const from = start < 0 ? 0 : start + 1
  for (let step = 0; step < opinions.length; step += 1) {
    const opinion = opinions[(from + step) % opinions.length]
    if (opinion !== undefined && isOpen(opinion, actions)) {
      return opinion
    }
  }
  return null
}

/** Who wrote a suggestion. */
export type SuggestionSource = 'external' | 'placeholder' | 'unknown'

/**
 * Where a suggestion came from, read from the wire's own author.
 *
 * The author is `model:<id>` for the authorised model and
 * `substitute-model` for the service's local stand-in. **A stand-in's text
 * must never be readable as the model's answer**, so the two are told apart
 * by the author the service wrote rather than by what the text looks like
 * (ui-spec §7.10). An author that is neither is shown as it is.
 */
export function suggestionSource(author: string): SuggestionSource {
  if (author === 'substitute-model') {
    return 'placeholder'
  }
  return author.startsWith('model:') ? 'external' : 'unknown'
}

/** One run of a rewrite's difference. */
export interface DiffRun {
  /** Whether the run is in both texts, only in the old one, or only in the new one. */
  readonly kind: 'same' | 'removed' | 'added'
  /** The run's text. */
  readonly text: string
}

/**
 * A text as the tokens the difference is drawn over.
 *
 * A word of Latin letters or digits is one token, a run of spaces is one
 * token, and every other character — a Chinese character, a punctuation
 * mark — is a token of its own, so a Chinese sentence is compared character
 * by character rather than as one enormous word.
 */
function tokenize(text: string): string[] {
  return text.match(/\s+|[A-Za-z0-9_]+|[^\sA-Za-z0-9_]/gu) ?? []
}

/** Whether a token carries meaning, or is the spacing and punctuation around it. */
function significant(token: string): boolean {
  return !/^\s+$/u.test(token) && !/^[\p{P}\p{S}]$/u.test(token)
}

/** The indices of a token list's significant tokens. */
function significantIndices(tokens: readonly string[]): number[] {
  const indices: number[] = []
  tokens.forEach((token, index) => {
    if (significant(token)) {
      indices.push(index)
    }
  })
  return indices
}

/**
 * What a rewrite removes and what it adds.
 *
 * The words the two texts share are kept as they are; what is left of the
 * old text between two of them is removed and what is left of the new text
 * is added. The marks are drawn by the component: removed text is struck
 * through and added text is underlined, so the difference is carried by the
 * mark's shape and not by its colour.
 *
 * **Only words are aligned.** Spacing and punctuation sit between the words
 * and are the same in both texts in a hundred places, so aligning on them
 * would let a comma decide which words match and split one added clause
 * around a comma it happened to share with the old text. So the longest
 * common subsequence is taken over the significant tokens alone, and the
 * spacing and punctuation between two kept words is kept with them where
 * both texts spell it the same way.
 */
export function rewriteDiff(oldText: string, newText: string): DiffRun[] {
  const oldTokens = tokenize(oldText)
  const newTokens = tokenize(newText)
  const oldWords = significantIndices(oldTokens)
  const newWords = significantIndices(newTokens)
  const rows = oldWords.length
  const columns = newWords.length

  // lengths[i][j] is the longest common subsequence of oldWords[i:] and
  // newWords[j:]; the answer for the whole pair is lengths[0][0].
  const lengths: Uint16Array[] = []
  for (let i = 0; i <= rows; i += 1) {
    lengths.push(new Uint16Array(columns + 1))
  }
  for (let i = rows - 1; i >= 0; i -= 1) {
    const row = lengths[i]
    const below = lengths[i + 1]
    if (row === undefined || below === undefined) {
      continue
    }
    for (let j = columns - 1; j >= 0; j -= 1) {
      const same = oldTokens[oldWords[i] ?? 0] === newTokens[newWords[j] ?? 0]
      row[j] = same ? (below[j + 1] ?? 0) + 1 : Math.max(below[j] ?? 0, row[j + 1] ?? 0)
    }
  }

  const runs: DiffRun[] = []
  const push = (kind: DiffRun['kind'], text: string): void => {
    if (text === '') {
      return
    }
    const last = runs[runs.length - 1]
    if (last !== undefined && last.kind === kind) {
      runs[runs.length - 1] = { kind, text: last.text + text }
      return
    }
    runs.push({ kind, text })
  }

  /**
   * The tokens between two kept words: the old text's, then the new text's,
   * with the spacing and punctuation both spell the same at either end kept
   * as it is.
   */
  const between = (oldFrom: number, oldTo: number, newFrom: number, newTo: number): void => {
    const oldPart = oldTokens.slice(oldFrom, oldTo)
    const newPart = newTokens.slice(newFrom, newTo)
    let prefix = 0
    while (
      prefix < oldPart.length &&
      prefix < newPart.length &&
      oldPart[prefix] === newPart[prefix]
    ) {
      prefix += 1
    }
    let suffix = 0
    while (
      suffix < oldPart.length - prefix &&
      suffix < newPart.length - prefix &&
      oldPart[oldPart.length - 1 - suffix] === newPart[newPart.length - 1 - suffix]
    ) {
      suffix += 1
    }
    push('same', oldPart.slice(0, prefix).join(''))
    push('removed', oldPart.slice(prefix, oldPart.length - suffix).join(''))
    push('added', newPart.slice(prefix, newPart.length - suffix).join(''))
    push('same', oldPart.slice(oldPart.length - suffix).join(''))
  }

  let oldAt = 0
  let newAt = 0
  let i = 0
  let j = 0
  while (i < rows && j < columns) {
    if (oldTokens[oldWords[i] ?? 0] === newTokens[newWords[j] ?? 0]) {
      const oldIndex = oldWords[i] ?? 0
      const newIndex = newWords[j] ?? 0
      between(oldAt, oldIndex, newAt, newIndex)
      push('same', oldTokens[oldIndex] ?? '')
      oldAt = oldIndex + 1
      newAt = newIndex + 1
      i += 1
      j += 1
    } else if ((lengths[i + 1]?.[j] ?? 0) >= (lengths[i]?.[j + 1] ?? 0)) {
      i += 1
    } else {
      j += 1
    }
  }
  between(oldAt, oldTokens.length, newAt, newTokens.length)
  return absorbIslands(runs)
}

/**
 * Take a small kept fragment out from between two changes.
 *
 * A word both texts share can fall between a removal and an addition —
 * "across **the** entire sequence" against "for **the** counted intervals" —
 * and keeping it there splits one change into two and leaves the fragment
 * standing between them, where a reader sees a word that is in both texts
 * marked as neither. A fragment of at most one word is therefore carried
 * into both sides of the change: the removed side reads "across the entire
 * sequence" and the added side reads "for the counted intervals", each as
 * one piece.
 *
 * A fragment with more than one word is left where it is: "with a mean
 * temperature" is a phrase both texts keep, and marking it changed would be
 * a difference that is not there.
 */
function absorbIslands(runs: readonly DiffRun[]): DiffRun[] {
  const out: DiffRun[] = []
  const push = (kind: DiffRun['kind'], text: string): void => {
    const last = out[out.length - 1]
    if (last !== undefined && last.kind === kind) {
      out[out.length - 1] = { kind, text: last.text + text }
      return
    }
    out.push({ kind, text })
  }
  let index = 0
  while (index < runs.length) {
    const run = runs[index]
    const after = runs[index + 1]
    const before = out[out.length - 1]
    const betweenChanges =
      before !== undefined &&
      after !== undefined &&
      ((before.kind === 'removed' && after.kind === 'added') ||
        (before.kind === 'added' && after.kind === 'removed'))
    if (
      run !== undefined &&
      after !== undefined &&
      run.kind === 'same' &&
      betweenChanges &&
      significantIndices(tokenize(run.text)).length <= 1
    ) {
      if (before.kind === 'removed') {
        // removed | same | added — the removal before the fragment takes it,
        // and the addition after it takes it too.
        out[out.length - 1] = { kind: 'removed', text: before.text + run.text }
        push('added', run.text + after.text)
      } else {
        // added | same | removed — the removal the fragment joins is the one
        // that came before the addition, where there is one, so the removed
        // text stays in reading order.
        const removedText = run.text + after.text
        const addedText = before.text + run.text
        const lastRemoved = out.map((entry) => entry.kind).lastIndexOf('removed')
        if (lastRemoved >= 0) {
          out[lastRemoved] = {
            kind: 'removed',
            text: (out[lastRemoved]?.text ?? '') + removedText,
          }
          out[out.length - 1] = { kind: 'added', text: addedText }
        } else {
          out[out.length - 1] = { kind: 'removed', text: removedText }
          push('added', addedText)
        }
      }
      index += 2
      continue
    }
    if (run !== undefined) {
      push(run.kind, run.text)
    }
    index += 1
  }
  return out
}

/** Where in a paragraph an opinion's anchored text stands. */
export interface AnchorRange {
  readonly start: number
  readonly end: number
}

/**
 * The range of a paragraph an opinion is anchored to.
 *
 * The offsets are the service's own, and they are used when they do name
 * the anchored text in the paragraph the service returned. When they do
 * not, the anchored text is looked for in the paragraph; when it is not
 * there either, nothing is marked rather than a guess.
 */
export function anchorRange(opinion: ReviewOpinion, paragraphText: string): AnchorRange | null {
  const anchored = opinion.anchor_text
  if (anchored === null || anchored === '') {
    return null
  }
  const { anchor_start: start, anchor_end: end } = opinion
  if (start !== null && end !== null && paragraphText.slice(start, end) === anchored) {
    return { start, end }
  }
  const found = paragraphText.indexOf(anchored)
  return found < 0 ? null : { start: found, end: found + anchored.length }
}
