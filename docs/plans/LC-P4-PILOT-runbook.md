# LC-P4-PILOT — pilot execution runbook

**Ticket:** LC-P4-PILOT (pilot execution)
**Status:** `READY FOR THE TRIAL — steps 1–11 are executable as
written; step 12 waits for the advisor's confirmation signature on the
feedback form (the form's own How-to-confirm names where it lands);
the evidence slots stay PENDING until the trial fills them, and §5
names the steps that wait for the pilot's real material`
**Source plan:** [`PHASE_4-execution-plan.md`](PHASE_4-execution-plan.md)
§9 (the trial), §3.2 (the loop's ground rules), §7.2 (the real-model loop).
**Prerequisite records:** the three pilot-preparation documents —
[`LC-P4-PILOT-desensitisation-checklist.md`](LC-P4-PILOT-desensitisation-checklist.md),
[`LC-P4-PILOT-model-authorisation-draft.md`](LC-P4-PILOT-model-authorisation-draft.md),
[`LC-P4-PILOT-feedback-form-template.md`](LC-P4-PILOT-feedback-form-template.md)
— two of the three are signed or confirmed, and the third has moved out
of its `DRAFT` shape into its final form. The model-authorisation record
is signed (`AUTHORISED`, `owner / 2026-11-24`); the desensitisation
checklist is confirmed (`CONFIRMED — the owner signed item D-6 on
2026-11-25`, on the copy registered as `pilot-paper-002`); and the
feedback-form template is structurally complete (its scales, its
Part 2 → Issue mapping and its examples are final as written) — its
advisor's confirmation signature is the one gate still outstanding,
and step 12 stays closed until it is given (the form's own How-to-confirm
section names where it lands). **The checklist's registration record**
(`docs/pilot/registrations/pilot-paper-002.json`, the format in
[`../pilot/README.md`](../pilot/README.md)) exists and is signed: it
registers the desensitised copy at
`E:/trial-material/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002.docx`
with its digest and metadata counts, so step 1 can run its registration
check against a real record. The owner-decisions form
([`LC-P4-PILOT-owner-decisions.md`](LC-P4-PILOT-owner-decisions.md))
carries plan §12's three decisions, decided and signed on 2026-11-24, and
the version the pilot runs on carries its release record
([`../releases/phase-4-baseline-record-2026-12-06.md`](../releases/phase-4-baseline-record-2026-12-06.md),
plan §10; §0 below).
**Format precedent:** the Phase 3 trial's protocol and record pair
([`../acceptance/LC-P3-08-trial-protocol-2026-11-14.md`](../acceptance/LC-P3-08-trial-protocol-2026-11-14.md),
[`../acceptance/LC-P3-08-trial-record-2026-11-22.md`](../acceptance/LC-P3-08-trial-record-2026-11-22.md)).
**Exit skeleton:** [`../acceptance/P4-G1-G4-record-skeleton.md`](../acceptance/P4-G1-G4-record-skeleton.md)
— the gates this run feeds, with their evidence slots.

This runbook turns plan §9.2's twelve steps into executable operations.
Each step states: what is done, which entry point does it (a CLI command
or a service route, both verified against the tree this was written at),
what evidence is recorded, and what to do when the step fails. It fixes
the pilot's shape from plan §9.1 — **one project, 3–5 participants, one
advisor and 2–4 students** — and the material boundary every step sits
inside.

## 0. Before any step — the owner's decisions and the version record

The pilot does not open on this runbook alone. Three decisions belong to
the owner before the work orders are cut (plan §12: rule case-validation,
material retention/withdrawal/sharing, first runnable version and trial
date), and the owner-decisions form
([`LC-P4-PILOT-owner-decisions.md`](LC-P4-PILOT-owner-decisions.md)) is
where they are filled and signed. **All three were decided and signed on
2026-11-24**, so the flows they gated are open against the recorded
answers. The form's answer fields no longer carry the `TBD — owner to
fill` marker that an unfilled decision carries; a decision that is later
superseded is re-signed on the form, not edited in place.

**The first runnable version must carry a release record.** Plan §10
requires every version to have one structured record under
`docs/releases/` (the seven elements the
[release-records README](../releases/README.md) specifies, written by
[`scripts/release_record.py`](../../scripts/release_record.py)). The
version the pilot runs on (G0 §3's frozen baseline, and decision D-3's
first runnable version) is no exception: **if `docs/releases/` holds no
record for it, the pilot does not open on it.** The version line in that
record is also where skeleton decision D-3's answer lands. **That record
exists** —
[`../releases/phase-4-baseline-record-2026-12-06.md`](../releases/phase-4-baseline-record-2026-12-06.md)
carries the baseline installer identities this machine holds — so the
version-record boundary is met on this machine as of 2026-12-06; on any
other machine the check is re-run before the pilot opens there.

## 1. Standing boundaries (read before any step)

**The owner-decision boundary (plan §12, via the owner-decisions form).**
The three pre-opening decisions are the owner's, recorded and signed in
[`LC-P4-PILOT-owner-decisions.md`](LC-P4-PILOT-owner-decisions.md); an
unfilled decision keeps the flows it gates blocked, and a step that
depends on one refuses rather than assume an answer.

**The version-record boundary (plan §10).** The version the pilot runs
on carries a structured release record under `docs/releases/` (written
by [`scripts/release_record.py`](../../scripts/release_record.py)); no
record, no pilot on that version.

**The material boundary (G0 §4, the desensitisation checklist's frame).**
Raw files live only in the authorised environment: `E:/trial-material/`
for the samples and working copies, `E:/labcairn-local/` for the trial's
own run artefacts. **The repository receives metadata only** — ids,
digests (sha256), counts, paths and the records that name them. No
sentence of the manuscript, no comment body, no tracked-change text and
no raw DOCX enters the tree. Every evidence slot below follows this: the
pilot records *where* a thing is and *what it hashes to*, never the thing.

**The authorisation boundary (the model-authorisation draft §9).** No
real-model request is sent until the authorisation record's §1–§7 fields
are filled and signed — **they are, as of 2026-11-24** (`owner /
2026-11-24` in the record's §9), so step 3's real request may run inside
the record's scope and limits. A step that would send a real request
**refuses** when the record is unfilled; the substitute path (step 3's
fallback) is the only model work an unfilled record permits.

**The desensitisation boundary (the checklist, part E).** The copy that
enters the pilot has passed every checklist item, and the import step
re-verifies the digest (D-4) and the metadata counts (D-3) on its side.
The pilot does not re-desensitise; it refuses a copy that fails either
re-check. The checklist is confirmed (`CONFIRMED`, the owner signed item
D-6 on 2026-11-25) on the copy registered as `pilot-paper-002`, so step
1's registration check can run against that record — and it still
re-verifies the digest and counts on its side, because a confirmed
checklist is a claim about one copy, and the import refuses any other.

**The vocabulary for every problem (plan §9.4, as the code spells it).**
Severity: `blocker`, `serious`, `minor`, `suggestion`. Type:
`function`, `interface`, `performance`, `model`, `documentation`. These
are the words `PILOT_ISSUE_SEVERITIES` and `PILOT_ISSUE_CATEGORIES`
define in `src/labcairn/application/issues.py`, and they are closed: the
service refuses a record outside either (422 at the wire, by name from
the layer). The feedback form's own scales (`blocking|severe|normal` and
`ui`) are the template's submitter-facing spellings; **triage maps them
onto the system's words before a record is written** — `blocking` →
`blocker`, `severe` → `serious`, `normal` → `minor`, `ui` → `interface`.
A problem is recorded once per occurrence, with the form item and the
system record linked by the issue id (the form's P-2 field).

**Roles.** One advisor; two to four students; 3–5 participants in all.
The advisor owns the authorisation decision, the material supply and the
final quality conclusions. Students perform the loop's operating steps
under the advisor's direction. Every participant records their own
findings; nobody records on another's behalf.

## 2. The twelve steps (plan §9.2, one subsection each)

### Step 1 — Import the paper, its comments and its revision marks

**What.** Create the pilot's workspace and task, binding the
desensitised copy as the task's source material. The import ingests the
bound directories and records what arrived.

**Before the import, the copy is registered.** The registration record —
`docs/pilot/registrations/<material-id>.json`, the checklist's part D — is
what this step and step 2 compare the material against, and the owner's
signature on it is what opens the step:

```bash
python scripts/pilot_material_registration.py check \
  docs/pilot/registrations/<material-id>.json \
  --copy "E:/trial-material/pilot/LC-P4-PILOT/desensitised-copy/<file>" \
  --require-signed
```

`--require-signed` is the gate: an unsigned record fails the check, so the
import does not run and no copy enters the pilot until the owner has
signed the checklist result (D-6). **The `--copy` is the path the record
registers** — the tool measures that file and refuses any other path, so
the check answers the question that matters: is the material sitting at the
registered path the material that was approved? The record is written and
signed with
[`scripts/pilot_material_registration.py`](../../scripts/pilot_material_registration.py);
its format is in [`../pilot/README.md`](../pilot/README.md).

**Entry points.**

```bash
uv run labcairn --workspace ./workspace init     # once, at the workspace root
```

**Step 0 — prepare the workspace policy.** `init` writes a policy that
permits the CLI's own bookkeeping and the output area's creation, and
nothing a revision round needs: no `source.read`, and no `fs.write`,
`artifact.write` or `fs.read` anywhere below the output root. The
participant who starts `task create` with that file stops at the first
`source.read` refusal, and the apply later refuses with `fs.write` then
`artifact.write`, and the export with `fs.read`. Four allow rules close
the gap, and they are written into the workspace's own policy file —
`<workspace>/.labcairn/policy.json` — because granting access is an
explicit, recorded act, not a default.

**Update, 2026-12-21 — a workspace `init` creates now permits the round.**
`DEFAULT_POLICY_RULES` gained `source.read` (the registry keeps it to
source roots) and `artifact.write` (scoped to the output root), and the
output rules were re-scoped so `fs.read`, `fs.list` and `fs.write` cover
the real keys the round writes (`revisions/<loop>/…` in the output root).
A workspace created by `init` after that date therefore needs no Step 0
edit: the CLI creates the round, reads its comments and runs the apply
out of the box. A workspace created before it keeps the policy file `init`
wrote then — `init` refuses to overwrite an existing workspace — and the
four rules below remain how that workspace is prepared. The paragraphs
above are kept as written for that case.

**The patterns are resource keys, and a key is relative to its root.** The
task output root is `output/<task-id>`, so a file the apply writes at
`output/<task-id>/revisions/<loop>/…` has the key `revisions/<loop>/…`. The
pattern that spans those keys is `revisions/**`; a pattern of `output/**`
matches nothing here, because no key begins with `output`. The registry
keeps `source.read` to source roots and the three output capabilities to
output roots, so these rules cannot reach further than the round does.

Append these four objects to the `rules` list already in the file — do not
replace the file, because `init`'s rules are the CLI's own bookkeeping and
the dotfile deny, and the walk needs both:

```json
[
  {
    "effect": "allow",
    "pattern": "**",
    "capabilities": ["source.read"],
    "root_ids": null,
    "effects": null,
    "task_ids": null,
    "note": "reading the bound material through the review round; the registry keeps this capability to source roots"
  },
  {
    "effect": "allow",
    "pattern": "revisions/**",
    "capabilities": ["fs.write"],
    "root_ids": ["output"],
    "effects": null,
    "task_ids": null,
    "note": "writing one revision round's copy and drafts into the task output area"
  },
  {
    "effect": "allow",
    "pattern": "revisions/**",
    "capabilities": ["artifact.write"],
    "root_ids": ["output"],
    "effects": null,
    "task_ids": null,
    "note": "publishing one revision round's artefacts into the task output area"
  },
  {
    "effect": "allow",
    "pattern": "revisions/**",
    "capabilities": ["fs.read"],
    "root_ids": ["output"],
    "effects": null,
    "task_ids": null,
    "note": "reading the round's drafts and dossier back for the export"
  }
]
```

`doctor` is the verification: it prints the policy's source, its digest and
every rule in canonical form, so four new `ALLOW` lines
(`revisions/** [caps=… roots=output]`) and a changed digest are what a
correct edit looks like. A malformed rule — an unknown key, an absolute
pattern, a drive letter, a backslash — is refused at load with the file
named, so the file `doctor` accepts is the file the round runs under.

```bash
uv run labcairn --workspace ./workspace doctor   # pre-flight: workspace, db, policy
```

```bash
uv run labcairn --workspace ./workspace task create \
  --title "Pilot revision round" \
  --objective "One desensitised paper through the full revision loop." \
  --criterion "Four deliverables bound to one task, input version and output version." \
  --source-dir <desensitised-copy-dir> --json
```

**The `--workspace` option goes before the command, on all three.**
It is the command line's own option, not a sub-command's, so
`labcairn init --workspace ./workspace` is not the same command as
`labcairn --workspace ./workspace init` — the first builds the
workspace in the current directory and the second builds it in
`./workspace`, and the `task create` below addresses `./workspace`. A
workspace built in the wrong directory is one the later command refuses
with `WORKSPACE_NOT_INITIALISED`, so the option is written on every
line that touches the workspace.

`task create` ingests the material and binds it to the task before it
returns; the JSON's `bound_source_ids` names what arrived. The copy
lives under `E:/trial-material/` — the registration record's
`storage.root` and `storage.relative_path` (the checklist's D-5) — and the
`--source-dir` argument names a directory **inside the workspace** that
holds or links it, per the workspace's own source-root rule.

**Evidence recorded.** The task id, the bound source ids, the material's
sha256 (checked against the registration record's `copy.sha256`, the
checklist's D-4 digest) and the metadata counts (against the record's
`metadata`, the checklist's D-3) — ids and digests into the trial record,
never the bytes.

**On failure.** A digest or count mismatch is a **stop**, not a
workaround: the copy failed part E's re-check, and the material returns
to the advisor for re-desensitisation. A workspace that binds no source
root refuses with `PATH_REFUSED`; re-run `task create` with a valid
`--source-dir`. Record any refusal as an issue (`POST /issues`, step 12's
channel) with severity `blocker` if it stops the trial, type `function`.

**Who runs it, and what success looks like.** The **advisor** runs the
registration check — it is the signed-record gate, and only the advisor
holds the signature's authority; a check that exits non-zero stops the
step before any import runs. A **student operator** then runs `init`,
`doctor` and `task create` under the advisor's direction. Success is the
check exiting 0 and the `task create` JSON printing `bound_source_ids`
that name the registered copy — the trial record then carries the task
id, the bound source ids and a digest-match `true`.

**Gate slot this step fills:** G2-1 and G4-2 — the task exists and its
source is bound, the first link of the trace the gates walk.

**Evidence slot:** PENDING — task id, source ids, digest match result.

### Step 2 — Check the original file's digest and version information

**What.** Confirm what entered the system is what the checklist
registered: the copy's digest, its format, its structural counts and the
version record the import created. The registered values are the ones the
registration record holds — the checklist's part D, measured when the
record was written — so this step is a comparison between two measurements
of the same bytes, not a reading of a table somebody typed.

**Entry points.**

```bash
uv run labcairn --workspace ./workspace task status --json
uv run labcairn --workspace ./workspace sources inspect --source <source_id> --json
```

and, with the service up (step 3 runs it), `GET /sources/{source_id}` and
`GET /task` with the workspace's session token. The version row the
import created carries the input version id every later step names.

**Evidence recorded.** The measured sha256 beside the registration
record's `copy.sha256` (D-4); the format, page/word/figure/table, comment
and revision-mark counts beside the record's `copy.format` and `metadata`
(D-3); the input version id. The P3 record's pattern is
the model: file, role, bytes, sha256 — a table of fingerprints, no
content.

**On failure.** Any mismatch between measured and registered values
fails the copy (checklist part E) — the trial stops until the advisor
re-registers or replaces the copy. A re-registration writes a new record
with new measurements (C-4: one desensitisation pass, one copy; a changed
copy restarts the checklist), and the signed result it carries is bound to
the digest of the copy that was signed. Record the mismatch as an issue,
severity `blocker`, type `function`.

**Who runs it, and what success looks like.** The **advisor** runs it —
the comparison is against the owner's signed registration record, and
the advisor is the record's owner. Success is the measured digest
matching the record's `copy.sha256` and the counts matching its
`metadata` — the trial record then carries the input version id and a
fingerprint table (file, role, bytes, sha256) with no content.

**Gate slot this step fills:** G2-1 and G4-2 — the input version the
trace starts from.

**Evidence slot:** PENDING — digest comparison, counts comparison,
input version id.

### Step 3 — Run the real model to generate suggestions

**What.** Run the suggestion loop over the version's pending opinions,
in `real` mode, under the signed authorisation record's budget and stop
conditions.

**Entry points.** Start the service first (loopback only; it mints its
own session token and writes it to the workspace):

```bash
uv run labcairn --workspace ./workspace serve --port 8000
```

then, with opinions in the chain (the advisor's imported comments),
select the task and run the loop:

```bash
POST /task/select          # select the pilot task
POST /review/suggest       # body: project_id, version_id, mode="real",
                           # approval_ids: {feedback_id: approval_id, ...},
                           # max_requests, max_tokens,
                           # max_consecutive_failures, retry_attempts
```

**The authorisation gate.** `mode="real"` spends one digest-bound
approval per opinion — the caller presents `approval_ids`, one per
opinion consent covers, and an opinion without one is recorded as
unauthorised and **skipped, not asked**. The request uses only
desensitised excerpts the authorisation record's §3 content boundary
allows. The run records model id, request count, tokens, durations,
failures, refusals and stop reason (§8's fields) — ids and counts, never
request/response prose.

**Where the `approval_ids` come from.** They are minted **before** the
loop runs, one per opinion, and the chain is the tree's own — ask, grant,
then spend:

1. **Ask.** `labcairn task approval-request` (or `POST /approvals`) records
   the question and mints a **pending** approval. It answers with the
   **approval id** — a UUIDv7, which the command prints. Asking spends
   nothing; it leaves the question pending.
2. **Grant.** `labcairn task approval-grant <approval-id>` (or
   `POST /approvals/{approval_id}/grant`) records the human's yes. **The
   grant takes no arguments about what is being approved** — the scope was
   written down at the ask, and the answer that could restate it would be a
   second place for the scope of a consent to be written. It grants the
   approval as recorded, or refuses naming why.
3. **Spend.** The loop spends the granted approval against the opinion it
   was asked for. The pairing is by **`feedback_id`**: `approval_ids` maps
   the opinion's `feedback_id` to the approval id that covers it, and
   `feedback_id` is read from `GET /review/opinions`, which lists the
   round's opinions with their `feedback_id`.

**The approval must cover the exact request, and "exact" is a digest.**
An approval is bound to a digest of the request it answers — the
capability, the resource, the arguments and the task — and that digest is
**recomputed at the moment of use** and compared. So an approval asked for
with a different spelling of the same intent is a different approval, and
the run refuses it rather than squinting at it. For one opinion the
request is: the capability `model.request`, the version's material as the
resource, and the arguments `{provider, model, path, excerpts,
purpose="transmit"}` — the excerpt being the opinion's desensitised
prompt (the comment and its anchored passage, scrubbed). The provider,
the model and the destination come from the workspace's own authorisation
record (`model_suggestions` in `providers.json`); the material's key comes
from the version's source.

**The difference between a missing approval and a wrong one.** An opinion
with **no** entry in `approval_ids` is recorded as **unauthorised** and
skipped, and no request is sent. An opinion whose entry is present but
does not cover the request — a digest mismatch, an expired approval, one
already spent, one asked for against another task — is recorded as
**refused**, with the refusal's reason attached, and it counts towards the
run's consecutive-failure ceiling. **A refused opinion is not a skipped
one**: the run kept trying and was refused, and the difference is visible
in the run's account.

**Two things the trial has to know before it starts.** First, **no
surface prints the ask for a review opinion today.** The CLI prints the
exact ask for the provider *probe*
(`labcairn task approval-request --capability … --root … --resource-key
… --arguments-json '…'`), but the review desk has no equivalent: the
approval's arguments are derived by the loop's own derivation, and no
route or command hands that derivation to an operator. The operator must
therefore derive the arguments the way the loop derives them, and the
digest is what says whether the two agree. Second, **the pairing is not
recorded anywhere.** An approval row carries the capability, the resource,
the digest and the state — not the `feedback_id` it was asked for — so
which opinion an approval belongs to is kept by the operator, in the map
passed to `/review/suggest` and in the trial's own notes.

**On failure.** A real-model failure takes the two paths plan §3.2
allows: **retry** (the loop's own `retry_attempts`, for the retryable
classes the authorisation record §5 names) or **substitute fallback**
(re-run with `mode="substitute"`, which spends nothing and needs no
approval). A substitute's output is **labelled as substitute** in every
record — it is never written as a real-model result. A refusal, auth
failure or budget stop ends the real run; record it as an issue,
severity `serious` (the loop continues on the substitute) or `blocker`
(no model path remains), type `model`.

**Who runs it, and what success looks like.** The **student operators**
run the loop under the advisor's direction — the advisor's consent was
granted before the loop (ask, grant, spend); the operator's job is to
pair each opinion's `feedback_id` with its granted approval and run the
request. Success is the loop returning a run account — run id, mode
`real`, model id, request count, tokens, durations, stop reason — with
the per-opinion outcomes recorded (spent / unauthorised / refused). The
run account is the evidence, not the suggestions' text.

**Gate slot this step fills:** G2-3 — one real model generating
suggestions within the authorised scope.

**Evidence slot:** PENDING — run id, mode, model id, requests, tokens,
durations, stop reason (or substitute-fallback note).

### Step 4 — Advisor and students watch the stage progress

**What.** The participants observe the loop's stages as they run: which
stage the task is in, what each stage produced, where the run stands.

**Entry points.**

```bash
GET /plan                  # the task's stage plan
GET /steps                 # the steps, with their states
GET /task                  # the task's current state
GET /events?...            # the event stream, paged
```

The web workbench (P4-UI) renders the same state; the trial may watch
through it or through the routes directly. The event stream is the
system's own record of what happened when — it is evidence, not
narration.

**Evidence recorded.** Per-stage outcomes and timestamps, read from the
event stream at trial time and preserved in the trial record by
reference (the workspace's event log; ids and timestamps, no content).

**On failure.** A stage that reports a refusal or an error is recorded
as an issue with the step name in `step`, the error text, the duration
and the retry count the record carries. Severity by effect: the loop
cannot continue → `blocker`; a wrong or lost result → `serious`; an
inconvenience with a workaround → `minor`; an improvement idea →
`suggestion`. Type by where it happened: `function`, `interface`,
`performance`, `model` or `documentation`.

**Who runs it, and what success looks like.** The **advisor and the
students watch together** — plan §9.2 step 4 is the advisor's and
students' observation step, not an operator's command. Success is every
stage of the loop reporting an outcome in the event stream — import,
suggest, review, preview, apply, deliverables — each with a timestamp,
read from `GET /events` at trial time and preserved by reference. The
event stream is the system's own record; nobody narrates it into the
record.

**Gate slot this step fills:** G1-3 — task stages and manuscript changes
give evident, comprehensible feedback.

**Evidence slot:** PENDING — stage outcomes, event-stream reference.

### Step 5 — Read each opinion with its evidence, one by one

**What.** For every opinion the advisor's comments carry, the reviewer
reads the opinion, the model's suggestion for it and the evidence the
suggestion cites — before deciding anything.

**Entry points.**

```bash
GET /review/opinions?project_id=...&version_id=...
GET /review/manuscript?project_id=...&version_id=...
```

`/review/opinions` returns the three separate facts per opinion — the
comment and its anchor (the chain's), the suggestion (what the model
proposed) and the decision (what the reviewer did). The manuscript read
gives the paragraphs in document order with the feedback anchors'
1-based numbering, so an opinion's anchor locates the text it is about.

**Evidence recorded.** Per-opinion: read/unread, whether the suggestion
matched the comment's intent, whether the cited evidence located
correctly (this feeds §9.3's coverage and evidence-localisation
measures). The review stays in the workbench; the record keeps counts
and issue references, not manuscript text.

**On failure.** A suggestion that misreads its opinion, or evidence that
points at the wrong text, is recorded as an issue — severity `serious`
(wrong result) or `minor` (imprecise), type `model` (the suggestion's
content) or `function` (the locating). These observations are the
raw material of step 12's quality conclusions.

**Who runs it, and what success looks like.** The **advisor and the
students read together** — plan §9.2 step 5 is a joint reading, each
opinion taken one by one: the comment, the suggestion, the evidence it
cites, before anyone decides. Success is every opinion carrying a
review note — read or unread, whether the suggestion matched the
comment's intent, whether the evidence located correctly — recorded as
ids and verdicts, not prose.

**Gate slot this step fills:** G1-2 — the opinion location and the
three-column workbench on real data; and §9.3's coverage and
evidence-localisation measures.

**Evidence slot:** PENDING — opinion count, per-opinion review notes
(ids and verdicts), evidence-localisation observations.

### Step 6 — Preview the modifications' impact

**What.** Before anything is applied, measure what the approved set
would do: how many edits, which paragraphs they touch, and the output
change summary.

**Entry points.**

```bash
POST /review/preview       # same body as /review/apply
```

The preview writes nothing — no file, no store row — and returns the
sha256 of the drafts the apply would publish. The workbench shows this
before the operator commits (plan §3.2's rule, at the surface).

**Evidence recorded.** The preview's edit count, affected-paragraph
list and output digests — recorded beside the apply result (step 7/8)
so the equality can be checked: **the digests the preview returned must
equal the digests the apply published**. A mismatch is a defect in the
loop's determinism, severity `serious`, type `function`.

**On failure.** A preview that refuses (no approved set, no operator
named) is a normal refusal — fix the precondition, not the tool. A
preview that succeeds but disagrees with the later apply is recorded as
an issue and investigated before the round continues.

**Who runs it, and what success looks like.** The **student operator**
runs the preview against the approved set (the advisor's decisions are
already recorded); the **advisor reviews the preview's output** before
anything is applied. Success is the preview returning an edit count, an
affected-paragraph list and the output digests — and nothing written: no
file, no store row.

**Gate slot this step fills:** G2-4 — the preview half of the
preview/apply digest equality the loop's determinism rests on.

**Evidence slot:** PENDING — preview digest set, edit count, affected
paragraphs.

### Step 7 — Approve the suggestions, one by one

**What.** Each suggestion receives a human decision: accept, partially
accept, reject, or request more evidence. **Nothing is applied without
this.** The decisions are recorded per suggestion, by the person who
made them.

**Entry points.**

```bash
POST /review/decision      # one verdict per suggestion
```

The verdicts come from the reviewer, not from the model and not from
another participant. The apply step (step 8) reads the decisions from
the store — it does not take them as call arguments — which is what
makes the applied set auditable after the fact.

**Evidence recorded.** Per-suggestion verdicts; the counts §9.3 asks
for (accepted / partially accepted / rejected / evidence-requested).
Each decision names its maker (the approver field the data model's
Approval record carries).

**On failure.** A decision that cannot be recorded (unknown suggestion
id, stale round) is refused by name; re-read `/review/opinions` and
decide against the current state. Record a lost or duplicated decision
as an issue, severity `serious`, type `function`.

**Who runs it, and what success looks like.** The **advisor** decides —
the verdicts come from the reviewer, not from the model and not from
another participant; students may read alongside but do not decide on the
advisor's behalf. Success is every suggestion carrying a verdict —
accepted, partially accepted, rejected, or evidence-requested — recorded
by the person who made it.

**Gate slot this step fills:** G2-4 — the per-item approval half of the
preview/apply pair; and §9.3's decision-count measure.

**Evidence slot:** PENDING — decision counts, per-suggestion verdict
ids.

### Step 8 — Apply the approved modifications

**What.** Run the stored, approved set through the binding and close
the round: the approved edits are applied to the manuscript, the output
version is published, and the four deliverables' binding is created.

**Entry points.**

```bash
POST /review/apply         # same body as /review/preview
```

The apply reads the decisions from the store (step 7's), runs the
binding's duplicate, staleness and consent guards, applies the edits and
publishes the output version. The binding's dossier names the task, the
input version, the output version and the publication receipts — the
ids every deliverable binds to.

**Evidence recorded.** The apply result's receipt ids, the output
version id, and the digests of the published drafts — compared against
step 6's preview (they must match). The dossier artifact id is
**required by step 9's export**; record it here.

**On failure.** The apply refuses on a guard (duplicate, stale, consent
missing) by name; the refusal is the correct behaviour — fix the
precondition. A cancelled or interrupted apply is recoverable: the
binding's cancellation path records `apply_cancelled`, and a new apply
against the same round re-runs it. A crash between write and confirm
leaves the store's transaction intact; re-run the apply. Any guard
failure that looks wrong (a duplicate refused that is not one, a consent
refused that was granted) is an issue, severity `serious`, type
`function`.

**Who runs it, and what success looks like.** The **student operator**
runs the apply (it reads the stored decisions, so no verdict is passed as
an argument); the **advisor watches the apply's progress** and confirms
the published output. Success is the apply returning receipt ids, the
output version id and the published drafts' digests — and those digests
equaling step 6's preview.

**Gate slot this step fills:** G2-4 — the apply/publish half of the
digest equality; and G2-1's closed binding.

**Evidence slot:** PENDING — apply result, receipt ids, output version
id, dossier artifact id, preview/apply digest equality.

### Step 9 — Generate the four deliverables

**What.** Produce the marked draft, the clean draft, the point-by-point
response table and the quality report — all four, bound to the one
closed round.

**Entry points.** The export reads the closed binding's manifest and
returns the four files (base64-encoded bytes, each with its sha256):

```bash
GET /review/deliverables?project_id=...&dossier_artifact_id=...
```

The manifest is the export's authority: the drafts are hash-checked
against the digests the manifest binds, and the response table and
quality report are rendered from the manifest's own JSON — not
re-derived. The workbench's delivery centre (P4-UI) drives the same
export.

**Evidence recorded.** Per deliverable: kind (`marked`, `clean`,
`response_table`, `quality-report`), relative path, size, sha256 —
checked against the manifest's bindings. The four digests and the
dossier id are the consistency evidence §9.3 and gate P4-G2 ask for.

**On failure.** A digest mismatch at export is a **stop**: the deliverable
would carry bytes nobody signed for. The export refuses; the trial
re-runs the apply (step 8) and re-exports. An interrupted export is
resumable — the resume re-lands only the files that do not hash to
their manifest digest, so an interruption costs one re-export, not a
corrupt deliverable. Record any mismatch as an issue, severity
`blocker` (the deliverable is untrustworthy until re-exported), type
`function`.

**Who runs it, and what success looks like.** The **student operator**
runs the export (it reads the closed binding's manifest); the **advisor
checks the four files** — marked draft, clean draft, response table,
quality report — against what the round produced. Success is all four
kinds present, each digest equal to the manifest's binding, all four
bound to the one task, input version and output version.

**Gate slot this step fills:** G2-2 — the four deliverables generated
and consistently bound.

**Evidence slot:** PENDING — four deliverable digests, dossier binding
check results.

### Step 10 — Export the full package through the delivery centre

**What.** Export the complete delivery package (all four deliverables
in one action) and, as needed, individual files, from the unified
delivery centre.

**Entry points.** The delivery centre in the web workbench drives the
same `GET /review/deliverables` export; the full package is the one
call's four files, and a single file is one deliverable from the same
response. The export writes into the task's output area under the
relative paths the manifest names — inside the workspace, which lives
under `E:/labcairn-local/` (or the workspace root the trial chose);
the authorised-environment copy of the package, if the advisor keeps
one, stays under `E:/trial-material/`.

**Evidence recorded.** The export record: what was exported, when, to
which paths, and the per-file digests (again against the manifest).
The delivery-centre interaction itself (what the UI showed, what the
operator did) is observed for gate P4-G1's usability rows.

**On failure.** An export that cannot write (locked file, full disk,
interrupted) reports which file failed; the resume path re-lands it.
A file lock held by Word/WPS is cleared by closing the host; the trial
records the interruption and the recovery (this is §7.3's evidence).

**Who runs it, and what success looks like.** The **student operator**
exports the full package from the delivery centre; the **advisor signs
off the export record** (what was exported, when, to which paths). Success
is the export writing all four files into the task's output area, each
hashing to its manifest digest — and the delivery-centre interaction
itself observed, since that observation is gate P4-G1's usability
evidence.

**Gate slot this step fills:** G1-1 — the walked path's last leg, from
apply to the delivery centre in one workspace.

**Evidence slot:** PENDING — export paths, per-file digest check,
interruption/recovery notes if any.

### Step 11 — Let the system keep the process records

**What.** No manual record-keeping: the system's own stores hold the
process — tasks, versions, opinions, suggestions, decisions, approvals,
stage runs, events, issues, artifacts and their digests. This step is
the **verification** that the records exist and bind to each other, not
a step that writes them.

**Entry points.**

```bash
GET /task                  # the task's state and its runs
GET /trajectory?project_id=...
GET /events?...
```

The trajectory view resolves the project's chain — task to versions,
opinions, suggestions, decisions, deliverables, issues — by id, which
is the trace the gates (P4-G2, P4-G4) are judged on.

**Evidence recorded.** A trace check: from input version to output
version, through the opinions and decisions, to the four deliverables
and every issue — all by id, all resolvable. G0 §6's link fields are
the checklist this walk verifies.

**On failure.** A link that does not resolve (a deliverable without its
version, a suggestion without its opinion) is an issue, severity
`serious`, type `function` — the trace is the product's own promise.

**Who runs it, and what success looks like.** The **student operator**
walks the trace at the end of the session — no manual record-keeping
happens during the loop, this step is the verification that the records
exist and bind. Success is every link resolving: from input version to
output version, through the opinions and decisions, to the four
deliverables and every issue — all by id. A gap names an issue; it is
not papered over.

**Gate slot this step fills:** G2-1 and G4-2 — the completed trace the
gates are judged on.

**Evidence slot:** PENDING — trace-walk result (ids resolved, gaps if
any).

### Step 12 — Advisor and students supply the quality conclusions

**What.** The participants record what the system cannot: subjective
experience, problem descriptions, improvement suggestions — through the
unified feedback form, and through the system's issue record for
anything that names a concrete defect. The form is structurally
complete (`READY FOR THE TRIAL` as its shape), but its advisor
confirmation signature is still outstanding — until it is recorded on
the pilot ticket's preparation record, the form must not be handed to
participants and this step does not run.

**Entry points.** The feedback form
([`LC-P4-PILOT-feedback-form-template.md`](LC-P4-PILOT-feedback-form-template.md)):
Part 1 once per submitter, Part 2 one item per problem (each maps to one
Issue record), Part 3 session experience, Part 4 triage (advisor). The
system side:

```bash
POST /issues                        # record one problem
GET /issues?project_id=...          # list, filter by status/severity
PATCH /issues/{issue_id}/status     # open -> confirmed -> fixed|wontfix
```

**The vocabularies are closed** (see §0): severity
`blocker|serious|minor|suggestion`, type
`function|interface|performance|model|documentation`. The form's
submitter-facing words map onto these at triage (the mapping is in §0).
The status is never set outright — a recorded issue is `open`, and the
states are walked by `PATCH`, so a "fixed" nobody confirmed cannot
enter the record.

**Evidence recorded.** The completed forms (filed in the trial's
records, outside the repository if they carry experience prose tied to
the material; the repository carries the Issue rows and the form
counts). Every Issue row: id, task id, stage, severity, type, linked
opinion/deliverable ids, status. These rows are §9.3's problem measures
and gate P4-G4's blocker/serious evidence.

**On failure.** A refused issue record (word outside a closed
vocabulary, missing project) is corrected and re-submitted — the
refusal names the word. A form item that cannot map to an Issue (Part
3's experience items) stays a form item; it is not forced into the
system record.

**Who runs it, and what success looks like.** Every **participant**
records their own findings — nobody records on another's behalf. The
advisor files the concrete defects through the system's issue record
(`POST /issues`); the advisor and the students fill the feedback form
(Part 1 once each, Part 2 one item per problem, Part 3 per session), and
the advisor triages (Part 4). Success is the completed forms ingested
through `scripts/pilot_feedback_ingest.py` — every Part 2 item mapped to
one Issue row with the closed vocabularies — and every `blocker` and
`serious` row carrying a triage outcome.

**Gate slot this step fills:** G4-3 — the efficiency, quality and
traceability measures assembled; G4-4 and G4-5 — the blocker and serious
issue lists triaged.

**Evidence slot:** PENDING — forms collected, issue rows written,
triage outcomes.

## 3. After the twelve steps — the measures and the gates

**Trial measures (plan §9.3).** The record assembles: wall-clock time
for the paper's full pass; count of manual out-of-band steps; the
decision counts (accepted / partially accepted / rejected /
evidence-requested); opinion coverage; opinion-to-modification
correctness; evidence-localisation correctness; four-deliverable
consistency; and the blocker/serious issues the participants found.
Long-term usage intent is **not** a metric — the group's own continued
use is the setting, and the trial's job is to find and fix defects.

**Issue handling after the trial.** Every recorded issue is triaged
(form Part 4): `blocker` issues are fixed before any wider trial or
explicitly block it; `serious` issues get an owner, a fix version and a
regression check — these are gate P4-G4's conditions, and the exit
skeleton's P4-G4 section holds their slots.

**Where the gates are judged.** The exit skeleton
([`../acceptance/P4-G1-G4-record-skeleton.md`](../acceptance/P4-G1-G4-record-skeleton.md))
lists the four gates' conditions, which ones this runbook's evidence
slots feed, and which need the real trial's numbers. The runbook does
not judge them; it produces the evidence the judgement reads.

## 4. Session logistics

**Machine and service.** One Windows host per session, the installed
package (the baseline version G0 §3 freezes), the service on loopback
(`serve --port 8000`), the web workbench in a browser. The session
token is read from the workspace, not shared in chat.

**Files per session.** Each session opens the workspace, selects the
task, and works the steps in order. A session that ends mid-loop leaves
the task's state on disk; the next session resumes with `task status`
and `GET /task` — the restart path the quickstart walks, and §7.3's
recovery evidence when it follows a failure.

**Privacy in the record.** Participants are named by role (advisor,
student-1, …) or by a pseudonym they choose; no real names, no
affiliations, no project numbers anywhere in any record this trial
writes — the same rule the desensitisation checklist applies to the
paper, applied to the trial's own records.

## 5. What this runbook can execute now, and what waits for the pilot's
material

**The runbook's steps are executable as written — the commands, routes,
preconditions and failure paths are all real surfaces this tree carries.
What the steps cannot do is run against the pilot's own bytes, and the
steps below are the ones that wait for them.** This is the honest split:
a step that needs a command and a step that needs material are different
kinds of "ready", and the trial opens on the first while the second
waits.

**Waits for material on disk.**

- **Step 1** waits for the desensitised copy to sit at the registered
  path (`E:/trial-material/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002.docx`).
  The registration record and its signature exist; the file the record
  measures must be there for the import to bind it. A missing file fails
  step 1's registration check, and that failure is a material-supply
  event, not a tool defect.
- **Step 2** waits on step 1's output — the input version the import
  creates. Its checks are executable the moment step 1 has run.

**Waits for the advisor's signature, material supply and the
participants.**

- **Step 12** waits first for the advisor's confirmation signature on
  the feedback form: the form is structurally complete, but until the
  signature is recorded on the pilot ticket's preparation record the
  handout stays closed and step 12 does not run. The signature is the
  advisor's act, named in the form's own How-to-confirm section.
- **Steps 4, 5, 12** wait for the session itself: the stage observations,
  the per-opinion readings and the quality conclusions are the
  participants' own observations, produced by people at the desk, not by
  commands. The runbook fixes what each observation records; the
  observations themselves are the trial.
- **Step 3** waits additionally for the workspace's own authorisation
  configuration (`model_suggestions` in `providers.json`, the record the
  authorisation record names) — the signed authorisation record permits
  the request, but the provider and model the request goes to must be
  configured in the workspace. A default install has no `providers.json`,
  so the loop's substitute path is the only runnable one until the
  advisor's configuration lands; the substitute run is labelled as such
  and never recorded as a real-model result (plan §3.2, decision D-4).

**Waits for nothing but the trial's own execution.** Steps 6–11 are
tool-driven end to end: the preview, the decisions, the apply, the four
deliverables, the export and the trace walk all run against whatever
workspace step 1 has built, and their evidence slots fill as the steps
complete.

**Nothing in this section is a `TBD`.** Every wait here names what it
waits for — a file, a session, a configuration — and none of them is a
decision somebody still owes. A step that waits on an undecided thing
would be written with the owner's name beside it; no step is.
