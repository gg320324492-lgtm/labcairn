# The Skill curation runbook — operator-side, initial trial

**Date:** 2026-12-14.
**Status:** the written procedure for the initial trial. Documentation only:
this card changes no product code and no test. It says at every station
whether the station is a tool that exists today or a step still to build.
**The decision it implements:** the owner's answer of 2026-12-13 — the Skills
are curated by the operator and served from the server; user-facing
distillation is closed for the initial trial, and the mentor's consent rule
governs the operator's own curation
(`docs/acceptance/owner-decisions-2026-12-13.md`, the Skills library
section). The plan is `docs/plans/PHASE_5-hosted-platform-and-skills.md`
§5.4; the design and its backend plan are
`docs/design/skills-library-2026-12-10.md` §10; what was built is
`docs/acceptance/skills-library-backend-2026-12-10.md`.
**What it is not:** it is not a new product surface, and it does not promise
a draft state, a consent route, or an upload route the service does not have.
Section 11 names every such gap.

## 1. The five stations

The owner asked for one formal flow: **collect the marked-up papers → record
the mentor's consent → distil → verify → publish**. This runbook is that
flow, written against the product as it stands on the day above.

| # | station | the question it answers | the artefact it leaves |
|---|---|---|---|
| 1 | Collect | which copies, whose hand, and which chain rows? | the registered copies, the roster, the import manifest, the chain |
| 2 | Consent | has the mentor allowed this hand to become a style? | a signed form outside the tree, a consent record, a batch-record pointer |
| 3 | Distil | what does the service derive from the chain? | a `SkillDetail` in the staging store, then one in the organization's store |
| 4 | Verify | are the counts, the provenance and the name the batch's? | the verification verdict and the comparison of the two details |
| 5 | Publish, version, retire | who may use it, and how is it replaced or stopped? | an active Skill in the library; a version or an archive when that changes |

**The order is policy, and the service collapses two of the stations.** The
service has no draft state: a Skill is visible to its organization the moment
`POST /skills` returns. So a literal "verify before publish" is not available
in one store. Station 3 therefore distils first in a **staging store** that
holds the same chain; station 4 verifies there; station 5 repeats the
distillation in the production organization and compares the two details
before the batch is announced. The staging pass is the control that keeps the
order the owner asked for. If the owner wants a true draft state in the
service, that is a card of its own (section 12, O3).

## 2. Roles, and the words that must not be confused

| role | who it is | what they do in this flow | where their identity lives |
|---|---|---|---|
| the mentor | the person whose hand is in the marked-up copies | gives the distillation consent; is named in the signed form | outside the repository; the tree carries a role label only |
| the curator / operator | the deployment's operator, signed in as a member of the organization | runs all five stations, records the batch, decides the verdict | the organization's accounts store |
| a member | a signed-in person in the same organization | picks a Skill and selects one for a round | the organization's accounts store |
| the service | the hosted deployment | enforces the material, name, grant and session gates; stores the counts and provenance | the organization's store under `LABCAIRN_HOSTED_ROOT` |
| the repository | this tree | holds this runbook and one dated batch record per batch, with ids, counts, digests and role labels | `docs/` |

**Two different things are called "consent" in this project, and they are not
interchangeable.**

- **The material access grant.** `labcairn papers project-add --consent-ref`
  names the grant that governs a project's material. It is a product
  concept, it is stored, and the distillation checks that the grant is in
  force before it reads a row (`DISTILLATION_PERMISSION = "store_read"`,
  `DISTILLATION_PURPOSE = "read"` in
  `src/labcairn/application/skill_library.py`).
- **The mentor's distillation consent.** The owner's rule of 2026-12-13: the
  mentor's consent is recorded **before** the style is distilled, and it
  governs the operator's curation. The service has **no table and no route**
  for this today. It is a curator's record, and this runbook defines its
  shape.

Where this runbook says **consent** without a qualifier, it means the
mentor's distillation consent. The material grant is always called the
**grant**.

**No person's name enters the repository, and no raw material enters the
repository.** The rule is the pilot's own and it is unchanged here: records
carry ids, counts, digests, dates and role labels; the signed form, the
roster, the raw copies and the curator's working log live in the authorised
environment outside the tree. The material library itself is at
`E:/labcairn-local/materials-library/`; the pilot's registered copies are
indexed in `docs/pilot/registrations/`. This runbook never reads the trial's
raw material.

## 3. Preconditions

Before station 1 begins, all of the following must be true. A missing
precondition stops the batch; it is not worked around.

1. **A deployment and an organization.** The organization exists on the
   hosted deployment, and its store is under `LABCAIRN_HOSTED_ROOT`
   (`src/labcairn/hosted/stores.py`). The organization id is read from the
   session, never from a request parameter.
2. **A curator account.** The curator is a signed-in member of that
   organization. The account service issues the session; the service token
   is read from `GET /session` and presented as `Authorization: Bearer` on
   every mutating call (`src/labcairn/api/app.py`, `src/labcairn/api/guards.py`).
