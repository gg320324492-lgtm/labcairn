# The pilot Skill of Phase 5 §5.4: what exists, and what a round selected

**Date:** 2026-12-14.
**Type:** a dated acceptance reading. Every number below was measured on
this machine on 2026-12-14 against the stores named, with the query quoted
beside it. **Nothing was ingested, no store was written, and nothing under
`E:/trial-material` was read.**
**Tree:** branch `claude/modest-gould-41dff8`, a worktree over `2bf9335f`,
whose `HEAD` is `origin/main`. This record is committed with the work it
describes.
**Status:** measured, local evidence only. No push, no pull request and no
CI run when this record was written; the delivery runs that follow it are
recorded in the pull request.
**What this record is.** The card is a measurement, not a build. It asks one
question of the live pilot data: **does a Skill distilled from the pilot's
marked-up papers exist, and did a round select it?** The answer below is
**no to both**, and §4 states exactly what an operator-side curation run
would have to do to make the answer yes.

## 1. The acceptance this reads

Phase 5's plan states §5.4's acceptance in five clauses
(`docs/plans/PHASE_5-hosted-platform-and-skills.md`, the `### 5.4` section):

> A Skill distilled from the pilot's marked-up papers exists with provenance;
> a round selects it; the agent's suggestion names it; the UI lists the Skills
> and shows the selection; the material rules hold throughout.

The rest of this record reads the first four against the pilot's live data;
the fifth is held by the layer's own gates and is not re-measured here
(§5). The design the backend implements is
`docs/design/skills-library-2026-12-10.md`; what the backend's tables and
reads are is `docs/acceptance/skills-library-backend-2026-12-10.md`; the
owner's 2026-12-13 decision that distillation is operator-side is
`docs/acceptance/owner-decisions-2026-12-13.md` (the Skills section).

The read paths this record inspects are in
`src/labcairn/application/skill_library.py`: `list_skills` (:272),
`read_skill` (:305), `read_round_skill` (:337) and `read_round_skill_ids`
(:367). Every one of them reads a table this record shows the pilot store
does not have.

## 2. What the pilot store is

The pilot's live store is `E:/labcairn-local/pilot-ws/labcairn.db`, 96,800,768
bytes, and its `alembic_version` is **`0035`**:

```
select version_num from alembic_version;                     -- 0035
```

The Skills library arrives in migration **`0041`**, whose own parent is the
accounts migration `0040`:

```
0040_accounts.py:  revision = "0040"   down_revision = "0039"
0041_skill_library.py: revision = "0041"  down_revision = "0040"
```

The pilot store is seven revisions behind that point — `0036`, `0037`,
`0038`, `0039`, `0040`, `0041`, `0042` are all unapplied — so it holds
**none** of the Skills tables, and none of the accounts tables the fresh
layer needs either:

```
select name from sqlite_master where type='table';
-- organizations           ABSENT
-- accounts                ABSENT
-- skills                  ABSENT
-- skill_sources           ABSENT
-- skill_edit_kinds        ABSENT
-- skill_phrasing_moves    ABSENT
-- skill_decision_patterns ABSENT
-- round_skill_selections  ABSENT
```

A read path handed this store does not answer "no skills"; it fails at the
first statement, because the table it reads is not there (`no such table:
skills`). That is the first fact this record measured: **the pilot store predates
the Skills library, so §5.4's first clause cannot be true of it as it stands.**

## 3. Whether the pilot holds the material a Skill would need

A Skill is distilled from a mentor's tracked changes — the chain's
`actor_kind == "advisor"` hand
(`src/labcairn/application/skill_library.py:110`, `MARKER_ACTOR_KIND = "advisor"`).
The pilot store has that material, in the older `edit_actions` table, even
though it has not the library that would distil it:

```
select actor_kind, count(*) from edit_actions group by actor_kind;
-- advisor 1916 | student 903 | model 40
```

The advisor hand is spread over four **raw, un-desensitised** corpus projects,
and the one **de-identified** pilot paper has none:

