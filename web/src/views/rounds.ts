/**
 * The round the workbench works on, as the service names it.
 *
 * **The round used to be the fixture's, and the fixture said so.** The
 * review desk took its project and version from a sample fixture, and so
 * did the delivery centre. So every condition the workbench was supposed
 * to hold — the opinions of the pilot paper, the preview before applying,
 * the four deliverables in one delivery centre — was exercised against a
 * sample round, and the pilot paper itself was never addressed.
 *
 * **So the round is read, not assumed.** `GET /review/rounds` names the
 * rounds this workspace holds, and the workbench draws the first one,
 * which is the most recent. The naming is ids and versions and never the
 * material behind them: the words are reached through the service's own
 * review routes, which apply the policy.
 *
 * **The fixture stands only for an empty answer.** A workspace with no
 * round draws the sample round and says so — a fallback that hid itself
 * would be a fixture that lied about being the service, and a reader is
 * told *which* round they are looking at either way. A read that **failed**
 * is not an empty answer: the caller gets `failed: true` and draws an error
 * with a retry, because replacing a project's round with sample data on a
 * transient failure is the one thing a desk cannot get wrong.
 */

import { api, describeError } from '../api/client'
import type { ReviewHandover, ReviewRoundCurrent, ReviewRoundListed } from '../api/generated'
import { API_PATHS } from '../api/paths'

/** `GET /review/rounds` — the rounds this workspace holds. */
export const REVIEW_ROUNDS_PATH = API_PATHS.reviewRounds

/**
 * `GET /review/round` — one round's material address and applied state: the
 * newest round without the pair, and that exact round with it.
 */
export const REVIEW_ROUND_CURRENT_PATH = API_PATHS.reviewRoundCurrent

/**
 * The newest round's material address and applied state, as the service
 * names them.
 *
 * **The address the listing deliberately withholds.** A round is an address
 * and the listing names no file; the apply body needs the root and key the
 * round's material was ingested under, and this is that address for the one
 * round the workbench draws. `applied` is the round's own state: the apply
 * writes a version edge from the input version, so this field answers for
 * *this* round and no earlier round's apply can make it true.
 */
export interface RoundCurrentData {
  readonly projectId: string
  readonly versionId: string
  readonly sourceRootId: string
  readonly sourceKey: string
  readonly applied: boolean
  /** The version the round's apply published, when it has been applied. */
  readonly appliedOutputVersionId?: string | null
  /** The dossier manifest the round's apply wrote, when it can be read. */
  readonly appliedDossierArtifactId?: string | null
  /** How many suggestions the apply wrote, when the dossier can be read. */
  readonly appliedCount?: number | null
  /** The seam refusals the apply recorded, when the dossier can be read. */
  readonly appliedHandovers?: readonly ReviewHandover[] | null
  /**
   * The style this round selected, or `null` when it selected none.
   *
   * **The round names the skill; it does not carry it.** The id is what the
   * Skills library's routes take, and the name beside the chip is read from
   * the library rather than from here, so a round's listing says nothing
   * about another organization's style.
   */
  readonly skillId: string | null
  /** The task the round belongs to, when the service records one. */
  readonly taskId?: string | null
}

/** One round, as the workbench addresses it. */
export interface WorkbenchRound {
  /** The project the round belongs to. */
  readonly projectId: string
  /** The version the round works from. */
  readonly versionId: string
  /** When the version was recorded, in the service's own spelling. */
  readonly createdAt: string
  /** The task the round belongs to, when known. */
  readonly taskId?: string | null
}

