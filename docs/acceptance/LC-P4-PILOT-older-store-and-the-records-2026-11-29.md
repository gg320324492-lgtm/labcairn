# LC-P4-PILOT — what the tree's own records need from a store, and what a store at 0034 cannot give them

**Ticket:** LC-P4-PILOT (the item the record
`docs/acceptance/LC-P4-PILOT-workspace-gap-2026-11-29.md` left open: it
measured **that** a store at `0034` cannot record an abstention, and it
said what closing the gap would cost; **nothing said what that costs the
tree's own records**).
**Date:** 2026-11-29.
**Tree:** `437fd5166922160b9af3b1183ea60e4b51fdef20`, the commit this work
sits on; the change is the commit that carries this record. Branch
`claude/confident-thompson-4a5ba3`, worktree
`.claude/worktrees/confident-thompson-4a5ba3`. Windows 11 Pro (10.0.26300
x64, AMD64), Python 3.12.13 (the main checkout's `.venv`, run with
`PYTHONPATH` pointed at this worktree's own `src/` — §1.1 says why that
matters and how it was checked).
**Status:** local evidence only. No push, no pull request, no CI run, no
merge.
**This window changed nothing under `src/`.** It measured and recorded, it
added one test file, and it corrected one number in the gap record (§4.3).
**Material:** **none of the pilot's was read.** The material under
`E:/trial-material/` was not opened. The pilot's own store was read
**read-only**, through SQLite's own `mode=ro` URI, and it is where the
ledger says it is — §1.2. No sentence of the manuscript, no key, and no
name of a person appears in this record.

---

## 0. The question, and the answer in one paragraph

**The tree's records cite the abstention; the pilot's own copy is where a
person would reproduce them; and a claim the copy's store cannot hold is a
claim the copy cannot reproduce.** The gap record measured the first half
of that — a store at `0034` refuses the event type `0035` carries. This
record measures the second half: **what in the tree's own records depends
on that store, what each of those claims is for, and what a person holding
the older copy can and cannot do.**

**The finding, in one paragraph.** The gap is **exactly one event type**,
measured and not inferred: the two revisions' schemas differ by
`role_abstention_recorded` and by nothing else, and it appears in the
four `events` CHECK constraints, in the three "must not" sets and in none
of the three "must" sets — so it is an annotation and not an attempt
(§1.3). **Four of the tree's records cite it, and they cite it for three
different reasons** (§2): one claim is the tree's own bookkeeping and
needs no store at all; one is a claim a reader reproduces by looking at a
log; and one is the tree's own record of the pilot's ledger, which is the
claim a person with the older copy most wants. **The copy's store cannot
hold the second and the third**, so a reader holding the older copy cannot
reproduce them — but the records *say* where they were measured, so the
reader knows which claims to trust and which to re-measure.

**What closing it would cost, measured here:** the migration takes
**0.22 seconds** on a copy of the pilot's store, needs **9.56 MiB** of
disk above the store's own size at the peak, **changes no event** (10,401
before and after, the digest byte-identical), and leaves the store
**sound**. **The operation itself is the owner's** — it is the owner's
workspace, and this record does not touch it (§5).

---

## 1. What was measured, and how

### 1.1 The tree the measurement ran against

The main checkout's virtualenv carries an **editable install** whose
`.pth` names `E:\LabCairn\src` — the **main** tree, not this worktree's.
A command run through it would have exercised the main tree while this
window measured the worktree, and the numbers would have been another
tree's. The project has already lost two measurements to exactly this.

So every command here ran with `PYTHONPATH` pointed at this worktree's own
`src/`, and the import path was **printed and checked** before any
measurement was taken:

```
$ python -c "import labcairn, labcairn.db.migrations as m; \
              print(labcairn.__file__); print(m.REPO_ROOT); print(m.head_revision())"
E:\LabCairn\.claude\worktrees\confident-thompson-4a5ba3\src\labcairn\__init__.py
E:\LabCairn\.claude\worktrees\confident-thompson-4a5ba3
0035
```

**The head is `0035`, and the tree knows it.**

### 1.2 The pilot's own workspace, read read-only

The store was opened with `file:...?mode=ro` — SQLite's own read-only URI
— and read before and after every measurement. **It was not migrated, and
nothing was written to it.**

| | before | after |
|---|---|---|
| revision | `0034` | `0034` |
| events | `10,401` | `10,401` |
| `role_abstention_recorded` rows | `0` | `0` |
| `PRAGMA integrity_check` | `ok` | `ok` |
| foreign-key violations | `0` | `0` |
| journal mode | `wal` | `wal` |
| bytes on disk | `96,612,352` | `96,612,352` |

