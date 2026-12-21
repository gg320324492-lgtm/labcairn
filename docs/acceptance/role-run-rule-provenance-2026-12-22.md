# A successful role run records the rule id it used

**Date:** 2026-12-22.
**Tree:** `main` at `6a98990edfd5b7decacbd10717bfd6ee63c19d5d` plus this
change.
**Status:** local evidence only. No push, no pull request, no CI run, no
merge.
**Store:** the test stores built by `tests/test_roles_run.py`; no external
store was read or written.

**The gap, as measured on 2026-12-21.** A rule statement reached a model
prompt through the role loop: `_the_prompt` in
`src/labcairn/application/roles_run.py:1171-1205` appended the rule's
statement and counterexamples when a request named `rule_id`, and the prompt
was handed to the provider invocation at `roles_run.py:751`. But a successful
run left no rule identity in the store:

- `_asked_for_request` (`roles_run.py:522-540`) put `"rule": rule_id` in the
  mapping it returns, and that mapping's only consumer was
  `records.record_refusal` from the refusal path
  (`roles_run.py:611-617`, with `asked_for` at `:615`). Refusals recorded the
  rule; successes did not.
- In `src/labcairn/application/records.py`, `asked_for` appeared only in
  `record_refusal` (`:652`, `:674`, `:683`). The success writer
  `record_completed_stage` (`:378`) took output hashes and had no field for a
  rule.
- `_the_use` (`roles_run.py:1256`) built `ModelRequestArgs(provider, model,
  path, excerpts, purpose)` with no rule id, and `ApprovalRow`
  (`src/labcairn/db/models.py:454-472`) stored `args_digest`, not the
  arguments.
- `ModelExchangePayload` (class at
  `src/labcairn/runtime/model_exchange.py:28-49`, registered at `:56`)
  carried provider, model, destination, exchanges, credential fingerprint and
  cost, and no rule id. It is emitted only when a model call is made, so a
  successful run whose judgements were all supplied wrote no exchange at all.
- The only role table was `agent_role_specs`
  (`src/labcairn/db/models.py:3536`). No table stored a guidance card;
  `rule_refs` (`roles_run.py:1445`, `src/labcairn/roles/guidance.py:336`)
  lived on the in-memory card and the wire response only.

One measured line was slightly off: the card named `ModelExchangePayload` at
`model_exchange.py:27-49`, while the class begins at `:28` (line 27 is
blank). The substance of every other measured line held.

**The mechanism chosen.** A new annotation event, `role_run_recorded`, on the
task's existing event log. Its payload is
:class:`~labcairn.runtime.event.RoleRunRecordedPayload`:

- `project_id`: the project whose chain was read;
- `roles`: the role ids the request named;
- `rule_id`: the rule id the run used, or `None` when the request named none.

The payload schema is registered in `src/labcairn/runtime/event.py`
(`RoleRunRecordedPayload` at `:434`, registered at `:453`), and the writer is
`records.record_role_run` (`src/labcairn/application/records.py:545`),
called by `run_role_run` only after `_run_role_run` returns successfully
(`src/labcairn/application/roles_run.py:698`). The refusal path is unchanged.

**Why an event and not a column or a table.** A role run whose judgements are
all supplied writes no operation or approval row and no model exchange, so
there was no existing row to carry the column for that success path, and
attaching a role-specific column to the approval or exchange would have been
about consent or transport rather than the run's rule. The task event log is
the store's existing provenance record; a new event type adds one payload
schema and one migration that rebuilds the closed vocabulary constraints, and
no table. The event is an annotation (no run, stage, operation or transition)
because a supplied-judgement run is not an attempt on a run.

**The value is the id, never the statement.** `rule_id` is the id string;
the payload has no field for the rule statement or counterexamples. The
handler refuses an empty string (`min_length=1`), so absence is the explicit
JSON `null` of `rule_id: None`, never `""`. The vocabulary grew from 34 to
35 event types; revision `0047` rebuilds the four `events` CHECK constraints
with `role_run_recorded` in the all-types set and in the three "must not"
sets (no run, no operation context, no transition). The two witnesses that
pinned the old count were re-measured: `tests/test_store_events.py` now
expects 35, and `tests/test_pilot_workspace_migration_rehearsal.py` expects
35 at head and two added types from `0034` to head, while the 2026-11-27
record's "34 types now" remains true of revision `0035`.

**What the rows now make readable.** Filtering a task's events by type
`role_run_recorded` and reading `payload.rule_id` tells a with-rule run
(`rule_id` equal to the rule's id) from a without-rule run (`rule_id` null)
without inferring the arm from prompt text. A refusal still carries
`asked_for.rule` in its existing `refusal_recorded` event, and a refused run
does not emit `role_run_recorded`.

**Witnesses, and the mutations they were checked against.**

| witness | property | mutation that turned it red |
|---|---|---|
| `test_a_successful_run_records_the_rule_id_it_used` | a successful with-rule run leaves one `role_run_recorded` event whose `rule_id` is the rule id | the call to `record_role_run` passed `rule_id=None` for every run; the witness failed asserting the recorded id equals the loop's `rule_id` |
| `test_a_successful_run_without_a_rule_records_the_absence` | a successful without-rule run leaves `rule_id: None`, and an empty string is refused by the schema | the writer passed `""` when `rule_id` was `None`; the schema's `min_length=1` refused the write and the witness failed with `string_too_short` |
| `test_the_recorded_rule_is_the_id_and_not_the_statement` | the recorded value is the id; the rule statement and counterexample text are absent from the payload | the call passed `ticket.rule_citation.statement` instead of the id; the witness failed seeing the statement in the payload |
| `test_a_refused_run_still_records_the_rule_in_its_refusal` | a refusal still records `asked_for.rule`, and emits no `role_run_recorded` | `_asked_for_request` stopped adding `"rule"`; the witness failed with `KeyError: 'rule'` |

All four live in `tests/test_roles_run.py`. Each was first run green on the
finished tree and then made to fail by a mutation of the property it watches;
the mutated files were restored after each run and the tree was left clean.
