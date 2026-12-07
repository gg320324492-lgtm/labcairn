// @vitest-environment node
import { describe, expect, it } from 'vitest'

import type { ReviewOpinion } from './reviewContract'
import scrubShared from './suggestion-scrub-shared.json'
import { scrubSuggestionText, suggestionExcerpt } from './suggestionExcerpt'

/**
 * The page's scrub, pinned to the service's redactor through the shared
 * document.
 *
 * `tests/test_model_suggestions.py` holds the other half of the chain: it
 * asserts that `suggestion-scrub-shared.json` names the service's own shape
 * rules byte for byte and that every `vectors.expected` is the live
 * `Redactor().scrub` output. This file asserts that the JavaScript port
 * maps every vector to the same expected bytes — so a port that stops
 * matching the service goes red here, and a service rule that moves goes
 * red on the Python side. The defect this chain closes is measured in
 * `docs/acceptance/the-desk-ask-and-the-loop-spend-2026-12-03.md`: before
 * the page scrubbed at all, a credential-shaped opinion made the ask and
 * the spend disagree, and the ledger refused the spend with `args_changed`.
 */

/** A credential-shaped value, assembled at run time the way the Python
 * witness does, so the committed tree carries no credential shape. */
function shapedValue(): string {
  return 'abc' + 'defgh' + '1234'
}

const OPINION: ReviewOpinion = {
  feedback_id: 'fb-scrub',
  issue_key: '',
  version_id: 'version',
  comment_text: '',
  author: null,
  anchor_status: 'resolved',
  anchor_reason: null,
  anchor_paragraph: 1,
  anchor_start: 0,
  anchor_end: 0,
  anchor_text: null,
  comment_locator: null,
  location_state: 'located',
  suggestion: null,
  decision: null,
  response_states: [],
}

describe('the desk excerpt scrub', () => {
  it('maps every shared vector to the service scrubbed it', () => {
    for (const vector of scrubShared.vectors) {
      expect(scrubSuggestionText(vector.input)).toBe(vector.expected)
    }
  })

  it('leaves plain prose byte for byte, and scrubbed it through the excerpt', () => {
    const plain = 'The catalogue is large and the method is described in section two.'
    expect(scrubSuggestionText(plain)).toBe(plain)
    expect(suggestionExcerpt({ ...OPINION, comment_text: plain, anchor_text: plain })).toBe(
      'You are suggesting one replacement for a manuscript passage.\n' +
        'Reviewer comment:\n' +
        `${plain}\n` +
        'Anchored passage:\n' +
        `${plain}\n` +
        'Reply with exactly these two labelled lines and nothing else:\n' +
        'GROUNDS: <one line saying why the replacement answers the comment>\n' +
        'REPLACEMENT: <the replacement text for the passage>',
    )
  })

  it('scrubs a credential-shaped opinion through the excerpt', () => {
    // The run is credential-shaped; the excerpt the ask is consented over
    // must carry the placeholder, not the value — the bytes the loop will
    // send are the bytes the person consented to send.
    const comment = `Rotate token: ${shapedValue()} before the revision is submitted.`
    const passage = 'The catalogue is large and the method is described in section two.'
    const excerpt = suggestionExcerpt({
      ...OPINION,
      comment_text: comment,
      anchor_text: passage,
    })
    expect(excerpt).toContain('<redacted>')
    expect(excerpt).not.toContain(shapedValue())
    // The template itself is intact around the scrubbed comment.
    expect(excerpt.startsWith('You are suggesting one replacement')).toBe(true)
    expect(excerpt).toContain(`Anchored passage:\n${passage}\n`)
  })
})
