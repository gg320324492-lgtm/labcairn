/**
 * The model picker, against a fake of the API at the network boundary.
 *
 * **The fake answers `fetch`, so the whole path is real**: the clients, the
 * paths, the two credentials and the components. What each test breaks is
 * the property its name states, and each is checked by reading what was
 * drawn or by what the fake was asked.
 *
 * **What the registry is here.** `GET /models` is agreed and not built: the
 * backend card adds the route to the service, and until then the fake's
 * fixtures are what answers. The fixtures hold the shapes the contract
 * names, so a test that changes them is a test of the interface reading
 * that contract.
 *
 * The copy the assertions read is imported, not typed: a Han literal in
 * this file would be Chinese the tree's accounting has to classify, and the
 * sentences already live in `app/strings.ts`.
 */

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { useCallback, useEffect, useState } from 'react'
import type { JSX, ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { AccountsRoot } from '../accounts/AccountsRoot'
import { api } from '../api/client'
import type { ReviewRoundCurrent } from '../api/generated'
import { API_PATHS } from '../api/paths'
import { forgetSessionToken } from '../api/session'
import { SettingsPopover } from '../app/SettingsPopover'
import { TEXT } from '../app/strings'
import { SKILL_TEXT } from '../skills/copy'
import { HomeComposer } from '../skills/HomeComposer'
import { SkillsProvider } from '../skills/SkillsProvider'
import type { SkillsRound } from '../skills/SkillsProvider'
import { FakeApi } from '../test/fakeApi'
import type { RoundCurrentData } from '../views/rounds'
import { MODELS_FAILED } from './contract'
import type { ModelsState, RegistryModel } from './contract'
import { MODEL_TEXT } from './copy'
import { ModelsProvider } from './ModelsProvider'
import { resetModelSelection, selectedModel } from './selection'

let fake: FakeApi

beforeEach(() => {
  fake = new FakeApi()
  fake.reviewReadsAnswer = true
  // The choice is held for the life of the page, so each test starts from
  // the registry's own default rather than from what the last one chose.
  resetModelSelection()
  vi.stubGlobal('fetch', fake.fetch)
  forgetSessionToken()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

/**
 * The frame's round, as the library needs it: the service's own answer to
 * `GET /review/round`, read again whenever a write asks for it.
 */
function useTestRound(): SkillsRound {
  const [current, setCurrent] = useState<RoundCurrentData | null>(null)
  const readAgain = useCallback((): void => {
    void api
      .get<ReviewRoundCurrent>(API_PATHS.reviewRoundCurrent)
      .then((answer) => {
        setCurrent({
          projectId: answer.project_id,
          versionId: answer.version_id,
          sourceRootId: answer.source_root_id,
          sourceKey: answer.source_key,
          applied: answer.applied,
          skillId: answer.skill_id,
        })
      })
      .catch(() => {
        setCurrent(null)
      })
  }, [])
  useEffect(() => {
    readAgain()
  }, [readAgain])
  return { current, readAgain }
}

/**
 * The frame the surfaces are drawn in: the account gate, the Skills
 * provider, the registry provider and whatever is mounted. The gate is the
 * real one, so a surface is drawn for the account the fake service says is
 * signed in.
 */
function Harness({ children }: { readonly children: ReactNode }): JSX.Element {
  const round = useTestRound()
  return (
    <AccountsRoot>
      <SkillsProvider round={round}>
        <ModelsProvider>{children}</ModelsProvider>
      </SkillsProvider>
    </AccountsRoot>
  )
}

/** The registry's answer with three models: two to choose from, one not. */
const MODELS: RegistryModel[] = [
  {
    id: 'minimax',
    display_name: 'MiniMax-M3.1-Flash',
    protocol: 'anthropic',
    available: true,
    note: null,
  },
  {
    id: 'second',
    display_name: 'Second model',
    protocol: 'openai',
    available: true,
    note: 'A note the registry gave.',
  },
  {
    id: 'standby',
    display_name: 'Standby model',
    protocol: 'openai_compatible',
    available: false,
    note: null,
  },
]

/** The composer's model chip, once the registry has answered. */
async function modelChip(): Promise<HTMLElement> {
  return screen.findByRole('button', { name: MODEL_TEXT.chipLabel })
}

/** The picker's rows, with the chip's popover open. */
async function openPicker(chip: HTMLElement): Promise<HTMLElement> {
  // A chip is only a button once the registry has answered.
  await waitFor(() => {
    expect(chip).toBeEnabled()
  })
  fireEvent.click(chip)
  return screen.findByRole('radiogroup', { name: MODEL_TEXT.title })
}

/** The body of one request the fake was asked to make, by path and method. */
function bodyOf(path: string, method = 'POST'): Record<string, unknown> {
  const request = fake.requests.find(
    (asked) => asked.method === method && asked.url.replace(/^\/api/, '') === path,
  )
  return JSON.parse(request?.body ?? '{}') as Record<string, unknown>
}

describe('the model picker in the composer', () => {
  it('lists exactly the models the registry returns, by display name', async () => {
    fake.state.models = MODELS
    render(
      <Harness>
        <HomeComposer />
      </Harness>,
    )

    const chip = await modelChip()
    // The registry's first available model is the one the chip names before
    // the reader chooses.
    await waitFor(() => {
      expect(chip).toHaveTextContent('MiniMax-M3.1-Flash')
    })
    const group = await openPicker(chip)
    const radios = within(group).getAllByRole('radio')
    expect(radios).toHaveLength(MODELS.length)
    for (const model of MODELS) {
      expect(within(group).getByText(model.display_name)).toBeInTheDocument()
    }
    expect(radios[0]).toBeChecked()
    expect(radios[1]).not.toBeChecked()
    // The registry's note is the service's own word, drawn as it was given.
    expect(within(group).getByText('A note the registry gave.')).toBeInTheDocument()
    // One read for the frame, not one per surface.
    expect(fake.requestsTo('/models')).toHaveLength(1)
  })

  it('takes no address and no key: every field in it is a choice', async () => {
    fake.state.models = MODELS
    render(
      <Harness>
        <HomeComposer />
      </Harness>,
    )

    const group = await openPicker(await modelChip())
    expect(within(group).queryAllByRole('textbox')).toEqual([])
    const fields = [...group.querySelectorAll('input')]
    expect(fields).toHaveLength(MODELS.length)
    expect(fields.every((field) => field.type === 'radio')).toBe(true)
    expect(group.textContent).not.toMatch(/https?:\/\/|key|token/i)
  })

  it('shows the chosen model on the chip, and sends its id in both request bodies', async () => {
    fake.state.models = MODELS
    render(
      <Harness>
        <HomeComposer />
      </Harness>,
    )

    const chip = await modelChip()
    await waitFor(() => {
      expect(chip).toBeEnabled()
    })
    const group = await openPicker(chip)
    fireEvent.click(within(group).getByRole('radio', { name: /Second model/ }))

    // A choice puts the popover away and names the model on the chip.
    await waitFor(() => {
      expect(screen.queryByRole('radiogroup', { name: MODEL_TEXT.title })).toBeNull()
    })
    expect(chip).toHaveTextContent('Second model')

    const box = screen.getByPlaceholderText(SKILL_TEXT['composer.placeholder'])
    fireEvent.change(box, { target: { value: 'What does the core say?' } })
    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT['composer.send'] }))
    await waitFor(() => {
      expect(fake.conversationSends).toBe(1)
    })
    // The conversation the question opened, and the turn it recorded, each
    // name the chosen model and nothing else the reader did not type.
    expect(bodyOf('/conversations')).toEqual({
      project_id: expect.any(String) as unknown,
      title: 'What does the core say?',
      model_id: 'second',
    })
    const turn = fake.requests.find(
      (asked) => asked.method === 'POST' && asked.url.endsWith('/messages'),
    )
    // **And the approval the model's reply spends**, which is what the turn
    // presents: the gates see an authorised request, not a turn that merely
    // names a model.
    expect(JSON.parse(turn?.body ?? '{}')).toEqual({
      text: 'What does the core say?',
      model_id: 'second',
      approval_id: expect.any(String) as unknown,
    })

    // The next question goes to the conversation the first one opened, and
    // carries the choice as well.
    fireEvent.change(box, { target: { value: 'And the second core?' } })
    fireEvent.click(screen.getByRole('button', { name: SKILL_TEXT['composer.send'] }))
    await waitFor(() => {
      expect(fake.conversationSends).toBe(2)
    })
    expect(fake.requestsTo('/conversations')).toHaveLength(1)
    const turns = fake.requests.filter(
      (asked) => asked.method === 'POST' && asked.url.endsWith('/messages'),
    )
    expect(JSON.parse(turns[1]?.body ?? '{}')).toEqual({
      text: 'And the second core?',
      model_id: 'second',
      approval_id: expect.any(String) as unknown,
    })
  })

  it('draws a model that is not available, and cannot choose it', async () => {
    fake.state.models = MODELS
    render(
      <Harness>
        <HomeComposer />
      </Harness>,
    )

    const chip = await modelChip()
    await waitFor(() => {
      expect(chip).toHaveTextContent('MiniMax-M3.1-Flash')
    })
    const group = await openPicker(chip)
    const standby = within(group).getByRole('radio', { name: /Standby model/ })
    expect(standby).toBeDisabled()
    expect(within(group).getByText(MODEL_TEXT.unavailable)).toBeInTheDocument()

    // The press changes nothing: the popover stays, the row stays unchecked,
    // and the model the chip names is the one it named.
    fireEvent.click(standby)
    expect(screen.getByRole('radiogroup', { name: MODEL_TEXT.title })).toBe(group)
    expect(standby).not.toBeChecked()
    expect(chip).toHaveTextContent('MiniMax-M3.1-Flash')
    expect(within(group).getByRole('radio', { name: /MiniMax-M3.1-Flash/ })).toBeChecked()
  })

  it('is off, and says why, when the registry holds no available model', async () => {
    fake.state.models = MODELS.map((model) => ({ ...model, available: false }))
    render(
      <Harness>
        <HomeComposer />
      </Harness>,
    )

    const chip = await modelChip()
    await waitFor(() => {
      expect(chip).toHaveTextContent(MODEL_TEXT.none)
    })
    expect(screen.getByPlaceholderText(SKILL_TEXT['composer.placeholder'])).toBeDisabled()

    // The chip stays, so that its popover can say why rather than leave the
    // reader looking at a blank one.
    const group = await openPicker(chip)
    expect(within(group).getByText(MODEL_TEXT.none)).toBeInTheDocument()
    for (const radio of within(group).getAllByRole('radio')) {
      expect(radio).toBeDisabled()
    }
  })

  it('says the list could not be read, rather than offering nothing', async () => {
    fake.failModelList = true
    render(
      <Harness>
        <HomeComposer />
      </Harness>,
    )

    const chip = await modelChip()
    await waitFor(() => {
      expect(chip).toHaveTextContent(MODEL_TEXT.failed)
    })
    expect(chip).toBeDisabled()
    expect(screen.getByPlaceholderText(SKILL_TEXT['composer.placeholder'])).toBeDisabled()
  })

  it('treats an answer that is not a list of models as a failed read', async () => {
    // A model with no protocol is not a model the interface can read, and a
    // list that holds one is not a shorter list.
    fake.state.models = [
      { id: 'x', display_name: 'X', available: true, note: null },
    ] as unknown as RegistryModel[]
    render(
      <Harness>
        <HomeComposer />
      </Harness>,
    )

    const chip = await modelChip()
    await waitFor(() => {
      expect(chip).toHaveTextContent(MODEL_TEXT.failed)
    })
    expect(screen.queryByText('X')).toBeNull()
  })
})

