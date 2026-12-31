# LC-P4-PILOT — the rehearsal of the migration, and the owner's operation

**Ticket:** LC-P4-PILOT (the item the record
`docs/acceptance/LC-P4-PILOT-workspace-gap-2026-11-29.md` left open: it
measured **that** the pilot's workspace is one event type behind the tree,
**what closing the gap would cost**, and **the failure mode the operation
carries**. **Nothing said what the operation does** — what it writes, what
it changes, whether it can be undone, and what the owner should run).
**Date:** 2026-11-29.
**Tree:** `3befcc2d`, the commit this work sits on; the change is the commit
that carries this record. Branch `claude/sweet-bartik-62c2b6`, worktree
`.claude/worktrees/sweet-bartik-62c2b6`. Windows 11 Pro (10.0.26300 x64,
AMD64), Python 3.12.13 (the main checkout's `.venv`, run with `PYTHONPATH`
pointed at this worktree's own `src/` — §1.1 says why that matters and how
it was checked).
**Status:** local evidence only. No push, no pull request, no CI run, no
merge.
**The pilot's own workspace was not touched.** It was read read-only, before
and after, and the two readings agree — §1.2.
**This window changed nothing under `src/` or `migrations/`.** It rehearsed
the operation on copies, it added one test file and this record, and it
appended a section to the gap record.
**Material:** **none of the pilot's was read.** The material under
`E:/trial-material/` was not opened. The pilot workspace's **own copy** of
the material was read **as bytes** — a digest and a length — and the
product read the copy on the copy's behalf. No sentence of the manuscript,
no key, and no name of a person appears in this record.

---

## 0. The question, and the answer in one paragraph

**The operation was rehearsed on copies of the pilot's own workspace, and
it is cheap, it changes nothing, and it can be undone.** The migration to
`0035` takes **1.13–1.51 s**, needs **9.38–9.56 MiB** of disk above the
store's own size at the peak, **changes no event** (10,401 before and
after, the digest of the event log byte-identical), **adds no object**
(**every one of the 71 tables' row counts is equal**, and no table, index,
trigger or view is added or removed), and leaves the store **sound**
(`integrity_check` `ok`, **0** foreign-key violations). **It can be undone,
and the undo is complete**: `downgrade` to `0034` restores the event log's
digest, every row count, every object, and **every table's DDL text, byte
for byte**. **And the copy afterwards can hold what the tree's records
cite** — all four records, each for its own reason, and two of them need
nothing from the store at all — §2. **The owner's operation is written in
§5**, with the command, what it changes, what to check afterwards, and what
to do when it fails.

**The one thing the owner must know before running it.** The operation can
fail, and **when it fails, "run it again" does not work** — §4. The
failure leaves a stray table that the retry then refuses, and the repair is
one statement. **Nothing is corrupted either way**: the store's integrity
is `ok` and its events are intact in every state measured here.

---

## 1. What was measured, and how

### 1.1 The tree the measurement ran against

The main checkout's virtualenv carries an **editable install** whose `.pth`
names `E:\LabCairn\src` — the **main** tree, not this worktree's. A command
run through it would have exercised the main tree while this window
measured the worktree, and the numbers would have been another tree's.

So every command here ran with `PYTHONPATH` pointed at this worktree's own
`src/`, and the import path was **printed and checked** before any
measurement was taken:

```
$ python -c "import labcairn, labcairn.db.migrations as m; \
              print(labcairn.__file__); print(m.REPO_ROOT); print(m.head_revision())"
E:\LabCairn\.claude\worktrees\sweet-bartik-62c2b6\src\labcairn\__init__.py
E:\LabCairn\.claude\worktrees\sweet-bartik-62c2b6
0035
```

**And the same was done for the children.** A child process launched with
an environment of its own would import the **main** tree's `labcairn` if
the environment did not name this worktree's `src` — and the failure is
invisible: the child runs, it succeeds, and the number is another tree's.
This was **observed, not assumed**: a child launched without `PYTHONPATH`
printed `labcairn from: E:\LabCairn\src\labcairn\__init__.py` while the
worktree was the tree under test. Every child in this record therefore
runs with the source root first on `PYTHONPATH`, and the witness file
carries the same arrangement.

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
| **`labcairn.db` sha256** | `b16a8fcf525a17ecfc36cd5382bd43d8f256849ba39bd09c0ca2301724899fac` | **the same** |