3. **The copies are authorised and registered.** The marked-up copies live
   in the authorised environment; the pilot's are registered with a digest,
   a file count and a material id (`scripts/pilot_material_registration.py`,
   `docs/pilot/README.md`). Another organization's equivalent record is the
   operator's, and the source ledger's digest is the identity the batch
   record cites.
4. **The chain is in the organization's store.** The projects, versions,
   version edges, revision events, edits, feedback events and review
   decisions the distillation reads must be rows in that store. Section 4
   says what the chain has to hold and what operator tooling exists.
5. **A staging store exists.** A scratch hosted root, with an organization
   and a curator session of its own, whose store holds the **same chain**
   from the same manifest. The pilot's scratch-workspace pattern is the
   precedent (`docs/acceptance/skills-ui-real-service-2026-12-11.md` §2);
   nothing in the staging store is production, and it is discarded after
   the batch.

## 4. Station 1 — collect the marked-up papers

### 4.1 The batch

**A batch is one mentor's hand over a named set of projects and versions.**
It is the unit the consent names, the unit the import manifest describes,
and the unit the batch record records. A batch does not mix two mentors'
hands: a Skill's counts are one hand, and a display name that says otherwise
is false.

The batch is defined by, and recorded with, these ids:

- the organization id;
- the mentor's role label for this batch (for example `mentor-a`);
- the project ids and the version ids the mentor marked up;
- the material ids and content digests of the copies;
- the consent record id from station 2.

### 4.2 The copies

**The copies are the files the mentor returned, not a later export.** Each
copy is registered before it is read by the product. For pilot material the
registration record is a JSON file under `docs/pilot/registrations/`, built
field by field by the registration tool; the record carries the material id,
the digest, the file count and the metadata counts, and it has no field for
a sentence of the manuscript or a person's name. For another organization,
the source ledger's own digest is the identity that the batch record cites,
and the operator's register carries the same fields.

The repository may carry the digest, the material id, the file count and the
counts. It may not carry the file, the file name, the workspace's issue key,
a version id that encodes a name, or any path under the raw material
directory.

### 4.3 The roster: the file's names are external

**A marked-up file records a name for every tracked change, and the chain
must not copy that name.** The operator writes a roster that maps each name
the file records to an actor kind and to the operator's own opaque actor id
(`labcairn.papers.edits.record_edits_from_revisions`). The rules, from that
module:

- **the roster is the operator's, and there is no default.** A name the
  roster does not name refuses the whole import, before anything is written;
- the file's name is a lookup key, never stored in the chain row;
- a name recorded as `model` that also carries a person's id is refused —
  a model is not a person, and a change that carries a name is the forgery
  the schema would otherwise permit;
- the operator's actor ids are opaque handles, not names.

**The roster holds names, so it lives outside the repository**, with the
material and the signed consent. The batch record carries only the role
labels and the count of actors per kind.

The roster is also where the curator makes the judgement this flow cannot
automate: **whose hand was it?** A change a model drafted and a person
pasted into Word carries that person's name. The roster is the record of
what the curator knows; if the curator does not know, the batch stops.

### 4.4 The chain the distillation reads

The distillation reads the chain through the application layer's own
operations, and it counts only the changes whose chain-recorded
`actor_kind` is `advisor` (`MARKER_ACTOR_KIND` in
`src/labcairn/application/skill_library.py`). The inputs are:

| input | what is read | what is counted |
|---|---|---|
| tracked changes | `read_revision_events`, then `read_revision_sources` | the changes whose recorded actor kind is `advisor`; a change with no actor, or a student's or a model's, is not counted |
| comments | `list_feedback_events` per version | grades `observed` and `human_verified`; an `inferred` row is a candidate nobody read, and a candidate is not a comment |
| decisions | `review_decisions` and `read_response_links` | one pattern per row: the review's verdict where one exists, the chain's response state otherwise, and `undecided` where neither |
| applied edits | `read_edits` for those comments, `actor_kind = advisor` | their ids; the edits a refined round applied are not the mentor's hand |

The chain is written by the product's existing operations:

- `labcairn papers grant-add`, `papers project-add`, `papers version-add`
  and `papers feedback-record` (the CLI; see each command's `--help` for
  the current options);
- the review routes for comments and decisions
  (`src/labcairn/api/routes.py`), and the review binding for the desk;
- the revision-event reader and the edit writer
  (`labcairn.papers.revisions.record_revision_events`,
  `labcairn.papers.edits.record_edits_from_revisions`) — **these two are
  application functions, and no CLI command and no HTTP route wraps them
  today.** The operator's import script is the current path (gap O1).

### 4.5 The import manifest

**The manifest is what makes the staged pass and the production pass
comparable.** It is one operator-side file per batch (outside the tree,
because it carries the roster and working paths), and it holds:

- the batch id and the consent record id;
- each copy's material id and content digest;
- the roster version (an opaque id) and the count of actor ids per kind;
- the correspondence map the edit writer takes: which comment each tracked
  change answers, by revision-event id;
- the expected totals: revision events read, advisor edits written, comments
  by grade, decisions by label, and the number of changes the reader could
  not place;
- the import script's id and version.

