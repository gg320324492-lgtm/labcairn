/**
 * Project selection: the tasks in this workspace, the one the service is
 * bound to, and the way to move the binding.
 *
 * **The service answers about one task at a time.** `GET /health` names it,
 * and the routes below it answer about that task and no other. Until the
 * selection route existed the workbench could only show that a workspace
 * held more than one task; now it offers the switch, and the switch is a
 * request rather than a page decision.
 *
 * **The page does not decide the selection.** Choosing a task POSTs to the
 * service, and the service's answer — the same `Health` every other read
 * sees — is what the page then reads. A view that marked a task selected
 * before the service agreed would be a second source of truth about which
 * task the work is about, which is the spelling this workbench exists to
 * avoid.
 *
 * **The switch is disabled while one is in flight**, for the same reason
 * every other button is: a second click would be a second selection, and the
 * two could land in either order.
 *
 * **A row carries what the service said about a manuscript it is not bound
 * to, and nothing else.** The round's opinions belong to the open
 * manuscript; the service names no opinions for a task that is not the bound
 * one, so a row does not claim a count, a verdict or a progress bar it was
 * never told. Opening a manuscript is what turns it into the card.
 */

import type { JSX } from 'react'

import type { Health, Task } from '../api/generated'
import { TEXT } from '../app/strings'
import type { ApiRead } from '../app/useWorkbench'
import { Panel } from './Panel'
import { lastChanged } from './taskChanged'

interface ProjectsViewProps {
  /** What the service is, and where it listens. */
  readonly health: ApiRead<Health>
  /** Every task in this workspace's store. */
  readonly tasks: ApiRead<Task[]>
  /** Ask the service to bind itself to another task. */
  readonly onSelect: (taskId: string) => void
  /** Whether a selection is on its way to the service. */
  readonly selecting: boolean
}

export function ProjectsView({
  health,
  tasks,
  onSelect,
  selecting,
}: ProjectsViewProps): JSX.Element {
  const bound = health.data?.task_id ?? null
  return (
    <Panel title={TEXT.manuscripts.others} read={tasks}>
      {(data) => {
        const others = data.filter((task) => task.task_id !== undefined && task.task_id !== bound)
        if (others.length === 0) {
          return <p className="manuscripts__none">{TEXT.manuscripts.noneOthers}</p>
        }
        return (
          <ul className="manuscripts__rows">
            {others.map((task) => {
              const taskId = task.task_id ?? ''
              const changed = lastChanged(task)
              return (
                <li className="manuscripts__row" key={taskId}>
                  <span className="manuscripts__row-name">{task.display_title ?? task.title}</span>
                  {changed !== null ? (
                    <span className="manuscripts__row-meta">
                      {TEXT.manuscripts.lastChanged(changed)}
                    </span>
                  ) : null}
                  <button
                    className="button"
                    type="button"
                    disabled={selecting}
                    onClick={() => {
                      onSelect(taskId)
                    }}
                  >
                    {TEXT.manuscripts.open}
                  </button>
                </li>
              )
            })}
          </ul>
        )
      }}
    </Panel>
  )
}