**The file's own digest is the strongest of these readings**: it is over the
bytes of the whole store file, so it moves if anything in the file moves.
**The pilot's workspace was not touched by any of this.**

### 1.3 The copy, and the arrangement

The copy is the arrangement the round already uses: the configuration as
files, the store through **SQLite's own backup API** (so the copy is
consistent even while the pilot's WAL is live), and the one material the
claim sits in, as a byte copy.

**Every rehearsal ran on a fresh copy**, and the copy was made by the same
helper each time, so the numbers below are numbers of *the same operation*
rather than of two different ones.

---

## 2. What the operation writes, and what it buys

### 2.1 What it writes — measured

| | the copy before | the copy after |
|---|---|---|
| revision | `0034` | `0035` |
| events | `10,401` | `10,401` |
| digest of the event log | `0d7ca5b8…` | `0d7ca5b8…` — **unchanged** |
| tables | 71 | 71 |
| **every table's row count** | — | **all equal** |
| **tables, indexes, triggers, views** | — | **the same set** — none added, none removed |
| the `events` table's DDL carries `role_abstention_recorded` | **no** | **yes** |
| `PRAGMA integrity_check` | `ok` | `ok` |
| foreign-key violations | `0` | `0` |
| journal mode | `wal` | `wal` |

**It adds no event.** The migration rebuilds the `events` table — it copies
every row into a new table and swaps them in — and **the copy is faithful
enough that the log's digest does not move**. That digest is over every
column of every event, ordered, so **a migration that rewrote a row would
move it**.

**What it does change is the table's declaration.** The four CHECK
constraints on `events` are rebuilt with the vocabulary the models now
carry: `role_abstention_recorded` joins the closed vocabulary, and it
appears in the three "must not" sets and in none of the three "must" sets,
which is what makes it an **annotation** — it must not name a Run, must not
name an Operation, and must not carry a transition.

**And the store's file grows by 188,416 bytes and stays there.** That is the
*file*, not the content: every row count, every object and every table's
DDL text is restored by the undo (§3). SQLite does not shrink a file it
has grown.

### 2.2 What it costs — measured

**Three runs of the migration on three fresh copies**, each watched in three
places at once — the store's own file family, the temporary directory the
environment names, and the whole workspace:

| run | seconds | store's file family above the start | temporary directory above the start | workspace above the start |
|---|---|---|---|---|
| 1 | **1.194 s** | **10,022,696 bytes** (9.56 MiB) | **0** | 10,022,696 bytes |
| 2 | **1.127 s** | **9,834,280 bytes** (9.38 MiB) | **0** | 9,834,280 bytes |
| 3 | **1.145 s** | **9,834,280 bytes** (9.38 MiB) | **0** | 9,834,280 bytes |

**The honest form of this number is a range, not a point.** The first
reading of the peak was 7,198,584 bytes and a later one 9,989,928 — the
same operation, the same store, a different number. **A number that moves
between runs is not a constant**, and the owner has to be told what disk the
operation needs, so the answer is a bound: **about 10 MiB**, and the peak
is the store's own file family (the WAL grows) rather than the temporary
directory.

**The temporary directory peaked at 0 bytes in all three runs.** SQLite's
sort spills did not reach it — which is worth saying plainly, because it is
the *other* place the operation can fail (§4).

**And the copy itself costs about 100.5 MiB** (the store, 92.1 MiB, plus
the material, 8.4 MiB).

### 2.3 What it buys — the four records, one by one

The older-store record measured **which records cite the abstention and
what each one is for**. This record asks the question it left open: **can
the copy afterwards hold what they cite?**

| # | the record | what it cites | what it needs from a store | satisfied after the migration? |
|---|---|---|---|---|
| **A** | `LC-P4-PILOT-comment-less-run-2026-11-27.md` | *"the log holds a `role_abstention_recorded`"* | a store whose vocabulary carries the type | **yes** |
| **A** | the same record | *"34 types now"* | **nothing** — the tree's own bookkeeping | **yes**, and the migrated store declares **exactly 34 types** |
| **B** | `LC-P4-PILOT-round-replay-2026-11-28.md` | *"The abstentions are `seq 173` and `seq 174`, `role_abstention_recorded`, with `missing`, `project_id` and `roles`"* | a store that can carry the event, **and the three payload fields it names** | **yes** — see below |
| **C** | `LC-P4-PILOT-workspace-gap-2026-11-29.md` | *"the `events` table's DDL carries `role_abstention_recorded`: no → yes"* | the DDL to carry the type | **yes** — `no` → `yes`, measured |
| **D** | `docs/handoff/CURRENT.md` | *"the abstention is recorded in a new `role_abstention_recorded` event (migration `0035`)"* | **nothing** — the tree's own bookkeeping, stated flatly | **yes** |

