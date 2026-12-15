# The multi-project home, backend: workspace rows, the read and the binding

**Written:** 2026-12-15.
**Kind:** an acceptance record for the backend card.
**Design it answers:** `docs/design/multi-project-home-and-workspace-binding-2026-12-14.md`,
whose six owner decisions (§8) were settled on 2026-12-14 as the design's
recommendations: D1 workspace creation is CLI-first; D2 a workspace is
organizational (every member reads it); D3 share/transfer is out of scope;
D4 a project does not move between workspaces (`ON DELETE RESTRICT`, no move
route); D5 residency is per organization (one store and one directory tree
per organization); D6 the home groups project cards under a per-workspace
heading.
**Frontend it pairs with:** `docs/acceptance/multi-project-home-frontend-2026-12-14.md`,
which reads `GET /workspaces` against the contract §5 of this record now
serves.

This record names ids, paths and counts. It carries no conversation, no
material, and no sentence the product draws in a language other than English.

---

## 1. What landed

| surface | what it now is | where |
|---|---|---|
| the schema | a `workspaces` table: caller-minted `workspace_id` (unique), informational `organization_id` and `owner_account_id`, `title`, `root_dir`, `created_at` | `src/labcairn/db/models.py` (`WorkspaceRow`), migration `0043_workspaces.py` |
| the binding | `paper_projects.workspace_id` is a foreign key into `workspaces`, `ON DELETE RESTRICT` | migration `0043_workspaces.py`; `src/labcairn/db/models.py` |
| the read | `GET /workspaces` — this store's workspaces, oldest first, each `workspace_id`, `title`, `created_at`, `project_count` | `src/labcairn/api/routes.py` (`get_workspaces`), `src/labcairn/application/workspaces.py` (`list_workspaces`) |
| the write | `labcairn workspaces create --workspace-id --title` | `src/labcairn/cli/commands.py` (`workspaces_create`), `src/labcairn/application/workspaces.py` (`create_workspace`) |
| the generated contract | `WorkspaceListed` in `web/src/api/generated.ts`; `'/workspaces'` moved from `PLANNED_WORKSPACES_PATH` into `API_PATHS` | `web/src/api/paths.ts`, `web/src/skills/api.ts`, regenerated with `python -m labcairn.api.typescript` |

**The read is organization-scoped by the store, not by a request
parameter.** The context's session is the organization's own store file
(D5); every workspace row read is that organization's, and the workspace id
is never joined to a directory by string concatenation. A workspace the
store does not hold addresses nothing.

**The binding is what makes D4 true in the schema.** A workspace that holds
a project cannot be deleted; an empty one can. Deleting a project still
cascades its versions and conversations as before.

**No move or transfer route was added** (D3/D4), and no per-workspace
scoped read or current-task binding was added (see §4).

---

## 2. The migration

`0043_workspaces.py` is additive and reversible:

1. It creates the table.
2. It backfills **one row per distinct `workspace_id`** a store already
   holds. The oldest project's label is the default workspace and keeps the
   legacy directory `workspace`, relative to the organization's own
   directory, so the material does not move and the adoption digest is
   unchanged. Every other label records `workspaces/<id>`.
3. A store with no projects gets one default row, `workspace_id =
   "default"`, `root_dir = "workspace"`, so the seam still resolves to a
   workspace for a store that has never held one.
4. It adds the project's foreign key through `batch_alter_table` (SQLite
   has no `ALTER TABLE ... ADD CONSTRAINT`).
5. It is **idempotent**: the inserts are `INSERT OR IGNORE` against the
   `workspace_id` unique constraint.

**`organization_id` and `owner_account_id` are informational text, not
foreign keys.** A local-first store has no `organizations` row, and the
hosted seam writes its organization row only after the store has been
opened and migrated — so a key onto either table would be unsatisfiable on
the very path that creates the first workspace. The store file is already
the organization's own, and that is what makes a read organization-scoped.

---

## 3. What was measured

Local runs on the session branch, 2026-12-15:

| measurement | result |
|---|---|
| the affected suites (`test_workspaces`, `test_home_api`, `test_version_store`, `test_feedback_events`, `test_rule_sharing`, `test_source_removal`, `test_trajectory_api`, `test_conversation_reply`, `test_model_registry_api`, `test_meeting_text`, `test_ppt_deck`, `test_pilot_feedback_ingest`, `test_followup_assessments`, `test_hosted_isolation`) | 294 passed, plus 8 witnesses in `tests/test_workspaces.py` |
| `tests/test_api.py` (the generated-types drift check) | 106 passed, 1 skipped |
| `tests/test_ci_shard_coverage.py` | 57 passed |
| `ruff check .` and `ruff format --check .` | clean |
| `mypy --strict src` | no issues in 255 files |

**The witnesses** (`tests/test_workspaces.py`):

1. `GET /workspaces` serves exactly the four contract fields, and the count
   is the projects that name the workspace.
2. Two organizations' lists name only their own workspaces — the hosted
   harness's two real store files.
3. A created workspace appears in the read and holds nothing.
4. A duplicate id and a malformed id are both refused.
5. A workspace that holds a project cannot be deleted; an empty one can.
6. A store at revision 0042 backfills one row per distinct label, the
   oldest keeping `root_dir = "workspace"` and the row naming the store's
   organization.
7. A fresh store has exactly one default workspace.

**Mutation checks.** Each was applied, the named witness went red, and the
mutation was reverted:

| mutation | witnesses that went red |
|---|---|
| the migration's backfill disabled | both migration witnesses |
| `ON DELETE RESTRICT` replaced by `CASCADE` | the binding witness |
| the workspace-id shape check disabled | the malformed-id witness |

---

## 4. What was not verified, and the follow-ups

- **CI has not run on this work.** These are local measurements; the first
  push starts the required checks, and the shard costs were measured on a
  development machine only as a `0.0` placeholder for the new test file.
  The costs must be re-measured from the first CI run
  (`python .github/remeasure_shards.py <run-id>`).
- **The per-workspace scoped reads are not served.** `GET
  /workspaces/{id}/projects/cards`, `/projects` and `/conversations`
  (design §4.2) are a later card; the home does not read them yet.
- **The current-task selection is not moved.** The selection file is
  unchanged and still read; the design's §4.4 per-workspace
  `current_task_id` is a later step, and the revision-frame binding depends
  on it. **Updated 2026-12-15:** revision 0046 adds the column and serves
  it, and `POST /task/select` records the selection on a row; the design's
  full per-workspace binding (workspace in the path or a header) is still
  later. See `docs/acceptance/workspace-current-task-backend-2026-12-15.md`.
- **`labcairn workspaces create` is local-first only.** It writes to the
  store the CLI is bound to; a hosted deployment has no CLI path to an
  organization's store yet, and there is deliberately no create route (D1).
- **The frontend follow-ups stay for a later frontend card**: the rail's
  workspace group, sidebar project links, and the revision frame's
  workspace binding. This card changed only the two mechanical contract
  points the frontend record assigned to the backend (the `API_PATHS`
  entry and the regenerated type); no UI behaviour changed.
- **Deletion is not exposed as a route.** The restriction is witnessed at
  the store; a delete surface, if the owner wants one, is a separate
  decision.
