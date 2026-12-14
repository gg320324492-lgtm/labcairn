# The multi-project home and the project-owned workspace binding

**Written:** 2026-12-14.
**Kind:** a design document. **Nothing here is implemented and no product code
was changed.** This document proposes; it decides only where it says so, and
where it decides it says why the decision is the design's rather than the
owner's.
**For:** the owner, who makes the decisions §7 lists, and the card that
implements whichever option is chosen.
**Answers:** `docs/plans/PHASE_5-hosted-platform-and-skills.md` §5.2 — *"the
single-task binding revisited for a multi-project home"* — which the plan
deferred until ownership and the API shape had a design of their own.
**Companions read, and weighed, before writing this:**
`docs/design/home-workbench-2026-12-13.md` (the landed home screen and the
ChatGPT direction the owner chose),
`docs/acceptance/home-workbench-backend-2026-12-10.md` (the reads the home
has), `docs/design/ui-spec-2026-12-05.md` §4.5 (the home in a frame of its
own), `docs/acceptance/hosted-alignment-2026-12-12.md` (the organization
store and the request seam), and `docs/design/skills-library-2026-12-10.md`.

**How to read it.** §1 states the problem in the product's terms. §2 states
what is decided, what is proposed, and by whom. §3 is the ownership model as
four options. §4 is the API shape. §5 is the home screen's multi-project
structure, which is drawn to the direction the owner already chose. §6 is
migration and coexistence. §7 collects the security, residency and privacy
implications. §8 is the owner decisions the design depends on, and §9 lists
the witnesses the implementing card will need.

**What this document does not do.** It names no external path; it quotes no
material; it carries no title, no author's name and no conversation. Every
claim about today's code is written as a path and a fact, and §1's table is
the reading that grounds it.

---

## 0. The shape in one paragraph

Today the service has **one revision workspace per organization**: one
SQLite file under `LABCAIRN_HOSTED_ROOT`, one directory of material beside
it, one task whose output area every operation addresses, and one selection
file that names that task. A **paper project** names a `workspace_id` string
that is a label, not a row — nothing in the store is a workspaces table, and
nothing resolves the label into a boundary. The home already lists projects
and conversations from that one store, and its sidebar already carries a
**projects row list**, but the rows are not links because the service has no
route that would make them mean something. The design below gives the label a
row, gives the row an owner, and makes the home's rows into the thing they
look like: **a way into one project's workspace, with the others still
listed beside it.**

---

## 1. What is true today

Every row below was read from the tree at the revision this document was
written on. The right-hand column is what the design has to change about it.

| fact | where | what this design does about it |
|---|---|---|
| The store is one file per organization. | `src/labcairn/hosted/stores.py` (`HostedStores.store_path`) | **Kept.** A workspace is a boundary *inside* the organization, not a second store; the account and organization stay the only tenant keys. |
| The request's context binds **one** workspace and **one** task. | `src/labcairn/application/context.py` (`ApplicationContext.workspace`) | Gained a resolved workspace; the task becomes the workspace's current task (§3, §4). |
| The current task is an organization-wide selection file. | `src/labcairn/hosted/stores.py` (`current_task`, `select_task`) | The selection moves to the workspace it belongs to (§4.4). |
| `paper_projects.workspace_id` is a non-empty string with **no foreign key**. | `src/labcairn/db/models.py` (`PaperProjectRow`) | Becomes a foreign key to a `workspaces` row, **after** migration backfill (§6). |
| There is **no** `workspaces` table anywhere in the store. | read: no `__tablename__ = "workspaces"` | Added as a row with an owner, a root and a title (§3). |
| A project is created by a **CLI** command, not a route; the route table exposes `GET /projects` and `GET /projects/cards` and no write. | `src/labcairn/cli/commands.py` (`papers create`); `src/labcairn/api/routes.py` (`get_projects`, `get_project_cards`) | Workspace creation needs a route; project creation may stay CLI-first or gain one (§4.2, owner decision D4). |
| A conversation binds to a **project**, and the list is scoped to the frame's current project because the frame is. | `src/labcairn/db/models.py` (`ConversationRow`); `web/src/app/HomeRail.tsx` | Listing becomes per-workspace or across workspaces, by the caller's ask (§4.3). |
| The home's project rows are **not links**; the rail's comment says the service has no route that selects a project. | `web/src/app/HomeRail.tsx` | The route exists, and the rows become links (§5). |
| The home's own frame landed; the revision frame is reached by a card. | `web/src/app/router.ts`; `docs/acceptance/home-own-frame-2026-12-14.md` | The frame is kept; what changes is *which* workspace a card opens (§5). |
| Accounts hold an organization membership; the organization id is resolved by the request seam and is never a request parameter. | `src/labcairn/api/request_context.py` | The workspace id is resolved the same way: **from the store, never from the request** (§4.1). |
| The organization store's file layout is `<organization_id>.db` beside `<organization_id>/workspace`. | `src/labcairn/hosted/stores.py` (`workspace_root`) | The `workspace` directory becomes a parent of per-workspace directories, with the first one keeping the name the seam already resolves (§6.2). |