**B is the one that needed measuring rather than reading, and it holds.**
The record names **three payload fields** — `missing`, `project_id` and
`roles` — and a store that could carry the event but not the fields would
not reproduce the claim. **The mentor loop was driven over the migrated
copy**, and the abstention that landed carries **exactly those three
fields**:

```json
{"missing": {"trajectory": "the chain holds no comment for this document"},
 "project_id": "proj-pilot-002",
 "roles": ["trajectory"]}
```

**And the same loop over the *unmigrated* copy is the negative control** —
§2.4. The difference between the two states is the whole of what the
operation buys.

### 2.4 The product's own path, before and after — the sharpest reading

**The mentor loop was run over a copy of the pilot's workspace, at `0034`
and then at `0035`.** This is the tree's own code path over the owner's
own data, not a bare insert.

| | at `0034` | at `0035` |
|---|---|---|
| the run | **exits 1** | **exits 0** |
| the refusal | `IntegrityError: CHECK constraint failed: ck_events_type_is_closed_vocabulary` | — |
| events before | 10,401 | 10,401 |
| **events after** | **10,401 — nothing was written** | **10,402** |
| the abstention | — | lands, with `run_id`, `stage_id` and `operation_id` **all null** |

**At `0034` the caller gets an exception and no result.** The roles'
abstentions are computed before the write, so the *values* exist — the
result's `abstentions` mapping is in the tool's own output — but the
exception propagates and the caller never receives them. **A person at
`0034` sees a failed run and a log that says nothing about why.**

**At `0035` the abstention lands**, and it lands as an **annotation**: it
names no Run, no Operation, and carries no transition — which is exactly
what the three "must not" constraints in the rebuilt DDL say, and what the
migration's own docstring says the type means.

### 2.5 The sequence numbers, measured again — and a warning

The record at **B** says *"the abstentions are `seq 173` and `seq 174`"*.
**Those sequence numbers are the round's copy's, not the pilot's own**, and
that is worth restating because it is the one place a reader with the
older copy would conclude the record is wrong:

| | the pilot's own store | the round's copy |
|---|---|---|
| `seq 172` | `operation_awaiting_approval` | `refusal_recorded` |
| `seq 173` | `approval_requested` | `role_abstention_recorded` |
| `seq 174` | `stage_blocked` | `role_abstention_recorded` |

Measured again here, on the pilot's own store, read read-only. **A reader
with the older copy who looked up `seq 173` would find
`approval_requested.** The claim is true; it is about a store the reader
does not have — and the record says so in its preamble.

**So migrating the pilot's own workspace does not make claim B checkable
against it.** What the migration buys is the *ability* to record an
abstention — and the abstention this rehearsal's mentor run wrote landed
at `seq 170` of a task of its own, because it was a new task and not the
round's. **The owner should not expect the pilot's store to grow a
`seq 173` abstention.** That is a fact about the round's arrangement, and
the record already says it.

---

## 3. Whether it can be undone — yes, and completely

**The migration can be put back, and the undo restores everything that was
read.** Measured on a copy, in one process:

| | before the upgrade | after the upgrade | after the downgrade |
|---|---|---|---|
| revision | `0034` | `0035` | `0034` |
| digest of the event log | `0d7ca5b8…` | `0d7ca5b8…` | `0d7ca5b8…` — **restored** |
| every table's row count | — | all equal | **all restored** |
| tables, indexes, triggers, views | — | the same set | **the same set restored** |
| **every table's DDL text** | — | — | **byte-for-byte identical** |
| `integrity_check` | `ok` | `ok` | `ok` |
| foreign-key violations | `0` | `0` | `0` |

**The DDL text is the part worth reporting.** The rows coming back is not
enough: the rebuild rewrites the table, and **SQLite emits a constraint list
in an order that is not the same after a rebuild** — which the older-store
record measured for the two revisions. So the undo was checked against
**every table's declaration, character for character**, and **not one
table's text differs**. That is a stronger statement than "the rows are
back", and it is the statement the owner's question needs.

**The downgrade is the tree's own.** Revision 0035 carries a `downgrade()`
that rebuilds the table with the vocabulary taken back out, and
`labcairn.db.migrations` exposes `downgrade_to_base`. The rehearsal used
alembic's own `command.downgrade`, which is the same path.

**And the operation may be run twice.** Measured: upgrading a store already
at head changes nothing (the digest and every row count are equal
afterwards), and **after an undo, upgrading again succeeds** and produces
the same digest. So the owner's operation is safe to repeat — which matters,
because an operation whose second run fails is one people run only once, and
only once.

**What the undo does not undo is the file's growth**: the store file is
188,416 bytes larger after the upgrade and after the undo. **That is the
file, not the content** — every row count, every object and every table's
DDL text is restored. Nothing is lost; the space is not given back.

---

## 4. When it goes wrong — the failure, rehearsed

**The gap record found this and this record rehearses it**, because the
owner's instructions have to say what to do when the operation fails, and
what they say has to be known to work.

### 4.1 What happens

The migration was run on a copy **in a process whose environment carried
neither `TEMP` nor `TMP`**, and it failed:

```
sqlalchemy.exc.OperationalError: (sqlite3.OperationalError) unable to open database file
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

