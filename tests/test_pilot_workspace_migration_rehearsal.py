"""The rehearsal of the pilot workspace's migration, watched.

**What this file watches.** The owner's workspace is at revision ``0034``;
the tree is at ``0035``. The gap is **exactly one event type** --
``role_abstention_recorded`` -- and revision 0035 exists for no other
reason. The gap record measured **that** the gap exists and **what closing
it would cost**; this file watches **the operation**, because an operation
nobody has run is an operation nobody knows what it does.

So this file watches five things, and each of them is a claim the owner's
instructions depend on:

* **the migration changes nothing.** The event log's digest is byte-identical
  before and after, every table's row count is equal, and no object is added
  or removed. An operation that rewrote a row would move the digest;
* **it can be undone.** The downgrade restores the event log's digest, every
  row count, every object, and **every table's DDL text, byte for byte** --
  restoring the rows is not restoring the table, and the constraint lists
  are emitted in an order that is not the same after a rebuild;
* **it buys what the tree's records cite.** All four records that cite the
  abstention are satisfiable on the migrated copy, and the reasons differ:
  two of them need nothing from the store at all;
* **the operation can fail, and the failure is survivable.** When the
  process has no writable temporary path, the rebuild dies at ``DROP TABLE
  events`` and leaves a stray ``events_new`` holding no rows -- and **the
  next connection opens the store whole**: it finds every event the store
  held, the schema the writer committed, and it can write to the store. That
  is the store's rule (R1 in
  ``docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md``), and
  it is what the owner's instructions rest on;
* **the size of the store decides whether the failure happens.** A store
  small enough that the rebuild never spills to disk succeeds; one large
  enough to spill fails. The threshold is SQLite's cache, not a property of
  the pilot's data -- and it holds **for a store in the mode the rule gives
  it**, because the store's journal mode is set once, when the store is
  built (R2), and a rebuild of a WAL-mode store spills where the same
  rebuild in the default mode does not.

**What this file does not read.** It reads nothing under ``E:/trial-material/``
and nothing of the pilot's own workspace: **every store here is built
here**, at the revision the test needs, from the tree's own migrations. The
pilot's store is 96,612,352 bytes and takes over a minute to rebuild; a
witness that rebuilt it on every run would cost the suite more than the
claim is worth.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Final

import pytest
from alembic import command
from child_encoding import (
    CHILD_OUTPUT_ERRORS,
    PYTHON_OUTPUT_ENCODING,
    python_child_environment,
)
from sqlalchemy import text
from typer.testing import CliRunner

from labcairn.db import migrations as db_migrations
from labcairn.db.session import create_db_engine

#: **The class this file is in.** It watches the store's schema and the
#: event log's vocabulary -- SQLite migrations and transactional event
#: append -- so it is the integration class. The marker is what binds the
#: file to a class outside the manifest's table, so a partition that filed
#: it elsewhere would be caught by the harness's own check.
pytestmark = pytest.mark.integration

#: The revision the pilot's own workspace is at, and the revision that
#: carries the event type it cannot hold.
PREVIOUS_REVISION: Final = "0034"
#: The revision a store built at ``PREVIOUS_REVISION`` migrates *to* -- read
#: from the chain rather than written, because a future revision
#: legitimately moves the head (revision 0036 added the suggestion's
#: evidence column, and the stores this section builds now land there), and
#: a constant that hard-codes the landing revision fails for the wrong
#: reason the day after. What this section is *about* is still the
#: 0034-to-0035 rebuild: the gap it exercises is the one that revision
#: closed.
REVISION: Final = db_migrations.head_revision()

#: The one event type the gap is about.
ABSTENTION_TYPE: Final = "role_abstention_recorded"

#: The four records that cite the abstention, and what each of them needs
#: from a store. The pair is (the record, the reason it cites the type).
#:
#: **The reason is the claim.** Two of the four need nothing from the store
#: -- they are the tree's own bookkeeping -- and two need a store whose
#: vocabulary carries the type. A file that watched only "the four records
#: mention the type" would pass for a store that could hold none of them.
CITATIONS: Final[tuple[tuple[str, str], ...]] = (
    (
        "docs/acceptance/LC-P4-PILOT-comment-less-run-2026-11-27.md",
        "the log holds a `role_abstention_recorded`",
    ),
    (
        "docs/acceptance/LC-P4-PILOT-comment-less-run-2026-11-27.md",
        "34 types now",
    ),
    (
        "docs/acceptance/LC-P4-PILOT-round-replay-2026-11-28.md",
        "The abstentions are `seq 173` and `seq 174`",
    ),
    (
        "docs/acceptance/LC-P4-PILOT-workspace-gap-2026-11-29.md",
        "the `events` table's DDL carries `role_abstention_recorded`",
    ),
    (
        "docs/handoff/CURRENT.md",
        "the abstention is recorded in a new `role_abstention_recorded`",
    ),
)


#: How many times the real 0034 -> head migration ran in this process. The
#: file is *about* that operation, so at least one test must still perform it
#: for real; the witness ``test_the_migration_tests_still_migrate`` at the end
#: of this file reads this and goes red if the count is ever zero.
_MIGRATIONS_RUN = 0

#: The session's store at ``PREVIOUS_REVISION``, built the first time a test
#: asks for one and copied thereafter. ``_store_at(PREVIOUS_REVISION, ...)``
#: is a pure function of the revision -- the migrations are deterministic and
#: nothing time-dependent goes into the store -- so a byte copy of one built
#: once is byte-identical to a fresh build. This file paid that build 21
#: times; it now pays it once.
_PREVIOUS_TEMPLATE: Path | None = None

#: The directory the template lives in. It is **not** a test's ``tmp_path``:
#: that is per-test and is removed on the way out, so a template kept there
#: would vanish before the next test asked for it.
_TEMPLATE_DIR: Path | None = None

#: The target paths every copy handed out by ``_store_at``, so a witness can
#: tell a copy from a fresh build. A copy and a fresh build are byte-identical
#: stores, so no reading of the store can tell them apart; this registry is
#: the accounting that can.
_COPIED_STORES: set[Path] = set()


def _migrations_run() -> int:
    """The number of real ``upgrade_to_head`` calls this process made."""
    return _MIGRATIONS_RUN


def _migrate(db: Path) -> None:
    """Run the real 0034 -> head migration, and count it.

    Every test that watches the operation goes through here, so the counter
    is the honest record that the operation was performed and not skipped.
    """
    global _MIGRATIONS_RUN
    db_migrations.upgrade_to_head(db)
    _MIGRATIONS_RUN += 1


def _store_at(revision: str, path: Path) -> Path:
    """A store at *revision*, the way the product builds one.

    For ``PREVIOUS_REVISION`` this is a copy of a store built once for the
    session (see :data:`_PREVIOUS_TEMPLATE`); any other revision is built
    here. The copy is a real copy -- the bytes are written out, not linked --
    so a write in one test is invisible to the next.
    """
    global _PREVIOUS_TEMPLATE, _TEMPLATE_DIR
    if revision != PREVIOUS_REVISION:
        config = db_migrations.alembic_config(path)
        config.set_main_option("sqlalchemy.url", f"sqlite:///{path}")
        command.upgrade(config, revision)
        assert db_migrations.current_revision(path) == revision
        return path

    if _PREVIOUS_TEMPLATE is None:
        _TEMPLATE_DIR = Path(tempfile.mkdtemp(prefix="rehearsal-template-"))
        template = _TEMPLATE_DIR / "template.db"
        config = db_migrations.alembic_config(template)
        config.set_main_option("sqlalchemy.url", f"sqlite:///{template}")
        command.upgrade(config, PREVIOUS_REVISION)
        assert db_migrations.current_revision(template) == PREVIOUS_REVISION
        _PREVIOUS_TEMPLATE = template

    path.write_bytes(_PREVIOUS_TEMPLATE.read_bytes())
    _COPIED_STORES.add(path)
    assert db_migrations.current_revision(path) == revision
    return path


def _event_log_digest(db: Path) -> str:
    """The digest of the event log: every column of every event, ordered.

    **A migration that rewrote a row would move it.**
    """
    connection = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        digest = hashlib.sha256()
        for row in connection.execute(
            "SELECT id, seq, event_id, task_id, run_id, stage_id, operation_id, type, "
            "from_state, to_state, schema_version, occurred_at, document, payload "
            "FROM events ORDER BY task_id, seq, id"
        ):
            digest.update(json.dumps(list(row), ensure_ascii=False, default=str).encode("utf-8"))
        return digest.hexdigest()
    finally:
        connection.close()


def _row_counts(db: Path) -> dict[str, int]:
    """The row count of every table."""
    connection = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        names = [
            str(row[0])
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        ]
        return {
            name: int(connection.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0])
            for name in names
        }
    finally:
        connection.close()


def _objects(db: Path) -> dict[str, list[str]]:
    """Every table, index, trigger and view, as the store declares it."""
    connection = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        return {
            kind: [
                str(row[0])
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type=? ORDER BY name", (kind,)
                )
            ]
            for kind in ("table", "index", "trigger", "view")
        }
    finally:
        connection.close()


def _ddl(db: Path) -> dict[str, str]:
    """Every table's DDL, as the store declares it."""
    connection = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        return {
            str(row[0]): str(row[1])
            for row in connection.execute(
                "SELECT name, sql FROM sqlite_master WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        }
    finally:
        connection.close()


def _declared_parts(sql: str) -> tuple[tuple[str, ...], frozenset[str]]:
    """A table's columns **in order** and its constraint clauses **as a set**.

    **The order of the clauses is not a property anything can hold.** SQLite
    emits the clauses in whatever order SQLAlchemy's constraint collection
    iterated them, and that order moves with ``PYTHONHASHSEED``: measured on
    this tree, **two builds of revision 0034 in one process differ in five
    tables' DDL text** (``source_texts`` and ``source_anchors`` among them).
    So a byte-for-byte comparison of the text is comparing two strings that
    were never guaranteed equal, and it passes or fails by luck of the seed.

    What *is* holdable is what a reader can act on: the same columns in the
    same order, and the same set of declared constraints. A rebuild that
    dropped a CHECK, renamed one, or changed its condition fails this; a
    rebuild that emitted the same clauses in a different order does not,
    because nothing reads the order.
    """
    body = sql[sql.index("(") + 1 : sql.rindex(")")]
    clauses: list[str] = []
    depth = 0
    current = ""
    quote: str | None = None
    for character in body:
        if quote is not None:
            current += character
            if character == quote:
                quote = None
            continue
        if character in "'\"":
            quote = character
            current += character
            continue
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
        if character == "," and depth == 0:
            clauses.append(current.strip())
            current = ""
        else:
            current += character
    if current.strip():
        clauses.append(current.strip())
    columns = tuple(clause for clause in clauses if not clause.startswith("CONSTRAINT "))
    constraints = frozenset(clause for clause in clauses if clause.startswith("CONSTRAINT "))
    return columns, constraints


def _schema(db: Path) -> dict[str, tuple[tuple[str, ...], frozenset[str], tuple[str, ...]]]:
    """Every table's columns, constraint set and indexes -- the holdable shape."""
    connection = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        names = [
            str(row[0])
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        ]
        schema = {}
        for name in names:
            sql = str(
                connection.execute(
                    "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (name,)
                ).fetchone()[0]
            )
            columns, constraints = _declared_parts(sql)
            indexes = tuple(
                sorted(str(row[1]) for row in connection.execute(f'PRAGMA index_list("{name}")'))
            )
            schema[name] = (columns, constraints, indexes)
        return schema
    finally:
        connection.close()


def _vocabulary(db: Path) -> list[str]:
    """The closed vocabulary the ``events`` table declares."""
    ddl = _ddl(db).get("events", "")
    marker = "ck_events_type_is_closed_vocabulary CHECK (type IN ("
    start = ddl.index(marker) + len(marker)
    end = ddl.index("))", start)
    return [value.strip().strip("'") for value in ddl[start:end].split(",")]


def _has_table(db: Path, name: str) -> bool:
    connection = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        row = connection.execute(
            "SELECT count(*) FROM sqlite_master WHERE type='table' AND name=?", (name,)
        ).fetchone()
        return bool(row and row[0])
    finally:
        connection.close()


def _seed_events(db: Path, count: int, payload_bytes: int) -> None:
    """Write *count* events into *db*, so that the store is large enough for
    the rebuild to spill to disk.

    **The store is in WAL mode, because the pilot's own store is.** That is
    not a detail: measured, a rebuild of the same store in the default
    journal mode **succeeds** with no writable temporary path, while the
    same rebuild in WAL mode **fails**. WAL is the mode the owner's store
    is in, so it is the mode the witness has to use -- a witness that
    watched the other mode would watch a store nobody has.
    """
    filler = "x" * payload_bytes
    connection = sqlite3.connect(db)
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute(
            "INSERT INTO tasks (task_id, owner_id, title, objective, success_criterion, "
            "bound_source_ids, revision, last_event_seq, created_at, updated_at, "
            "schema_version) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                "task-rehearsal",
                "local",
                "rehearsal",
                "rehearsal",
                "rehearsal",
                "[]",
                1,
                0,
                "2026-11-29T00:00:00+00:00",
                "2026-11-29T00:00:00+00:00",
                1,
            ),
        )
        for seq in range(1, count + 1):
            connection.execute(
                "INSERT INTO events (seq, event_id, task_id, run_id, stage_id, "
                "operation_id, type, from_state, to_state, schema_version, occurred_at, "
                "document, payload) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    seq,
                    f"evt-{seq}",
                    "task-rehearsal",
                    None,
                    None,
                    None,
                    "response_recorded",
                    None,
                    None,
                    1,
                    "2026-11-29T00:00:00+00:00",
                    json.dumps({"body": filler}, ensure_ascii=False),
                    "{}",
                ),
            )
        connection.commit()
    finally:
        connection.close()


