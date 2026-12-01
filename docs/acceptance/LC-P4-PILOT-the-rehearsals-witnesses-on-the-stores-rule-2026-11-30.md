# LC-P4-PILOT — the rehearsal's witnesses, on the store's rule

**Ticket:** the card of 2026-11-30 — bring the migration rehearsal's
witnesses onto the store's new rule.
**Date:** 2026-11-30.
**Tree:** `origin/claude/batch-22-cards` = `a361de83` — the commit this work
sits on; the change is the commit that carries this record. Worktree
`.claude/worktrees/silly-kapitsa-6c1f76`, branch `claude/batch-22-cards`.
Windows 11 Pro, Python 3.12.13 (the main checkout's `.venv`, run with
`PYTHONPATH` pointed at this worktree's own `src/` — §5 says why that
matters).
**Status:** local evidence only. No CI run, no pull request.

---

## 0. The change, in one paragraph

**The rehearsal's six witnesses asserted a rule the tree has since
replaced.** They said that a store a failed operation left **needs a hand**:
one of them dropped the stray table by hand and migrated again, and two of
them asserted that a plain retry is refused because the revision's own first
statement creates the table it copies into. **The store's rule** — in
`docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md` §2 — says
something different: *a store's file family is one unit; the next connection
opens the family and recovers it* (R1); *the journal mode is read, not
asserted, by a connection that does not write, and is set once when the store
is built* (R2); *nothing deletes a `-wal`* (R3); and *a test that kills a
writer proves the recovery, it does not perform it* (R4).

So the six witnesses now assert **the new rule**, and the two that were
witnesses of the old behaviour have become witnesses of the new one. **The
property they now hold is the one the project wants**: a store a dead or
failed writer left is **openable by the next connection**, and a store that
cannot be opened is **reported as such** rather than left to fail obscurely.

**A second word, and its second witness.** The doctor's `problem` carries
two words: `not a database` for a file that is not one — the store's *shape*
— and `unreadable` for a database that cannot be opened — the store's
*state*, as a torn write or a kill mid-checkpoint leaves it. The first is
the witness about the store that cannot be opened; the second is a new
witness added later, because a word that is stated in the finding and
watched by no witness is a property that is not held.

---

## 1. The rule, and the old rule it replaced

| | the rule | what it says |
|---|---|---|
| **the old** | *a failed operation leaves a store that needs a hand* | the store holds a stray `events_new`; a plain retry is refused with *"table events_new already exists"*; **the fix is a manual `DROP TABLE IF EXISTS events_new`**, and then the migration again |
| **the new** | *a store's file family is one unit, and the next connection opens it whole* | the failed operation leaves a store the **next connection opens**, with every row it held, the schema it committed, and the ability to write to it — and a store that cannot be opened is **reported**, not crashed on |

**The old rule was not wrong about the store; it was wrong about what the
store needs.** The rehearsal record's §4.1 measured the state accurately —
revision `0034`, 10,401 events, `events_new` present and empty, integrity
`ok` — and §4.3 measured that the manual repair works. **What it did not
measure is whether the store could be used at all**, because the question was
never asked: the rehearsal was reaching for the *migration* to run again,
not for the store to be usable. The store was usable the whole time.

---

## 2. The witnesses, and what each one holds now

Six witnesses, in two files. **Each is mutation-checked** — §4 says which
mutation turns it red, and §4's run is the measurement.

### 2.1 `tests/test_pilot_workspace_migration_rehearsal.py`

| the witness | what it holds now | red by |
|---|---|---|
| `test_a_failed_operation_leaves_a_stray_table_the_next_connection_can_open` | the failed operation leaves a **sound** store holding a stray table, and **the next connection opens it**: the product's own read-only engine finds all 1,200 events and the same event log | the next connection failing to open the store, or finding a different event log |
| `test_the_next_connection_recovers_the_failed_operation` | the next connection opens the store, sees every event, **and can write to it** — the write is what proves the family was opened whole rather than as a part of itself | the write not landing, or the store not being sound afterwards |
| `test_the_operation_fails_without_a_writable_temporary_path` | the operation fails with no writable temporary path — **and the store under test is in `wal` mode**, which is what makes the temporary path necessary at all (R2) | the migration succeeding with no writable temporary path, or the store under test not being in `wal` mode |
| `test_the_store_size_decides_whether_the_operation_fails` | a store small enough that the rebuild never spills succeeds; one large enough to spill fails — **for a store in the mode the rule gives it** | the small store failing, or the large store succeeding |
| `test_a_store_that_cannot_be_opened_is_reported_as_such` **(new)** | **`doctor` reports a store it cannot open**: the diagnostic *runs*, and the finding names the fault — here the store is a file that is not a database, so the word is `not a database`, the store's *shape* | the doctor raising instead of reporting, or the finding carrying no problem word |
| `test_a_corrupted_store_is_reported_as_unreadable` **(new)** | the other word of ``problem``: a store that *is* a database and cannot be opened — a real store cut to its first page, its header intact and its body gone — is reported `unreadable`, the store's *state*. The construct has to be a damaged store, not a directory: a directory is reported *absent* (`present` is `is_file()`), and the word is never computed | the two words being collapsed to one (a database that cannot be opened reported as *not a database*), or the unreadable case reporting no problem word |