The manifest is what station 4 compares the two `SkillDetail`s against.
Without it, "the counts match" is an opinion.

### 4.6 What the station must leave

- every copy registered, with its digest;
- the chain rows written, and the manifest's expected totals agreeing with
  what the chain reads;
- the roster and the manifest outside the tree;
- no name, no raw text and no credential in any repository file;
- a batch id that station 2's consent record and the batch record will use.

## 5. Station 2 — record the mentor's consent

### 5.1 When

**Before the first distillation, and before the first read of a chain for a
distillation.** The owner's rule says the consent is recorded before the
style is distilled. A batch with no consent record does not reach station 3.

A consent record covers a named set of project ids and version ids. A later
batch over new versions is a new consent, unless the mentor's form names
those versions or a renewal explicitly does.

### 5.2 What the consent covers

The form's scope is one sentence, and the record carries the closed
vocabulary `style_distillation`. The consent says, in plain words:

- the mentor has marked up the named versions, and knows the marked-up
  versions are the input;
- the product will derive **counts over closed vocabularies** from those
  versions — how many insertions, deletions and moves; how many paragraphs
  were added, cut, compressed, expanded, reworded or reordered; how the
  mentor's feedback was decided on — and will **not** store a sentence of
  the manuscript;
- the derived style, its role label and its provenance ids may be kept and
  shared **within the mentor's organization**; a member may select it and
  the agent may consult it when it revises a paper;
- the mentor may withdraw the consent, and the withdrawal has the effect in
  §5.5;
- the record's `date` is the day the mentor signed; the signature is on the
  form, not in the repository.

### 5.3 The record

The consent record is an operator-side row. Its fields are the withdrawn
frontend contract's own vocabulary (the consent-gate frontend was withdrawn
unmerged, so nothing in the tree implements these fields; the runbook reuses
the vocabulary because the owner's rule names the same facts):

| field | shape | rule |
|---|---|---|
| `consent_record_id` | opaque id, e.g. `consent-2026-12-14-01` | unique; the batch record cites it |
| `mentor_role_label` | a role label, e.g. `mentor-a` | a role, never a person's name |
| `scope` | `style_distillation` | closed vocabulary; one value today |
| `date` | `YYYY-MM-DD` | the day the mentor signed |
| `recorded_by` | the curator's role label | a role, never a name |
| `project_ids` | list of ids | the projects whose versions the consent covers |
| `version_ids` | list of ids | the exact versions; a version not named is not covered |
| `signed_form_digest` | SHA-256 of the signed form | the digest identifies the bytes the mentor signed |
| `storage_ref` | the operator's reference to where the form is kept | outside the repository |

**The signed form carries the mentor's name and signature, and it is kept
outside the repository**, with the material. The repository's batch record
carries the `consent_record_id`, the role label, the date, the ids and the
digest; it does not carry the form or the name.

### 5.4 The service enforces this

**Read again on 2026-12-15.** As this runbook was written the gate was the
curator's and the only place it was written. Since the O2 card
(`docs/acceptance/skill-curation-o1-o3-2026-12-15.md`) the service holds the
record in `skill_consents`, records it through `POST /skills/consents`, and
refuses a distillation no active consent covers with
`skill_consent_required` — before the first chain row is read. The
distillation body carries no consent id: the service resolves the record
that covers the resolved project and version sets, and the version list is
exact. This section remains the operator's procedure; it is no longer the
enforcement.

### 5.5 Withdrawal

- **Before distillation:** the batch stops; no call is made.
- **After the staged distillation, before publication:** archive the staged
  Skill and do not repeat the distillation in production.
- **After publication:** archive every version distilled under the same
  `consent_record_id`. The version rows stay as the record, the selections
  stay, and the style stops being consulted (§8.3). Record the withdrawal
  date, the ids and the archive times in the batch record.

### 5.6 What the station must leave

- the signed form in the authorised environment;
- the consent row in the operator's register;
- the `consent_record_id`, role label, date and digest in the batch record;
- no name anywhere in the tree.

## 6. Station 3 — distil

### 6.1 The call

The route is `POST /skills`, answered with `201` and a `SkillDetail`
(`src/labcairn/api/skill_routes.py`). The body is:

```json
{
  "display_name": "mentor-a",
  "project_ids": ["proj-..."],
  "version_ids": ["ver-...", "ver-..."]
}
```

- **`display_name`** is a role pseudonym, not a person's name (§6.4).
- **`project_ids`** is the set the consent names.
- **`version_ids`** is the exact set the consent names. An empty list
  resolves to every version of every named project, and the consent check
  refuses the call if that resolved set holds a version the consent does not
  cover (`skill_consent_required`, §5.4) — the service no longer distils
  first and asks later.
- **The answer's `status` is `draft`.** The version is not listed and cannot
  be selected until `POST /skills/{skill_id}/publish` records the curator's
  verification (§7).

The call needs the account session (`X-Labcairn-Session` or the account
cookie) and, because `POST` changes something, the service token in
`Authorization: Bearer`. The organization is read from the session and is
never a parameter. Annex A is the executable sequence.

