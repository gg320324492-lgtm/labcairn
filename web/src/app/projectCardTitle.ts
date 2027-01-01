import type { ProjectCard } from '../api/generated'

/**
 * The main title a project card carries.
 *
 * **The project's own name comes first.** An imported project stores the
 * reader's project name as its display name; the manuscript's opening is the
 * content title shown beneath it. A legacy card with no display name falls
 * back to the content title and then to the subject pseudonym.
 */
export function projectCardTitle(card: ProjectCard): string {
  const display = card.display_name?.trim()
  if (display !== undefined && display !== '') return display
  return card.title ?? card.subject_pseudonym
}

/** The content title when it adds a second line beneath the main title. */
export function projectCardSubtitle(card: ProjectCard): string | null {
  const title = card.title
  if (title === null || title === undefined || title.trim() === '') return null
  return title === projectCardTitle(card) ? null : title
}
