# LC-P4-PILOT — the gap between the pilot's workspace and the tree it is a copy of

**Ticket:** LC-P4-PILOT (what closing the gap between the pilot's own
workspace and the tree would cost, and whether the round's arrangement is
the right one).
**Date:** 2026-11-29.
**Tree:** `891e2a842a7166bb6232164838e0978db13384cb`, the commit this work
sits on; the change is the commit that carries this record. Worktree
`.claude/worktrees/magical-mendel-5fe11c`, branch
`claude/magical-mendel-5fe11c`. Windows 11 Pro (10.0.26300 x64, AMD64),
Python 3.12.13 (the main checkout's `.venv`, run with `PYTHONPATH` pointed
at this worktree's own `src/` — see §1.1 for why that matters and how it was
checked).
**Status:** local evidence only. No push, no pull request, no CI run, no
merge.
**The pilot's own workspace was not touched.** It was read read-only, before
and after, and the two readings agree — §1.2.
**This window changed nothing under `src/`.** It measured and recorded, and
it added a section to `tests/test_store_migrations.py` and this record.
**Material:** **none of the pilot's was read.** The material under
`E:/trial-material/` was not opened. The pilot workspace's **own copy** of
the material was read **as bytes** — a digest and a length — and the
product read the copy on the copy's behalf. No sentence of the manuscript,
no key, and no name of a person appears in this record.

---

## 0. The question, and the answer in one paragraph

The pilot's own workspace is at revision `0034`. The tree is at `0035`. The
gap is one revision, and it is not a small one: **revision 0035 exists
because the tree gained the mentor loop's abstention, and the closed
vocabulary of the `events` table has to carry that new type.** A store built
at `0034` keeps the vocabulary it was built with, because alembic does not
run earlier revisions again. So the gap is not "one migration behind" — it
is **the mentor loop's ability to record an abstention at all**, and that
ability is what the pilot's workspace does not have.

**What closing it would cost, measured:** the migration takes **1.4 seconds**
on a copy of the pilot's store, it needs **9.56 MiB** of disk above the
store's own size at the peak, it **changes no event** (10,401 before and
after, and the digest of the event log is byte-identical), and it leaves the
store **sound** (`integrity_check` `ok`, no foreign-key violations). **It
also fails, in a way that is silent about its cause and leaves the store
needing a hand** — §3. That failure is the most important thing this record
found, and it is a property of the **tree**, not of the pilot's workspace.

**What the owner may do:** nothing is required. The workspace is the
owner's, the migration is the tree's own, and the tree has run every round
against a copy for two months without the gap biting. §5 says what each
arrangement costs and risks, and §6 says what the gap means for every
future round.

---

## 1. What was measured, and how

### 1.1 The tree the measurement ran against

The main checkout's virtualenv carries an **editable install** whose `.pth`
names `E:\LabCairn\src` — the **main** tree, not this worktree's. A command
run through it would have exercised the main tree while this window
measured the worktree, and the numbers would have been another tree's. The
project has already lost two measurements to exactly this.

So every command here ran with `PYTHONPATH` pointed at this worktree's own
`src/`, and the import path was **printed and checked** before any
measurement was taken:

```
$ python -c "import labcairn, labcairn.db.migrations as m; \
              print(labcairn.__file__); print(m.REPO_ROOT); print(m.head_revision())"
E:\LabCairn\.claude\worktrees\magical-mendel-5fe11c\src\labcairn\__init__.py
E:\LabCairn\.claude\worktrees\magical-mendel-5fe11c
0035
```

**The head is `0035`, and the tree knows it.**

### 1.2 The pilot's own workspace, read read-only

The store was opened with `file:...?mode=ro` — SQLite's own read-only URI —
before and after every measurement, and the two readings are identical.

