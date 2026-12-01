import { readdirSync, readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { describe, expect, it } from 'vitest'

import { FakeApi } from './fakeApi'

/**
 * The fake's switches, and the rule they answer to.
 *
 * **Why this file exists.** The fake carries one switch per refusal it can
 * answer, and a switch that can never be true answers nothing: it is a
 * branch the suite never enters, and a reader counting the fake's refusals
 * would count refusals the fake never gives. Two such switches were found
 * and removed on 2026-12-01 (`refuseReview` and `refuseQualityWith`), and a
 * third (`applyInFlight`) was found by the measurement that removal
 * prompted — it gated a branch and could never be true either. That third
 * one was worse than dead: it made the fake's cancel answer the *opposite*
 * of the way the service answers it.
 *
 * **The rule is: a switch that gates a branch can be armed.** A switch is
 * armed when some test sets it, or when the fake's own handling of a
 * request sets it — a flag the fake plants because a request asked for it.
 * A switch that gates a branch and is never armed is dead code, and this
 * file holds that rule. A switch added to the fake and never used fails
 * here, on the day it is added, rather than sitting unnoticed until a
 * reader counts the fake's refusals and finds one too many.
 *
 * **Why the fake's source and not a list.** A list of the switches would be
 * a second thing to keep up to date, and a list that forgot a switch would
 * report the tree green while the switch it forgot went on being dead. The
 * source is the thing being watched, so it is what is read.
 */

/** Every file under a directory, recursively. */
function filesUnder(root: string): string[] {
  const found: string[] = []
  for (const entry of readdirSync(root, { withFileTypes: true })) {
    const path = join(root, entry.name)
    if (entry.isDirectory()) {
      found.push(...filesUnder(path))
    } else if (entry.isFile()) {
      found.push(path)
    }
  }
  return found
}

/** The directory the tests live in. */
function testRoot(): string {
  return dirname(fileURLToPath(import.meta.url))
}

/** The whole source tree, which is where the tests live. */
function sourceRoot(): string {
  return join(testRoot(), '..')
}

/**
 * The fake's fields that gate a branch of its own answering.
 *
 * **The gate is read from the source.** A field gates a branch when the
 * fake's own code branches on it: `if (this.x)`, `if (!this.x)`,
 * `this.x !== …`, or a `switch` on it. A field that is only counted, only
 * stored, or only read into a copy gates nothing — it is a counter or an
 * answer, not a switch.
 */
function gatingSwitches(source: string): string[] {
  const declared = source.matchAll(/^\s{2}([A-Za-z_][A-Za-z0-9_]*)\s*(?::[^=\n]+)?=/gm)
  const names = [...declared]
    .map((match) => match[1])
    .filter((name): name is string => name !== undefined)
  return names.filter((name) => {
    const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    const gates = [
      new RegExp(`if\\s*\\(\\s*this\\.${escaped}\\b`),
      new RegExp(`if\\s*\\(\\s*!\\s*this\\.${escaped}\\b`),
      new RegExp(`this\\.${escaped}\\s*!==`),
      new RegExp(`switch\\s*\\(\\s*this\\.${escaped}\\b`),
    ]
    return gates.some((pattern) => pattern.test(source))
  })
}

/** A field name, escaped for use in a regular expression. */
function escapeName(name: string): string {
  return name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

/**
 * Whether a switch can ever be true.
 *
 * **Two ways to arm a switch.** A test sets it on the fake — the switch is
 * a dial the suite turns. Or the fake's own handling of a request sets it —
 * a flag the fake plants because a request asked for it, which is how the
 * service's cancel flag works. A switch that is only ever *read* and *reset*
 * can never be true, so the branch it gates is unreachable.
 */
function isArmed(name: string, source: string, tests: string): boolean {
  const escaped = escapeName(name)
  // A test assigns it: `fake.name = …` or `fake.name: …`.
  const inTests = new RegExp(`\\.${escaped}\\s*(?:=[^=]|:[^\\s])`)
  if (inTests.test(tests)) {
    return true
  }
  // The fake's own body assigns it something that is not the off value. The
  // declaration line is excluded — that is the switch's default, not an
  // arming — and so is a reset to the off value, which consumes the flag
  // rather than raising it.
  const assignments = source.matchAll(new RegExp(`this\\.${escaped}\\s*=\\s*([^\\n;]+)`, 'g'))
  for (const assignment of assignments) {
    const value = (assignment[1] ?? '').trim()
    const line = source.slice(0, assignment.index)
    const isDeclaration = /\n\s{2}$/.test(line)
    if (isDeclaration) {
      continue
    }
    if (value !== 'false' && value !== 'null' && value !== 'undefined') {
      return true
    }
  }
  return false
}

/** The fake's source, as the tree holds it. */
function fakeSource(): string {
  return readFileSync(join(testRoot(), 'fakeApi.ts'), 'utf8')
}

/** Every test file in the tree, as one text. */
function everyTestSource(): string {
  return filesUnder(sourceRoot())
    .filter((path) => path.endsWith('.test.ts') || path.endsWith('.test.tsx'))
    .map((path) => readFileSync(path, 'utf8'))
    .join('\n')
}

describe("the fake's switches", () => {
  it('can all be armed', () => {
    const source = fakeSource()
    const tests = everyTestSource()
    const switches = gatingSwitches(source)

    // The fake must have switches to check; a rule that found none would
    // pass on a fake that had been emptied, which is the tree green over a
    // tree that no longer answers anything.
    expect(switches.length).toBeGreaterThan(0)

    const dead = switches.filter((name) => !isArmed(name, source, tests))

    // **A switch nobody can arm answers nothing.** It is a branch the suite
    // never enters, and a reader counting the fake's refusals would count
    // refusals the fake never gives.
    expect(
      dead,
      `the fake carries switches that no test and no request can arm: ${dead.join(', ')}. ` +
        'A switch that gates a branch has to be settable, or it is dead ' +
        'code — remove it, or use it.',
    ).toEqual([])
  })

  it('are the switches the fake can answer a refusal with', () => {
    // The named refusals are the ones the fake's own answering code branches
    // on, and they are the ones this rule watches. This test is the second
    // half of the rule: it says the rule is watching the switches that
    // exist, not a list that has drifted from the fake.
    const source = fakeSource()
    const switches = gatingSwitches(source)

    for (const name of [
      'refuseGrants',
      'refuseReport',
      'refuseAnalysis',
      'refuseIssueRecord',
      'refuseIssueMove',
      'refuseRulePublish',
      'refuseRuleRetract',
      'refuseWithArguments',
      'refuseWithSchema',
      'refuseSearch',
      'refusePptIngest',
      'refuseMeetingIngest',
      'suggestionOutcome',
      'serveLooseEdits',
      'qualityRefusal',
      'applyCancelled',
    ]) {
      expect(switches, `the fake should carry a switch named ${name}`).toContain(name)
    }
  })

  it('answers the delivery centre’s cancel the way the service does', async () => {
    // **The fake's cancel answers the way the service's does.** The service
    // accepts a cancellation whether a round is in flight or not — the flag
    // stands for the project until the next apply reaches its first
    // checkpoint — so a fake that refused a cancel with no round running
    // would answer a question the service answers the other way. The flag
    // that made it refuse was removed on 2026-12-01, and this is what
    // replaced it.
    const fake = new FakeApi()
    const cancel = await fake.fetch('/api/review/apply/cancel', {
      method: 'POST',
      body: JSON.stringify({ project_id: 'proj-lc-p4-cap', reason: 'cancelled' }),
    })

    expect(cancel.status).toBe(200)
    const answer = (await cancel.json()) as { accepted: boolean }
    expect(answer.accepted).toBe(true)

    // And the flag it planted is what the next apply meets: the round stops
    // with the service's own `apply_cancelled`, and the flag is spent, so
    // the round after that runs clean.
    const stopped = await fake.fetch('/api/review/apply', { method: 'POST', body: '{}' })
    expect(stopped.status).toBe(403)
    const refusal = (await stopped.json()) as { reason: string }
    expect(refusal.reason).toBe('apply_cancelled')

    const clean = await fake.fetch('/api/review/apply', { method: 'POST', body: '{}' })
    expect(clean.status).toBe(200)
  })

  it('answers the quality report’s refusals in the route’s own vocabulary', async () => {
    // **The route's three refusals, each by name.** A fake that answered
    // every question with the same green report would let a panel that
    // asked about the wrong round look right, so the refusals are the
    // route's own — and a switch that could not be armed would have left
    // them unreachable, which is what happened until 2026-12-01.
    const fake = new FakeApi()
    fake.qualityRefusal = 'artifact_not_found'

    const refused = await fake.fetch(
      '/api/review/quality?project_id=proj-lc-p4-cap&dossier_artifact_id=dossier-1',
    )
    expect(refused.status).toBe(403)
    const body = (await refused.json()) as { reason: string; message: string }
    expect(body.reason).toBe('artifact_not_found')
    expect(body.message).toContain('dossier-1')

    // The refusal is the dial, and the default answers rather than refuses.
    fake.qualityRefusal = null
    const answered = await fake.fetch(
      '/api/review/quality?project_id=proj-lc-p4-cap&dossier_artifact_id=dossier-1',
    )
    expect(answered.status).toBe(200)
  })
})
