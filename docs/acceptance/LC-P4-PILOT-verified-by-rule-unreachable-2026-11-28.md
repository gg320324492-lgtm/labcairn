# LC-P4-PILOT — no surface can move a record to `verified_by_rule`

**Ticket:** LC-P4-PILOT (the gap the owner named on 2026-11-28: the store's
`advance` has no caller).
**Date:** 2026-11-28.
**Tree:** `e2feafd759388c063f1927f4f41ca3f1120dbc1d` (`main`'s tip as the
batch started, carried on the worktree branch
`claude/adoring-bardeen-ff1f33`). The measurement below was taken at that
commit; the record and the witness it names are the only files this work adds.
**That hash moved once.** The delivery-line rewrite re-hashed the commit the
batch started from, and the batch was measured at the tree it had before the
rewrite — the same tree, under the name it has now. The tree's witness for
the citations the records make (`tests/test_record_citations.py`) is what
found the old name still written here.
Windows 11 Pro (10.0.26300 x64, AMD64), Python 3.12.13 (the project's own
`.venv`).
**Status:** local evidence only. No push, no pull request, no CI run, no
merge. **The measuring window changed nothing under `src/`** — it measured
and recorded. **A second window then closed the gap** (the owner chose
option A by starting it), and changed the product: the closing section at the
end of this record says what was wired, what it cost and what was measured.
Read the measurement below as the state at the commit named above, and the
closing section as what is true after it.
**Material:** **none of the pilot's was read.** The measurement is a read of
this repository's own source at the commit named above, plus greps over
`tests/` and `web/src/`. No document text, digest of a document, or key of
the pilot appears in this record. No model request was made.

## The claim, and how it was measured

**`labcairn.evidence.store.advance` is the only path in the tree that can
move a record to `verified_by_rule`, and nothing in `src/` calls it.** The
measures:

1. `git grep -n "advance(" -- src/` returns one line, the definition
   (`src/labcairn/evidence/store.py:466`).
2. The two SQL writes of the status column in `src/` are
   `UPDATE evidence_records SET status = :status` at `store.py:517` (inside
   `advance`) and `store.py:620` (inside `attest`). `attest` writes
   `USER_ATTESTED` unconditionally and refuses everything else at
   `_require_transition` before the write; so the `verified_by_rule` value
   can reach the column only through line 517.
3. No other writer exists: `append_record` inserts the status the record
   model carries, and the application layer builds every record with
   `status=PLANNED` (model proposals, `application/evidence.py:361`) or
   `status=EXTRACTED` (person's claims, line 312; accepted proposals,
   line 670). `supersede_record` writes a replacement through `append_record`
   and only stamps `superseded_by` on the old row. The migrations insert
   nothing (revision 0005 creates the tables and their CHECKs).
4. `attest` also refuses records whose `created_by` is not `user`, so a
   model-written record cannot be attested out of the way.

**Why `advance` is the only path.** The store's transition table
(`ALLOWED_TRANSITIONS`, `store.py:102`) permits `extracted → verified_by_rule`
and nothing else does. The record model refuses a record *constructed* with
the status and no passing C1–C3 log entry, and the store's
`_require_catalog_backed` (at the `append_record` boundary) refuses one
*inserted* with the status whose passing entry does not name a registered
rule — so the status cannot be smuggled in at write time through a
record built elsewhere. The only remaining route is the transition
`advance` performs, and `advance` has no caller.

## The surfaces, and what each can write

Every surface a person can reach, at the commit named above:

| Surface | What it writes | Status it produces |
| --- | --- | --- |
| CLI `labcairn task claim` (`cli/commands.py:1473`) | person's claim via `record_claim` | `extracted` |
| CLI `labcairn task claim-attest` (`cli/commands.py:1576`) | attestation via `attest_claim` | `user_attested` |
| CLI `labcairn task proposal-confirm` (`cli/commands.py:1633`) | acceptance via `confirm_proposal` | `user_attested` |
| API `POST /claims` (`api/routes.py:454`) | same as `task claim` | `extracted` |
| API `POST /claims/extract` (`api/routes.py:500`) | model proposal via `extract_claim` → `record_model_proposal` | `planned` |
| API `POST /records/{id}/accept` (`api/routes.py:544`) | same as `proposal-confirm` | `user_attested` |

One CLI command asks a model and writes nothing into the ledger:
`labcairn task suggest` puts the answer in the task's output area
(`suggestions/{approval_id}.md`) and returns it — its docstring says so in
its own voice (*"it is nobody's evidence"*). The proposal-writing path is
the API's extraction route alone.

The application layer offers no other writer: `record_claim`,
`record_model_proposal`, `attest_claim` and `confirm_proposal` are the whole
list, and none of them imports `advance`
(`application/evidence.py:107-116` imports `append_record`, `attest`,
`supersede_record` and the readers — not `advance`). The CLI and the API
render the same four operations; neither has a verify route.

**So no record can ever hold `verified_by_rule` through any surface.** And
the same measurement narrows the rest of the vocabulary: every transition
*between* states — the endpoints' retreat to `extracted`, and the moves to
`conflicted` and `unsupported` that the table also allows from `extracted` —
is performed by `advance` and only by `advance` (`attest` moves to
`user_attested` and nothing else; no product module calls `advance`).
`detect_conflicts` finds disagreements and `gate` reports them, but neither
writes a status. **The reachable state machine is three states wide**:
`planned` and `extracted` at write time, `extracted → user_attested` through
the attestation door. The other three statuses — `verified_by_rule`,
`conflicted`, `unsupported` — and every retreat are states no surface can
reach.

## What is therefore unreachable, machinery by machinery

Half the evidence machinery describes a state the product cannot reach. At
the commit named above:

> **This section is now half false, and the closing at the end of this record
> says which half.** The verify door has since been wired, so the state is
> reachable — and every item below was **measured** against a rule-verified
> record. The measurements are in
> **`docs/acceptance/LC-P4-PILOT-gate-on-rule-verified-record-2026-11-29.md`**,
> and the short version is: **the three items this section called dead are
> live**, the store's `advance` preconditions and `UPGRADING_CHECKS` are live
> with them, the schema's CHECK is doing work, and the one item that is
> **still only described** is the web workbench's own read path — the frontend
> still meets the state in a test double. Read the list below as the state at
> the commit named above, and the closing section as what is true after it.

- **`CITABLE_STATUSES`** (`evidence/states.py:87`) holds
  `{verified_by_rule, user_attested}`. Only its `user_attested` half is
  reachable. The set is consumed by the store (`_require_supported_identifiers`
  at the door to any citable state), by the report's
  **evidence gate** — `_judge_status` refuses a record the document states as
  established unless its status is in the set — and by
  `_the_source_still_supports`, which runs C1 at the door for every citable
  record. All of that machinery's `verified_by_rule` half never fires.
- **The store's `advance` preconditions** (`_require_precondition`'s
  `VERIFIED_BY_RULE` branch, `store.py:715-735`): the passing-entry rule and
  the catalog rule, re-judged at transition time. Unreachable in the product.
- **`UPGRADING_CHECKS`** (`store.py:137`): the set `{C1, C2, C3}` whose pass
  may upgrade a record — consulted by `advance` and by the model's status
  validator, which no product path can satisfy for this status.
- **The checks C2 and C3 as *gate re-verifications*** (`gate._reverify`
  re-runs whatever the log records and compares): a log can only hold C1–C3
  entries if `advance` appended them — the sole `append_verification` call
  sites in `src/` are inside `advance` and `attest`, and `attest` writes C4
  only. `attest`'s dangling-source door
  (`_require_source_still_supports`) *runs* C1 but does not log it: it
  returns on a pass and refuses on a fail, and the verdict is never appended.
  So in the product every reachable log holds C4 entries at most. C2 and C3
  re-verification in the gate is dead code on any record the product wrote.
- **`FINDING_STATUSES`** (`reports/model.py:155`) holds
  `{extracted, verified_by_rule, user_attested}`. The middle member is
  unreachable; a report can state findings in `extracted` and
  `user_attested` only.
- **The web workbench** renders the full six-state vocabulary from the
  generated client (`web/src/api/generated.ts:1279`), and its local fake API
  (`web/src/test/fakeApi.ts:690`) even serves a record in the state — the
  one place in the tree a reader *can* meet a `verified_by_rule` record is
  the frontend's test double.
- **The schema CHECKs** (revision 0005) that constrain C2/C4 log entries and
  the status column are live but half-idle: a constraint that refuses a
  state nobody can write is not wrong, but it is not doing work either.

One consequence was already measured and closed in the previous batch: the
gate's "stale passing C1 entry" case — a `verified_by_rule` record whose
logged C1 pass no longer holds — is unreachable for the same reason (the
batch-20 review record and `attested-source-drift-2026-11-28` cover it; that
window's fix added `_the_source_still_supports`, which *is* live for
`user_attested` records).

## What was not measured

> **This list has been measured since it was written, and the items say who
> closed them.** The items below carry their own closing notes, and the one
> that had no closing note — **what the gate does with a record in the
> state** — is closed by the section at the end of this record.

- **Behaviour under a writer outside the product.** A SQL client or a
  future code path could insert a `verified_by_rule` row directly; the
  model, the store boundary and the schema each hold one of the three
  refusals, but this window did not build such a writer and drive it. The
  witnesses at `tests/test_evidence_store.py` cover the store's own refusals;
  what is not covered is that no *surface* reaches them.

  **Closed by the writer window, and the answer is not the one the item
  assumed.** The writer was built and driven, and each of the three refusals
  held against it — but they do not add up to a closed door, and the
  measurement found a path the item did not anticipate. The full account,
  the attempt-by-attempt verdicts and the mutation check are in **"The
  writer outside the product"** at the end of this record. The short version:
  **a writer that lands a located row *and* a forged passing log entry
  produces a record the product reads, the store never saw, and the report's
  evidence gate accepts with no finding at all.**
