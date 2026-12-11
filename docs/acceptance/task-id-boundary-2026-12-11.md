# The task id's boundary — 2026-12-11

**Status:** committed on `claude/angry-hodgkin-f143e1`; not pushed, no pull
request, no CI run.
**Date:** 2026-12-11.
**What it fixes:** `ApplicationContext.task_id` could be the workspace
configuration's **string**, while every approval row reads its task id back as
a **UUID**; `Approval.refusal_reason` then compared `str != UUID` and refused
every stored approval with `task_scope_mismatch` before a request was sent.
**Witness:**
`tests/test_cli_evidence_writer.py::test_a_stored_approval_is_spent_through_a_context_bound_from_the_config`,
and
`tests/test_cli_workspace_refusals.py::test_a_task_id_that_is_not_a_uuid7_is_refused_by_the_binding`.

## 1. The defect, measured

`TaskId` is a `NewType` over a runtime-validated UUID type
(`src/labcairn/core/ids.py`). The `NewType` call is the identity function at
run time: `TaskId("…")` is the string it was handed, and
`TaskId(uuid.UUID("…"))` is the UUID. The distinct type is enforced by the
type checker, and by Pydantic wherever a field is declared `TaskId` — but a
plain function boundary converts nothing.

The CLI's context path is one of those boundaries. `application_context`
hands its `task_id` to `bind_workspace`, which passed it to `Workspace.bind`
unchanged. A caller that had only the workspace configuration —
`WorkspaceConfig.current_task`, a `str` — produced a context whose
`task_id` was that string. The approval ledger reads its rows back through
`Approval`, whose `task_id` field is a `TaskId`, so the row's value is a
`UUID`; `Approval.refusal_reason` (`src/labcairn/runtime/operation.py`)
compares the two, and `str != UUID` sent every stored approval to
`ApprovalRefusal.TASK_SCOPE_MISMATCH` before the capability, the arguments
digest or the policy were looked at.

A scratch script driving the layer through a CLI-built workspace context
reproduced it: the request and the grant succeed — the `Approval` model
coerces the string on construction, and the row round-trips as a UUID — and
the consume refuses:

```
config.current_task: '01a2647b-a1c7-7dce-936f-f589e13358aa' str
context.task_id: '01a2647b-a1c7-7dce-936f-f589e13358aa' str
requested: pending
granted: granted UUID
REFUSED: approval_refused | application refused (approval_refused): the
approval does not cover this request: task_scope_mismatch. approval refused:
task_scope_mismatch
```

(The line break above is the record's; the program printed one line. Exit
status 1.)

**Why it mattered beyond one script.** A real-model suggestion run driven
through such a context could not spend any approval it was granted, so the
failure predated and was independent of the desk-suggestion change; the
verification of that change worked around it by binding the task id as a
UUID, and the workaround is now unnecessary.

## 2. The fix

`src/labcairn/core/ids.py` gains `parse_task_id(value)`, the one public
parse: `TaskId(_validate_uuid7(value))` — a UUID or its string spelling,
refused unless it is a UUIDv7. `src/labcairn/cli/workspace.py`'s
`bind_workspace` calls it before `Workspace.bind`, so the workspace's
`task_id` — and therefore `ApplicationContext.task_id` — is always the
record's form. Both `bind_workspace` and `application_context` accept
`TaskId | str`: the string form is what the configuration holds, and it is
parsed once at this boundary. A malformed id raises the module's own
`WorkspaceSetupError` rather than binding a context whose id no approval can
match.

The parse refusal is a new `WorkspaceSetupError` site, and
`tests/test_cli_workspace_refusals.py` counts the CLI's sites: the ledger's
`REFUSAL_SITE_COUNT` moved from 19 to 20, and the new site is watched by
`test_a_task_id_that_is_not_a_uuid7_is_refused_by_the_binding`. The existing
binding witness quotes the complete run `could not be bound: `, so the two
sites in `bind_workspace` remain told apart by the text they write.

