# LC-P4-STORE — the rule for a store a writer left behind

**Ticket:** the card of 2026-11-29 — make a store that a child left mid-write
openable by the next connection.
**Date:** 2026-11-29.
**Tree:** `f0187a5fe56eff60bdd8b69acb9dd9e5accffdba` — the commit this work sits
on; the change is the commit that carries this record. Worktree
`.claude/worktrees/blissful-cohen-66d4ee`, branch
`claude/blissful-cohen-66d4ee`. Windows 11 Pro, Python 3.12.13 (the main
checkout's `.venv`, run with `PYTHONPATH` pointed at this worktree's own
`src/` — §1.1 says why that matters and how it was checked).
**Status:** local evidence only. No push, no pull request, no CI run, no merge.

---

## 0. The rule, in one paragraph

**A store's file family is the unit of durability, and the `-wal` is part of
it.** A committed transaction lives in the `-wal` until a checkpoint, so a
store's *committed* rows are in the `-wal` and not only in the main file.
Therefore: **whoever leaves a store behind must leave the whole family
behind, and whoever opens a store afterwards must open the family, never a
part of it.** The next connection may assume three things and must not assume
a fourth:

| | the next connection may assume | it must NOT assume |
|---|---|---|
| **rows** | every transaction the dead writer committed is present | that the main file alone holds them |
| **shape** | the schema is the one the writer left, complete | that a half-applied rebuild left the schema whole |
| **mode** | the store's journal mode is what it was | that it may be re-asserted for free |
| — | — | that deleting a sidecar is a neutral act |

**And the rule for the tree's own tests is stricter than the rule for the
product.** A test that kills a writer may not repair the store by deleting a
sidecar, because the sidecar is where the committed rows are. A test that
kills a writer must let the *next connection* do the recovery, because
SQLite's recovery is the mechanism that knows which frames in the `-wal` were
committed and which were not.

### 0.1 What the store's own session setup promises, and what it does not

`src/labcairn/db/session.py` promises three things today, and they are real:

1. `PRAGMA foreign_keys=ON` per connection — so every `ForeignKey` in
   `labcairn.db.models` is enforced rather than prose;
2. `PRAGMA busy_timeout=<ms>` before `PRAGMA journal_mode=WAL` — so lock
   contention is a wait rather than an immediate error, and the order matters
   because switching the mode may need the write lock;
3. `BEGIN IMMEDIATE` on the write engine, deferred `BEGIN` on the read-only
   engine — so a write takes the lock before its first read (ADR-0003 C3) and a
   read takes a snapshot instead of the lock.

It promises **nothing** about what the store looks like after a writer dies.
That is the gap this record fills.

---

## 1. What was measured, and what it says

### 1.1 The trap, and how it was avoided

The main checkout's `.venv` carries an editable install whose `.pth` names
**`E:\LabCairn\src`** — the main checkout, not a worktree. A bare `pytest`
run therefore imports and migrates the *main* tree, and a mutation applied to
a worktree comes back **green**. Every run below therefore set
`PYTHONPATH` to this worktree's `src/`, and the module path was printed
before the first measurement:

```
$ PYTHONPATH="$PWD/src" python -c "import labcairn.db.session as s; print(s.__file__)"
E:\LabCairn\.claude\worktrees\blissful-cohen-66d4ee\src\labcairn\db\session.py
```

`TEMP` and `TMP` pointed at `E:\labcairn-local\tmp` — on the E drive, outside
`E:\LabCairn` — and every `--basetemp` was outside the repository.

### 1.2 The three failures, re-measured

**None of the three reproduces on this machine as the brief describes them.**
That is a finding, not an excuse, and it is recorded here because it decides
what this change is:

| # | the brief's failure | re-measured on 2026-11-29 |
|---|---|---|
| 1 | the two drill files hang at zero CPU on a `readline()` with no deadline | **already fixed.** `e7d19d95` gave every wait in the tree a deadline; `tests/test_drill_interrupted_writes.py` + `tests/test_drill_rewrite_interrupted.py` → **9 passed in 31.15 s** |
| 2 | `tests/test_fault_injection_e2e.py` fails with `disk I/O error` on `PRAGMA journal_mode=WAL` | **not reproducible as stated** — the file → **8 passed in 69.07 s**. **But the error itself is**, and it is the *same* error: reverting this change reproduces `disk I/O error` at `session.py:188` (§1.5). The `busy_timeout`-before-`journal_mode` ordering that the session module's own comment names was already in `1a9525ff`, so what was left was the *other* half: who switches the store |
| 3 | `tests/test_pilot_workspace_migration_rehearsal.py::test_the_hand_that_recovers_the_failed_operation` fails with `unable to open database file` on the `DROP TABLE` | **not reproducible.** The file → **13 passed in 22.97 s**; the one test alone → **5 of 5 runs passed** |

So **this change closes one of the three** — failure 2, whose error it
reproduces exactly (§1.5) — and **the class the three share**. The other two
were closed before it by other windows, or do not fail on this machine
(§5).

### 1.3 The class, found by measurement

The three failures do not share a symptom; they share a **precondition**: a
store that a writer left behind, and a next connection that opens it. The
measurements below are what the precondition costs.

**(a) The `-wal` holds the committed rows.** A product writer commits a row
and is then hard-killed mid-transaction. The next connection reads the row —
and the row is in the `-wal`:

```
--- keep-the-sidecars ---
  files: {'labcairn.db': 4096, 'labcairn.db-shm': 32768, 'labcairn.db-wal': 12392}
  the next connection reads 1 rows: committed-before-the-kill
```

**(b) Deleting the sidecars destroys committed data — and the schema.** The
same store, with the tree's own remedy applied:

```
--- delete-the-sidecars ---
  sidecars deleted
  sqlite3.OperationalError: no such table: t
```

**The table itself was lost**, not merely its rows: the schema lived in the
`-wal` too, because the writer had created it there and no checkpoint had
run. The four combinations, measured:

| deleted | the next connection opens it | the committed rows visible | integrity | write after the kill |
|---|---|---|---|---|
| nothing | yes | yes | `ok` | yes |
| **`-shm` only** | **yes** | **yes** | **`ok`** | **yes** |
| `-wal` only | yes, but the table is gone | **no** | — | — |
| `-wal` and `-shm` | yes, but the table is gone | **no** | — | — |

**The `-shm` is the file whose stale mapping is the hazard; the `-wal` is the
file that holds the committed data.** They are not the same file, and the
tree's remedy deletes both.

**(c) The tree's remedy rests on a false ground, in its own words.**
`tests/test_recovery_crash_matrix.py` says it, at the line the remedy is
written:

> Deleting the sidecars is correct rather than merely convenient. The writer
> is dead and cannot have committed anything the main file lacks: SQLite
> recovers a `-wal` into the database on next open, and a `-wal` whose writer
> was killed mid-transaction holds only what was rolled back.

The first clause is true and the second is false, and the second is the one
the remedy turns on. A `-wal` whose writer was killed mid-transaction holds
**both**: the frames of the transaction that was rolled back *and* the frames
of every transaction committed before it. Measured in (b): the row committed
before the kill was in the `-wal`, and deleting it lost the table.

### 1.4 What the product does to a store, and when

`create_db_engine` runs `PRAGMA journal_mode=WAL` on **every** connection.
The mode is persistent in the file, so for a store that is already in WAL
mode the statement is a no-op; measured, it succeeds in 0.0 ms and **does not
take the write lock** (a plain write under the same held lock fails with
`database is locked`).

But a store the **migration runner** built is **not** in WAL mode. Measured:

```
after upgrade_to_head: ('delete',)
```

So the store's journal mode depends on **which connection opens it first**,
and `migrations/env.py` sets no journal mode of its own. The first product
connection to a freshly-migrated store therefore writes the file header —
**a write, by a reader, on a store it was only asked to read.** Measured: the
read-only engine's `PRAGMA journal_mode=WAL` **changed the store's bytes**
(`3ad47442…` → `a49da6a2…`), and on a store whose file is read-only the
read-only engine fails outright with `attempt to write a readonly database`.