```
advisor changes per project (edit_actions ⋈ version_edges ⋈ paper_versions):
-- proj-pilot-1  695   (raw corpus 1)
-- proj-pilot-2  380   (raw corpus 2)
-- proj-pilot-3    9   (raw corpus 3)
-- proj-pilot-4  832   (raw corpus 4)
-- proj-pilot-002  0   (the desensitised pilot paper, one input version, no edges)
```

So there is a marker hand to distil from — but only in the raw corpora, which
are the material the trial rules say never leaves and never enters the
repository. The desensitised pilot paper, the one the trial is about, has an
input version and a single real-model run with zero requests
(`model_suggestion_runs`, `mode = real`, `requests_made = 0`) and no revision
edges at all — **nothing to distil a style from.** This is the second gap:
even after the store is migrated, the pilot's own de-identified paper holds
no marker hand, so a Skill distilled "from the pilot's marked-up papers" in
the §5.4 sense would have to name one of the raw corpus projects, and the
consent and material rules for that are the operator's to satisfy (§4).

## 4. Whether any round selected a Skill

A round's selection is a row in `round_skill_selections`, read by
`read_round_skill` (:337) and `read_round_skill_ids` (:367). Neither table
exists in the pilot store, and neither does the skill the selection would
name. The suggestion loop records no skill either: neither `runs` nor
`model_suggestion_runs` has a skill column.

That is not only true of the pilot. **A whole-tree scan found 744 SQLite
stores with a `skills` table — all of them `0042` test fixtures and
templates — and not one of them holds a single `skills` row:**

```
for every *.db under E:/labcairn-local (fixtures under tmp/ and pytest skipped):
  stores with a skills table:      744
  stores with >=1 skill row:         0
```

So §5.4's clauses 2 and 3 — a round selects it, the agent's suggestion names
it — are not true of any store on this machine, the pilot included. Clause 3
is wired (`src/labcairn/api/routes.py:1821-1830` reads the round's skill and
hands its `prompt_summary` to the prompt as `style_lines`,
`src/labcairn/application/model_suggestions.py:243-258`), but with no
distilled Skill and no selection, nothing passes through it. Clause 4's UI is
built and tested against fixtures, not against a real distilled Skill.

## 5. What an operator-side curation run would have to do

The owner decided on 2026-12-13 that distillation is operator-side and that
user-facing distillation is closed for the trial. §5.4's first clause is
therefore **the operator's to make true**, on the service, and not a control
in the app. Making it true would need these steps, in this order; none of
them was performed on this card. **This is the summary of the gap this
measurement found; the formal procedure is
`docs/plans/skill-curation-runbook-2026-12-14.md`, which reads each station
against the product as it stands and names the tools that do not yet
exist.**

1. **Migrate the store to the head that carries the Skills tables.** The pilot
   store is at `0035`; it has to reach `0042`. In a hosted deployment the
   supported path is `labcairn hosted adopt --organization <id> --hosted-root
   <dir>`, which snapshots the store, runs `upgrade_to_head` on the snapshot,
   and installs it as `<organization_id>.db` under the hosted root
   (`src/labcairn/hosted/migration.py:107`, `upgrade_to_head` at :126). A
   store migrated in place would also need the organization identity row the
   hosted layer copies in (`src/labcairn/hosted/stores.py:76`,
   `ensure_organization`), because `distil_skill`'s first check is that the
   store holds the organization (`_the_organization`,
   `src/labcairn/application/skill_library.py:635`).
2. **Record the mentor's consent first.** The owner's rule is that
   distillation requires the mentor's consent, recorded before the style is
   distilled. A project's grant is what the layer checks
   (`_require_the_named_grant`, `src/labcairn/application/skill_library.py:733`),
   and the project must name a `store_read` / `read` grant for that project
   (`DISTILLATION_PERMISSION`/`DISTILLATION_PURPOSE`,
   `src/labcairn/application/skill_library.py:114-115`). The pilot's raw
   corpus projects each already name a `store_read`/`read` grant
   (`grant-pilot-read-1..4`); the desensitised paper names `grant-pilot-read-002`,
   but has no marker hand to distil (§3).
