"""A store a killed writer left behind, opened by the next connection.

**What this file watches.** The rule is in
``docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md``: *a store's
file family is one unit*. In WAL mode a committed transaction lives in the
``-wal`` until a checkpoint, so the ``-wal`` holds the store's committed rows
and -- before a checkpoint -- its schema too.

So the claim this file tries to falsify is: **after a writer is hard-killed
mid-write, the next connection opens the store, sees every row that writer
committed, finds the schema whole, and can write to it.**

**The kill is a real one.** ``taskkill /F`` on Windows and ``SIGKILL`` on
POSIX terminate the process without unwinding it: no ``finally``, no atexit,
no buffer flush. A writer that was asked to stop politely would prove nothing
about a writer that was killed.

**The child announces the window, and the parent reads it with a deadline.**
The kill has to land in a process that is *mid-write*, so the child does the
writing and the parent reads a line the child prints when it is inside the
window. The read is bounded: a blocking ``readline()`` on a child that never
prints one is how this tree lost two whole-suite runs to a hang, and a child
that has not spoken by the deadline is a failure that says what it saw.

**Two transactions, so the assertions have something to distinguish.** The
child commits one transaction and then opens a second one it never commits.
The committed rows must survive the kill and the uncommitted ones must not.
A witness that only checked "the store opens" would pass for a store that
opened empty, and one that only checked "the committed rows survive" would
pass for a store whose *schema* was gone.

**The next connection is the product's own engine**, not a raw connection: the
rule is about what the product does when it opens a store, and a witness that
used a different opener would measure something the product never does.

**Two of the assertions are about what the store must NOT have lost**, and
they are the ones the tree's earlier remedy broke. The remedy deleted the
``-wal`` as well as the ``-shm``, on the stated ground that the dead writer
"cannot have committed anything the main file lacks". That ground is false:
measured, deleting the ``-wal`` lost the committed rows, and on a store whose
table had been created after the last checkpoint it lost the **table** -- the
next connection read ``no such table: t``.
"""

from __future__ import annotations

import os
import signal
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from child_encoding import (
    CHILD_OUTPUT_ERRORS,
    PYTHON_OUTPUT_ENCODING,
    python_child_environment,
)
from deadline_support import bounded_fast
from sqlalchemy import text

from labcairn.db.session import create_db_engine

#: **The class this file is in.** It watches the store's own boundary -- what a
#: connection may assume about a store it did not create -- so it is the
#: integration class, and the marker says the same thing.
pytestmark = pytest.mark.integration

#: How long the parent waits for the child's window line. The child prints it
#: and then parks, so the wait is for a line that is coming; the deadline is
#: for the child that dies before printing it.
WINDOW_TIMEOUT_SECONDS = 60.0

#: How long the parent waits for the child to be reaped after the kill.
REAP_TIMEOUT_SECONDS = 30.0


#: The child script. It is a string rather than a file because it has to run
#: with this tree's ``src`` on ``PYTHONPATH``, and a child that imports
#: another tree's ``labcairn`` measures that tree instead of this one.
_CHILD = """
import os, sys, time
sys.path.insert(0, os.environ["WITNESS_SRC"])
from sqlalchemy import text
from labcairn.db.session import create_db_engine

db = sys.argv[1]
engine = create_db_engine(db)

# **A COMMITTED transaction.** Its rows must survive the kill.
with engine.connect() as conn:
    conn.execute(text("CREATE TABLE IF NOT EXISTS witness_rows (id INTEGER PRIMARY KEY, v TEXT)"))
    conn.commit()
with engine.connect() as conn:
    for index in range(3):
        conn.execute(
            text("INSERT INTO witness_rows (v) VALUES (:v)"),
            {"v": f"committed-{index}"},
        )
    conn.commit()

# **An UNCOMMITTED transaction**, open at the moment of the kill. Its rows
# must NOT survive -- and must not have to be removed by hand either.
with engine.connect() as conn:
    for index in range(200):
        conn.execute(
            text("INSERT INTO witness_rows (v) VALUES (:v)"),
            {"v": "uncommitted-" + "x" * 4000},
        )
    print("MIDWRITE", flush=True)
    sys.stdout.flush()
    time.sleep(600)

print("DONE", flush=True)
"""


