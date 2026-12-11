import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { TEXT } from '../app/strings'
import { ImportView } from './ImportView'
import type { FileRefusalReason, ImportRefusal, ImportSummary } from './ImportView'

/**
 * 导入文稿, tested against a stub of the shell bridge.
 *
 * **What is checked here is what the screen says.** The bridge is the shell's
 * half of §7.4's answer and it is stubbed at the only seam the page has — the
 * one nullary function on `window.labcairnShell`. Three things are watched:
 * that a page with no bridge says so rather than offering a button that
 * opens nothing, that every refusal the bridge can report is named with its
 * reason, and that a file that landed is named where it landed.
 *
 * The page never supplies a path — the call takes no arguments — and the
 * test asserts that, because a call that carried one would be refused by the
 * bridge (`arguments`) and the screen would be asking for something the
 * shell does not give.
 */

/** The bridge's reply for one file that landed under its own name. */
function imported(name: string): ImportSummary['imported'][number] {
  return { name, targetName: name, renamed: false }
}

afterEach(() => {
  cleanup()
  // The bridge is the shell's, so it is absent unless a test puts one there.
  Reflect.deleteProperty(window, 'labcairnShell')
})

/** Put a bridge on the window whose one call answers with `reply`. */
function stubBridge(reply: ImportSummary | Promise<ImportSummary>): ReturnType<typeof vi.fn> {
  const call = vi.fn(() => Promise.resolve(reply))
  vi.stubGlobal('labcairnShell', { importManuscript: call })
  return call
}

/** The three steps, in order. */
function theSteps(): HTMLElement[] {
  const list = screen.getByRole('list', { name: TEXT.import.stepsLabel })
  return [...list.querySelectorAll<HTMLElement>(':scope > li')]
}

/** The step whose name is `name`. */
function theStep(name: string): HTMLElement {
  const step = screen.getByText(name).closest('li')
  if (step === null) {
    throw new Error(`no step is named ${name}`)
  }
  return step
}

/** The word a step is drawn with. */
function stateOf(name: string): string {
  return within(theStep(name)).getByText(
    (_content, element) => element?.classList.contains('import__step-state') === true,
  ).textContent
}

describe('a page with no shell bridge', () => {
  it('says in words that it cannot open the file dialog', () => {
    render(<ImportView />)

    expect(screen.getByRole('status')).toHaveTextContent(TEXT.import.bridgeAbsent)
  })

  it('offers no file dialog to press', () => {
    render(<ImportView />)

    expect(screen.getByRole('button', { name: TEXT.import.choose })).toBeDisabled()
  })

  it('draws the three steps as steps, with nothing claimed as done', () => {
    render(<ImportView />)

    expect(theSteps()).toHaveLength(3)
    expect(theSteps().map((step) => step.textContent)).toEqual([
      expect.stringContaining(TEXT.import.steps.copy.name),
      expect.stringContaining(TEXT.import.steps.parse.name),
      expect.stringContaining(TEXT.import.steps.locate.name),
    ])
    expect(stateOf(TEXT.import.steps.copy.name)).toBe(TEXT.import.state.waiting)
    expect(stateOf(TEXT.import.steps.parse.name)).toBe(TEXT.import.state.service)
    expect(stateOf(TEXT.import.steps.locate.name)).toBe(TEXT.import.state.service)
    // Nothing has been copied, so the step names no place; the word beside
    // it says it is waiting.
    expect(screen.queryByText(TEXT.import.whereNotYet)).toBeNull()
    expect(screen.getByText(TEXT.import.serviceSteps)).toBeInTheDocument()
  })

  it('treats a bridge without the one function as absent, and calls nothing', () => {
    const status = vi.fn(() => 'connected')
    vi.stubGlobal('labcairnShell', { status })
    render(<ImportView />)

    expect(screen.getByRole('button', { name: TEXT.import.choose })).toBeDisabled()
    fireEvent.click(screen.getByRole('button', { name: TEXT.import.choose }))

    expect(status).not.toHaveBeenCalled()
    expect(screen.getByRole('status')).toHaveTextContent(TEXT.import.bridgeAbsent)
  })
})

