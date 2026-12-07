/**
 * The one spelling of the excerpt a suggestion's request is consent to send.
 *
 * **The same two texts the loop sends, scrubbed by the service's own rules.**
 * The backend's derivation builds the same template — the comment and its
 * anchored passage (`src/labcairn/application/model_suggestions.py:193`,
 * `desensitised_prompt`) and then runs it through `Redactor().scrub`
 * (`src/labcairn/providers/redaction.py`), so an opinion whose text carries a
 * credential-shaped run (`sk-…`, `Bearer …`, `token: …`, `x-api-key …`)
 * reaches the model and the approval's digest scrubbed, never raw. The two
 * sides must agree on those bytes: the approval's digest is computed over
 * the ask's arguments and recomputed at the spend, and a byte that differs
 * is a spend the ledger refuses with `args_changed`.
 *
 * **The scrub is not a second implementation.** The rules this module
 * applies are the service's own, read out of
 * `../fixtures/suggestion-scrub-shared.json` — the pattern texts of
 * `labcairn.providers.redaction`'s four shape rules, the placeholder they
 * replace with, and golden vectors the live `Redactor().scrub` produced. The
 * witnesses hold the chain together: `tests/test_model_suggestions.py`
 * asserts the shared document names the service's rules byte for byte and
 * that its vectors are the live scrub's output, and the test next to this
 * file asserts the JavaScript port maps every vector to the same expected
 * bytes. A shape rule that moves on the service side goes red on the
 * Python side; a port that stops matching the document goes red here — and
 * neither suite could have caught a split the other side could not see,
 * which is the defect `docs/acceptance/`
 * `the-desk-ask-and-the-loop-spend-2026-12-03.md` recorded and closed.
 */

import type { ReviewOpinion } from './reviewContract'
import scrubShared from './suggestion-scrub-shared.json'

/** What a removed credential-shaped run is replaced with, the service's own word. */
const PLACEHOLDER = scrubShared.placeholder

/**
 * One of the service's shape rules, translated into a JavaScript regular
 * expression.
 *
 * The shared document stores the rules as the service's Python pattern
 * texts, so this is a translation, not a copy. Python's inline `(?i)` flag
 * is the only flag the service's rules use, and it maps onto the JavaScript
 * `i` flag; a pattern that carried any other inline flag would be a
 * translation this module has not verified, and the refusal here is the
 * witness the module must carry: a scrub that silently misports a rule
 * would agree with the service on the vectors it was tested on and disagree
 * everywhere else.
 */
function toJavaScriptRule(pattern: string): RegExp {
  const match = pattern.match(/^\(\?([a-z]+)\)/)
  const flagChars = match === null ? undefined : (match[1] ?? '')
  if (flagChars !== undefined && flagChars !== 'i') {
    throw new Error('unsupported inline regex flag in the shared scrub rules: ' + flagChars)
  }
  const body = match === null ? pattern : pattern.slice(match[0]?.length ?? 0)
  return new RegExp(body, match === null ? 'g' : 'gi')
}

/** The service's shape rules, compiled once for every text the desk scrubs. */
const SCRUB_RULES: readonly RegExp[] = scrubShared.rules.map((rule) =>
  toJavaScriptRule(rule.pattern),
)

/**
 * The page's scrub, over one text, under the service's own shape rules.
 *
 * The rules are applied in the service's order, each replacement standing in
 * for its match, which is the order `Redactor.scrub` uses — and the order
 * matters: a shape that hides another's run is removed whole, the way the
 * service removes it.
 */
export function scrubSuggestionText(text: string): string {
  let result = text
  for (const rule of SCRUB_RULES) {
    result = result.replace(rule, PLACEHOLDER)
  }
  return result
}

/**
 * The one spelling of the excerpt, scrubbed: the template, then the service's
 * shape rules, so the bytes the ask is consented over are the bytes the loop
 * spends its approval on.
 */
export function suggestionExcerpt(opinion: ReviewOpinion): string {
  const raw =
    'You are suggesting one replacement for a manuscript passage.\n' +
    'Reviewer comment:\n' +
    `${opinion.comment_text}\n` +
    'Anchored passage:\n' +
    `${opinion.anchor_text}\n` +
    'Reply with exactly these two labelled lines and nothing else:\n' +
    'GROUNDS: <one line saying why the replacement answers the comment>\n' +
    'REPLACEMENT: <the replacement text for the passage>'
  return scrubSuggestionText(raw)
}
