import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import type { JSX } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ENGLISH_ATTRIBUTE, ENGLISH_STORAGE_KEY } from './englishState'
import { MOTION_ATTRIBUTE, MOTION_STORAGE_KEY } from './motionState'
import { SettingsPopover } from './SettingsPopover'
import { GLOSSARY, TEXT } from './strings'
import { resetSuggestionSource, useSuggestionSource } from './suggestionSource'
import {
  DARK_SCHEME_QUERY,
  SHELL_THEME_ATTRIBUTE,
  THEME_ATTRIBUTE,
  THEME_STORAGE_KEY,
  stopThemeSync,
} from './themeState'

/**
 * The settings popover: the four settings and the glossary, drawn and
 * holding.
 *
 * **What is checked here is that each control does what its row says.**
 * The theme lands on the document root and is remembered; 跟随系统 reads the
 * shell's published attribute before the media query; the motion control is
 * the tree's own and stores what it always stored; the English layer is
 * remembered, writes its attribute, and says in its own line what the
 * layer covers and what it does not; 建议来源 is the desk's choice rather
 * than a second copy of it; the row under 建议来源 says that the external
 * model is unavailable and not why, and says nothing about what leaves the
 * machine (`docs/acceptance/interface-locality-copy-2026-12-10.md`); and the
 * popover closes on Escape and on its own button.
 */

const root = document.documentElement

/** A `matchMedia` that answers the dark-scheme query with `dark`. */
function stubMedia(dark: boolean): () => void {
  const list = {
    matches: dark,
    media: DARK_SCHEME_QUERY,
    addEventListener: (): void => {},
    removeEventListener: (): void => {},
  } as unknown as MediaQueryList
  const original =
    typeof window.matchMedia === 'function' ? window.matchMedia.bind(window) : undefined
  window.matchMedia = (query: string): MediaQueryList => ({
    ...list,
    media: query,
    matches: query === DARK_SCHEME_QUERY && dark,
  })
  return () => {
    if (original === undefined) {
      delete (window as { matchMedia?: typeof window.matchMedia }).matchMedia
    } else {
      window.matchMedia = original
    }
  }
}

let restoreMedia: () => void

beforeEach(() => {
  localStorage.clear()
  resetSuggestionSource()
  restoreMedia = stubMedia(false)
})

afterEach(() => {
  stopThemeSync()
  restoreMedia()
  vi.restoreAllMocks()
  localStorage.clear()
  resetSuggestionSource()
  for (const attribute of [
    THEME_ATTRIBUTE,
    SHELL_THEME_ATTRIBUTE,
    ENGLISH_ATTRIBUTE,
    MOTION_ATTRIBUTE,
  ]) {
    root.removeAttribute(attribute)
  }
})

/** The popover, with no model authorised — the desk's own default. */
function renderPopover(externalModelAvailable = false): { onClose: ReturnType<typeof vi.fn> } {
  const onClose = vi.fn()
  render(<SettingsPopover onClose={onClose} externalModelAvailable={externalModelAvailable} />)
  return { onClose }
}

/** A choice under a setting's label. */
function choose(label: string, value: string): void {
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
}

describe('the settings popover', () => {
  it('draws the four settings the design names, and the glossary', () => {
    renderPopover()

    expect(screen.getByLabelText(TEXT.settings.theme.label)).toHaveValue('system')
    expect(screen.getByLabelText(TEXT.settings.motion.label)).toHaveValue('system')
    expect(screen.getByLabelText(TEXT.settings.english.label)).toHaveValue('off')
    expect(screen.getByLabelText(TEXT.settings.source.label)).toHaveValue('substitute')
    expect(screen.getByText(TEXT.settings.glossary)).toBeInTheDocument()
  })

  it('offers each setting the pair or trio the design gives it', () => {
    renderPopover(true)

    const options = (label: string): string[] =>
      within(screen.getByLabelText(label))
        .getAllByRole('option')
        .map((option) => option.textContent ?? '')
    expect(options(TEXT.settings.theme.label)).toEqual(['跟随系统', '浅色', '深色'])
    expect(options(TEXT.settings.motion.label)).toEqual(['跟随系统', '降低'])
    expect(options(TEXT.settings.english.label)).toEqual(['关', '开'])
    expect(options(TEXT.settings.source.label)).toEqual(['本机占位', '外部模型'])
  })

  it('carries none of what the review removed from it', () => {
    renderPopover()

    // The application's name, and a connection chip: neither is a setting.
    expect(screen.queryByText(/LabCairn/i)).toBeNull()
    // The one sentence under 建议来源 is the only prose the design keeps.
    expect(screen.getAllByText(/。$/).length).toBeLessThanOrEqual(5)
  })

  it('closes on Escape', () => {
    const { onClose } = renderPopover()
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('closes on its own close button', () => {
    const { onClose } = renderPopover()
    fireEvent.click(screen.getByRole('button', { name: TEXT.settings.close }))
    expect(onClose).toHaveBeenCalledTimes(1)
  })
})

describe('主题', () => {
  it('lands the scheme the reader chose on the document root, and remembers it', () => {
    renderPopover()
    choose(TEXT.settings.theme.label, 'dark')
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')

    choose(TEXT.settings.theme.label, 'light')
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('light')
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe('light')
  })

  it('keeps the choice across the popover being closed and opened again', () => {
    const { unmount } = render(<SettingsPopover onClose={() => {}} />)
    choose(TEXT.settings.theme.label, 'dark')
    unmount()

    render(<SettingsPopover onClose={() => {}} />)
    expect(screen.getByLabelText(TEXT.settings.theme.label)).toHaveValue('dark')
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')
  })

  it('reads the shell’s attribute first when it follows the system', () => {
    root.setAttribute(SHELL_THEME_ATTRIBUTE, 'dark')
    renderPopover()
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')
  })

  it('falls back to the media query when the shell has published nothing', () => {
    restoreMedia()
    restoreMedia = stubMedia(true)
    renderPopover()
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')
  })

  it('follows the shell while the popover is open', async () => {
    renderPopover()
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('light')
    root.setAttribute(SHELL_THEME_ATTRIBUTE, 'dark')
    await waitFor(() => {
      expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')
    })
  })

  it('says so when the browser would not remember the choice', () => {
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('storage is disabled')
    })
    renderPopover()
    choose(TEXT.settings.theme.label, 'dark')
    expect(root.getAttribute(THEME_ATTRIBUTE)).toBe('dark')
    expect(screen.getByText(TEXT.settings.notRemembered)).toBeInTheDocument()
  })
})