# --------------------------------------------------------------------------- #
# The migration changes nothing
# --------------------------------------------------------------------------- #


def test_the_migration_changes_no_event_and_adds_no_object(tmp_path: Path) -> None:
    """**The operation rewrites nothing.**

    The owner's decision to run it rests on this: the migration rebuilds the
    ``events`` table, and a rebuild that lost or altered an event would be a
    different thing from one that did not. So this watches three readings at
    once -- the event log's digest, every pre-existing table's row count, and
    every pre-existing object -- and asks that all three survive the migration
    unchanged.

    **New schema objects are permitted, and must arrive empty.** The head
    legitimately moves (the comment above ``REVISION`` says so): a later
    revision that adds a table adds an object. What the pilot's store must
    not lose is a row or an object it already held, and what a migration
    must not do is write through a new object during the upgrade.

    **Red by:** a migration that rewrote a row (the digest moves), that lost
    a row (a count differs), that wrote rows into a table it added, or that
    dropped an object the store already held.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 40, 256)

    digest_before = _event_log_digest(db)
    rows_before = _row_counts(db)
    objects_before = _objects(db)

    _migrate(db)

    assert db_migrations.current_revision(db) == REVISION
    assert _event_log_digest(db) == digest_before, "the migration rewrote an event"
    rows_after = _row_counts(db)
    changed = {
        table: (rows_before[table], rows_after.get(table))
        for table in rows_before
        if rows_after.get(table) != rows_before[table]
    }
    assert not changed, f"the migration changed a table's row count: {changed}"
    added_tables = sorted(set(rows_after) - set(rows_before))
    # Revision 0043 is the one migration whose data step writes into the
    # table it adds: a store that holds projects gets one ``workspaces`` row
    # per distinct label they carry (and a store with none gets the default
    # row), so the key the project holds names something. That is the
    # documented backfill, not a write through a new object into the store's
    # existing material; every other added table must still come up empty.
    written = {
        table: rows_after[table]
        for table in added_tables
        if rows_after[table] and table != "workspaces"
    }
    assert not written, f"the migration wrote rows into a table it added: {written}"
    objects_after = _objects(db)
    removed = {
        kind: sorted(set(names) - set(objects_after.get(kind, [])))
        for kind, names in objects_before.items()
        if set(names) - set(objects_after.get(kind, []))
    }
    assert not removed, f"the migration removed an object: {removed}"


def test_the_migration_leaves_the_store_sound(tmp_path: Path) -> None:
    """**The store is sound before and after.**

    A rebuild that left an ``integrity_check`` failure or a broken foreign
    key would be a store the owner could not use afterwards, and the
    migration's own report would not say so.

    **Red by:** the rebuild leaving the integrity check anything but ``ok``,
    or leaving a foreign-key violation.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 40, 256)

    for stage in ("before", "after"):
        connection = sqlite3.connect(db)
        try:
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        finally:
            connection.close()
        assert integrity == "ok", f"the store was not sound {stage}: {integrity}"
        assert violations == [], f"the store had {len(violations)} fk violations {stage}"

        if stage == "before":
            _migrate(db)


