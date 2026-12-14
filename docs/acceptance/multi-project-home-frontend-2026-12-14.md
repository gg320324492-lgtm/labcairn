# The multi-project home, frontend: grouping projects under a workspace heading

**Written:** 2026-12-14.
**Kind:** an acceptance record for the frontend card.
**Design it answers:** `docs/design/multi-project-home-and-workspace-binding-2026-12-14.md`,
whose six owner decisions (§8) were settled on 2026-12-14 as the design's
recommendations: D1 workspace creation is CLI-first; D2 a workspace is
organizational (every member reads it); D3 share/transfer is out of scope;
D4 a project does not move between workspaces (`ON DELETE RESTRICT`, no move
route); D5 residency is per organization (one store and one directory tree
per organization); D6 the home groups project cards under a per-workspace
heading.
**Scope:** the frontend only. **No backend code was changed.** The workspace
route the frontend reads against is the backend card's to serve; §5 names the
fields it must provide.

This record names ids, paths and counts. It carries no conversation, no
material, and no sentence the product draws in a language other than English.

---

## 1. What the home does now

The home's projects group (`web/src/app/HomeProjects.tsx`) draws its cards
**grouped under a per-workspace heading** (D6), instead of as one flat grid.
Each group is a `<section>` whose heading is the workspace's title; its
accessible name is `TEXT.home.workspaceTitle(title)` (the interface's
workspace label followed by the title, in the interface's language). The cards
beneath it are exactly the
cards the project read answered, filtered by the state chip as before. The
existing per-card actions (the entry button, the facts line, the state chip
and the day) are unchanged.

**The grouping is by each card's own `workspace_id`.** A card already carries
the workspace it belongs to (`ProjectCard.workspace_id`, generated type); the
group a card lands in is the group with that id. The home never guesses a
workspace from a title or an order.

**The heading's title is the workspace list's, and the id is the fallback.**
The home reads the organization's workspaces through `listWorkspaces`
(`web/src/skills/api.ts`) — the design's `GET /workspaces` (§4.2) — held in the
Skills provider's context (`web/src/skills/SkillsContext.ts`,
`SkillsProvider.tsx`) as a `WorkspacesState`. When the read answers, each
group's heading is `title`; when it does not (today's service declares no such
route), every card is grouped by its `workspace_id` and the heading is that
id. So the page draws one correctly-named group on a one-workspace
organization today and one titled group per workspace the day the route
answers, **with no frontend change to make**.

**A listed workspace with no project is still a group.** A workspace the list
names with zero cards draws its heading and its own empty line
(`TEXT.home.workspaceEmpty`); selecting it is a place the home can draw, not a
heading that vanishes. A wholly empty project read still draws the
import-the-first-manuscript empty state, unchanged.

**No workspace is created here (D1).** The new-project button opens the
import screen as before; it creates a project into the open workspace and
never creates a workspace. There is no create-workspace control, because D1
puts creation in the CLI first.

---

## 2. What was added, by file