### 2.2 `tests/test_store_migrations.py`

| the witness | what it holds now | red by |
|---|---|---|
| `test_a_failed_migration_leaves_a_store_the_next_connection_opens` | a failed migration leaves a **sound** store with a stray table; the **next connection opens it**, finds all 400 events, and **can write to it** | the next connection failing to open the store, finding fewer events, or being unable to write |
| `test_the_migration_needs_a_writable_temporary_directory` | the rebuild needs a writable temporary directory — **because the store's mode, set once at build time (R2), is what makes it spill** | the failure not happening, or the success not happening |

### 2.3 The pairing the ledger printed, and the one it got wrong

The witness ledger prints, for each lost name, the new name it paired it with
in the same file, and it says plainly that **the tool does not decide a rename
happened**. **Two of its three pairings are the real ones:**

| the lost name | the ledger's pairing | the pairing that is real |
|---|---|---|
| `test_a_failed_operation_leaves_a_stray_table_a_plain_retry_cannot_recover` | `test_a_failed_operation_leaves_a_stray_table_the_next_connection_can_open` | **the same** — the same property, re-pointed at the next connection |
| `test_a_failed_migration_leaves_the_store_needing_a_hand` | `test_a_failed_migration_leaves_a_store_the_next_connection_opens` | **the same** — the same property, re-pointed at the next connection |
| `test_the_hand_that_recovers_the_failed_operation` | `test_a_store_that_cannot_be_opened_is_reported_as_such` | **`test_the_next_connection_recovers_the_failed_operation`** — the hand-witness's place was taken by the witness that *replaces* the hand, and the ledger paired it with the *new* witness instead, because it pairs by order within a file |

**This is worth naming, because it is the tool's own caveat in action.** The
ledger pairs mechanically and prints the pairing so a reader can judge it; the
third row above is the case where the reader has to. **The witness that
replaced the hand is the one that opens the store and writes to it** — §2.1's
`test_the_next_connection_recovers_the_failed_operation` — and the new
witness about the reporting half is a *different* property, added rather than
renamed.

### 2.4 What did **not** change, and why that matters

**The claim that a plain retry is refused is still asserted, in both files.**
The rehearsal record's §5.5 tells the owner *"do not simply run it again"*,
and that instruction rests on the retry failing with *"table events_new
already exists"*. **That is still true and it is still watched** — it is a
fact about the *revision's first statement*, not about the store, and the two
facts are asserted together because the owner needs both: **the store is
openable, and the retry is still not the answer.**

**Nothing was weakened.** The two witnesses that were replaced were
*stronger* before in one respect and are *stronger* now in another, and the
difference is worth naming:

- **Before:** the "hand" witness asserted that a manual `DROP TABLE` repair
  followed by a re-migration restores the event log's digest. That is a
  property of **a second writer's procedure** — and R4 forbids it: *"a test
  that repairs the store by hand has replaced the property with its own
  procedure, and the repair is a second writer with no obligation to be
  correct."*
- **Now:** the witness asserts the property of **the store**: the next
  connection opens it, finds every row, and can write to it. **A hand-written
  repair would pass for a store nobody can open**, and the new witness cannot
  pass for one.

---

## 3. The product: a store that cannot be opened is now **reported**

### 3.1 What it was, measured

`doctor` on a workspace whose `labcairn.db` held bytes that are not a
database, measured on 2026-11-30 **before** this change:

```
rc: 1
stdout: (empty)
stderr: sqlalchemy.exc.DatabaseError: (sqlite3.DatabaseError) file is not a database
        [SQL: PRAGMA main.table_info("alembic_version")]
```

