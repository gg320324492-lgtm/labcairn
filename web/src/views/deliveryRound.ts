/**
 * The sample apply round, and the arguments a real round borrows from it.
 *
 * **The material address is the round's own, and the screen reads it from
 * the frame.** The centre used to merge the sample binding's address into
 * the service's round: the project and version were live, but
 * `sourceRootId: 'sources'` and `sourceKey: 'binding-sample.docx'` were the
 * fixture's. On a real workspace the service refused that body by a root
 * the workspace never bound, so the interface could not preview, apply or
 * export a round at all (the G1-4 finding). The address now comes from
 * `GET /review/round`, which the frame reads beside the opinions and hands
 * to the apply screen.
 *
 * **The consent window is computed when the round is built, never fixed.**
 * The sample binding's window used to be a literal date at the end of 2026;
 * once the clock passed it, every real preview and apply carried an expired
 * window and the service refused the apply with `approval_refused`. The
 * window now ends `APPLY_WINDOW_HOURS` after the clock at which the round is
 * assembled, and preview and apply share that one value so the preview
 * measures the consent window the apply will ask for.
 *
 * **The output label stays the sample binding's.** A round names *which*
 * paper and *which* revision of it; it does not say what the output file
 * shall be called, nor how long the consent window shall run — those are
 * the apply's own arguments, and a route that invented them would be
 * inventing policy. The label travels beside the round's own address, and
 * the screen's note says which side named the round.
 *
 * **The fixture stays, and it is the whole fallback.** When the service
 * does not name the round, the sample round stands — address included — and
 * the caller says so.
 */

import type { ApplyRound } from './deliveryCenterClient'
import { FIXTURE_INPUT_VERSION_ID, FIXTURE_PROJECT_ID } from './deliveryFixture'

/** How long an apply round's approval window stays open from its assembly. */
export const APPLY_WINDOW_HOURS = 24

/** The end of an apply round's approval window, from the clock it is built at. */
export function applyWindowEnd(now: number = Date.now()): string {
  return new Date(now + APPLY_WINDOW_HOURS * 60 * 60 * 1000).toISOString()
}

/** The sample round, with the arguments the sample binding was built with. */
export const FIXTURE_APPLY_ROUND: ApplyRound = {
  projectId: FIXTURE_PROJECT_ID,
  inputVersionId: FIXTURE_INPUT_VERSION_ID,
  sourceRootId: 'sources',
  sourceKey: 'binding-sample.docx',
  outputLabel: 'binding-sample-output.docx',
  get windowEnd(): string {
    return applyWindowEnd()
  },
}