3. **Have the material admitted through the product's import path, and the
   chain recorded.** The layer reads the chain's `edit_actions` and
   `revision_events`; a project with no recorded advisor change is refused as
   "a marker hand with no tracked change in it"
   (`distil_skill`'s docstring, :420). For the de-identified paper this step
   does not yet exist at all — it has one input version and no revisions.
4. **Run the distillation with a role pseudonym.** `POST /skills` calls
   `distil_skill` (`src/labcairn/api/skill_routes.py:73`); the display name
   must be a role pseudonym such as `advisor-2`, never a person's name
   (`_role_pseudonym`, `src/labcairn/application/skill_library.py:647`).
5. **Validate, then publish.** A distillation records provenance rows
   (`skill_sources`) per chain row a count came from; the round numbers
   (`skill_edit_kinds`, `skill_phrasing_moves`, `skill_decision_patterns`)
   are stored, never a sentence of a manuscript.
6. **Select it for a round.** `PUT /review/round/skill`
   (`src/labcairn/api/skill_routes.py:172`) writes `round_skill_selections`;
   only then does a suggestion's prompt carry the style (`routes.py:1821-1830`).

**One thing this card found that the owner should see.** The owner's decision
says user-facing distillation is closed, and the front end no longer offers
to create a style. But `POST /skills` is still routed and is guarded only by
a signed-in account (`src/labcairn/api/skill_routes.py:73-91`): any member of
an organization can still call it. That is not a witness this card was asked
to fix, and it is not broken by anything here — the layer's own policy and
grant checks still run before a row is read. It is recorded as an open gap
because "closed in the app" and "closed on the service" are two different
surfaces, and only the first is true today. It is listed as a follow-up, not
done on this card.

**Closed the same day.** The follow-up this gap named landed on 2026-12-14:
`POST /skills` now admits only the deployment's configured Skill operators
(`LABCAIRN_SKILL_OPERATORS`) and answers every other signed-in account with
`skill_creation_operator_only`. The reading is
`docs/acceptance/skill-creation-operator-guard-2026-12-14.md`; the paragraph
above is kept as what was true when the gap was written, not as the current
state.

## 6. The verdict

- **Clause 1 — a Skill distilled from the pilot's marked-up papers exists with
  provenance: NOT MET.** No store on the machine holds a Skill row; the pilot
  store predates the Skills tables; the de-identified paper has no marker
  hand. The material exists in the raw corpora only, and distilling it is the
  operator's curation, not this trial's imported paper.
- **Clause 2 — a round selects it: NOT MET.** No `round_skill_selections` row
  exists anywhere.
- **Clause 3 — the agent's suggestion names it: NOT MET, but wired.** The
  prompt path reads the round's skill and passes its summary; with nothing
  selected, nothing is named.
- **Clause 4 — the UI lists the Skills and shows the selection: built, not
  shown against a real Skill.** The surfaces are implemented and tested
  against fixtures (PR #292, #294, #295); no live Skill exists to list.
- **Clause 5 — the material rules hold throughout:** unchanged; the gates
  run before the first row is read, and this card changed no code.

The pilot-distilled Skill does **not** exist, and no round has selected one.
The gap is §5, stated as the six steps an operator run would perform; it was
not performed here, and this card wrote nothing to any store.

## 7. How this was measured

The audit is read-only and reproducible; it is kept outside the tree at
`E:/labcairn-local/tmp/lc-5-4-audit/audit.py`. Every number above is a query
in that script, run against `E:/labcairn-local/pilot-ws/labcairn.db` opened
`mode=ro`. The whole-tree scan walked `E:/labcairn-local` skipping `tmp/`,
`pytest-of-pc/`, `node_modules/` and `.git/`, and opened each `*.db` read-only.
The repository was not written to except by this record. The witness this
record's new `E:/labcairn-local/...` paths fall under is the external-path
ledger (§ the apparatus in `docs/ci/external-paths.json`); the ledger was
rebuilt after this record was written so the path it names is accounted for
without a bare pointer.
Note: this path was removed in the owner-approved 2026-12-31 cleanup.
