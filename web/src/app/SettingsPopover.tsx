/**
 * The settings popover: the page's own settings, opened from the top bar.
 *
 * **It hangs from the button that opens it.** The popover opens from the
 * corner it hangs from and closes on Escape, on its close button or by
 * pressing the settings button again; it is not modal, so the work
 * underneath stays usable. It is 344px wide, the width the design gives it
 * (`--labcairn-popover-width`).
 *
 * **What it holds is the design's four settings and the glossary**
 * (ui-spec §3.3): 主题 (跟随系统 / 浅色 / 深色), 动态效果 (跟随系统 / 降低),
 * 英文对照 (关 / 开) and 建议来源 (本机占位 / 外部模型). The review removed
 * three things from this popover as first written — a paragraph explaining
 * the English switch, the application's name and a connection chip — and
 * none of them is here.
 *
 * **Each setting is one row, and a row says one thing.** A label on the
 * left, the choice on the right, and under the row only what the row
 * cannot show: the one line under 英文对照 that says what the layer
 * covers — the panels behind 记录 — and what it does not — the four
 * screens, which stay Chinese, and the service's own words, which are
 * quoted; and the state of 外部模型, when it cannot be chosen here. What
 * a source sends and where it runs is not the popover's to narrate
 * (`docs/acceptance/interface-locality-copy-2026-12-10.md`).
 *
 * **Three of the four are remembered; the fourth is the desk's own
 * choice.** The theme, the motion and the English layer are preferences of
 * this browser and are stored the way the motion preference always was.
 * 建议来源 is not a preference: it is the desk's mode, held in one store so
 * that the desk's two radio buttons and this row are one choice rather than
 * two answers to the same question.
 */

import { Fragment, useId } from 'react'
import type { JSX } from 'react'

import { useModels } from '../models/ModelsContext'
import { useEnglishChoice } from './englishState'
import { MotionPreference } from './MotionPreference'
import type { MotionWords } from './motionState'
import { runnableSuggestionSource, useSuggestionSource } from './suggestionSource'
import { GLOSSARY, TEXT } from './strings'
import { useThemeState } from './themeState'
import type { ThemeChoice } from './themeState'
import { useEscape } from './useEscape'

/** The motion control, in the interface's words. */
const MOTION_WORDS: MotionWords = {
  label: TEXT.settings.motion.label,
  choices: {
    system: TEXT.settings.motion.system,
    reduced: TEXT.settings.motion.reduced,
  },
  sentence: (choice, state) => {
    if (state === 'full') {
      return TEXT.settings.motion.on
    }
    return choice === 'reduced'
      ? TEXT.settings.motion.reducedByChoice
      : TEXT.settings.motion.reducedBySystem
  },
  notRemembered: TEXT.settings.notRemembered,
}

/** One choice a setting offers. */
interface ChoiceOption<T extends string> {
  readonly value: T
  readonly text: string
  /** Whether this choice cannot be made where the popover is open. */
  readonly disabled?: boolean
}

/** What a row is given. */
interface ChoiceRowProps<T extends string> {
  readonly label: string
  readonly value: T
  readonly options: readonly ChoiceOption<T>[]
  readonly onChange: (value: T) => void
  /** Whether the choice cannot be made at all, whatever the options say. */
  readonly disabled?: boolean
}

/** One setting: its name, and the choice made under it. */
function ChoiceRow<T extends string>({
  label,
  value,
  options,
  onChange,
  disabled = false,
}: ChoiceRowProps<T>): JSX.Element {
  const fieldId = useId()
  return (
    <div className="popover__field">
      <label className="popover__label" htmlFor={fieldId}>
        {label}
      </label>
      <select
        id={fieldId}
        className="popover__choice"
        value={value}
        disabled={disabled}
        onChange={(event) => {
          onChange(event.target.value as T)
        }}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value} disabled={option.disabled}>
            {option.text}
          </option>
        ))}
      </select>
    </div>
  )
}

/**
 * The model the hosted registry offers, as one setting.
 *
 * **The list is the registry's own.** The row offers exactly the models
 * the registry returned, by the display name it gave each, and an
 * unavailable model is drawn and cannot be chosen. While the registry has
 * not answered, and when it holds no available model, the choice is
 * disabled and the row says which of the two it is.
 *
 * **There is nothing to type here.** The row is a choice among the models
 * the registry holds, so no address and no key can be entered in it.
 */