def _child_environment(src: Path) -> dict[str, str]:
    """The environment the child runs in.

    **This tree's ``src`` goes first on ``PYTHONPATH``,** because the
    virtualenv this machine runs carries an editable install that names the
    **main** checkout. Without this, the child would import another tree's
    ``labcairn`` -- and a witness that measures another tree's code proves
    nothing about the tree under test.

    **The encoding is named,** because a parent that reads a child's output
    with the host's code page decodes UTF-8 bytes as cp936, and the failure is
    silent in the worst way.
    """
    environment = python_child_environment()
    existing = os.environ.get("PYTHONPATH", "")
    source = str(src.resolve())
    environment["PYTHONPATH"] = f"{source}{os.pathsep}{existing}" if existing else source
    environment["WITNESS_SRC"] = source
    return environment


def _hard_kill(child: subprocess.Popen[Any]) -> None:
    """Terminate without giving the child a chance to clean up."""
    if os.name == "nt":  # pragma: no cover - platform branch
        bounded_fast(
            ["taskkill", "/F", "/T", "/PID", str(child.pid)],
            capture_output=True,
            check=False,
        )
        return
    sigkill = getattr(signal, "SIGKILL", None)
    assert sigkill is not None
    os.kill(child.pid, sigkill)


def _wait_for_window(child: subprocess.Popen[str]) -> str:
    """Read the child's stdout up to its window line, with a deadline.

    **The deadline is the point of this helper.** A blocking ``readline()``
    waits for a line that a child which never prints one will never produce,
    and the child that never prints one is the child that is *alive* -- parked
    in its window, holding its stdout open. So the read is bounded, and a
    child that has not spoken by then is a failure that says what it saw.
    """
    assert child.stdout is not None
    deadline = time.monotonic() + WINDOW_TIMEOUT_SECONDS
    lines: list[str] = []
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise AssertionError(
                "the child did not reach its window within "
                f"{WINDOW_TIMEOUT_SECONDS:.0f} s; it said:\n" + "".join(lines)
            )
        child.stdout.flush()
        line = _read_line_with_deadline(child, remaining)
        if line is None:
            raise AssertionError(
                "the child's stdout ended before it reached its window; it said:\n" + "".join(lines)
            )
        lines.append(line)
        if "MIDWRITE" in line:
            return "".join(lines)


def _read_line_with_deadline(child: subprocess.Popen[str], timeout: float) -> str | None:
    """Read one line from the child, or ``None`` if the stream ended.

    **The read is on a thread,** because a blocking ``readline()`` on a live
    child's pipe is a way to hang, and the thread is a daemon so a stream that
    is never closed does not keep the interpreter alive.
    """
    import queue
    import threading

    lines: queue.Queue[str | None] = queue.Queue()

    def pump() -> None:
        assert child.stdout is not None
        try:
            while True:
                line = child.stdout.readline()
                if not line:
                    lines.put(None)
                    return
                lines.put(line)
        except Exception:  # pragma: no cover - the stream went away
            lines.put(None)

    threading.Thread(target=pump, daemon=True).start()
    try:
        return lines.get(timeout=timeout)
    except queue.Empty:  # pragma: no cover - the deadline path
        return None