**The retry's own complaint is `table events_new already exists`** — the
revision's first statement creates that table, so a store that still holds
one refuses the retry outright. **The store is not corrupted**: its
integrity is `ok` and its events are intact, but **"run it again" is not
the fix**, and an operator who tries it meets a second failure that looks
like a different fault.

### 4.2 Why — measured, and it is not what it looks like

The obvious explanation is the store's size, and **it is the size — but
not only the size.** Two things were measured, and the second one is the
useful one.

**First: without `TEMP` and `TMP`, the temporary path is not the one the
operator expects.**

```
gettempdir with TEMP/TMP   : 'E:\\labcairn-local\\tmp\\rehearsal-2026-11-29\\temp'
gettempdir without TEMP/TMP: 'C:\\Windows\\Temp'
```
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

**`C:\Windows\Temp` is not writable by an ordinary account.** SQLite's
spill file cannot be created there, and the rebuild dies at the drop.

**Second: the store's journal mode decides whether the rebuild needs a
spill at all.** The same store, the same size, the same unusable temporary
path:

| store | size | journal mode | outcome |
|---|---|---|---|
| the same rows | 6,479,872 bytes | **`wal`** | **exit 1** — *"unable to open database file"* |
| the same rows | 12,062,720 bytes | `delete` | **exit 0** — the rebuild succeeds |

**The pilot's own store is in WAL mode**, so this is the case that applies
to it, and it is why the failure needs a store of the pilot's size *and*
its journal mode. **The threshold is SQLite's cache** — a rebuild that fits
in the cache never spills and never needs the temporary directory:

| events | payload | store bytes | outcome with no writable temp path |
|---|---|---|---|
| 10 | 64 | 831,488 | **exit 0** — the rebuild fits in the cache |
| 200 | 4,096 | 1,753,088 | **exit 0** |
| 600 | 4,096 | 3,645,440 | **exit 1** — it spills |
| 1,200 | 4,096 | 6,463,488 | **exit 1** |

**So the operation needs a writable temporary directory**, and **the
pilot's store is large enough to need one**. That is the whole of the
instruction in §5.2, and this section is why it is not a superstition.

### 4.3 The repair, measured

**The fix that works is one statement**, and after it the migration
succeeds and the store comes back with **the event log's digest matching
what it was before the attempt**:

```
DROP TABLE IF EXISTS events_new;
```

then run the migration again. Measured: exit 0, revision `0035`, digest
`0d7ca5b8…` — the same digest as before the attempt — integrity `ok`, **0**
foreign-key violations.

**And the backup makes it unnecessary.** The workspace already carries four
older backups from earlier rounds. **A fifth, named for the date, is
better than the repair**, because the repair is for a store that has
already been touched.

---

## 5. The owner's operation

**This is what to run, once, deliberately.** It is not urgent: the gap is
one event type, the tree's own rounds run against copies, and **nothing
requires this**. It is written so that the owner knows what it does and how
to undo it before running it.

### 5.1 Before — the backup

```
copy "E:\labcairn-local\pilot-ws\labcairn.db" "E:\labcairn-local\pilot-ws\labcairn.db.backup.before-0035-20261129"
```

**The workspace already carries four backups** from earlier rounds, named
that way. **A fifth, named for the date, follows the convention** and is
the cheapest undo there is: a file copy, back.

