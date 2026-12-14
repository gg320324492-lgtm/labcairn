"""Shared builders and fixtures for the LC-P1-05 store tests.

Not a test module — it defines no ``test_*`` functions. The other store test
files import from it directly, which is how a fixture is shared without a
``tests/conftest.py``: the repository's own convention, per the root
``conftest.py``, is that a test needing more than the three shared fixtures
should build its own "locally and visibly", and a store whose tests each
rebuild a Task by hand in five slightly different ways tests nothing useful.

Everything here is deterministic. Time comes from the ``frozen_now`` fixture
rather than the wall clock, and ids come from :func:`labcairn.core.ids.new_id`
(which is monotonic, not random, within a millisecond) rather than ``uuid4``.
"""

from __future__ import annotations

import hashlib
import shutil
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import Engine, inspect, select
from sqlalchemy.orm import Session, sessionmaker

from labcairn.core.ids import (
    ApprovalId,
    CheckpointId,
    OperationId,
    RunId,
    SourceId,
    StageId,
    TaskId,
    new_id,
)
from labcairn.db.models import WorkspaceRow
from labcairn.db.repository import Clock, TaskStore
from labcairn.db.session import create_db_engine, create_session_factory
from labcairn.material import ingest_bytes
from labcairn.reports.receipt import (
    ArtifactKind,
    ArtifactProducerKind,
    ArtifactReceipt,
    ArtifactStaleness,
)
from labcairn.runtime.lifecycle import Run, RunStatus, Stage, StageStatus, Task, TaskGoal
from labcairn.runtime.operation import (
    Approval,
    ApprovalState,
    Checkpoint,
    Operation,
    OperationState,
    compute_args_digest,
)

pytestmark = pytest.mark.integration

#: A fixed 64-hex content hash. Real-looking but constant, so a test that
#: asserts a hash round-trips is not asserting against a value it generated
#: with the same call it is testing.
STABLE_HASH = hashlib.sha256(b"labcairn-store-test").hexdigest()


def other_hash(seed: str) -> str:
    """A second stable hash, for tests that need two distinct ones."""
    return hashlib.sha256(seed.encode()).hexdigest()