describe('动态效果', () => {
  it('stores what the control always stored, and says which path decided', () => {
    renderPopover()
    expect(screen.getByRole('status')).toHaveTextContent(TEXT.settings.motion.on)

    choose(TEXT.settings.motion.label, 'reduced')
    expect(localStorage.getItem(MOTION_STORAGE_KEY)).toBe('reduced')
    expect(root.getAttribute(MOTION_ATTRIBUTE)).toBe('reduced')
    expect(screen.getByRole('status')).toHaveTextContent(TEXT.settings.motion.reducedByChoice)
  })
})

describe('英文对照', () => {
  it('remembers the choice and writes it where the next step reads it', () => {
    renderPopover()
    choose(TEXT.settings.english.label, 'on')
    expect(localStorage.getItem(ENGLISH_STORAGE_KEY)).toBe('on')
    expect(root.getAttribute(ENGLISH_ATTRIBUTE)).toBe('on')

    choose(TEXT.settings.english.label, 'off')
    expect(localStorage.getItem(ENGLISH_STORAGE_KEY)).toBe('off')
    expect(root.getAttribute(ENGLISH_ATTRIBUTE)).toBe('off')
  })

  it('says in one line what the layer covers, and what it does not', () => {
    renderPopover()
    expect(screen.getByText(TEXT.settings.english.note)).toBeInTheDocument()
  })
})

describe('建议来源', () => {
  function DeskSource(): JSX.Element {
    const [source] = useSuggestionSource()
    return <output data-testid="desk-source">{source}</output>
  }

  it('is the desk’s own choice: setting it here moves what the desk reads', () => {
    render(
      <>
        <DeskSource />
        <SettingsPopover onClose={() => {}} externalModelAvailable />
      </>,
    )
    expect(screen.getByTestId('desk-source')).toHaveTextContent('substitute')

    choose(TEXT.settings.source.label, 'real')
    expect(screen.getByTestId('desk-source')).toHaveTextContent('real')
    expect(screen.getByLabelText(TEXT.settings.source.label)).toHaveValue('real')
  })

  it('reflects a choice the desk made', () => {
    function DeskButtons(): JSX.Element {
      const [, setSource] = useSuggestionSource()
      return (
        <button
          type="button"
          onClick={() => {
            setSource('real')
          }}
        >
          desk
        </button>
      )
    }
    render(
      <>
        <DeskButtons />
        <SettingsPopover onClose={() => {}} externalModelAvailable />
      </>,
    )
    fireEvent.click(screen.getByRole('button', { name: 'desk' }))
    expect(screen.getByLabelText(TEXT.settings.source.label)).toHaveValue('real')
  })

  it('names the source and does not say what leaves the machine', () => {
    renderPopover(true)
    const notes = [...document.querySelectorAll('.popover__note')].map(
      (note) => note.textContent ?? '',
    )
    expect(notes.join('\n')).not.toMatch(/不外发|脱敏|本地/)
  })

  it('says the external model is unavailable, and not why', () => {
    renderPopover(false)
    const note = screen.getByText(TEXT.settings.source.unavailable)
    expect(note).toBeInTheDocument()
    expect(note.textContent).not.toMatch(/授权/)
  })

  it('does not offer the external model where the workspace authorises none', () => {
    renderPopover(false)
    expect(
      within(screen.getByLabelText(TEXT.settings.source.label)).getByRole('option', {
        name: '外部模型',
      }),
    ).toBeDisabled()
    expect(screen.getByText(TEXT.settings.source.unavailable)).toBeInTheDocument()
  })

  it('offers it where the workspace does', () => {
    renderPopover(true)
    expect(
      within(screen.getByLabelText(TEXT.settings.source.label)).getByRole('option', {
        name: '外部模型',
      }),
    ).toBeEnabled()
    expect(screen.queryByText(TEXT.settings.source.unavailable)).toBeNull()
  })
})

describe('the glossary', () => {
  it('lists every word of the vocabulary with what the record’s panels call it', () => {
    renderPopover()
    fireEvent.click(screen.getByText(TEXT.settings.glossary))

    // Each definition is read with the term beside it, so a word that lost
    // its pair is a failing row rather than two texts that happen to be here.
    const rows = screen
      .getAllByRole('definition')
      .map((definition) => [definition.previousElementSibling?.textContent, definition.textContent])
    expect(rows).toEqual(GLOSSARY.map(([zh, en]) => [zh, en]))
  })
})