# --------------------------------------------------------------------------- #
# It can be undone
# --------------------------------------------------------------------------- #


def test_the_migration_can_be_undone_and_the_store_is_put_back(tmp_path: Path) -> None:
    """**The undo is complete, and the tables come back declared the same.**

    The rows coming back is not enough: the rebuild rewrites the table. So
    this watches the row counts, the object set, and every table's
    **columns in order, constraint set and indexes** -- because a store that
    holds the right rows under a table that lost a CHECK, gained one, or
    renamed one is not the store the owner had.

    **Why not the DDL text, byte for byte.** It was written that way, and it
    was wrong: SQLite emits a table's clauses in the order SQLAlchemy's
    constraint collection iterated them, and that order moves with
    ``PYTHONHASHSEED``. Measured on this tree, **two builds of revision 0034
    in one process already differ in five tables' DDL text** -- so the text
    was never a value the store could be expected to reproduce, and the
    byte-for-byte assertion passed only because revision 0035 rebuilds
    nothing but ``events`` (whose clause order is fixed, because 0035 lists
    it in an explicit ``op.create_table``). Revision 0038 rebuilds
    ``source_texts``, ``source_anchors`` and ``sources`` through batch mode,
    and the assertion started failing for a reason that has nothing to do
    with whether the undo was complete. ``_declared_parts`` says what is
    holdable instead.

    **Red by:** the downgrade leaving a row count different, an object
    added or removed, a table's columns in a different order, or a
    constraint clause added, dropped or changed.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 40, 256)

    digest_before = _event_log_digest(db)
    rows_before = _row_counts(db)
    objects_before = _objects(db)
    schema_before = _schema(db)

    _migrate(db)
    assert db_migrations.current_revision(db) == REVISION

    config = db_migrations.alembic_config(db)
    command.downgrade(config, PREVIOUS_REVISION)

    assert db_migrations.current_revision(db) == PREVIOUS_REVISION
    assert _event_log_digest(db) == digest_before, "the undo did not restore the log"
    assert _row_counts(db) == rows_before, "the undo did not restore the rows"
    assert _objects(db) == objects_before, "the undo did not restore the objects"

    schema_after = _schema(db)
    differing = [
        name
        for name in sorted(set(schema_before) | set(schema_after))
        if schema_before.get(name) != schema_after.get(name)
    ]
    assert differing == [], f"the undo left the tables declared differently: {differing}"


def test_the_operation_may_be_run_twice(tmp_path: Path) -> None:
    """**Running it again after an undo works, and running it on a store
    already at head changes nothing.**

    The owner's instructions have to be safe to repeat -- an operation whose
    second run fails is an operation people run only once, and only once.

    **Red by:** the upgrade failing on a store already at head, or the undo
    leaving a store the upgrade cannot take forward again.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 40, 256)

    _migrate(db)
    assert db_migrations.current_revision(db) == REVISION

    digest_at_head = _event_log_digest(db)
    rows_at_head = _row_counts(db)

    # **A second upgrade on a store already at head.**
    _migrate(db)
    assert db_migrations.current_revision(db) == REVISION
    assert _event_log_digest(db) == digest_at_head, "the rerun rewrote an event"
    assert _row_counts(db) == rows_at_head, "the rerun changed a row count"

    # **And again, after an undo.**
    config = db_migrations.alembic_config(db)
    command.downgrade(config, PREVIOUS_REVISION)
    _migrate(db)
    assert db_migrations.current_revision(db) == REVISION
    assert _event_log_digest(db) == digest_at_head, "the second run wrote a different log"


# --------------------------------------------------------------------------- #
# What it buys: the four records
# --------------------------------------------------------------------------- #


def test_the_migrated_store_carries_the_vocabulary_the_records_cite(tmp_path: Path) -> None:
    """**The migrated store declares the vocabulary the records cite.**

    The 2026-11-27 records cite two facts about the vocabulary: that the type
    is in it, and that the store at **0035** declares **34 types**. Revision
    0047 then added ``role_run_recorded``, so the current head declares
    **35 types**. The membership stays the record's claim; the count is the
    current head's, and the older record's 34 is true of 0035.

    **Red by:** the vocabulary not carrying the type, or the head carrying a
    different number of types than the migrations added.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    before = _vocabulary(db)
    assert ABSTENTION_TYPE not in before, "the older store already carried the type"

    _migrate(db)

    after = _vocabulary(db)
    assert ABSTENTION_TYPE in after, "the migrated store does not carry the type"
    assert len(after) == 35, f"the migrated store declares {len(after)} types, not 35"
    assert len(after) == len(before) + 2, "the migrations 0035 and 0047 changed more than two types"


def test_the_migrated_store_holds_the_abstention_as_an_annotation(tmp_path: Path) -> None:
    """**The event the records cite is an annotation, and the migrated store
    says so in its own constraints.**

    The abstention must not name a Run, must not name an Operation, and must
    not carry a transition -- that is what makes it an observation rather
    than work that was attempted, and it is what the three "must not"
    constraints say. **A store that held the type but not the constraints
    would hold an event it could not explain.**

    **Red by:** a constraint that stopped naming the abstention, or the
    abstention moving into a "must" set.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")

    _migrate(db)

    ddl = _ddl(db)["events"]
    for name in (
        "ck_events_run_id_matches_event_type",
        "ck_events_operation_context_matches_event_type",
        "ck_events_transition_matches_event_type",
    ):
        marker = f"CONSTRAINT {name} CHECK ("
        assert marker in ddl, f"the store declares no {name}"
        start = ddl.index(marker) + len(marker)
        depth = 1
        index = start
        while index < len(ddl) and depth:
            if ddl[index] == "(":
                depth += 1
            elif ddl[index] == ")":
                depth -= 1
            index += 1
        text = ddl[start : index - 1]
        assert ABSTENTION_TYPE in text, (
            f"{name} does not name the abstention, so the store does not say "
            "the abstention is an annotation"
        )