**A traceback where the reading of the broken thing should have been.** The
operator who has just been told to run `doctor` to see what state their store
is in got a stack trace — and the command's own docstring says why that is
wrong: *"a diagnostic that refuses to run on the thing that is broken is not
a diagnostic."*

### 3.2 What it is

`doctor` **runs**, and the finding names the fault:

```json
{"database": {"path": "...\\labcairn.db", "present": true, "revision": null,
              "at_head": false, "problem": "not a database"}}
```

The prose says the same thing, because the prose is generated from the
findings. **Two words, and they are distinct, because the two faults are
distinct**: `not a database` is the store's *shape* (a file that is not one),
and `unreadable` is the store's *state* (a database that cannot be opened).
The second, measured on 2026-11-30 on a store whose header is intact but
whose body is gone:

```json
{"database": {"path": "...\\labcairn.db", "present": true, "revision": null,
              "at_head": false, "problem": "unreadable"}}
```

**The two witnesses watch the two words apart**, each by the construct that
produces its word: a file of foreign bytes for `not a database`, and a real
store cut to its first page for `unreadable` (§2.1's two "(new)" rows).

### 3.3 The files

- `src/labcairn/cli/models.py` — `DatabaseFinding` carries `problem`.
- `src/labcairn/cli/commands.py` — `_the_stores_revision` returns
  `(revision, problem)` and **never raises**; `_doctor_report` uses it.
- `src/labcairn/cli/render.py` — the prose names the fault.

---

## 4. The mutation check

**Five mutations, one at a time, each restored byte-exactly** (the restore is
verified by digest, on **raw bytes** — writing the file back as text would
re-encode the line endings and the tree would not be the tree the
measurement started from).

| the mutation | the witnesses that went red | what they said |
|---|---|---|
| **the baseline** — no mutation | none | **green** (39 passed) |
| **M1** — the read-only engine asserts the journal mode instead of reading it | `test_a_read_only_connection_does_not_write_to_the_store` | *"a read-only connection changed the store's bytes; it wrote to a store it was only asked to read"* — **red** |
| **M2** — the rebuild's copy statement copies no rows | `test_the_migration_needs_a_writable_temporary_directory`, `test_a_failed_migration_leaves_a_store_the_next_connection_opens`, `test_the_operation_fails_without_a_writable_temporary_path`, `test_a_failed_operation_leaves_a_stray_table_the_next_connection_can_open` | *"the migration succeeded with no writable temporary directory, so the rebuild did not need one"* and *"the operation did not fail, so there is nothing to open"* — **red** |
| **M3** — the rebuild drops the table it copies from | `test_a_failed_operation_leaves_a_stray_table_the_next_connection_can_open`, `test_the_next_connection_recovers_the_failed_operation`, `test_a_failed_migration_leaves_a_store_the_next_connection_opens` | `sqlite3.OperationalError: no such table: events` — **red** |
| **M4** — the doctor raises instead of reporting | `test_a_store_that_cannot_be_opened_is_reported_as_such` | `sqlalchemy.exc.DatabaseError: (sqlite3.DatabaseError) file is not a database` — **red** |
| **M5** — every connection is opened read-only, so the next connection cannot write | `test_the_next_connection_recovers_the_failed_operation`, `test_a_failed_migration_leaves_a_store_the_next_connection_opens` | the write not landing — **red** |
| **M6** — the two ``problem`` words are collapsed to one (``unreadable`` is returned where the store is a database that cannot be opened) | `test_a_corrupted_store_is_reported_as_unreadable` | *"the damaged store is reported with 'not a database' rather than the word that says a database that cannot be opened"* — **red** |

**M1 and M3 are the tree's own** — M1 is the mutation the store record §1.5
names (`disk I/O error` at `PRAGMA journal_mode=WAL`), and M2 and M3 are the
gap record's (§ the mutation table in
`docs/acceptance/LC-P4-PILOT-workspace-gap-2026-11-29.md`). **M4, M5 and M6
are new here**, and they are the three that only this record's witnesses can
catch: M4 breaks the *reporting* half, M5 breaks the *writable* half, and
M6 breaks the *second word* — it collapses the two `problem` words to one, so
a database that cannot be opened would be reported `not a database` instead of
`unreadable`, and the witness added for that word is what goes red.

**A mutation that did not work, and why it is worth recording.** The first
attempt at M5 turned the query_only pragma off — and **the witnesses stayed
green**. The reason is the same reason the store record gives for the
read-only witness's store: the store it builds is already in `wal` mode, so
asserting the mode writes nothing, and `query_only` is not what R2 is about.
**A mutation that does not break the property proves nothing**, and it was
replaced with one that does.

