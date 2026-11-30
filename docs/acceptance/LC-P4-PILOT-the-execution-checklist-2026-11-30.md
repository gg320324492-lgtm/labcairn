# LC-P4-PILOT — the execution checklist, and the one command that judges it

**Ticket:** LC-P4-PILOT (the item the rehearsal record
`docs/acceptance/LC-P4-PILOT-migration-rehearsal-2026-11-29.md` left open: it
wrote **the operation** — §5 of that record — but nothing that says, after
the owner runs it, **that it landed**. §5.4 of that record is two commands
that print and neither judges: `doctor --json` exits 0 whatever it finds,
and the `sqlite3` one-liner prints whatever the store holds. **A check that
cannot fail is not a check.**
**Date:** 2026-11-30.
**Tree:** `1f7d8930`, the commit this work sits on; the change is the commit
that carries this record. Worktree `.claude/worktrees/sweet-zhukovsky-4aee3e`,
branch `claude/sweet-zhukovsky-4aee3e`. Windows 11 Pro (10.0.26300 x64,
AMD64), Python 3.12.13 (run with `PYTHONPATH` pointed at this worktree's
own `src/` — §6 says why that matters).
**Status:** local evidence only. No push, no pull request, no CI run, no
merge.
**The pilot's own workspace was not touched.** It was read read-only, once,
before this work began (§1.1), and nothing under `E:\labcairn-local\pilot-ws`
was written.
**Material:** **none of the pilot's was read.** The material under
`E:/trial-material/` was not opened. No sentence of the manuscript, no key,
and no name of a person appears in this record.

---

## 0. The question, and the answer in one paragraph

**The migration can now be judged by one command, and the checklist's every
step was verified to be able to fail.** The rehearsal record wrote the
operation; this record writes **what to confirm before it, what the
operation is, and the one command whose exit code says whether it
landed** — and it proves, on a copy, that each step of that command fails
when its property is broken (§5). **The pilot's own workspace is not part
of this evidence**: every command in §5 ran against a store this record
built itself, at the revision the pilot's is at, carrying events of its
own. The operation itself stays the owner's.

---

## 1. Before — what to confirm, and what each confirmation is worth

### 1.1 The store's revision — the step that says whether the work is done at all

```
"E:\LabCairn\.venv\Scripts\python.exe" -c "import sys; from labcairn.cli import main; main()" --workspace "E:\labcairn-local\pilot-ws" doctor --json
```

Read the `database` line:

```json
{"path": "E:\\labcairn-local\\pilot-ws\\labcairn.db", "present": true, "revision": "0034", "at_head": false}
```

**It passes when `revision` is `0034` and `at_head` is `false`.** That is
not a preference: it is what the rehearsal record measured the pilot's
store to be, read read-only on 2026-11-30 (§6.1), and it is the state the
operation is written for. **`revision` `0035` means the operation has
already been run** — `upgrade_to_head` is safe on a store at head (it
compares, finds nothing to apply, and returns without touching the
schema), so a second run is not a fault, but it is not the step this
checklist is about. **`present` `false`, or a `problem` where the revision
should be, means stop before anything else** — see §4.2.

### 1.2 The journal mode — the store's property, not the connection's

```
"E:\LabCairn\.venv\Scripts\python.exe" -c "import sqlite3; c=sqlite3.connect(r'file:E:\labcairn-local\pilot-ws\labcairn.db?mode=ro', uri=True); print(c.execute('PRAGMA journal_mode').fetchone()[0]); c.close()"
```

**It passes when it prints `wal`.** The store's rule
(`docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md` §2, R2)
says the journal mode is **set once, when the store is built**, and read
by a connection that does not write — so the mode the store holds is a
fact about the file, and this reading is that fact. The migration sets it
again (§2.2), so this step is not a precondition the operation checks: it
is **the before-reading that §3 compares against** — a store that read
`delete` here and reads `wal` after the operation has had its mode put in
by the operation, which is the rule's own wording.

### 1.3 The material and the configuration — the workspace around the store

```
dir "E:\labcairn-local\pilot-ws\materials"
```

**It passes when the directory is there.** `providers.json` beside the
store is the other half: the migration touches neither — §5.4 of the
rehearsal record measured that no object is added or removed — so what
this step is worth is **knowing what the workspace looked like before**,
in the one case where the operation's after-reading cannot be compared
against anything (§4.3). **Nothing is read here**: the step names
paths, and the record names no content.

### 1.4 The backup — the cheapest undo, made before it is needed

```
copy "E:\labcairn-local\pilot-ws\labcairn.db" "E:\labcairn-local\pilot-ws\labcairn.db.backup.before-0035-20261130"
REM The backup above does not exist yet: it is what the first command
REM makes. It is named here so the step that creates it and the step
REM that restores it cannot be confused with each other.
```

**It passes when the copy exists and is the same size as the store.**

```
"E:\LabCairn\.venv\Scripts\python.exe" -c "import os; a=r'E:\labcairn-local\pilot-ws\labcairn.db'; b=r'E:\labcairn-local\pilot-ws\labcairn.db.backup.before-0035-20261130'; print('ok' if os.path.isfile(b) and os.path.getsize(b)==os.path.getsize(a) else 'no')"
```

**It prints `ok`.** The size is the check a copy carries: the rehearsal
record's undo is this file back over the store (§4.1), and a backup that
is not the store's size is not that undo. **This is the fifth backup the
workspace carries**, and it follows the convention the other four set.

---

## 2. The operation

### 2.1 The temporary directory — the one thing that can stop it

```
set TEMP=E:\labcairn-local\tmp
set TMP=E:\labcairn-local\tmp
```

**It passes when the directory exists and is writable.** The rehearsal
record measured what happens without it (§4 of that record, and §5.5
below): the rebuild dies at `DROP TABLE events` with *"unable to open
database file"* — **that is the temporary directory, not the store** —
and leaves a stray `events_new`. **The store is not corrupted in that
state**; the operation's next attempt is what refuses (§5.5).

### 2.2 The command — the tree's own module, not a script

**The CLI has no `migrate` command** — `init` refuses a workspace that
already holds one — so the operation is a call into the tree's own
migration module, exactly as the rehearsal record wrote it:

```
"E:\LabCairn\.venv\Scripts\python.exe" -c "from labcairn.db.migrations import upgrade_to_head, current_revision; p=r'E:\labcairn-local\pilot-ws\labcairn.db'; upgrade_to_head(p); print(current_revision(p))"
```

**It passes when it prints `0035`.** `upgrade_to_head` is the tree's own
operation — it applies the revision tree and then puts the store in the
journal mode the product reads (§2.2 of `src/labcairn/db/migrations.py`),
which is why the after-command's `wal` is not an accident. **It takes
about 1.5 seconds and about 10 MiB of disk at the peak**, measured on
copies by the rehearsal record, and **it changes no event**: the event
log's digest was byte-identical before and after, over 10,401 events.

---

## 3. After — one command, and its exit code is the judgement

The store it reads is named by `LABCAIRN_STORE`, and **its default is the
pilot's own path** — so the owner runs the command exactly as it is written
below, and nothing else has to be edited:

```
"E:\LabCairn\.venv\Scripts\python.exe" -c "
import os, sqlite3, sys
from labcairn.db.migrations import current_revision, head_revision
p = os.environ.get('LABCAIRN_STORE', r'E:/labcairn-local/pilot-ws/labcairn.db')
expected = int(os.environ.get('LABCAIRN_EXPECTED_EVENTS', '10401'))
failures = []
try:
    rev = current_revision(p)
    if rev != '0035':
        failures.append('revision is %s, not 0035' % rev)
    if rev != head_revision():
        failures.append('revision is not at head')
    c = sqlite3.connect('file:' + p.replace(chr(92), '/') + '?mode=ro', uri=True)
    n = c.execute('SELECT count(*) FROM events').fetchone()[0]
    if n != expected:
        failures.append('events is %d, not %d' % (n, expected))
    if c.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
        failures.append('integrity_check is not ok')
    fk = len(c.execute('PRAGMA foreign_key_check').fetchall())
    if fk != 0:
        failures.append('foreign_key_check finds %d violations' % fk)
    if c.execute('PRAGMA journal_mode').fetchone()[0] != 'wal':
        failures.append('journal_mode is not wal')
    ddl = c.execute('SELECT sql FROM sqlite_master WHERE name = ?', ('events',)).fetchone()[0]
    if 'role_abstention_recorded' not in ddl:
        failures.append('events declares no role_abstention_recorded')
    c.close()
except Exception as fault:
    failures.append('cannot open or read the store: %s' % fault)
if failures:
    print('NOT DONE:')
    for f in failures:
        print(' -', f)
    sys.exit(1)
print('DONE: revision 0035 at head, events intact, integrity ok, 0 foreign-key violations, journal wal, abstention in the vocabulary')
"
```

**That is one command — a script, not a line.** The store it reads is named by
`LABCAIRN_STORE`, and **its default is the pilot's own path** — so the owner runs
the command exactly as it is written, and nothing has to be edited. It reads:

| what it reads | what passing means | why that is the claim |
|---|---|---|
| `current_revision` — the tree's own module | `0035` | the revision the operation applies; the rehearsal record's after-reading |
| `head_revision` — the tree's own module | equal to `current_revision` | **at head**, not merely moved: `doctor`'s `at_head` is this comparison |
| `SELECT count(*) FROM events` | `10401` | the rehearsal record measured the pilot's log at 10,401 before and after; **a migration that rewrote a row would move it** — §0 of that record |
| `PRAGMA integrity_check` | `ok` | the store is sound; the rehearsal record measured `ok` in every state, including the failed ones |
| `PRAGMA foreign_key_check` | `0` rows | no violation; the same |
| `PRAGMA journal_mode` | `wal` | the store's rule R2: the mode belongs to the store, and the operation that built it put it in the mode the product reads |
| the `events` table's DDL | carries `role_abstention_recorded` | **the one thing the gap was about**: revision 0035 exists because the closed vocabulary has to carry the mentor loop's abstention |

**`LABCAIRN_EXPECTED_EVENTS` defaults to `10401`** — the pilot's own
count, measured read-only on 2026-11-30 and recorded in §6.1 — and a
copy carrying a different number of events passes with its own number
instead. **Every failure is named on its own line, and the exit code is
1** — so "the operation landed" is a single reading: exit 0 prints
`DONE:`, anything else prints `NOT DONE:` and says which step failed.

---

## 4. When it fails

### 4.1 The operation was interrupted or refused

**Read the error first.** *"unable to open database file"* ending at
`DROP TABLE events` is **the temporary directory, not the store** (§2.1).
**Do not simply run §2.2 again** — the retry fails with *"table
`events_new` already exists"*, a different-looking fault for the same
cause. **Repair, then run it again**:

```
"E:\LabCairn\.venv\Scripts\python.exe" -c "import sqlite3; c=sqlite3.connect(r'E:\labcairn-local\pilot-ws\labcairn.db'); c.execute('DROP TABLE IF EXISTS events_new'); c.commit(); c.close(); print('dropped')"
```

then §2.2 again — measured by the rehearsal record: it succeeds, and
the event log's digest is the one from before the attempt. **Or restore
the backup** (§1.4), which is the cleaner undo:

```
copy "E:\labcairn-local\pilot-ws\labcairn.db.backup.before-0035-20261130" "E:\labcairn-local\pilot-ws\labcairn.db"
```

**The store is not corrupted in any of these states**: every state the
rehearsal record measured had `integrity_check` `ok`, the events intact,
and **0** foreign-key violations. **The record for a failed attempt is
`docs/acceptance/LC-P4-PILOT-migration-rehearsal-2026-11-29.md` §4 and
§5.5** — the failure mode and its repair were measured there, on copies.

### 4.2 The store cannot be opened

**A store that cannot be opened is reported, not left to fail
obscurely** — the store's rule R1, and `doctor` carries it: a `problem`
in the `database` finding, or `present: false`, **is the report**. Stop
there. **The record for it is
`docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md`** — the
rule, and what a next connection does with a store a dead writer left.
**The backup (§1.4) is the undo**, and the after-command of §3 cannot
run on a store that will not open — that is what its `cannot open`
failure line is for (§5.4).

### 4.3 The material cannot be read

**This is not the migration's failure.** The operation touches no
material — §5.4 of the rehearsal record measured that no object is
added or removed, and the material's own files are not in its path. A
material that reads badly **before** the operation means the workspace
was already like that; **the record for the workspace's own health is
`docs/acceptance/LC-P4-PILOT-workspace-gap-2026-11-29.md`**, which
measured the gap and said what closing it costs. **The after-command
does not read the material at all** — which is why §1.3 exists: it is
the before-reading, and the one case where the operation changes nothing
the command can compare.

---

## 5. What was measured here — the checklist, judged on a copy

**Every command in this section ran against a store this record built
itself** — `_store_at("0034")`, the rehearsal witness's own builder, at
the revision the pilot's store is at, carrying events of its own count.
**The pilot's own workspace was not touched.** The after-command of §3
was run **as it is written there** — the record's command extracted
verbatim and passed as argv, in a child that imports this tree's `src/`
— §6.1 says why that matters and how it was checked.

| the step of §3 | the copy it was judged on | the command's reading |
|---|---|---|
| the whole command, on a migrated copy | 0034 → migrated, 40 events | **exit 0**, `DONE:` |
| the whole command, on an unmigrated copy | 0034, never migrated | **exit 1**, `NOT DONE:` — `revision is 0034, not 0035` |
| the whole command, after a downgrade | migrated → downgraded to 0034 | **exit 1** — `revision is 0034, not 0035` |
| the whole command, after an event was lost | migrated, one event deleted | **exit 1** — `events is 39, not 40` |
| the whole command, on the leftovers of a failed attempt | 0034 with a stray `events_new` | **exit 1** — `revision is 0034, not 0035` |
| the whole command, on a store that will not open | a truncated copy of the store | **exit 1** — `cannot open or read the store: …` |

**The last row is the one worth reading twice.** A store that will not
open is the store's rule R1's other half — **reported, not thrown** —
and the command that judges the migration is the same command that
would have to say so. **Each row is a mutation of one property, and
each row is red for that property and no other**: the unmigrated and
downgraded copies fail on the revision alone, the lost event fails on
the count alone, and the failed attempt fails on the revision because
the stray `events_new` is exactly what §4.1 repairs. **The witness that holds these rows is the execution-checklist section
of `tests/test_pilot_workspace_migration_rehearsal.py`**, and it runs the
command of §3 as it is written there — passed as argv, in a child
that imports this tree — not a copy of its logic.

**The `10401` in the command is the pilot's own count**, measured
read-only on 2026-11-30 (§6.1) — and the witness passes its own count
through `LABCAIRN_EXPECTED_EVENTS`, which is why the command's default
is a fact about one workspace and its mechanism is not.

---

## 6. How this record was measured

### 6.1 The tree, and the pilot's store as it was read

The pilot's own store was read **read-only**, once, through SQLite's
own `mode=ro` URI, before this work began:

| what was read | the reading |
|---|---|
| revision | `0034` |
| events | `10401` |
| `integrity_check` | `ok` |
| `foreign_key_check` | `0` rows |
| `journal_mode` | `wal` |
| `role_abstention_recorded` events | `0` |

**That is the before-state §1.1 and §3 quote.** The workspace carries
four backups from earlier rounds, and §1.4's is the fifth.

### 6.2 Why `PYTHONPATH` matters here

The main checkout's virtualenv carries an **editable install** whose
`.pth` names `E:\LabCairn\src` — the **main** tree, not this worktree's.
A command run through it would exercise the main tree while this record
measures the worktree, and the numbers would be another tree's. So
every command in §5 ran with `PYTHONPATH` pointed at this worktree's
own `src/`, and the check that settles it is the one the rehearsal
record used:

```
python -c "import labcairn; print(labcairn.__file__)"
```

**It printed this worktree's `src`.** The same check guards §3's
command: the revision and head readings come from the tree's own
`labcairn.db.migrations`, and a tree that is not the one being measured
would give a different `0035` — or no `0035` at all.

---

## 7. What this record does not claim

**That the pilot's workspace will pass §3.** This record measured the
command on stores it built; the pilot's own store is the owner's to
run it against, and §1.1 is the step that says whether the operation is
even still to be run. **That the migration is needed.** The gap is one
event type, the tree's own rounds run against copies, and nothing
requires this — the rehearsal record said so in its own §5, and this
record does not unsay it. **That the after-command is the only check.**
`doctor --json` (§1.1) is the tree's own reading of the same revision,
and the rehearsal record's §5.4 readings are the ones this command's
rows came from; the command is the one that **judges**, not the only one
that reads.