- **What the evidence gate does with a record in the state.** The gap
  closed; what the gate does with a record once it is in the state was not
  measured by the closing window, which measured the door.

  **Closed by the gate window, and the answer is that the gate
  re-verifies.** It re-runs the check the log records and compares, and a
  disagreement is a `drift` finding that refuses the report. The three items
  the gap made dead are live, and the measurement — including what is still
  only described — is in
  `docs/acceptance/LC-P4-PILOT-gate-on-rule-verified-record-2026-11-29.md`
  and in the closing section at the end of this record.
- **The analysis pipeline.** `labcairn.analysis` registers operators and
  renders charts, and its manifests bind a run's inputs and outputs — but it
  appends nothing to any evidence record's log. The option the owner may
  weigh — "verification happens only inside the analysis pipeline" —
  presumes a coupling this tree does not yet have; the measurement here is
  that the coupling does not exist, not that the pipeline could not carry it.
- **The evaluation harness's arms.** Whether the harness's blind-run arms
  ever construct the state through the store directly (the tests do —
  `tests/test_evidence_store.py` calls `advance` fifteen times — the
  harness's own arms were not inspected).

  **Closed by the closing window, and the answer is no.** A read of
  `tests/evaluation/` (every module, not only `arms.py`) for `advance`,
  `append_record`, `VERIFIED_BY_RULE` and `VerificationStatus` returns no
  occurrence: the harness's arms describe which *faces* of evidence an arm
  sees and build no evidence rows of their own. The only test code that
  constructs the state through the store is the store's own
  (`tests/test_evidence_store.py`), as this section said.

## The options, with their costs

The owner decides; the record's job is to make the decision a real one. Each
option names what it would do, what it would cost, and what it would not do.
No option in this table is recommended by the record; the measurement is
neutral about which the owner should want.

**Option A — wire a verify surface** (for example
`labcairn task claim-verify --check c1|c2|c3` and/or
`POST /records/{id}/verify`), calling the existing `advance` with the
matching `CheckKind`. What it would do: make the machinery live, give the
tree a second citable status, let a rule's pass stand beside a person's
attestation in the report's gate. Cost: a new application operation and
surface files (CLI and/or API), the TypeScript client regenerated, witnesses
for the new door, a shard re-measure (`python .github/remeasure_shards.py
<run-id>` — the numbers must come from a runner), and one CI run in the
end-of-batch PR. It would **not** decide *which* claims deserve a rule's
pass — that is a second decision the surface only makes possible.

**Option B — record the decision that verification lives only inside the
analysis pipeline**, and state what the unreachable machinery then is. Two
sub-shapes the owner would choose between: keep it as a **contract** (the
catalog, the preconditions and `CITABLE_STATUSES` are the API a future
pipeline wires into; the record says so, the docstrings say so, and the
witness below keeps the surfaces honest), or **remove** it (delete the
`advance` preconditions' dead half, the `VERIFIED_BY_RULE` members, and let
the state machine carry five states — the larger cut, with its own witness
cost: every test that constructs the state through `advance` today, thirty-one
call sites across six files, would be rewritten). The removal sub-shape has
a wider version worth naming: the same measurement that hides
`verified_by_rule` also leaves `conflicted` and `unsupported` without a
writer, and a removal that wanted the state machine to match what the
product can reach would cut those members too. What this option would
cost: an ADR or a decision record, and for the removal sub-shape a large
migration of the test tree. It would **not** make the pipeline actually
verify anything: the coupling does not exist today (see "What was not
measured").

**Option C — nothing now, the gap named and watched.** The record exists
(this document); the witness below makes the gap a failing test the moment
someone adds a surface, instead of a fact a reader cannot see. Cost: one
test file and the attention a red test demands when it goes red. It would
**not** resolve the question — the machinery stays half-idle, and the next
reader asks it again.

The options are not mutually exclusive in time: A can follow C, and B can be
recorded now and acted on later. What cannot be done by any option alone is
make the tree's claims and its behaviour agree — that is what the next
decision buys.

## The witness

`tests/test_surface_status_reach.py` — one file, two tests, `unit`-marked.
It reads the product's source as data: an `ast` scan over
`src/labcairn/`, so what matches is what the interpreter would load — an
import statement or a call expression — and a docstring that mentions
`advance`, a comment, or the name inside another identifier does not. It
asserts:

1. **no module in `src/labcairn/` imports `store.advance` or calls it** —
   any binding depth, any alias, and the three call shapes
   (`advance(...)`, `store.advance(...)`,
   `labcairn.evidence.store.advance(...)`). The record's central fact is
   watched: the moment a surface wires the writer, this test goes red and
   the integrator reads this record again. Its docstring says what it is
   watching and what will make it red, and that a red is **expected** at
   that moment, not a regression — the record names the decision that
   follows.
2. **no surface package names the unreachable status** —
   `VerificationStatus.VERIFIED_BY_RULE` (as an attribute access or an
   import) appearing anywhere under `application/`, `cli/` or `api/` is the
   act of a surface about to write it. The evidence and reports packages
   are deliberately not scanned: describing the status is the machinery's
   own job, and the scan would go red on the code that keeps the state
   machine honest.

`tests/` is not scanned either: the suite constructs the state through
`advance` on purpose — thirty-one call sites across six files at the
measured commit — because the machinery's own witnesses need a record in
the state.

**The scan's one blind spot, said plainly.** A writer reached through
dynamic indirection — `getattr` off a stringly-typed name, a dispatch
table of callables — does not read as an import or a call to `ast`, and
this scan cannot see it. The store's own refusals (the model validator,
`_require_catalog_backed`, the transition table) remain the second line
behind the witness: even a path this scan missed could not write the
status without a passing entry from a registered rule already in the log.

The witness was mutation-checked, and the checks are part of the evidence:
three wiring shapes (a function-level import and call, a package-level
`from labcairn.evidence import store` and call, an aliased
`import ... as` and call) each turned it red; a surface naming the status
member turned it red; and two controls stayed green — prose mentioning
`advance` in a docstring, and the tests' own legitimate use of the writer.
If a witness of this shape is judged misleading — a test that says "the
product cannot" about a state the owner may choose to enable next batch —
its own docstring is the answer: it names the decision point, and the
record carries the options. A brittle witness would be one that greps the
*tests*; this one does not.

<!-- Each branch of the tree the owner may cut is named above with what it
     would cost; the record recommends none of them. -->

## The gap closed — the verify door (option A)

**The owner chose option A by starting the window that wired it**, the same
day this record was written. This section is that window's account: what was
wired, what it cost, what was measured, and what the witness now says. It is
written because the witness above was designed to go red at exactly this
moment — it did, and it was inverted rather than silenced.

**The tree the closing was measured at:** `37624eaa6a0c5767215dc18b43f291ff4be02bc0`
(the worktree's branch tip before the closing changes) plus the closing
changes themselves, which land in the commit this section is committed with.
Windows 11 Pro (10.0.26300 x64, AMD64), Python 3.12.13 (the project's own
`.venv`). **The venv's editable install names the main checkout**, so every
test run below was launched with `PYTHONPATH` pointing at the worktree's
`src`; the console script was checked to be loading that tree (the new
`task claim-verify --help` exists only there), which is the check the
repository's own rules ask for when a tree is not the installed one.

### What was wired

The store is still the only writer of the status, and the three layers are
unchanged in their division of labour:

| Layer | What it holds |
| --- | --- |
| store (`evidence/store.py`) | `advance`, unchanged — the only writer of the status column, and the only place the rule catalog, the transition table and the identifier rule are enforced |
| application (`application/evidence.py`) | `verify_claim(context, evidence_id, check=...)` — the operation, and the only caller of `advance` in `src/` |
| CLI (`cli/commands.py`) | `labcairn task claim-verify <id> --check c1\|c2\|c3` — calls the operation |
| API (`api/routes.py`, `api/contracts.py`) | `POST /records/{evidence_id}/verify` with `{"check": "c1"\|"c2"\|"c3"}` — calls the operation; `ClaimVerified` is the response model |

The operation's rules, each a deliberate one:

* **The rule is run, not asserted.** `verify_claim` calls `advance` with the
  named `CheckKind`; the store evaluates it against the ledger's anchors,
  appends the verdict, and moves the status only on a pass. The status a
  report cites is the residue of a check that ran.
* **A check that does not pass does not move the record.** The store appends
  the verdict before judging the move; the operation commits it (it is
  evidence, and it says what the rule found) and raises
  `ApplicationRefusedError` with reason `verification_refused`, whose message
  carries the outcome and the detail. This is why the refusal is not a
  rollback: the record's log keeps the failing verdict, and the status stays
  `extracted`.
* **Only C1, C2 and C3 can verify.** C4's only outcome is `not_checked`; the
  operation refuses it with `arguments_invalid` before any check runs, rather
  than sending it into a move whose precondition could not hold.
* **A record the context's task does not hold is refused as not found.** One
  refusal for "no such record" and "another task's record", so a context
  cannot probe another task's ledger.
* **No capability is asked.** The checks read the ledger's own rows, not the
  material's bytes again — the posture `attest_claim` takes for the same kind
  of act. The write that admitted those rows was the ingestion's
  `source.inventory` question.

The store's file is in the table and **was not changed**: the record's option A
called the existing `advance`, and the existing `advance` already refuses
everything the new door must refuse. The closing window verified that by
driving it, not by assuming it (the refusals are in the mutation table below).

### What it cost

| Change | Size |
| --- | --- |
| `application/evidence.py` | `ClaimVerified`, `verify_claim`, module docstring (the operation and its refusals) |
| `application/refusal.py` | one reason, `verification_refused` |
| `application/__init__.py` | the export and the capability table's row |
| `cli/commands.py` | `task claim-verify`, one command |
| `api/routes.py`, `api/contracts.py` | the route and `RecordVerificationBody` |
| `web/src/api/generated.ts` | regenerated; +9 lines (`ClaimVerified`, `RecordVerificationBody`) |
| `tests/test_surface_status_reach.py` | inverted from "nothing wires it" to "the door is wired and is the only way in" |
| `tests/test_evidence_verify_door.py` | new; nine tests (six `integration`, three `e2e`) |
| `tests/test_api.py` | the mutating-surface set gains `POST /records/{evidence_id}/verify`; one docstring sentence now says three evidence acts instead of two |
| `tests/test_status_consistency.py` | the anchored-pointer witness's own probe destination is **read from `routes.py`** instead of hard-coded at 373 — a hard-coded line is a value that changes the day a route joins above it, and the witness's comment now says the verify route moved it |
| 7 documents (`docs/RELEASE-NOTES.md`, `docs/REVIEW-DOSSIER.md`, `docs/THREAT-MODEL.md`, two plans, one work-orders draft, `web/README.md`) | **citations re-pointed only** — the routes and CLI command added lines above pointers those documents carry, and the pointer witness names the destination; no words changed |

**The shard costs are stale, by the tree's own rule.** The work changes files
under `src/` and adds a test file, so `.github/ci-shards.json`'s witness will
fail until `python .github/remeasure_shards.py <run-id>` runs against a CI
run's log. The numbers must come from a runner; this window did not run CI
and did not guess. The batch's one pull request and one run supply the
run id. **The new test file must be registered** — the shard list and the
evaluation manifest are the integrating session's files, because other
windows in the batch add files too.

### What was measured

All commands run in the worktree, with `TEMP`/`TMP` at
`E:\labcairn-local\tmp` and distinct `--basetemp` per run:

| Command | Result |
| --- | --- |
| `ruff check` over the changed files | clean |
| `ruff format --check` over the changed files | clean, 9 files |
| `mypy --strict` (the project's full configuration) | clean, 515 source files |
| `pytest tests/test_evidence_verify_door.py -m integration` | 6 passed, 6.53s |
| `pytest tests/test_evidence_verify_door.py -m e2e` | 3 passed, 25.06s |
| `pytest tests/test_surface_status_reach.py` | 4 passed, 1.63s |
| `pytest tests/test_application_evidence.py` | 20 passed |
| `pytest tests/test_evidence_store.py` | 28 passed |
| `pytest tests/test_api.py` (the five contract and mutating-surface tests) | 5 passed |
| `pytest tests/test_status_consistency.py` | 597 passed, 16.82s |
| `pytest tests/test_record_citations.py tests/test_cli_evidence_writer.py tests/test_cli_confirmation_guidance.py` | 46 passed, 201.81s |

**One fact about this table's provenance.** The worktree the work was first
measured in was **removed by the host while the changes were uncommitted**;
the changes were rebuilt from this session's own operation log (every write
and edit recorded as it happened), and every run above was re-measured on the
rebuilt tree before the branch was committed. The branch's commit is the
durable copy; the numbers are the rebuilt tree's, not the lost one's. Nothing
about the product's behaviour depends on this, but a reader comparing a
number here with a missing worktree deserves to know which one was measured.

**The witnesses were mutation-checked, and each mutation is red for its own
property, not for lint or an import error.** Twelve cases, twelve reds; the
source was restored byte-for-byte after each:

1. the operation asks `advance` for `extracted` instead of the status — the
   pass witness fails;
2. the operation runs no check before judging the move — the failing-check
   witness fails (no verdict in the log, no outcome in the message);
3. the C4 guard is removed — the C4 witness fails (the wrong reason, and a
   log entry it said would not exist);
4. the transition table allows `planned -> verified_by_rule` — the proposal
   witness fails;
5. the operation stops checking the record's task — the cross-task witness
   fails;
6. `verified_by_rule` is removed from `CITABLE_STATUSES` — the gate witness
   fails;
7. the CLI sends `c1` whatever the operator typed — the console witness
   fails;
8. the CLI lets an unknown `--check` escape as a traceback — the CLI refusal
   witness fails;
9. the API route sends `c1` whatever the body said — the route witness
   fails;
10. the CLI calls the store's writer itself — the static witness fails;
11. the operation stops calling the writer — the static witness fails;
12. a surface holds the status column's SQL — the SQL-boundary witness
    fails.

The limits of these measurements: no runner measured them (no CI run, by the
batch's rule), so the shard costs above are stale rather than re-measured;
the CLI's end-to-end witnesses drive the console script from the worktree via
`PYTHONPATH`, not from a fresh install; and the API witness uses the
service's own `create_app` with the test's event-source adapter, as the two
other API test files do.

### What the witness now says

`tests/test_surface_status_reach.py` keeps its path and its subject; its
direction is inverted. It now asserts:

1. **the verify operation is the one caller of `store.advance`** under
   `src/` — a tree with no caller would be the old gap back, and a tree with
   a second caller would be a surface that skipped the layer;
2. **the call asks for `VerificationStatus.VERIFIED_BY_RULE`** — a wired
   writer asked for another status would leave the state unreachable;
3. **CLI and API import `verify_claim` and never call the writer or name the
   status member outside the operation**;
4. **the status column's SQL lives only in `evidence/store.py`.**

The record's old claims that are now **false for this tree**, and the
measurement above is the one that is superseded:

* *"no record can ever hold `verified_by_rule` through any surface"* — one
  can, through `task claim-verify` and `POST /records/{id}/verify`;
* *"the reachable state machine is three states wide"* — it is four wide
  now: `extracted -> verified_by_rule` is reachable from a person's act;
* *"C2 and C3 re-verification in the gate is dead code on any record the
  product wrote"* — it is live on rule-verified records, and the gate
  re-runs the logged checks before the report cites them;
* *the middle member of `FINDING_STATUSES`* — a report can now state a
  finding in `verified_by_rule`.

Still true, and now by construction rather than by absence: the store
remains the only writer, and the surfaces reach it only through the layer's
operation.

### What the closing did not decide

* **Which claims deserve a rule's pass.** The surface runs the check the
  operator names; nothing in it chooses a check for a claim. The record's
  option A said this is a second decision, and it is still open.
* **Option B's question** — whether verification should live only inside the
  analysis pipeline — is untouched: the pipeline still appends nothing to a
  record's log, and the new door does not make it do so. **A later window
  has since measured the pipeline's capacity** (see the options section and
  "What was not measured" above), and its finding is that the pipeline
  **could not** carry the ledger's rules as they stand — a computed number
  cannot be anchored, so C1, C2 and C3 have nothing to read. **The question
  itself remains the owner's**, and the record does not choose.
* **Behaviour under a writer outside the product** is no longer unmeasured —
  the writer window measured it, and what it found is the section below. The
  new door does not close that line, and does not pretend to.

## The door beside this one: the relocation, and what it costs

**This section is a later window's account**, written after the closing
window wired the verify door. It records a door that stands **next to** this
one, because the two are the same shape and the same question.

**What the measurement found.** A later replay of the pilot round on the
tree as it stands measured that **a task whose material moved could not
produce a report again** (`docs/acceptance/LC-P4-PILOT-round-replay-2026-11-28.md`
§6, and §6.1 for the closing). The report's own refusal names a remedy — the
old wording was *"Ingest the material again, then re-verify or re-attest the
claims it carries"* — and the round followed that sentence exactly on the
pilot's own records: the ingest works, and **every step after it refuses**.
`verified_by_rule → verified_by_rule` and `user_attested → user_attested` are
both refused, and the only state a rule's pass or a person's word can be
written from is `extracted`, which **nothing could reach**.

**So the missing transitions were `verified_by_rule → extracted` and
`user_attested → extracted`** — legal in ADR-0004 Contract 2's table, with
no writer anywhere under `src/`. That is the same shape as this record's
finding, one step further along the state machine: this record found the
*only* writer of `verified_by_rule` had no caller; the round found the
*only* way back out of `verified_by_rule` had no caller either.

**What it cost, measured.**

* **One application operation, one store writer, two surfaces.** The store
  stays the only writer of `evidence_records.status`; the surfaces reach the
  layer the way they reach `verify_claim`. The door is named
  `task claim-relocate` and `POST /records/{id}/relocate`.
* **One operation, not two.** The obvious reading is that the remedy needs
  a step to re-bind the bytes and another to move the status. It does not:
  a record names three hashes and `locate_anchor` reads the text **under the
  hash the anchor was bound to**, so after a re-ingest the old anchor
  resolves nowhere and the binding *has* to move with the status. One
  operation.
* **The old verdict must stop counting, and the log has to say so.** The log
  is append-only, so the pass earned against the old bytes is still there;
  the preconditions read the **latest** verdict of each check, and the
  relocation writes its own entry for each check it abandons. **That entry
  says `not_checked`, and the reason is that it is the truth**: the check
  did not run against the new bytes, so it has no conclusion about them.
  Writing `fail` there — the first implementation's choice — is a lie, and
  it is expensive twice over: a `fail` on C3 would make the record
  *conflict* with a sibling whose C3 passed, and a `fail` in any upgrading
  check would open the door to `extracted → unsupported`.
* **The remedy's wording changed**, from two steps to three: *"Ingest the
  material again, then relocate the claims it carries, then re-verify or
  re-attest them."* The two-step sentence was not wrong about the world; it
  was incomplete about its own remedy.
* **A shard re-measure and one CI run in the end-of-batch PR** — the same
  cost this record's option A named, for the same reason: the numbers must
  come from a runner.

**What the owner is now choosing between.** The measurement closed the gap
and did **not** settle the question, and the two answers are both real:

* **Build the door** — what was done. A record whose material moved can be
  made claimable again, and the report can then be written.
* **Do not build it, and change the refusal's wording instead**: say plainly
  that a record whose material moved is not repairable and must be recorded
  again from scratch. This is a real answer, it is cheaper, and it was
  available at the time the gap was measured. **The measurement does not
  choose between them**, and the round's own finding is only about which
  transitions had no writer — not about whether a door should exist.

**One consequence the owner should weigh.** A record that was citable and is
now `extracted` is not citable, so the report's gate refuses the task until
the record is verified again: a task that moved its material needs **two**
passes over its claims, not one. And the **attestation door is unchanged** —
`user_attested → extracted` is legal and now has a writer, but the move does
not re-attest, because a person's word is about bytes they read and the
bytes have moved.

**The witnesses.** `tests/test_claim_relocation.py` (the operation) and
`tests/test_claim_relocation_surfaces.py` (the console command and the API
route, and the report written afterwards through the console script). Both
are mutation-checked: eight mutations of the worktree's own source, each
turned the witness that owns its property red.

## The writer outside the product

**This section closes the last open item of "What was not measured" above.**
It is a third window's account, written after the closing window that wired
the verify door. It changed nothing under `src/`: the product is not what was
measured here.

**The tree the measurement was taken at:** `8ec690942cd602d9103ad972817a64077a5ee8e0`
(this worktree's branch tip, `claude/zealous-noyce-54abd1`) plus this
window's two files, which land in the commit this section is committed with.
Windows 11 Pro (10.0.26300 x64, AMD64), Python 3.12.13 (the project's own
`.venv`).

**A measurement note that is part of the evidence.** The `.venv`'s editable
install names the **main checkout** (`E:\LabCairn\src`), not this worktree.
A bare `pytest` run therefore imports and migrates the main checkout's tree.
The first mutation check this window ran was therefore **measuring the wrong
tree**: it mutated this worktree's `src/` and `migrations/`, and every
mutation came back green, because the tests never loaded the files that
were changed. That is the failure mode the repository's own rules warn
about — *"a copied virtualenv is not a virtualenv of its own"*, and the
check that settles it is *"apply a mutation that only the console script can
reach, and see whether the witness fails"*. Every run this window reports
sets `PYTHONPATH` to this worktree's `src`, and the mutation script guards
it: it prints the module path the tests load and refuses to mutate
anything unless that path is inside this worktree.

### The writer

`tests/test_evidence_outside_writer.py` holds it, as `OutsideWriter`. Every
method is a `connection.execute` of a SQL string. It never imports
`EvidenceRecord`, never calls `append_record`, and never touches the
application layer — it holds the database the way `psql` holds it, and it
commits, because a refusal that only holds until the next transaction is not
a refusal.

It writes into a database that is otherwise indistinguishable from one the
product wrote: the same migrated schema (at head), the same source, the
same page of text, the same anchor. The fixture is the store's own, copied
from `tests/test_evidence_store.py`.

### The three attempts, and what each refusal actually did

**Attempt 1 — the model.** The writer landed a row whose status is
`verified_by_rule`, with a span, a span hash, a source hash and a non-empty
anchor key — so every schema CHECK was satisfied — and **no log entry at
all**.

*The write succeeded.* The row is in the database; the schema accepted it.
The refusal came when the *product* read the row back:
`load_record` raised `pydantic.ValidationError`, and the model's own message
is the one the record's model validator carries:

> verified_by_rule requires a verification_log entry with check in {c1, c2,
> c3} and outcome 'pass' (ADR-0004 Contract 2). Status without a log entry
> is a schema violation (I3).

**The model's refusal held.** It held at *read*, not at write — the model is
not in the write path of a writer that does not use it, so a forged row sits
in the database until something reads it.

**Attempt 2 — the store boundary.** The writer's one way through the store
is `append_record`, and it handed it a record whose status is
`verified_by_rule` and whose log names `a.person` — a checker id no build
implements. The store refused with its own `LedgerError`:

> Contract 2: a verified_by_rule record needs a passing entry from a
> checker_id in the registered rule catalog, and 'a.person' is not one.

**The store's refusal held, and it was demonstrably the store's.** The
record in that attempt is *constructed successfully* before `append_record`
is called — the model was asked and said yes. So the refusal that follows
can only be the store's, which is the division of labour the store's
docstring claims, measured rather than asserted. The append also left no
row behind.

**Attempt 3 — the schema.** The writer landed a row whose status is
`verified_by_rule` with no span, no span hash, no source hash and an empty
anchor key. The database refused the write outright, and named the
constraint:

> CHECK constraint failed: ck_evidence_records_evidence_records_located_past_planned

**The schema's refusal held**, and it held at the earliest possible moment —
inside SQLite, on the write, before any product code runs. A second schema
refusal was measured on the same writer: a status outside the vocabulary
(`verified_by_ruel`) is refused by
`ck_evidence_records_evidence_records_status_vocabulary`.

**A third refusal the item did not name.** The migrated schema has **no
triggers** — revision 0005's own comment says why ("triggers would keep the
index in step with writes by the application, and silently miss every write
by anything else"). So there is no fourth layer waiting to catch a writer
that bypasses the three.

### What the three refusals do not add up to

This is the finding, and it is not what the open item anticipated.

**The three refusals each held, and together they leave a path open.** The
writer landed **two** rows and no product code:

1. a located row whose status is `verified_by_rule` (satisfying every CHECK
   the schema has), and
2. a `verification_records` row claiming C1 concluded `pass`, with
   `checker_id` `c1.source_exists` — an id that **is** in the registered rule
   catalog, because the writer copied it from a real check.

What happened, in order:

- **The schema accepted both rows.** Every CHECK was satisfied.
- **The store never saw the write.** It was not in the store's path.
- **The model accepted the row back.** `load_record` returned a record in
  `verified_by_rule` carrying one log entry.
- **The report's evidence gate accepted it too.** The gate — the last thing
  that runs before a report says something — judged the forged record and
  reported `passed` with **no findings at all**.

**Why each of the three refusals did not stop it.**

- The **model** requires *a* passing entry. It does not require the entry
  to be *true*, and it cannot: a `VerificationRecord` is a statement about
  the past, and the model has nothing to compare it against.
- The **store boundary** holds the registered-rule rule — but the writer
  used a *registered* id, so there was nothing to refuse. The store's rule
  is about *which* rules may vouch, not about whether the vouch happened.
- The **schema** holds the location rule — and the writer satisfied it,
  because a located row is easy to write.

**The narrow finding this does *not* make.** The gate does have a power the
three refusals do not: it re-runs the checks the log records, so a forgery
it can *disprove* is caught as a drift finding. A forged **C2** pass is
caught (re-running C2 says `fail`, because the record's text is not the
source's text). A forged **C1** pass whose anchor resolves *nowhere* is
caught (re-running C1 says `fail`). But a forged **C1** pass whose anchor
*does* resolve is **not** caught — because re-running C1 confirms it. That
is the narrow case, and it is the case the gate's own power cannot reach.

**Two further costs of a forged row, measured.**

- A forged **status alone** — a bare `UPDATE` of a legitimate located
  record's status, with no log entry — leaves the record **unreadable**
  rather than falsely verified. The model's I3 refusal fires on the read.
  A forged status *breaks* the record; a forged status *plus* a forged log
  entry *disguises* it.
- A forged row makes the **whole task** unreadable, not just the row:
  `load_task_records` loads and validates every record the task holds, so
  one forged row without a log entry takes the task with it.

### The witness, and the mutation check

`tests/test_evidence_outside_writer.py` — one file, eight tests, all
`negative`-marked. The claim is watched rather than asserted:

| Test | What it holds |
| --- | --- |
| `test_the_model_refuses_a_verified_row_the_writer_landed` | the model's I3 refusal fires on the row the writer landed |
| `test_the_store_boundary_refuses_a_verified_row_from_an_unregistered_rule` | the store's catalog refusal fires, and is the store's and not the model's |
| `test_the_schema_refuses_a_verified_row_with_no_location` | the schema's location CHECK fires, by name |
| `test_the_schema_refuses_a_status_outside_its_vocabulary` | the schema's vocabulary CHECK fires, by name |
| `test_the_three_refusals_do_not_add_up_to_a_closed_door` | **the open door**: the forgery is read, and the gate passes it with no finding |
| `test_the_gate_catches_a_forged_entry_that_re_running_would_refuse` | the gate's own power catches what it can disprove |
| `test_a_forged_status_alone_leaves_the_record_unreadable` | a forged status breaks the record rather than verifying it |
| `test_a_forged_row_breaks_the_task_that_holds_it` | a forged row takes the task with it |

**The witness is not satisfied by the store's own refusals**, which is what
the open item said was already covered: four of the eight tests drive the
writer's raw SQL, and the two that call `append_record` do so to show that
*the store's* refusal is the store's.

**The registration this file needs.** It is `negative`-marked, so the
integrating session files it in `tests/evaluation/manifest.py` under the
`negative` class — its own marker rules out the others — with the clause
`fabricated-citation`: the outside writer fabricates a verification the
product never performed. It also needs a shard entry in
`.github/ci-shards.json` with a measured cost, and the shard file's cost
witness will be red until the costs are re-measured on a runner.

**The mutation check, and what it measured.** Each witness was made red by
breaking the property it watches, with the tree restored after each one, and
the guard in place that proves the tests load this worktree:

| Mutation | The witness | Result |
| --- | --- | --- |
| the model stops refusing a status with no passing log entry | the model's refusal | **red** — `DID NOT RAISE ValidationError` |
| the store stops consulting the registered rule catalog | the store's refusal | **red** |
| the schema's `located_past_planned` CHECK is neutered | the schema's location refusal | **red** — `DID NOT RAISE IntegrityError` |
| the schema's `status_vocabulary` CHECK is neutered | the schema's vocabulary refusal | **red** — `DID NOT RAISE IntegrityError` |
| the gate stops re-running the checks the log records | the gate's drift finding | **red** — `passed=True` |
| the gate starts refusing a `verified_by_rule` record | the open door | **red** — the gate found the forgery |

**The sixth mutation is the one worth reading twice.** The open-door witness
is red when the door *closes*: a tree that refuses a forged
`verified_by_rule` record at the gate would fail that test. It is a
**floor, not a ceiling** — it says the door is open *now*, and a tree that
closes it must update this test and this record together. That is the
correct direction for a witness of an open door, and it is why the test
asserts that the forgery *succeeds*.

### What is left open

- **The door itself.** The three refusals hold, and a writer outside the
  product can still land a record the report's gate accepts with no
  finding. Nothing under `src/` changed here, so this is not a regression
  — it is a property of the tree as measured, and it was not named anywhere
  before this section.
- **What to do about it.** That is the owner's call, and the record's job is
  to make the decision a real one. The measurement says what the cost of
  each shape would be: a gate that refuses a `verified_by_rule` record whose
  log cannot be re-confirmed (a check, a trigger, or a signature over the
  log) would close the narrow case this section found; a rule that the
  *store* holds — rather than the model — would not, because the writer
  used a registered id.
- **The `verified_by_rule` half of `CITABLE_STATUSES`** remains live for
  the product's own records and is now also reachable by a writer outside
  it.

## The price of the other side — what the door is worth, and what removing it would take

**The tree the measurement was taken at:** `c354cbb1b3fb15a49f10ba6f3cbe597e054f666f`
(this worktree's tip; the door was wired at `f0773267` and the threat model's
claim was inverted with it at `f3f477ba`, both ancestors of that commit).
Windows 11 Pro (10.0.26300 x64, AMD64), Python 3.12.13 (the project's own
`.venv` at `E:/LabCairn/.venv`).
**Status:** local evidence only. No push, no pull request, no CI run, no merge.
**The measuring window changed nothing under `src/`.** It measured and
recorded; the removal was priced in a **copy of the tree outside the
repository**, and the copy was thrown away.
**Material:** **none of the pilot's was read.** The measurement is a read of
this repository's own source, plus greps over `tests/`, `web/src/` and
`migrations/`. No document text, digest of a document, or key of the pilot
appears in this record. No model request was made.

**This record does not choose.** The options section above says the
measurement is neutral about which option the owner should want, and this one
is neutral about the door: it prices what the door is worth and what removing
it would take, and it says which of the two prices is larger. **It does not
say which one the owner should want**, and the last section says so in the
record's own terms.

### The question, as the record left it

The options section above prices option A (wiring the door — done) and option
B (verification lives only inside the pipeline — priced by a sibling record,
`docs/acceptance/LC-P4-PILOT-analysis-pipeline-coupling-2026-11-28.md`, which
measured that the pipeline **could not** carry the ledger's rules as they
stand, because a computed number cannot be anchored, so C1, C2 and C3 have
nothing to read). **The price that was missing is the reverse of A.** This
section prices it: what the tree can do that it could not do before the
door, and what the tree would lose, and what would have to change, if the
door went.

### 1. What the door is worth now

Four capabilities. Each is named with the tree's own lines, each was
**exercised**, and each is watched by a witness that fails when the property
breaks.

**1.1 — A record can hold `verified_by_rule`, written by a rule the ledger
ran.** The store's `advance` (`src/labcairn/evidence/store.py:466`) is still
the only writer of the status column; the application layer's `verify_claim`
(`src/labcairn/application/evidence.py:508`) is the **only** module in
`src/` that calls it (`src/labcairn/application/evidence.py:590` passes
`VerificationStatus.VERIFIED_BY_RULE` as the target). The door is reached
from two surfaces: the CLI's `task claim-verify` (`src/labcairn/cli/commands.py:1644`,
calling the operation at `:1702`) and the API's `POST /records/{id}/verify`
(`src/labcairn/api/routes.py:576-602`).

> **Without the door this becomes unreachable.** `verified_by_rule` would
> return to being what the record's first section measured it to be: a state
> the product cannot write. The store's `advance` would stay where it is,
> and its `VERIFIED_BY_RULE` precondition branch
> (`src/labcairn/evidence/store.py:715-735`) would go back to being dead
> code in the product, and so would `UPGRADING_CHECKS`
> (`src/labcairn/evidence/store.py:137`), the model's own upgrade validator
> (`src/labcairn/evidence/record.py:370-382`) and the catalog rule
> (`src/labcairn/evidence/store.py:790`, `_require_catalog_backed`). **The
> status itself would not be deleted** — it is in the schema's CHECK
> (`migrations/versions/0005_evidence_ledger.py:121-123`), in
> `CITABLE_STATUSES` (`src/labcairn/evidence/states.py:87-89`) and in
> `FINDING_STATUSES` (`src/labcairn/reports/model.py:155-161`) — but nothing
> in the product would produce it.

**Witnessed by:** `tests/test_evidence_verify_door.py::test_a_rules_pass_moves_the_record_to_verified_by_rule`.

**1.2 — A rule's pass can stand beside a person's attestation in the
report's gate.** The gate judges a record citable when its status is in
`CITABLE_STATUSES` (`src/labcairn/evidence/gate.py:303-316`, `_judge_status`),
and the report's own builder reads the **same** set
(`src/labcairn/application/reports.py:883` and `:895`). Before the door,
that set had two members and only one of them was reachable; the record's
first section measured exactly this ("Only its `user_attested` half is
reachable"). Now both are reachable from the product, and the gate accepts a
set holding one of each.

> **Without the door this becomes unreachable.** The gate's set would be
> half-live again: `CITABLE_STATUSES` would hold a member no product record
> could carry, and the report builder's "which records does the gate judge"
> rule would only ever select attested records. The tree would keep a second
> citable status **on paper only**.

**Witnessed by:** `tests/test_evidence_verify_door.py::test_the_report_gate_cites_the_rule_verified_record_beside_the_attested_one` — which asserts that before the pass the gate refuses the set with a status finding, and after the pass `after.citable` holds **both** the rule-verified record and the attested one. **This is the witness that watches the door itself**; the gate's own witnesses
(`tests/test_evidence_gate.py::test_a_task_with_one_verified_record_passes`,
`:180-189`, and `::test_a_persons_attestation_is_citable_too`, `:191-203`)
build their records through the store and were green before the door. **The
door is what puts a rule-verified record into that set from the product.**

**1.3 — The gate's C2 and C3 re-verification is live on rule-verified
records.** `_reverify` (`src/labcairn/evidence/gate.py:367-392`) re-runs
whatever the log records and compares; `_logged_outcomes`
(`src/labcairn/evidence/gate.py:449-454`) reads the most recent verdict per
check, and `_run` (`src/labcairn/evidence/gate.py:457-463`) maps C1 to
source existence, C2 to quotation match and C3 to numeric consistency.
Before the door this was **dead code on any record the product wrote**: the
record's first section measured that "in the product every reachable log
holds C4 entries at most", because `attest` writes C4 only and `attest`'s
dangling-source door *runs* C1 but never logs it. A product record's log now
holds a real C1, C2 or C3 verdict, so the gate has something to re-run and
something to disagree with.

> **Without the door this becomes unreachable again.** The drift finding —
> "the record's log says C1 concluded 'pass', but re-running it now concludes
> 'fail'" — would be unreachable on any record the product wrote, and the
> gate's drift machinery would go back to describing a state the product
> cannot reach. The record's first section named this as a **consequence**
> ("the gate's 'stale passing C1 entry' case … is unreachable for the same
> reason") and the door is what closed it.

**What is witnessed, and by what.** The drift finding itself is watched by
`tests/test_evidence_gate.py::test_a_source_edited_after_verification_fails_the_gate`
(`tests/test_evidence_gate.py:353-376`), which edits the source after the
record's log says the rule passed and asserts the gate finds `drift` with
"no longer holds" in the reason. **That witness builds its record through
the store** — its `_verify` helper calls `advance` directly
(`tests/test_evidence_gate.py:164-172`) — so it was green before the door
and is green now. **The door does not make that witness red or green; it
makes the finding reachable on a record the product wrote**, which is the
part that was missing. The record's rule is that a witness must fail for the
property, and this one is named for what it actually watches: the finding,
not the door.

**1.4 — A report can state a finding in that status.** `FINDING_STATUSES`
(`src/labcairn/reports/model.py:155-161`) holds
`{extracted, verified_by_rule, user_attested}` — the record's first section
measured the middle member as unreachable, so a report could state findings
in `extracted` and `user_attested` only. The report's **status ceiling**
rule (`src/labcairn/reports/checks.py:246-262`, with the comparison at
`:353-361`) lets a report state the ledger's own status or the floor
(`REPORT_STATUS_FLOOR`, `src/labcairn/reports/checks.py:110`), so a report
may now state that a number was **verified by rule** and not only that it was
located.

> **Without the door this becomes unreachable.** The ceiling rule would keep
> its vocabulary and lose its reach: the strongest thing a report could say
> about a product-written record would be "extracted", and the
> `verified_by_rule` member of `FINDING_STATUSES` would be a member no
> report could ever carry.

**Witnessed by:** `tests/test_evidence_verify_door.py::test_the_report_gate_cites_the_rule_verified_record_beside_the_attested_one`, and by the report's own ceiling witness at
`tests/test_analysis_report_checks.py::test_a_report_that_overstates_the_record_verification_is_refused`
(`tests/test_analysis_report_checks.py:1120-1131`) — which, like the gate's
drift witness, builds its record through the store's `advance` rather than
through the door. **The door is what makes the status reachable on a record
the product wrote**; the witnesses above are what keep the ceiling rule
honest about it.

**Measured, not asserted.** The four witnesses above were run on this tree:

```
$ E:/LabCairn/.venv/Scripts/python.exe -m pytest tests/test_surface_status_reach.py \
      tests/test_evidence_verify_door.py -q --basetemp=<outside the repo>
13 passed, 15 warnings in 37.73s
```

and the two that carry capabilities 1.1 and 1.2 were run on their own:

```
$ ... -m pytest "tests/test_evidence_verify_door.py::test_a_rules_pass_moves_the_record_to_verified_by_rule" \
      "tests/test_evidence_verify_door.py::test_the_report_gate_cites_the_rule_verified_record_beside_the_attested_one" -q ...
2 passed, 8 warnings in 3.47s
```

### 2. What removing it would take

The removal was **priced by doing it**, in a clone of the repository made
outside the checkout (`git clone --no-hardlinks`), so that every number
below is a measurement and not an estimate. The clone was stripped of the
door — the operation, the two surfaces, the contract body, the exports, the
refusal reason — and the tree was then asked what it had lost.

**2.1 — The operation.** `verify_claim` (`src/labcairn/application/evidence.py:508`,
116 lines with its docstring) and `ClaimVerified`
(`src/labcairn/application/evidence.py:405`, 12 lines) go. The exports go
with them (`src/labcairn/application/__init__.py:251`, `:260`, `:416`,
`:534`). The refusal reason goes
(`src/labcairn/application/refusal.py:102`,
`ApplicationRefusal.VERIFICATION_REFUSED`, with its five-line comment
above it at `:97-101`).

**2.2 — The two surfaces.** The CLI command
`task claim-verify` (`src/labcairn/cli/commands.py:1644-1710`, 69 lines) and
the API route `POST /records/{evidence_id}/verify`
(`src/labcairn/api/routes.py:576-602`, with `RecordVerificationBody` at
`src/labcairn/api/contracts.py:185-194`) go.

**2.3 — The generated client contract.** `web/src/api/generated.ts` loses
`ClaimVerified` (`:186-189`) and `RecordVerificationBody` (`:656-658`).
**This is not optional and not a hand edit:** the file is generated, and
`tests/test_api.py::test_the_checked_in_typescript_is_what_the_python_models_produce`
(`tests/test_api.py:1525-1547`) compares the checked-in bytes with what the
Python models produce. Measured on the stripped clone:

```
$ PYTHONPATH=<clone>/src python -m labcairn.api.typescript web/src/api/generated.ts
wrote web\src\api\generated.ts
$ git diff --stat web/src/api/generated.ts
 web/src/api/generated.ts | 9 ---------
 1 file changed, 9 deletions(-)
```

**−9 lines, exactly the +9 the door added** (`git show f0773267 --stat`:
`web/src/api/generated.ts | 9 +`). The removal is symmetric with the
addition on this file.

**2.4 — The witnesses.** Two files:

| Witness | What it is | What removing the door does to it |
| --- | --- | --- |
| `tests/test_evidence_verify_door.py` | 562 lines, 9 tests — the door's own witness | **it cannot even be collected.** Measured on the stripped clone: `ImportError: cannot import name 'verify_claim' from 'labcairn.application'`. The whole file goes. |
| `tests/test_surface_status_reach.py` | 271 lines, 4 tests — the **inverted** static witness | **three of its four tests go red** (measured). It was inverted from "nothing wires it" to "the door is wired and is the only way in"; removing the door would mean inverting it **again**, back to the first section's claim — or deleting it. |

**2.5 — The static witness that was inverted to watch the door's presence.**
`tests/test_surface_status_reach.py` is the one. Its three measured reds on
the stripped clone:

```
FAILED tests/test_surface_status_reach.py::test_the_verify_operation_is_the_one_caller_of_the_advance_writer
FAILED tests/test_surface_status_reach.py::test_the_operation_asks_the_store_for_the_rule_backed_status
FAILED tests/test_surface_status_reach.py::test_the_surfaces_reach_the_status_through_the_operation
```

The fourth test — `test_the_status_column_is_written_only_by_the_store`
(`tests/test_surface_status_reach.py:240`) — **stays green**, because the
store is still the only writer of the status column after the door goes. That
is the point of the file's design: three of its four tests watch the door,
and the fourth watches something the door does not own.

**2.6 — The threat model's claim that was inverted with it.** The threat
model said, before the door, that "no module under `src/labcairn/` calls
`advance`"; the correction (`f3f477ba`) inverted it to "the layer's verify
operation is the only product module that calls it"
(`docs/THREAT-MODEL.md:795-802`), and the C14 row was re-pointed
(`docs/THREAT-MODEL.md:1062`). Removing the door would **invert it a second
time**, back to "no module calls it" — and the witness that guards it
(`tests/test_threat_model.py::test_only_the_layers_operation_runs_the_ledger_checks`,
`tests/test_threat_model.py:1326-1374`) would go **red**, with a message that
its own text says would then be wrong. Measured on the stripped clone, with
the door's leftover `advance` import also removed:

```
$ ... -m pytest tests/test_threat_model.py::test_only_the_layers_operation_runs_the_ledger_checks -q ...
>       assert modules == ["application/evidence.py"], (
E       AssertionError: the ledger's verification write is reached by nothing; the layer's
E       verify operation is the one product module that may reach it, and a surface that
E       reached past the layer would be here too:
E           assert [] == ['application/evidence.py']
1 failed in 2.06s
```

**2.7 — The `CITABLE_STATUSES` member, and what the gate does with it.**
This is the item the options section above called "the larger cut, with its
own witness cost". Two distinct prices, and they must not be confused:

- **The member alone.** `CITABLE_STATUSES`
  (`src/labcairn/evidence/states.py:87-89`) is a `frozenset` of two. Dropping
  `VERIFIED_BY_RULE` from it is a **one-line** change in the set. But it is
  not free: `CITABLE_STATUSES` is consumed in **five** places, and each one
  changes meaning.
  - `_judge_status` (`src/labcairn/evidence/gate.py:303-316`) refuses a
    record the document states as established unless its status is in the
    set. With the member dropped, a `verified_by_rule` record would be
    refused by the gate as a state a report may not cite — and the refusal's
    own message names the *other* route to citability ("a rule has verified
    it or a person has attested to it"), which would then be half false.
  - `_judge_identifiers` (`src/labcairn/evidence/gate.py:333`) skips a
    record with no identifiers; with the member dropped, a rule-verified
    record's identifiers would no longer be checked at the report's last
    door.
  - `_the_source_still_supports` (`src/labcairn/evidence/gate.py:419`) runs
    C1 for every citable record; with the member dropped, a rule-verified
    record's source would no longer be re-checked for drift.
  - The report's builder (`src/labcairn/application/reports.py:883`, `:895`)
    selects which records the gate judges by the same set; with the member
    dropped, it would select attested records only.
  - **The store's own write-time rule**
    (`src/labcairn/evidence/store.py:272`, in
    `_require_supported_identifiers`, which is called at `:171` on every
    insert): a record moving to a citable status must have every identifier
    it names resolved. With the member dropped, a record could not be
    written as `verified_by_rule` **at all** — the store would no longer
    treat that status as one a record may hold. **This is the fifth
    consumer, and it is the one that makes "drop the member" a cut to the
    store's write path rather than a cut to the gate's read path.**
- **The status itself.** `VERIFIED_BY_RULE` also lives in
  `ALLOWED_TRANSITIONS` (`src/labcairn/evidence/store.py:112`, `:118`),
  `FINDING_STATUSES` (`src/labcairn/reports/model.py:158`), the model's
  upgrade validator (`src/labcairn/evidence/record.py:372`), the store's
  catalog rule (`src/labcairn/evidence/store.py:790-810`), the store's
  precondition branch (`src/labcairn/evidence/store.py:715-735`),
  `UPGRADING_CHECKS` (`src/labcairn/evidence/store.py:137`), the schema's
  status CHECK (`migrations/versions/0005_evidence_ledger.py:121-123`), the
  frontend's status union (`web/src/api/generated.ts:1288`) and the
  frontend's test double (`web/src/test/fakeApi.ts:690`, which serves a
  record in the state).

**The removal's own cost, measured on the fully stripped clone** — the
tree's **witness** counts, and they are the number the owner should weigh:

```
$ ... -m pytest tests/test_surface_status_reach.py tests/test_threat_model.py \
      tests/test_status_consistency.py tests/test_api.py -q ...
FAILED tests/test_surface_status_reach.py::test_the_verify_operation_is_the_one_caller_of_the_advance_writer
FAILED tests/test_surface_status_reach.py::test_the_operation_asks_the_store_for_the_rule_backed_status
FAILED tests/test_surface_status_reach.py::test_the_surfaces_reach_the_status_through_the_operation
FAILED tests/test_threat_model.py::test_only_the_layers_operation_runs_the_ledger_checks
FAILED tests/test_status_consistency.py::test_every_declared_anchor_carries_the_line_and_the_words_it_cites
FAILED tests/test_status_consistency.py::test_the_anchor_check_fails_when_a_pointer_or_its_words_are_wrong
FAILED tests/test_api.py::test_the_mutating_surface_of_the_service_is_exactly_the_routes_it_admits
7 failed, 745 passed, 1 skipped, 13 warnings in 102.99s (1:42)
```

Plus the generated-client witness, which was red on the stripped clone
before the regeneration and **green after it** (§2.3), and plus the door's
own witness file, which cannot be collected at all (§2.4). **Eight witnesses
go red across four files; a fifth file cannot be collected at all.**

**2.8 — The pointers the documents carry.** The status-consistency witness
(`tests/test_status_consistency.py`) holds the documents' pointers to
source lines, and removing the door moves the lines below it. Measured on the
stripped clone: **17 pointers in 17 documents** fail, naming ten line
numbers in two files:

```
src/labcairn/api/routes.py:263, 376, 875, 957, 1213, 1346
src/labcairn/cli/commands.py:2754, 2823, 3301, 3338
```

The 17 documents are `docs/PHASE_1_WORKORDERS.md`,
`docs/RELEASE-NOTES.md`, `docs/REVIEW-DOSSIER.md`, `docs/ROADMAP.md`,
`docs/THREAT-MODEL.md`, `web/README.md`, and eleven more —
`docs/acceptance/LC-P2-14-second-blind-round-2026-11-14.md`,
`docs/changelog/phase-2.md`, and nine under `docs/plans/`
(`LC-P1-01-task-breakdown.md`, `LC-P1-10-task-breakdown.md`,
`LC-P1-13-14-task-breakdown.md`, `LC-P2-02-task-breakdown.md`,
`LC-P3-05-shell-implementation-plan.md`, `P2-AMD-01-provider-and-data-options.md`,
`PHASE_2-capability-reuse-matrix.md`, `PHASE_2-work-orders-draft.md`,
`PHASE_3-work-orders.md`). **Every one of those pointers would have to be
re-pointed, and the witness is what says so.**

**2.9 — The API's mutating surface.** The API's own witness names the
service's mutating routes, and the door's route is one of them
(`tests/test_api.py:1208`, `"POST /records/{evidence_id}/verify"`).
Measured on the stripped clone:

```
E       AssertionError: assert {...} == {...}
E         Extra items in the right set:
E         'POST /records/{evidence_id}/verify'
```

**2.10 — The record's own text.** This section is part of that cost: the
options section above, the "The gap closed — the verify door (option A)"
section, the "What the writer outside the product" section and its mutation
table, and the first section's "What is therefore unreachable, machinery by
machinery" — all of which describe a door that is open. Removing the door
makes them describe a tree that no longer exists, and the record would have
to be rewritten, not annotated. **This is the one item on the list that
cannot be got back by re-running anything.**

**2.11 — The shard list.** `.github/ci-shards.json` names both witness
files (`:259`, `:299` for `test_evidence_verify_door.py`; `:236`, `:506`
for `test_surface_status_reach.py`). Deleting a test file means the shard
partition is re-made (`python .github/make_ci_shards.py`, which refuses to
guess a cost it has not measured) and the costs are **re-measured on a
runner** (`python .github/remeasure_shards.py <run-id>`) — the numbers must
come from a runner, not from a development machine.

**2.12 — The measured size of the removal.** The stripped clone's `src/`
diff, after **every trace** of the door was cut — the operation, the result
class, the module's docstring section, the two surfaces, the contract body,
the exports, the `__all__` entries, the refusal reason and its comment, and
the now-unused `advance` import:

```
 src/labcairn/api/contracts.py        |  12 ----
 src/labcairn/api/routes.py           |  30 ------
 src/labcairn/application/__init__.py |   5 --
 src/labcairn/application/evidence.py | 144 ---------------------------------
 src/labcairn/application/refusal.py  |   6 --
 src/labcairn/cli/commands.py         |  69 -------------------
 6 files changed, 266 deletions(-)
```

**−266 lines under `src/`**, plus the −9 in the generated client, plus the
562-line witness file that goes, plus the eight witnesses that go red, plus
the 17 pointers in 17 documents.

**A first strip, and why this number is the second one.** The first cut left
the door's module-docstring section, its `__all__` entries and the
`advance` import behind, and measured **−223**. That number was wrong for
the question, and the difference is the point: **a partial removal is not a
removal, and it under-prices the removal by 43 lines.** The tree's own rule
about a value that can change applies here — the figure was re-measured on a
complete strip, and the complete strip is the one recorded. The same strip
found the residue the first one left, and §5's last measurement is what a
partial removal looks like from the witness's side.

**2.13 — What the tree would lose that it cannot get back.** The options
section's option B **remove** sub-shape said this, and the measurement
agrees and sharpens it: the *machinery* can be deleted and rebuilt, but three
things would be gone for good.

1. **The tree's second citable status, as a thing the product does.** The
   status would remain in the schema, in the vocabulary and in the gate's
   set — a member no product record could carry. That is the state the first
   section measured and the whole batch existed to close. **Removing the
   door does not restore the earlier state; it restores a tree that *claims*
   the earlier state and does not have it** — a five-status vocabulary whose
   sixth member is unreachable, which is what the first section called
   "half the evidence machinery describes a state the product cannot reach".
2. **The gate's drift finding on product-written records.** With no rule
   ever writing a C1, C2 or C3 verdict into a product record's log, the
   gate's `_reverify` has nothing to re-run on those records, and the
   "the record's log says C1 concluded 'pass', but re-running it now
   concludes 'fail'" finding is unreachable on every record the product
   wrote. The gate would still catch source drift for **attested** records
   (through `_the_source_still_supports`, which runs C1 without logging it),
   but the *logged* drift — the disagreement between what the ledger recorded
   and what the check says today — would be gone.
3. **The report's ability to state that a number was verified by rule.** The
   ceiling rule would keep its vocabulary and lose its reach.

**What would not be lost:** the store's `advance` and its whole rule set
(C1, C2, C3, the catalog, the preconditions, the transition table), the
schema's constraints, the model's validators, `CITABLE_STATUSES` itself, and
the ability to write `verified_by_rule` **from a writer outside the
product** — which the sibling section above measured and did not close. A
removal would therefore leave a tree whose only writer of the status is a
writer the product does not have.

### 3. The two prices, side by side

| | **Keeping the door** | **Removing the door** |
| --- | --- | --- |
| `src/` | **+266 net lines** (the door's own cost, `git show f0773267 --numstat -- src/`: 272 added, 3 deleted, and the 3 are re-points) | **−266 lines** (measured on the fully stripped clone) |
| Generated client | +9 lines | **−9 lines**, and a **mandatory** regeneration (`tests/test_api.py:1532`) |
| Witnesses | 13 tests, green (measured: `13 passed`) | **8 witnesses red across 4 files**, plus a fifth file that cannot be collected (measured) |
| Documents | — | **17 pointers in 17 documents** to re-point (measured) |
| The threat model's claim | inverted once, at `f3f477ba`, and it is **true** | inverted **again**, and `tests/test_threat_model.py` goes **red** (measured) |
| The record's own text | describes the tree as it is | describes a tree that no longer exists; rewritten, not annotated |
| The shard list | current | re-made and **re-measured on a runner** |
| What the tree can do | a rule's pass can make a claim citable, and a report can state it | the status is unreachable again; the gate's logged-drift finding is unreachable on product records |

### 4. Is the comparison lopsided?

**The two prices are the same size, and that is the measurement.** The
removal is **−266 lines of `src/`** against the door's **+266 net**; **−9
lines** of generated client against the door's **+9**. The code is a wash.
What removing the door adds is **not code** — it is witnesses that go red
across four files and a fifth that cannot be collected, seventeen documents'
pointers that move, one threat-model claim that has to be inverted a second
time, and a record that has to be rewritten. **The tree's rules charge that
more than the code is worth**: a witness that has to be rewritten to stop
watching a property is a witness that was there to be watched.

**But the comparison is not one-sided, and the record says so plainly.**
Two things push the other way, and they are measurements, not preferences:

1. **The door costs a shard re-measure and a CI run**, and it stands in the
   way of the option the sibling record priced — verification living inside
   the analysis pipeline — because a pipeline that could carry C1, C2 and C3
   would be a **second** writer of the status, and the tree's rule is that
   the store's writer has exactly one product caller.
2. **The door's own worth is partly a promise rather than a use.** The
   record's first section measured that the machinery was unreachable
   because nothing wrote the status; the door makes it reachable, but
   **nothing in the tree yet calls it in a workflow** — the surfaces exist
   and are correct, and the tree has no pipeline, no scheduler and no
   automatic verification that would use them. The record says the door
   "would **not** decide *which* claims deserve a rule's pass — that is a
   second decision the surface only makes possible", and that second
   decision has not been made.

**So the comparison is lopsided in the tree's own terms, and the direction
of the lopsidedness is worth stating precisely: the *code* is symmetric and
the *witnesses* are not.** Keeping the door costs the code it costs and
leaves every witness green. Removing it saves the code and spends the
witnesses, the documents and the record. **The owner may still prefer to
remove it** — the door's own second decision is unmade, the pipeline option
is blocked behind it, and a tree that does not do a thing is not a tree
that failed at it. That is a judgement about what the tree is *for*, and the
record's job is to make it a real one.

**This record does not choose.** The options section above says no option in
it is recommended, and this one is neutral in the same way. It prices both
sides, it says which price is larger in the tree's own currency, and it
leaves the decision where the record leaves every other decision: with the
owner.

### 5. What the measurement found that contradicts the brief

**The threat model's correction was partial, and the prose it left is still
false.** The brief for this window said the threat model's claim "was
inverted with" the door, and the correction at `f3f477ba` did invert the
*claim* — the paragraph at `docs/THREAT-MODEL.md:795-802` and the C14 row
at `:1062` now say the opposite of what they said before. **But the same
section still carries the old claim in two other places, and no witness
reads either of them.**

`docs/THREAT-MODEL.md:784` — the **section heading**:

> `### 6.4 A claim is recorded and proposed by the product, but not verified by it`

**"not verified by it" is now false.** The product does verify claims; that
is what the door is.

`docs/THREAT-MODEL.md:822-826` — the **section's closing paragraph**:

> **What this means for a reviewer:** a report can be produced end to end from
> a record the product wrote, and the *words* of a proposal now come from a
> model rather than from the caller. A surface that runs C1, C2 or C3 is still
> not demonstrated — `advance` remains the only path to a verified state and no
> product module calls it.

**Every clause of the last sentence is false.** A surface *does* run C1, C2
or C3 — `task claim-verify` and `POST /records/{id}/verify` name the check
and the tree runs it. A product module *does* call `advance` —
`src/labcairn/application/evidence.py:590` is the only one that does, which
is the corrected claim twenty-eight lines above, so the document now
**contradicts itself**: line 797 says "the layer's verify operation is the
only product module that calls it" and line 825 says "no product module
calls it".

**And nothing watches it.** The threat model's own witness suite is **green
on this tree** — measured:

```
$ E:/LabCairn/.venv/Scripts/python.exe -m pytest tests/test_threat_model.py -q \
      --basetemp=<outside the repo>
40 passed in 6.15s
```

The witness that guards the corrected claim
(`test_only_the_layers_operation_runs_the_ledger_checks`) reads the **tree**,
not the document's prose, so it stays green while the prose is false. A
grep for the heading finds it only in `docs/THREAT-MODEL.md` itself:

```
$ grep -rn "not verified by it\|no product module calls" tests/ docs/ src/ web/
docs/THREAT-MODEL.md:784:### 6.4 A claim is recorded and proposed by the product, but not verified by it
```

**This finding is reported rather than worked around**, because this window
owns only the acceptance record and **not** `docs/THREAT-MODEL.md` — the
file is another window's, and the correction is that window's to make. The
finding is what the tree's own rule asks for: *"a property that is stated and
not watched is not held."* **Here the property is stated, contradicted by
the tree, and not watched at all.**

**One more measurement, on the threat-model witness's own behaviour.** On a
**partial** strip — the door removed but the `advance` **import** left
behind in `src/labcairn/application/evidence.py`, which the complete strip
of §2.12 does remove — the threat model's witness **stayed green**:

```
$ ... -m pytest tests/test_threat_model.py::test_only_the_layers_operation_runs_the_ledger_checks -q ...
1 passed in 0.99s
```

It went red only when that import was also removed
(`assert [] == ['application/evidence.py']`, §2.6). The reason is in the
witness's own code: it collects a module when the module **imports or
calls** `advance` or `append_verification`
(`tests/test_threat_model.py:1352-1364`, with the import test at
`:1357-1358`), so an unused import is enough to satisfy it. **The
measurement's point is that a partial removal leaves the tree green** — and
a partial removal is what a removal in progress looks like. A tree can be
half-removed and every witness green, **and the line count would under-
report the removal by 43 lines** (§2.12).

### 6. What this record does not decide

- **Whether the door should stand.** The record prices both sides and says
  which is larger in the tree's currency. The owner decides.
- **Whether the threat model's stale prose is corrected.** It is another
  window's file, and this window reports the finding instead of touching it.
- **Whether the second decision the door makes possible should be made** —
  *which* claims deserve a rule's pass. The options section above named it,
  and the door does not make it.
- **What the pipeline option costs now that the door stands.** The sibling
  record priced it against a tree without a door; a door narrows the
  pipeline's room, because the store's writer may have exactly one product
  caller. **That is a fresh question, and this record does not answer it.**

### 7. What was measured here, and one witness that was already red

**The commands, and their real results.** Every run below used a
`--basetemp` outside the repository, with `TEMP` and `TMP` pointing at
`E:\labcairn-local\tmp`, and `PYTHONPATH` pointing at this worktree's `src`
(the installed console script names the main checkout, so the worktree's
tree is the one under test).

| Command | Result |
| --- | --- |
| `pytest tests/test_surface_status_reach.py tests/test_evidence_verify_door.py -q` | **13 passed**, 15 warnings, 37.73s |
| `pytest "tests/test_evidence_verify_door.py::test_a_rules_pass_moves_the_record_to_verified_by_rule" "tests/test_evidence_verify_door.py::test_the_report_gate_cites_the_rule_verified_record_beside_the_attested_one" -q` | **2 passed**, 8 warnings, 3.47s |
| `pytest tests/test_threat_model.py -q` | **40 passed**, 6.15s |
| `pytest tests/test_record_citations.py -q` | **17 passed**, 1.46s |
| `pytest tests/test_status_consistency.py tests/test_scaffolding.py -q` | **614 passed**, 14.89s |
| `pytest tests/test_record_citations.py tests/test_status_consistency.py tests/test_scaffolding.py tests/test_threat_model.py tests/test_surface_status_reach.py tests/test_evidence_verify_door.py -q` | **684 passed**, 15 warnings, 42.14s — the tree's witnesses, on the edited record |
| `pytest tests/test_threat_model.py tests/test_surface_status_reach.py tests/test_evidence_verify_door.py tests/test_ci_shard_coverage.py -q` | **1 failed, 100 passed**, 35.73s — the failure is below |
| `ruff check .` | **All checks passed** |
| `ruff format --check .` | **591 files already formatted** |
| `mypy --strict src` | **Success: no issues found in 227 source files** |

**The removal's measurements, on the stripped clone** (a `git clone` of this
repository made outside the checkout, so the tree it was measured on had its
history, its `docs/` and its `web/`):

| Command | Result |
| --- | --- |
| `pytest tests/test_surface_status_reach.py tests/test_threat_model.py tests/test_status_consistency.py tests/test_api.py -q` | **7 failed, 745 passed**, 1 skipped, 13 warnings, 102.99s |
| `pytest tests/test_evidence_verify_door.py -q` | **collection error** — `ImportError: cannot import name 'verify_claim' from 'labcairn.application'` |
| `pytest tests/test_threat_model.py::test_only_the_layers_operation_runs_the_ledger_checks -q` (import left behind) | **1 passed in 0.99s** — a partial removal stays green |
| `python -m labcairn.api.typescript web/src/api/generated.ts` then `git diff --stat` | **1 file changed, 9 deletions** — the client's share of the removal |
| `git diff --numstat -- src/` | **0 added, 266 deleted** across 6 files |

**The one failure is a witness that was already red before this window
began, and it is not about the door.** Measured:

```
$ ... -m pytest tests/test_ci_shard_coverage.py -q
FAILED tests/test_ci_shard_coverage.py::test_the_costs_belong_to_the_tree_they_were_measured_on
E   AssertionError: ... on ubuntu-latest these files changed since the costs were measured ...
E     tests/test_drill_rewrite_interrupted.py
E   Re-measure the costs on the runner and regenerate the shard file.
```

The named file is `tests/test_drill_rewrite_interrupted.py`, which this
window did not touch, and the witness's own message says the partition is
"outside the limit by structure" on that file alone. **The red was
confirmed to predate this window** by stashing this window's only change
and re-running it:

```
$ git stash push -- docs/acceptance/LC-P4-PILOT-verified-by-rule-unreachable-2026-11-28.md
$ ... -m pytest tests/test_ci_shard_coverage.py::test_the_costs_belong_to_the_tree_they_were_measured_on -q
1 failed in 0.36s
$ git stash pop
```

**It is reported rather than worked around**, because the tree's rule is
that a red is measured and named rather than silenced, and because the fix
is a **runner's** measurement — `python .github/remeasure_shards.py
<run-id>` — which this window cannot make and this window was told not to
start a CI run for. **No value in this record depends on that witness.**

## The gap closed a second time — what the gate does with the state

**The item this section closes.** The verify door's own section above says
what was wired; it did not say **what the evidence machinery does with a
record once it is in the state**. The item was: *"nothing has measured what
the gate actually does with it"*, and the machinery-by-machinery section
above named three things the gap made dead — the second half of
`CITABLE_STATUSES`, the gate's **C2 and C3 re-verification**, and the middle
member of `FINDING_STATUSES`.

**The answer, and the record that holds the measurement.**
`docs/acceptance/LC-P4-PILOT-gate-on-rule-verified-record-2026-11-29.md`.
In short:

- **The gate re-verifies; it does not take the logged verdict as it stands.**
  It re-runs the check the log records and compares. A disagreement is a
  finding in its own right — kind `drift`, naming the check, the verdict the
  log records and the verdict the re-run reaches — and the gate refuses, and
  cites nothing.
- **The gate re-runs C1, C2 and C3 alike.** The reason this could not be
  measured before is the reason it can be measured now: a product-written log
  used to hold at most a C4 entry, and C4's only verdict is `not_checked`, so
  there was nothing to re-run. The door puts a **C1, C2 or C3 pass** into a
  log the gate will read.
- **The three dead items are live.** A rule-verified record is judged by the
  gate and is citable; a record verified by C2 or C3 is re-verified by that
  same check, and a moved quotation or a moved number is a `drift` finding;
  and a report **states** a rule-verified record as a finding, with its
  status beside it — measured end to end through the CLI, so the state is
  reachable in a report the product produced and not only in a test that
  builds the record by hand.
- **What is still only described:** the **web workbench's own read path**. The
  frontend still meets the state in its test double, and nothing has measured
  the workbench reading a rule-verified record.
- **What this does not close:** the forgery the writer window found. A writer
  outside the product that lands a located row and a forged passing log entry
  still produces a record the gate accepts with no finding, for a forged
  **C1** pass whose anchor resolves — the gate's re-verification is only as
  strong as the checks it re-runs. The new record adds the other half of that
  finding: a forged **C2 or C3** pass *is* caught, because re-running C2 or
  C3 compares the quotation or the number against the source and finds them
  wanting. That asymmetry was not stated in the writer window's account.

**The witness.** `tests/test_evidence_rule_verified_gate.py` — seven tests,
each a property the tree should hold, each **mutation-checked** (six
mutations, six reds, the source restored byte-for-byte after each), and each
red for its own property rather than for lint or an import error.


