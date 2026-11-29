"""Engine construction: three pragmas and one ``BEGIN`` clause.

Getting ``BEGIN IMMEDIATE`` to actually reach SQLite needed two settings, and
one of the three below turned out on measurement not to be load-bearing. Both
facts are recorded here because the first version of this docstring asserted
the wrong one.

**1. ``BEGIN IMMEDIATE`` on SQLAlchemy's ``begin`` event.** SQLAlchemy's default
is a *deferred* ``BEGIN``, and a deferred transaction takes the write lock only
at its first write. That is exactly the read-then-write upgrade ADR-0003 C3
forbids: two connections both read, both try to write, and one fails with
``SQLITE_BUSY`` instead of waiting. ``IMMEDIATE`` takes the write lock up front,
so the loser waits at the lock rather than failing at the upgrade. This one is
load-bearing and is asserted directly by
``tests/test_store_concurrency.py::test_the_write_lock_is_taken_before_the_first_read``.

**2. ``isolation_level = None`` — defensive, and measurably *not* required.**
This was originally documented as the fix for ``cannot start a transaction
within a transaction``: Python's ``sqlite3`` runs in legacy mode by default and
opens a deferred transaction implicitly before the first DML. That reasoning is
**wrong**, and removing the setting was tried to check it — 50 tests still pass
without it. The reason is that pysqlite decides whether to inject a ``BEGIN``
from ``sqlite3_get_autocommit()``: once ``BEGIN IMMEDIATE`` has opened a
transaction, the driver sees one is already active and does not issue a second.
Verified against a raw connection, not inferred.

It is kept anyway, for the property the failed reasoning was reaching for: with
it unset, the DBAPI connection's own ``commit()``/``rollback()`` and implicit
transaction handling become a second authority over transaction boundaries, one
SQLAlchemy does not control. Setting it to ``None`` removes that second
authority outright. Cheap insurance, honestly labelled as such.

**3. ``PRAGMA foreign_keys = ON`` per connection.** SQLite ships with foreign
key enforcement **off**, and it is a per-connection pragma, not a database one.
Without this line every ``ForeignKey`` in :mod:`labcairn.db.models` is
documentation. The deferred constraints on ``events`` — the ones that let an
event be inserted before the state row it describes — are enforced at COMMIT
under this pragma. Asserted by
``tests/test_store_atomicity.py::test_a_dangling_reference_is_caught_at_commit``.

``WAL`` is set for concurrency: it lets readers proceed while a writer holds the
write lock, and it is what makes the multi-threaded ``seq`` allocation test
meaningful rather than a test of ``SQLITE_BUSY``. ``busy_timeout`` turns lock
contention into a wait rather than an immediate error, because ``BEGIN
IMMEDIATE`` failing fast is correct behaviour but makes a concurrent writer look
like a bug.

**4. A read-only engine is deferred, and SQLite enforces that it stays read-only.**
``BEGIN IMMEDIATE`` is a property of a *write* transaction, but the clause above
is installed on the engine, and an engine serves reads too — so every read also
took the write lock and waited behind any open writer. WAL was already doing its
job (measured: a deferred read on a raw connection completed in 6 ms while a
writer held ``BEGIN IMMEDIATE``); the lock came from the read's own ``BEGIN
IMMEDIATE``, not from the journal mode.

:func:`create_db_engine` therefore takes ``readonly=True`` for engines that only
read. Such an engine issues a plain deferred ``BEGIN`` and sets ``PRAGMA
query_only=ON`` on every connection. The two are deliberately redundant: the
deferred ``BEGIN`` is what lets the read take a snapshot instead of the write
lock, and ``query_only`` makes SQLite itself refuse a write on that connection,
so a read-only session handed to code that writes fails loudly instead of
silently upgrading to a write transaction. The write engine is unchanged and
still takes the write lock before its first read, which is ADR-0003 C3.

The pragma order here matters for the read-only engine as well: ``query_only``
is set **after** ``journal_mode=WAL``, because switching a database out of
rollback-journal mode writes the file header.

**5. A read-only engine does not assert the journal mode -- it reads it.**
This is the fifth thing the session setup does, and it is the one that came
out of a measurement rather than out of a design.

``PRAGMA journal_mode=WAL`` **writes the file header** when the store is not
already in WAL mode. So a connection that only reads, and that asserts the
mode, **writes to the store it was asked to read**. Measured on 2026-11-29:
the read-only engine's pragma **changed the store's bytes** (sha256
``3ad47442ed65ea426ba5397139697709`` -> ``a49da6a2db61a898701eb23221bdd047``),
and on a store whose file is read-only the read-only engine **failed outright**
with ``attempt to write a readonly database``.

That write is the one that can fail against a store a dead writer left behind:
the next connection to such a store is a connection that may write the
header, against a file family the dead writer still had mapped. So the
read-only engine now **reads** the journal mode (``PRAGMA journal_mode``, with
no argument) and leaves it alone.

**The write engine still asserts it**, for two reasons that are both
measured. First, a store that is not yet in WAL mode needs to be put there,
and the write engine is about to take the write lock anyway. Second, the
assertion is a no-op for a store that *is* in WAL mode -- measured at 0.0 ms,
and it does **not** take the write lock, which a plain write under the same
held lock does (that one fails with ``database is locked``).

**The store's mode is set once, at build time.** A store the migration runner
built starts in the default ``delete`` journal mode -- measured -- so the
mode was a property of *whichever connection opened the store first*, and the
first product connection to a freshly-migrated store wrote the header.
:func:`labcairn.db.migrations.upgrade_to_head` now sets the mode when it
builds the store, so the mode belongs to the store.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Final

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

#: How long a writer waits for the write lock before raising ``database is
#: locked``. Long enough that a burst of concurrent writers serialises cleanly;
#: short enough that a genuinely wedged writer is reported rather than hanging.
DEFAULT_BUSY_TIMEOUT_MS: Final[int] = 10_000


def create_db_engine(
    url: str | Path,
    *,
    busy_timeout_ms: int = DEFAULT_BUSY_TIMEOUT_MS,
    echo: bool = False,
    readonly: bool = False,
) -> Engine:
    """An engine configured for ADR-0003 C3's transaction boundary.

    *url* may be a path or a ``sqlite:///`` URL. ``check_same_thread=False`` is
    required because a SQLite connection belongs to the thread that made it and
    the concurrency tests legitimately use one engine from several threads; SQLAlchemy's
    pool still hands each thread its own connection, so this does not make a
    connection shared *within* a thread.

    With ``readonly=True`` the engine opens deferred transactions (a read does
    not take the write lock) and every connection carries ``PRAGMA
    query_only=ON``, so a write is refused by SQLite rather than silently
    turning the read into a write transaction. A read-only engine must not be
    used to write, and cannot be; sessions that write belong on an engine built
    with the default ``readonly=False``.
    """
    resolved = str(url)
    if "://" not in resolved:
        resolved = f"sqlite:///{resolved}"

    engine = create_engine(
        resolved,
        echo=echo,
        future=True,
        connect_args={
            "check_same_thread": False,
            "timeout": busy_timeout_ms / 1000,
            # Step 1 above: stop the driver emitting its own BEGIN.
            "isolation_level": None,
        },
    )

    @event.listens_for(engine, "connect")
    def _configure_connection(dbapi_connection: Any, connection_record: Any) -> None:
        cursor = dbapi_connection.cursor()
        try:
            # Off by default in SQLite. Without this every ForeignKey in the
            # models module is inert prose.
            cursor.execute("PRAGMA foreign_keys=ON")
            # **busy_timeout before journal_mode, and the order matters.**
            #
            # Switching to WAL may need to take a lock on the database, and if
            # another process still holds the WAL shared-memory file it waits.
            # With no busy timeout set yet, that wait is reported immediately as
            # `disk I/O error` — the failure a crash-recovery test hits when it
            # kills a writer and reopens the database straight away.
            #
            # Measured, not reasoned about: AT-7 failed roughly two runs in five
            # with exactly that error on this line, and only the ordering was
            # wrong. The other pragmas are order-independent.
            cursor.execute(f"PRAGMA busy_timeout={int(busy_timeout_ms)}")
            # Readers do not block the writer. Persistent in the database file.
            #
            # **A read-only engine does not assert the mode -- it reads it.**
            # Asserting it writes the file header of a store that is not yet
            # in WAL mode, and a connection that only reads must not write.
            # Measured: the assertion changed the store's bytes, and on a
            # read-only file it failed with "attempt to write a readonly
            # database". The write engine still asserts it: it is about to
            # take the write lock anyway, and for a store already in WAL mode
            # the assertion is a 0.0 ms no-op that takes no lock.
            if readonly:
                cursor.execute("PRAGMA journal_mode")
            else:
                cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
            if readonly:
                # After journal_mode: switching a database into WAL writes the
                # file header, and query_only would refuse that write.
                cursor.execute("PRAGMA query_only=ON")
        finally:
            cursor.close()

    @event.listens_for(engine, "begin")
    def _begin(connection: Any) -> None:
        # Step 2 above. Deliberately raw: SQLAlchemy has no portable spelling
        # of "BEGIN IMMEDIATE", and the whole point of C3 is this exact clause.
        # A read-only engine takes a deferred BEGIN instead, so its read is a
        # snapshot and not a second claimant of the write lock; query_only is
        # what keeps that deferred transaction from ever being upgraded.
        connection.exec_driver_sql("BEGIN" if readonly else "BEGIN IMMEDIATE")

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """A session factory bound to *engine*.

    ``expire_on_commit=False`` so objects stay readable after COMMIT without a
    refresh; without it, reading an attribute after commit silently issues a
    SELECT on a session that may already be closed.
    """
    return sessionmaker(bind=engine, expire_on_commit=False, future=True)


@contextmanager
def session_scope(factory: sessionmaker[Session]) -> Iterator[Session]:
    """A session that commits on clean exit and rolls back on any exception."""
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
