import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  DARK_SCHEME_QUERY,
  SHELL_THEME_ATTRIBUTE,
  THEME_ATTRIBUTE,
  THEME_STORAGE_KEY,
  applyTheme,
  effectiveTheme,
  readThemeChoice,
  readThemeState,
  setThemeChoice,
  shellTheme,
  startThemeSync,
  stopThemeSync,
  systemTheme,
  writeThemeChoice,
} from './themeState'
import type { Theme } from './themeState'

/**
 * The theme state: what the reader chose, what the shell published, what
 * the media query answers, and what the page is therefore showing.
 *
 * **The property is the order the answers are read in.** The reader's own
 * choice of a scheme comes first; failing that the shell's `data-shell-theme`,
 * which is the desktop's word for what the system is showing; failing that
 * the `prefers-color-scheme` media query, which is the only answer a page
 * outside the shell has. A page that read them in another order would show
 * a dark desktop light, or a reader's choice of light as dark.
 *
 * **The second property is that the page keeps following.** The shell writes
 * its attribute when the system theme changes, and the media query changes
 * under the page; a reader who chose to follow the system sees both without
 * reopening anything.
 */

const root = document.documentElement

/** A media query list the test drives: it answers `dark` only for its own query. */
function stubMedia(dark: boolean): {
  set(dark: boolean): void
  restore(): void
} {
  const listeners = new Set<(event: MediaQueryListEvent) => void>()
  let current = dark
  const list = {
    get matches(): boolean {
      return current
    },
    media: DARK_SCHEME_QUERY,
    addEventListener: (_type: string, listener: (event: MediaQueryListEvent) => void): void => {
      listeners.add(listener)
    },
    removeEventListener: (_type: string, listener: (event: MediaQueryListEvent) => void): void => {
      listeners.delete(listener)
    },
  } as unknown as MediaQueryList
  const original =
    typeof window.matchMedia === 'function' ? window.matchMedia.bind(window) : undefined
  window.matchMedia = (query: string): MediaQueryList => {
    const answered = { ...list, media: query, matches: query === DARK_SCHEME_QUERY && current }
    return answered
  }
  return {
    set(next: boolean): void {
      current = next
      for (const listener of [...listeners]) {
        listener({ matches: next } as MediaQueryListEvent)
      }
    },
    restore(): void {
      if (original === undefined) {
        delete (window as { matchMedia?: typeof window.matchMedia }).matchMedia
      } else {
        window.matchMedia = original
      }
    },
  }
}

/** A storage that holds what it is given, or refuses every write. */
function fakeStorage(refuses = false): Storage {
  const held = new Map<string, string>()
  return {
    get length(): number {
      return held.size
    },
    clear: (): void => {
      held.clear()
    },
    getItem: (key: string): string | null => held.get(key) ?? null,
    key: (index: number): string | null => [...held.keys()][index] ?? null,
    removeItem: (key: string): void => {
      held.delete(key)
    },
    setItem: (key: string, value: string): void => {
      if (refuses) {
        throw new Error('storage is disabled')
      }
      held.set(key, value)
    },
  }
}

/** Let the observer the store holds see an attribute the test wrote. */
function settle(): Promise<void> {
  return new Promise((resolve) => {
    setTimeout(resolve, 0)
  })
}

let media: ReturnType<typeof stubMedia>

beforeEach(() => {
  localStorage.clear()
  root.removeAttribute(THEME_ATTRIBUTE)
  root.removeAttribute(SHELL_THEME_ATTRIBUTE)
  media = stubMedia(false)
})

afterEach(() => {
  stopThemeSync()
  media.restore()
  vi.restoreAllMocks()
  localStorage.clear()
  root.removeAttribute(THEME_ATTRIBUTE)
  root.removeAttribute(SHELL_THEME_ATTRIBUTE)
})

describe('reading a choice', () => {
  it('finds none in an empty storage, and none in a word it does not know', () => {
    expect(readThemeChoice(fakeStorage())).toBeNull()
    const storage = fakeStorage()
    storage.setItem(THEME_STORAGE_KEY, 'sepia')
    expect(readThemeChoice(storage)).toBeNull()
  })

  it('finds the three choices it does know', () => {
    for (const choice of ['system', 'light', 'dark'] as const) {
      const storage = fakeStorage()
      storage.setItem(THEME_STORAGE_KEY, choice)
      expect(readThemeChoice(storage)).toBe(choice)
    }
  })

  it('finds none where there is no storage at all', () => {
    expect(readThemeChoice(null)).toBeNull()
  })
})

