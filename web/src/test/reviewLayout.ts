/**
 * A laid-out manuscript pane for jsdom tests.
 *
 * jsdom lays nothing out, so the pane's height, the blocks' boxes and the
 * scroll offset are given here. Every block is `rowHeight` tall (100 by
 * default) and sits in document order; the pane's top edge is the viewport's
 * zero. `scrollTo` puts the block with the given `data-paragraph-index` at
 * the pane's top edge, and `restore` puts the prototypes back.
 */

export interface ManuscriptLayout {
  /** The pane element, once the desk has rendered. */
  readonly pane: () => HTMLElement
  /** Scroll so the block with this key sits at the pane's top edge. */
  readonly scrollTo: (index: number) => void
  /** Scroll to an exact offset. */
  readonly scrollToOffset: (offset: number) => void
  /** Put the DOM prototypes back. */
  readonly restore: () => void
}

function rect(top: number, height: number): DOMRect {
  return {
    top,
    bottom: top + height,
    left: 0,
    right: 0,
    width: 0,
    height,
    x: 0,
    y: top,
    toJSON: () => ({}),
  }
}

function isPane(element: Element): boolean {
  return element instanceof HTMLElement && element.classList.contains('review-desk__pane')
}

function paneElement(): HTMLElement | null {
  const pane = document.querySelector('.review-desk__pane')
  return pane instanceof HTMLElement ? pane : null
}

function rowsOf(pane: HTMLElement): HTMLElement[] {
  return [...pane.querySelectorAll<HTMLElement>('[data-paragraph-index]')]
}

export function layoutManuscript(options?: {
  readonly paneHeight?: number
  readonly rowHeight?: number
}): ManuscriptLayout {
  const paneHeight = options?.paneHeight ?? 600
  const rowHeight = options?.rowHeight ?? 100
  const originalRect = Object.getOwnPropertyDescriptor(Element.prototype, 'getBoundingClientRect')
  const originalClientHeight = Object.getOwnPropertyDescriptor(Element.prototype, 'clientHeight')
  const originalScrollHeight = Object.getOwnPropertyDescriptor(Element.prototype, 'scrollHeight')
  const originalClientTop = Object.getOwnPropertyDescriptor(Element.prototype, 'clientTop')

  Object.defineProperty(Element.prototype, 'getBoundingClientRect', {
    configurable: true,
    value: function (this: Element): DOMRect {
      if (isPane(this)) {
        return rect(0, paneHeight)
      }
      const pane = paneElement()
      if (pane === null || !(this instanceof HTMLElement)) {
        return rect(0, 0)
      }
      const rows = rowsOf(pane)
      const position = rows.indexOf(this)
      if (position < 0) {
        return rect(0, 0)
      }
      return rect(position * rowHeight - pane.scrollTop, rowHeight)
    },
  })
  Object.defineProperty(Element.prototype, 'clientHeight', {
    configurable: true,
    get(this: Element): number {
      return isPane(this) ? paneHeight : 0
    },
  })
  Object.defineProperty(Element.prototype, 'scrollHeight', {
    configurable: true,
    get(this: Element): number {
      if (!isPane(this)) {
        return 0
      }
      const pane = this as HTMLElement
      return rowsOf(pane).length * rowHeight
    },
  })
  Object.defineProperty(Element.prototype, 'clientTop', {
    configurable: true,
    get(): number {
      return 0
    },
  })

  return {
    pane: (): HTMLElement => {
      const pane = paneElement()
      if (pane === null) {
        throw new Error('the desk has drawn no manuscript pane')
      }
      return pane
    },
    scrollTo: (index: number): void => {
      const pane = paneElement()
      if (pane === null) {
        return
      }
      const row = pane.querySelector<HTMLElement>(`[data-paragraph-index="${String(index)}"]`)
      if (row === null) {
        throw new Error(`the manuscript draws no block with key ${String(index)}`)
      }
      const max = Math.max(0, rowsOf(pane).length * rowHeight - paneHeight)
      pane.scrollTop = Math.min(Math.max(0, rowsOf(pane).indexOf(row) * rowHeight), max)
    },
    scrollToOffset: (offset: number): void => {
      const pane = paneElement()
      if (pane !== null) {
        const max = Math.max(0, rowsOf(pane).length * rowHeight - paneHeight)
        pane.scrollTop = Math.min(Math.max(0, offset), max)
      }
    },
    restore: (): void => {
      if (originalRect !== undefined) {
        Object.defineProperty(Element.prototype, 'getBoundingClientRect', originalRect)
      }
      if (originalClientHeight !== undefined) {
        Object.defineProperty(Element.prototype, 'clientHeight', originalClientHeight)
      }
      if (originalScrollHeight !== undefined) {
        Object.defineProperty(Element.prototype, 'scrollHeight', originalScrollHeight)
      }
      if (originalClientTop !== undefined) {
        Object.defineProperty(Element.prototype, 'clientTop', originalClientTop)
      }
    },
  }
}