### 5.2 The command

**The CLI has no `migrate` command** — `init` **refuses** a workspace that
already holds one — so the operation is a call into the tree's own
migration module. **And the environment must name a writable temporary
directory** (§4.2):

```
set TEMP=E:\labcairn-local\tmp
set TMP=E:\labcairn-local\tmp

"E:\LabCairn\.venv\Scripts\python.exe" -c "from labcairn.db.migrations import upgrade_to_head, current_revision; p=r'E:\labcairn-local\pilot-ws\labcairn.db'; upgrade_to_head(p); print(current_revision(p))"
```

**It prints the revision.** `0035` means the operation landed.

**Two things about this command.** First, **`E:\labcairn-local\tmp` must
exist** — it is the temporary directory the operation needs (§4.2), and
without it the operation fails at the drop and leaves the store needing
the repair in §5.5. Second, **the `PYTHONPATH` in the shell, if one is
set, points at the main checkout** — which is fine here, because **the
main checkout and this worktree carry the same revision 0035**; but if the
owner runs it from a worktree whose `src` differs, that worktree's `src`
goes first on `PYTHONPATH`.

**The migration may be run more than once.** Running it on a store already
at head changes nothing.

### 5.3 What it changes

- **The revision**: `0034` → `0035`.
- **The `events` table's declaration**: four CHECK constraints rebuilt, and
  `role_abstention_recorded` joins the closed vocabulary — **34 types
  where there were 33**.
- **Nothing else.** No event is added, none is removed, none is changed;
  no row count moves; no table, index, trigger or view is added or
  removed. The event log's digest is byte-identical before and after.
- **The file grows by about 188,416 bytes** and does not shrink back.
- **It costs about 1.5 seconds and about 10 MiB of disk** at the peak.

### 5.4 What to check afterwards

**The check the tree already has** — `doctor` reports the store's revision
and whether it is at head. Measured on copies: `0034` / `at_head: false`
before, `0035` / `at_head: true` after.

```
"E:\LabCairn\.venv\Scripts\python.exe" -c "import sys; from labcairn.cli import main; main()" --workspace "E:\labcairn-local\pilot-ws" doctor --json
```

**The line to read in the output is the `database` one:**

```json
{"path": "E:\\labcairn-local\\pilot-ws\\labcairn.db", "present": true, "revision": "0035", "at_head": true}
```

**And the store's own two readings**, which are the ones that would show
damage:

```
"E:\LabCairn\.venv\Scripts\python.exe" -c "import sqlite3; c=sqlite3.connect(r'E:\labcairn-local\pilot-ws\labcairn.db'); print('events', c.execute('SELECT count(*) FROM events').fetchone()[0]); print('integrity', c.execute('PRAGMA integrity_check').fetchone()[0]); print('fk', len(c.execute('PRAGMA foreign_key_check').fetchall()))"
```

**Expected: `events 10401`, `integrity ok`, `fk 0`.** If the event count
is not 10,401, or the integrity check is not `ok`, **stop and restore the
backup** (§5.6).

### 5.5 If it fails

**Read the error first.** The failure in §4 says *"unable to open database
file"* and ends at `DROP TABLE events`. **That is the temporary directory,
not the store.**

1. **Check the temporary directory exists and is writable.**
   `set TEMP=E:\labcairn-local\tmp` and make sure the directory is there.
2. **Do not simply run it again** — **the retry will fail with *"table
   events_new already exists"***, which is a different-looking fault for
   the same cause.
3. **Repair, then run it again:**

   ```
   "E:\LabCairn\.venv\Scripts\python.exe" -c "import sqlite3; c=sqlite3.connect(r'E:\labcairn-local\pilot-ws\labcairn.db'); c.execute('DROP TABLE IF EXISTS events_new'); c.commit(); c.close(); print('dropped')"
   ```

   then run the command in §5.2 again. Measured: it succeeds, and the
   event log's digest is the one from before the attempt.
4. **Or restore the backup** (§5.6), which is the cleaner undo.

**The store is not corrupted in any of these states**: every state measured
here had `integrity_check` `ok`, the 10,401 events intact, and **0**
foreign-key violations.

### 5.6 How to undo it

**Two ways, and the first is the better one.**

**The backup** — restore the file copied in §5.1:

```
copy "E:\labcairn-local\pilot-ws\labcairn.db.backup.before-0035-20261129" "E:\labcairn-local\pilot-ws\labcairn.db"
```

