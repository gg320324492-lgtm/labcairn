/**
 * The mentor's consent, as the distil dialog and the detail sheet read it.
 *
 * **The owner's decision of 2026-12-13** (`docs/acceptance/owner-decisions-
 * 2026-12-13.md`, plan §4 Q8): distilling a mentor's style requires the
 * mentor's consent, recorded before the style is distilled. This module is
 * the interface half of that rule: what a consent record is, what makes one
 * complete enough to distil under, and how an answer that carries one is
 * read.
 *
 * **The backend does not serve it yet, and the page says so rather than
 * guessing.** The contract below is what the backend card has to provide;
 * the fixtures in `consentFixtures.ts` and the fake API answer in its shape.
 * The page does not invent a consent to get past a gate the service has not
 * built — it reads the answer, and an answer that carries none is a gate
 * that stays shut.
 *
 * **The contract fields.** A consent record is four facts, and nothing
 * about the person:
 *
 * | field       | what it is                                            |
 * | ----------- | ----------------------------------------------------- |
 * | `record_id` | the record's own id, so a distillation can name it     |
 * | `role_label`| the mentor's role pseudonym (`advisor`, `mentor`, …)   |
 * | `scope`     | what the consent covers (closed vocabulary, below)     |
 * | `date`      | the day the mentor gave it, `YYYY-MM-DD`               |
 * | `recorded_by` | who recorded it, as the account's display name       |
 *
 * The backend card serves them three ways: `POST /skills/consents` records
 * one and answers the record, `GET /skills/consents?project_ids=a,b`
 * answers `{ record, project_ids }` — the record and the papers it covers,
 * `null` when none covers them — and `SkillDetail.consent` carries the
 * record a skill was distilled under. `POST /skills` gains `record_id` and
 * refuses a distillation that names none with `skill_consent_required`.
 * Until those exist, every read answers "no record", and the dialog refuses
 * to distil — which is the rule the owner set, held on the screen first.
 *
 * **A label carries a role, never a person.** `role_label` is checked
 * against the pseudonym rule the distillation already enforces: one of the
 * role words, then lowercase segments joined by hyphens. A name is refused
 * by the page, and the service refuses it again by the same rule.
 */

/**
 * Where the consent routes live.
 *
 * **Not in `paths.ts`'s `API_PATHS`.** That list is the routes the service
 * declares, and the drift check holds it against the service's route table;
 * the consent routes are the contract this card defines for the backend
 * card, so naming them there would claim a route that does not exist yet.
 * When the backend card lands them, this constant is what `paths.ts` takes
 * the names from.
 */
export const CONSENTS_PATH = '/skills/consents'

/** The role words a label may begin with — the service's own vocabulary. */
export const CONSENT_ROLE_WORDS = [
  'advisor',
  'reviewer',
  'mentor',
  'editor',
  'chair',
  'coauthor',
  'lab',
  'panel',
  'journal',
] as const

/** The closed vocabulary of what a consent covers. */
export const CONSENT_SCOPES = ['style_distillation'] as const

/** What a consent record is, as the interface reads it. */
export interface ConsentRecord {
  readonly record_id: string
  readonly role_label: string
  readonly scope: string
  /** The day the mentor gave it, `YYYY-MM-DD`. */
  readonly date: string
  /** Who recorded it: the signed-in account's display name, as the service answers it. */
  readonly recorded_by: string
}

/**
 * The service's refusal when a distillation names no consent.
 *
 * The page refuses before sending, so this is what it draws if a service
 * that has the rule answers anyway — the same sentence either way.
 */
export const CONSENT_REQUIRED_REASON = 'skill_consent_required'

/** The refusal reason a record that is not a role label is answered with. */
export const CONSENT_LABEL_NOT_A_ROLE_REASON = 'consent_role_not_a_role'

const ROLE_PATTERN =
  /^(advisor|reviewer|mentor|editor|chair|coauthor|lab|panel|journal)(-[a-z0-9]+)*$/
const DATE_PATTERN = /^(\d{4})-(\d{2})-(\d{2})$/

