# The Skills library: whose styles exist, and which one this round uses

**Written:** 2026-12-10.
**For:** the owner, and the windows that take the next two cards.
**Scope:** the interface of the Skills library — where it sits, what each
surface shows, **the contract it needs from the service**, and what it must
not claim — followed by **the backend as a plan**. This document changes no
code.
**Branch:** the Skills library card's own worktree branch.
**Status:** design only. **The backend is not implemented this round.**
The standing rule the card was reordered under is that the frontend and the
backend are split, the frontend comes first, and the backend is wired in
only after the owner has seen the interface. Section 10 is what the backend
card implements against, after that.

**Amended 2026-12-13: user-facing distillation is closed for the initial
trial.** The product is still a design under a small trial, and
self-service distillation stays closed while it runs; reopening it is a
future decision for when the trial expands. This document's §2.1 (`+`
button), §2.3 (the distil dialog) and the flow row that names the dialog
therefore do not describe the current app: those surfaces were removed so
that no page offers to create a style. The library is curated by the
operator and served from the server — operator-side distillation remains
the intended path — and a member picks a style in the library, picks one
while revising, and downloads one the server provides (the download
contract is `web/src/skills/download.ts`, and §2.2's footer carries the
button). The consent rule of 2026-12-13 governs the operator's curation on
the service, not a control in the app. Section 10's backend plan still
describes the operator-side workflow, and the request contract it names is
unchanged.

**The home design it sits in:** `docs/design/home-workbench-2026-12-10.md`
on branch `claude/quirky-shtern-79e125`, and its prototype at
`E:/labcairn-local/design-review-20261209/home-workbench/`.
**The prototype:** `E:/labcairn-local/design-review-20261209/skills-library/index.html`,
nine states in both themes, with screenshots in `.../skills-library/shots/`.
**The record of this round:**
`docs/acceptance/skills-library-2026-12-10.md`.

## 0. What a Skill is, and what it is not

A Skill is a **revision style distilled from papers a mentor marked up**:
the kinds of edits they make, their phrasing moves, and the decisions
recorded on their feedback. It is not a person's raw material, and it holds
no person's name. A skill is called by a **role pseudonym** — `advisor-2`,
`reviewer-b` — and what it stores is counts over closed vocabularies plus
the ids of the chain rows those counts came from.

That is the plan's own definition (Phase 5, section 5.4), and it decides
almost everything about the interface: a skill can be *listed* by a
pseudonym and a count, it can be *opened* as a page of counts, and it can
be *chosen* for a round. It cannot be searched by a person's name, because
it has none, and it cannot show a sentence of the manuscript, because it
keeps none.

## 1. What the screen is for

Three things, and no others:

1. **See whose styles exist.** The home's left sidebar lists the
   organization's skills with their counts.
2. **Choose one for a round.** A paper uploaded later selects a skill; the
   choice can be made at upload, from the home's composer, or on the review
   desk, and all three are the same choice.
3. **See what a style is made of.** A detail sheet shows the counts, the
   provenance, and the lines the agent's prompt carries.

Everything else the reference products put beside "skills" — a marketplace,
ratings, sharing outside the organization, a person's profile — is left
out, for the reason the home design gives: *everything the reference
screen offers that LabCairn does not have is left out.*

## 2. Where it lives

The screen is drawn in the home design's language: a warm desk, sheets on
it, one blue pencil. The prototype imports the home prototype's stylesheet
verbatim, so the two cannot drift in their tokens.

```
+------------+-------------------------------------------------------------+
| sidebar    | main                                                        |
| 15rem      |                                                             |
|            |  greeting                                                   |
| [new]      |  +-------------------------------------------------------+  |
|            |  | composer: ... · [style chip] · [model chip] · send    |  |
| PROJECTS   |  +-------------------------------------------------------+  |
|  project A |  quick prompts                                              |
|            |  your projects                                              |
| STYLES  +  |  +--------------+ +--------------+ +--------------+         |
|  advisor-2 |  | project A    | | project B    | | project C    |         |
|  reviewer-b|  +--------------+ +--------------+ +--------------+         |
|  advisor-1 |                                        [the Skill sheet]     |
| CONVERSA-  |                                                             |
| TIONS      |                                                             |
+------------+-------------------------------------------------------------+
```