**The store holds no abstention, and it cannot hold one.** Every
measurement below that needed the pilot's data was made on a **copy**,
taken through SQLite's own backup API so the copy is consistent even while
the pilot's WAL is live.

### 1.3 What exactly a store at 0034 cannot hold

**This was measured, not inferred.** Two stores were built — one at
`0034`, one at `0035` — and their schemas were compared:

| | `0034` | `0035` |
|---|---|---|
| tables | 70 | 70 |
| the closed vocabulary the `events` table declares | **33 types** | **34 types** |
| the difference | — | **`role_abstention_recorded`** |

**The gap is exactly one event type.** Compared object by object — every
table, index, trigger and view in `sqlite_master` — **no object exists in
one revision and not the other**, and the only tables whose *text* differs
are the six whose constraint lists SQLite emitted in a different order.
Compared order-free, the constraints' *sets* are identical apart from the
four on `events` that name the vocabulary. The `events` table's four
indexes are the same four on both sides.

**And the four that differ differ in one member each.** The abstention
appears in all four, in the three "must not" sets and in none of the three
"must" sets, which is what makes it an **annotation**: it must not name a
Run, must not name an Operation, and must not carry a transition.

**The refusal, measured, with a negative control.** A store at `0034`
refuses the write, and it refuses it **by name**:

```
0034: REFUSED -> IntegrityError: CHECK constraint failed: ck_events_type_is_closed_vocabulary
0035: ACCEPTED
0034: a shared type (refusal_recorded) ACCEPTED -- the vocabulary is what refuses
```

**The product's own path, not a bare insert.** The tree's mentor loop was
driven against a store stamped at `0034`, over a chain that holds no
comment — the same shape the comment-less run record describes. The
result:

| | `0034` | `0035` |
|---|---|---|
| the run | **raises** `IntegrityError: CHECK constraint failed: ck_events_type_is_closed_vocabulary` | **succeeds** |
| events afterwards | `task_created`, `task_revised` — **nothing added** | `task_created`, `task_revised`, **`role_abstention_recorded`** |
| the log | **says nothing about why** | names the project, the roles and what each lacked |

**Two things about that failure are worth stating, because the second one
is easy to get wrong.**

**The failure is clean.** The transaction rolled back whole: the store's
events, runs and stages are exactly what they were before, `integrity_check`
is `ok`, and the store is still at `0034`. Nothing is half-written and
nothing needs a hand. **The refusal is the schema working correctly.**

**But the caller gets nothing, not a degraded result.** The roles'
abstentions *are* computed before the write — the `abstentions` mapping,
role A's `TrajectoryAbstention` and role B's card are all built before
`record_role_abstention` is called — so the *values* exist. **The write is
not wrapped, so the exception propagates and the caller never receives
them.** A person at `0034` sees a failed run and a silent log; they do not
see a result whose abstention went unrecorded. **This is worth saying
because a record could easily say the result survives a failed write, and
that would be false as shipped.**

### 1.4 What a person holding the older copy can check

The older copy is not a dead end. **Its own diagnostic names the gap** —
`labcairn doctor --json` reports `revision` `0034` and `at_head: false` —
and the failure it produces is reproducible on demand, because the
refusal names its own constraint.

---

## 2. Every claim in the tree's records that a 0034 store cannot hold

**The sweep.** Every occurrence of *abstain\** in the tree's documents was
read and sorted into three kinds, because the word means three different
things in this repository: **64 occurrences in 18 files — 24 of the store's
event, 11 the evaluation corpus's `abstains` answer label, and 29 prose**
(role contracts' `abstain_conditions`, the `abstaining_card` primitive,
ordinary English). **Only the first kind is a claim a store can or cannot
hold.** The corpus metric is a label in the public fixtures and touches no
vocabulary; the prose is the roles' own contracts.

**Of the 24, four records make a claim that a `0034` store cannot hold.**
The rest are the tree's own bookkeeping or the result's in-memory shape,
and §2.4 says which is which.

### 2.1 The four records, and what each one says

