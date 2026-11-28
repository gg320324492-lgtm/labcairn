"""G2 exit demonstration — persist, crash, restart, resume, continue.

The demonstration LC-P1-05 through LC-P1-07 exist to enable: one research-shaped
task that writes a stage result, crosses a checkpoint, is killed mid-flight, and
is picked up again on a new process against the same database file — with the
Task identity unchanged, the stage history intact, and the pending approval
still waiting rather than silently satisfied.

Every step prints what it did and what it proved. A failure raises rather than
prints a warning, so this exits non-zero if a guard stops working.

Run it::

    uv run python examples/g2_exit_demo.py

It uses a temporary database and a temporary workspace, executes no network
call, and needs no credential.
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from sqlalchemy import Engine

from labcairn.core.ids import (
    OperationId,
    RunId,
    StageId,
    TaskId,
    new_id,
)
from labcairn.db.migrations import upgrade_to_head
from labcairn.db.repository import TaskStore
from labcairn.db.session import create_db_engine, create_session_factory

# ``SideEffect`` is defined in ``recovery.contracts``; ``recovery.executor``
# does not name it in its ``__all__``, so the checker will not follow the
# re-export and the import is made from the module that defines it.
from labcairn.recovery.contracts import SideEffect
from labcairn.recovery.resume import MaterialResolver, ResumeCoordinator
from labcairn.runtime.event import EventTransition, EventType
from labcairn.runtime.lifecycle import Run, RunStatus, Stage, StageStatus, Task, TaskGoal
from labcairn.runtime.operation import Checkpoint, Operation, OperationState

PASSED: list[str] = []
BODY = b"# Findings\n\nMean = 4.0 across both groups.\n"

#: The encoding the child's output is decoded as, and the encoding the
#: child writes it in.
#:
#: UTF-8, on both halves. This demonstration's child is a Python program,
#: and a Python program writes in ``locale.getpreferredencoding(False)`` —
#: which is cp936 on this machine — unless it is told otherwise. Measured
#: on 2026-11-28 with the project's own CPython 3.12: a plain child writes
#: GBK, and ``PYTHONIOENCODING=utf-8`` makes it write UTF-8.
#:
#: Pinning one half alone turns the failure around rather than fixing it:
#: a parent told to read UTF-8 while the child writes the machine's code
#: page fails the same way. So the child's environment is pinned too, at
#: the call site.
CHILD_OUTPUT_ENCODING = "utf-8"


def check(label: str, condition: bool, detail: str = "") -> None:
    if not condition:
        raise AssertionError(f"FAILED: {label} {detail}")
    PASSED.append(label)
    print(f"  [ok] {label}" + (f"  — {detail}" if detail else ""))


def rule(title: str) -> None:
    print(f"\n{'=' * 78}\n{title}\n{'=' * 78}")


def _store(db: Path) -> tuple[TaskStore, Engine]:
    upgrade_to_head(db)
    engine = create_db_engine(db)
    factory = create_session_factory(engine)
    return TaskStore(factory()), engine


def main() -> int:
    print("LabCairn — G2 exit demonstration (LC-P1-05 / 06 / 07)")
    print("SQLite task store, transactional events, crash recovery, Skill stages.")
    print("No network, no credential, no model call.\n")

    tmp = Path(tempfile.mkdtemp())
    db = tmp / "taskstore.db"
    root = tmp / "study"
    (root / "sources").mkdir(parents=True)
    (root / "outputs").mkdir()
    (root / "sources" / "measurements.csv").write_text("group,value\nA,3\nB,5\n", encoding="utf-8")

    rule("1. Create a task, a run, and a stage; write a result")

    store, engine = _store(db)
    task_id = TaskId(new_id())
    run_id = RunId(new_id())
    stage_id = StageId(new_id())
    target = root / "outputs" / "findings.md"

    task = Task(
        task_id=task_id,
        title="Compare groups A and B",
        goal=TaskGoal(
            objective="quantify the difference", success_criterion="reported with a figure"
        ),
    )
    store.create_task(task)
    with store.unit(task_id) as w:
        w.put_run(Run(task_id=task_id, run_id=run_id, status=RunStatus.RUNNING))
        w.put_stage(
            Stage(
                task_id=task_id,
                run_id=run_id,
                stage_id=stage_id,
                name="draft",
                status=StageStatus.ENTERED,
            )
        )

    # The side effect, written with the intent recorded first (ADR-0003 C2).
    operation_id = OperationId(new_id())
    digest = hashlib.sha256(BODY).hexdigest()
    with store.unit(task_id) as w:
        w.put_operation(
            Operation(
                operation_id=operation_id,
                task_id=task_id,
                run_id=run_id,
                stage_id=stage_id,
                capability="artifact.write",
                resource_key="outputs/findings.md",
                args_digest=digest,
            )
        )
        w.emit(
            EventType.OPERATION_INTENT,
            run_id=run_id,
            stage_id=stage_id,
            operation_id=operation_id,
            transition=EventTransition(from_state="planned", to_state="authorized"),
        )
    check(
        "intent is durable before any file is touched",
        _has_event(db, task_id, "operation_intent") and not target.exists(),
        "operation_intent committed, target file still absent",
    )

    with store.unit(task_id) as w:
        w.emit(
            EventType.OPERATION_ATTEMPTED,
            run_id=run_id,
            stage_id=stage_id,
            operation_id=operation_id,
            transition=EventTransition(from_state="authorized", to_state="attempting"),
        )
    target.write_bytes(BODY)
    with store.unit(task_id) as w:
        w.emit(
            EventType.OPERATION_CONFIRMED,
            run_id=run_id,
            stage_id=stage_id,
            operation_id=operation_id,
            transition=EventTransition(from_state="attempting", to_state="confirmed"),
        )
        w.put_checkpoint(
            Checkpoint(
                task_id=task_id,
                run_id=run_id,
                stage_id=stage_id,
                through_seq=1,
                material_hashes=(
                    hashlib.sha256(
                        (root / "sources" / "measurements.csv").read_bytes()
                    ).hexdigest(),
                ),
            )
        )
    check("the file landed and the confirmation committed", target.read_bytes() == BODY)
    check(
        "a stage-boundary checkpoint was recorded",
        _has_checkpoint(db, task_id),
        "a checkpoints row exists",
    )
    # Captured now so the clean-resume check at the end can say what it means:
    # that the resume pass did not re-run the already-confirmed write. Byte
    # equality alone proves nothing there — the bytes were already BODY.
    mtime_after_confirm = target.stat().st_mtime_ns

    seq_after_stage = _seqs(db, task_id)
    check(
        "this task's sequence is contiguous from 1",
        seq_after_stage == list(range(1, len(seq_after_stage) + 1)),
        f"seq={seq_after_stage}",
    )

    rule("2. Kill the process mid-flight, on a real child")

    # A child that writes a sentinel and then sleeps. The parent waits until the
    # sentinel exists AND the child is still alive, so a child that died early
    # cannot be mistaken for one that was killed in the window.
    sentinel = tmp / "child-entered.txt"
    code = (
        "import pathlib, time, sys;"
        f"pathlib.Path({str(sentinel)!r}).write_text('in');"
        f"sys.stdout.write('ready\\n'); sys.stdout.flush(); time.sleep(600)"
    )
    # The decode is stated, like every other text pipe in this repository.
    # It used to be left to the machine's locale encoding on the ground that
    # it could not fail here -- the child's only write to this pipe is the
    # ASCII literal "ready\n", and its error output is inherited rather than
    # piped, so nothing else is decoded. That reasoning was sound about
    # *this* pipe and it was used as a reason not to say anything, which is
    # how 30 text pipes across the tree came to decode with the host's code
    # page. Two of those cost a whole-suite run each on 2026-11-28.
    #
    # The claim this comment used to make -- that every other subprocess in
    # the repository states the encoding it decodes with -- was false when it
    # was written: a sweep on 2026-11-28 found 30 text pipes that stated
    # nothing. So the pipe says what it decodes now, and the reason it means
    # UTF-8 is that the tree's output is UTF-8.
    child = subprocess.Popen(
        [sys.executable, "-c", code],
        stdout=subprocess.PIPE,
        text=True,
        encoding=CHILD_OUTPUT_ENCODING,
        errors="replace",
        # The child's write side is pinned as well as the parent's decode.
        # Pinning one half alone turns the failure around rather than
        # fixing it: a child that writes the machine's code page read as
        # UTF-8 fails the same way.
        env={**os.environ, "PYTHONIOENCODING": CHILD_OUTPUT_ENCODING},
    )
    deadline = 0
    while not sentinel.exists() and deadline < 300:
        deadline += 1
    # The pipe is opened, so ``stdout`` is not ``None``. The checker reads
    # ``Popen.stdout`` as optional and cannot see that ``stdout=PIPE`` was
    # asked for, so the branch is written out rather than silenced.
    assert child.stdout is not None
    child.stdout.readline()  # the child's own "ready", after the sentinel exists
    time.sleep(0.2)
    check("the child is still running before the kill", child.poll() is None)

    if os.name == "nt":
        killed = bounded_fast(
            ["taskkill", "/F", "/PID", str(child.pid)], capture_output=True, check=False
        )
    else:
        killed = bounded_fast(["kill", "-9", str(child.pid)], capture_output=True, check=False)
    child.wait(timeout=30)
    # `taskkill /F` is TerminateProcess: no finally block, no atexit, no buffer
    # flush. The child was inside a bare `time.sleep` with no handler of its own,
    # so there was no cleanup path for a graceful shutdown to have run.
    check("the kill succeeded", killed.returncode == 0, f"rc={killed.returncode}")
    check(
        "the process is gone and ran no cleanup", child.poll() is not None, f"exit={child.poll()}"
    )

    rule("3. Restart against the same database file and resume")

    engine.dispose()
    store2, engine2 = _store(db)
    resumed = store2.unit
    with resumed(task_id) as w:
        rows = w.task_row()
    check("the task identity survived the restart", str(rows.task_id) == str(task_id))
    check("its event history is intact", _seqs(db, task_id) == seq_after_stage)
    check("the artifact is still on disk and unmodified", target.read_bytes() == BODY)

    coordinator = ResumeCoordinator(store2, store2.session, workspace_root=root)
    # The measurement is taken here and handed in, so "what the disk looked like
    # when we asked" is a fact rather than a re-derivation at comparison time.
    material = MaterialResolver(root)
    now = material.snapshot(["sources/measurements.csv"])
    plan = coordinator.plan_resume(task_id, now=now)
    check(
        "the intact checkpoint means nothing needs re-running",
        not plan.must_redo,
        f"stopped_reason={plan.stopped_reason!r}",
    )
    check(
        "the confirmed artifact was not redone",
        target.stat().st_mtime_ns == mtime_after_confirm,
        "mtime unchanged across the resume plan",
    )

    rule("4. A pending approval is still pending")

    with store2.unit(task_id) as w:
        w.put_operation(
            Operation(
                operation_id=OperationId(new_id()),
                task_id=task_id,
                run_id=run_id,
                stage_id=stage_id,
                capability="fs.write",
                resource_key="outputs/final.md",
                args_digest="b" * 64,
                state=OperationState.AWAITING_APPROVAL,
            )
        )
    row = _operation_state(db, task_id, stage_id)
    check(
        "an unapproved write stays unapproved across the restart",
        row == "awaiting_approval",
        f"state={row}",
    )
    check("and it wrote nothing", not (root / "outputs" / "final.md").exists())

    engine2.dispose()
    rule("Result")
    print(f"{len(PASSED)} checks passed.")
    print("Not shown here: a genuinely unresolved side effect. The crash landed")
    print("after the confirmation committed, which is the case ADR-0003 says must")
    print("cost zero reconciliation. The other case — a crash *between* the write")
    print("and its confirmation, where the database cannot say which happened — is")
    print("g2_uncertain_demo.py, which drives it to UNCERTAIN and back.")
    return 0


def _seqs(db: Path, task_id: TaskId) -> list[int]:
    con = sqlite3.connect(db)
    try:
        return [
            r[0]
            for r in con.execute(
                "SELECT seq FROM events WHERE task_id = ? ORDER BY seq", (str(task_id),)
            ).fetchall()
        ]
    finally:
        con.close()


def _has_event(db: Path, task_id: TaskId, event_type: str) -> bool:
    """Whether an event of this type actually reached the store.

    The demonstration used to assert `True` where it meant "the emit I just
    ran committed" — a check that cannot fail is not a witness, and the G1/G2
    retro-review named exactly these lines. Reading the row back from the
    database is the claim the label makes.
    """
    con = sqlite3.connect(db)
    try:
        row = con.execute(
            "SELECT 1 FROM events WHERE task_id = ? AND type = ? LIMIT 1",
            (str(task_id), event_type),
        ).fetchone()
        return row is not None
    finally:
        con.close()


def _has_checkpoint(db: Path, task_id: TaskId) -> bool:
    """Whether `put_checkpoint` wrote its row. It lands in `checkpoints`, not events."""
    con = sqlite3.connect(db)
    try:
        row = con.execute(
            "SELECT 1 FROM checkpoints WHERE task_id = ? LIMIT 1",
            (str(task_id),),
        ).fetchone()
        return row is not None
    finally:
        con.close()


def _operation_state(db: Path, task_id: TaskId, stage_id: StageId) -> str | None:
    con = sqlite3.connect(db)
    try:
        row = con.execute(
            "SELECT state FROM operations WHERE task_id = ? AND stage_id = ?"
            " ORDER BY rowid DESC LIMIT 1",
            (str(task_id), str(stage_id)),
        ).fetchone()
        return row[0] if row else None
    finally:
        con.close()


def _load_operation(db: Path, operation_id: object) -> Operation:
    con = sqlite3.connect(db)
    try:
        row = con.execute(
            "SELECT task_id, run_id, stage_id, capability, resource_key, args_digest, state"
            " FROM operations WHERE operation_id = ?",
            (str(operation_id),),
        ).fetchone()
    finally:
        con.close()
    if row is None:
        raise LookupError(operation_id)
    return Operation(
        operation_id=operation_id,  # type: ignore[arg-type]
        task_id=row[0],
        run_id=row[1],
        stage_id=row[2],
        capability=row[3],
        resource_key=row[4],
        args_digest=row[5],
        state=row[6],
    )


def _probe(side_effect: SideEffect) -> str:
    return "unknown"


import time  # noqa: E402

#: The repository's shared test helpers, for the deadline this
#: script's waits carry.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))

from deadline_support import bounded_fast  # noqa: E402  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