### 2.1 The sidebar's styles section

Between **Projects** and **Conversations**, a section titled *styles*:

- **One row per skill**: the role pseudonym, and one fact — how many papers
  it was distilled from and how many tracked changes it counts
  (`2 papers · 208 changes`). An archived skill carries an *archived* tag
  instead of the count, so that the name is never cut off to make room.
- **A `+` at the section's title.** The one way a skill comes into being:
  it opens the distil dialog. **Closed for the initial trial (2026-12-13)**
  — the button is gone and the shelf is read-only; the operator feeds it.
- **The list is the organization's.** A skill of another organization is
  not in it, and asking for one by id is answered as a skill that is not
  there. There is no "shared with me" and no "public" state to draw.

### 2.2 The Skill detail

A sheet on the right of the home, the sibling of the record sheet. It
opens from a sidebar row, from the review desk's chip, or from the
composer's chip.

- **Header.** The pseudonym, a version chip (`v2`), a status chip
  (*active* or *archived*), and how many rounds currently select it.
- **Six counts.** Source papers, versions, comments, tracked changes,
  decisions, applied edits. These are the skill row's own counts, not a
  second set computed by the page.
- **Three families of bars.**
  - *Edit kinds* — per tracked change: insert, delete, move.
  - *Phrasing moves* — per paragraph the marker touched: add, cut,
    compress, expand, reword, reorder. The sheet says what a move is, in
    one line under the heading, because "compress" is a number the reader
    has to be able to check against the manuscript.
  - *Decision patterns* — per recorded decision: the review's verdict
    (accepted, partly accepted, rejected, pending) or the chain's response
    state (addressed, partially addressed, not addressed, pending), or
    *undecided* where neither exists.
- **Every label is drawn, zero counts included.** A zero is information: a
  marker who never moved text says `reorder 0`. A page that hid the zeros
  would leave the reader unable to tell a label that was not counted from a
  label that does not exist.
- **Provenance.** The four counts again, by kind of chain row, with one
  sentence: every count traces to a row id in the chain, and the sheet
  shows the totals rather than thousands of ids.
- **The prompt the agent reads.** The lines the service composes, shown
  verbatim and in the service's own English. The interface translates the
  *labels* in the bars; it does not translate the prompt, because the
  prompt is what the model receives. An archived skill shows no prompt: it
  is not consulted.
- **One guard note.** "A revision style distilled from papers a mentor
  marked up; the pseudonym is a role, not a name. A skill keeps counts and
  source ids; it keeps no manuscript text and no person's name."
- **Footer.** *Archive* (a ghost button, with what archiving means said
  beside it) and *Use for this round* (the primary action). An archived
  skill has neither: it cannot be selected. **Amended 2026-12-13:** the
  active footer also carries *Download*, which saves the server-provided
  skill as the service's own JSON document under the service's own name;
  the contract is `web/src/skills/download.ts`, and an archived skill still
  has neither footer action.

### 2.3 The distil dialog

**Closed for the initial trial (2026-12-13).** Self-service distillation
is closed while the product's small trial runs, and reopening it is a
future decision: this dialog and the sidebar's `+` were removed, and no
page offers to create a style. What follows describes the operator-side
workflow, which is the intended path and which the service's API still
supports; the app does not draw it.

Opened from the sidebar's `+`. It asks for two things and says what each
is for.

- **Which papers.** A checkbox row per paper project, with the facts the
  project card already shows (versions, opinions). A project with no round
  is listed and not selectable.
