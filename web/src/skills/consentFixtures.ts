/**
 * The mentor's consent, in the shape the backend card will serve.
 *
 * **Fixtures, not generated types.** The consent routes are not in the
 * contract yet (`consent.ts` names them), so these records are built here,
 * from `consent.ts`'s own interface, and are what the fake API answers with
 * and what a test changes to watch the gate open and shut. When the backend
 * card adds the routes, the fixtures stay: they are the answer's shape, and
 * the generated types should produce the same five fields.
 *
 * **Role labels only.** Every label here is a role pseudonym, the same
 * vocabulary the distillation's name rule holds. A fixture carrying a
 * person's name would be the leak the rule exists to prevent, in the one
 * place a test would happily copy it from.
 *
 * **The papers are arguments, not constants.** A record covers papers the
 * service names, and which papers those are belongs to the test that holds
 * the record against the checked set; a constant here would be a second
 * list of project ids that could drift from the fake's own.
 */

import type { ConsentRecord } from './consent'

/** A complete record: a mentor's consent for the papers the caller names. */
export function consentFixture(): ConsentRecord {
  return {
    record_id: 'consent-2026-12-13-01',
    role_label: 'mentor-lab',
    scope: 'style_distillation',
    date: '2026-12-13',
    recorded_by: 'Cairn Lab',
  }
}

/** A record whose label is a person's name: the refusal, in a fixture. */
export function namedConsentFixture(): ConsentRecord {
  return {
    record_id: 'consent-2026-12-13-02',
    role_label: 'Lin',
    scope: 'style_distillation',
    date: '2026-12-13',
    recorded_by: 'Cairn Lab',
  }
}

/** A record whose day is not a day: the refusal, in a fixture. */
export function undatedConsentFixture(): ConsentRecord {
  return {
    record_id: 'consent-2026-12-13-03',
    role_label: 'mentor-lab',
    scope: 'style_distillation',
    date: '2026-02-31',
    recorded_by: 'Cairn Lab',
  }
}