**The one thing that is not in the table because it is the whole point:**
the product has already decided that material belongs to a *workspace* and
tasks come and go (`PaperProjectRow`'s own docstring: "a material belongs to
a workspace, not to a Task, and it must outlive the Tasks that cite it"). The
design is the completion of that sentence, not a departure from it.

---

## 2. Decided, proposed, and open

**Decided here, because the design is the place for it:**

1. **The organization stays the tenancy key; the workspace is the privacy
   boundary inside it.** Two organizations never share a store; two
   workspaces in one organization never share a directory or a row's
   material, but they do share the organization's accounts and Skills.
2. **The workspace id is a server-resolved address, not a request
   parameter that becomes a path** — the rule the organization id already
   follows in `src/labcairn/api/request_context.py`.
3. **The home keeps its shape.** The ChatGPT direction's sidebar, greeting,
   composer, prompts and cards are unchanged; the change is that the projects
   group becomes selectable and the cards are marked with their workspace.
4. **One workspace is open in the revision frame at a time.** A card opens
   one; the sidebar switches between them; the frame never draws two rounds
   side by side.
5. **The current single-workspace deployment is the one-workspace case of
   the model, not a second mode.** A local-first or a one-organization
   deployment resolves to one workspace with no visible change.

**Proposed, with a recommendation in §3–§6 and the owner's answer required
(§8):**

6. The **workspace's owner** is a `paper_projects`-style row inside the
   organization store, not a second tenant level (**option W1**).
7. The **binding** is a `workspaces` row plus an organization-level
   membership, and a project's material root is the workspace's directory
   (**option B1**), not a per-project directory under the organization root.
8. The API selects a workspace by **path or header** and resolves it from
   the store (**option A1**), never by a body field or a free path.
9. The migration is **additive and reversible**: a backfill creates one
   workspace per organization for every project whose `workspace_id` has no
   row, and the old directory keeps its name (§6).

**Open — the owner decides (§8).** *Settled 2026-12-14: the owner took the
recommendation on all six; §8 records the decisions and what each declined.*

- D1: Workspace creation's entry — CLI-first, or a route the home's **new-project button**
  calls.
- D2: May one organization hold **many** workspaces with different owners'
  material, or is a workspace organizational in the sense that every member
  may read every workspace?
- D3: How a person's own workspace is **shared or transferred** (an owner
  leaving; a project moved between workspaces).
- D4: Whether a project **moves** between workspaces, and what that does to
  its versions and conversations.
- D5: Residency — does a second workspace ever land on a second host, or is
  every workspace of an organization in the same store and directory tree?
- D6: Whether the home's project filter (all / in progress / undecided) gains a
  **workspace** filter or a **group heading** per workspace.

---

## 3. The ownership model

Five nouns. The first two exist today; the last three are this design.

```
organization  (tenant key: one store file, one accounts authority)
   └── workspace  (a privacy boundary inside the store: a row + a directory)
          └── project  (a manuscript: the versions hang from it)
                ├── version  (a node in the version graph)
                └── conversation  (the reader's thread about this project)
   └── account  (a person; a member of the organization, possibly of workspaces)
```

**The question the model answers:** *whose material is a workspace, and who
may read it?* Three shapes are possible, and the choice is D2's.

### W1 — a workspace is an organizational boundary (recommended)

A workspace is a **row in the organization's store** with an `owner_account_id`
that is informational (the account that created it), a display title, its
root directory, and a `created_at`. Sharing is **organization-wide** by
default — every member of the organization may read every workspace, exactly
as every member may select every shared Skill (owner decision of 2026-12-13 in
`docs/acceptance/owner-decisions-2026-12-13.md`). The workspace's value is
**organization and navigation**, not (today) access control: material stays in
one project's directory, one workspace's conversations are listed together,
and a person can hold ten projects without ten rows in one undifferentiated
list.