| | before | after |
|---|---|---|
| revision | `0034` | `0034` |
| events | `10,401` | `10,401` |
| digest of the event log | `0d7ca5b8a2ff240ae2aed404bf0b9aa4214d4e1fa15ee2c952780270879c309c` | the same |
| `PRAGMA integrity_check` | `ok` | `ok` |
| foreign-key violations | `0` | `0` |
| journal mode | `wal` | `wal` |
| bytes on disk | `96,612,352` | `96,612,352` |

The digest is over the rows themselves — every column of every event,
ordered by the key the store orders them by — so **a migration that rewrote
a row would move it.** It did not.

**The material is where the ledger says it is.** The source row for
`src-0ac499ea4d3a7d82` carries `content_sha256`
`04cc31be9f9876fef975e8d4e6b427bb4a063920288fe5c0b72e8e3244a6172d` and
`size_bytes` `8805237`; the bytes on disk under
`E:/labcairn-local/pilot-ws/materials/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002.docx`
hash to the same digest and are the same length. **The material matches its
own row.**

### 1.3 The copy, and what the migration does to it

The copy is the arrangement the round already uses: the configuration, the
store through **SQLite's own backup API** (so the copy is consistent even
while the pilot's WAL is live), and the one material the claim sits in, as a
byte copy.

| | the copy before | the copy after |
|---|---|---|
| revision | `0034` | `0035` |
| events | `10,401` | `10,401` |
| digest of the event log | `0d7ca5b8…` | `0d7ca5b8…` — **unchanged** |
| the `events` table's DDL carries `role_abstention_recorded` | **no** | **yes** |
| indexes on `events` | `ix_events_run_id`, `ix_events_task_id_type`, `sqlite_autoindex_events_1`, `sqlite_autoindex_events_2` | the same four |
| `integrity_check` | `ok` | `ok` |
| foreign-key violations | `0` | `0` |
| bytes on disk | `96,612,352` | `96,800,768` |

**The migration changes no event and adds no index.** It rebuilds the table
with the vocabulary the models now carry, and that is all it does. The
round's record said this ("a migration that adds an event type adds a
vocabulary, not a row") and the measurement agrees.

**The migration's cost, timed three times on three fresh copies:**

| | best | mean | worst |
|---|---|---|---|
| the copy (backup API + the material) | 0.291 s | 0.302 s | 0.315 s |
| the migration | 1.462 s | 1.532 s | 1.623 s |
| **a round's whole overhead** | **1.753 s** | **1.834 s** | **1.938 s** |

**The disk a copy costs:** `105,420,449` bytes — 100.5 MiB, of which the
store is 92.1 MiB and the material 8.4 MiB.

**The peak the migration needs:** the store is 92.14 MiB before and 92.32
MiB after, and the **peak observed during the migration was 101.70 MiB** —
**9.56 MiB above the start**, sampled 94 times during the run. That is the
moment the old table and the new one are both there.

### 1.4 What the gap does to the product — the part that matters

The mentor loop's abstention is the reason revision 0035 exists. The round
ran `roles run --role trajectory --project proj-pilot-002 --issue-key
pilot-paper-002:p[7]` with the material declared, and the tree recorded an
abstention. **This is what the pilot's own workspace cannot do.**

On a copy at `0034`:

| | exit | events before | events after | what happened |
|---|---|---|---|---|
| **the copy at `0034`** | **1** | 10,401 | **10,401** | the insert was refused: `CHECK constraint failed: ck_events_type_is_closed_vocabulary`. **Nothing was written.** |
| the same copy after the migration | 0 | 10,401 | **10,402** | the abstention was recorded: `role_id` `trajectory`, `role_version` 1, `what_is_missing` "the chain holds no comment for this document" |

The store's own DDL says why: the `events` table at `0034` declares the
closed vocabulary as the 33 types it held then, and
`role_abstention_recorded` is not among them. **The refusal is the schema
working correctly** — the store refuses to record an event type it does not
know.

**So the gap is not a version number.** At `0034` the mentor loop
**cannot record that it abstained**; it exits 1 and leaves the log silent.
A reader of the pilot's own ledger today would see a run that ended with
nothing said about why.

### 1.5 The doctor already tells the operator