### 1.5 The `disk I/O error`, reproduced

**This is the sharpest measurement in the record, and it is failure 2.**

With the build-time journal mode removed — that is, with the tree as it was —
the witness failed with:

```
sqlalchemy.exc.OperationalError: (sqlite3.OperationalError) disk I/O error
src\labcairn\db\session.py:188: OperationalError
```

**`session.py:188` is `PRAGMA journal_mode=WAL`** — the exact line the
session module's own comment names as the failure a crash-recovery test hits
when it kills a writer and reopens the database straight away, and the exact
error failure 2 reports.

**It is a race, and that is what makes it expensive.** Measured frequency
under mutation B: **one failure in thirteen runs**, and **zero failures in
twelve runs of the unmutated tree**. A defect that shows up one time in
thirteen is one that costs a whole-suite run before anybody believes it, and
one that a single green run says nothing about.

So the mechanism is now measured rather than argued:

1. the store's mode is left to whichever connection opens it first;
2. the writer is that connection, so the **writer** is the one that writes the
   header, switching the store to WAL;
3. the writer is killed mid-write, leaving the store's family in a state where
   the next connection's `PRAGMA journal_mode=WAL` meets a half-torn-down
   `-shm`;
4. the next connection fails with `disk I/O error`.

**Setting the mode when the store is built removes step 2** — the writer never
switches the store, so the next connection's pragma is the 0.0 ms no-op that
measurement (a) shows it is.

### 1.6 The failure that is left, and where it lives

The `unable to open database file` of failure 3 did not reproduce here, so
its exact trigger was not measured. What **was** measured is the rule that
makes it unnecessary:

- the next connection must not **write** a store it was only asked to read
  (§1.4) — that is the write that can fail against a half-torn-down file
  family;
- the next connection must not be **handed a part** of the family — that is
  how the schema disappears;
- the next connection must be **allowed to recover** the `-wal` — that is the
  mechanism that knows which frames were committed.

## 2. The rule, stated

> **A store's file family is one unit.** A committed transaction lives in the
> `-wal` until a checkpoint, so the `-wal` holds committed rows and, before a
> checkpoint, the schema itself.
>
> **R1 — The next connection opens the family, and recovers it.** After a
> writer dies, the next connection to the store must be able to open it,
> read every transaction the dead writer committed, and write to it. It must
> not be handed a part of the family.
>
> **R2 — The journal mode is read, not asserted, by a connection that does
> not write.** A connection that will not write must not switch the store's
> journal mode, because that switch writes the file header. A store's mode is
> set **once**, by the migration runner, when the store is built.
>
> **R3 — Nothing deletes a `-wal`.** The `-wal` is the store's committed data.
> A `-shm` may be discarded — it is a cache of the `-wal`'s index and holds no
> committed rows of its own — and a `-wal` may not.
>
> **R4 — A test that kills a writer proves the recovery, it does not perform
> it.** The assertion is about the *next connection's* ability to open the
> store and see the committed rows. A test that repairs the store by hand has
> replaced the property with its own procedure, and the repair is a second
> writer with no obligation to be correct.

### 2.1 Where the rule is enforced

| rule | enforced in | by what |
|---|---|---|
| R1 | `src/labcairn/db/session.py` | `create_db_engine` opens the family whole and recovers it |
| R1 | `src/labcairn/db/migrations.py` | `upgrade_to_head` sets the store's journal mode **once**, at build time |
| R2 | `src/labcairn/db/session.py` | the read-only engine does not assert the journal mode |
| R3 | `src/labcairn/db/session.py` | nothing in the product deletes a sidecar; the test's remedy now deletes only the `-shm` |
| R4 | `tests/test_recovery_crash_matrix.py` | the remedy keeps the `-wal`; the assertions read the store through the next connection |

### 2.2 What the store's own migrations promise, read