- **What to call it.** A text field for the role pseudonym, with the rule
  under it: it starts with one of `advisor`, `reviewer`, `mentor`,
  `editor`, `chair`, `coauthor`, `lab`, `panel`, `journal`, followed by
  lowercase segments joined by hyphens. **A person's name is refused**, and
  the refusal says so. Distilling again under a name the organization
  already uses writes the next version.
- **One line on what is read and what is kept.** Only authorized papers are
  read; what is kept is counts and source ids, not text.

### 2.4 Choosing a skill for a round

A round is a paper and a version, and it selects at most one skill. The
same picker appears in three places, and it is the same selection:

- **At upload.** The import screen gains a card after the file chooser:
  *which style for this round?* One radio row per active skill, with its
  counts and version, and *not now* — which is allowed.
- **From the composer.** A *style* chip sits beside the model chip and
  opens the picker. It acts on the newest round of the project the
  conversation is about, and the picker says so. A reader who changes it
  here and then opens the review desk sees the same choice there.
- **On the review desk.** The top bar's right region carries a chip —
  *style advisor-2* — between the phase rail and the next step. It names
  the round's selection; clicking it opens the detail sheet.

## 3. States

| state | how it is drawn | shot |
|---|---|---|
| the sidebar list | one row per skill with its count; the row of the open skill is active | `s1` |
| the Skill detail | the sheet, with the three families, the provenance, the prompt lines and the guard note | `s2` |
| distilling | closed for the initial trial (2026-12-13): no state draws a dialog | — |
| downloading | the detail sheet's footer saves the server-provided skill | — |
| no skills yet | the section says there are none and that the styles will appear here; no sample data | `s4` |
| not signed in | the section says the library belongs to an organization and that signing in shows its skills; no list, and no "empty" | `s5` |
| choosing at upload | the import screen's card, one radio row per active skill and *not now* | `s6` |
| choosing from the composer | the style chip and its picker, saying which round it acts on | `s7` |
| the review desk | the top bar's chip naming the round's skill | `s8` |
| an archived skill | the sheet with an archived banner, no prompt lines, and no way to select it | `s9` |

Two more states are the service's own and are drawn by the frame's existing
notice, not by this design: **the service did not answer** (a notice in the
frame's own words, and no rows — an empty list and a failed read are
different things), and **the service refused** (the refusal's own reason,
quoted).

## 4. The contract: what the interface needs from the service

This section is what the backend card implements against. It is a contract
of **shapes and reads**, not of implementation: nothing here says how a
skill is stored or how it is distilled (that is section 10).

### 4.1 The shapes

```
SkillSummary {
  skill_id: string                 // opaque; the id a round selects
  organization_id: string          // the owning organization
  display_name: string             // a role pseudonym, never a person's name
  version: number                  // 1, 2, ...; a version is immutable
  status: 'active' | 'archived'
  source_project_count: number
  source_version_count: number
  feedback_event_count: number     // the marker's comments that were read
  revision_event_count: number     // the marker's tracked changes that were counted
  decision_count: number           // decision rows counted (verdicts + chain judgements)
  edit_action_count: number        // the marker's applied edits answering those comments
  selected_round_count: number     // rounds that currently select this skill
  created_at: string               // ISO-8601, UTC
  archived_at: string | null
}

SkillDetail extends SkillSummary {
  edit_kinds:         { label: string, count: number }[]   // the whole vocabulary, zeros included
  phrasing_moves:     { label: string, count: number }[]
  decision_patterns:  { label: string, count: number }[]
  unplaced_change_count: number    // counted changes the reader could not place in a paragraph
  provenance: { source_kind: 'feedback_event' | 'revision_event' | 'decision' | 'edit_action',
                source_count: number }[]
  prompt_summary: string[]         // the lines the agent's prompt carries, verbatim
}

RoundSkillSelection {
  project_id: string, version_id: string, skill_id: string,
  organization_id: string, selected_by: string, selected_at: string
}

AgentPrompt { text: string, skill_id: string | null,
              skill_display_name: string | null, skill_version: number | null }
```