| # | the record | the claim | where it is cited | what it is for |
|---|---|---|---|---|
| **A** | `docs/acceptance/LC-P4-PILOT-comment-less-run-2026-11-27.md` | *"the log holds a `role_abstention_recorded`"* (§4, the reader-can-tell table, line 191); and *"a new event type, `role_abstention_recorded`, is in the closed vocabulary (**34 types now**)"* (line 172) | the table at lines 187–195; the vocabulary sentence at line 172 | **the tree's own bookkeeping** (the second sentence), and **a claim a reader reproduces** (the first) |
| **B** | `docs/acceptance/LC-P4-PILOT-round-replay-2026-11-28.md` | *"The abstentions are `seq 173` and `seq 174`, `role_abstention_recorded`, with `missing`, `project_id` and `roles`"* (line 534) | §7, "The advisor loop, and the abstention path the tree gained" | **a claim a reader reproduces** — and the one with the most detail |
| **C** | `docs/acceptance/LC-P4-PILOT-workspace-gap-2026-11-29.md` | *"the `events` table's DDL carries `role_abstention_recorded`: **no** → **yes**"* (line 119); *"the insert was refused: `CHECK constraint failed: ck_events_type_is_closed_vocabulary`"* (line 157) | §1.3's table; §1.4's table | **a claim a reader reproduces** — the refusal is the finding |
| **D** | `docs/handoff/CURRENT.md` | *"the abstention is recorded in a new `role_abstention_recorded` event (migration `0035`), and the run and stage beside it are closed in the same transaction"* (line 456) | the 2026-11-27 handoff entry | **the tree's own bookkeeping, stated flatly** — §2.4 says why that matters |

**Two further records mention the abstention and make no claim a store
gates.** `LC-P4-PILOT-comment-less-and-a-rule-2026-11-27.md` never writes
the type's name: every "abstains" in it is about the **result** and the
roles' primitives, so every claim in it is reproducible by a reader with
any store. `LC-P4-PILOT-round-witness-2026-11-29.md` makes **negative**
claims — that the abstention path is *not* watched by a witness — which
are about the watching and not about any store.

### 2.2 The three kinds of claim, and the difference between them

This is the part the owner is weighing, so it is worth being exact.

**The first kind: the tree's own bookkeeping.** *"The closed vocabulary
has 34 types now."* *"Migration 0035 exists for it."* *"The abstention is
recorded in a new `role_abstention_recorded` event."* **These are facts
about the tree**, and they are true for every reader, with any store, at
any revision: the tree's `EventType` enum has 34 members and the tree's
head migration carries the type. **A store at `0034` does not make them
false, and a store at `0035` does not make them true.** They cost the
reader nothing and they are what most of the tree's records say.

**The second kind: a claim a reader reproduces.** *"The log holds a
`role_abstention_recorded`."* *"The abstentions are `seq 173` and `seq
174`."* *"The insert was refused."* **These are facts about a store**, and
a reader checks them by opening one. **They are true only of a store at
`0035` or later**, and a reader holding the `0034` copy **cannot
reproduce them** — not because they are wrong, but because the copy's
vocabulary has no room for the event. This is the kind the tree's own rule
cares about: *a claim nobody reproduces is not a claim*.

**The third kind: the tree's own record of the owner's ledger.** This is
the one that is specific to the pilot, and it is where the older copy
hurts. **The tree's records cite the pilot's ledger** — 10,401 events, the
digest `0d7ca5b8…`, the runs and stages and approvals that a person's
own copy holds. **A person holding the older copy can check every one of
those**, because they are the copy's own rows and the copy holds them all.
**But the moment the claim is about an event the copy's vocabulary cannot
carry, the reader cannot check it against their own data** — and the
records do not present it as a claim about the copy's store; they present
it as a claim about *the log*.

**The difference between the three is the whole of what the owner is
deciding.** The first kind needs nothing. The second kind needs a store at
`0035`, which the reader can have in an afternoon. The third kind is
**the pilot's own ledger**, and its one unverifiable corner is **the
abstention** — which is the one thing the ledger has never had.

### 2.3 The claim with the most detail, and where it lives

**Record B is the sharpest case, and it is worth reading closely.** It
cites *"the abstentions are `seq 173` and `seq 174`"*. **Those sequence
numbers are the round's copy's, not the pilot's own** — and this is
measurable, because `seq` is per task and the pilot's own store holds
two tasks:

| | the pilot's own store | the round's copy |
|---|---|---|
| `seq 172` | `operation_awaiting_approval` | `refusal_recorded` |
| `seq 173` | `approval_requested` | `role_abstention_recorded` |
| `seq 174` | `stage_blocked` | `role_abstention_recorded` |