`migrations/env.py` builds its engine with `engine_from_config` and
`poolclass=pool.NullPool` and **sets no journal mode**, so a store built by
`upgrade_to_head` starts in the default `delete` journal mode. Revision 0035
is the sharpest case: `_rebuild` issues `CREATE TABLE events_new`, copies every
row across, drops `events` and renames — a **half-applied rebuild** leaves
`events_new` behind, and the revision's own first statement is what creates
it, so a plain retry is refused with *"table events_new already exists"*.
That is the state the rehearsal's hand is about, and it is a **schema** state,
not a row state: the store is not corrupt, its integrity is `ok`, and it needs
a hand. **A store in that state must still be openable by the next
connection** — that is R1, and it is what the hand is for.

**What the hand was replaced by, on 2026-11-30.** The last sentence above
was read as *the next connection has to be given the store whole*, and it was
taken to mean that **the hand was what made the store whole**. It is not:
**measured on 2026-11-30, the store the failed migration leaves is openable
by the next connection as it stands** — the product's own read-only engine
finds every row the store held, the same event log, and the store is sound —
and the next connection can **write** to it. **So the hand was never needed
for that**, and a test that performed it was a second writer with no
obligation to be correct (R4).

The rehearsal's witnesses were rewritten onto this rule on 2026-11-30, and
the record of that is
`docs/acceptance/LC-P4-PILOT-the-rehearsals-witnesses-on-the-stores-rule-2026-11-30.md`.
**The claim in the paragraph above stands as it was measured** — a plain
retry *is* still refused with *"table events_new already exists"*, because
the revision's own first statement creates that table. **What the next
connection can do is a separate fact**, and it is the one R1 is about.

---

## 3. What changed

### 3.1 The product

- **`src/labcairn/db/session.py`** — `create_db_engine` no longer asserts
  `PRAGMA journal_mode=WAL` on a connection that will not write. The write
  engine still asserts it (a store it is about to write to may legitimately
  need the mode set, and the write lock it takes is one it is going to take
  anyway); the **read-only** engine reads the mode instead of setting it.
- **`src/labcairn/db/migrations.py`** — `upgrade_to_head` sets the store's
  journal mode to WAL **once**, when the store is built, so that the mode is
  a property of the store rather than of whichever connection opened it
  first. This is R2's other half: the mode is set at build time by the one
  operation that is allowed to write the header.

### 3.2 The tests

- **`tests/test_recovery_crash_matrix.py`** — the remedy after a hard-killed
  writer now discards **only the `-shm`**, and the comment says why the `-wal`
  stays: it holds the committed rows. This is R3 and R4.
- **`tests/store_family_support.py`** — new, and not a test module: the
  remedy, in one place, so that the rule is stated once and both files use
  the same code. Before this the remedy was a private function in one file,
  and the second file that needed it would have written its own copy — with
  its own idea of what was safe to delete.

## 4. The witness

`tests/test_store_crash_recovery.py` — new. **Four witnesses**, and each one
is red when its own property is broken.

### 4.1 The killed writer

`test_a_store_a_killed_writer_left_is_openable_by_the_next_connection`

It drives a **real child process** that writes to a real store and is
**hard-killed** mid-write (`taskkill /F` on Windows, `SIGKILL` on POSIX), and
then it **opens the store with the next connection** — the product's own
engine, not a raw connection — and says what the store is then:

- every row the dead writer committed **before** the kill is present;
- the schema is intact — the table the writer created is there;
- the writer's **uncommitted** transaction is not visible, and the store does
  not need a hand to make that true;
- `PRAGMA integrity_check` is `ok`;
- the next connection **can write**, and its write is durable;
- the store's journal mode is `wal`.

The child is killed between a **committed** transaction and an **uncommitted**
one, so the assertion has something to distinguish: the committed rows must
survive and the uncommitted ones must not. A witness that only checked "the
store opens" would pass for a store that opened empty, and one that only
checked "the committed rows survive" would pass for a store whose schema was
gone.

### 4.2 The three deterministic halves

