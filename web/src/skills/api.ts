/**
 * The Skills library's two reads, on the generated types.
 *
 * **The organization is never an argument.** The service reads it from the
 * signed-in session, so the client asks for `/skills` and the answer is that
 * organization's. Asking for another organization's skill by id is answered
 * as a skill that is not there (`skill_not_found`) — the same answer a
 * nonexistent id gets — because the service's read is scoped to the session.
 *
 * **These are reads, so they carry no token.** `LabCairnClient.get` leaves
 * `Authorization` off a read and sends it only on a change; the list and the
 * detail are reads.
 */

import type { SkillDetail, SkillSummary } from '../api/generated'
import { api } from '../api/client'
import { API_PATHS, skillDetailPath } from '../api/paths'

/** Every skill the signed-in organization holds, newest version of each. */
export async function listSkills(): Promise<SkillSummary[]> {
  return api.get<SkillSummary[]>(API_PATHS.skills)
}

/** One skill in full, or a `skill_not_found` refusal for an id this
 * organization does not hold. */
export async function readSkill(skillId: string): Promise<SkillDetail> {
  return api.get<SkillDetail>(skillDetailPath(skillId))
}
