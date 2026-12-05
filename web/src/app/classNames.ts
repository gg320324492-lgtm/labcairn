/**
 * Join the class names a piece of markup carries.
 *
 * **Why the literals are written out.** The design system's guard reads the
 * class names the markup can produce by looking for string literals in a
 * `className` expression (`app/designSystem.test.ts`). A variant built by
 * interpolating a value — `thing--${state}` — is a name that guard cannot
 * see, so the stylesheet's rule for it and the markup that draws it would
 * be unable to check each other. Writing each variant as its own literal
 * keeps both sides visible to the guard.
 */

export type ClassPart = string | false | null | undefined

/** Join the parts that are there, separated by a space. */
export function cx(...parts: readonly ClassPart[]): string {
  return parts.filter((part): part is string => typeof part === 'string' && part !== '').join(' ')
}
