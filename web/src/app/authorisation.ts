/**
 * The service's authorisation answer, narrowed for the review desk.
 *
 * **A field the service withheld is a field the desk must not guess.** The
 * desk posts one approval per opinion, and each approval's digest covers the
 * provider, the model and the material's declared key. So the desk needs all
 * four fields — provider, model, the material's root and its key — and a
 * partially filled answer stays `null`: the real mode is drawn as unaskable
 * rather than sending an ask that names nothing.
 *
 * The answer is the service's own (`GET /review/authorisation`); this module
 * is only the narrowing, so the rule lives in one place and can be tested
 * without drawing the desk.
 */

import type { ReviewAuthorisation } from '../api/generated'

/** What the desk's real mode needs, in the desk's own spelling. */
export interface SuggestionAuthorisation {
  /** The provider the workspace's record authorises. */
  readonly provider: string
  /** The model the record authorises under that provider. */
  readonly model: string
  /** The root the version's material sits in. */
  readonly rootId: string
  /** The material's key inside that root. */
  readonly resourceKey: string
}

/**
 * The desk's prop, or `null` when the service did not authorise all of it.
 *
 * **``authorised`` is necessary and not sufficient.** A record can name a
 * provider while the service has no round whose material it can name, and an
 * enabled radio that always fails is worse than a disabled one that says why.
 * So all five facts have to be there before the real mode is offered.
 */
export function suggestionAuthorisation(
  authorisation: ReviewAuthorisation | null,
): SuggestionAuthorisation | null {
  if (authorisation === null || !authorisation.authorised) {
    return null
  }
  const { provider, model, root_id: rootId, resource_key: resourceKey } = authorisation
  if (provider == null || model == null || rootId == null || resourceKey == null) {
    return null
  }
  return { provider, model, rootId, resourceKey }
}