/** What the service named, and which side named it. */
export interface RoundData {
  /**
   * The round the workbench addresses, or `null` when there is none.
   *
   * **No sample round stands in for a real one.** An empty answer or a
   * failed read leaves this `null`, and the screen says so; drawing the
   * sample under a real workspace is the defect this field prevents.
   */
  readonly round: WorkbenchRound | null
  /** Whether the service named it, rather than the sample fixture. */
  readonly fromService: boolean
  /**
   * Whether the read of the rounds answered at all, empty or not.
   *
   * **An empty answer is still an answer, and a caller may say so.** The
   * sample stands in for an empty list and for a read that failed alike, so
   * `fromService` is `false` either way; this says which of the two
   * happened, because a label that explains why the sample is drawn has to
   * know rather than guess. It says nothing about *why* a read failed: a
   * service that was not there and a service that refused are both a read
   * that did not answer.
   */
  readonly roundsAnswered: boolean
  /**
   * Whether the read itself failed — the service did not answer.
   *
   * A failed read is distinct from an empty one: an empty list is the
   * workspace saying it holds no round (the labelled sample stands), while a
   * failure must be shown as an error with a retry rather than drawn as the
   * sample.
   */
  readonly failed: boolean
  /** The failure's message when `failed`, or `null`. */
  readonly error: string | null
}

/**
 * Read the round the workbench addresses, falling back to the sample.
 *
 * **The service's answer wins, and an empty answer is not an answer.** A
 * workspace with no round the caller may reach names none, and the sample
 * stands in its place — with the caller saying which it drew.
 *
 * **What the rule does not decide is what a reader is told.** The sample
 * stands in the same way whether the list came back empty or the read
 * failed, so `roundsAnswered` carries the difference for a label that has
 * to explain the sample; it does not change what is drawn.
 */
export async function readWorkbenchRound(taskId: string | null = null): Promise<RoundData> {
  try {
    const rounds = await api.get<ReviewRoundListed[]>(REVIEW_ROUNDS_PATH)
    const scoped =
      taskId === null
        ? rounds
        : rounds.filter(
            (round) =>
              round.task_id !== undefined && round.task_id !== null && round.task_id === taskId,
          )
    const newest = scoped[0]
    if (newest === undefined) {
      return {
        round: null,
        fromService: false,
        roundsAnswered: true,
        failed: false,
        error: null,
      }
    }
    return {
      round: {
        projectId: newest.project_id,
        versionId: newest.version_id,
        createdAt: newest.created_at,
        taskId: newest.task_id ?? null,
      },
      fromService: true,
      roundsAnswered: true,
      failed: false,
      error: null,
    }
  } catch (error) {
    return {
      round: null,
      fromService: false,
      roundsAnswered: false,
      failed: true,
      error: describeError(error).message,
    }
  }
}

/**
 * Read one round's material address and applied state.
 *
 * **The pair is named.** The route serves the newest round when it is asked
 * for none, and the round the pair names when it is — which is the entry an
 * older project needs, and what lets a reader enter a project from its card.
 *
 * **No answer is a real answer here.** When the route does not answer, or
 * names a round other than the one the workbench asked about, the caller
 * gets `null` and must fall back to the sample — the address is what the
 * apply body carries, and an address that was guessed would be an apply
 * about material nobody named.
 */
export async function readCurrentRound(
  projectId: string,
  versionId: string,
): Promise<RoundCurrentData | null> {
  try {
    const query = new URLSearchParams({ project_id: projectId, version_id: versionId })
    const current = await api.get<ReviewRoundCurrent>(
      `${REVIEW_ROUND_CURRENT_PATH}?${query.toString()}`,
    )
    if (current.project_id !== projectId || current.version_id !== versionId) {
      return null
    }
    return {
      projectId: current.project_id,
      versionId: current.version_id,
      sourceRootId: current.source_root_id,
      sourceKey: current.source_key,
      applied: current.applied,
      appliedOutputVersionId: current.applied_output_version_id ?? null,
      appliedDossierArtifactId: current.applied_dossier_artifact_id ?? null,
      appliedCount: current.applied_count ?? null,
      appliedHandovers: current.applied_handovers ?? [],
      skillId: current.skill_id,
      taskId: current.task_id ?? null,
    }
  } catch {
    return null
  }
}