**Why recommend it.** The organization is already the tenancy key, the
Skills decision already made organization-wide sharing the default, and the
one-organization rule the accounts model states is "for now" (plan §5.1).
Adding a second access dimension before a second tenant dimension exists is
the wrong order. W1 gives the home what it needs — the rows become links, the
cards gain a workspace — without inventing a permission layer nothing
currently needs.

**What it does not do.** It does not give a member a *private* workspace. If
the owner wants privacy between colleagues in one organization, W1 is the
wrong shape and W2 is the answer.

### W2 — a workspace is a personal boundary

A workspace has an owner and an explicit **access list** (owner, editors,
readers), defaulting to the owner alone. The store row gains a
`workspace_members` table; the request seam resolves the caller against the
list before binding. Organization-wide Skills stay organizational; material
does not.

**Why consider it.** This is what the deferred plan sentence could also mean
— *"ownership"* as *whose material may another member see*. If two
colleagues share an account and one is a student whose drafts the other must
not read, W2 is the only honest answer.

**Cost.** A second permission axis, a membership table, and a resolution step
in every material read; and the Skills decision's organization-wide sharing
would sit beside a material decision that is per-workspace, which is a
distinction a reader must learn. Do not take W2 unless D2 says privacy
between colleagues is required.

### W3 — a workspace is a tenant (rejected here)

A workspace is its own database and its own accounts store — the
organization becomes a grouping of tenants.

**Why reject it.** It makes the accounts authority per-workspace, which
breaks the one-organization rule the accounts model was built for and
multiplies the migration and backup surface (D5) by the number of projects.
The plan's §5.2 says *"the store per tenant"*; if the owner reads "tenant" as
workspace, this is the reading, and it is far larger than the home needs.
Recorded so the choice is visible, not recommended.

### The recommendation hangs together

W1 + B1 (§4) + A1 (§4) is a coherent design in which **every existing
deployment is a one-workspace organization** and nothing about it changes; a
second workspace is a row and a directory; and the home's rows become links.
W2 is a permission layer that can be added to W1 later without re-doing the
model, if D2 turns out to require it — the `workspaces` table has the owner
column either way.

---

## 4. The API shape

### 4.1 The address

**The workspace is addressed by id in the path, and resolved from the store.**
A path such as `/workspaces/{workspace_id}/projects/cards` is read as *the
cards of the workspace whose id is this and whose organization holds it*.
The id is checked against a closed shape and looked up in the
organization's own store; **it is never joined to a directory by string
concatenation**. The root directory comes from the row, not from the id. This
is the same rule `HostedStores.store_path` already states for the
organization id: *the path a request names is a labelled address, and the
filesystem path is the store's to compose.*

**Why a path and not a header or a body field.** The address is what the
frame is *about*, and the home's hash already carries it (`#/` today, a
workspace-scoped hash in §5). A header would put a second source of truth for
"which workspace" beside the URL; a body field would put it beside the route
for every write and make two reads that differ only in workspace collide in
the route table.

### 4.2 Workspaces

| route | read/write | what it answers | witness |
|---|---|---|---|
| `GET /workspaces` | read | this organization's workspaces: `workspace_id`, `title`, `created_at`, project count — addresses and counts only | two organizations' lists differ; a member sees their organization's, never another's |
| `POST /workspaces` | write | create a workspace (title only); the id is server-minted or caller-minted by the store's convention | a second workspace appears in `GET /workspaces` and holds nothing |
| `GET /workspaces/{id}/projects/cards` | read | the home's cards, scoped to one workspace | a card names a project of *that* workspace only |
| `GET /workspaces/{id}/conversations` | read | the conversations of one workspace, newest first | the same as today, scoped |
| `GET /workspaces/{id}/projects` | read | the bare addresses, scoped (the old `/projects` with the scope made explicit) | `/projects` is unchanged for the old caller (§6.3) |

The existing unscoped `GET /projects`, `GET /projects/cards` and
`GET /conversations` keep answering, scoped to the **default workspace** the
organization resolves to, so every current caller keeps working (§6.3).

### 4.3 Conversations across workspaces (optional, D6-adjacent)

The home is a list of projects. A conversation belongs to a project, and a
project to a workspace. Two listings are legitimate:

- **per workspace** (recommended): the rail lists the open workspace's
  conversations, matching the frame's scope and the current behaviour;
- **across workspaces**, tagged by workspace (a second read
  `GET /conversations?scope=organization`), for a reader who works on two
  projects at once.

