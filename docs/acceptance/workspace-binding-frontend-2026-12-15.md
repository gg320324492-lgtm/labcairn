# The home's workspace binding, frontend: the rail's group, the project links and the frame's task

**Written:** 2026-12-15.
**Kind:** an acceptance record for the frontend card that closes the
workspace follow-ups the backend record named
(`docs/acceptance/multi-project-home-workspace-backend-2026-12-15.md`, §4).
**Design it answers:** `docs/design/multi-project-home-and-workspace-binding-2026-12-14.md`
§5.1 (the rail's workspace group), §5.3 (the project rows become links) and
§4.4 (the per-workspace `current_task_id` the revision frame binds through).
The owner decisions (§8) are unchanged: D1 creation stays CLI-first; D2 a
workspace is organizational; D3 share/transfer and D4 move stay out of
scope; D5 residency is per organization; D6 cards stay grouped under a
per-workspace heading.
**Scope:** the frontend only. **No backend code was changed.** Two backend
facts stand under this work and are named in §4: the scoped reads are the
sibling card's (PR #325, merged while this card was in review), and no route
serializes a workspace's `current_task_id` yet.

This record names ids, paths and counts. It carries no conversation, no
material, and no sentence the product draws in a language other than English.

---

## 1. What the home draws now

**The rail's workspace group** (`web/src/app/HomeRail.tsx`). Above the
projects group the rail draws one row per workspace the organization's
`GET /workspaces` answered: the workspace's title and the number of projects
the list counts for it. The open workspace carries `aria-current`; the first
listed workspace is the open one until the reader chooses, which is the
store's oldest and therefore its default. Selecting a row sets the frame's
open workspace, and the home re-reads through it: the cards the provider
holds become that workspace's (when the scoped route answers), and the rail's
conversations are read through `GET /workspaces/{id}/conversations`. A
service that answers no workspace list draws no group, and the rail is the
rail it was before the group existed.

**The project rows are links** (design §5.3). Each row is an `<a>` whose
accessible name is the project's title and whose press calls the frame's own
`onEnterProject` — the same path a card's entry button takes. A project that
has a round opens on the review desk in the revision frame; a project with
no round opens the import screen. The row was a non-interactive row until
this card because *"the service has no route that selects a project"*; the
design's §4.1 address settles that question, so the row is now a link.

**The revision frame binds its workspace** (design §4.4). The workspace row
names the task its revision work is about (`current_task_id`, nullable).
`onEnterProject` receives the card and that task, and when the task is not
the one the service is already bound to, it posts `POST /task/select` with
it before the frame reads again. A round opened from workspace B therefore
reads B's task, not A's. A workspace that names no current task leaves the
selection alone — the design's answer for a workspace whose revision work
has not started — and a store without the field behaves exactly as before.

**The cards are read per workspace, with the old read as the fallback**
(`web/src/skills/SkillsProvider.tsx`). The provider asks
`GET /workspaces/{id}/projects/cards` for the open workspace and falls back
to the store-wide `GET /projects/cards` when that route refuses, so a service
that does not serve the scoped route draws every workspace's cards, grouped
under their headings as D6 settled. The scoped reads the frontend asks for
are `current_task_id`-independent: `/projects/cards` and `/conversations` are
read; `/projects` has a reader in `skills/api.ts` for a surface that needs
bare addresses and no surface uses it yet.

---

## 2. What was measured

All of this is a local measurement on the development machine, at the
working tree this record is committed with. CI has not run on this work.

| check | result |
|---|---|
| `pnpm --dir web test` | 735 passed in 67 files (was 729 before this card; the six new witnesses are named in §2.2) |
| `pnpm --dir web run typecheck` | clean |
| `pnpm --dir web run lint` | clean (the 12 pre-existing `react-refresh` warnings remain) |
| `pnpm --dir web run format:check` | clean |
| `pnpm --dir web run build` | built; third-party notices in order |
| `uv run pytest tests/test_chinese_totals_pin.py tests/test_no_reference_leakage.py` | passed; the card adds no Han run and moves no existing one |
| `uv run pytest tests/test_status_consistency.py` | passed after re-pointing three anchors (see §2.1) |

### 2.1 The anchors the code moved

The ui-spec's line anchors are checked by `tests/test_status_consistency.py`.
Three of them cited lines this card shifted, and each was re-pointed at the
line that still carries the cited words:

| record | old pointer | new pointer | the words are the same |
|---|---|---|---|
| `docs/design/ui-spec-2026-12-05.md` | `web/src/app/Workbench.tsx:464` | `:490` | yes |
| `docs/design/ui-spec-2026-12-05.md` | `web/src/app/Workbench.tsx:514` | `:540` | yes |
| `docs/design/ui-spec-2026-12-05.md` | `web/src/test/fakeApi.ts:2749` | `:2809` | yes |

### 2.2 The witnesses, and the mutations that redden them

Six witnesses were added. Each was measured by applying a mutation, reading
the named witness go red, and reverting the mutation.

| witness | where | mutation that reddens it |
|---|---|---|
| the workspace group draws each workspace's title and count, marks the open one, and reports the one pressed | `web/src/app/HomeRail.test.tsx` | the group is not drawn (`workspaceList.length === 0` forced true) — this witness and the scoped-conversations witness both go red |
| a project row is a link that enters the project with its workspace's current task | `web/src/app/HomeRail.test.tsx` | the row's press does nothing — this witness goes red |
| the rail asks for the open workspace's conversations through the scoped read, and asks again when another workspace is chosen | `web/src/app/HomeRail.test.tsx` | the conversation read is always the store-wide one — this witness goes red |
| the open workspace's cards are read through the scoped route, and re-read when the reader chooses another | `web/src/app/HomeProjects.test.tsx` | the provider always reads the store-wide cards — this witness goes red |
| entering a project binds the frame to the current task its workspace names | `web/src/app/HomeProjects.test.tsx` | the selection is skipped (`currentTask` ignored) — this witness goes red |
| a workspace that names no current task leaves the selection alone | `web/src/app/HomeProjects.test.tsx` | the selection is sent unconditionally — no witness goes red by itself; the pair with the previous witness is what holds the property, and the mutation that sends `null` unconditionally reddens this one |

The fallback from the scoped read to the store-wide read was mutation-checked
too: removing the `catch` in `workspaceRead` reddens the two D6 group
witnesses that serve a workspace list without serving the scoped routes.

---

## 3. What was not verified

- **CI has not run.** The suite and the four web commands above are local
  measurements. The first push starts the required checks.
- **The scoped reads landed while this card was in review.** The sibling
  backend card merged as PR #325 (`Serve the workspace-scoped project and
  conversation reads`) and this branch was brought up to date with it, so
  `GET /workspaces/{id}/projects/cards`, `/projects` and `/conversations` are
  now declared by the service. The web tests still serve them from
  `web/src/test/fakeApi.ts`, and the paths the frontend asks for were checked
  against the routes' declared spellings rather than through a live request;
  no request to a scoped route was made against a running service.
- **No route serializes `current_task_id`.** `GET /workspaces` on `main`
  answers `workspace_id`, `title`, `created_at` and `project_count`, and
  nothing else; design §4.4's per-workspace selection is a later backend
  step (the backend record says the same). The binding was measured against
  a fixture that adds the field. The frontend reading is optional, so a
  service without it changes nothing; the day the field is served, the
  binding works without a frontend change.
  **Updated 2026-12-15:** revision 0046 serves it, and
  `POST /task/select` records the selection on the row (named by an optional
  body field, or the service's own workspace when the body names none). See
  `docs/acceptance/workspace-current-task-backend-2026-12-15.md`. The
  workbench still posts only the task, so its own calls never name a
  workspace; sending the open workspace is the next frontend step.
- **The workspace selection is frame state, not an address.** The design's
  §4.1 note anticipates a workspace-scoped home hash; this card selects in
  the frame, so a stale hash cannot name a workspace and the design's
  stale-hash witness has nothing to measure yet. A workspace-scoped address
  remains a follow-up and would not change the reads this card added.
- **The new-project button does not yet carry the open workspace into the
  import screen.** It opens the import screen as before; the design says the
  import screen lands in the open workspace, and the import screen's own
  binding is a later step.

---

## 4. The backend routes still to land

| route | what the frontend does with it | state |
|---|---|---|
| `GET /workspaces/{id}/projects/cards` | the home's cards for the open workspace | served; PR #325 |
| `GET /workspaces/{id}/conversations` | the rail's conversations for the open workspace | served; PR #325 |
| `GET /workspaces/{id}/projects` | bare project addresses; no surface reads it yet | served; PR #325 |
| `current_task_id` on `GET /workspaces` | the revision frame's task binding (design §4.4) | served 2026-12-15 (revision 0046; `docs/acceptance/workspace-current-task-backend-2026-12-15.md`) |

A service that serves no scoped read still draws the page it drew after the
D6 card, through the fallback. Until `current_task_id` is serialized, the
frame enters projects and reads the bound task exactly as it did before this
card.