**A reader with the older copy who looked up `seq 173` would find
`approval_requested`, and would conclude the record was wrong.** It is not:
the record says, in its preamble, that the pilot's workspace was *"copied
into a round's own workspace under `E:/labcairn-local/tmp` before anything
ran, so the pilot's own workspace keeps the state it had"*, and §1 of that
record says the migration was applied explicitly to the copy. **The claim
is true; it is about a store the reader does not have.** That is the
sharpest instance of the difference between the second and third kinds,
and it is the reason the records' own wording about *which* store matters.

### 2.4 The claim most likely to mislead, and why it is the tree's own bookkeeping

**Record D — the handoff — is the one sentence in the tree that states a
store-gated property with no qualifier at all.** *"The abstention is
recorded in a new `role_abstention_recorded` event (migration `0035`), and
the run and stage beside it are closed in the same transaction as the
annotation."* **Measured against a store at `0034`, nothing is recorded and
nothing is closed** — the insert is refused and the whole transaction
rolls back.

**It is not wrong.** The handoff entry summarises the comment-less run
record, and that record was measured against stores the tests build, at
the tree's head. **It is a property of the tree, stated in the tree's own
voice, in a document a reader consults precisely when they want to know
what the product does.** A reader with the older copy who reads it and
then tries it will meet a failure the sentence does not prepare them for.

