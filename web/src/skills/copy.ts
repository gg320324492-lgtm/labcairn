/**
 * The Skills surfaces' way into the interface's one word table.
 *
 * **Why the words are not in this folder.** The tree keeps every sentence a
 * reader is shown in `app/strings.ts`, where the Chinese-primary rule and the
 * Han accounting can see all of them at once. What lives here is the way the
 * Skills surfaces address that table: the table itself, the closed
 * vocabularies' label maps, and the fallback that draws a label the table has
 * not met yet as the service sent it.
 *
 * **What is translated and what is not.** The design draws a Skill by a role
 * pseudonym it is given and by counts over closed vocabularies. The
 * vocabularies are the service's English words; the bar labels are the one
 * place the interface translates them, because a reader checking a count
 * against a manuscript reads a label. **The prompt lines are not here**: they
 * are what the model receives, so they are drawn verbatim in the service's
 * own English.
 *
 * **A label the map lacks is drawn as the service sent it, never hidden.**
 * A vocabulary the interface grew but did not translate is still a word a
 * reader can check against the service's answer.
 */

import { TEXT } from '../app/strings'

/** Every sentence the Skills surfaces say, by the design's key. */
export const SKILL_TEXT = TEXT.skills

/** The service's edit-kind vocabulary, in the interface's words. */
export const SKILL_EDIT_KIND_LABELS: Readonly<Record<string, string>> = {
  insert: SKILL_TEXT['editKind.insert'],
  delete: SKILL_TEXT['editKind.delete'],
  move: SKILL_TEXT['editKind.move'],
}

/** The closed vocabulary of what a mentor's consent covers, in the interface's words. */
export const SCOPE_LABELS: Readonly<Record<string, string>> = {
  style_distillation: SKILL_TEXT['consent.scope.styleDistillation'],
}

/** The service's phrasing-move vocabulary, in the interface's words. */
export const SKILL_PHRASING_MOVE_LABELS: Readonly<Record<string, string>> = {
  add: SKILL_TEXT['phrasingMove.add'],
  cut: SKILL_TEXT['phrasingMove.cut'],
  compress: SKILL_TEXT['phrasingMove.compress'],
  expand: SKILL_TEXT['phrasingMove.expand'],
  reword: SKILL_TEXT['phrasingMove.reword'],
  reorder: SKILL_TEXT['phrasingMove.reorder'],
}

/** The service's decision-pattern vocabulary, in the interface's words. */
export const SKILL_DECISION_PATTERN_LABELS: Readonly<Record<string, string>> = {
  verdict_accepted: SKILL_TEXT['decisionPattern.verdict_accepted'],
  verdict_partly_accepted: SKILL_TEXT['decisionPattern.verdict_partly_accepted'],
  verdict_rejected: SKILL_TEXT['decisionPattern.verdict_rejected'],
  verdict_pending: SKILL_TEXT['decisionPattern.verdict_pending'],
  response_addressed: SKILL_TEXT['decisionPattern.response_addressed'],
  response_partially_addressed: SKILL_TEXT['decisionPattern.response_partially_addressed'],
  response_not_addressed: SKILL_TEXT['decisionPattern.response_not_addressed'],
  response_pending: SKILL_TEXT['decisionPattern.response_pending'],
  undecided: SKILL_TEXT['decisionPattern.undecided'],
}

/** The four kinds of chain row a count traces to, by the count's name. */
export const SKILL_PROVENANCE_LABELS: Readonly<Record<string, (count: number) => string>> = {
  revision_event: SKILL_TEXT['detail.provenance.changes'],
  feedback_event: SKILL_TEXT['detail.provenance.comments'],
  decision: SKILL_TEXT['detail.provenance.decisions'],
  edit_action: SKILL_TEXT['detail.provenance.edits'],
}

/** One label of a closed vocabulary: the interface's word, or the service's. */
export function skillLabel(table: Readonly<Record<string, string>>, label: string): string {
  return table[label] ?? label
}

/**
 * The role words a pseudonym starts with.
 *
 * **These are the service's own vocabulary, not the interface's.** The
 * sentence around them is in the strings table; the words themselves are
 * identifiers the service checks, so they are drawn as the service spells
 * them and are not translated.
 */
export const SKILL_ROLE_WORDS: readonly string[] = [
  'advisor',
  'reviewer',
  'mentor',
  'editor',
  'chair',
  'coauthor',
  'lab',
  'panel',
  'journal',
]

/** The example a pseudonym field shows before anything is typed. */
export const SKILL_NAME_EXAMPLE = 'advisor-2'

/**
 * A project's name as the composer's chip and the popover's foot draw it.
 *
 * **A long title is drawn by its head and its tail**, which is how the
 * approved prototype names the round's project: the head says which paper it
 * is and the tail says what kind of thing it is, and a chip that carried the
 * whole title would push the style chip out of the row. A title written in
 * words keeps its first words instead, because cutting a word in half says
 * nothing. The foot quotes the same short name, so the two agree.
 */
export function shortProjectName(title: string): string {
  if (title.length <= 8) return title
  if (!/\s/.test(title)) return `${title.slice(0, 5)}…${title.slice(-2)}`
  let kept = ''
  for (const word of title.split(/\s+/)) {
    const next = kept === '' ? word : `${kept} ${word}`
    if (kept !== '' && next.length > 18) break
    kept = next
  }
  return `${kept}…`
}