Recommend per-workspace, with the organization-wide listing as a later read
when the owner asks for it. A cross-workspace listing that carried *material*
would be a privacy question in W2; it carries addresses, so it is a
navigation question.

### 4.4 The current task, and the binding

Today `ApplicationContext` carries a `Workspace` whose `task_id` is the
organization's selected task, and every output lands under
`<workspace>/output/<task_id>/`. In the multi-project model:

- **A workspace row names its current task** (`current_task_id`, nullable),
  so the selection is per-workspace rather than per-organization. The
  selection file `current-task` becomes the first workspace's value during
  migration (§6.2) and is no longer read after it.
- **Binding a request** resolves: organization (as today) → workspace (from
  the path) → the workspace's root directory → its current task → the
  `ApplicationContext` the application layer already takes. **The
  application layer does not change its shape.** It is handed a context whose
  workspace is the resolved one; every read and write it does is then scoped
  by construction, which is the property `docs/ARCHITECTURE.md` calls the
  workspace root being explicitly selected.
- **A workspace with no current task** is a workspace whose projects exist
  but whose revision work has not started; reads that need a task answer the
  way they answer today for a store with no task.

### 4.5 The project's `workspace_id` becomes a key

`paper_projects.workspace_id` becomes a foreign key to `workspaces` with
`ON DELETE RESTRICT`: a workspace that holds a project cannot be deleted
until the project is moved or the workspace is emptied (D4). Conversations
already cascade from projects; versions cascade from projects. The material
directory is the workspace's, and a project's versions name files inside it.

---

## 5. The home's multi-project structure

**The direction is the owner's (2026-12-13): the ChatGPT handoff's palette and
composition.** This section does not re-open it; it says what the direction
looks like when there is more than one workspace. The layout below is the one
`docs/design/ui-spec-2026-12-05.md` §4.5 drew and
`docs/design/home-workbench-2026-12-13.md` landed, with the projects group
made selectable.

```
+------------+-------------------------------------------------------------+
| sidebar    |  greeting                                                   |
| 15rem      |  +-------------------------------------------------------+  |
| [new]      |  | composer ...                                          |  |
| WORKSPACES |  +-------------------------------------------------------+  |
|  o Paper A |  quick prompts                                              |
|  o Paper B |                                                             |
|  * Paper C |  projects  [all] [open] [undecided]   workspace: C          |
| PROJECTS   |  +----------------+ +----------------+ +----------------+   |
|  CONVERSA- |  | card           | | card           | | card           |   |
|  TIONS     |  +----------------+ +----------------+ +----------------+   |
|  STYLES    |                                                             |
| learning   |  title / state / 12 opinions / 3 undecided / timestamp      |
| settings   |                                                             |
+------------+-------------------------------------------------------------+
```

The words in each slot are the ones the landed screen already draws
(`docs/design/home-workbench-2026-12-13.md`): the greeting, the projects
heading, the filter chips and the card's state words. This document does not
propose new Chinese strings; the one new group is the workspace group, and
its labels are the implementing card's to write.

**What changes, and what does not.**

1. **The rail gains a workspace group** at the top of the projects group:
   each workspace is a row with its title and a count of its projects; the
   open one is marked (`aria-current`), as the projects rows are marked
   today. Selecting one is the selection route of §4.1 and re-reads the
   cards, conversations and Skills scopes. The new-project button opens the import screen
   **into the open workspace**.
2. **The cards are unchanged in shape**, because a card is already
   addresses and counts (`ProjectCard`); they gain nothing new to read. D6
   chose the second of the two: **the cards are grouped under a
   per-workspace heading**, rather than the filter gaining a workspace chip.
3. **The sidebar's projects rows become links now that there is a route to
   select a project's workspace.** The rail's own docstring says they are
   rows because *"the service has no route that selects a project"*; this
   design gives the route, so the row is drawn as a link. A project row and a
   workspace row are different links: the workspace row re-reads the home, and
   the project row opens that project in the revision frame (§5.4).
4. **The revision frame is reached exactly as today** — a card's entry action
   opens that project's newest permitted round — but the frame now binds the
   workspace the card names, so a round opened from workspace B does not read
   workspace A's material. The top bar's project name and the six-phase rail
   stay; they are the frame's.
5. **Styles and conversations remain in the frame's scope.** A Skill is
   organization-wide (owner, 2026-12-13); a conversation is the open
   workspace's.

