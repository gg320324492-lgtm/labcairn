# The workspace-scoped reads: the three listings the home's groups wanted

**Written:** 2026-12-15.
**Kind:** an acceptance record for the backend card that closes the
per-workspace follow-up of the workspace backend.
**Design it answers:** `docs/design/multi-project-home-and-workspace-binding-2026-12-14.md`
§4.2 — the three workspace-scoped reads. The owner decisions (§8) are
unchanged: D1 creation stays CLI-first; D2 a workspace is organizational;
D3 share/transfer and D4 move are out of scope; D5 residency is per
organization; D6 the home groups project cards under a workspace heading.
**Follow-up it closes:** `docs/acceptance/multi-project-home-workspace-backend-2026-12-15.md`
§4, *"The per-workspace scoped reads are not served"*.

This record names ids, paths and counts. It carries no material and no
sentence the product draws in a language other than English.

---

## 1. What landed

| surface | what it now is | where |
|---|---|---|
| the resolution | `require_workspace` reads the row the id names from the store, and refuses an id no row carries (`workspace_not_found`); no path is composed from the id | `src/labcairn/application/workspaces.py` |
| the cards read | `GET /workspaces/{workspace_id}/projects/cards` — one workspace's cards, oldest first, in exactly the shape `GET /projects/cards` serves | `src/labcairn/api/routes.py` (`get_workspace_project_cards`), `src/labcairn/application/workspace_reads.py` (`list_workspace_project_cards`) |
| the projects read | `GET /workspaces/{workspace_id}/projects` — one workspace's project addresses, oldest first, the shape `GET /projects` serves | routes (`get_workspace_projects`), `workspace_reads.py` (`list_workspace_projects`) |
| the conversations read | `GET /workspaces/{workspace_id}/conversations` — the threads about one workspace's projects, newest first, the shape `GET /conversations` serves | routes (`get_workspace_conversations`), `workspace_reads.py` (`list_workspace_conversations`) |
| the narrowing | the store-wide readers take an optional `workspace_id` keyword and filter on the projects' own column; the scoped reads are those readers with the filter, not a second card/listing implementation | `src/labcairn/application/home.py` (`list_project_cards`, `list_conversations`), `src/labcairn/application/trajectory.py` (`list_paper_projects`) |
| the refusal vocabulary | `ApplicationRefusal.WORKSPACE_NOT_FOUND` = `workspace_not_found` | `src/labcairn/application/refusal.py` |
| the threat model | the passage that said *"no route addresses a workspace by id"* now says the three reads do, are reads, and resolve the id against the store | `docs/THREAT-MODEL.md` §6.3 |

**The scoped readers live in their own module.** `workspaces.py` is
imported by the papers layer, and importing the home and trajectory readers
from it made several paper and guidance modules unimportable as a process's
first import — the layer's own import-order witness caught the cycle. The
wrappers therefore live in `application/workspace_reads.py`, which only the
API routes import, and the dependency points one way.

**What did not change.** `GET /projects`, `GET /projects/cards` and
`GET /conversations` answer store-wide exactly as before; the home's id
fallback keeps working. No create, move or transfer route was added: D1 and
D4 stand, and `labcairn workspaces create` is still the only way a workspace
comes into being.

**Organization scoping is the store's, not a filter's.** The request's
context is the organization's own store file (D5), so the resolution and the
three listings can only see that organization's rows. A second
organization's workspace id is an id *this store does not hold*, and it is
refused the same way an unknown id is.

**A misaddressed workspace is refused, not answered with an empty list.**
The two are different facts — *this workspace holds nothing* and *this store
holds no such workspace* — and a surface that drew them alike would hide a
stale link behind an innocuous empty state.

---

## 2. What was measured

All measurements are local, on this worktree, 2026-12-15.

| command | result |
|---|---|
| `uv run python -m pytest tests/test_workspaces.py` | 10 passed (8 before this card, 2 added) |
| `uv run python -m pytest tests/test_workspaces.py tests/test_threat_model.py tests/test_home_api.py tests/test_ci_shard_coverage.py` | 119 passed |
| `uv run python -m pytest tests/test_api.py` | 106 passed, 1 skipped |
| `uv run ruff check` on the changed Python files | clean |
| `uv run ruff format --check` on the changed Python files | clean |
| `uv run mypy --strict` on the changed source files | clean |

**The witnesses.** `tests/test_workspaces.py` carries two:

- `test_scoped_reads_serve_one_workspace_in_the_store_wide_shape` — the
  first organization holds `first-workspace` (one project, one conversation),
  `other-group` (made in the test, one project of its own) and `default` (no
  project). Each read is measured against all three: the named workspace's
  rows, nothing from the other workspace, and `[]` for the empty one. The
  card is compared **by value and by key set against the store-wide route's
  own row**, so the two reads cannot drift into two card shapes.
- `test_scoped_reads_refuse_a_workspace_this_store_does_not_hold` — for each
  of the three reads, an id this store does not hold and the *second
  organization's* workspace both answer 403 `workspace_not_found`; the
  control at the end is the second organization reading its own workspace
  successfully, so the witness is not satisfied by every read refusing.

**The threat-model witness changed with its property.**
`tests/test_threat_model.py::test_the_api_selects_a_task_and_the_document_says_so`
used to forbid **any** `/workspaces/`-prefixed route. The design's §4.2 is
exactly such a route, so the witness now forbids what it was protecting —
a workspace-addressed **write or selection** — and allows `GET`/`HEAD`
only; it also asserts the threat model names
`GET /workspaces/{workspace_id}/projects`. The document's passage was
corrected in the same commit, because the old sentence would otherwise have
been false.

**Mutation checks.** Each was applied, the named witness went red, and the
mutation was reverted:

| mutation | witness that went red |
|---|---|
| the three scoped reads skip `require_workspace` | `test_scoped_reads_refuse_a_workspace_this_store_does_not_hold` |
| `list_paper_projects` ignores its `workspace_id` filter | `test_scoped_reads_serve_one_workspace_in_the_store_wide_shape` |
| `list_conversations` ignores its `workspace_id` filter | `test_scoped_reads_serve_one_workspace_in_the_store_wide_shape` |
| `/workspaces/{workspace_id}/conversations` declared `POST` | `test_the_api_selects_a_task_and_the_document_says_so` |

---

## 3. The frontend contract now available

The home's grouping card can now read per workspace instead of filtering
the store-wide lists by an id it already saw:

| path | shape | notes |
|---|---|---|
| `GET /workspaces/{workspace_id}/projects/cards` | `ProjectCard[]` | identical to `GET /projects/cards`, filtered to the workspace |
| `GET /workspaces/{workspace_id}/projects` | `PaperProjectListed[]` | identical to `GET /projects`, filtered to the workspace |
| `GET /workspaces/{workspace_id}/conversations` | `ConversationListed[]` | identical to `GET /conversations`, filtered through the workspace's projects |

- A `200` with `[]` means the workspace exists and holds nothing.
- A `403` with `{"reason": "workspace_not_found"}` means this store has no
  such workspace (including another organization's id); the frontend should
  treat it as a stale address, not an empty workspace.
- The store-wide reads are still served unchanged and remain the fallback
  until the frontend card moves the home onto the scoped reads.

No route was added to `web/src/api/paths.ts` in this card: the paths are
backend surface, the frontend card that consumes them owns the client entry
and any UI change. `web/src/api/generated.ts` did not change — the three
reads reuse the existing response models, so there is no new schema to
regenerate.

---

## 4. What was not verified, and the follow-ups

- **CI has not run on this work.** These are local measurements; the first
  push starts the required checks. `tests/test_workspaces.py` grew by two
  tests, so the shard costs may need a re-measurement from the first CI run
  (`python .github/remeasure_shards.py <run-id>`) if the coverage witness
  asks for it.
- **The frontend has not moved onto these reads.** `#315`'s home still
  groups the store-wide lists by `workspace_id`; switching to the scoped
  reads (and the stale-address behaviour behind `workspace_not_found`) is
  the frontend card's work.
- **The current-task selection is not workspace-scoped.** Design §4.4's
  per-workspace `current_task_id` is still a later step, unchanged by this
  card. **Updated 2026-12-15:** revision 0046 adds the column, serves it on
  `GET /workspaces` and records the selection on a row; the scoped reads are
  unchanged. See
  `docs/acceptance/workspace-current-task-backend-2026-12-15.md`.
- **`labcairn workspaces create` remains the only creation path** (D1), and
  no move/transfer route exists (D4).
- **The scoped reads are read-only.** There is no scoped write of any kind;
  the threat-model witness allows `GET`/`HEAD` under `/workspaces/` and
  nothing else.