def _kill_a_writer_mid_write(db: Path, src: Path) -> str:
    """Run a child that writes to *db*, kill it mid-write, and reap it.

    Returns what the child said before it was killed, so a failure can show
    the reader what the child saw.
    """
    child = subprocess.Popen(
        [sys.executable, "-c", _CHILD, str(db)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        env=_child_environment(src),
    )
    try:
        said = _wait_for_window(child)
        # Still alive: the window line is printed *before* the park, so its
        # presence proves the child reached the window, but only liveness
        # proves the kill is what ended it.
        assert child.poll() is None, (
            "the child exited on its own instead of parking in its window; "
            "the kill would then prove nothing"
        )
        _hard_kill(child)
        child.wait(timeout=REAP_TIMEOUT_SECONDS)
        assert child.returncode != 0, f"a hard-killed process cannot exit 0; got {child.returncode}"
        return said
    finally:
        if child.poll() is None:  # pragma: no cover - the failure path
            _hard_kill(child)
        if child.stderr is not None:
            child.stderr.close()


def test_a_store_is_built_in_wal_mode(tmp_path: Path) -> None:
    """**The store's journal mode is a property of the store, and it is set
    when the store is built.**

    Before this rule the mode was set by whichever connection opened the store
    first, and the *first* connection to a freshly-migrated store had to write
    the file header to do it. That write is the one that can fail against a
    store a dead writer left behind: the next connection to such a store may
    find a file family still half torn down.

    Measured on 2026-11-29: with the mode left to the first connection, the
    witness failed with **`disk I/O error`** on ``PRAGMA journal_mode=WAL`` --
    the exact error the tree's own records name for a crash-recovery test that
    kills a writer and reopens the database straight away. It is a race, so
    it is rare (one failure in thirteen runs), and this assertion is the
    deterministic half of the same property.

    **Red by:** the store not being in ``wal`` mode once it has been built.
    """
    from labcairn.db.migrations import upgrade_to_head

    db = tmp_path / "labcairn.db"
    upgrade_to_head(db)

    connection = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        mode = connection.execute("PRAGMA journal_mode").fetchone()
    finally:
        connection.close()
    assert mode is not None and mode[0] == "wal", (
        f"a store the migration runner built is in {mode!r} mode, not 'wal'; "
        "the mode was left to whichever connection opened the store first"
    )


def test_the_remedy_keeps_the_wal_and_discards_the_shared_memory_file(
    tmp_path: Path,
) -> None:
    """**The remedy after a killed writer discards the ``-shm`` and keeps the
    ``-wal``.**

    This is the deterministic half of the rule the killed-writer witness
    exercises through the filesystem. A store's file family is one unit, and
    the ``-wal`` is where the committed rows are: in WAL mode a committed
    transaction lives there until a checkpoint, so a ``-wal`` whose writer was
    killed mid-transaction holds **both** the frames that were rolled back
    *and* the frames of every transaction committed before it.

    The tree's earlier remedy deleted both sidecars, on the stated ground that
    the dead writer "cannot have committed anything the main file lacks". That
    ground is false, and the false half is the one the remedy turned on.

    **Red by:** the ``-wal`` being gone after the remedy (the committed data
    was discarded), or the ``-shm`` still being there (the stale mapping is
    the hazard the remedy exists to remove).

    The rule is in
    ``docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md``; the
    helper that carries it is :mod:`store_family_support`.
    """
    from store_family_support import discard_shared_memory_file

    db = tmp_path / "labcairn.db"

    # A store with both sidecars, as a writer leaves it.
    db.write_bytes(b"the store")
    db.with_name(db.name + "-wal").write_bytes(b"the committed data")
    db.with_name(db.name + "-shm").write_bytes(b"the shared-memory index")

    discard_shared_memory_file(db)

    assert db.with_name(db.name + "-wal").exists(), (
        "the remedy discarded the `-wal`; it holds the store's committed rows, "
        "and a writer that was killed mid-transaction committed before it died"
    )
    assert not db.with_name(db.name + "-shm").exists(), (
        "the remedy left the `-shm` behind; it is the file whose stale mapping "
        "is the hazard when a writer was killed on Windows"
    )


def test_a_store_a_killed_writer_left_is_openable_by_the_next_connection(
    tmp_path: Path,
) -> None:
    """**The next connection opens the store, sees the committed rows, finds
    the schema whole, and can write to it.**

    **Red by:** the next connection failing to open the store; a committed row
    missing; the table the writer created missing; the store failing its
    integrity check; the next connection failing to write; or the journal mode
    not being ``wal``.
    """
    src = Path(__file__).resolve().parents[1] / "src"
    db = tmp_path / "labcairn.db"

    # The store is built the way the product builds one, so the child opens a
    # store that is in the mode the product puts it in.
    from labcairn.db.migrations import upgrade_to_head

    upgrade_to_head(db)

    _kill_a_writer_mid_write(db, src)

    # **The next connection is the product's own engine** -- the rule is about
    # what the product does when it opens a store.
    engine = create_db_engine(db)
    try:
        with engine.connect() as connection:
            mode = connection.execute(text("PRAGMA journal_mode")).fetchone()
            assert mode is not None and mode[0] == "wal", (
                f"the store's journal mode after the kill is {mode!r}, not 'wal'"
            )

            # **The schema is whole.** The writer created its table inside the
            # transaction it was killed in, so a store that lost its `-wal`
            # loses the table as well.
            exists = connection.execute(
                text(
                    "SELECT count(*) FROM sqlite_master WHERE type='table' AND name='witness_rows'"
                )
            ).fetchone()
            assert exists is not None and exists[0] == 1, (
                "the table the killed writer created is gone; the store's schema "
                "was lost with its `-wal`"
            )

            # **The committed rows survived.** These are the rows the writer
            # committed before the kill, and they lived in the `-wal` until a
            # checkpoint.
            rows = connection.execute(
                text("SELECT v FROM witness_rows WHERE v LIKE 'committed-%' ORDER BY id")
            ).fetchall()
            committed = [str(row[0]) for row in rows]
            assert committed == ["committed-0", "committed-1", "committed-2"], (
                f"the committed rows did not survive the kill; read {committed!r}"
            )

            # **The uncommitted rows did not.** The writer's second
            # transaction was never committed, so none of it may be visible --
            # and the store must not need a hand to make that true.
            uncommitted = connection.execute(
                text("SELECT count(*) FROM witness_rows WHERE v LIKE 'uncommitted-%'")
            ).fetchone()
            assert uncommitted is not None, "the count of uncommitted rows came back empty"
            assert uncommitted[0] == 0, (
                f"{uncommitted[0]} uncommitted rows are visible; the writer's "
                "open transaction was not rolled back"
            )

            integrity = connection.execute(text("PRAGMA integrity_check")).fetchone()
            assert integrity is not None and integrity[0] == "ok", (
                f"the store failed its integrity check after the kill: {integrity!r}"
            )

        # **The next connection can write.** A store that opens but cannot be
        # written to is not a store the next connection may use.
        with engine.connect() as connection:
            connection.execute(
                text("INSERT INTO witness_rows (v) VALUES ('written-after-the-kill')")
            )
            connection.commit()
        with engine.connect() as connection:
            written = connection.execute(
                text("SELECT count(*) FROM witness_rows WHERE v = 'written-after-the-kill'")
            ).fetchone()
            assert written is not None and written[0] == 1, (
                "the next connection's write did not survive its own commit"
            )
    finally:
        engine.dispose()


def _build_a_store_without_the_mode(db: Path) -> None:
    """Build a store the way the tree built one **before** the rule.

    **This is a real store shape,** not a contrivance: every store built by
    the tree before the mode was set at build time is in SQLite's default
    ``delete`` journal mode, and a store that has been migrated but never
    opened by the product is in it too. The rule has to hold for those
    stores, and it cannot hold for them if the reader is what switches them.

    So this builds the store through alembic directly, exactly as
    ``migrations/env.py`` does, and leaves the journal mode alone.
    """
    from alembic import command

    from labcairn.db import migrations as db_migrations

    config = db_migrations.alembic_config(db)
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db}")
    command.upgrade(config, "head")


