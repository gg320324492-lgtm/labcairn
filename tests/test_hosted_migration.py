"""The local-to-hosted adoption: copy, conflict refusal, and safe re-run."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import select

from labcairn.db.migrations import upgrade_to_head
from labcairn.db.models import TaskRow
from labcairn.db.repository import TaskStore
from labcairn.db.session import create_db_engine, create_session_factory
from labcairn.hosted.migration import AdoptionRefusedError, adopt_workspace
from labcairn.hosted.stores import HostedStores
from labcairn.runtime.lifecycle import Task, TaskGoal

pytestmark = pytest.mark.integration


def _local_workspace(root: Path, title: str) -> Task:
    root.mkdir(parents=True, exist_ok=True)
    database = root / "labcairn.db"
    upgrade_to_head(database)
    engine = create_db_engine(database)
    session = create_session_factory(engine)()
    task = Task(title=title, goal=TaskGoal(objective="adopt", success_criterion="exact rows"))
    TaskStore(session).create_task(task)
    session.close()
    engine.dispose()
    return task


def test_adoption_copies_and_verifies_every_table(tmp_path: Path) -> None:
    task = _local_workspace(tmp_path / "local", "local task")
    report = adopt_workspace(
        source_root=tmp_path / "local", hosted_root=tmp_path / "hosted", organization_id="org_one"
    )
    assert report.adopted is True
    assert Path(report.destination).is_file()
    assert any(table.name == "tasks" and table.count == 1 for table in report.tables)
    assert any(table.name == "events" and table.count == 1 for table in report.tables)
    stores = HostedStores(tmp_path / "hosted")
    try:
        store = stores.store("org_one")
        assert store.session.scalar(
            select(TaskRow.task_id).where(TaskRow.task_id == str(task.task_id))
        ) == str(task.task_id)
        store.session.close()
    finally:
        stores.close()


def test_an_identical_re_run_is_a_no_op(tmp_path: Path) -> None:
    _local_workspace(tmp_path / "local", "local task")
    first = adopt_workspace(
        source_root=tmp_path / "local", hosted_root=tmp_path / "hosted", organization_id="org_one"
    )
    destination = Path(first.destination)
    before = destination.stat().st_mtime_ns
    second = adopt_workspace(
        source_root=tmp_path / "local", hosted_root=tmp_path / "hosted", organization_id="org_one"
    )
    assert second.adopted is False
    assert destination.stat().st_mtime_ns == before
    assert first.digest == second.digest


def test_re_run_after_hosted_identity_is_written_is_a_no_op(tmp_path: Path) -> None:
    from datetime import UTC, datetime

    from labcairn.hosted.stores import OrganizationIdentity

    _local_workspace(tmp_path / "local", "local task")
    first = adopt_workspace(
        source_root=tmp_path / "local", hosted_root=tmp_path / "hosted", organization_id="org_one"
    )
    stores = HostedStores(tmp_path / "hosted")
    try:
        store = stores.store("org_one")
        stores.ensure_organization(
            OrganizationIdentity("org_one", "Organization", datetime(2026, 12, 12, tzinfo=UTC)),
            store,
        )
        store.session.close()
    finally:
        stores.close()
    second = adopt_workspace(
        source_root=tmp_path / "local", hosted_root=tmp_path / "hosted", organization_id="org_one"
    )
    assert first.adopted is True
    assert second.adopted is False


def test_a_different_existing_store_is_refused_without_overwriting(tmp_path: Path) -> None:
    _local_workspace(tmp_path / "local", "local task")
    report = adopt_workspace(
        source_root=tmp_path / "local", hosted_root=tmp_path / "hosted", organization_id="org_one"
    )
    destination = Path(report.destination)
    before = destination.read_bytes()
    (tmp_path / "local" / "labcairn.db").unlink()
    _local_workspace(tmp_path / "local", "different local task")
    with pytest.raises(AdoptionRefusedError) as refusal:
        adopt_workspace(
            source_root=tmp_path / "local",
            hosted_root=tmp_path / "hosted",
            organization_id="org_one",
        )
    assert refusal.value.reason == "hosted_store_conflict"
    assert destination.read_bytes() == before


def test_a_missing_local_store_is_refused(tmp_path: Path) -> None:
    with pytest.raises(AdoptionRefusedError) as refusal:
        adopt_workspace(
            source_root=tmp_path / "missing",
            hosted_root=tmp_path / "hosted",
            organization_id="org_one",
        )
    assert refusal.value.reason == "local_store_missing"


def test_an_organization_id_cannot_escape_the_hosted_root(tmp_path: Path) -> None:
    _local_workspace(tmp_path / "local", "local task")
    with pytest.raises(AdoptionRefusedError) as refusal:
        adopt_workspace(
            source_root=tmp_path / "local",
            hosted_root=tmp_path / "hosted",
            organization_id="../org_one",
        )
    assert refusal.value.reason == "organization_id_invalid"