describe('the model row in the settings popover', () => {
  it('lists the same models, and writes the one choice the composer shows', async () => {
    fake.state.models = MODELS
    render(
      <Harness>
        <HomeComposer />
        <SettingsPopover onClose={() => undefined} />
      </Harness>,
    )

    const chip = await modelChip()
    const row = await screen.findByRole('combobox', { name: TEXT.models.label })
    await waitFor(() => {
      expect(row).toHaveValue('minimax')
    })
    const options = within(row).getAllByRole('option')
    expect(options.map((option) => option.textContent)).toEqual([
      'MiniMax-M3.1-Flash',
      'Second model',
      'Standby model',
    ])
    expect(options[2]).toBeDisabled()

    // One choice: the row writes what the chip shows, and the chip's own
    // picker writes what the row shows.
    fireEvent.change(row, { target: { value: 'second' } })
    await waitFor(() => {
      expect(chip).toHaveTextContent('Second model')
    })
    const group = await openPicker(chip)
    expect(within(group).getByRole('radio', { name: /Second model/ })).toBeChecked()

    fireEvent.click(within(group).getByRole('radio', { name: /MiniMax-M3.1-Flash/ }))
    await waitFor(() => {
      expect(row).toHaveValue('minimax')
    })
  })

  it('offers nothing to type, and no place to put an address or a key', async () => {
    fake.state.models = MODELS
    render(
      <Harness>
        <SettingsPopover onClose={() => undefined} />
      </Harness>,
    )

    const popover = await screen.findByRole('dialog', { name: TEXT.settings.title })
    expect(within(popover).queryAllByRole('textbox')).toEqual([])
    expect(popover.querySelectorAll('input:not([type="radio"])')).toHaveLength(0)
    expect(popover.textContent).not.toMatch(/https?:\/\//)
  })

  it('is disabled, and says why, while the registry holds no available model', async () => {
    fake.state.models = MODELS.map((model) => ({ ...model, available: false }))
    render(
      <Harness>
        <SettingsPopover onClose={() => undefined} />
      </Harness>,
    )

    const row = await screen.findByRole('combobox', { name: TEXT.models.label })
    await waitFor(() => {
      expect(row).toBeDisabled()
    })
    // Said twice, because the row cannot show it: once as the choice the
    // disabled row shows, and once as the note under it. The row is
    // disabled while the registry is still being read as well, so the
    // sentence is what says the read has answered.
    const popover = screen.getByRole('dialog', { name: TEXT.settings.title })
    await waitFor(() => {
      expect(within(popover).getAllByText(MODEL_TEXT.none)).toHaveLength(2)
    })
  })

  it('is disabled, and says the list could not be read, when the read fails', async () => {
    fake.failModelList = true
    render(
      <Harness>
        <SettingsPopover onClose={() => undefined} />
      </Harness>,
    )

    const row = await screen.findByRole('combobox', { name: TEXT.models.label })
    await waitFor(() => {
      expect(row).toBeDisabled()
      expect(row).toHaveTextContent(MODEL_TEXT.failed)
    })
  })
})

describe('the model the requests carry', () => {
  const ready: ModelsState = { kind: 'ready', models: MODELS }

  it('is the chosen one while the registry offers it', () => {
    expect(selectedModel(ready, 'second')?.id).toBe('second')
  })

  it('falls back to the first available model when the chosen one is gone', () => {
    const gone: ModelsState = {
      kind: 'ready',
      models: MODELS.filter((model) => model.id !== 'second'),
    }
    expect(selectedModel(gone, 'second')?.id).toBe('minimax')
  })

  it('is none when no model is available, and while the registry has not answered', () => {
    const none: ModelsState = {
      kind: 'ready',
      models: MODELS.map((model) => ({ ...model, available: false })),
    }
    expect(selectedModel(none, 'minimax')).toBeNull()
    expect(selectedModel(MODELS_FAILED, 'minimax')).toBeNull()
  })
})