### 6.2 The gates, asked before the first row is read

From `src/labcairn/application/skill_library.py` and its design §10.2:

1. the organization exists;
2. the display name is a role pseudonym;
3. every named project exists, and every named version belongs to one of
   them;
4. every named version's material is in the ledger, and **the policy
   permits all of them** under `source.inventory` — all, not the first that
   passes, so a batch one of whose versions is denied is refused rather than
   distilled in part;
5. **the grant the project names is in force** for `store_read` / `read` on
   that project. The five purposes are a closed set and none says "derive a
   reusable style"; the read purpose is the provisional default. Whether a
   purpose of its own is needed is the owner's to decide, and the answer
   would be one constant in `src/labcairn/application/skill_library.py`;
6. the named versions hold at least one tracked change whose chain-recorded
   actor kind is `advisor`.

A refusal names its reason, and the batch stops at that reason.

### 6.3 The refusal vocabulary

| reason | what it means | what the curator does |
|---|---|---|
| `skill_name_not_a_role` | the display name is not shaped like a role pseudonym | rename to a role label (§6.4); the batch's consent is about the hand, not the name, so a rename does not need a new consent |
| `project_not_found` | a named project is not in the store | check the batch's ids; do not create a project to fit a stale manifest |
| `skill_version_not_in_project` | a named version is not one of the named projects' | correct the manifest, or stop if the chain is not the one the batch imported |
| `skill_material_not_found` | a version's material is not in the ledger | register/ingest the copy first; a version without material has nothing whose permission can be asked |
| the policy's refusal | a version's material is denied | remove it from the batch, **or** stop: a partial style is not the batch's style |
| the grant's refusal | the project names no grant, or the grant is withdrawn | restore the grant, or stop |
| `skill_without_source` | no advisor-actor change in the named versions | the copies may be the wrong ones, the roster may be wrong, or there is genuinely no hand; stop and find out |
| `session_missing` / a bad session | no account, or an expired/revoked/invented one | sign in again; do not treat a bad session as anonymous |
| the guard's refusal | a mutation without the service token, or from a foreign origin | re-read the token from `GET /session`; a token is not a pass to another site |

The exact reason strings are in `src/labcairn/skill_library/refusals.py`
and the application's refusal table.

### 6.4 The display name

**The route refuses a name that is not role-shaped**, and the shape is a
closed vocabulary of first segments: `advisor`, `reviewer`, `mentor`,
`editor`, `chair`, `coauthor`, `lab`, `panel`, `journal`, followed by
lower-case alphanumeric hyphen segments; the whole name is at most 64
characters (`ROLE_WORDS` and `_ROLE_NAME` in
`src/labcairn/application/skill_library.py`). `mentor-a` and `reviewer-b`
are names a Skill may carry; a person's name is refused.

**A role-shaped string that still identifies a person is the curator's
error.** The shape is a refusal, not a guarantee. The rule the curator
follows is the one the owner wrote: the name says what a style is, and a
person's name is not a role.

### 6.5 What is stored, and what is not

Stored: the name, version, status, organization, the six source counts, the
three count families over their closed vocabularies (the whole vocabulary
in the detail, zero counts included), `unplaced_change_count`, `distilled_by`,
`archived_by`, timestamps, and **one provenance row per chain row a count
came from** (`skill_sources`).

Not stored: a sentence of the manuscript, a paraphrase, a model's summary,
a person's name, a file name, a path. **No column in the six tables can hold
a sentence**; the free-text columns are ids, the bounded display name and
status values the CHECK constraints hold.

### 6.6 Versions

**A distillation under a display name that the organization already holds
creates the next version of that name; it never overwrites a row.** The
first distillation of a name is version 1. A retry after a correction is
version `N + 1`. The list route shows the newest version of each name; an
older version stays reachable by its id. A Skill is never edited in place;
the tables are insert-only, and that is the property that makes the audit
trail stand.

### 6.7 The staging pass

Run §6.1–§6.6 against the staging store first. The staged `SkillDetail` is
the object station 4 verifies. Nothing about it reaches members: the staging
organization is scratch, and its store is discarded after the batch.

**The staged and production chains must be the same chain from the same
manifest.** The derivation is pure and deterministic over the rows it
reads; if the production counts differ from the staged ones, the rows
differ, and that is a defect to find, not a rounding difference.

## 7. Station 4 — verify

### 7.1 The checklist

Read the staged skill in full (`GET /skills/{skill_id}`) and check each
field against the manifest and the consent. The witness that holds each
property is named beside it in `tests/test_skill_library_api.py`.