### 4.2 The labels

The three families are closed vocabularies the service owns. The interface
translates them and draws a label it does not know as it arrives.

| family | labels |
|---|---|
| edit kinds | `insert`, `delete`, `move` |
| phrasing moves | `add`, `cut`, `compress`, `expand`, `reword`, `reorder` |
| decision patterns | `verdict_accepted`, `verdict_partly_accepted`, `verdict_rejected`, `verdict_pending`, `response_addressed`, `response_partially_addressed`, `response_not_addressed`, `response_pending`, `undecided` |

**Each list carries the whole vocabulary, zero counts included.** A list
that omitted the zeros would make the page decide what "not counted" looks
like.

### 4.3 The reads and the writes

Every route acts for a signed-in person: the account session travels in
`X-Labcairn-Session` (or the account cookie), and the organization is read
**from the session and is never a parameter**. A request with no session
is refused (`session_missing`); a session that is not good is refused, not
downgraded. Every mutating route is also behind the service token, as every
other mutating route is.

| the surface | the route | request | answer | what the page uses |
|---|---|---|---|---|
| sidebar list | `GET /skills` | — | `SkillSummary[]`, newest version of each name, by name | `display_name`, `source_project_count`, `revision_event_count`, `status` |
| detail sheet | `GET /skills/{skill_id}` | — | `SkillDetail` | every field |
| distil dialog | `POST /skills` | `{ display_name, project_ids[], version_ids[]? }` | `SkillDetail`, `201` | the refusal's `reason` on failure |
| archive | `POST /skills/{skill_id}/archive` | — | `SkillDetail` | `status`, `archived_at` |
| the three pickers | `PUT /review/round/skill` | `{ project_id, version_id, skill_id }` | `RoundSkillSelection` | — |
| clearing a picker | `DELETE /review/round/skill?project_id=&version_id=` | — | `204` | — |
| the desk chip | `GET /review/rounds`, `GET /review/round` | as today | as today, plus `skill_id: string \| null` on each round | `skill_id` |
| the composer chip | `POST /conversations/{id}/messages` | as today | as today, plus `agent_prompt: AgentPrompt` | `agent_prompt.skill_id` |

**The round read names the skill; it does not carry it.** The desk's chip
gets an id from the round and asks the library for the name, so that a
round's listing can be shown to anyone who may read the round without
showing them another organization's style.

**The list shows the newest version of each name.** An older version is
reachable by its `skill_id`, and a round that selected one keeps it.

### 4.4 The refusals the page branches on

A refusal is the service's existing `{ reason, message }` body. The reasons
this design depends on:

| reason | when | what the page does |
|---|---|---|
| `skill_not_found` | no such skill **for this organization** — which is also the answer for another organization's skill | the list refreshes; the sheet says it is not there |
| `skill_name_not_a_role` | the display name is not a role pseudonym | the dialog shows the rule under the field |
| `skill_version_not_in_project` | a named version is not one of the papers' | the dialog marks the version |
| `skill_material_not_found` | a version's material is not in the ledger | the dialog shows the refusal |
| `skill_without_source` | the marker left no tracked change in the versions named | the dialog says so and offers other papers |
| `skill_not_active` | the skill is archived | the picker drops it; the sheet shows the archived state |
| `skill_selection_not_found` | the round holds no selection of this organization to clear | the chip shows no selection |
| `permission_denied`, `consent_*` | the policy or the project's grant does not cover the material | the dialog shows the refusal's own words |
| `chain_project_not_found` | the project is not in the store | the dialog refreshes its papers |

## 5. What the screen must not claim

- **Not "whose style".** A pseudonym is a role. The page never says a
  skill belongs to a person, and never offers a field for a person's name.