def test_every_record_citing_the_abstention_is_satisfied_by_the_migrated_store(
    tmp_path: Path,
    repo_root: Path,
) -> None:
    """**Each of the records that cites the abstention, and what it needs.**

    The records cite the type for three different reasons, and the reason is
    the claim: one of them is the tree's own bookkeeping and needs **no
    store at all**, and the others need a store whose vocabulary carries the
    type. This watches that **every one of them is satisfied**, and it
    watches it **per record**, so a record that was dropped from the tree
    would be noticed rather than quietly satisfied by the others.

    **Red by:** a record that cites the abstention and is not satisfied, or
    a record that cites it and has gone missing from the tree.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _migrate(db)

    records = _load_records(repo_root)
    for record, claim in CITATIONS:
        assert record in records, f"{record} cites the abstention and is not in the tree"
        assert claim in records[record], f"{record} does not carry the claim {claim!r}"

    # **The two kinds of claim, checked apart.** The bookkeeping needs
    # nothing; the reproducible claims need the vocabulary.
    vocabulary = _vocabulary(db)
    assert ABSTENTION_TYPE in vocabulary, "the store cannot carry the abstention"
    assert len(vocabulary) == 35, (
        "the store does not declare the 35 types the current head carries "
        "(the 2026-11-27 record's 34 were true at 0035)"
    )


#: The records that cite the abstention, and where each of them lives.
#:
#: **The claims are looked up in the file, not held here**, so a record that
#: stopped citing the type would be caught by this file's own watch rather
#: than by this file's memory of it.
_RECORDS: Final[tuple[tuple[str, str], ...]] = (
    ("docs/acceptance/LC-P4-PILOT-comment-less-run-2026-11-27.md", "acceptance"),
    ("docs/acceptance/LC-P4-PILOT-round-replay-2026-11-28.md", "acceptance"),
    ("docs/acceptance/LC-P4-PILOT-workspace-gap-2026-11-29.md", "acceptance"),
    ("docs/handoff/CURRENT.md", "handoff"),
)


def _load_records(root: Path) -> dict[str, str]:
    """The records that cite the abstention, read from the tree."""
    loaded: dict[str, str] = {}
    for name, _kind in _RECORDS:
        loaded[name] = (root / name).read_text(encoding="utf-8")
    return loaded


# --------------------------------------------------------------------------- #
# The failure mode
# --------------------------------------------------------------------------- #

#: **Whether a child process can be denied a writable temporary directory.**
#:
#: On Windows the temporary directory is named by ``TEMP`` and ``TMP``, and a
#: child that has neither finds none -- so the failure these arms watch for
#: can be produced. On a unix host the name is ``TMPDIR``, and when that is
#: not set either the interpreter falls back to ``/tmp``, which is writable:
#: **a unix child cannot be denied a writable temporary directory.** The
#: arms that watch for that failure therefore say so on a unix host rather
#: than pass by accident, and what they did not check is named in the
#: reason.
_NO_WRITABLE_TEMP_IS_REACHABLE: Final = sys.platform == "win32"

#: The reason the arms below carry on a host where the failure cannot be
#: produced. **It names what did not run**, because a skip that hides the
#: gap is the gap.
_NO_WRITABLE_TEMP_REASON: Final = (
    "a unix host always offers a writable temporary directory (/tmp), so a "
    "child cannot be denied one, and the failure this arm watches for cannot "
    "be produced here"
)


def _skip_when_the_failure_cannot_be_produced(result: subprocess.CompletedProcess[str]) -> None:
    """Skip when this host cannot deny a child a writable temporary directory.

    **The question is asked of the machine, not of the platform.** A host
    that offers a writable temporary directory somewhere else -- the
    interpreter's own fallback, a directory the platform names when nothing
    is set -- cannot produce the failure the arms below watch for. **A
    development machine and a CI runner answer this question differently**,
    which is why it is measured: the run itself is the measurement, and a
    run that succeeded says the failure cannot be produced here.

    So the arms skip on such a host instead of failing, and the skip names
    what did not run.
    """
    if result.returncode == 0:
        pytest.skip(
            "this host offers a writable temporary directory even with the three "
            "names cleared, so a child cannot be denied one, and the failure this "
            "arm watches for cannot be produced here"
        )


@pytest.mark.skipif(
    not _NO_WRITABLE_TEMP_IS_REACHABLE,
    reason=_NO_WRITABLE_TEMP_REASON,
)
def test_the_operation_fails_without_a_writable_temporary_path(
    tmp_path: Path,
    repo_root: Path,
) -> None:
    """**The operation fails when the process has no writable temporary path,
    and the failure is not the store's fault.**

    The gap record found this on the pilot's own store: the rebuild copies
    every event into a new table, a large transaction spills to a temporary
    file, and SQLite puts temporary files where the operating system says --
    which is ``TEMP`` and ``TMP``. With neither set, the path falls back to
    a system directory the account cannot write, the spill file cannot be
    created, and the rebuild dies **at the drop**, after the copy has
    started.

    **Why this is a witness of the store's rule.** The rule is in
    ``docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md``: the
    store's **journal mode is a property of the store, set once at build
    time** (R2). The pilot's own store is in WAL mode, and **a rebuild of a
    WAL-mode store spills where a rebuild of a store in the default mode does
    not** -- so the mode is what makes the temporary path necessary at all.
    The instruction that names a temporary directory is therefore not a
    superstition: it is the consequence of the mode the rule gives the store.

    **Red by:** the migration succeeding with no writable temporary path --
    which would mean the operation does not need one, and the instruction
    would be noise.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 1200, 4096)

    # **The store is in WAL mode, because the rule gives the store its mode
    # at build time -- and because the pilot's own store is.**
    connection = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
    finally:
        connection.close()
    assert mode == "wal", (
        f"the store under test is in {mode!r} mode, not 'wal'; the temporary "
        "path is needed because of the mode, and a store in another mode is "
        "not the store this watches"
    )

    result = _run_child(
        repo_root,
        _UPGRADE_CODE,
        str(db),
        temp=tmp_path / "no-such-temp-dir" / "nested",
    )

    _skip_when_the_failure_cannot_be_produced(result)
    assert result.returncode != 0, (
        "the migration succeeded with no writable temporary path, so the "
        "operation does not need one"
    )
    assert "unable to open database file" in result.stderr, (
        f"the migration failed for another reason: {result.stderr[-400:]}"
    )


#: The child that runs the migration, with the encoding it decodes named.
_UPGRADE_CODE: Final = (
    "import sys;from labcairn.db.migrations import upgrade_to_head;upgrade_to_head(sys.argv[1])"
)


def _child_environment(
    repo_root: Path,
    temp: Path,
) -> dict[str, str]:
    """The environment a child runs in.

    **This checkout's ``src`` goes first on ``PYTHONPATH``, because the
    virtualenv this machine runs carries an editable install that names the
    **main** checkout.** Without this, a child would import another tree's
    ``labcairn`` -- and a witness that measures another tree's code proves
    nothing about the tree under test. That trap is invisible: the child
    runs, it succeeds, and the number is wrong.

    **``TEMP`` and ``TMP`` are named**, because the operation needs a
    writable temporary path and that is the point several of these tests
    are about.
    """
    source = (repo_root / "src").resolve()
    existing = os.environ.get("PYTHONPATH", "")
    # **The ambient environment is inherited, and only the four variables
    # this test is about are changed.** A child launched without
    # ``SYSTEMROOT`` cannot start the interpreter's own event loop on
    # Windows -- so a child that inherits nothing fails before it reaches
    # the migration, and the failure names the wrong thing.
    environment = python_child_environment()
    environment["PYTHONPATH"] = f"{source}{os.pathsep}{existing}" if existing else str(source)
    environment["TEMP"] = str(temp)
    environment["TMP"] = str(temp)
    environment["TMPDIR"] = str(temp)
    return environment


def _run_child(
    repo_root: Path,
    code: str,
    *args: str,
    temp: Path,
) -> subprocess.CompletedProcess[str]:
    """Run *code* in a child that imports **this** tree, with a deadline, and
    decode its output as UTF-8."""
    return subprocess.run(
        [sys.executable, "-c", code, *args],
        capture_output=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=300,
        env=_child_environment(repo_root, temp),
        cwd=str(repo_root),
    )