`labcairn doctor --json` on a copy of the pilot's workspace, before the
migration:

```json
{"database": {"path": "…\\labcairn.db", "present": true, "revision": "0034", "at_head": false}}
```

and after it, `revision` `0035` and `at_head` `true`. **The product's own
diagnostic already names the gap** — `at_head: false` — and says which
revision the store is at. The owner does not need this record to notice
that the pilot's workspace is behind; `doctor` says so.

---

## 2. What closing it would cost

**The migration, on the pilot's own store, would:**

1. take about **1.4 seconds**;
2. need **9.56 MiB** of disk above the store's own size at the peak, on a
   machine with 937 GiB free;
3. **change no event** — 10,401 before and after, digest byte-identical;
4. **change no index** — the same four indexes before and after;
5. leave the store **sound** — `integrity_check` `ok`, no foreign-key
   violations;
6. rewrite the `events` table's DDL so that it carries
   `role_abstention_recorded`.

**What would have to be true first.** Measured, read read-only:

| precondition | the reading | why it matters |
|---|---|---|
| the material is where the ledger says | digest and length **match** the source row | a migration is not the moment to discover the material moved |
| the store is not already broken | `integrity_check` `ok`, **0** foreign-key violations | the rebuild would bury an existing break |
| the events the approval chain rests on are all there | `approvals` 1,224; `operations` 1,225; `runs` 1,224; `stages` 1,225; `tasks` 2 | the rebuild copies every one of them |
| **the pending work** | `approvals`: **1,206 granted**, **17 consumed**, **1 pending**; `operations`: **1,207 awaiting_approval**, **13 authorized**, **5 confirmed** | **this is what an operator has to look at** — see below |
| nothing is holding the store open | `labcairn.db-wal` present at **0 bytes**, `-shm` at 32,768 | a live writer would make the copy inconsistent |

**The one pending approval and the 1,207 operations awaiting a decision are
the owner's own business.** The migration does not touch them — it copies
the rows and the vocabulary does not change what an approval means — but
**the decision to run a rebuild over a ledger with open work in it is the
owner's**, and the tree's rule says a claim that is not watched is not held:
the fact that the migration preserves them is measured here, but nothing in
the tree watches a *specific* store's open work across a rebuild.

**And before all of that: a backup.** The workspace already carries four
older backups from earlier rounds, so the convention exists; a fifth, named
for the date, is what the tree's own practice would call for.

**Who may do it.** **The owner.** The pilot's workspace is the owner's, this
window did not touch it, and §3 says why running the migration on it without
preparation is the one thing that would be a mistake.

---

## 3. The failure mode — the most important thing this record found

**The migration can fail on the pilot's store, and it fails in a way that
does not say why and leaves the store needing a hand.** This is a property
of the **tree's migration**, not of the pilot's workspace, and it is worth
knowing before anything is run on the real store.

### 3.1 What happens

The migration was run on a copy in a process whose environment carried
**neither `TEMP` nor `TMP`**, and it failed:

```
sqlite3.OperationalError: (sqlite3.OperationalError) unable to open database file
[SQL:
DROP TABLE events]
```

**And it left the store in a state a plain retry cannot recover from:**

| | revision | events | `events_new` | integrity |
|---|---|---|---|---|
| before the attempt | `0034` | 10,401 | absent | `ok` |
| **after the failed attempt** | `0034` | 10,401 | **present, 0 rows** | `ok` |
| **after a plain retry** | `0034` | 10,401 | present, 0 rows | `ok` |
| after `DROP TABLE events_new`, then the migration | `0035` | 10,401 | absent | `ok` |

**The retry's own complaint is `table events_new already exists`.** The
revision's first statement creates that table, so a store that still holds
one refuses the retry outright. **The store is not corrupted** — its
integrity is `ok` and its events are intact — but **"run it again" is not
the fix, and an operator who tries it will meet a second failure that looks
like a different fault.**

### 3.2 Why — and it is not what it looks like

