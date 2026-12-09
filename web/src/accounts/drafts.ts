/**
 * Whether the page holds something the reader typed and has not sent.
 *
 * **Why sign-out asks.** Signing out ends the session, and the page a reader
 * was on is drawn again as the signed-out screen -- so anything typed into
 * the work area and not yet sent is gone. The chip asks before that happens.
 *
 * **What counts.** A surface that holds a draft in its own way registers a
 * probe. Beside those, the work area's own text controls are read directly:
 * a field with something in it that is neither read-only nor disabled is
 * something the reader typed and has not sent.
 */

type Probe = () => boolean

const probes = new Set<Probe>()

/** Register a surface's own answer to the question; the returned function withdraws it. */
export function watchUnsentDraft(probe: Probe): () => void {
  probes.add(probe)
  return () => {
    probes.delete(probe)
  }
}

const TYPING_TYPES = new Set(['text', 'search', 'email', 'url', 'tel', 'number'])

/** Whether the page holds an unsent draft. */
export function holdsUnsentDraft(): boolean {
  for (const probe of probes) {
    if (probe()) return true
  }
  const area = document.querySelector('.workbench__area')
  if (area === null) return false
  for (const node of area.querySelectorAll('textarea, input')) {
    if (!(node instanceof HTMLInputElement) && !(node instanceof HTMLTextAreaElement)) continue
    if (node instanceof HTMLInputElement && !TYPING_TYPES.has(node.type)) continue
    if (node.readOnly || node.disabled) continue
    if (node.value.trim() !== '') return true
  }
  return false
}