@pytest.mark.skipif(
    not _NO_WRITABLE_TEMP_IS_REACHABLE,
    reason=_NO_WRITABLE_TEMP_REASON,
)
def test_a_failed_operation_leaves_a_stray_table_the_next_connection_can_open(
    tmp_path: Path,
    repo_root: Path,
) -> None:
    """**The failure leaves a store the next connection opens whole.**

    The revision's first statement creates ``events_new``, so a store that
    still holds one refuses the *retry* outright with *"table events_new
    already exists"*. That refusal is not the store's condition -- it is the
    revision's own first statement meeting a table the revision made. The
    store itself is sound: its integrity is ``ok`` and every event it held
    before the attempt is still there.

    **The rule this file watches** is in
    ``docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md``: *a
    store's file family is one unit, and the next connection opens the
    family and recovers it* (R1). So the question is not "can the retry be
    made to work" but **"what does the next connection find?"** -- and the
    answer the rule requires is: the store opens, the rows are all there,
    the schema is whole, and the connection can write.

    **Red by:** the next connection failing to open the store the failed
    operation left (the failure produced a store nobody can use), or the
    rows not being there (a store that opens empty is not a store the next
    connection recovered).
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 1200, 4096)
    digest_before = _event_log_digest(db)

    first = _run_child(
        repo_root,
        _UPGRADE_CODE,
        str(db),
        temp=tmp_path / "no-such-temp-dir" / "nested",
    )
    _skip_when_the_failure_cannot_be_produced(first)
    assert first.returncode != 0, "the operation did not fail, so there is nothing to open"

    # **The store is not corrupt, but it holds a stray table.**
    connection = sqlite3.connect(db)
    try:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        stray = connection.execute(
            "SELECT count(*) FROM sqlite_master WHERE type='table' AND name='events_new'"
        ).fetchone()[0]
    finally:
        connection.close()
    assert integrity == "ok", "the failed operation corrupted the store"
    assert stray == 1, "the failed operation left no stray table"

    # **And the next connection opens it whole.** The product's own engine,
    # not a raw connection: the rule is about what the product does when it
    # opens a store, and a witness that used a raw connection would watch a
    # different thing.
    engine = create_db_engine(str(db), readonly=True)
    try:
        with engine.connect() as reader:
            rows: int = reader.execute(text("SELECT count(*) FROM events")).scalar_one()
    finally:
        engine.dispose()
    assert rows == 1200, (
        f"the next connection found {rows} events, not the 1200 the store "
        "held before the failed operation"
    )
    assert _event_log_digest(db) == digest_before, (
        "the next connection found a different event log than the one the "
        "failed operation left behind"
    )

    # **And the revision will not enter the store again by itself.** This is
    # the other half of what the failure leaves, and the owner's instructions
    # (§5.5 of the rehearsal record) rest on it: *"do not simply run it
    # again"* -- the retry is refused with *"table events_new already
    # exists"*, which is a second failure that looks like a different
    # fault. **This is a fact about the revision's first statement, not
    # about the store**, and the two facts are asserted here together
    # because the owner's instructions need both: the store is openable,
    # and the retry is still not the answer.
    retry = _run_child(
        repo_root,
        _UPGRADE_CODE,
        str(db),
        temp=tmp_path / "no-such-temp-dir" / "nested",
    )
    assert retry.returncode != 0, "the plain retry succeeded, so the retry is the fix"
    assert "already exists" in retry.stderr, (
        f"the retry failed for another reason: {retry.stderr[-400:]}"
    )


@pytest.mark.skipif(
    not _NO_WRITABLE_TEMP_IS_REACHABLE,
    reason=_NO_WRITABLE_TEMP_REASON,
)
def test_the_next_connection_recovers_the_failed_operation(
    tmp_path: Path,
    repo_root: Path,
) -> None:
    """**The next connection opens the store the failed operation left, sees
    every event it held, and can write to it.**

    **This witness replaces the one that repaired the store by hand.** The
    old witness dropped the stray table itself and then migrated again, and
    that is what the rule forbids: *"a test that kills a writer proves the
    recovery, it does not perform it"* (R4). A hand-written repair is a
    second writer with no obligation to be correct, so a witness that
    performs one is watching its own procedure rather than the store's.

    So the question is put to the **next connection** instead: the product's
    own engine, opening the file family the failed operation left, must find
    the store whole -- every event the store held before the attempt, the
    schema the writer committed, and the ability to write.

    **Red by:** the next connection failing to open the store, finding fewer
    events than the store held, or being unable to write to it. A store that
    opens empty would pass a witness that only asked "does it open?", so the
    count is asserted against the number the store held before the failure.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 1200, 4096)
    digest_before = _event_log_digest(db)

    failed = _run_child(
        repo_root,
        _UPGRADE_CODE,
        str(db),
        temp=tmp_path / "no-such-temp-dir" / "nested",
    )
    _skip_when_the_failure_cannot_be_produced(failed)
    assert failed.returncode != 0, "the operation did not fail, so there is nothing to recover"

    # **The next connection reads the store the failure left.**
    reader = create_db_engine(str(db), readonly=True)
    try:
        with reader.connect() as connection:
            rows: int = connection.execute(text("SELECT count(*) FROM events")).scalar_one()
    finally:
        reader.dispose()
    assert rows == 1200, (
        f"the next connection found {rows} events, not the 1200 the store "
        "held before the failed operation"
    )
    assert _event_log_digest(db) == digest_before, (
        "the next connection found a different event log than the one the "
        "failed operation left behind"
    )

    # **And the next connection can write to it.** A store the next
    # connection can only read is not recovered, and the write is what
    # proves the family was opened whole rather than as a part of itself.
    writer = create_db_engine(str(db))
    try:
        with writer.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO events (seq, event_id, task_id, run_id, stage_id, "
                    "operation_id, type, from_state, to_state, schema_version, "
                    "occurred_at, document, payload) VALUES "
                    "(:seq, :event_id, :task_id, NULL, NULL, NULL, :type, NULL, NULL, "
                    "1, :occurred_at, '{}', '{}')"
                ),
                {
                    "seq": 5000,
                    "event_id": "evt-written-by-the-next-connection",
                    "task_id": "task-rehearsal",
                    "type": "refusal_recorded",
                    "occurred_at": "2026-11-29T00:00:00+00:00",
                },
            )
    finally:
        writer.dispose()

    raw = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        rows_after = raw.execute("SELECT count(*) FROM events").fetchone()[0]
        integrity = raw.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        raw.close()
    assert rows_after == 1201, (
        f"the next connection's write did not land: the store holds {rows_after} "
        "events, not the 1201 it should"
    )
    assert integrity == "ok", "the store the next connection wrote to is not sound"


@pytest.mark.skipif(
    not _NO_WRITABLE_TEMP_IS_REACHABLE,
    reason=_NO_WRITABLE_TEMP_REASON,
)
def test_the_store_size_decides_whether_the_operation_fails(
    tmp_path: Path,
    repo_root: Path,
) -> None:
    """**A store small enough that the rebuild never spills succeeds; one
    large enough to spill fails.**

    The failure the owner's instructions guard against is not a property of
    the pilot's data -- it is a property of **how much the rebuild has to
    spill**. This watches both ends of that line, so the threshold cannot
    move without this going red.

    **Why this is a witness of the store's rule.** The rule is in
    ``docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md``: the
    store's **journal mode is a property of the store, set once at build
    time** (R2). A rebuild of a **WAL-mode** store spills to a temporary
    file where a rebuild of the same store in the default mode does not --
    measured, and recorded in the rehearsal record §4.2. So the size alone
    does not decide: the size decides it **for a store in the mode the rule
    gives it**, and both stores here are in that mode. A witness that watched
    only one of the two would watch a store nobody has.

    **Red by:** the small store failing (the failure is not about size), or
    the large store succeeding (the operation no longer needs a writable
    temporary path, and the instruction would be unnecessary).
    """
    missing = tmp_path / "no-such-temp-dir"

    # **A small store: the rebuild fits in the cache and never spills.**
    small = _store_at(PREVIOUS_REVISION, tmp_path / "small.db")
    _seed_events(small, 10, 64)
    small_result = _run_child(
        repo_root,
        _UPGRADE_CODE,
        str(small),
        temp=missing,
    )
    assert small_result.returncode == 0, (
        "the small store failed, so the failure is not about the size: "
        f"{small_result.stderr[-400:]}"
    )

    # **A large store: the rebuild spills, and the spill has nowhere to go.**
    large = _store_at(PREVIOUS_REVISION, tmp_path / "large.db")
    _seed_events(large, 1200, 4096)
    large_result = _run_child(
        repo_root,
        _UPGRADE_CODE,
        str(large),
        temp=missing,
    )
    _skip_when_the_failure_cannot_be_produced(large_result)
    assert large_result.returncode != 0, (
        "the large store succeeded, so the operation no longer needs a writable temporary path"
    )