- **Not "the agent has already followed it".** The prompt carries the
  skill's summary; the conversation transport is not built, and the agent's
  reply is deferred. The sheet says what the agent *would read*, and the
  send says the reply is deferred.
- **Not "this is how the mentor decides".** The decision patterns count
  the decisions recorded **on** the marker's feedback — a review verdict, or
  the chain's judgement about whether a change answered a comment. The
  marker's own choices are what the edit kinds and phrasing moves count.
- **Not "all changes".** The counts are the tracked changes the chain
  attributes to the `advisor` actor kind. A change with no recorded actor,
  or one recorded against a student or a model, is not counted.
- **Not another organization's styles.** Not in the list, not in the
  picker, not in the prompt.
- **Not a recommendation.** A picker orders by name. It does not rank, rate
  or suggest a style for a paper, because nothing in the service measures
  which style suits which manuscript.

## 6. Decisions, and the alternatives rejected

**A section in the sidebar, not a separate page.** The home design's own
reason for a sidebar is that a list gives a thing a secondary place. The
plan puts the Skills list "on the left of the home workbench, beside the
projects". Rejected: a top-level page, which would make a library of counts
look like a destination; and a tab inside a project, which would hide the
styles a reader has not yet used.

**A sheet for the detail, not a full page.** A skill is read beside the
thing it will be used on. Rejected: a route of its own, which loses the
project the reader was looking at.

**The same picker in three places.** Upload, composer and desk all write
one selection, and each says which round it acts on. Rejected: a picker
only at upload (the desk could not change it) and a picker only on the desk
(the first thing the agent reads would be unstyled).

**The whole vocabulary, zeros included.** Rejected: showing only the
labels that were counted, which reads as though the others do not exist.

**The prompt shown verbatim.** Rejected: a translated prompt, which would
show the reader something the model does not receive.

## 7. What this design does not do

- **It does not implement.** No `web/src` screen is written on this card.
- **It does not implement the backend.** No table, no route, no
  distillation. Section 10 is the plan for the card that does.
- **It does not design the review desk's suggestion prompt.** The plan puts
  the skill into the home conversation's prompt; the desk's own suggestion
  loop does not consult it yet, and the design says so rather than drawing
  a desk that implies it does.
- **It does not show a skill's history.** The contract lists the newest
  version of each name; older versions are reachable by id. A version
  history is a later card.
- **It does not resolve who may distil or archive.** The plan lets any
  member of the organization do both; whether that is the rule is the
  owner's.

## 8. The owner's decisions this design waits on

1. **Is this the direction to implement?** The nine states above, in the
   home design's language.
2. **Visibility.** The plan's provisional default is *shared within the
   organization, and with nobody else*, and the design draws only that. A
   private or a public skill would be a different list and a different
   picker.
3. **Which papers may be distilled.** The design shows the papers the
   service would allow — those whose material the policy permits and whose
   project names a grant in force — and asks no further question on the
   screen. Whether a grant's purpose should have to say "derive a reusable
   style" is the plan's open question, and the dialog's one sentence about
   authorization would change with the answer.
4. **The role words.** The pseudonym's vocabulary is closed in the plan
   (`advisor`, `reviewer`, `mentor`, `editor`, `chair`, `coauthor`, `lab`,
   `panel`, `journal`). The dialog prints it; a wider vocabulary is one
   constant.

## 9. Where this lives

| what | where |
|---|---|
| this specification | `docs/design/skills-library-2026-12-10.md` |
| the prototype | `E:/labcairn-local/design-review-20261209/skills-library/index.html` |
| its screenshots, both themes | `E:/labcairn-local/design-review-20261209/skills-library/shots/` (`s1`–`s9`, `-light` and `-dark`) |
| the generator that imports the home stylesheet | `E:/labcairn-local/design-review-20261209/skills-library/build.py` |
| the home design and prototype | `docs/design/home-workbench-2026-12-10.md` (branch `claude/quirky-shtern-79e125`), `E:/labcairn-local/design-review-20261209/home-workbench/` |
| the record of this round | `docs/acceptance/skills-library-2026-12-10.md` |