function ModelRow(): JSX.Element {
  const { models, selected, choose } = useModels()
  if (models.kind === 'loading' || models.kind === 'failed') {
    const text = models.kind === 'loading' ? TEXT.models.loading : TEXT.models.failed
    return (
      <ChoiceRow<string>
        label={TEXT.models.label}
        value=""
        options={[{ value: '', text, disabled: true }]}
        disabled
        onChange={choose}
      />
    )
  }
  const options = [
    ...(selected === null ? [{ value: '', text: TEXT.models.none, disabled: true }] : []),
    ...models.models.map((model) => ({
      value: model.id,
      text: model.display_name,
      disabled: !model.available,
    })),
  ]
  return (
    <>
      <ChoiceRow<string>
        label={TEXT.models.label}
        value={selected?.id ?? ''}
        options={options}
        disabled={selected === null}
        onChange={choose}
      />
      {selected === null ? (
        <p className="popover__note popover__note--warn">{TEXT.models.none}</p>
      ) : null}
    </>
  )
}

/** What the popover is given. */
export interface SettingsPopoverProps {
  /** Put the popover away. */
  readonly onClose: () => void
  /**
   * Whether this workspace's record authorises an external model.
   *
   * The desk disables its own 外部模型 button on the same fact, and this
   * row follows it: a choice that would put the desk in a mode it cannot
   * run is not offered. Left out, it reads as "no model is authorised",
   * which is what the desk's own prop does.
   */
  readonly externalModelAvailable?: boolean
  /**
   * The popover is playing its exit. The frame keeps it mounted for the
   * motion (`useExit.ts`); the popover draws the same thing either way.
   */
  readonly leaving?: boolean
  /**
   * Which corner the popover hangs from.
   *
   * The revision frame's top bar opens it beside the top-right controls, so
   * the default hangs from there. The home frame opens it from the sidebar's
   * foot (bottom-left), and `bottom-left` puts it beside that button.
   */
  readonly anchor?: 'top-right' | 'bottom-left'
}

/** The settings popover, drawn under the top bar. */
export function SettingsPopover({
  onClose,
  externalModelAvailable = false,
  leaving = false,
  anchor = 'top-right',
}: SettingsPopoverProps): JSX.Element {
  useEscape(true, onClose)
  const theme = useThemeState()
  const english = useEnglishChoice()
  const [storedSource, setSource] = useSuggestionSource()
  // A workspace that authorises no model has one source the desk can run,
  // whatever was chosen while another manuscript was open.
  const source = runnableSuggestionSource(storedSource, externalModelAvailable)

  return (
    <div
      className={anchor === 'bottom-left' ? 'popover popover--bottom-left' : 'popover'}
      role="dialog"
      aria-label={TEXT.settings.title}
      data-leaving={leaving || undefined}
    >
      <div className="popover__head">
        <h2 className="popover__title">{TEXT.settings.title}</h2>
        <button type="button" className="button" autoFocus onClick={onClose}>
          {TEXT.settings.close}
        </button>
      </div>

      <ChoiceRow<ThemeChoice>
        label={TEXT.settings.theme.label}
        value={theme.state.choice ?? 'system'}
        options={[
          { value: 'system', text: TEXT.settings.theme.system },
          { value: 'light', text: TEXT.settings.theme.light },
          { value: 'dark', text: TEXT.settings.theme.dark },
        ]}
        onChange={theme.setChoice}
      />
      {theme.state.remembered ? null : (
        <p className="popover__note popover__note--warn">{TEXT.settings.notRemembered}</p>
      )}

      <MotionPreference words={MOTION_WORDS} />

      <ChoiceRow
        label={TEXT.settings.english.label}
        value={english.choice}
        options={[
          { value: 'off', text: TEXT.settings.english.off },
          { value: 'on', text: TEXT.settings.english.on },
        ]}
        onChange={english.setChoice}
      />
      <p className="popover__note">{TEXT.settings.english.note}</p>
      {english.remembered ? null : (
        <p className="popover__note popover__note--warn">{TEXT.settings.notRemembered}</p>
      )}

      <ChoiceRow
        label={TEXT.settings.source.label}
        value={source}
        options={[
          { value: 'substitute', text: TEXT.settings.source.placeholder },
          {
            value: 'real',
            text: TEXT.settings.source.external,
            disabled: !externalModelAvailable,
          },
        ]}
        onChange={setSource}
      />
      {externalModelAvailable ? null : (
        <p className="popover__note popover__note--warn">{TEXT.settings.source.unavailable}</p>
      )}

      <ModelRow />

      <details className="popover__glossary">
        <summary className="popover__glossary-title">{TEXT.settings.glossary}</summary>
        <dl className="popover__glossary-list">
          {GLOSSARY.map(([zh, en]) => (
            <Fragment key={zh}>
              <dt>{zh}</dt>
              <dd>{en}</dd>
            </Fragment>
          ))}
        </dl>
      </details>
    </div>
  )
}