def ensure_workspace(
    session: Session,
    workspace_id: str,
    *,
    title: str | None = None,
    root_dir: str = "workspace",
) -> WorkspaceRow | None:
    """Make ``workspace_id`` name a row, returning it.

    A project's ``workspace_id`` is a foreign key now, so a test that writes
    a project row directly — the store tests do, deliberately, because the
    product's writer for some of these rows lives above them — first needs
    the workspace the row names. The helper is idempotent so a fixture and a
    test may both call it.

    **A store that predates revision 0043 has no ``workspaces`` table and no
    key on the project's ``workspace_id``.** The legacy-row witnesses stage
    against such a store on purpose, so the helper returns ``None`` there
    rather than failing: on that schema the label was never a key, and there
    is nothing to name.
    """
    # The same connection the session already holds: an inspector opened on
    # the engine would want a second connection, and every transaction here
    # takes the write lock at BEGIN, so that second connection waits on this
    # one until SQLite reports the database as locked.
    if not inspect(session.connection()).has_table("workspaces"):
        return None
    existing = session.scalar(select(WorkspaceRow).where(WorkspaceRow.workspace_id == workspace_id))
    if existing is not None:
        return existing
    row = WorkspaceRow(
        workspace_id=workspace_id,
        organization_id="local",
        owner_account_id=None,
        title=title or workspace_id,
        root_dir=root_dir,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    session.add(row)
    session.flush()
    return row


# --------------------------------------------------------------------------- #
# contract builders
# --------------------------------------------------------------------------- #


def make_task(*, title: str = "Test task", now: datetime | None = None) -> Task:
    """A valid Task. ``now`` keeps timestamps deterministic under the frozen clock."""
    stamp = now or datetime(2026, 1, 1, tzinfo=UTC)
    return Task(
        task_id=TaskId(new_id()),
        title=title,
        goal=TaskGoal(
            objective="Establish whether the observation holds.",
            success_criterion="A cited answer, or an honest 'not established'.",
        ),
        created_at=stamp,
        updated_at=stamp,
    )


def make_run(task_id: TaskId, *, attempt: int = 1, now: datetime | None = None) -> Run:
    """A valid Run against *task_id*, already started."""
    return Run(
        run_id=RunId(new_id()),
        task_id=task_id,
        status=RunStatus.RUNNING,
        attempt=attempt,
        started_at=now or datetime(2026, 1, 1, tzinfo=UTC),
    )


def make_stage(
    task_id: TaskId,
    run_id: RunId,
    *,
    name: str = "intake",
    status: StageStatus = StageStatus.ENTERED,
) -> Stage:
    """A valid Stage. ``status`` defaults to entered so ``blocked_reason`` stays legal."""
    return Stage(
        stage_id=StageId(new_id()), task_id=task_id, run_id=run_id, name=name, status=status
    )


def make_operation(
    task_id: TaskId,
    run_id: RunId,
    stage_id: StageId,
    *,
    state: OperationState = OperationState.PLANNED,
    capability: str = "labcairn.sources.read",
    resource_key: str = "materials/input.txt",
    args: dict[str, object] | None = None,
) -> Operation:
    """A valid Operation with a digest computed the way the contract computes it."""
    payload: dict[str, object] = args if args is not None else {"encoding": "utf-8"}
    depends_on = (STABLE_HASH,)
    return Operation(
        operation_id=OperationId(new_id()),
        task_id=task_id,
        run_id=run_id,
        stage_id=stage_id,
        state=state,
        capability=capability,
        resource_key=resource_key,
        depends_on=depends_on,
        args_digest=compute_args_digest(
            task_id=task_id,
            capability=capability,
            resource_key=resource_key,
            args=payload,
            depends_on=depends_on,
        ),
    )


def make_approval(
    task_id: TaskId, operation_id: OperationId, *, now: datetime | None = None
) -> Approval:
    """A pending Approval expiring well after the frozen clock.

    The expiry is a parameter of construction, not of validation: the frozen
    contract deliberately refuses to reach for a wall clock, so a test that
    wanted an already-expired approval has to say so rather than wait.
    """
    stamp = now or datetime(2026, 1, 1, tzinfo=UTC)
    return Approval(
        approval_id=ApprovalId(new_id()),
        task_id=task_id,
        operation_id=operation_id,
        capability="labcairn.sources.write",
        resource_key="outputs/derived.csv",
        args_digest=STABLE_HASH,
        state=ApprovalState.PENDING,
        expires_at=stamp + timedelta(days=7),
    )


def make_checkpoint(
    task_id: TaskId,
    run_id: RunId,
    stage_id: StageId,
    *,
    through_seq: int = 1,
    now: datetime | None = None,
) -> Checkpoint:
    """A valid Checkpoint. ``through_seq`` names a per-Task ``seq``, not a rowid."""
    return Checkpoint(
        checkpoint_id=CheckpointId(new_id()),
        task_id=task_id,
        run_id=run_id,
        stage_id=stage_id,
        through_seq=through_seq,
        material_hashes=(STABLE_HASH,),
        created_at=now or datetime(2026, 1, 1, tzinfo=UTC),
    )


def make_receipt(task_id: TaskId, *, relative_path: str = "outputs/report.md") -> ArtifactReceipt:
    """A valid ArtifactReceipt, matching the frozen reports contract."""
    return ArtifactReceipt(
        receipt_id=f"artifact-{new_id()}",
        task_id=str(task_id),
        kind=ArtifactKind.REPORT,
        relative_path=relative_path,
        content_sha256=STABLE_HASH,
        size_bytes=1234,
        produced_by=ArtifactProducerKind.STAGE,
        producer_id="draft",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        staleness=ArtifactStaleness.CURRENT,
    )


def make_source_id(relative_path: str = "materials/one.csv") -> SourceId:
    """A source id of the shape the ingestion path mints.

    Minted through the public ingestion path rather than assembled by hand, so
    that the id a test binds is the id a real ingestion would have produced. A
    change to the id's form then shows up here, instead of quietly
    invalidating every test that binds a source.
    """
    material = ingest_bytes(
        b"a,b\n1,2\n",
        relative_path=relative_path,
        display_name=relative_path.rsplit("/", 1)[-1],
        ingested_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    return SourceId(material.source.source_id)


# --------------------------------------------------------------------------- #
# environment
# --------------------------------------------------------------------------- #


@dataclass
class StoreEnv:
    """A migrated database and everything bound to it.

    Holds one session by default, because that is how the product uses it: a
    process opens a session and drives the store through it. Tests that need a
    genuinely separate connection — restart, concurrency — ask for
    :meth:`new_session` instead of discovering the difference by accident.
    """

    db_path: Path
    engine: Engine
    factory: sessionmaker[Session]
    session: Session

    def store(self, *, clock: Clock | None = None) -> TaskStore:
        """A TaskStore over this environment's session."""
        return TaskStore(self.session) if clock is None else TaskStore(self.session, clock=clock)

    def new_session(self) -> Session:
        """A second, independent connection to the same database."""
        return self.factory()

    def dispose(self) -> None:
        """Close the engine, simulating a process restart."""
        self.engine.dispose()


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    """A path for a database that does not exist yet.

    Migrating to a path rather than to ``:memory:`` is deliberate. An in-memory
    database has no second connection to reopen, so it cannot express "restart"
    or "two writers", and both are acceptance criteria here.
    """
    return tmp_path / "labcairn.db"


@pytest.fixture
def migrated_db(migrated_database_template: Path, tmp_path: Path) -> Path:
    """A database migrated to head, at :func:`db_path`'s location.

    Takes ``tmp_path`` rather than :func:`db_path` on purpose. Fixtures imported
    into another module do not carry their own dependencies with them, so a
    fixture that builds on another fixture defined here would resolve in this
    module and then fail in the module that imported it. Every fixture below
    therefore depends on ``tmp_path`` alone and builds its own database.

    **It copies the session's migrated template rather than migrating again.**
    The root ``conftest.py`` already migrates one database to head for the
    whole session and hands it out as ``migrated_database_template``; copying
    it costs a fraction of a millisecond where migrating costs about a second
    and a half on a development machine and several times that on the CI's
    Windows runner. **The copy is the same schema** — measured on 2026-12-02
    against a fresh migration, the two agree on every table, index, trigger,
    view, column, foreign key, on ``alembic_version`` and on the journal mode —
    so a test that wants a database *at head* cannot tell the two apart.

    **A test that is about the migration must still migrate.** This fixture is
    for tests that want a database at head, not for tests that want to watch
    it arrive there. ``tests/test_store_migrations.py`` is the one that does
    the latter, and it calls ``upgrade_to_head`` itself.
    """
    path = db_path_for(tmp_path)
    _copy_database(migrated_database_template, path)
    return path


@pytest.fixture
def env(migrated_database_template: Path, tmp_path: Path) -> Iterator[StoreEnv]:
    """A migrated database, an engine on it, and a session factory.

    The engine is disposed at teardown so a Windows test run does not fail to
    remove ``tmp_path`` because a connection is still open on the file.

    **The database is copied from the session's template, not migrated here.**
    See :func:`migrated_db` for why, and for the measurement behind it: on the
    CI's Windows runner this fixture's setup was **78% of the whole
    platform's work**, and copying the template instead of migrating took the
    nine heaviest files from 684 seconds to 146 seconds locally with every
    witness in them still passing. The engine and the session are built on the
    copy, so the copy is what the test sees — a test that needed a database
    *migrated in front of it* would not be able to tell the difference, and
    ``tests/test_store_migrations.py`` is where such a test lives.
    """
    path = db_path_for(tmp_path)
    _copy_database(migrated_database_template, path)
    engine = create_db_engine(path)
    factory = create_session_factory(engine)
    session = factory()
    try:
        yield StoreEnv(db_path=path, engine=engine, factory=factory, session=session)
    finally:
        session.close()
        engine.dispose()


def _copy_database(template: Path, target: Path) -> Path:
    """``target``, a copy of a database already at head.

    **The copy is the point.** A test that wants a database at head does not
    need the schema built in front of it; it needs the schema. Copying the
    template gives each test its own database, exactly as migrating gave each
    test its own database, and does it in a thousandth of the time.

    **It copies rather than links, and it copies the bytes.** A hard link
    would be one file under two names, and a test that wrote to it would be
    writing to the next test's database.

    **It is a local helper rather than the root ``conftest.py``'s
    ``migrated_database_from``**, and the reason is a child process.
    ``tests/test_drill_rewrite_interrupted.py`` and
    ``tests/test_drill_interrupted_writes.py`` spawn a child interpreter that
    puts ``tests/`` on its ``sys.path`` and imports this module — and the root
    ``conftest.py`` is **not** on that path, so a module-level
    ``from conftest import ...`` here made the child die with
    ``ModuleNotFoundError: No module named 'conftest'``. The drill children
    are the reason the helper lives here.
    """
    shutil.copy2(template, target)
    return target


def db_path_for(tmp_path: Path) -> Path:
    """The one database path all the store fixtures share for a test."""
    return tmp_path / "labcairn.db"


@pytest.fixture
def frozen_clock(frozen_now: datetime) -> Clock:
    """A clock that returns the frozen time, matching the repository rule that
    no test reads a wall clock."""
    return lambda: frozen_now