## 10. The backend, as a plan for the next card

This section is the backend card's brief. It was written from a draft
implementation that was made and measured on this branch and then taken
out of the tree, because the backend waits for the interface to be
confirmed; the record says what the draft measured, and where the draft is
kept outside the tree. **Nothing in this section is in the repository.**

### 10.1 The tables (migration `0041`, after `0040_accounts`)

Six tables, and no column on an existing one. The style summary is three
child tables rather than one text column, so that the rule "a skill keeps
counts and ids, never text" is held by the schema: **no column in any of
these tables can hold a sentence of a manuscript.** The free-text columns
are ids, a bounded display name the service shapes as a role pseudonym, and
closed vocabularies the CHECK constraints hold.

**`skills`** — one row per version of one skill.

| column | type | rule |
|---|---|---|
| `id` | integer | primary key |
| `skill_id` | text | unique; the id a round selects |
| `organization_id` | text | references `organizations.organization_id`, indexed |
| `display_name` | varchar(64) | the role pseudonym |
| `version` | integer | `>= 1`; unique per `(organization_id, display_name, version)` |
| `status` | varchar(16) | `active` or `archived` |
| `source_project_count`, `source_version_count` | integer | `>= 1` |
| `feedback_event_count`, `decision_count`, `edit_action_count` | integer | `>= 0` |
| `revision_event_count` | integer | `>= 1` — a skill with no marker change is not a skill |
| `unplaced_change_count` | integer | `>= 0` |
| `created_at` | UTC text | |
| `archived_at` | UTC text, nullable | present exactly when `status = 'archived'` |

**`skill_edit_kinds`** (`skill_id`, `kind`, `event_count`) and
**`skill_phrasing_moves`** (`skill_id`, `move`, `paragraph_count`) and
**`skill_decision_patterns`** (`skill_id`, `pattern`, `feedback_count`) —
one row per label that was counted, unique per `(skill_id, label)`, with
the label checked against the vocabulary and the count `>= 1`. The zero
counts the page draws are not stored.

**`skill_sources`** (`skill_id`, `source_kind`, `source_id`) — one row per
chain row a count came from; unique per `(skill_id, source_kind,
source_id)`; `source_kind` in `feedback_event`, `revision_event`,
`decision`, `edit_action`. **`source_id` is the chain's own id, never a
copy of what the row says.**

**`round_skill_selections`** (`project_id`, `version_id`, `skill_id`,
`organization_id`, `selected_by`, `selected_at`) — unique per
`(project_id, version_id)`: a round selects at most one skill, and
selecting again replaces the row. The `skill_id` names **one version**, so
what a round selected is still true after the organization distils the next
version. `selected_by` is an account id.

A version is immutable. Distilling again under a name the organization
already uses writes version *n+1* beside version *n*; only `status` and
`archived_at` ever change.

### 10.2 The distillation

**The gates, asked before the first row is read.** A distillation that read
a denied version and refused afterwards would have read the material it
says it may not read.

1. the organization exists; the display name is a role pseudonym;
2. every named project exists; every named version belongs to one of them
   (no `version_ids` means every version of every named project);
3. every version's material is in the ledger, and **the policy permits all
   of them** under `source.inventory` — all, not the first that passes;
4. **the grant the project names is in force** for `store_read` / `read` on
   that project — the check `record_version` and the review binding run.
   **Provisional:** the five purposes are a closed set and none says
   "derive a reusable style"; the read purpose is what every existing
   project carries, so it is the default. The owner decides whether a
   purpose of its own is needed, and the answer is one constant.

**The inputs, read through the application layer's own chain operations.**