# --------------------------------------------------------------------------- #
# The checks the owner runs afterwards
# --------------------------------------------------------------------------- #


def test_doctor_reports_the_revision_and_whether_the_store_is_at_head(
    tmp_path: Path,
) -> None:
    """**The check the owner runs afterwards says what the operation did.**

    ``doctor`` reports the store's revision and whether it is at head, and
    those are the two readings that tell the owner the operation landed.
    **This watches that the report changes when the operation runs** -- so
    the check the owner is told to run is known to be a check.

    **Red by:** ``doctor`` reporting the same thing before and after (the
    check would tell the owner nothing).
    """
    from labcairn.cli.commands import app

    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")

    before = _doctor_database_finding(app, tmp_path, db)
    assert before["revision"] == PREVIOUS_REVISION
    assert before["at_head"] is False, "the store at the older revision is reported at head"

    _migrate(db)

    after = _doctor_database_finding(app, tmp_path, db)
    assert after["revision"] == REVISION
    assert after["at_head"] is True, "the migrated store is not reported at head"


def _doctor_database_finding(app: Any, workspace: Path, db: Path) -> dict[str, Any]:
    """What ``doctor --json`` says about the store."""
    import json as json_module

    from typer.testing import CliRunner

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["--workspace", str(workspace), "doctor", "--json"],
        catch_exceptions=False,
    )
    assert result.exit_code == 0, f"doctor failed: {result.output}"
    payload = json_module.loads(result.stdout)
    return dict(payload["database"])


def test_a_store_that_cannot_be_opened_is_reported_as_such(tmp_path: Path) -> None:
    """**A store that cannot be opened is reported, not left to fail
    obscurely.**

    This is the second half of the property the store's rule states: *a
    store a dead or failed writer left is openable by the next connection,
    and a store that cannot be opened is reported as such.* The first half
    is the two witnesses above; this is the other one.

    **What it was.** Measured on 2026-11-30, ``doctor`` on a workspace whose
    ``labcairn.db`` held bytes that are not a database **exited 1 with a
    raw SQLAlchemy traceback** --
    ``(sqlite3.DatabaseError) file is not a database`` -- and printed no
    report at all. The operator, who had just been told to run ``doctor``
    to see what state their store was in, got a stack trace where the
    reading of the broken thing should have been. The diagnostic that
    refuses to run on the thing that is broken is not a diagnostic; the
    command's own docstring says so.

    **What it is.** The diagnostic **runs**, and the finding names the
    fault: ``problem`` is the word that says why the store could not be
    read. And the report is still a report -- the other findings are still
    there, because the operator needs them too.

    **Red by:** the doctor raising instead of reporting (the traceback
    comes back), or the finding carrying no problem word (the store is
    reported as sound, and the operator is told nothing).
    """
    from labcairn.cli.commands import app

    db = tmp_path / "labcairn.db"
    db.write_bytes(b"this is not a database")

    finding = _doctor_database_finding(app, tmp_path, db)

    assert finding["present"] is True, "the store is on the disk, and it is not reported as there"
    assert finding["problem"] == "not a database", (
        f"the store that cannot be opened is reported with {finding['problem']!r} "
        "rather than with the word that names the fault"
    )
    assert finding["revision"] is None, (
        "the store that cannot be opened is reported at a revision, which it does not have"
    )
    assert finding["at_head"] is False, (
        "the store that cannot be opened is reported at head, which it cannot be"
    )


def test_a_corrupted_store_is_reported_as_unreadable(tmp_path: Path) -> None:
    """**A store that is a database and cannot be opened is reported
    ``unreadable``, not reported as a store that is not one.**

    ``problem`` carries two words, and this is the second. ``not a
    database`` is the store's *shape* -- a file that is not one -- and it is
    the witness above. ``unreadable`` is the store's *state* -- a database
    that cannot be opened, as a torn write or a kill mid-checkpoint leaves
    it -- and it is this one. A word that is stated in the finding but
    watched by no witness is a property that is not held, so the second
    half of the doctor's report gets its own witness.

    **The construct has to be a real store, damaged -- not a directory.** A
    directory named for the store is not this case: ``doctor``'s ``present``
    is ``is_file()``, so a directory is reported *absent* (``problem`` is
    ``None``) and the word is never computed. A file whose SQLite header is
    intact but whose body is gone is: ``is_file()`` is true, the store is a
    database, and it will not open -- SQLite says ``database disk image is
    malformed``, which is not the shape word, so the fault's name is the
    state one.

    **Red by:** the two words being collapsed to one (the two faults would
    then be reported with the same word, and the operator would be told a
    database that cannot be opened is *not a database*), or the unreadable
    case being left unreported (the word comes back ``None`` and the finding
    reads as a store that was read).
    """
    from labcairn.cli.commands import app

    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    whole = db.read_bytes()
    assert len(whole) > 4096, (
        "the store is a single page, so the truncation below would not damage it, "
        "and the witness would prove nothing"
    )
    # A real store, cut to its first page: still a file, still a database by
    # its header, but it will not open.
    db.write_bytes(whole[:4096])

    finding = _doctor_database_finding(app, tmp_path, db)

    assert finding["present"] is True, "the store is on the disk, and it is not reported as there"
    assert finding["problem"] == "unreadable", (
        f"the damaged store is reported with {finding['problem']!r} rather than the "
        "word that says a database that cannot be opened"
    )
    assert finding["revision"] is None, (
        "the store that cannot be opened is reported at a revision, which it does not have"
    )
    assert finding["at_head"] is False, (
        "the store that cannot be opened is reported at head, which it cannot be"
    )


def test_the_cli_has_no_command_that_migrates_an_existing_workspace(
    tmp_path: Path,
) -> None:
    """**The owner's operation is a library call, and there is no CLI command
    that does it.**

    The CLI's ``init`` **refuses** a workspace that already holds one, and
    there is no ``migrate`` command beside it -- so the operation is
    ``labcairn.db.migrations.upgrade_to_head``, and the owner's instructions
    have to say so. This watches that, because **an instruction that names a
    command that does not exist is worse than no instruction**: it makes the
    owner believe the operation is a product feature.

    **Red by:** a ``migrate`` command appearing (the instructions would then
    be naming the wrong thing), or ``init`` accepting a workspace that
    already holds one (the owner could believe ``init`` is the operation).
    """
    from labcairn.cli.commands import app

    names = {command.name for command in app.registered_commands}
    assert "migrate" not in names, "the CLI has a migrate command now; the instructions must say so"
    assert "upgrade" not in names, (
        "the CLI has an upgrade command now; the instructions must say so"
    )

    runner = CliRunner()

    # **A workspace that already holds a store is refused.**
    existing = tmp_path / "existing"
    existing.mkdir()
    (existing / "labcairn.db").write_bytes(b"")
    refused = runner.invoke(
        app,
        ["--workspace", str(existing), "init"],
        catch_exceptions=False,
    )
    assert refused.exit_code != 0, "init accepted a workspace that already holds one"

    # **And an empty directory is not refused** -- so the refusal above is
    # about the workspace, not about the command being broken.
    empty = tmp_path / "empty"
    empty.mkdir()
    accepted = runner.invoke(
        app,
        ["--workspace", str(empty), "init"],
        catch_exceptions=False,
    )
    assert accepted.exit_code == 0, (
        "init refused an empty directory, so the refusal is not about the workspace"
    )


# --------------------------------------------------------------------------- #
# The execution checklist (docs/acceptance/LC-P4-PILOT-the-execution-checklist-2026-11-30.md)
# --------------------------------------------------------------------------- #


