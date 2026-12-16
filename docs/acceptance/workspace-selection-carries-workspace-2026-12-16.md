# The selection carries the workspace it was read from

**Written:** 2026-12-16.
**Kind:** an acceptance record for the frontend card that closes the first
follow-up of `docs/acceptance/workspace-current-task-backend-2026-12-15.md`
§4 (*"The frontend does not send `workspace_id` yet"*).
**Design it answers:** `docs/design/multi-project-home-and-workspace-binding-2026-12-14.md`
§4.4 (the workspace row names its current task; `POST /task/select` records
the selection on a named workspace row).
**Scope:** the frontend only. **No backend code and no generated contract
were changed:** `TaskSelectBody.workspace_id?: string | null` was already in
`web/src/api/generated.ts`.

This record names ids, paths and counts. It carries no conversation, no
material, and no sentence the product draws in a language other than English.

---

## 1. What changed

**Entering a project from a workspace names that workspace in the
selection** (`web/src/app/Workbench.tsx`). `onSelectTask` accepts an optional
`workspaceId`, and `onEnterProject` passes the card's own `workspace_id` —
the workspace whose row the current task was read from. The frame's
`POST /task/select` body is therefore
`{ task_id, workspace_id: card.workspace_id }` when the workspace names a
current task different from the bound one. A card opened from workspace B
selects B's task and records it on B's row; entering from ws-second while
the home has ws-core open names ws-second, never the home's open workspace.

**No workspace open keeps the old body** (`web/src/api/paths.ts`).
`taskSelectBody(taskId, workspaceId?)` includes `workspace_id` only when the
second argument is a non-empty string. A selection with no workspace — the
top bar's manual task switch, which calls `onSelectTask(taskId)` with the
default `null` — posts `{ task_id }` exactly as before. The revision frame
binding, the scoped reads and the hash/query workspace parameter
(`#/?workspace=<id>`, `#/import?workspace=<id>`) are untouched.

**The fake matches the service's rules** (`web/src/test/fakeApi.ts`). A
named workspace is resolved from `state.workspaces` before the task lookup;
an id no row carries is refused `403 workspace_not_found` with no binding
moved and no row written. On success the named row's `current_task_id` is
set to the selected task.

---

## 2. What was measured

All of this is a local measurement on the development machine on 2026-12-16,
in the worktree `sad-tereshkova-6aeec9` over `f327de2d`, merged with
`origin/main` through `00c416b9` before the final re-measurement.

| command | result |
|---|---|
| `pnpm --dir web test` | 68 files, 742 tests passed |
| `pnpm --dir web typecheck` | exit 0 |
| `pnpm --dir web lint` | 0 errors (the standing 12 `react-refresh` warnings remain) |
| `pnpm --dir web format:check` | clean |
| `pnpm --dir web build` | built; `third-party-notices` in order |
| `pytest tests/test_status_consistency.py tests/test_chinese_totals_pin.py tests/test_chinese_run_classes.py tests/test_no_reference_leakage.py -q` | 1092 passed |

**No Han accounting pin moved.** No Chinese literal was added or changed
under `web/src`; the three registries keep their values and the guards above
pass unchanged.

**Four ui-spec anchors were repaired** in
`docs/design/ui-spec-2026-12-05.md` §7.9 because the edits shifted source
lines: `Workbench.tsx:515` → `:518`, `Workbench.tsx:565` → `:568`,
`fakeApi.ts:2807` → `:2836`, and `paths.ts:602` → `:615`.

---

## 3. The witnesses, and the mutations they survive

`web/src/app/HomeProjects.test.tsx` holds three witnesses under *a card's way
in*, and `web/src/api/paths.test.ts` holds one under *the selection body*:

| witness | what it asserts |
|---|---|
| `binds the revision frame to the current task its workspace names` (updated) | entering ws-core's card posts `{ task_id: 'task-ws-core', workspace_id: 'ws-core' }` and the binding moves to that task |
| `names the card’s own workspace rather than the home’s open one` (new) | with ws-core open and a ws-second card entered, the body names `workspace_id: 'ws-second'` |
| `shows the refusal and leaves the binding alone when the named workspace is unknown` (new) | after the list goes stale, the post names ws-core, the service's `workspace_not_found` sentence is drawn, and `health.task_id` stays `TASK_ID` |
| `carries workspace_id only when a workspace names the selection` (new) | `taskSelectBody` includes the field for a non-empty id and omits it for absent, `null` and `''` |

The existing `web/src/app/workbench.test.tsx` case `moves the service binding,
and then shows the task the service named` keeps asserting the exact
no-workspace body `{"task_id":…}` for the top-bar switcher.

Each mutation was applied to the working tree, the named witness was run,
went red, and the mutation was reverted before the next one:

| mutation | witnesses that went red |
|---|---|
| `onEnterProject` calls `onSelectTask(currentTask)` without the workspace | all three HomeProjects witnesses (3 failed) |
| `taskSelectBody` always returns `workspace_id: workspaceId ?? null` | paths body witness and the workbench top-bar selection witness (2 failed) |
| `onEnterProject` passes `openWorkspace` instead of `card.workspace_id` | all three HomeProjects witnesses (3 failed) |
| the `onSelectTask` refusal callback swallows the error | the unknown-workspace witness and the two existing workbench refusal witnesses (3 failed) |

The hash/query workspace parameter witnesses in
`web/src/app/workspaceAddress.test.tsx` were run unchanged and passed.

---

## 4. What was not verified, and what is left

- **No live request exercised the field from a browser or shell.** The
  witnesses run against the API fake at the network boundary; the backend's
  own witnesses for a named selection and both refusals are in
  `tests/test_workspaces.py`. No packaged window or real service was opened.
- **Full per-workspace binding by path or header is still the later design
  step.** Design §4.4 (option A1) has the API select a workspace by path or
  header and resolve it from the store; this card only adds the optional
  `workspace_id` body field already served by `POST /task/select`. No route
  selects a workspace, the service keeps the root it was started with, and
  scoped reads are still chosen by the frontend's path helpers.
- **The import screen's own binding is still later.** A project with no
  round carries its workspace in the address (`#/import?workspace=…`) and
  posts no selection; the import screen does not yet send workspace-scoped
  writes.
- **The full Python suite was not run.** Only the anchor and Han/leakage
  guard modules were run; no Python source changed.