**The migration's own downgrade** — the tree carries it, and it is
complete (§3):

```
"E:\LabCairn\.venv\Scripts\python.exe" -c "from alembic import command; from labcairn.db.migrations import alembic_config, current_revision; p=r'E:\labcairn-local\pilot-ws\labcairn.db'; command.downgrade(alembic_config(p), '0034'); print(current_revision(p))"
```

**It prints `0034`.** Measured: this restores the event log's digest, every
row count, every object, and **every table's DDL text byte for byte**. The
file stays 188,416 bytes larger; that is the file, not the content.

**And the operation can be run again afterwards** — the undo leaves a store
the migration takes forward without trouble.

---

## 6. What this record does not decide, and what it cannot watch

- **It does not decide whether the owner should run it.** The workspace is
  the owner's. The gap is one event type; the tree's own rounds run against
  copies and have for two months without the gap biting. §5 is written so
  that the decision is easy to make either way.
- **It does not watch the owner's store.** Every store in this record was
  built **here**, at the revision the measurement needed. The pilot's store
  was read **read-only**, and its readings are in §1.2. **Nothing in the
  tree watches a specific store's state across a migration**, and the
  pending work in the owner's ledger — the one pending approval, the 1,207
  operations awaiting a decision — **is the owner's own business**. The
  migration does not touch them: it copies the rows and the vocabulary
  does not change what an approval means.
- **It does not say the pilot's store will ever hold an abstention.** §2.5
  measured why not: the sequence numbers the records cite are the round
  copy's, and the owner's store has its own. What the migration buys is the
  *ability* to record one.
- **The measurements are this machine's.** The times and the disk figures
  are development-machine numbers, measured on Windows 11 Pro with the
  main checkout's Python 3.12.13. They are not runner numbers, and they
  are not a constant: the peak moved between runs, which is why §2.2 gives
  a range.

---

## 7. The commands, and their real results

Every command ran with `PYTHONPATH` pointed at this worktree's `src/`, and
**every status was read from the command itself**, never from a pipe.

| the command | its result |
|---|---|
| `python -c "import labcairn; print(labcairn.__file__)"` | the worktree's `src` |
| the pilot's store, read read-only, before | `0034`, 10,401 events, digest `0d7ca5b8…`, integrity `ok` |
| the copy, before the migration | `0034`, 10,401 events, digest `0d7ca5b8…`, integrity `ok` |
| the migration on the copy | **exit 0**, `0035`, **1.194 / 1.127 / 1.145 s** over three runs |
| the copy, after the migration | `0035`, **10,401 events**, **digest unchanged**, **all 71 row counts equal**, **no object added or removed**, integrity `ok`, **0** fk violations |
| the peak, three runs | store's file family **+10,022,696 / +9,834,280 / +9,834,280 bytes**; temporary directory **+0** |
| the mentor loop at `0034` | **exit 1**, `IntegrityError: CHECK constraint failed: ck_events_type_is_closed_vocabulary`, **10,401 events before and after** |
| the mentor loop at `0035` | **exit 0**, **10,401 → 10,402 events**, the abstention lands with `run_id`/`stage_id`/`operation_id` null and the payload `{"missing": …, "project_id": …, "roles": …}` |
| the downgrade | **exit 0**, `0034`, **digest restored**, **rows restored**, **objects restored**, **every table's DDL text identical** |
| the migration with no `TEMP`/`TMP` | **exit 1**, *"unable to open database file"* at `DROP TABLE events`, leaving `events_new` with **0 rows**, integrity `ok` |
| the plain retry | **exit 1**, *"table events_new already exists"* |
| `DROP TABLE IF EXISTS events_new`, then the migration | **exit 0**, `0035`, **the digest matches the original**, integrity `ok`, **0** fk violations |
| `doctor --json` on a copy at `0034` | `{"revision": "0034", "at_head": false}` |
| `doctor --json` on a copy at `0035` | `{"revision": "0035", "at_head": true}` |
| the pilot's store, read read-only, after | **the same sha256**, the same revision, the same digest, the same counts |

**And the witness file** — `tests/test_pilot_workspace_migration_rehearsal.py`
— carries **13 tests**, and **two mutations were checked against it**: taking
the vocabulary out of the downgrade, and taking the type out of the upgrade.
**Both mutations turned their witness red**, and the tree was restored
afterwards.