describe('remembering a choice', () => {
  it('writes it under the theme key, and says it did', () => {
    const storage = fakeStorage()
    expect(writeThemeChoice('dark', storage)).toBe(true)
    expect(storage.getItem(THEME_STORAGE_KEY)).toBe('dark')
  })

  it('says the browser refused, rather than letting the reader find out at the next reload', () => {
    expect(writeThemeChoice('dark', fakeStorage(true))).toBe(false)
    expect(writeThemeChoice('dark', null)).toBe(false)
  })
})

describe('the system’s answer', () => {
  it('is the shell’s attribute when the shell has published one', () => {
    const element = document.createElement('html')
    expect(shellTheme(element)).toBeNull()
    element.setAttribute(SHELL_THEME_ATTRIBUTE, 'dark')
    expect(shellTheme(element)).toBe('dark')
    element.setAttribute(SHELL_THEME_ATTRIBUTE, 'light')
    expect(shellTheme(element)).toBe('light')
  })

  it('is no answer when the attribute holds a word that is neither scheme', () => {
    const element = document.createElement('html')
    element.setAttribute(SHELL_THEME_ATTRIBUTE, 'sepia')
    expect(shellTheme(element)).toBeNull()
  })

  it('is the media query when there is no shell, and light where there is no query', () => {
    const list = { matches: true } as MediaQueryList
    expect(systemTheme(list)).toBe('dark')
    expect(systemTheme({ matches: false } as MediaQueryList)).toBe('light')
    expect(systemTheme(null)).toBe('light')
  })
})

describe('combining the three answers', () => {
  const cases: ReadonlyArray<readonly [Parameters<typeof effectiveTheme>, Theme]> = [
    [[null, 'dark', 'light'], 'dark'],
    [[null, 'light', 'dark'], 'light'],
    [[null, null, 'dark'], 'dark'],
    [[null, null, 'light'], 'light'],
    [['system', 'dark', 'light'], 'dark'],
    [['light', 'dark', 'dark'], 'light'],
    [['dark', 'light', 'light'], 'dark'],
  ]

  it('puts the reader’s scheme first, the shell second, and the media query last', () => {
    for (const [answers, expected] of cases) {
      expect(effectiveTheme(...answers), JSON.stringify(answers)).toBe(expected)
    }
  })
})

describe('the page', () => {
  it('carries the scheme it shows on the document root', () => {
    applyTheme('dark')
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')
    applyTheme('light')
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('light')
  })

  it('shows a stored choice the moment the sync starts', () => {
    localStorage.setItem(THEME_STORAGE_KEY, 'dark')
    startThemeSync()
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')
  })

  it('follows the shell’s attribute before the media query', () => {
    root.setAttribute(SHELL_THEME_ATTRIBUTE, 'dark')
    startThemeSync()
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')
    root.setAttribute(SHELL_THEME_ATTRIBUTE, 'light')
    media.set(true)
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('light')
  })

  it('falls back to the media query where no shell has published', () => {
    media.set(true)
    startThemeSync()
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')
  })

  it('follows the shell while it is open', async () => {
    startThemeSync()
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('light')
    root.setAttribute(SHELL_THEME_ATTRIBUTE, 'dark')
    await settle()
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')
  })

  it('follows the media query while it is open', () => {
    startThemeSync()
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('light')
    media.set(true)
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')
  })

  it('lets a reader’s own scheme stand over both', async () => {
    root.setAttribute(SHELL_THEME_ATTRIBUTE, 'dark')
    media.set(true)
    setThemeChoice('light')
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('light')
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe('light')
    root.setAttribute(SHELL_THEME_ATTRIBUTE, 'dark')
    media.set(false)
    await settle()
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('light')
  })

  it('stores nothing for a reader who has chosen nothing', () => {
    startThemeSync()
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBeNull()
    expect(readThemeState().choice).toBeNull()
  })

  it('shows a choice the browser would not remember, and says so', () => {
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('storage is disabled')
    })
    setThemeChoice('dark')
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')
    expect(readThemeState().remembered).toBe(false)
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBeNull()
  })

  it('reads the choice again when the sync starts again', () => {
    setThemeChoice('dark')
    stopThemeSync()
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')
    localStorage.clear()
    startThemeSync()
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('light')
  })
})