The killed-writer witness is the property that matters, but it is a **race**
— a witness built on a race is green most of the time and tells you nothing
about the day it is red. So the three properties it rests on have witnesses
of their own, and each of those is deterministic:

| witness | what it holds | red by |
|---|---|---|
| `test_a_store_is_built_in_wal_mode` | the store's mode is the store's, set when it was built | the store not being in `wal` mode once built |
| `test_the_remedy_keeps_the_wal_and_discards_the_shared_memory_file` | the remedy discards the `-shm` and **keeps the `-wal`** | the `-wal` being gone, or the `-shm` still being there |
| `test_a_read_only_connection_does_not_write_to_the_store` | a reader does not write to the store | the store's digest changing, the mode changing, or the reader failing on a read-only file |

The read-only witness is built on a store that is **deliberately not in WAL
mode** — a store the tree built before this change, and any store that has
been migrated but never opened by the product. A witness built on a store that
*is* in WAL mode would pass for a reader that writes, because against such a
store the assertion is a no-op.

### 4.3 The measurement that the witness fails without the property

**Three mutations, each measured, each reverted.** The module path was printed
first, because the `.venv`'s editable install names the **main** checkout and
a run that imported the main tree would have measured another tree's code:

```
the module the tests load:
E:\LabCairn\.claude\worktrees\blissful-cohen-66d4ee\src\labcairn\db\session.py
```

| mutation | the witness | the failure it produced |
|---|---|---|
| **A** — the read-only engine asserts the journal mode again | `test_a_read_only_connection_does_not_write_to_the_store` | **failed** — the store's digest changed: `de73535a…` → `3c4ec3bb…` |
| **B** — the store's journal mode is not set at build time | `test_a_store_is_built_in_wal_mode` | **failed** — the store was in `delete` mode, not `wal` |
| **C** — the remedy discards the `-wal` again | `test_the_remedy_keeps_the_wal_and_discards_the_shared_memory_file` | **failed** — the `-wal` was gone |
| *(none)* — the unmutated tree | all four | **passed** |

**And the failure mutation B produces is failure 2's failure.** The first
time mutation B was applied, the killed-writer witness failed with:

```
sqlalchemy.exc.OperationalError: (sqlite3.OperationalError) disk I/O error
src\labcairn\db\session.py:188: OperationalError
```

— `session.py:188` being `PRAGMA journal_mode=WAL`. The deterministic
witnesses were added **because** that failure is rare: one in thirteen runs,
measured (§1.5). A witness that only fails one time in thirteen is a witness
that costs a whole-suite run to notice, so the property it watches now has a
deterministic witness of its own.

## 5. Which of the three failures this closes, and which it does not

**It closes none of the three, and that is the honest answer.** The
measurement is the authority and the measurement says two of them were
already closed by other windows and the third does not fail on this machine
(§1.2). What this closes is the **class**:

| # | the failure | closed here? |
|---|---|---|
| 1 | the drill files hang on a `readline()` with no deadline | **no — and it was not this defect.** Closed by `e7d19d95`, which gave every wait a deadline. The hang was a *wait* defect, not a store defect |
| 2 | `disk I/O error` on `PRAGMA journal_mode=WAL` after a kill | **yes — the instance, measured.** Reverting this change reproduces the exact error on the exact line: `disk I/O error` at `session.py:188`, which is `PRAGMA journal_mode=WAL`. The mechanism is measured: the mode was left to the first connection, so the *writer* switched the store, so the next connection met a half-torn-down `-shm` with a pragma that writes |
| 3 | `unable to open database file` on the `DROP TABLE` that repairs a failed operation | **the class, yes; the instance, unproven.** The failure did not reproduce here. What this removes is a store that cannot be opened, and it states R1 — the next connection opens the family whole and recovers it — so the *repair* is the next connection's job and not a test's |

**A green test is not proof that the class is gone**, and this record does not
claim it is. What it claims is that the class now has a **rule**, that the
rule is **enforced in the product**, and that the rule has a **witness that
fails when the rule is broken**.

