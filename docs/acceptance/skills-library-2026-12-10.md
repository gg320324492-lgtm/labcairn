# The Skills library: the interface, its contract, and the backend as a plan

**Kind:** design record. **Date:** 2026-12-10.
**Tree:** `main` at `44b82b8b` plus this record's commit and the
specification beside it. **No other file in the tree differs from `main`.**
**What this is:** what the Skills library's interface is, the contract it
needs from the service, the backend plan that follows it, and what is
deferred. The backend is **not** in the tree.

## 1. What this round delivered

| what | where |
|---|---|
| the specification: the interface, the contract, and the backend as a plan | `docs/design/skills-library-2026-12-10.md` |
| the browsable static prototype, nine states, both themes | `E:/labcairn-local/design-review-20261209/skills-library/index.html` |
| its screenshots, 18 PNG (`s1`–`s9`, `-light` and `-dark`) | `E:/labcairn-local/design-review-20261209/skills-library/shots/` |
| the generator that imports the home prototype's stylesheet | `E:/labcairn-local/design-review-20261209/skills-library/build.py` |

The nine states are the home sidebar list, the Skill detail, the distil
dialog, the sidebar with no skills yet, the sidebar when not signed in, the
choice at upload, the choice from the composer's chip, the review desk's
chip, and the detail of an archived skill.

**No migration, no route, no table, no distillation, no `web/src` change
is in this commit.** The specification and this record are the whole of it.

## 2. Why the backend is not here

The backend was drafted on this branch first, with witnesses, and then
taken out of the tree on the same day. On 2026-12-10 the session that
opened this card relayed the owner's standing rule: **frontend and backend
are split, the frontend comes first, and the backend is wired in only after
the owner has seen the interface.** The rule was acted on as relayed; the
tree carries the design, and the backend is section 10 of the
specification.

The draft was not thrown away. It is kept **outside the repository** at
`C:/Users/pc/AppData/Local/Claude-3p/side-session-notes/local_e29238d5-af12-4889-ae81-3c18e4518d19/skills-library-backend-draft-2026-12-10/`,
with a `README.md` that says what it is, how to restore it, and what was
measured on it. It is a draft, not a reviewed change, and the next card
re-checks it against the specification's contract.

## 3. The contract the interface needs

The specification's section 4 is the contract; in short:

- **Shapes.** `SkillSummary` (id, organization, role pseudonym, version,
  status, six source counts, how many rounds select it, two timestamps),
  `SkillDetail` (the three families of `{label, count}`, the unplaced
  change count, provenance counts by kind, and the prompt lines),
  `RoundSkillSelection`, and `AgentPrompt`.
- **Labels.** Three closed vocabularies the service owns — edit kinds
  (`insert`, `delete`, `move`), phrasing moves (`add`, `cut`, `compress`,
  `expand`, `reword`, `reorder`) and decision patterns (four review
  verdicts, four chain response states, `undecided`) — each list carrying
  **the whole vocabulary, zero counts included**.
- **Reads and writes.** `GET /skills`, `GET /skills/{skill_id}`,
  `POST /skills`, `POST /skills/{skill_id}/archive`,
  `PUT /review/round/skill`, `DELETE /review/round/skill`, plus
  `skill_id` on the round reads and `agent_prompt` on the conversation
  send. Every route acts for a signed-in person, and **the organization is
  read from the session and is never a parameter.**
- **Refusals.** Nine reasons the page branches on, each mapped to what the
  page does; the two that matter most are `skill_not_found` — which is
  also the answer for another organization's skill — and
  `skill_name_not_a_role`.

## 4. The backend plan

The specification's section 10 is the backend card's brief. It says:

- **six tables** (migration `0041`), with the style summary as three child
  tables of counts so that no column can hold a sentence of a manuscript,
  a version as an immutable row, one provenance row per chain row, and a
  round's selection unique per `(project, version)`;
- **the distillation**: its four gates asked before the first row is read
  (role pseudonym, versions, the policy on every version's material, the
  project's grant in force), its four inputs read through the application
  layer's chain operations and filtered by the chain's `advisor` actor
  kind, a pure derivation that measures character lengths and never keeps
  text, and its outputs written in one transaction;
- **selection and prompt**: a round selects at most one skill, the round
  reads return the selection's id, and the home conversation's prompt
  carries the selected skill's summary for the requesting organization
  only — composed, not sent;
- **the witnesses** the next card writes, and 23 mutation checks;
- **three findings** from the draft that the next card should not
  rediscover.

## 5. The provisional visibility default

The plan's answer to the Phase 5 plan's open question 7 is: **a Skill is
shared within its organization and with nobody else.** A skill of another
organization is answered as a skill that is not there, in the list, the
detail, the selection and the archive; the prompt path resolves a round's
selection only for the organization that owns the skill. The interface
draws only this default. **It is the owner's to confirm**, and a private
or a public skill would be a different list and a different picker.

## 6. What was checked

- **The prototype renders.** The screenshot tool reported `brokenImages: 0`
  for both themes, and each of the nine frames was captured in light and in
  dark (18 files). The frames were read by eye and corrected where the
  first drawing was wrong: the archived row's name was cut off by its tag,
  the detail sheet's guard note fell below the fold, the composer's picker
  did not sit under its chip, and the desk's chip overlapped the next-step
  label.
- **The specification is English and holds zero Han characters and zero
  fullwidth punctuation** (measured over the file).
- **The tree is `main` plus two documents.** `git status` shows no other
  change; the generated TypeScript types, the web fixtures, the shard
  file and the workflow narration are back at `main`'s.

**What was measured on the draft, before it left the tree** — a record of
the draft, not of the repository: the two new test files passed 47 tests;
the touched suites passed 417 with 1 skipped and 2 pinned tests that the
contract change makes stale, both then updated; `ruff check .`,
`ruff format --check .` and `mypy` were clean; the web suite passed 644
tests in 59 files with `tsc` and prettier clean. **The mutation script's
tally was not read to the end**, and **there is no whole-suite
measurement**: a whole-suite run was started and stopped at about a fifth,
because the tree was about to change. The draft's `README.md` carries these
figures.

## 7. What is deferred

- **The backend** — every table, route, operation and witness. It waits
  for the owner to see the interface.
- **The implementation of the interface** — no `web/src` screen. The
  home workbench itself is design-only, and this design sits in it.
- **The review desk's suggestion prompt.** The plan wires the home
  conversation's prompt only; the desk's own suggestion loop does not
  consult a skill yet, and the design says so rather than drawing a desk
  that implies it does.
- **A skill's version history.** The contract lists the newest version of
  each name; older versions are reachable by id.
- **The pilot store.** It is at revision `0035` (read 2026-12-10 from
  `E:/labcairn-local/pilot-ws/labcairn.db`), has no organizations table,
  and its ten projects name ten active `store_read` / `read` grants. A
  skill distilled from it needs the store migrated and an organization —
  both writes to a live store, and neither done.

## 8. The owner's decisions

1. **Is the prototype the direction to implement?** Nine states in the
   home design's language: the sidebar list, the detail sheet, the distil
   dialog, the two empty states, the three pickers, the desk's chip, and
   the archived skill.
2. **Visibility** — organization-shared is the provisional default.
3. **Which papers may be distilled**, and under what purpose. The plan
   asks the policy and the project's grant for `store_read` / `read`
   today; whether deriving a reusable style needs a purpose of its own is
   open.
4. **Who may distil and archive**, and **whether a distilled skill needs a
   second reader** before it can be selected — any member, and no second
   reader, are the plan's provisional answers.
5. **The role words** a pseudonym may start with.
