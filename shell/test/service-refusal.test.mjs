/**
 * The supervisor's readable refusal: what the service said when it would not start.
 *
 * **The property.** `labcairn serve --json` writes a refusal as one JSON line
 * on stdout: `{"reason": "...", "message": "..."}`. The supervisor used to
 * report only that the child exited before it reported, followed by the raw
 * output tail, so the shell's strip showed a wall of JSON instead of the
 * service's own sentence. The supervisor now reads the refusal out of the
 * drained output and puts its reason and message in the error.
 *
 * **Why the spawn arm is here.** A parser tested only on a string could be
 * right while the supervisor never called it. The second test starts a child
 * that prints a refusal and exits, through the supervisor's real spawn path,
 * and reads the error the shell would show.
 */

import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import test from 'node:test'

import { ServiceSupervisor, refusalFromOutput } from '../src/service-supervisor.mjs'

test('reads the refusal out of the child output', () => {
  const output = [
    'some earlier line',
    '{"reason":"workspace_migration_failed","message":"the database could not be upgraded"}',
    '',
  ].join('\n')
  assert.deepEqual(refusalFromOutput(output), {
    reason: 'workspace_migration_failed',
    message: 'the database could not be upgraded',
  })
})

test('ignores lines that are not a refusal', () => {
  assert.equal(refusalFromOutput('not json\n{"reason":"only_reason"}\n'), null)
  assert.equal(refusalFromOutput('{"reason":"x","message":"y"} trailing'), null)
  assert.equal(refusalFromOutput(''), null)
})

test('a child that prints a refusal and exits reports the service’s own words', async () => {
  const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'labcairn-refusal-'))
  try {
    const supervisor = new ServiceSupervisor({
      command: process.execPath,
      cwd: scratch,
      logPath: path.join(scratch, 'service.log'),
    })
    const refusal = {
      reason: 'workspace_migration_failed',
      message: 'the workspace database could not be upgraded from revision 0042',
    }
    await assert.rejects(
      supervisor.start({
        workspace: scratch,
        commandOverride: process.execPath,
        argsOverride: [
          '-e',
          `process.stdout.write(${JSON.stringify(JSON.stringify(refusal) + '\n')}); process.exit(3)`,
        ],
      }),
      (error) => {
        assert.match(error.message, /it refused \(workspace_migration_failed\)/)
        assert.match(error.message, /could not be upgraded from revision 0042/)
        return true
      },
    )
  } finally {
    fs.rmSync(scratch, { recursive: true, force: true })
  }
})
