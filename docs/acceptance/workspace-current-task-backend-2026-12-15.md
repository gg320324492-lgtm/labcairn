# The workspace's current task, backend: the column, the read and the selection

**Written:** 2026-12-15.
**Kind:** an acceptance record for the backend card that closes the gap the
frontend binding recorded
(`docs/acceptance/workspace-binding-frontend-2026-12-15.md`, §3 and §5).
**Design it answers:** `docs/design/multi-project-home-and-workspace-binding-2026-12-14.md`
§4.4 (a workspace row names its current task, nullable) and §6.2 item 1
(the column is created nullable).
**Pairs with:** `docs/acceptance/workspace-binding-frontend-2026-12-15.md`
(the frame that reads the field) and
`docs/acceptance/multi-project-home-workspace-backend-2026-12-15.md`
(the row, the read and the project key this card extends).

This record names ids, paths and counts. It carries no conversation, no
material, and no sentence the product draws in a language other than English.

---

## 1. What landed

| surface | what it now is | where |
|---|---|---|
| the schema | `workspaces.current_task_id TEXT NULL`; no backfill, so every row written before this revision names no task | migration `0046_workspace_current_task.py`; `src/labcairn/db/models.py` (`WorkspaceRow.current_task_id`) |
| the read | `GET /workspaces` carries `current_task_id` per row — the row's value, or `null` | `src/labcairn/application/workspaces.py` (`WorkspaceListed`, `list_workspaces`) |
| the write | `POST /task/select` points one row at the task the selection bound the service to, after the selection succeeded | `src/labcairn/api/routes.py` (`post_task_select`), `src/labcairn/application/workspaces.py` (`resolve_selection_workspace`, `record_current_task`) |
| the request | the select body may name the workspace (`workspace_id`, optional); still no route selects a workspace | `src/labcairn/api/contracts.py` (`TaskSelectBody`) |
| the generated contract | `WorkspaceListed.current_task_id?: string \| null` and `TaskSelectBody.workspace_id?: string \| null` | `web/src/api/generated.ts`, regenerated with `python -m labcairn.api.typescript` |

**The scoped reads are unchanged.** `/workspaces/{id}/projects/cards`,
`/projects` and `/conversations` answer project and conversation shapes, not
workspace rows, and design §4.2 does not give them a current task. The field
is served where the row is served.

**No route selects a workspace, and this card does not add one.** The
service keeps the root it was started with. `workspace_id` in the select body
says which row records the selection; it does not re-bind the service's
workspace or its directory. `docs/THREAT-MODEL.md` §6.3 carries the dated
sentence that says so.

---

## 2. How a selection is recorded

The service holds one binding, and the store may hold several workspace rows.
Three rules decide which row a successful selection writes:

1. **A selection that names a workspace writes that row.** The id is resolved
   from this store through `require_workspace` before anything moves: an id
   no row carries — including another organization's — is refused as
   `workspace_not_found`, the binding stays where it was, and no row is
   written.
2. **A selection that names none writes the workspace the service was
   started in** — the default row, whose directory is the legacy `workspace`
   root (design §6.3; the oldest row when a hand-built store has no legacy
   row) — *unless* a row already names the task.
3. **A task some other row already names is left where it is.** The
   workbench selects a workspace's task only after reading it from that
   workspace's row, so writing the default row there would make two rows
   claim one task and the home would later open the wrong workspace's frame.
   The row that named the task is the answer.

**The order is the property.** Resolution happens before the selector runs,
so a refused workspace cannot leave the hosted `current-task` file or the
in-process binding moved while the row write failed. A task the store does
not hold is still refused by the selector, and the row is written only after
that refusal did not happen.

**A workspace with no task is a workspace whose revision work has not
started.** New rows and every row that predates revision 0046 answer `null`;
nothing invents a task for them.

---

## 3. What was measured

All commands were run in the worktree at this card's revision, on 2026-12-15,
with `TEMP`/`TMP` at `E:\labcairn-local\tmp` and a `--basetemp` outside the
repository.

| command | result |
|---|---|
| `pytest tests/test_workspaces.py` | 15 passed |
| `pytest tests/test_api.py tests/test_store_migrations.py tests/test_threat_model.py tests/test_application_layer.py` | 289 passed, 1 skipped (POSIX permission bits) |
| `ruff check .` | clean |
| `ruff format --check .` | clean |
| `mypy --strict src tests migrations` | no issues in 657 source files |
| `python -m labcairn.api.typescript web/src/api/generated.ts` | regenerated; two additive optional fields |

The witnesses are in `tests/test_workspaces.py`; the module's table names
each one. Every claim below went red under a mutation, and the mutation was
reverted before the next run:

| the claim | the mutation that reddens it | what reddened |
|---|---|---|
| the read serves the row's value | `current_task_id=None` in `list_workspaces` | the named-selection and default-selection witnesses |
| a named workspace is the row that is written | `resolve_selection_workspace` ignores `workspace_id` | the named-selection witness, and both refusal witnesses |
| a successful selection writes a row | drop the assignment in `record_current_task` | the named-selection and default-selection witnesses |
| a refusal moves neither the binding nor a row | resolve the workspace *after* the hosted selection | the refusal witness (the pointer had already moved to the second task) |
| an unnamed selection does not make a second row claim the task | drop the already-named short circuit | the already-named witness (the default row was written) |

**One fixture changed with the code.** `tests/hosted_support.py` seeded its
labeled workspaces with the legacy root directory, which would have made two
rows look like the store's default. It now records a managed
`workspaces/<label>` directory, the way `create_workspace` does.

---

## 4. What was not verified, and what is left

- **The frontend does not send `workspace_id` yet.** The workbench posts
  only the task (design §4.4's frame, unchanged by this card). Its calls
  therefore take rule 2 or rule 3: a task some row already names stays on
  that row, and a task no row names lands on the service's own workspace.
  Sending the open workspace is a one-argument change in
  `web/src/app/Workbench.tsx` and is the next frontend step; until then the
  field is real on every row a caller deliberately names, and the workbench's
  own selection remains consistent without naming one.
- **No live request exercised the field from the browser.** The witnesses
  go through the FastAPI test client against a hosted app with two real
  organizations; no packaged window, browser or shell was opened.
- **Full per-workspace binding is still design §4.4's later step.** The
  service still binds one task in one root; the row records the selection
  and the home reads it, but a request still does not resolve
  organization → workspace (from the path or a header) → that workspace's
  root → its current task. The threat model's "no route selects a
  workspace" stands, and nothing here narrows a store-wide read to a
  workspace's task.
- **The shard costs were not re-measured in this card.** `tests/` changed,
  so the shard-cost witness may ask for `python .github/remeasure_shards.py
  <run-id>` from this card's first CI run; the acceptance of the run is
  where that number comes from, not this table.
- **No CI run had seen this work when the record was written.** The numbers
  above are local measurements, and the pull request's checks are the first
  reading taken on a runner.

---

## 5. What the frontend now gets

`GET /workspaces` answers `current_task_id` from the row. The frame compares
it with the task the service reports it is bound to; when the two differ it
posts `POST /task/select` with that task, and the row remains the workspace's
own memory of its revision work. A workspace that names no task answers
`null`, which is the design's answer for a workspace whose revision work has
not started — the frame leaves the binding as it is.

The field is no longer a fixture-only shape. `web/src/skills/api.ts` already
declares it optional; `web/src/api/generated.ts` now carries it as the
service's model does.