The obvious explanation is the store's size: revision 0035 copies every row
of `events` into a new table and drops the old one, so a large transaction
spills to a temporary file, and SQLite puts temporary files where
`GetTempPath` says — which on Windows is decided by `TEMP` and `TMP`.

**That explanation is wrong, and this record says so because it was
measured.** The size hypothesis was tested directly, and the store's size is
**not** the deciding factor:

| the store | size | `events` table | in WAL mode | no writable temp | result |
|---|---|---|---|---|---|
| synthetic | 0.84 MiB | 0.84 MiB | yes | yes | **succeeds** |
| synthetic | 1.25 MiB | 1.25 MiB | yes | yes | **succeeds** |
| synthetic | 1.66 MiB | 1.66 MiB | yes | yes | **fails** |
| synthetic | 47.6 MiB | 47.6 MiB | **no** | yes | **succeeds** |
| synthetic | 94.4 MiB | 94.4 MiB | **no** | yes | **succeeds** |
| **the pilot's copy** | **92.1 MiB** | **7.19 MiB** | **yes** | **yes** | **fails** |

**A 94 MiB store in delete mode succeeds; a 1.66 MiB store in WAL mode
fails.** The size is not the variable — **the journal mode is**, together
with the size of the table the rebuild copies.

**And the cause is proved, not inferred.** `PRAGMA temp_store` says where
SQLite puts its transient structures. The same rebuild, the same store, the
same environment:

| `temp_store` | result |
|---|---|
| `DEFAULT` | **`unable to open database file`** |
| `FILE` | **`unable to open database file`** |
| **`MEMORY`** | **succeeds** |
| `DEFAULT`, with a writable `TEMP` | **succeeds** |

**The temporary file was the cause, and not a passenger.** A WAL-mode
rebuild of a table of this size spills a transient structure to a file, and
a process with no writable temporary directory has nowhere to put it.

**The conjunction, stated exactly.** The migration to `0035` fails on a
store that is **in WAL mode**, **whose `events` table is above about 1.25
MiB**, **in a process whose `TEMP` and `TMP` name nowhere writable**. The
threshold was narrowed by bisection: 1.25 MiB succeeds, 1.66 MiB fails. The
pilot's `events` table is **7.19 MiB** — well above it.

### 3.3 What this means, and what it is not

**It is not a defect in the pilot's workspace.** The store is sound, and the
migration succeeds on it whenever the process has a writable temporary
directory — which the tree's own instructions already provide
(`TEMP` and `TMP` point at `E:/labcairn-local/tmp`).