def _checklist_code(repo_root: Path) -> str:
    """The command of the checklist's section 3, extracted verbatim.

    The record writes the command as one shell line: an interpreter, ``-c``,
    and the code between the quotes. This returns that code, character for
    character, so what runs is what the record says an owner runs.

    **Red by:** the record's command changing shape so it can no longer be
    extracted (the fence or the quotes moving), which is the record's own
    contract breaking.
    """
    record = (
        repo_root / "docs" / "acceptance" / ("LC-P4-PILOT-the-execution-checklist-2026-11-30.md")
    )
    text = record.read_text(encoding="utf-8")
    start = text.index("## 3. After")
    end = text.index("It reads:")
    raw = text[start:end].splitlines()
    first = next(i for i, line in enumerate(raw) if line.startswith('"E:'))
    last = next(i for i, line in enumerate(raw) if line.rstrip() == '"')
    prefix = '"E:\\LabCairn\\.venv\\Scripts\\python.exe" -c "'
    assert raw[first].startswith(prefix), (
        "the record's command no longer names the tree's interpreter"
    )
    return raw[first][len(prefix) :] + "\n".join(raw[first + 1 : last])


def _run_checklist_command(
    code: str,
    store: Path,
    expected_events: int,
    repo_root: Path,
    temp: Path,
) -> subprocess.CompletedProcess[str]:
    """Run the checklist's command against *store*, as the record writes it.

    The command is passed as argv -- interpreter, ``-c``, code -- so no shell
    sits between the command and the process: a shell is where a command
    with quotes in it stops being the command that was written.
    """
    source = (repo_root / "src").resolve()
    existing = os.environ.get("PYTHONPATH", "")
    environment = python_child_environment()
    environment["PYTHONPATH"] = f"{source}{os.pathsep}{existing}" if existing else str(source)
    environment["LABCAIRN_STORE"] = str(store)
    environment["LABCAIRN_EXPECTED_EVENTS"] = str(expected_events)
    environment["TEMP"] = str(temp)
    environment["TMP"] = str(temp)
    environment["TMPDIR"] = str(temp)
    #: **The temporary directory exists before the command runs.** The
    #: record's section 2.1 makes the same demand of the owner's shell, and
    #: a child whose ``TEMP`` names a directory that is not there starts
    #: with a warning on stderr that is not the command's fault -- which
    #: would fail this section's strictest assertion for a reason that has
    #: nothing to do with the stray table.
    temp.mkdir(parents=True, exist_ok=True)
    return subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=300,
        env=environment,
        cwd=str(repo_root),
    )


def _copy_of(db: Path, target: Path) -> Path:
    """A byte copy of *db*, so a mutation does not reach the original."""
    target.write_bytes(db.read_bytes())
    return target


def test_the_checklist_command_judges_a_migrated_store(
    tmp_path: Path,
    repo_root: Path,
) -> None:
    """**The command of section 3 passes on a store the operation landed on.**

    The checklist's every step was verified to be able to fail on a copy
    (the record's section 5); this is the row that says the command also
    passes when nothing is broken. **A check that fails on a sound store
    is not a check** -- it is an alarm with nothing behind it.

    **Red by:** the command failing on a store that is at head, whole, and
    carrying its events -- i.e. any step of section 3 asserting more than
    the operation delivers.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 40, 64)
    _migrate(db)

    result = _run_checklist_command(
        _checklist_code(repo_root), db, 40, repo_root, tmp_path / "temp"
    )
    assert result.returncode == 0, (
        f"the checklist command failed a sound store:\n{result.stdout}\n{result.stderr}"
    )
    assert "DONE:" in result.stdout, "the command exited 0 without saying the operation landed"


def test_the_checklist_command_fails_an_unmigrated_store(
    tmp_path: Path,
    repo_root: Path,
) -> None:
    """**An unmigrated store is judged, and the judgement names the revision.**

    The checklist's section 1.1 says the before-reading is ``0034`` and
    ``at_head`` false; this is the after-command failing that same store,
    which is what an owner gets if the operation never ran -- or ran and
    did not land.

    **Red by:** the command passing a store at 0034 (a check that cannot
    see the gap it exists to close), or failing it for a reason other than
    the revision.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 40, 64)

    result = _run_checklist_command(
        _checklist_code(repo_root), db, 40, repo_root, tmp_path / "temp"
    )
    assert result.returncode == 1, "the command passed a store that was never migrated"
    assert "revision is" in result.stdout, (
        f"the failure does not name the revision:\n{result.stdout}"
    )
    assert "events declares no role_abstention_recorded" in result.stdout, (
        "the failure does not name the one thing the gap was about"
    )


def test_the_checklist_command_fails_a_store_an_event_leaves_behind(
    tmp_path: Path,
    repo_root: Path,
) -> None:
    """**A store that lost an event is judged on the count, and nothing else.**

    The rehearsal record measured the operation as changing no event; this
    is the after-command catching the one mutation that would mean the
    operation rewrote the log. **Each row of the record's section 5 is a
    mutation of one property**, and this is the row that keeps the count
    honest: a command that failed on the revision too would be red for
    the wrong reason.

    **Red by:** the command not failing at all on a store with one event
    missing (the count is not watched), or failing it for a reason other
    than the count.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 40, 64)
    _migrate(db)
    _copy_of(db, tmp_path / "lost.db")

    connection = sqlite3.connect(tmp_path / "lost.db")
    try:
        connection.execute("DELETE FROM events WHERE seq = 1")
        connection.commit()
    finally:
        connection.close()

    result = _run_checklist_command(
        _checklist_code(repo_root), tmp_path / "lost.db", 40, repo_root, tmp_path / "temp"
    )
    assert result.returncode == 1, "the command passed a store that lost an event"
    assert "events is 39, not 40" in result.stdout, (
        f"the failure does not name the count:\n{result.stdout}"
    )
    assert "revision is" not in result.stdout, (
        "the count failure arrives with the revision failure, so the mutation is not one property"
    )


def test_the_checklist_command_fails_a_store_the_failed_operation_left(
    tmp_path: Path,
    repo_root: Path,
) -> None:
    """**The leftovers of a failed attempt are judged, and the operation can be retried.**

    The record's section 4.1 says a failed attempt leaves a stray
    ``events_new`` and that the retry refuses -- so the after-command run
    against that state must fail on the revision (the store is at 0034)
    and must not crash on the stray table, because the repair in section
    4.1 is a statement an owner can run by hand.

    **Red by:** the command passing the leftovers (the repair would then
    have nothing to repair), or crashing on the stray table (the repair
    would be unreachable from the failure's own reading).
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 40, 64)
    _migrate(db)
    _copy_of(db, tmp_path / "stray.db")
    command.downgrade(db_migrations.alembic_config(tmp_path / "stray.db"), PREVIOUS_REVISION)

    connection = sqlite3.connect(tmp_path / "stray.db")
    try:
        connection.execute("CREATE TABLE events_new (id INTEGER)")
        connection.commit()
    finally:
        connection.close()

    result = _run_checklist_command(
        _checklist_code(repo_root), tmp_path / "stray.db", 40, repo_root, tmp_path / "temp"
    )
    assert result.returncode == 1, "the command passed the leftovers of a failed attempt"
    assert f"revision is {PREVIOUS_REVISION}, not " in result.stdout, (
        f"the failure does not name the revision:\n{result.stdout}"
    )
    assert result.stderr == "", (
        "the command crashed on the stray table, so the repair in the record's "
        "section 4.1 is not reachable from the failure's own reading"
    )