def test_a_read_only_connection_does_not_write_to_the_store(tmp_path: Path) -> None:
    """**A read-only engine leaves the store's bytes alone.**

    The other half of the rule: the next connection to a store a dead writer
    left behind is a connection that may be a *reader*, and a reader that
    writes the file header is a reader that can fail against a store whose
    family is half torn down. ``PRAGMA journal_mode=WAL`` writes the header of
    a store that is not already in WAL mode.

    **The store here is deliberately one that is *not* in WAL mode.** A store
    the migration runner built *is* in WAL mode, and against such a store the
    assertion is a no-op that changes nothing -- so a witness built on it
    would pass for a read-only engine that writes. This is the store the rule
    is about: one whose mode was never set, and whose first connection would
    have to write the header to set it.

    **Red by:** the store's journal mode changing across a read-only
    connection; the store's digest changing; or the read-only engine failing
    outright on a store whose file is read-only.
    """
    import hashlib

    db = tmp_path / "labcairn.db"
    _build_a_store_without_the_mode(db)

    def mode_of() -> object:
        connection = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
        try:
            return connection.execute("PRAGMA journal_mode").fetchone()
        finally:
            connection.close()

    def digest() -> str:
        return hashlib.sha256(db.read_bytes()).hexdigest()

    assert mode_of() == ("delete",), (
        f"the store under test is in {mode_of()!r} mode, not 'delete'; the "
        "witness would pass for a read-only engine that writes"
    )

    before = digest()
    engine = create_db_engine(db, readonly=True)
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT count(*) FROM events")).fetchone()
    finally:
        engine.dispose()
    after = digest()
    assert before == after, (
        "a read-only connection changed the store's bytes; it wrote to a store "
        "it was only asked to read"
    )
    assert mode_of() == ("delete",), (
        f"a read-only connection switched the store to {mode_of()!r} mode; the "
        "mode was left to the connection that was only asked to read"
    )

    # **And the same engine on a store it cannot write to.** A reader that
    # insists on writing is a reader that fails on a store whose file is
    # read-only -- which is exactly the shape of a store whose family a dead
    # writer left half mapped.
    db.chmod(0o444)
    try:
        engine = create_db_engine(db, readonly=True)
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT count(*) FROM events")).fetchone()
        finally:
            engine.dispose()
    except Exception as exc:  # pragma: no cover - the failure this guards
        raise AssertionError(
            f"a read-only connection failed on a read-only store: {type(exc).__name__}: {exc}"
        ) from exc
    finally:
        db.chmod(0o644)