**The merge with `origin/main` added a second enumeration, and it asked for
one more reconciliation.** `tests/test_cli_refusal_enumeration.py` (from
`origin/main`'s `9147760c`) pairs a refusal with a witness by an **owned
phrase** — a run of the refusal's literal text that no other refusal's
message contains. The parse refusal shares the binding refusal's opening
words, so that shared prefix became unowned; the binding witness then quoted
its refusal only up to the colon, which matched no owned run, and the
binding refusal lost its witness — four enumeration witnesses went red on
PR #272. The witness now quotes the complete run `could not be bound: ` —
the trailing space is part of the sentence, which continues with the failure
it caught — so the two sites keep one witness each and the site count stays
20. Measured on the merged tree: the enumeration and the refusal ledger
together pass 41 tests, exit 0.

`tests/test_cli_evidence_writer.py` gains the behavioural witness: it builds
the context the way the CLI builds it, hands it `config.current_task`'s own
string (not a parsed copy), asks for an approval, grants it and spends it.
The spend succeeds, and the context's id equals the parsed UUID.

## 3. The mutation check

The witness was measured against the pre-fix binding, not only against the
fix. Replacing `task_id=bound_task_id` with `task_id=task_id` in
`bind_workspace` — the old, unparsed binding — turned the witness red for
the property:

```
FAILED tests/test_cli_evidence_writer.py::test_a_stored_approval_is_spent_through_a_context_bound_from_the_config
labcairn.application.refusal.ApplicationRefusedError: application refused
(approval_refused): the approval does not cover this request:
task_scope_mismatch. approval refused: task_scope_mismatch
1 failed
```

Exit status 1. The binding was restored immediately afterwards and the
witness is green again (section 4).

## 4. What was run

All commands ran from the branch's own worktrees, each from its own
`uv sync` virtual environment: the measurements before the merge on
`E:\LabCairn\.claude\worktrees\angry-hodgkin-f143e1`, and those on the
merged tree (`6fe07fdd`) on
`E:\LabCairn\.claude\worktrees\loving-jemison-d032c4`. `TEMP` and `TMP`
were set to the project's documented temp directory
`E:/labcairn-local/tmp`, and **each run was given its own fresh
`--basetemp` beneath it** (the base temp directories are not named
individually here; two runs never shared one).

| command | result | exit |
|---|---|---|
| `pytest tests/test_cli_evidence_writer.py::test_a_stored_approval_is_spent_through_a_context_bound_from_the_config -q` | 1 passed, with the fix | 0 |
| the same test, with the pre-fix binding restored | 1 failed, `task_scope_mismatch` | 1 |
| `pytest tests/test_cli_evidence_writer.py tests/test_cli_workspace_refusals.py tests/test_cli_confirmation_guidance.py tests/test_cli.py -q` | 82 passed, after the refusal-ledger update | 0 |
| `pytest tests/test_cli_init_doctor.py tests/test_cli_suggest.py tests/test_approval_binding.py tests/test_application_approvals.py tests/test_api.py tests/test_smoke_path.py -q` | 183 passed, 1 skipped (POSIX permission bits on Windows) | 0 |
| `pytest tests/test_external_path_references.py tests/test_status_consistency.py tests/test_chinese_totals_pin.py tests/test_outsider_path.py -q` | 913 passed, after two moved anchors were updated | 0 |
| `pytest tests/test_ci_shard_coverage.py -q` (on the committed tree) | 56 passed; the anchor's slack rule asks for no re-measurement | 0 |
| `pytest tests/test_cli_refusal_enumeration.py tests/test_cli_workspace_refusals.py -q` (merged tree, `6fe07fdd`) | 41 passed, after the binding witness quoted the complete run | 0 |
| `pytest tests/test_cli_evidence_writer.py tests/test_cli.py tests/test_cli_confirmation_guidance.py tests/test_cli_init_doctor.py tests/test_cli_suggest.py tests/test_cli_path_refused_catch.py tests/test_cli_parameters.py tests/test_cli_unknown_field_refusal.py -q` (merged tree) | 133 passed | 0 |
| `pytest tests/test_approval_binding.py tests/test_application_approvals.py tests/test_smoke_path.py tests/test_status_consistency.py tests/test_external_path_references.py tests/test_chinese_totals_pin.py tests/test_ci_shard_coverage.py -q` (merged tree) | 992 passed | 0 |
| `ruff check` and `ruff format --check` on the four changed Python files | clean | 0 |
| `mypy --strict` on the four changed Python files | clean | 0 |

Two reds on the way to that table are the tree's own mechanisms doing their
jobs, and both were closed rather than excused:

* **The refusal ledger counted the new site.** Its first run of the CLI batch
  failed `test_every_refusal_site_in_the_cli_is_watched` — 20 sites against
  the recorded 19 — and the remedy is section 2's ledger entry and witness.
* **The status witness caught the moved line.** The docstring added to
  `bind_workspace` moved `ledger=StoredApprovalLedger(session),` from line 694
  to line 714, and two documents cite it by line
  (`docs/plans/LC-P2-02-task-breakdown.md`,
  `docs/plans/PHASE_2-work-orders-draft.md`). The anchor check reported both
  pointers with the words' new line; both citations were updated to `:714`,
  and the file's 878 tests were green on the rerun.

**The shard-cost anchor was measured, and it asks for nothing.** The change
edits `src/` and `tests/`, so `tests/test_ci_shard_coverage.py` was run on
the committed tree, not only in the working copy: **56 passed, exit 0**.
The witness does not demand a re-measurement for every change under those
trees; it demands one only for a changed file whose cost exceeds the
partition's slack — or, when the partition is structurally outside its
limit, for the bottleneck file itself. A cheap file cannot unbalance a shard
however much its own cost moves, and these files are below that bar on both
platforms. If a later change or the main window's tree makes the anchor name
one of them, the remedy is the runner-measured rebalance:

```
python .github/remeasure_shards.py <run-id>
```

## 5. What was not run

- **No CI run, no push and no pull request** — by the standing rules for
  this work.
- **No full-suite run.** The suites above are the affected surfaces (the
  CLI's context path, approvals, the API's task selection and the smoke
  path); the whole suite was not measured, and no wall-clock claim is made.
- **No shard re-measurement.** None was owed as measured: the anchor's
  slack rule clears these files, and `test_ci_shard_coverage.py` was green
  on the committed tree. If the main window's push changes that reading,
  the remedy is section 4's command.