describe('a bridge that refuses', () => {
  const fileReasons: [FileRefusalReason, string][] = [
    ['unsupported-extension', TEXT.import.fileReasons['unsupported-extension']],
    ['too-large', TEXT.import.fileReasons['too-large']],
    ['outside-source-root', TEXT.import.fileReasons['outside-source-root']],
    ['name-exhausted', TEXT.import.fileReasons['name-exhausted']],
    ['source-missing', TEXT.import.fileReasons['source-missing']],
    ['not-a-file', TEXT.import.fileReasons['not-a-file']],
    ['copy-failed', TEXT.import.fileReasons['copy-failed']],
    ['unknown', TEXT.import.fileReasons.unknown],
  ]

  it.each(fileReasons)(
    'names the file and says why %s was not copied',
    async (reason, sentence) => {
      stubBridge({ status: 'refused', imported: [], refused: [{ name: '稿.docx', reason }] })
      render(<ImportView />)

      fireEvent.click(screen.getByRole('button', { name: TEXT.import.choose }))

      const refusal = await screen.findByRole('alert')
      expect(refusal).toHaveTextContent(TEXT.import.copiedNone)
      expect(within(refusal.parentElement ?? refusal).getByText('稿.docx')).toBeInTheDocument()
      expect(within(refusal.parentElement ?? refusal).getByText(sentence)).toBeInTheDocument()
      expect(stateOf(TEXT.import.steps.copy.name)).toBe(TEXT.import.state.refused)
      expect(screen.queryByText(TEXT.import.whereCopied)).not.toBeInTheDocument()
    },
  )

  const bridgeRefusals: [ImportRefusal, string][] = [
    ['workspace-unavailable', TEXT.import.bridgeRefusals['workspace-unavailable']],
    ['workspace-config-unreadable', TEXT.import.bridgeRefusals['workspace-config-unreadable']],
    ['source-root-missing', TEXT.import.bridgeRefusals['source-root-missing']],
    ['source-root-outside-workspace', TEXT.import.bridgeRefusals['source-root-outside-workspace']],
    ['dialog-failed', TEXT.import.bridgeRefusals['dialog-failed']],
    ['origin', TEXT.import.bridgeRefusals.origin],
    ['arguments', TEXT.import.bridgeRefusals.arguments],
    ['invalid-response', TEXT.import.bridgeRefusals['invalid-response']],
    ['ipc-failed', TEXT.import.bridgeRefusals['ipc-failed']],
  ]

  it.each(bridgeRefusals)('says why the whole call was refused: %s', async (refusal, sentence) => {
    stubBridge({ status: 'refused', refusal, imported: [], refused: [] })
    render(<ImportView />)

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.choose }))

    expect(await screen.findByRole('alert')).toHaveTextContent(TEXT.import.bridgeRefused + sentence)
    expect(stateOf(TEXT.import.steps.copy.name)).toBe(TEXT.import.state.refused)
  })

  it('says so when the bridge answers with a code it does not know', async () => {
    stubBridge({
      status: 'refused',
      imported: [],
      refused: [{ name: '稿.docx', reason: 'gone' as FileRefusalReason }],
    })
    render(<ImportView />)

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.choose }))

    expect(await screen.findByText(TEXT.import.unrecognised('gone'))).toBeInTheDocument()
  })

  it('says so when the call fails instead of answering', async () => {
    vi.stubGlobal('labcairnShell', {
      importManuscript: vi.fn(() => Promise.reject(new Error('channel closed'))),
    })
    render(<ImportView />)

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.choose }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      TEXT.import.bridgeRefused + TEXT.import.bridgeRefusals['ipc-failed'],
    )
    expect(stateOf(TEXT.import.steps.copy.name)).toBe(TEXT.import.state.refused)
  })

  it('keeps the files that landed beside the one that did not', async () => {
    stubBridge({
      status: 'partial',
      imported: [imported('甲.docx')],
      refused: [{ name: '乙.exe', reason: 'unsupported-extension' }],
    })
    render(<ImportView />)

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.choose }))

    expect(await screen.findByText(TEXT.import.copiedSome(1, 1))).toBeInTheDocument()
    expect(screen.getByText('甲.docx')).toBeInTheDocument()
    expect(screen.getByText(TEXT.import.fileReasons['unsupported-extension'])).toBeInTheDocument()
    expect(stateOf(TEXT.import.steps.copy.name)).toBe(TEXT.import.state.done)
  })
})

describe('a bridge that succeeds', () => {
  it('names the file and where it went', async () => {
    stubBridge({ status: 'imported', imported: [imported('稿.docx')], refused: [] })
    render(<ImportView />)

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.choose }))

    expect(await screen.findByText(TEXT.import.copied(1))).toBeInTheDocument()
    expect(screen.getByText('稿.docx')).toBeInTheDocument()
    expect(screen.getByText(TEXT.import.whereCopied)).toBeInTheDocument()
    expect(screen.getAllByText(TEXT.import.whereToRead('稿.docx'))).toHaveLength(2)
    expect(stateOf(TEXT.import.steps.copy.name)).toBe(TEXT.import.state.done)
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('says a same-named file was not overwritten, and under which name', async () => {
    stubBridge({
      status: 'imported',
      imported: [{ name: '稿.docx', targetName: '稿 (1).docx', renamed: true }],
      refused: [],
    })
    render(<ImportView />)

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.choose }))

    expect(
      await screen.findByText(TEXT.import.renamed('稿.docx', '稿 (1).docx')),
    ).toBeInTheDocument()
    expect(screen.getAllByText(TEXT.import.whereToRead('稿 (1).docx'))).toHaveLength(2)
  })

  it('says nothing was copied when the dialog was cancelled', async () => {
    stubBridge({ status: 'canceled', imported: [], refused: [] })
    render(<ImportView />)

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.choose }))

    expect(await screen.findByText(TEXT.import.canceled)).toBeInTheDocument()
    expect(stateOf(TEXT.import.steps.copy.name)).toBe(TEXT.import.state.canceled)
  })

  it('asks the bridge for the copy with no argument of its own', async () => {
    const call = stubBridge({ status: 'imported', imported: [imported('稿.docx')], refused: [] })
    render(<ImportView />)

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.choose }))
    await screen.findByText(TEXT.import.copied(1))

    expect(call).toHaveBeenCalledTimes(1)
    expect(call).toHaveBeenCalledWith()
  })

  it('cannot be asked twice while the dialog is open', async () => {
    let answer: (summary: ImportSummary) => void = () => undefined
    const call = vi.fn(
      () =>
        new Promise<ImportSummary>((resolve) => {
          answer = resolve
        }),
    )
    vi.stubGlobal('labcairnShell', { importManuscript: call })
    render(<ImportView />)

    fireEvent.click(screen.getByRole('button', { name: TEXT.import.choose }))

    const button = screen.getByRole('button', { name: TEXT.import.choosing })
    expect(button).toBeDisabled()
    expect(stateOf(TEXT.import.steps.copy.name)).toBe(TEXT.import.state.working)

    answer({ status: 'imported', imported: [imported('稿.docx')], refused: [] })
    await waitFor(() => {
      expect(screen.getByText(TEXT.import.copied(1))).toBeInTheDocument()
    })
    expect(call).toHaveBeenCalledTimes(1)
  })
})