**It is a gap in what the tree watches.** The tree's own migration
witnesses (`tests/test_store_migrations.py`) use **small** stores, so they
never met this: a store at `0034` with no events, or with a handful, never
spills, and the failure cannot happen. **Nothing in the tree would notice
that the migration cannot run on a large WAL-mode store without a writable
temporary directory** — and the failure's own message (`unable to open
database file`) names a *file*, not a *temporary directory*, which is a
poor guide for whoever meets it.

**And revision 0035 is not the only revision with this shape.** It is the
one the pilot's gap reaches; the tree's earlier rebuilds — 0032, 0033,
0034 — have the same structure, so the same store and the same environment
would fail them the same way.

---

## 4. The round's arrangement, measured

**The round's arrangement is a copy of the pilot's workspace, migrated on
every run.** It has been the arrangement for two months. Its cost, measured
above: **1.83 seconds** and **100.5 MiB** of disk per round, and the pilot's
own workspace **never moves**.

**What it buys:** the pilot's store stays at `0034`, at 10,401 events, with
its digest unchanged — measured before and after every run in this record.
**The owner's ledger is never touched by a round.** That is the arrangement's
whole virtue, and it is the right default for a workspace that is the
owner's.

**What it costs:** every round pays the copy and the migration, and **every
round's copy is a store that has to be migrated before it can be used**. That
is 1.4 seconds — cheap. The real cost is the second thing:

**The round's copy is the only place the tree's newest behaviour is
exercised against the pilot's own material.** The pilot's own workspace
cannot record an abstention, so a round against it would exit 1. **Every
future round therefore has to migrate a copy before it can ask the mentor
loop anything at all** — and every future round has to remember to do it, on
a store whose size is exactly what makes the migration able to fail.

---

## 5. The two arrangements, compared

| | **the round's arrangement** (a copy, migrated every run) | **the owner's workspace brought forward** (once) |
|---|---|---|
| what it costs | **1.83 s** and **100.5 MiB** per round | **1.4 s** once, **9.56 MiB** of peak headroom, **and a backup** |
| what it risks | a round that forgets to migrate gets a store that **cannot record an abstention**, and the failure looks like a product fault rather than a skipped step | the owner's own ledger is **rebuilt in place**; a failure leaves the store needing a hand (§3), and the fix is not "run it again" |
| the owner's store | **never moves** — measured, before and after | moves from `0034` to `0035`, and **no event changes** |
| reversibility | total — the copy is thrown away | **the backup is the only way back**; the downgrade path exists (revision 0035's own `downgrade`) but a rebuild is not a transaction the owner can undo by reading |
| the tree's own rule | the tree's rule is that **the work lands in the tree and the record says what it is** — which is this arrangement | the same rule, applied to the owner's data instead of the tree's |

**The recommendation, which is the owner's to make.** The round's arrangement
**should stay**: it is cheap, it is reversible, it never touches the owner's
ledger, and it is what has been working. **The gap is not worth closing for
the rounds' sake** — the rounds do not need the pilot's own store at
`0035`; they need a copy at `0035`, and they have one.

**But the owner's workspace at `0034` has a real cost of its own**, and it is
not the rounds': **the pilot's own ledger cannot record that the mentor loop
abstained.** If the owner ever wants to run the mentor loop against the
pilot's own workspace — as the product, for real, rather than as a round —
then the workspace has to be at `0035` first, and the abstention is the
first thing that will fail.

**So the owner's decision is narrow and it is theirs:**

1. **Leave the workspace at `0034`.** The rounds are unaffected; the only
   thing lost is the ability to run the mentor loop against the pilot's own
   store without a copy.
2. **Bring it forward once.** Then: take a backup first; **run the
   migration with `TEMP` and `TMP` pointing at a writable directory** (§3 —
   this is not optional); expect 1.4 seconds and 9.56 MiB of headroom; and
   **know that if it fails, the fix is `DROP TABLE events_new` and then run
   it again** — not "run it again".

**This record does not do either.** The workspace is the owner's and this
window did not touch it.

---

## 6. What the gap means for every future round

1. **Every round must migrate its copy before it asks the mentor loop
   anything.** A copy at `0034` cannot record an abstention, and the
   failure is exit 1 with a schema constraint's name in the traceback — it
   reads like a product fault and is not one.
2. **Every round's copy must have a writable temporary directory.** The
   failure is `unable to open database file`, it happens **after** the
   migration has created its new table, and **the plain retry does not
   work**. The tree's own instructions already set `TEMP` and `TMP`; a round
   that runs with a stripped environment will meet this on a store of the
   pilot's size.
3. **A round that copies the pilot's workspace by file copy rather than by
   SQLite's backup API may copy a torn store**, because the pilot's store is
   in WAL mode and its `-wal` file was live. The copy the round uses is
   through the backup API, and it should stay that way.
4. **The gap grows whenever the tree gains a revision.** Every new revision
   that rebuilds a table widens it, and the tree's own migration witnesses
   use small stores, so **the tree will not notice a migration that cannot
   run on the pilot's own store.**

---

## 7. What this record does not decide, and what it cannot watch

**Not decided.** Whether the owner's workspace is brought forward. That is
the owner's decision, and §5 gives the material for it.

**Not watched by this record.** The pilot's own workspace is the owner's and
no test may point at it; this record's own measurements are therefore
measurements of **copies**. The tree's own rule about the witness is the
precedent (`tests/test_pilot_round_witness.py`): *a runner cannot be the
witness for a question about a machine*.

**What is watched, and by what.** The mechanism §3.2 describes is a property
of the **product**, and it is watched by the section added to
`tests/test_store_migrations.py` — the file that already holds the tree's
witnesses for revisions 0032, 0033 and 0034, so the new one sits beside its
siblings rather than in a file of its own. That section:

* builds a store at `0034` in **WAL mode** with an `events` table above the
  threshold, **in a temp directory the test owns**;
* runs the tree's own migration on it **with no writable temporary
  directory**, and asserts it fails;
* runs the same migration **with** a writable temporary directory, and
  asserts it succeeds and **changes no event** — and that the **rows
  themselves**, not only their number, are unchanged;
* asserts the **failed** attempt leaves the store needing a hand, so that
  "run it again" is known not to be the answer;
* asserts that a store at `0034` **refuses** the abstention and a store at
  `0035` accepts it — the gap itself, on a store the test owns;
* asserts that a **small** store never spilled, so the failure is about the
  size of the table the rebuild copies and not about the environment alone;
* never touches the pilot's workspace, and never reads the material.

**The witness was mutation-checked.** Four mutations, one at a time, against
this worktree's own tree, restored byte-exactly after each run (the restore
is verified, and only the mutated file is restored):

| the mutation | the tests that went red | the run |
|---|---|---|
| **the baseline** — no mutation | none | **green** (25 passed) |
| **M1** — the migration drops the new type from its vocabulary | `test_a_store_at_the_previous_revision_refuses_what_the_new_one_accepts` | the store at `0034` **accepted** the abstention — the migration had stopped carrying the vocabulary, so the migration was not needed — **red** |
| **M2** — the rebuild's copy statement copies no rows | `test_the_migration_needs_a_writable_temporary_directory`, `test_a_failed_migration_leaves_the_store_needing_a_hand`, `test_the_rows_survive_the_rebuild_unchanged` | `[] == [(1, 1, 'event-1', 'task-1', None, None, …), …]` — the rebuild emptied the table, so the store no longer spilled and no longer failed — **red** |
| **M3** — the rebuild drops the table it created | `test_the_migration_needs_a_writable_temporary_directory`, `test_a_failed_migration_leaves_the_store_needing_a_hand`, `test_a_store_that_never_spilled_was_never_in_danger` | the store was left with `events_new` still there and the rename failed — **red** |

**The names in this table were the names those measurements had.** One of
them — `test_a_failed_migration_leaves_the_store_needing_a_hand` — was
**renamed** on 2026-11-30, because the property it holds changed: it now
reads `test_a_failed_migration_leaves_a_store_the_next_connection_opens`.
The mutation it was measured against is the same one, and the run was the
same run. The record of what was measured does not change because the
witness was renamed; the witness ledger reports the rename as a rename
rather than as a loss.

**Each mutation is caught by the property it breaks, and the two properties
that must hold together are held apart.** M2 and M3 both break the
"fails without a temporary directory" property *in opposite directions* —
M2 makes the store too small to spill, M3 leaves the store in a state the
revision cannot re-enter — and the witness goes red on both. That is the
check that the two assertions in P1 are not the same assertion twice.

**What the witness cannot watch.** The pilot's own store's size and journal
mode (that is the owner's machine, and the witness measures a store it
builds); the owner's decision; and the material's own contents — the
witness holds only counts and digests, and the product reads the material,
not the witness.

### 7.1 What this gap costs the tree's own records

**A later window answered the question this record left open.**
`docs/acceptance/LC-P4-PILOT-older-store-and-the-records-2026-11-29.md`
asks what the gap costs **the tree's records** rather than the store, and
it measures:

* **the gap is exactly one event type** — the two revisions' schemas
  differ by `role_abstention_recorded` and by nothing else, and it is in
  the three "must not" sets and in none of the three "must" sets;
* **four of the tree's records cite it**, and they cite it for three
  different reasons — the tree's own bookkeeping, a claim a reader
  reproduces by opening a store, and the tree's own record of the pilot's
  ledger;
* **the product's own path fails on it**, and the failure is fatal rather
  than degraded: the roles' abstentions are computed before the write, but
  the write is not wrapped, so the caller gets an exception and no result;
* **the sequence numbers the round's record cites belong to the round's
  copy** — the pilot's own `seq 173` is `approval_requested`, so a reader
  with the older store would look up `seq 173` and find a different event.

**It corrected one number here.** §1.4 said that the `events` table at
`0034` "declares the closed vocabulary as the 34 types it held then". **It
declared 33** — measured three ways that agree, and confirmed by the two
migrations' own `_ALL_TYPES`. The sentence is corrected, the conclusion did
not move, and a witness in
`tests/test_older_store_cannot_hold_the_abstention.py` holds the
correction.

**Its witness does not overlap this one.** This record's section in
`tests/test_store_migrations.py` watches the **migration's mechanism** — the
temporary file, the stray table, the retry. The later file watches the
**gap's consequence** — what a store at `0034` cannot hold, what the
product does with that, and what the tree's records say about it.

---

## 8. The commands, and their real results

**Every exit status below is read from the command itself**, never from a
pipe. Every wait carried a deadline. Every child's output was decoded as
**UTF-8**, which is what the tree's own console script writes.

| the command | what it answered | the result |
|---|---|---|
| `python -c "import labcairn, labcairn.db.migrations as m; print(labcairn.__file__); print(m.REPO_ROOT); print(m.head_revision())"` | which tree ran | `…\magical-mendel-5fe11c\src\labcairn\__init__.py`, head `0035` |
| a read-only survey of `E:/labcairn-local/pilot-ws/labcairn.db` | the pilot's own state | `0034`, 10,401 events, digest `0d7ca5b8…`, integrity `ok`, 0 fk violations, `wal` |
| `upgrade_to_head(<copy>/labcairn.db)` with a writable temp | what the migration costs | exit **0**, **1.462–1.623 s**, revision `0034` → `0035` |
| the same, **without** `TEMP`/`TMP` | the failure mode | exit **1**, `unable to open database file` on `DROP TABLE events`, `events_new` left behind with 0 rows |
| the same, again, after the failure | whether a retry works | exit **1**, `table events_new already exists` |
| `DROP TABLE events_new`, then the migration | whether the store recovers | exit **0**, revision `0035`, 10,401 events, integrity `ok` |
| the same rebuild with `PRAGMA temp_store=MEMORY` | whether the temporary file was the cause | exit **0** — it was |
| `PRAGMA journal_mode=delete` on the pilot's copy, then the migration | whether WAL is the variable | exit **0** — WAL is part of the conjunction |
| `roles run --role trajectory --project proj-pilot-002 --issue-key pilot-paper-002:p[7]` on a copy at `0034` | what the gap costs the product | exit **1**, `ck_events_type_is_closed_vocabulary`, **10,401 events unchanged** |
| the same on the copy at `0035` | what the migration buys | exit **0**, **10,402 events**, abstention recorded |
| `labcairn doctor --json` on a copy | what the operator is told | `revision` `0034`, **`at_head: false`**; `0035` / `true` after |

**The shard witness was already red before this window touched anything.**
`tests/test_ci_shard_coverage.py::test_the_costs_belong_to_the_tree_they_were_measured_on`
fails on `main` at this commit, because
`tests/test_drill_rewrite_interrupted.py` — the Ubuntu partition's bottleneck
— changed after the costs were measured. **That is not this window's
doing** and this window did not repair it: the repair is a re-measurement on
a runner, and a re-measurement is the integrating session's to schedule.

**The new witness was added to a file that is already in the shard list, and
that is deliberate.** A new test *file* would have to be registered in
`.github/ci-shards.json` with a cost measured **on a runner**, and
`.github/make_ci_shards.py` refuses to guess a cost it has not measured —
so a new file could only have been registered by spending a CI run on a
measurement. `tests/test_store_migrations.py` already holds the witnesses
for revisions 0032, 0033 and 0034, which are the new witness's **siblings
by property**: each of them watches a vocabulary reaching a store that was
built before it carried that vocabulary. The new section watches the same
shape for revision 0035, and sits beside them where a reader will look for
it.

**What the section costs.** The whole file now takes **36.64 s** on this
machine, and the six new tests account for **16.51 s** of it (`5.18`,
`3.46`, `3.44`, `1.99`, `1.48` and `1.42` s, plus `2.03 s` of fixture
setup). The file's recorded cost is **78.76 s** on Windows and **8.19 s**
on Ubuntu; the Windows partition's slack is **1011.97 s**, so **the growth
is well inside it** and the partition does not need rebalancing because of
this. **These are development-machine seconds, not runner seconds** — the
tree's rule is that a cost that decides a partition is measured on the
runner, and this section does not change a partition.

---

## 9. The operation, rehearsed — 2026-11-29

**This section was added by the window that rehearsed the operation.** The
sections above measured **that** the gap exists, **what closing it would
cost**, and **the failure mode it carries**. **Nobody had run the
operation against a copy and said what it did** — what it wrote, what it
changed in the event log, whether anything it touched could be put back.

**The rehearsal is in
`docs/acceptance/LC-P4-PILOT-migration-rehearsal-2026-11-29.md`**, and its
findings are here in one place, because this record is where a reader comes
to learn what closing the gap involves.

**What the rehearsal measured, on copies of the pilot's own workspace:**

| | the measurement |
|---|---|
| the migration | **exit 0**, `0034` → `0035`, **1.13–1.51 s** over three runs |
| the event log | **10,401 events before and after**, **digest byte-identical** |
| every table's row count | **all equal** — **no** row added, removed or changed |
| tables, indexes, triggers, views | **the same set** — none added, none removed |
| the peak disk | the store's own file family **+9,834,280 to +10,022,696 bytes** (about **10 MiB**); the temporary directory **+0** |
| the store's soundness | `integrity_check` `ok`, **0** foreign-key violations, before and after |
| **the undo** | **complete** — the digest, every row count, every object, and **every table's DDL text byte for byte** |

**The operation changes the table's declaration and nothing else.** The four
CHECK constraints on `events` are rebuilt with the vocabulary the models now
carry — `role_abstention_recorded` joins, the closed vocabulary goes from
**33 types to 34**, and it appears in the three "must not" sets and in none
of the three "must" sets, which is what makes it an **annotation**.

**What it buys: all four records that cite the abstention, each for its own
reason.** Two of them — the vocabulary count and the handoff's flat
statement — **need nothing from the store at all**; the other two need a
store whose vocabulary carries the type, and the migrated copy carries it.
**The mentor loop was driven over the migrated copy**: at `0034` it **exits
1** with `ck_events_type_is_closed_vocabulary` and **writes nothing**; at
`0035` it **exits 0** and the abstention lands with the payload fields the
record names — `missing`, `project_id` and `roles`.

**And the failure mode above is now rehearsed, not only described.** The
failure needs **a writable temporary directory**, and the reason is
measured rather than assumed: without `TEMP` and `TMP` the temporary path
falls back to `C:\Windows\Temp`, which an ordinary account cannot write;
and the rebuild spills to disk **only when the store is in WAL mode and
large enough to exceed SQLite's cache** — which the pilot's store is. The
retry cannot recover from it (*"table events_new already exists"*), and
**one statement repairs it** — `DROP TABLE IF EXISTS events_new` — after
which the migration succeeds and **the event log's digest matches what it
was before the attempt**.

**The pilot's own workspace was not touched.** Its `labcairn.db` carries the
**same sha256** before and after the rehearsal.

**The owner's operation is in §5 of the rehearsal record**: the command, what
it changes, what to check afterwards, what to do when it fails, and how to
undo it.