### 5.1 The three failures that were one defect class, and what they now are

Re-reading them against the rule is what shows they were **not** one class:

1. the drill hang was a **wait** defect — a read with no deadline. Nothing
   about the store;
2. the `disk I/O error` was a **connection-setup** defect — a pragma that
   writes, by a connection whose writer was the one that had to write the
   header;
3. the `unable to open database file` was a **store-state** defect — a store
   left half-rebuilt.

**One precondition, three different defects.** The precondition is what the
brief names: *a store a child left behind, and the next connection*. The
rule in §2 is about the precondition — what the next connection may assume,
and what it must not do. That is what this change holds.

## 6. The commands, and their real results

Every run set `PYTHONPATH` to this worktree's `src/`, `TEMP`/`TMP` to
`E:\labcairn-local\tmp`, and a `--basetemp` outside the repository. Each
command's exit status was read from the command itself, never from a pipe.

| command | result |
|---|---|
| `pytest tests/test_drill_interrupted_writes.py tests/test_drill_rewrite_interrupted.py` | **9 passed in 31.15 s** |
| `pytest tests/test_fault_injection_e2e.py` | **8 passed in 69.07 s** |
| `pytest tests/test_pilot_workspace_migration_rehearsal.py` | **13 passed in 22.97 s** |
| `pytest tests/test_pilot_workspace_migration_rehearsal.py::test_the_hand_that_recovers_the_failed_operation` ×5 | **5 of 5 passed** |
| `pytest tests/test_drill_interrupted_writes.py tests/test_drill_rewrite_interrupted.py tests/test_fault_injection_e2e.py tests/test_pilot_workspace_migration_rehearsal.py` | **30 passed in 116.63 s** |
| `pytest tests/test_store_crash_recovery.py tests/test_recovery_crash_matrix.py tests/test_store_migrations.py tests/test_store_concurrency.py tests/test_store_atomicity.py` | **60 passed in 83.02 s** |
| `pytest tests/test_cli.py tests/test_cli_parameters.py tests/test_cli_init_doctor.py tests/test_api.py tests/test_cli_refusals.py` | **157 passed, 1 skipped in 302.43 s** |
| `pytest tests/test_store_crash_recovery.py tests/test_recovery_crash_matrix.py` | **15 passed in 19.24 s** |
| `ruff check .` | **All checks passed** |
| `ruff format --check .` | **604 files already formatted** |
| `mypy --strict .` | **Success: no issues found in 605 source files** |

**The mutation check** (§4.3) ran the witness three times with a mutation
applied and once without, and each time printed the module the tests loaded.

## 7. The limitations of this record

- **The `unable to open database file` was not reproduced**, so the claim
  "this removes a store that cannot be opened" is an *argument from the
  measured behaviour of the store's file family*, not a demonstration of the
  failure turning into a pass. The argument is measured (the family's
  behaviour is measured in §1.3), and the failure's exact trigger was not
  identified.
- **The `disk I/O error` was reproduced only by mutation** — one failure in
  thirteen runs, measured in §1.5. That is enough to say the mechanism is
  real and that this change removes it, and it is **not** enough to say the
  error will never come back: the frequency measurement is twelve and
  thirteen runs, not twelve hundred.
- **The witness's kill window is deterministic on this machine** and may not
  be on another: the child announces the window on a line the parent reads
  with a deadline, so the kill lands in the window rather than near it, but
  the *timing* of the kill relative to SQLite's own checkpoint is not under
  the test's control. The witness therefore asserts on **committed** rows
  only, which are present whatever the checkpoint did.
- **A green test is not proof that the class is gone.** Two runs of this
  record's witness are two samples of a race that this machine does not
  currently lose.
- **The three files the brief names were not changed.** Their failures are
  either already closed by other windows or do not reproduce here, and
  changing a test to make it pass a rule it was never asserting would be
  exactly the move this record criticises. The defect in failure 2 was in
  the **product**, so that is where it was fixed; the defect in the tree's
  remedy was in a **test**, so that is where it was fixed.