| input | what is read | what is kept |
|---|---|---|
| tracked changes | `read_revision_events`, then `read_revision_sources` for the actor | the changes whose chain-recorded `actor_kind` is `advisor` — the role, never the name a file records. A change with no recorded actor, or one against a student or a model, is not counted |
| comments | `list_feedback_events` per version, grades `observed` and `human_verified` | their ids and their versions |
| decisions | `review_decisions` rows, and `read_response_links` (a new layer read that returns each link with its own id) | one pattern per row: a review verdict where one exists, a chain response state otherwise, and `undecided` for a comment with neither |
| applied edits | `read_edits` for those comments, `actor_kind = advisor` | their ids |

**The derivation** is pure and lives in its own module, below the
application layer: a `MarkerChange` carries a text **length**, never text.

- *Edit kinds*: `ins` to insert, `del` to delete, `moveFrom`/`moveTo` to
  move. A change whose kind is `formatting_only` or `empty_marker` carries
  no judgement and is not counted; `whitespace_only` is.
- *Phrasing moves*, one per `(version, paragraph)` the marker touched:
  a move if text moved; otherwise, with both an insertion and a deletion,
  **compress** when the deleted characters exceed the inserted by more
  than a tenth, **expand** when the inserted exceed the deleted by more
  than a tenth, **reword** otherwise; **add** when only inserted; **cut**
  when only deleted. The comparison is integer arithmetic against one
  constant. A change the reader could not place in a paragraph is an edit
  and in no move, and is counted in `unplaced_change_count`.
- *Decision patterns*: the counts per label. **This counts the decisions
  recorded on the marker's feedback, not the marker's own decisions**; the
  marker's own choices are what the other two families count. The page says
  so.

**The outputs** are the skill row, the non-zero counts, and the provenance
rows, written in one transaction that commits.

### 10.3 Selection, and the prompt

- **Selection.** `select_round_skill` refuses a skill of another
  organization (as one that is not there) and an archived skill (with its
  own reason), requires the round to be a version of the project, and
  replaces whatever the round selected. `clear_round_skill` removes the
  organization's own selection.
- **The round's read.** `list_review_rounds` and the round address read
  gain `skill_id`, filled from the selection rows.
- **The prompt.** The home conversation's `send_conversation_message`
  composes and returns an `AgentPrompt`: the standing instructions, the
  project's id, and — when the conversation's project has a newest permitted
  round whose selection is a skill **the requesting organization owns and
  has not archived** — that skill's summary lines. A request with no
  session names no organization and gets no skill; a request whose session
  is not good is refused, not downgraded. **Nothing is sent:** the product
  has no conversation transport, and `reply_deferred` stays true.
- **A read that is not there yet.** The review desk's own suggestion loop
  does not consult the skill. The plan's first card wires the home
  conversation only, and says so.

### 10.4 Visibility — the provisional default

**A Skill is shared within its organization and with nobody else.** Every
read and write names the organization asking, taken from the session; a
skill of another organization is answered as a skill that is not there
(`skill_not_found`, the same answer as for an id nobody holds). The round's
read returns the selection's id to anyone who may read the round, and the
prompt path resolves it only for the organization that owns the skill.
This is the plan's open question 7, and the default is **the owner's to
confirm**.

### 10.5 The witnesses the next card writes

Two files, added to the shard list with costs measured on a runner.

**`tests/test_skill_library_style.py`** — the pure derivation, against
values: the three moves and the tenth either way; a move overriding a
compression; a paragraph index in two versions being two paragraphs; a
change that carries no judgement not counted; a whitespace change counted;
a change with no paragraph being an edit and no move; an unknown kind
refused rather than dropped; the verdict winning over the response state;
an unknown verdict or state refused; a label outside the vocabulary
refused; the rendered summary carrying counts and the pseudonym only.

