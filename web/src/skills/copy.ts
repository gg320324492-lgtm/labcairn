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

/**
 * The provenance chips: each kind of chain row, named by the count it feeds.
 *
 * The four counts are the sheet's own (changes, comments, decisions, applied
 * edits); a chain row's kind says which of them it was counted into. A kind
 * this map does not know is drawn as `<kind> <count>` rather than dropped.
 */
export const SKILL_PROVENANCE_LABELS: Readonly<Record<string, (count: number) => string>> = {
  feedback_event: SKILL_TEXT['detail.provenance.comments'],
  revision_event: SKILL_TEXT['detail.provenance.changes'],
  decision: SKILL_TEXT['detail.provenance.decisions'],
  edit_action: SKILL_TEXT['detail.provenance.edits'],
}

/** The table a label is looked up in, or the label itself when it is unknown. */
export function skillLabel(table: Readonly<Record<string, string>>, label: string): string {
  return table[label] ?? label
}