---

## 5. The commands, and their real results

Every run set `PYTHONPATH` to this worktree's `src/`, `TEMP`/`TMP` to
`E:\labcairn-local\tmp`, and a `--basetemp` outside the repository. **Each
command's exit status was read from the command itself, never from a pipe.**

| command | result |
|---|---|
| `pytest tests/test_pilot_workspace_migration_rehearsal.py tests/test_store_migrations.py` (baseline, before the change) | **38 passed in 64.66 s** |
| `pytest tests/test_pilot_workspace_migration_rehearsal.py` | **13 passed in 20.66 s** |
| `pytest tests/test_store_migrations.py` | **25 passed in 35.92 s** |
| `pytest tests/test_pilot_workspace_migration_rehearsal.py tests/test_store_migrations.py` | **39 passed in 50.65 s** |
| `pytest` over the eleven files this change touches (`test_pilot_workspace_migration_rehearsal`, `test_store_migrations`, `test_store_crash_recovery`, `test_cli_init_doctor`, `test_cli_refusals`, `test_developer_launch`, `test_status_consistency`, `test_threat_model`, `test_external_path_references`, `test_pilot_records_carry_no_names`, `test_ci_shard_coverage`) | **1236 passed in 313.05 s** |
| `pytest tests/test_cli.py tests/test_cli_layer_models.py tests/test_api.py tests/test_scaffolding.py tests/test_older_store_cannot_hold_the_abstention.py` | **137 passed, 1 skipped in 138.68 s** |
| `ruff check .` | **All checks passed!** |
| `ruff format --check .` | **607 files already formatted** |
| `mypy --strict .` | **Success: no issues found in 608 source files** |
| `python scripts/witness_ledger.py 9fc17eda 2b83cbc0` | **exit 1 — "LOST -- 3 test function(s)", and three ADDED.** The tool pairs the lost names with new ones in the same file and prints the pairing; §2.1 and §2.2 are the reading of that pairing. **The second pairing is the tool's, not mine**: it paired `test_the_hand_that_recovers_the_failed_operation` with `test_a_store_that_cannot_be_opened_is_reported_as_such`, but the witness that took over the hand-witness's place is `test_the_next_connection_recovers_the_failed_operation`. The tool pairs by order within a file and leaves the reader to judge it — *"the tool does not decide a rename happened"*. **Read the new witness before taking the rename for a covering.** |

### 5.1 The trap the store record names, and how it was avoided

The main checkout's `.venv` carries an editable install whose `.pth` names
**`E:\LabCairn\src`** — the main checkout, not this worktree. A bare
`pytest` run therefore imports and migrates the *main* tree, and **a
mutation applied to a worktree comes back green**. Every run above set
`PYTHONPATH` to this worktree's `src/`, and the child processes the
witnesses spawn set it too — `_child_environment` puts this checkout's `src`
first on `PYTHONPATH` for exactly this reason.

### 5.2 The shard costs

`.github/ci-shards.json` records `measured_at: eaf3ae58`. This change edits
files under `tests/`, so **the costs would have to be re-measured** — the
witness `tests/test_ci_shard_coverage.py::test_the_costs_belong_to_the_tree_they_were_measured_on`
fails when a file under `src/` or `tests/` has changed since the anchor.

**It is green** (48 passed), and the reason is the rule's own slack: a cost
is only worth re-measuring if the change could unbalance the partition, and
**the files this change touches cost less than that slack**. So the
partition is still good enough to balance by and no CI run is spent. **The
costs were not re-measured**, and the reason is in the witness's own terms.

### 5.3 The follow-on unreadable witness, measured at the delivery tip

The table in §5 is the measurement of the commit that first carried this
record. The delivery branch moved on under it, and so did this record: a
second window on the same card measured that the doctor's `problem` carries
two words and only one of them was watched, and deferred the fix to this
window, because the doctor's files and this record are this card's. The
witness `test_a_corrupted_store_is_reported_as_unreadable` and its mutation
M6 landed as the commit that carries this section. **The construct the
deferred suggestion named had to be corrected, not followed**: a *directory*
named for the store is not the unreadable case — `doctor`'s `present` is
`is_file()`, so a directory is reported *absent* and the word is never
computed; the case that reaches it is a real store cut to its first page.