**`tests/test_skill_library_api.py`** — through the API, over a real chain
built by the chain's own fixture, with two accounts in two organizations:
the marker's hand and not the student's; every provenance row resolving in
the chain and the counts agreeing with it; **no stored value holding any
twelve-character run of the manuscript, the comment's words, or either
name**; the prompt lines; a second distillation being the next version; a
source with no marker hand refused; a display name that is not a role
refused; a source the policy denies refused with nothing stored; a project
that names no grant refused; a withdrawn grant refused; a version the
projects do not hold refused; a project the store does not hold refused; a
request without a session refused; another organization's skill answered as
one that is not there in the list, the detail, the selection and the
archive; a round selecting a skill and the round read returning it; a round
selecting at most one; an archived skill not selected and keeping its
record; clearing a selection, and clearing twice refused; another
organization unable to clear it; the prompt carrying the selected skill's
summary; the prompt carrying no skill where none was selected, where there
is no session, and for another organization; an archived skill no longer
consulted while the round still names it; a presented session that is not
good refused rather than downgraded.

**The mutation checks.** One mutation per property, applied in place, the
witness run, the file restored. The draft's script lists 23: the marker's
filter counting every attributed change; the provenance rows not written; a
comment's words stored as its provenance id; the display name accepting
any string; the policy not asked; the named grant not checked; a source
with no marker hand accepted; the versions named ignored; a second
distillation reusing version 1; the list route not requiring a session; a
skill found without its organization; the round read not returning the
selection; selecting again adding a row; an archived skill selectable;
clearing leaving the row; another organization able to clear; the prompt
omitting the summary; the prompt path ignoring which organization asks; a
request with no session given the selection's organization; an archived
skill still consulted; a presented bad session treated as none; a change
with no judgement counted; the tolerance dropped from the compression test.
**The next card reruns the script and reads the tally to the end** — the
draft's run was not read past the ninth before the backend left the tree.

### 10.6 What the draft found, and the next card should not rediscover

- **The skill row is flushed before the rows that name it.** The tables
  declare no ORM relationship, and the unit of work orders the tables it
  writes by relationships and by nothing else, so left alone it inserts the
  counts before the skill and the foreign key refuses. The draft's
  `session.flush()` between the two makes the order the schema's own.
- **A test that reads through the chain's own session leaves the write lock
  held.** The engine opens every transaction `IMMEDIATE`, reads included;
  the next request's forked session then waits until it reports the
  database as locked. The draft's tests read inside a helper that rolls
  back.
- **The pilot store is at revision `0035`** (read 2026-12-10 from
  `E:/labcairn-local/pilot-ws/labcairn.db`): it has no organizations table,
  and its ten projects name ten active `store_read` / `read` grants. A
  distillation against it needs the store migrated to head and an
  organization — both writes to a live store, and the owner's to authorize.
- **Adding a test file moves the shard file and the workflow's narration
  together.** `tests/test_ci_shard_coverage.py` pins the narration's
  Windows figure to the table, and `make_ci_shards.py` can put the
  `together` group in two shards; the draft repaired that by hand and
  adjusted the partition by single moves. The costs must come from a
  runner: the draft's two files were registered with local estimates, which
  the narration must then say.

### 10.7 The decisions the backend card takes to the owner

1. **Visibility** — the provisional default is organization-shared
   (section 10.4).
2. **Which papers may be distilled**, and under what purpose — the read
   purpose today, with the question of a purpose of its own open
   (section 10.2).
3. **Who may distil and who may archive** — any member of the organization,
   provisionally. **Answered 2026-12-13 for distillation:** the operator
   curates and the service serves, and `POST /skills` now admits only the
   deployment's configured operators (2026-12-14); archiving stays with any
   member as built.
4. **Whether a distilled skill needs a second reader** before it can be
   selected. The pilot's rule memory requires one for a model's proposed
   rule statement; a skill's summary is arithmetic over authorized rows and
   holds no paraphrase, so the draft's default is that it does not.
5. **The role words** — the closed vocabulary of the pseudonym's first
   segment.
