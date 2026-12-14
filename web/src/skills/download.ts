/**
 * Downloading a server-provided Skill: the file the service answers with and
 * the name the browser saves it under.
 *
 * **The owner's third need.** On 2026-12-13 the owner decided the app does
 * not distil: the Skills are curated on the service, and a member's part is
 * to pick one in the library, pick one while revising, and **download one the
 * service provides**. The first two needs are the pickers; this module is the
 * third.
 *
 * **The route is the service's, and it is declared.** `GET
 * /skills/{skill_id}/download`, signed in, scoped to the session's
 * organization as every Skills read is. It lives in `api/paths.ts` beside
 * the detail's path, so the drift check holds it against the route the
 * service declares:
 *
 * - `200` with `Content-Type: application/json; charset=utf-8` and
 *   `Content-Disposition: attachment; filename="<role>-v<version>.skill.json"`.
 *   The header is the author of the file's name: the page falls back to the
 *   same shape only when the header is absent.
 * - The body is one JSON document: `format` (the literal
 *   `labcairn.skill/1`), `exported_at` (ISO 8601, UTC) and `skill` (exactly
 *   the `SkillDetail` shape `GET /skills/{skill_id}` serves). `generated.ts`
 *   carries the document's type, `SkillDownload`.
 * - A refusal uses the API's `{reason, message}` shape: `session_missing`,
 *   `session_invalid` or `session_required` for a request without a usable
 *   session, and `skill_not_found` for an id this organization does not hold.
 */

import type { SkillDetail } from '../api/generated'

/** The portable file's format marker: what the document says it is. */
export const SKILL_DOWNLOAD_FORMAT = 'labcairn.skill/1'

/**
 * The name the file lands on with.
 *
 * **The service's header decides, and the fallback says the same thing.**
 * The role pseudonym is already a bounded id, so the fallback only strips
 * what a filesystem would refuse; the version is part of the name because
 * two versions of one role are two files, and the extension says the bytes
 * are the JSON document the contract describes.
 */
export function skillDownloadFileName(disposition: string | null, skill: SkillDetail): string {
  const named = /filename="?([^";]+)"?/i.exec(disposition ?? '')
  const sent = named?.[1]?.trim()
  if (sent !== undefined && sent !== '') {
    try {
      return decodeURIComponent(sent)
    } catch {
      return sent
    }
  }
  const role = skill.display_name.replace(/[^A-Za-z0-9._-]+/g, '-').replace(/^-+|-+$/g, '')
  return `${role === '' ? 'skill' : role}-v${skill.version}.skill.json`
}

/** Hand the bytes to the browser under the name, and let the temporary URL go. */
export function saveSkillDownload(blob: Blob, fileName: string): void {
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = fileName
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}