/** Whether a label is a role pseudonym — the service's rule, asked on the page. */
export function isRoleLabel(label: string): boolean {
  return ROLE_PATTERN.test(label)
}

/** Whether a day is written `YYYY-MM-DD` and names a day that exists. */
export function isRecordDate(day: string): boolean {
  const match = DATE_PATTERN.exec(day)
  if (match === null) return false
  const year = Number(match[1])
  const month = Number(match[2])
  const date = Number(match[3])
  if (month < 1 || month > 12 || date < 1) return false
  const last = new Date(Date.UTC(year, month, 0)).getUTCDate()
  return date <= last
}

/** Why a draft cannot be recorded: which part, and what is wrong with it. */
export type ConsentProblem = 'role' | 'date' | 'scope'

/**
 * What is wrong with a draft, in the order the form asks, or `null`.
 *
 * The label is asked first because it is the fact about the mentor; the
 * date second; the scope last, because the form offers only the one scope
 * today and a draft without it is a form that was not drawn.
 */
export function consentProblem(draft: {
  readonly roleLabel: string
  readonly date: string
  readonly scope: string
}): ConsentProblem | null {
  if (!isRoleLabel(draft.roleLabel.trim())) return 'role'
  if (!isRecordDate(draft.date.trim())) return 'date'
  if (!(CONSENT_SCOPES as readonly string[]).includes(draft.scope)) return 'scope'
  return null
}

/** What `GET /skills/consents` answers: a record and the papers it covers. */
export interface ConsentAnswer {
  readonly record: ConsentRecord
  readonly project_ids: readonly string[]
}

/**
 * The consent answer read off a body, or `null` when there is none this
 * build can use.
 *
 * A record that fails its own checks — a label that is a name, a day that
 * is not a day, no `recorded_by` — is a record that does not open the gate.
 * The read is all-or-nothing so a half-read answer cannot pass for one.
 */
export function readConsentAnswer(value: unknown): ConsentAnswer | null {
  if (typeof value !== 'object' || value === null) return null
  const shape = value as Record<string, unknown>
  const record = readConsentRecord(shape.record)
  if (record === null) return null
  const ids = shape.project_ids
  if (!Array.isArray(ids) || ids.some((id) => typeof id !== 'string')) return null
  return { record, project_ids: ids as string[] }
}

/**
 * The record a skill was distilled under, as its detail answers it.
 *
 * `SkillDetail.consent` is the backend card's field (`consent.ts` names it);
 * until the generated type carries it, the detail is read as an object that
 * may have it, and a detail without it is a skill with no consent shown.
 */
export function skillConsent(detail: object): ConsentRecord | null {
  return readConsentRecord((detail as { readonly consent?: unknown }).consent)
}

/** A record read off an answer that may carry none, or none it cannot use. */
export function readConsentRecord(value: unknown): ConsentRecord | null {
  if (typeof value !== 'object' || value === null) return null
  const shape = value as Record<string, unknown>
  const { record_id, role_label, scope, date, recorded_by } = shape
  if (typeof record_id !== 'string' || record_id === '') return null
  if (typeof role_label !== 'string' || !isRoleLabel(role_label)) return null
  if (typeof scope !== 'string' || scope === '') return null
  if (typeof date !== 'string' || !isRecordDate(date)) return null
  if (typeof recorded_by !== 'string' || recorded_by === '') return null
  return { record_id, role_label, scope, date, recorded_by }
}

/**
 * The record that covers every paper a distillation would read.
 *
 * **One record for the whole set, and it must cover all of it.** A
 * distillation reads every checked paper, so a consent that names only some
 * of them is not a consent to this distillation. The answer names the
 * papers it covers; the page holds it against the checked set rather than
 * trusting the answer's own count.
 */
export function coversAll(
  record: ConsentRecord,
  coveredProjectIds: readonly string[],
  chosenProjectIds: readonly string[],
): boolean {
  if (record.scope !== 'style_distillation') return false
  return chosenProjectIds.every((id) => coveredProjectIds.includes(id))
}