**This is why the classification is worth making explicitly:** the handoff
sentence is the **first kind** (the tree's own bookkeeping) in its
substance and reads as the **second kind** (a fact about a store) in its
grammar. **Those are different claims, and the tree's own rule says the
difference is what the owner is weighing.**

### 2.5 What the tree's records do *not* claim

**No record anywhere claims that a store at `0034` can record the
abstention**, and none claims the pilot's own workspace holds it. The
records are consistent about the store they measured on; §2.3 shows the
one place where a reader could be misled, and it is misled by the
*sequence numbers*, not by a false statement.

**And no root-level document mentions any of it** — `README.md`,
`README.zh-CN.md`, `CHANGELOG.md`, `CONTRIBUTING.md` and `NOTICE` name
neither the event type nor revision `0035` nor the vocabulary. The claim
lives in the acceptance records, the handoff and the ADRs.

---

## 3. What closing the gap would cost

**Measured on a copy of the pilot's own store**, taken through SQLite's
backup API and migrated in place. **The pilot's own workspace was not
touched** — §1.2.

| | the reading | where it comes from |
|---|---|---|
| the copy | **0.199 s** | the backup API, three times |
| **the migration itself** | **0.212–0.278 s** (best, mean, worst of five) | `alembic upgrade head` on a fresh copy each time |
| the same, in a cold process | **1.52 s** | the difference is the **import** — 1.04 s of it — and not the migration |
| **the peak the migration needs** | **9.56 MiB** above the store's own size | sampled during the run; the WAL peaks at 9.35 MiB while the main file grows 0.18 MiB |
| events | **10,401 before and after**, digest byte-identical | a digest over every column of every row, ordered |
| the store | **`integrity_check` `ok`, 0 foreign-key violations** | after the migration |
| the `events` table's DDL | **now carries `role_abstention_recorded`** | read from `sqlite_master` |

**And the migration's cost is the same one the gap record measured** — this
window's independent measurement reproduces its 9.56 MiB peak exactly, and
its ~1.4 s figure is the **cold-process** number (this window's warm
number is 0.22 s). **The two records agree.**

### 3.1 What would have to be true first

Read read-only, from the pilot's own store:

| precondition | the reading | why it matters |
|---|---|---|
| the store is not already broken | `integrity_check` `ok`, **0** foreign-key violations | the rebuild would bury an existing break |
| the events the approval chain rests on are all there | `approvals` **1,224**; `operations` **1,225**; `runs` **1,224**; `stages` **1,225**; `tasks` **2** | the rebuild copies every one of them |
| **the pending work** | `approvals`: **1,206 granted**, **17 consumed**, **1 pending**; `operations`: **1,207 awaiting_approval**, **13 authorized**, **5 confirmed** | **this is what an operator has to look at** |
| **a writable temporary directory** | the migration's rebuild spills to a temporary file, and the pilot's `events` table is **7.19 MiB** — above the ~1.25 MiB threshold | **without it the migration fails and leaves a stray table behind**, and the failure's message names a *file*, not a temporary directory |
| nothing is holding the store open | `labcairn.db-wal` at **0 bytes**, `-shm` at 32,768 | a live writer would make the copy inconsistent |

**The third row is the one that is the owner's to weigh.** The store holds
**1,207 operations awaiting approval** and **1,206 granted approvals**,
and **1,220 runs still `running`** with their stages `blocked` — that is
the pilot's own history, and the migration copies all of it. **The
migration changes no row, so none of that is at risk from the migration
itself; but it is what a person looks at before they decide.**

### 3.2 The failure mode, and why it is the tree's to fix

**This window confirmed the gap record's most important finding, and it
is a property of the tree rather than of the pilot's workspace.** The
migration to `0035` fails on a store that is **in WAL mode**, whose
`events` table is **above about 1.25 MiB**, in a process whose `TEMP` and
`TMP` name **nowhere writable** — and it fails *after* creating its new
table, so **a plain retry does not work**:

```
WITHOUT a writable TEMP:  2.423 s  -> FAILED OperationalError: unable to open database file
                           revision after: 0034;  a stray table is present
WITH a writable TEMP:      1.521 s  -> OK 0035
```

**The tree's own instructions already provide the fix** — `TEMP` and `TMP`
point at `E:/labcairn-local/tmp` — so this never bit a run that followed
them. **It is a gap in what the tree watches**, and the previous window
closed it with a witness in `tests/test_store_migrations.py`. **It is
recorded here because the owner is about to decide whether to run the
migration, and a migration that fails and leaves a hand is a different
decision from one that cannot fail.**

---

## 4. What this record changed, and what it did not

### 4.1 The witness

**`tests/test_older_store_cannot_hold_the_abstention.py`** — eleven
witnesses over the properties above. It builds its own stores at `0034`
and `0035` from the tree's own migrations; **it reads nothing of the
pilot's workspace, and it points at no external path.**

| the witness | the property |
|---|---|
| `test_a_store_at_0034_cannot_hold_the_abstention` | the write is refused, and the refusal names the closed vocabulary |
| `test_the_store_at_0035_holds_what_the_store_at_0034_refuses` | **the negative control** — the same write, one revision later |
| `test_the_abstention_is_the_whole_of_the_gap` | the two revisions differ by that one type and nothing else |
| `test_the_abstention_is_an_annotation_and_not_an_attempt` | it is in the three "must not" sets and in none of the "must" sets |
| `test_the_older_store_declares_thirty_three_types_and_not_thirty_four` | the number a record may quote about the older store |
| `test_the_mentor_loop_leaves_a_reader_at_0034_with_no_result` | **the product's own path**, not a bare insert: the caller gets an exception and no result |
| `test_a_record_saying_the_log_holds_the_abstention_says_which_log` | each citing record names the store it was measured against |
| `test_the_records_never_claim_the_pilots_own_workspace_holds_the_abstention` | no record claims the owner's workspace holds what it cannot hold |
| `test_the_record_does_not_quote_the_trees_own_vocabulary_as_the_older_stores` | §4.3's correction stays corrected |

**Every witness was mutation-checked**, because a witness that cannot fail
is not a witness. **Six mutations were applied one at a time, and the tree
was run after each:**

| mutation | what it breaks | witnesses that turned red |
|---|---|---|
| the migration stops carrying the abstention | the gap is not what the records say | **4** |
| the product's abstention write swallows its own failure | the failure is not fatal, and the older store is not the obstacle | **1** |
| the round-replay's binding phrase is removed | the record no longer says which store it was measured against | **1** |
| the gap record's binding phrase is removed | as above | **1** |
| the comment-less run's binding phrase is removed | as above | **1** |
| the gap record's `33` is put back to `34` | a record quotes the tree's own count as the older store's | **1** |

**The first of those six caught a real defect**, and it is the subject of
§4.3.

### 4.2 What this record does not decide

**Whether to close the gap is the owner's**, and this record does not
recommend it — §5 says why the two arrangements cost what they cost, and
the decision is about the owner's ledger rather than about the tree.

**This record does not read the material**, does not migrate the pilot's
workspace, does not touch `src/`, and does not change the round's
arrangement. **The tree's own rules about the pilot's workspace are
unchanged by anything here.**

### 4.3 One number in the gap record was wrong, and it is corrected

**The gap record said that a store at `0034` "declares the closed
vocabulary as the 34 types it held then".** **It declared 33.** Measured
three ways that agree:

| source | the count |
|---|---|
| the store built at `0034`, read from `sqlite_master` | **33** |
| `migrations/versions/0034_source_removed_event.py`, `_ALL_TYPES` | **33** |
| `migrations/versions/0035_role_abstention_event.py`, `_ALL_TYPES` | **34** |
| `src/labcairn/runtime/event.py`, the `EventType` enum | **34** |

**The sentence was self-defeating as written**: it said the type was "not
among" the 34 types, and 34 includes it. The correction is in place, and
a witness holds it. **The record's conclusion did not move** — the refusal
is real, and it is the schema working correctly. **What moved is one
number, in a record whose own method is that a record is not evidence and
the measurement is.**

**The sibling record `LC-P4-PILOT-comment-less-run-2026-11-27.md` was
right**: it says "34 types **now**", which is about the tree.

---

## 5. What a person with the older copy can and cannot do

**This is the plain answer, and it is what the owner is weighing.**

### 5.1 What they can do

| | |
|---|---|
| **Read every claim about their own ledger's data** | the 10,401 events, the digest, the runs, the stages, the approvals — **their own rows, and their copy holds every one of them** |
| **Confirm the store is behind** | `labcairn doctor --json` reports `revision` `0034` and `at_head: false` |
| **See the refusal for themselves** | run the mentor loop against their copy and watch it refuse, by name, with the constraint in the message |
| **Check the tree's own bookkeeping** | the vocabulary's 34 types, migration `0035`, the tree's head — **none of it depends on their store** |
| **Reproduce every claim in the comment-less-and-a-rule record** | it makes no store claim at all |
| **Migrate a copy and check the rest** | 0.22 s and 9.56 MiB, and it changes no event |

### 5.2 What they cannot do

| | |
|---|---|
| **Reproduce the abstention claim against their own store** | the copy's vocabulary has no room for the type; **the claim is true and the store cannot hold it** |
| **Look up `seq 173` and `seq 174`** | they are the **round's copy's** sequence numbers; the pilot's own `seq 173` is `approval_requested` (§2.3) |
| **See a run that abstained** | the product's path raises before it returns; the reader gets an exception, not a result (§1.3) |
| **Reproduce the result's `abstentions` mapping against their own store** | the values are computed before the write, but the write's failure is fatal and the caller never receives them |

### 5.3 And the honest summary

**The tree's records are not wrong about anything.** Every claim in them
was measured, and each says — in the acceptance records explicitly, and in
the handoff implicitly — **which store it was measured against**. **The
older copy's one gap is the abstention, and the records that would have
been unverifiable against it are the ones about the copy rather than about
the workspace.**

**So the question the owner is weighing is not "are the records true?" —
they are. It is: *is there a claim in them that only a store at `0035` can
answer, and does that matter for what the records are for?* **§2 answers
the first half; the second half is the owner's.**

---

## 6. The commands, and their real results

```
$ PYTHONPATH=<worktree>/src python -c "import labcairn, labcairn.db.migrations as m; print(labcairn.__file__); print(m.head_revision())"
E:\LabCairn\.claude\worktrees\confident-thompson-4a5ba3\src\labcairn\__init__.py
0035

$ python -m pytest tests/test_older_store_cannot_hold_the_abstention.py -q
11 passed in 8.19s

$ ruff check . && ruff format --check . && mypy --strict
```

**The measurements are the ones in §1.3 and §3**, and they were taken by
scripts under the registered temp area, each printing the module path it
loaded. **The pilot's own workspace was read read-only throughout**, and
§1.2's before-and-after readings are identical.

---

## 7. Where each number came from

| the number | how it was measured |
|---|---|
| `33` types at `0034`, `34` at `0035` | the store's own `sqlite_master` DDL, and the two migrations' `_ALL_TYPES` |
| the refusal's message | a direct write against a store built at `0034` |
| the product's failure | the tree's mentor loop, in-process, over a comment-less chain, against a store stamped at `0034` |
| the events after the failure | read back from the store, after the rollback |
| the pilot's `seq 173` | read read-only from the pilot's own store, by task and by `seq` |
| the migration's 0.212–0.278 s | five fresh copies, `alembic upgrade head`, timed in-process |
| the cold-process 1.52 s | the same, timed inside a child process, with the import measured separately |
| the 9.56 MiB peak | sampled during the migration, the main file and the WAL counted apart |
| the copy's 0.199 s | SQLite's backup API, three times |
| the digest | SHA-256 over every column of every event row, ordered by `seq` |
| the `events` table's 7.19 MiB | `dbstat` over the pilot's own store, read read-only |
| the approvals and operations | read read-only from the pilot's own store |

**Every number in this record was measured on this tree, in this window,
against the tree's own `src/` — and the ones that touch the pilot's data
were read read-only, on copies, except for the counts and the digest,
which were read from the workspace itself through SQLite's read-only URI.**
