/**
 * The choice at upload: the import screen's card, after the file row.
 *
 * **The card is the round's, not the file's.** The service's selection is a
 * property of a round — a paper and a version — so the card acts on the
 * round the frame is on, the same selection the composer's chip and the
 * review desk's chip show. A round the import will create does not exist
 * until the service has ingested the file, and the page does not guess one.
 *
 * **A failed read draws no card.** The choice is optional, so a library the
 * page could not read leaves the import step exactly as it was; the frame's
 * notice carries the failure. A frame with no round the service named has
 * nothing to choose for, and says nothing rather than offering a control
 * that would write nowhere.
 */

import { useId } from 'react'
import type { JSX } from 'react'

import { SKILL_TEXT } from './copy'
import { useSkills } from './SkillsContext'
import { StylePicker } from './StylePicker'

export function UploadStyleCard(): JSX.Element | null {
  const { list, round } = useSkills()
  const titleId = useId()
  if (list.kind !== 'ready' || round === null) return null
  return (
    <section className="skills-upload" aria-labelledby={titleId}>
      <h2 className="skills-upload__title" id={titleId}>
        {SKILL_TEXT['picker.importTitle']}
      </h2>
      <p className="skills-upload__lead">{SKILL_TEXT['picker.importLead']}</p>
      <StylePicker />
    </section>
  )
}