**Empty and refused states.** A new workspace has no projects; the home
draws the empty state `HomeProjects` already has (its import-the-first-manuscript
action). A
workspace the caller may not read (W2's case) is not listed at all, rather
than listed and refused; a workspace named by a stale hash lands on the
organization's default, the way a stale screen hash lands on the manuscript
list today.

---

## 6. Migration and coexistence with the single-workspace mode

### 6.1 The rule

**The current deployment is the one-workspace case.** There is no switch
between "single" and "multi"; there is an organization with one workspace,
which is every organization the day the migration lands, and an organization
with more than one once someone creates one. A local-first workspace (no
hosted configuration) resolves to a workspace whose row is created by the
same migration, in its local store.

### 6.2 Migration, additive and reversible

1. **Create `workspaces`** with `workspace_id`, `title`, `organization_id`,
   `owner_account_id` (nullable — a local-first workspace has no account),
   `current_task_id` (nullable), `created_at`.
2. **Backfill one row per distinct `(organization, workspace_id)`** found in
   `paper_projects`; the title defaults to the project's derived title or the
   string *"My workspace"*, and a row already naming a `workspace_id` keeps
   it.
3. **The first workspace's root keeps the directory the seam already
   resolves** — `<organization_id>/workspace` — so the material does not
   move and the adoption digest of
   `src/labcairn/hosted/migration.py` is unchanged. A second workspace's root
   is `<organization_id>/workspaces/<workspace_id>/`, created on demand.
   The default workspace's row records `root_kind = "legacy"`; every new row
   records `root_kind = "managed"`. **The column is the reversibility**: a
   rollback reads it, and a tool that re-runs the migration on a tree that
   already has workspaces adds no second row to a project.
4. **Carry the `current-task` selection** into the default workspace's
   `current_task_id`; the file is left in place and no longer read (§4.4).
5. **Re-migrate to head** on the next open, as the hosted seam already does;
   the backfill is a data step of the schema migration, not a second tool.

**Reversibility.** Every step adds a table, a column or a row; no existing
column is dropped and no material moves. Undo is `down_revision` plus deleting
rows `root_kind = "managed"` — and a second workspace's directory is empty by
construction until a project is created in it, so nothing a reader made is at
risk. This is the property the plan's *"a migration path from a local
workspace"* (§5.2) asks for, and it is what a witness checks (§9).

### 6.3 Coexistence

- Unscoped `/projects`, `/projects/cards`, `/conversations` keep answering
  against the **default workspace**, and a response's `workspace_id` is still
  the project's own, so a caller that reads `workspace_id` today reads the
  same value.
- A client that knows the new routes uses them and gets a scoped answer; a
  client that does not is correct for every one-workspace organization.
- The **default workspace** is the one whose `root_kind = "legacy"`; if a
  store somehow has none, the oldest `created_at` names it. A deployment that
  has never had a migration (a hand-built test store) binds the store's first
  workspace, which is the seam's current behaviour generalized.

---

## 7. Security, residency and privacy implications

1. **No new tenant boundary.** The organization is still the only tenancy
   key; the store path is still resolved from the authenticated membership
   and never from the request (`src/labcairn/api/request_context.py`). The
   workspace id is validated against a closed shape and looked up *inside*
   the organization's store, so a forged id addresses nothing rather than a
   sibling directory.
2. **Directory traversal is closed by construction.** The root comes from
   the row; the request supplies a key, not a path. W1 has nothing to
   traverse to; W2 adds a membership check before the row is read at all.
3. **Two accounts' isolation is unchanged** (plan §5.2's acceptance): the
   witness that two organizations cannot read each other's projects stays,
   and a new witness says two *workspaces* in one organization cannot read
   each other's material through the unscoped routes.
4. **Residency is the owner's (D5).** Today one organization is one file on
   one host; the design keeps every workspace of an organization in that
   file and that directory tree. A workspace on another host would be a
   per-workspace store and would revive W3's cost; the recommendation is to
   keep residency at the organization, which the owner already accepted on
   2026-12-13 (daily backups, 30-day retention).
5. **Backups and retention are per organization,** not per workspace; the
   daily backup copies the file and the directory tree, and a second
   workspace is more rows in the file and one more subdirectory. No backup
   rule changes.
6. **Deletion is a policy question, not a cascade.** Deleting a workspace
   with projects is refused (`ON DELETE RESTRICT`, §4.5); deleting a project
   still cascades its versions and conversations as today. A workspace's
   material directory is removed only when the workspace row is removed and
   it holds no project.