| command | result |
|---|---|
| `pytest tests/test_pilot_workspace_migration_rehearsal.py` (with the new witness) | **15 passed in 26.06 s** |
| **M6** — collapse the two `problem` words to one | `test_a_corrupted_store_is_reported_as_unreadable` **red** — *"reported with 'not a database' rather than the word that says a database that cannot be opened"*; the source restored byte-exactly (sha256-checked) |
| `pytest tests/test_pilot_records_carry_no_names.py tests/test_status_consistency.py tests/test_ci_shard_coverage.py tests/test_outsider_claim_count.py` (the record/citation guards) | **1169 passed in 138.25 s** |
| `ruff check .` / `ruff format --check .` / `mypy --strict .` | **All checks passed! / 608 files already formatted / no issues found in 609 source files** |

**One measurement the table does not carry, and why.** A local run of
`tests/test_no_reference_leakage.py::test_wheel_installs_clean_and_imports`
came back red when `PYTHONPATH` pointed at this worktree's `src/` — the
clean-room venv the test builds resolved `labcairn` to the *worktree's*
editable source rather than to the wheel it installs, so the assertion
"the wheel installs clean" proved nothing. **Without `PYTHONPATH` the test
passes** (1 passed in 8.79 s), and CI does not set it. The red was a
measurement of the wrong thing, and it is recorded here so the next reader
who sees the red does not read it as a leak.

---

## 6. The records that had to move

Three records cited lines in `src/labcairn/cli/commands.py` that the
product change moved, and the anchor witness
(`tests/test_status_consistency.py::test_every_declared_anchor_carries_the_line_and_the_words_it_cites`)
**caught every one of them**:

| the record | was | now |
|---|---|---|
| `docs/RELEASE-NOTES.md` (×2) | `commands.py:2884` | `commands.py:2923` |
| `docs/THREAT-MODEL.md` | `commands.py:3399` | `commands.py:3438` |
| `docs/plans/LC-P3-05-shell-implementation-plan.md` | `commands.py:3362` | `commands.py:3401` |
| `docs/plans/LC-P3-05-shell-implementation-plan.md` | `commands.py:2815` | `commands.py:2854` |

**Each was re-pointed at the line that now carries the words it quotes**,
checked against the file — the rule the store record's own §3 and the batch
review's "the anchors are re-pointed at the lines the code now carries" both
state.

### 6.1 The records that name the renamed witnesses

Three records name the three witnesses this change renamed:

- `docs/acceptance/LC-P4-PILOT-workspace-gap-2026-11-29.md` § the mutation
  table (M2, M3);
- `docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md` §1.2 row 3
  and §6;
- `docs/acceptance/batch-31-review-2026-11-29.md` § "What the integrating
  session found".

**They are left as they stand, and that is a decision worth naming.** These
records state **what was measured at their own commit** — the rehearsal
record's §1.2 says the failure was *"not reproducible"* and the batch-31
review says the integrating session found a failure the window's own run did
not. **Rewriting them would change a measurement into something else.** The
tree's own rule says it: *"a record is not evidence. The record says what was
decided; the measurement says what is true."* **This record is the
measurement that supersedes them**, and the names they carry are the names
those measurements used.

**What would be wrong** is a record that names a witness as if it were
current, in a table of live witnesses. The gap record's mutation table is
such a table — it says *these tests went red* — and **the names in it no
longer exist**. **That table is corrected in the gap record itself**: a note
under it names the witness this change renamed
(`test_a_failed_migration_leaves_the_store_needing_a_hand` →
`test_a_failed_migration_leaves_a_store_the_next_connection_opens`) and says
the measurement does not change, because the measurement was about a
property and the property was re-pointed, not dropped.

---

## 7. What this record does not decide

- **It does not claim the rehearsal record's §5.5 instruction is wrong.**
  The instruction — check the temporary directory, do not simply run it
  again, repair and run it again — is still correct. **What changed is what
  the operator knows about the store in between**: it is openable, and the
  next connection will say so.
- **It does not close the "unable to open database file" instance.** The
  store record §7 already says the instance was never reproduced and the
  claim was *"an argument from the measured behaviour of the store's file
  family"*. **What this record adds is the half that is now measured**: the
  store the failure leaves is openable by the next connection, and a store
  that is not openable is reported.
- **It does not re-measure the shard costs.** §5.2 says why they do not need
  to be.
- **It does not say the store's rule is enforced everywhere.** R3 — nothing
  deletes a `-wal` — has its own witness in
  `tests/test_store_crash_recovery.py`, and this change did not touch it.