| field | what must be true | the defect it catches |
|---|---|---|
| `display_name`, `version`, `status` | the agreed role label; the expected version; `draft` while verifying and `active` after publication | a person's name, a retry that was not noticed, a wrong batch, a version published before it was read |
| `source_project_count`, `source_version_count` | exactly the consent's project and version sets | a version left out or added |
| `feedback_event_count`, `revision_event_count`, `decision_count`, `edit_action_count` | equal to the manifest's expected totals | the roster, the correspondence, or the chain is not the batch's |
| `edit_kinds`, `phrasing_moves`, `decision_patterns` | the whole vocabulary is present; the labels the manifest expects are non-zero; every zero is read as a fact | a missing family; a vocabulary drift |
| `unplaced_change_count` | equal to the manifest's expected unplaced count; a non-zero count is explained in the record, not hidden | changes the reader could not place |
| `provenance` | one row per chain row; every `source_id` belongs to the batch's versions; the counts per `source_kind` match the manifest | a source outside the consent; a count with no row behind it |
| `prompt_summary` | four lines: the pseudonym and version, then the three count families; no text | a sentence, a paraphrase, or a line a model composed |
| `distilled_by` | the curator's account | an actor who should not have distilled |
| the rows themselves | no text, no name; the tables' free-text fields hold ids and labels | a schema or serialisation defect |

The two properties that must be checked even when every count matches:
**the provenance reaches only the batch's versions**, and **the prompt
summary holds only counts and the pseudonym**. They are the properties the
`test_a_skill_names_every_row_its_counts_came_from` and
`test_the_prompt_lines_are_counts_and_the_pseudonym` witnesses hold.

### 7.2 The comparison with the production detail