7. **The Skills decision stands.** Skills are organization-wide and
   selectable by every member; they are not workspace-scoped. A
   workspace-scoped Skill would be a different decision, and this design does
   not take it.
8. **The home carries no material.** Every route in §4 returns addresses and
   counts; the conversation's words stay in the store (the rule
   `docs/acceptance/home-workbench-backend-2026-12-10.md` states), so a
   multi-project read changes no disclosure surface.

---

## 8. The owner decisions this design depends on

**Decided by the owner on 2026-12-14: each answer is the recommendation the
right-hand column proposed.** The table now records the decision in place of
the recommendation, and keeps the alternative that was declined so a later
reader sees what the answer ruled out. The frontend card of the same day
(`docs/acceptance/multi-project-home-frontend-2026-12-14.md`) implements the
home against D6 and builds its workspace read against the contract D1 leaves
in place — `GET /workspaces` and the per-workspace reads — with fixtures; no
route is added by the frontend.

| # | decision | the owner's decision (2026-12-14) | what would have changed had the owner answered otherwise |
|---|---|---|---|
| D1 | **How is a workspace created?** | **CLI first** (`labcairn workspaces create`), the route after; the CLI already creates projects, and a route is the same card later. The home's new-project button therefore creates a project into the **open workspace** and never creates a workspace. | A route-first answer would have added `POST /workspaces` now and the CLI would wrap it. |
| D2 | **Is a workspace organizational (every member reads it) or personal (an access list)?** | **Organizational (W1)** — matches the organization tenancy key and the shared-Skills decision. Every member of the organization may read every workspace of it. | **Personal (W2)** would add a `workspace_members` table and a resolution step in every material read; the home would hide unreadable workspaces. |
| D3 | **How is a workspace shared or transferred?** | **Out of scope for the first card**; the owner column exists, and transfer is a later write. | If transfer were needed now, it would be a `POST /workspaces/{id}/transfer` with an audit row. |
| D4 | **May a project move between workspaces?** | **No**; `ON DELETE RESTRICT` and no move route. A workspace's project set is fixed for the first card. | A move route would have to re-root the project's material, a copy-and-verify like the adoption tool. |
| D5 | **Residency: one host per organization, or per workspace?** | **Per organization** — one store and one directory tree per organization, as the owner accepted on 2026-12-13. A workspace is a boundary inside that store, not a second store. | Per workspace would revive W3 and multiply backups and the accounts authority. |
| D6 | **Does the home filter by workspace, or group cards under a heading?** | **Group under a heading** — less new UI, and the workspace is visible as the group's own heading over its cards. | A filter chip would be a smaller change still; a separate workspace screen would be larger. |

**Decisions this design does not depend on, and does not reopen:** the
palette and composition (2026-12-13); Skills visibility (organization,
2026-12-13); the accounts model (2026-12-10); session lifetimes; the hosted
store's file layout.

---

## 9. The witnesses the implementing card will need

Each property the design states gets a test that fails when the property is
broken, in the project's own habit (*claims are measured, not asserted*).

1. **Scope**: a project created in workspace B is not in workspace A's
   `GET /workspaces/{id}/projects/cards`, and is in B's. Two workspaces, one
   store.
2. **Isolation**: a second organization's store cannot be reached through a
   workspace id — the forged-id case answers `404`/refusal, not another
   directory's material.
3. **Default**: an unscoped `/projects` answers the default workspace's
   projects, and its rows' `workspace_id` is the project's own (the
   coexistence half of §6.3).
4. **Migration**: a store holding projects with free-string `workspace_id`s
   migrates to one `workspaces` row per distinct id, the legacy directory is
   unchanged, and a re-run adds nothing (idempotence). A mutation that drops
   the backfill reddens it.
5. **Reversibility**: the `down` revision on a tree with one managed
   workspace returns it to a store without a `workspaces` table, and no
   material file is deleted.
6. **Current task**: two workspaces hold different current tasks, and a
   revision run in one lands its output under that workspace's output
   directory.
7. **The home**: selecting a workspace row re-reads the cards and
   conversations; a stale hash lands on the default; the empty workspace
   draws the empty state.
8. **The rail's links**: a project row is a link that opens that project's
   round in its own workspace (the row was a row because there was no route;
   the witness is that the route exists and the link changes the frame's
   project).

A mutation check backs the two that could go quiet — the backfill and the
forged id — because a scope witness that passes for the wrong reason is the
failure this project has caught before.