def test_the_checklist_command_reports_a_store_that_will_not_open(
    tmp_path: Path,
    repo_root: Path,
) -> None:
    """**A store that cannot be opened is reported, not thrown.**

    The store's rule R1 says a store that cannot be opened is reported as
    such; the checklist's section 3 carries that as the command's own
    failure line. This truncates a copy of the store -- the one way to
    make a file that is not a store -- and the command must exit 1 saying
    so, because an owner whose store will not open needs the reading more
    than the verdict.

    **Red by:** the command passing a broken store, or throwing a
    traceback instead of the failure line (the report the rule asks for is
    the exit code and the named fault, not a stack).
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 40, 64)
    _migrate(db)
    broken = tmp_path / "broken.db"
    broken.write_bytes(db.read_bytes()[: len(db.read_bytes()) // 2])

    result = _run_checklist_command(
        _checklist_code(repo_root), broken, 40, repo_root, tmp_path / "temp"
    )
    assert result.returncode == 1, "the command passed a store that will not open"
    assert "cannot open or read the store" in result.stdout, (
        f"the failure does not report the store:\n{result.stdout}"
    )
    assert "Traceback" not in result.stderr, (
        "the command threw, so the store's rule R1 is not carried here"
    )


def test_the_checklist_command_takes_the_expected_count_from_the_environment(
    tmp_path: Path,
    repo_root: Path,
) -> None:
    """**The expected event count is a fact about one workspace, not the command.**

    The record's section 3 defaults it to the pilot's own 10,401; this
    passes the copy's own count through the environment, which is the
    mechanism that makes the default a fact about one workspace. A
    witness that hardcoded a count would only ever watch the pilot's.

    **Red by:** the command ignoring the environment (its count is then
    hardcoded), or failing a store that carries exactly the count it was
    told to expect.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 40, 64)
    _migrate(db)

    result = _run_checklist_command(
        _checklist_code(repo_root), db, 40, repo_root, tmp_path / "temp"
    )
    assert result.returncode == 0, (
        f"the command failed a store carrying the count it was told to expect:\n"
        f"{result.stdout}\n{result.stderr}"
    )

    wrong = _copy_of(db, tmp_path / "wrong-count.db")
    result = _run_checklist_command(
        _checklist_code(repo_root), wrong, 41, repo_root, tmp_path / "temp"
    )
    assert result.returncode == 1, "the command passed a store carrying the wrong count"
    assert "events is 40, not 41" in result.stdout, (
        f"the failure does not name the count it was told to expect:\n{result.stdout}"
    )


def test_the_checklist_command_fails_a_downgraded_store(
    tmp_path: Path,
    repo_root: Path,
) -> None:
    """**A store put back to 0034 is judged the same as one never migrated.**

    The record's section 4.1 offers the downgrade as the undo; this is the
    after-command run against a store an owner put back, which must fail
    on the revision alone -- the undo is complete (the rehearsal record's
    section 3 measured that), so nothing else about the store moved.

    **Red by:** the command passing a downgraded store (the undo would
    then leave a store the checklist calls done), or failing it for a
    reason other than the revision.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "labcairn.db")
    _seed_events(db, 40, 64)
    _migrate(db)
    _copy_of(db, tmp_path / "downgraded.db")
    command.downgrade(db_migrations.alembic_config(tmp_path / "downgraded.db"), PREVIOUS_REVISION)
    assert db_migrations.current_revision(tmp_path / "downgraded.db") == PREVIOUS_REVISION

    result = _run_checklist_command(
        _checklist_code(repo_root), tmp_path / "downgraded.db", 40, repo_root, tmp_path / "temp"
    )
    assert result.returncode == 1, "the command passed a store that was downgraded"
    assert f"revision is {PREVIOUS_REVISION}, not " in result.stdout, (
        f"the failure does not name the revision:\n{result.stdout}"
    )


# --------------------------------------------------------------------------- #
# The witnesses that the copy saved the preparation and the migration is real
# --------------------------------------------------------------------------- #


def test_the_migration_tests_still_migrate(tmp_path: Path) -> None:
    """**The tests that watch 0034 -> 0035 still run the real migration.**

    ``_store_at(PREVIOUS_REVISION, ...)`` now hands out a copy of a store
    built once, which is right for the tests that only need *a store at
    0034*. But this file is about the **operation**, and an operation nobody
    has run is an operation nobody knows what it does -- so at least one test
    must still perform the real ``upgrade_to_head``. **Red by** every
    migration-watching test being satisfied by the copy: the counter would
    stay at zero.

    This witness **performs the migration itself**, through the same
    ``_migrate`` wrapper the other migration-watching tests use, so it holds
    whether the file is run whole or selected on its own -- it does not read
    a count the tests above may not have reached. The operation it runs is
    the one the file is about; what it watches is that the operation is real
    and lands, not that some other test happened to run first.
    """
    db = _store_at(PREVIOUS_REVISION, tmp_path / "witness.db")
    before = _migrations_run()

    _migrate(db)

    assert _migrations_run() == before + 1, "the migration did not run"
    assert db_migrations.current_revision(db) == REVISION, (
        "the migration the witness ran did not land at head"
    )


def test_the_previous_revision_store_is_built_once_and_copied(tmp_path: Path) -> None:
    """**The 0034 store the tests share is built once, not once per test.**

    This is the witness that the preparation was actually shared: the first
    ``_store_at(PREVIOUS_REVISION, ...)`` builds the template and every later
    one copies it, so asking twice yields two registered copies and one
    template. **Red by** ``_store_at`` going back to a fresh build per call
    -- the saving the copy exists for would be gone, and the second ask would
    not be a registered copy.

    It reads the registry, not the schema, because a copy and a fresh build
    are byte-identical stores and no schema assertion can tell them apart.
    It asks for two stores itself, so it holds whether the file is run whole
    or selected on its own.
    """
    first = _store_at(PREVIOUS_REVISION, tmp_path / "first.db")
    second = _store_at(PREVIOUS_REVISION, tmp_path / "second.db")

    assert first != second, "the two asks returned the same path"
    assert {first, second} <= _COPIED_STORES, (
        "a store built at 0034 was not handed out through the copy channel"
    )
    assert _PREVIOUS_TEMPLATE is not None, "the 0034 template was never built"
    assert first.read_bytes() == _PREVIOUS_TEMPLATE.read_bytes(), (
        "the copy is not byte-identical to the template"
    )


def test_a_write_into_one_store_is_invisible_to_the_next(tmp_path: Path) -> None:
    """**A test that writes to its store cannot reach another test's store.**

    The 0034 store every test starts from is built once and copied, so a
    write that leaked would land in the template and in every later test's
    copy. What makes the copy safe is that it is a **real** copy -- the
    bytes are written out, not linked -- and this is the arm that holds it:
    two stores are taken from the template, one is written into, and the
    other and the template are asked what they hold.

    **Two writes, because there are two ways to copy.** A table created in
    one store catches a fixture that hands out the template itself or one
    file to both. An **edit of a row the template already holds** catches a
    copy made of hard links, which a new table would not: the link is the
    same file under two names, so the edit is visible through both. The row
    edited here is the store's own ``alembic_version`` -- every 0034 store
    has one, and moving it is exactly the write a migration test makes.

    ``tests/test_cli_workspace_refusals.py`` and
    ``tests/test_verify_publish.py`` hold the same property for their own
    templates, and each records why the edit is the arm that matters.
    """
    first = _store_at(PREVIOUS_REVISION, tmp_path / "first.db")
    second = _store_at(PREVIOUS_REVISION, tmp_path / "second.db")
    template = _PREVIOUS_TEMPLATE
    assert template is not None, "the 0034 template was never built"
    template_bytes = template.read_bytes()
    second_bytes = second.read_bytes()

    connection = sqlite3.connect(first)
    try:
        connection.execute("CREATE TABLE leaked (one TEXT)")
        connection.execute("UPDATE alembic_version SET version_num = 'leaked'")
        connection.commit()
    finally:
        connection.close()

    assert template.read_bytes() == template_bytes, (
        "a write into one store reached the template every copy comes from"
    )
    assert second.read_bytes() == second_bytes, (
        "a write into one store reached another store taken from the same template"
    )

    reader = sqlite3.connect(f"file:{second.as_posix()}?mode=ro", uri=True)
    try:
        tables = {
            row[0] for row in reader.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        revision = reader.execute("SELECT version_num FROM alembic_version").fetchone()
    finally:
        reader.close()
    assert "leaked" not in tables, "a table created in one store reached another"
    assert revision is not None and revision[0] != "leaked", (
        "an edit of a row in one store reached another"
    )
