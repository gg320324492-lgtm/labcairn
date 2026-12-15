# The open workspace as an address, and the import handoff

**Written:** 2026-12-15.
**Kind:** an acceptance record for the frontend card that closes §3's items 2
and 3 of `docs/acceptance/workspace-binding-frontend-2026-12-15.md`.
**Design it answers:** `docs/design/multi-project-home-and-workspace-binding-2026-12-14.md`
§4.1 (the workspace is named in the address) and §5 (the home's
multi-project structure; a stale workspace id lands on the default).
**Scope:** the frontend only. **No backend route was changed**, and the
optional per-workspace `current_task_id` read is left to its own card (§4).

This record names ids, paths and counts. It carries no conversation, no
material, and no sentence the product draws in a language other than English.

---

## 1. What changed

**The selected workspace is in the hash, not only in frame state**
(`web/src/app/router.ts`, `web/src/app/Workbench.tsx`). The home's address is
`#/` and `#/?workspace=<id>`; any screen's address takes the same query
(`#/import?workspace=<id>`). `screenFromHash` and `learningViewFromHash` read
the route before the `?`, so a workspace never turns a screen into a stale
hash. `navigate(screen, workspaceId?)` writes the suffix, `useWorkspace()`
reads it again on every hash change, and the frame holds no copy of the
selection. A reload, a bookmark, the back button and a hand-off all land on
the same workspace.

**The new-project button carries the open workspace into the import screen**
(`web/src/app/Workbench.tsx`). `onOpenScreen` appends the open workspace for
every screen but the multi-source learning workspace, which is a workspace of
its own. A project with no round is the other way into the import screen, and
that click now names the card's own `workspace_id` rather than whatever the
home had open; the rail's project link carries the same address in its
`href`, so a middle click lands the same way.

**A stale id lands on the organization's default**
(`web/src/skills/api.ts::resolveWorkspaceId`, used by `HomeRail`,
`HomeProjects` and `SkillsProvider`). The id is resolved against the list the
service answered: an id the list does not hold falls back to the first listed
workspace, so a bookmark naming another organization's workspace is a stale
bookmark rather than an empty home. The scoped reads then go to the
workspace actually drawn.

**The import screen's copy destination is unchanged, and this record says
so.** `window.labcairnShell.importManuscript()` takes no arguments; the shell
copies into the source root its own configuration names
(`shell/src/manuscript-import.mjs`). The address says which workspace the
reader is *in*; it does not name a destination to the shell, and no route
accepts one. Assigning a newly created project to a workspace remains the
service's/cli's business (design D1, creation stays CLI-first), and the
per-workspace `current_task_id` read stays the backend card's.

## 2. What was measured

All commands were run in the worktree at this revision, on 2026-12-15.

| command | result |
|---|---|
| `pnpm --dir web test` | 68 files, 739 tests passed |
| `pnpm --dir web typecheck` | clean |
| `pnpm --dir web lint` | 0 errors (the standing `react-refresh` warnings remain) |
| `pnpm --dir web format:check` | clean |
| `pnpm --dir web build` | built; `third-party-notices` in order |
| `pytest tests/test_no_reference_leakage.py tests/test_chinese_run_classes.py tests/test_chinese_totals_pin.py` | 128 passed |
| `pytest tests/test_status_consistency.py` | 950 passed |

**The Han accounting was re-measured, not carried forward.** The new test
file carries the same two runs the workspace-group witnesses already carry
(lengths 3 and 4; the run digests and the class `product-vocabulary` match
`HomeProjects.test.tsx`). The three registries
were re-pinned in this commit: `CJK_RUN_CEILINGS` in
`tests/test_no_reference_leakage.py` (4), `CJK_TOTALS` in
`tests/test_chinese_totals_pin.py` (7), and
`tests/cjk_run_classes.json`. The measurement was taken after the file was
staged (`git add -N`), because the script measures tracked files.

**Two ui-spec anchors moved with `Workbench.tsx`** and were repaired in the
same commit: `web/src/app/Workbench.tsx:490` → `:515` and `:540` → `:565`,
in `docs/design/ui-spec-2026-12-05.md` §7.9's table.

## 3. The witnesses, and the mutations they survive

`web/src/app/workspaceAddress.test.tsx` is the witness file. Each case was
run against the mutation named beside it in the source, and each went red
under it and green again when it was reverted:

| case | mutation that reddened it |
|---|---|
| the address round-trips a workspace through a screen | `screenFromHash` matches the whole hash instead of the route before `?` |
| the page opens on the workspace the address names | `navigate` writes `SCREEN_HASHES[screen]` and drops the suffix |
| the new-project button opens import in the open workspace | `onOpenScreen` calls `navigate(next)` without the workspace |
| a stale id lands on the default | `resolveWorkspaceId` returns the named id unconditionally |

The evidence for the handoff is the address itself: after the click the hash
is `#/import?workspace=ws-second`, `screenFromHash` reads `import` and
`workspaceFromHash` reads `ws-second`, and setting the home address from the
import screen marks that workspace again. `HomeProjects.test.tsx`'s existing
"project with no round" case was updated to the new, intended address,
`#/import?workspace=ws-core`.

## 4. What was not verified, and what is left

- **The shell does not receive the workspace.** The bridge's signature is
  unchanged (`shell/src/preload.cjs`, `importManuscript()`), so the copied
  files land in the configured source root regardless of the address. A
  per-workspace destination would be a shell/configuration decision, not a
  frontend one, and is not claimed here.
- **The workspace list is still the service's answer, and the fixture's
  otherwise.** `GET /workspaces` does not serialize `current_task_id`, so the
  revision frame's task binding is exercised through the fixture until the
  backend card lands; entering from a workspace whose row names no task
  posts no `taskSelect`. **Updated 2026-12-15:** revision 0046 serves the
  field and records the selection on a row; the workbench still posts only
  the task, so its own calls take the backend's unnamed rule. See
  `docs/acceptance/workspace-current-task-backend-2026-12-15.md`.
- **No CI run has seen this work.** These are local measurements; the first
  run starts the required checks, and a change under `tests/` (the two pinned
  tables and the class registry) makes the shard-cost witness ask for a
  re-measurement (`python .github/remeasure_shards.py <run-id>`) before the
  next merge.
- **Deletion and sharing are untouched** (design D3, D4).
