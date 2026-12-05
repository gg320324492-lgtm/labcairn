/**
 * When a task last changed, as the service recorded it.
 *
 * The service's timestamp is shown as the day it names, with no timezone
 * shift and no reformatting: the string the service sent is the record, and
 * a page that re-derived the day in the reader's own timezone could show a
 * different one.
 */

import type { Task } from '../api/generated'

/** The day a task last changed, or nothing when the service recorded none. */
export function lastChanged(task: Task): string | null {
  const stamp = task.updated_at ?? task.created_at
  return stamp === undefined || stamp === '' ? null : stamp.slice(0, 10)
}
