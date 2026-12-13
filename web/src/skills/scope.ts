/**
 * Whose styles the library shows: the organization's, split into the
 * member's own distillations and the ones their teammates made.
 *
 * **The scope is a contract, and the service does not send it yet.** The
 * owner decided on 2026-12-13 that a Skill is shared within its organization
 * and not public, so every row a member reads is one they may select. What
 * the generated `SkillSummary` does not carry is *whose* skill a row is —
 * the distillation's author. This module names the fields that answer it, so
 * the surfaces are drawn against one shape and the backend card has a
 * contract to fill rather than a description to interpret.
 *
 * **The backend card must send, on `SkillSummary` and `SkillDetail`:**
 *
 * - `distilled_by: string` — the `account_id` of the member whose
 *   distillation produced the version. The store already holds the column
 *   (`skills.distilled_by`); the response models omit it.
 * - `distilled_by_display_name: string` — that member's display name, as
 *   `accounts.display_name` holds it. Sent beside the id because the page
 *   does not read the organization's member list, and a row must say whose
 *   style it is without a second request.
 *
 * Both are additive: a reader that ignores them draws the list it drew
 * before. Nothing else is needed for the owner's decision — visibility is
 * the session's organization, which the reads already scope to, and there
 * is no "shared with me" or "public" state to draw.
 *
 * **Until the service sends them, a row is read as the signed-in member's
 * own.** That is the only answer that cannot be wrong about whose style it
 * is: the page is looking at a library it may draw, and a row whose author
 * it cannot read is not attributed to anybody rather than to a name it
 * guessed.
 */

import type { SkillSummary } from '../api/generated'

/** The author fields the contract adds to `SkillSummary` and `SkillDetail`. */
export interface SkillAuthor {
  /** The member whose distillation produced this version. */
  readonly distilled_by: string
  /** That member's display name, as the accounts service holds it. */
  readonly distilled_by_display_name: string
}

/** A row of the listing, with the author fields when the service sent them. */
export type ScopedSkillSummary = SkillSummary & Partial<SkillAuthor>

/** Whose style a row is, as a surface draws it. */
export type SkillScope =
  /** Distilled by the signed-in member. */
  | { readonly kind: 'own' }
  /** Distilled by another member of the same organization. */
  | { readonly kind: 'organization'; readonly displayName: string }

/**
 * Whether the author fields are both present and both non-empty.
 *
 * The row is taken as `unknown` because the generated `SkillSummary` does
 * not carry the fields yet: a parameter typed `Partial<SkillAuthor>` would
 * be a weak type that a row without them cannot be passed as. This is the
 * narrowing point, and it is the only one.
 */
export function carriesAuthor(row: object): row is object & SkillAuthor {
  const author = row as Partial<SkillAuthor>
  return (
    typeof author.distilled_by === 'string' &&
    author.distilled_by.length > 0 &&
    typeof author.distilled_by_display_name === 'string' &&
    author.distilled_by_display_name.length > 0
  )
}

/**
 * Whose style a row is.
 *
 * A row the service attributed to the signed-in member is *own*; one it
 * attributed to somebody else is the organization's; and one it did not
 * attribute is drawn as *own*, because the page cannot say a teammate made
 * a style it has no name for. `me` is the signed-in account's id, or `null`
 * while the account is not known — the same case as an unattributed row.
 */
export function scopeOf(row: object, me: string | null): SkillScope {
  if (!carriesAuthor(row) || me === null) return { kind: 'own' }
  return row.distilled_by === me
    ? { kind: 'own' }
    : { kind: 'organization', displayName: row.distilled_by_display_name }
}

/** The two scopes, in the order a picker draws them. */
export const SKILL_SCOPES = ['own', 'organization'] as const

/** One of the two scopes. */
export type SkillScopeKind = (typeof SKILL_SCOPES)[number]