| file | change |
|---|---|
| `web/src/app/HomeProjects.tsx` | `groupByWorkspace` groups the filtered cards by `workspace_id`; the group renders a heading and, when empty, its own empty line. The selective narrow (the state chip) runs first, so the groups hold only the cards the chip leaves. |
| `web/src/app/strings.ts` | two new strings under `TEXT.home`: `workspaceTitle(title)` — the heading's accessible name — and `workspaceEmpty` — a listed workspace with no card. Both in the interface's language (ui-spec §8). |
| `web/src/skills/api.ts` | `listWorkspaces()` and the local `WorkspaceListed` type — the read and the shape against the design's contract. |
| `web/src/api/paths.ts` | `PLANNED_WORKSPACES_PATH = '/workspaces'`, named **beside** `API_PATHS` and deliberately kept out of the drift check (`api/paths.test.ts` asks every `API_PATHS` value be a route the service declares; this one is not served yet). |
| `web/src/skills/SkillsContext.ts`, `SkillsProvider.tsx` | a `workspaces: WorkspacesState` in the shared context, read once per papers cycle, `idle` when the route refuses. |
| `web/src/test/fakeApi.ts` | a `workspaces` list on the fake state and a `GET /workspaces` route that answers it, or a `404` when the list is empty (the way today's service behaves). |
| `web/src/styles/views/home.css` | the `.home-workspace` group and its `.home-workspace__title` heading. |

---

## 3. The witnesses, and the mutations that prove they hold

Four frontend witnesses in `web/src/app/HomeProjects.test.tsx` under *"the
workspace groups (design D6)"* and its siblings:

1. **Groups under the list's own title.** Two workspaces in the list, and the
   fixture's third card moved to the second; each group holds only its own
   workspace's cards, and the heading is the list's `title`, not the id.
2. **Falls back to one group named by the card's `workspace_id`.** With the
   list absent (route not served), every card is one group whose heading is
   `ws-core` — the id the cards carry.
3. **A listed workspace with no card is a group with its empty line.**
4. **The state chip still narrows before grouping** (the existing filter
   witness, unchanged, now grouping what it leaves).

Each was run against a deliberate break of the code it guards, and each went
red **for its own property**:

| mutation | witness that reddened |
|---|---|
| the list is ignored (`listed` forced empty) | 1 and 3 |
| every card goes to the first group, ignoring its `workspace_id` | 1 |
| a listed empty workspace draws no group (empty branch forced off) | 3 |
| the fallback id is not used for grouping (`groups.set` keyed on a wrong id) | 2 and the four card witnesses |

Measured on 2026-12-14 with `pnpm --dir web exec vitest run src/app/HomeProjects.test.tsx`;
the suite passed 13/13 before and after each mutation was reverted.

---

## 4. What was measured locally

All run in this worktree on 2026-12-14, `web` at
`E:/LabCairn/.claude/worktrees/exciting-brattain-d7c05f/web`:

| check | command | result |
|---|---|---|
| tests | `pnpm --dir web test` | 67 files, **727 tests passed** (724 before the card, plus the three new workspace-group witnesses) |
| typecheck | `pnpm --dir web typecheck` | clean |
| lint | `pnpm --dir web lint` | 0 errors, 12 pre-existing `react-refresh` warnings |
| format | `pnpm --dir web format:check` | clean after `prettier --write` on the two edited files |
| build | `pnpm --dir web build` | clean; `tsc -b` and `vite build` succeed, third-party notices in order (a chunk-size notice is the suite's existing warning, not an error) |

The Chinese-total and run-class pins were re-measured after the record's
final edit (`scripts/cjk_ceilings.py --classify`, `--totals`), because two
Chinese strings were added under `web/src`: `HomeProjects.test.tsx` (the
new witnesses' workspace titles, classified `product-vocabulary`) and
`strings.ts` (the two new interface strings, `product-vocabulary`).

---

## 5. The backend contract this card names

The frontend reads a route the backend card must serve. It is written once,
here, so the backend card has the shape to implement and the names to match:

**`GET /workspaces`** — the signed-in organization's workspaces, read with the
session cookie and no service token (a read). Each entry, in the order the
store returns them:

| field | type | what the home reads it as |
|---|---|---|
| `workspace_id` | string | the group's key, matched against `ProjectCard.workspace_id` |
| `title` | string | the group's heading |
| `created_at` | string (ISO 8601) | not read by the home; carried so the shape matches the design's table |
| `project_count` | integer | not read by the home; carried for the same reason |

The home reads only `workspace_id` and `title`; `created_at` and
`project_count` are named so the served body matches
`WorkspaceListed` (`web/src/skills/api.ts`) without a later frontend edit.
When the route lands, the backend card also:

1. moves `'/workspaces'` from `PLANNED_WORKSPACES_PATH` into `API_PATHS`, so
   the drift check (`web/src/api/paths.test.ts`) begins to hold it;
2. regenerates `web/src/api/generated.ts` (`uv run python -m
   labcairn.api.typescript`) so `WorkspaceListed` can replace the local type
   with the generated one;
3. serves the per-workspace reads the design's §4.2 table names
   (`GET /workspaces/{id}/projects/cards` and the conversations read), scoped;
   the home does not read them yet and this card does not add it.

**What the frontend deliberately did not do.** It did not add a
create-workspace route or control (D1), a move-project route (D4), a
share/transfer surface (D3), or a workspace filter chip (D6 chose grouping).
It did not wire a workspace selection into the revision frame's binding; that
is the backend card's resolution step (design §4.4) and a separate frontend
step once the frame has a workspace to bind.

---

## 6. What was not verified

- **The route is not served.** `GET /workspaces` is answered by a fixture in
  the tests; the real service declares no such route, so the grouping with
  real titles is unverified against a live service. The fallback path (group
  by `workspace_id`) is the one today's service exercises, and that is
  witnessed.
- **No live browser measurement was taken.** The change draws the same
  components the landed home draws, under a new `<section>` and heading; the
  CSS is checked by the suite's design-system witnesses, not by a rendered
  screenshot in this card.
- **The rail's workspace group** (design §5.1) and the **sidebar project
  rows as links** (design §5.3) are not part of this card: the rail gains a
  workspace group only once the service can resolve a selected workspace, and
  the rows become links once there is a route to select one. Both wait on the
  backend card.