After the production distillation (§6.1 against the organization's store),
read its `SkillDetail` and compare it with the staged one:

- the six source counts and `unplaced_change_count` are equal;
- the three count families are equal;
- the provenance rows are the same `(source_kind, source_id)` pairs;
- the prompt lines are equal;
- the production `version` is the next version of the name (the staged
  store starts at 1).

**If any of these differs, the production Skill is archived at once**
(§8.3) and the batch is not announced. The likely causes are a manifest
that was applied differently, a roster that changed between imports, or a
production store that already held rows the staging store did not.

### 7.3 The verdict

The curator records one of three verdicts in the batch record, with the
numbers that support it:

- **verified** — the checklist and the comparison both hold;
- **verified with notes** — they hold, and a fact a member should know is
  recorded (for example a large `unplaced_change_count`, or a family with a
  zero the batch's material explains);
- **rejected** — a check fails; the id and the reason are recorded, and the
  Skill is archived.

**No quality score is invented, and no model judges the style.** The style
is arithmetic over authorised rows; "is this a useful style?" is the
curator's judgement, recorded in words, not a number the product does not
have.

**The verdict is recorded by the state change.** Since 2026-12-15 a
production distillation lands in `draft`: *verified* and *verified with
notes* are recorded by `POST /skills/{skill_id}/publish`, and *rejected* by
`POST /skills/{skill_id}/archive`. The staging organization remains a
useful rehearsal, but it is no longer what keeps members from seeing an
unverified style — the draft state does.

**A second reader is not required today.** The design's provisional default
is that it is not, because the summary is arithmetic and holds no
paraphrase; whether a distilled Skill needs one is the owner's open
question (`docs/design/skills-library-2026-12-10.md` §10.7, question 4). The
runbook records the curator as the verifier and does not pretend a second
reader exists. If the owner requires one, the record gets a second role
label and the flow waits for their verdict.

### 7.4 On failure

- **A failed check before publication:** archive the draft (and the staged
  Skill, if the rehearsal was used), correct the manifest or the chain, and
  start again as a new batch id. The failed draft stays as a record — an
  archive retires it from selection and keeps its provenance.
- **A failed comparison after publication:** archive the production Skill
  at once, record the two details' differing fields, and tell no member the
  style is available.
- **A wrong name:** a new distillation under the correct name is a new line
  with version 1. The wrong-named Skill is archived; it is not renamed,
  because a rename would rewrite what the record says.
- **A withdrawn consent:** §5.5.

## 8. Station 5 — publish, version, retire

### 8.1 Publication

**Publication is the production distillation that passes station 4.** The
service has no draft state and no publish route: a created Skill is
`active`, visible to every member of its organization, and selectable at
once (`GET /skills` lists the newest version of each name; the picker
groups by whose style it is). The batch record's publication line is written
before members are told, and it carries the skill id, the version, the
counts and the verdict.

Publication does not send the Skill to a model. The style reaches a model
only when a member selects it for a round and the agent composes a prompt
(`render_style_summary` in `src/labcairn/skill_library/style.py`).

### 8.2 A new version

A later distillation under the same name is the next version (§6.6). It is
a new active row. **A new version does not re-point a round that selected an
older one**: the selection row names a `skill_id`, and it keeps naming it.
The list shows the newest version; an older round's read resolves the
older version by its id, as long as it is active.

### 8.3 Retirement

**Retirement is `POST /skills/{skill_id}/archive`.** It sets the status to
`archived` and records who archived it and when; it is idempotent, and a
second call does not rewrite the first moment. The rows and their
provenance stay. The effects:

- the Skill is no longer returned to a prompt: `read_round_skill` answers
  `None` for an archived Skill, so a round that still selects it stops
  carrying its style;
- the selection row stays, because what the round selected is part of the
  round's record;
- selecting an archived Skill is refused with its own reason
  (`test_an_archived_skill_is_not_selected_and_keeps_its_record`);
- there is no delete route, and the runbook does not ask for one. A Skill
  derived from a consent that was later withdrawn is archived, not erased.

### 8.4 Telling members

The library itself is the notification: the new Skill appears in the
sidebar group, with the author's display name and the sharing line. The
curator may also tell members through the deployment's own channel, and the
batch record says when and to which role labels. **There is no in-app
notification surface today**; the runbook does not claim one.

## 9. The audit trail

Every station leaves one artifact, and the artifacts point at each other by
id. The table is the whole trail.

| station | artifact | where it lives | what it carries |
|---|---|---|---|
| 1 | copy registration | `docs/pilot/registrations/` for pilot material; the operator's register otherwise | material id, digest, file count, metadata counts |
| 1 | roster | authorised environment, outside the tree | names → actor kinds, the operator's opaque actor ids |
| 1 | import manifest | authorised environment, outside the tree | copy digests, roster version, correspondence map, expected totals, script id/version |
| 1 | chain rows | the organization's store | projects, versions, revision events, edits, comments, decisions |
| 2 | signed consent form | authorised environment, outside the tree | the mentor's name and signature, the scope, the versions |
| 2 | consent record | the operator's register, outside the tree | `consent_record_id`, role label, scope, date, project/version ids, form digest, storage ref |
| 3 | staged `SkillDetail` | the staging store, discarded after the batch; the numbers are copied into the batch record | counts, provenance, prompt lines, version |
| 3 | production `SkillDetail` | the organization's store | the same fields, the production version, `distilled_by` |
| 4 | verdict and comparison | the batch record | checked fields, equal/differing fields, the verdict and its reasons, the verifier role |
| 5 | publication line | the batch record | skill id, version, counts, date, the consent record id |
| 5 | retirement line | the batch record and the store | skill id, archive time, `archived_by`, the reason |

**One batch record per batch, in the repository.** It is a dated acceptance
record under `docs/acceptance/` (the project's own convention), and it is
written in English. Its template is Annex C. It carries ids, counts, dates,
digests and role labels, and **no name, no material, no credential**.

**The store is the authority for what was distilled.** The record says what
was decided and why; the rows say what is true. Where they differ, the rows
win and the record is corrected.

## 10. Failure handling, and the conservative defaults

The default at every uncertain point is to stop and record, not to proceed
on a guess.

- **An ambiguous roster** — stop. A guessed actor kind is how a model's
  change becomes the mentor's.
- **A missing consent** — stop. The service would distil anyway; the
  curator does not.
- **A denied version** — stop, or remove the entire project it belongs to;
  never distil the part that passed and call it the batch's style.
- **A failed verification** — archive, record, fix, re-distil under the
  same name as a new version.
- **A version that is not the expected one** — stop and read the store. A
  second distillation that was not intended is a version that exists now.
- **A refusal the curator does not recognise** — read the reason string and
  the refusal table; do not retry the same body. A retry of a mutation with
  a side effect is a second effect.

## 11. What exists today, and what is still to build

The runbook is executable as written only where the tool exists. This is the
honest split, read again on 2026-12-15 after the card that built O1–O3
(`docs/acceptance/skill-curation-o1-o3-2026-12-15.md`).

**Re-read again the same day.** #320 (`6c1eda24`) built O4 and O6 and #324
(`2f7af226`) built O5's frontend; the download route had landed earlier as
#297 (`b994bacb`). The rows keep their original cells and carry dated
pointers instead of being rewritten.

| station / step | exists today | where | still to build |
|---|---|---|---|
| accounts, sign-in, sessions, service token | yes | `src/labcairn/accounts/`, `src/labcairn/api/accounts_routes.py`, `src/labcairn/api/guards.py` | — |
| organization-scoped stores | yes | `src/labcairn/hosted/stores.py` | — |
| source ingest into a local workspace | yes | `labcairn sources ingest` | — |
| a batch ingest into an organization's store | yes (2026-12-15) | `labcairn hosted ingest-batch` | — |
| paper project, version, edge, feedback CLI | yes | `labcairn papers grant-add / project-add / version-add / feedback-record` | — |
| revision-event reader and edit writer | yes, and the operator's wrapper | `labcairn.papers.revisions.record_revision_events`, `labcairn.papers.edits.record_edits_from_revisions`, `labcairn.hosted.ingestion` | — |
| consent record and enforcement | yes (2026-12-15) | `skill_consents`, `POST /skills/consents`, the refusal in `distil_skill` | — |
| distillation and its gates | yes | `POST /skills`, `src/labcairn/application/skill_library.py` | — |
| provenance, counts, role-name refusal | yes | the six tables and the distillation | — |
| list, detail, archive, versioning | yes | `GET /skills`, `GET /skills/{id}`, `POST /skills/{id}/archive` | — |
| organization-shared visibility | yes | the route's organization scope; `web/src/skills/scope.ts` | — |
| a draft state, so a Skill can be verified before it is visible | yes (2026-12-15) | `draft` in `skills.status`; `POST /skills/{skill_id}/publish`; the list and selection read only `active` | — |
| verification read | yes | `GET /skills/{id}` | a single quality report that compares a detail to a manifest (the curator compares fields by hand today) (O4) — **built 2026-12-15** (PR #320 -> `6c1eda24`; `docs/acceptance/skill-curation-compare-and-record-checker-2026-12-15.md`) |
| round selection and the prompt's use of a Skill | yes | `PUT /review/round/skill`, the prompt path | — |
| archive stops the prompt, selections stay | yes | `read_round_skill` | — |
| a Skill's version history in the UI | **yes since 2026-12-16** — the frontend draws it since 2026-12-15 (PR #324 -> `2f7af226`) and the route it reads is served (PR #328 -> `fde9dc29`; `docs/acceptance/skills-version-history-backend-2026-12-15.md`); the fallback was removed (`docs/acceptance/skills-version-history-live-2026-12-16.md`) | the design's later card is now built, with role-only labels and newest-first history from the live route | (O5, not this runbook's dependency) |
| download a Skill | as this runbook was written, the front end's contract only; the server route is a separate open card — **served 2026-12-14** (PR #297 -> `b994bacb`; `docs/acceptance/skills-library-download-backend-2026-12-14.md`). Whether a member may download a retired Skill stays an open product question (`docs/handoff/CURRENT.md`, 2026-12-14 block) | `docs/acceptance/skills-library-download-2026-12-13.md` | the route; not part of curation |
| a curation register schema/checker | **no** — **built 2026-12-15** (PR #320 -> `6c1eda24`; `docs/acceptance/skill-curation-compare-and-record-checker-2026-12-15.md`) | this runbook's §5 and §9 | **a checker that reads a batch record and refuses a missing id, a name or a count mismatch** (O6) |
| the batch record template | this runbook, Annex C | `docs/plans/skill-curation-runbook-2026-12-14.md` | the first batch that uses it |

**The gaps are not obstacles to writing the runbook; they are what the
runbook has to say.** A flow that claimed a consent route, an upload route
or a draft state would be a flow a curator could not execute.

## 12. Open items

**O1, O2 and O3 were built on 2026-12-15**
(`docs/acceptance/skill-curation-o1-o3-2026-12-15.md`); they are kept here
with what was built, because a closed item is how the next reader knows the
section is history rather than a to-do.

- **O1 — an operator ingestion path for a hosted organization. Built.**
  `labcairn hosted ingest-batch` copies the manifest's files into the
  organization workspace, reads them through `ingest_material`, and wraps
  `record_revision_events` and `record_edits_from_revisions` with the
  operator's roster.
- **O2 — a consent record the service holds and checks. Built.** The
  `skill_consents` table, the two operator routes, and the
  `skill_consent_required` refusal on `POST /skills`; §5.4 says what
  changed.
- **O3 — a draft state, or an explicit review flag. Built.** A distillation
  lands in `draft`; `POST /skills/{skill_id}/publish` is the verification's
  record; the list and the selection read only `active`.
- **O4 — a comparison the product can run.** A read that compares a
  `SkillDetail` with a manifest and says which fields differ. Until it
  exists, the curator compares the fields by hand and records the result.
  **Built 2026-12-15** (PR #320 -> `6c1eda24`;
  `docs/acceptance/skill-curation-compare-and-record-checker-2026-12-15.md`).
  The sentences above are kept as the gap it closed.
- **O5 — a version history in the interface.** The design says a later
  card; older versions are reachable by id today. **The frontend half
  landed 2026-12-15** (PR #324 -> `2f7af226`;
  `docs/acceptance/skills-version-history-frontend-2026-12-15.md`), **the
  route `GET /skills/{skill_id}/versions` is served since 2026-12-15**
  (PR #328 -> `fde9dc29`), and **the frontend's fallback was removed on
  2026-12-16** (`docs/acceptance/skills-version-history-live-2026-12-16.md`).
- **O6 — a checker for the batch record.** The repository's rule is that a
  claim is watched. The batch record's shape is a template today; nothing
  refuses a record that omits the consent id or carries a name. **Built
  2026-12-15** (PR #320 -> `6c1eda24`; same record as O4).

## 13. Measurements

The claims above rest on the code and the records cited in place, and on
these witnesses. Measured on 2026-12-14 in this worktree, with its own
virtualenv, `TEMP`/`TMP` at `E:/labcairn-local/tmp`, and a `--basetemp`
outside the repository.

- `tests/test_skill_library_api.py` and `tests/test_skill_library_style.py`:
  **50 passed** (`.venv/Scripts/python.exe -m pytest ...`, 15.79 s).
  The API file holds the route witnesses named in §7.1 (29 test functions);
  the style file holds the pure derivation's own (15 test functions).
- The route, body, session and service-token claims are read from
  `src/labcairn/api/skill_routes.py`, `src/labcairn/api/accounts_routes.py`,
  `src/labcairn/api/app.py` and `src/labcairn/api/guards.py`.
- The tables' no-sentence property and the six count families are read from
  `migrations/versions/0041_skill_library.py` and
  `docs/acceptance/skills-library-backend-2026-12-10.md` §1.
- **No mentor-consent route or table exists for the library.** The
  distillation body is `display_name`, `project_ids` and `version_ids` and
  nothing else (`src/labcairn/api/skill_routes.py`), and no migration adds a
  consent table to `skill_library`. The `consent` the distillation does use
  is the material policy's own (`consent.evaluate_all` in
  `src/labcairn/application/skill_library.py`); it answers whether the
  material may be read, not whether the mentor allowed the style to be
  derived. **No hosted upload or ongoing batch-ingest route exists**: the
  route lists of the three routers (`routes.py`, `accounts_routes.py`,
  `skill_routes.py`) have `GET /sources` and `GET /sources/{id}`, and no
  write route that ingests a file into an organization's store.

What this document does not measure: a live hosted deployment, a real
mentor's material, or a batch. Those are the trial's own steps, and the
batch record is where they are measured.

**One documentary witness fails in this checkout, for a pre-existing
reason.** `tests/test_record_citations.py` reports commits cited in
`docs/handoff/CURRENT.md` and other records that this object store cannot
reach from a branch, a remote or a tag; the new runbook is not among its
findings. The same failure is recorded in the handoff's own reading as a
local-object-store condition: a CI clone does not hold those objects, and
the check skips them there. The failure is named here rather than hidden.

## Annex A — the executable call sequence

`BASE` is the deployment's origin. The service token is read from
`GET /session`; the account session comes from sign-in. No credential is
written into the repository or into a record.

```text
GET  {BASE}/session
     -> {"token": "<service token>", "path": "..."}

POST {BASE}/accounts/signin
     Authorization: Bearer <service token>
     Content-Type: application/json
     {"destination": "<the curator's sign-in destination>",
      "password": "<the curator's password>",
      "stay_signed_in": false}
     -> {"token": "<account session>", "account": {...}}

POST {BASE}/skills
     Authorization: Bearer <service token>
     X-Labcairn-Session: <account session>
     Content-Type: application/json
     {"display_name": "mentor-a",
      "project_ids": ["proj-..."],
      "version_ids": ["ver-...", "ver-..."]}
     -> 201 SkillDetail

GET  {BASE}/skills/{skill_id}
     X-Labcairn-Session: <account session>
     -> SkillDetail

POST {BASE}/skills/{skill_id}/archive
     Authorization: Bearer <service token>
     X-Labcairn-Session: <account session>
     -> SkillDetail (status "archived")
```

A caller with no `Origin` header (the operator's client) receives the
session token in the sign-in body; a browser receives it in an `HttpOnly`
cookie instead, and no script can read it
(`src/labcairn/api/accounts_routes.py`, `_issued`).

## Annex B — the mentor's consent form (skeleton)

The form is external. The version the mentor signs carries their name and
signature; the record in §5.3 carries the role label, the date, the ids and
the digest, and not the form.

```text
Consent to derive a revision style from marked-up papers

Mentor (name and signature): ______________________________
Role label for the record:    mentor-____
Date:                         YYYY-MM-DD
Organization:                 ______________________________
Projects:                     proj-..., proj-...
Versions:                     ver-..., ver-...

I have marked up the versions named above. I agree that the product may
derive a revision style from my marked-up changes in those versions: counts
over closed vocabularies of edit kinds, phrasing moves and decision
patterns, with one provenance row per chain row the counts came from. I
understand that no sentence of the manuscript is stored in the style, and
that the style, its role label and its provenance may be kept and shared
within my organization, and consulted by the agent when a member selects it
for a round. I may withdraw this consent; the versions derived under it
will then be retired from selection.
```

## Annex C — the batch record template

The batch record is one dated file under `docs/acceptance/`, in English.
Every field is an id, a count, a date, a digest or a role label.

```text
# Skill batch <batch-id> — <role label>, <YYYY-MM-DD>

**Type:** a dated acceptance record for one curation batch.
**Status:** <verified | verified with notes | rejected | withdrawn>.

## 1. The batch
- consent record: <consent_record_id>, <date>, <mentor_role_label>
- signed form: <signed_form_digest>, held outside the repository
- projects: <proj-...>, <proj-...>
- versions: <ver-...>, <ver-...>
- copies: <material-id / digest> per copy
- roster: <opaque roster version>; actors by kind: <counts>

## 2. The manifests and the import
- import script: <id and version>
- expected totals: revisions <n>, advisor edits <n>, comments <n>,
  decisions <n>, unplaced <n>
- staged store: <scratch id>; production store: <organization id>

## 3. The distillation
- staged skill: <skill_id>, version <n>
- production skill: <skill_id>, version <n>, distilled by <role label>
- source counts: projects <n>, versions <n>, feedback <n>, revisions <n>,
  decisions <n>, edits <n>
- unplaced: <n>, and what it is

## 4. The verification
- checklist: <passed | failed>; differing fields: <none | list>
- comparison of the two details: <equal | differing fields>
- verdict and reasons: <the curator's words>
- second reader: <none | role label>

## 5. Publication and retirement
- published: <date>, <skill_id>, version <n>
- retired: <date>, <skill_id>, <reason> (if any)
- members told: <role labels / channel / date>
```