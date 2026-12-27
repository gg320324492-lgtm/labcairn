/**
 * The review desk's reads and writes, against the service's `/review` routes.
 *
 * **One seam, named for the desk.** The desk draws what the service answers —
 * `GET /review/opinions` and `GET /review/manuscript` — and records a
 * person's verdict with `POST /review/decision`. The paths live in
 * `../api/paths` so the drift check can compare them with the service's own
 * route table, and the request shapes are the service's
 * (`ReviewDecisionBody`, from the generated types) rather than re-spelled
 * here.
 *
 * **A failed read says so instead of drawing the fixture.** The fixtures
 * still travel with a failed answer so the caller has their shape, but
 * `failed` is set and the desk draws an error with a retry rather than
 * swapping a project's real round for sample data.
 */

import { api, describeError } from '../api/client'
import {
  API_PATHS,
  reviewAssertionsPath,
  reviewManuscriptPath,
  reviewOpinionsPath,
} from '../api/paths'
import type { ModelChoice } from '../models/contract'
import type {
  ReviewDecisionBody,
  ReviewDecisionData,
  ReviewSuggestBody,
  ReviewSuggestRun,
} from '../api/generated'
import { EMPTY_ASSERTIONS } from './reviewContract'
import type {
  ReviewManuscript,
  ReviewOpinions,
  ScientificAssertionReport,
} from './reviewContract'

/**
 * The desk's data, as the service answered it.
 *
 * `fromService` says which side answered: the desk labels what it draws, so
 * a reader can tell the service's word from the fixture's.
 */
export interface ReviewData<T> {
  /** The answer, in the contract's shape. */
  readonly data: T
  /** Whether the service answered, rather than the fixture. */
  readonly fromService: boolean
  /** Whether the read failed outright rather than answering the fixture. */
  readonly failed?: boolean
  /** The failure's message when `failed`, or `null`. */
  readonly error?: string | null
}

/** The workbench operator whose handle travels with every decision. */
export const REVIEW_OPERATOR = 'user'

/**
 * Read one review round's opinions, falling back to the fixture.
 *
 * The service's answer is taken verbatim; a refusal or a failure leaves the
 * fixture standing, and the caller says which it drew.
 */
export async function readOpinions(
  projectId: string,
  versionId: string,
): Promise<ReviewData<ReviewOpinions>> {
  try {
    const data = await api.get<ReviewOpinions>(reviewOpinionsPath(projectId, versionId))
    return { data, fromService: true, failed: false, error: null }
  } catch (error) {
    const { fixtureOpinions } = await import('./reviewFixture')
    return {
      data: fixtureOpinions,
      fromService: false,
      failed: true,
      error: describeError(error).message,
    }
  }
}

/**
 * Read one review round's manuscript, falling back to the fixture.
 *
 * The same rule the opinions read follows: the service's answer wins, and a
 * service that is not there leaves the fixture.
 */
export async function readManuscript(
  projectId: string,
  versionId: string,
): Promise<ReviewData<ReviewManuscript>> {
  try {
    const data = await api.get<ReviewManuscript>(reviewManuscriptPath(projectId, versionId))
    return { data, fromService: true, failed: false, error: null }
  } catch (error) {
    const { fixtureManuscript } = await import('./reviewFixture')
    return {
      data: fixtureManuscript,
      fromService: false,
      failed: true,
      error: describeError(error).message,
    }
  }
}

/**
 * Read one review round's scientific assertions.
 *
 * **A failed read is an empty report, not the sample.** The assertions panel
 * says the service did not answer rather than drawing another manuscript's
 * findings; the rest of the desk still works.
 */
export async function readAssertions(
  projectId: string,
  versionId: string,
): Promise<ReviewData<ScientificAssertionReport>> {
  try {
    const data = await api.get<ScientificAssertionReport>(
      reviewAssertionsPath(projectId, versionId),
    )
    return { data, fromService: true, failed: false, error: null }
  } catch (error) {
    return {
      data: EMPTY_ASSERTIONS,
      fromService: false,
      failed: true,
      error: describeError(error).message,
    }
  }
}

/**
 * Record one verdict, and answer with the service's own record of it.
 *
 * **The verdict is the person's word, posted once.** The service writes the
 * row and answers with what it wrote — the desk does not hold a copy of the
 * verdict as state and call it saved.
 */
export function recordDecision(
  projectId: string,
  body: Omit<ReviewDecisionBody, 'project_id'>,
): Promise<ReviewDecisionData> {
  const request: ReviewDecisionBody = { ...body, project_id: projectId }
  return api.post<ReviewDecisionData>(API_PATHS.reviewDecision, request)
}

/**
 * Run the suggestion loop over one version's pending opinions.
 *
 * **The mode names who answers, and the desk offers both.** `substitute`
 * spends nothing and sends nothing out of the machine, so it is the desk's
 * default; `real` asks the authorised model and is refused by the service
 * with `model_suggestion_no_provider` when no transport is wired in. The
 * answer is the run's own account — counts, not suggestions — and the
 * suggestions themselves are read back through `GET /review/opinions`.
 *
 * **`model_id` names the model the reader chose in the picker.** The
 * service ignores the field until the backend card makes it honour the
 * choice.
 */
export function runSuggestionLoop(
  body: ReviewSuggestBody & ModelChoice,
): Promise<ReviewSuggestRun> {
  return api.post<ReviewSuggestRun>(API_PATHS.reviewSuggest, body)
}
