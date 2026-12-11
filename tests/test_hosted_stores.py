"""Physical organization stores: creation, scoping and local-mode separation."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import func, select

from labcairn.db.migrations import current_revision, head_revision
from labcairn.db.models import TaskRow
from labcairn.hosted.stores import HostedStoreError, HostedStores
from labcairn.runtime.lifecycle import Task, TaskGoal

pytestmark = pytest.mark.integration


def test_first_use_creates_and_migrates_one_file_per_organization(tmp_path: Path) -> None:
    stores = HostedStores(tmp_path)
    try:
        first = stores.store("org_one")
        second = stores.store("org_two")
        first_task = Task(
            title="first",
            goal=TaskGoal(objective="physical isolation", success_criterion="separate files"),
        )
        second_task = Task(
            title="second",
            goal=TaskGoal(objective="physical isolation", success_criterion="separate files"),
        )
        first.create_task(first_task)
        second.create_task(second_task)
        first.session.close()
        second.session.close()

        first_path = stores.store_path("org_one")
        second_path = stores.store_path("org_two")
        assert first_path.is_file() and second_path.is_file()
        assert first_path != second_path
        assert current_revision(first_path) == head_revision()
        assert current_revision(second_path) == head_revision()

        first = stores.store("org_one")
        second = stores.store("org_two")
        assert first.session.scalar(select(func.count()).select_from(TaskRow)) == 1
        assert second.session.scalar(select(func.count()).select_from(TaskRow)) == 1
        assert first.session.scalar(select(TaskRow.task_id)) == str(first_task.task_id)
        assert second.session.scalar(select(TaskRow.task_id)) == str(second_task.task_id)
        first.session.close()
        second.session.close()
    finally:
        stores.close()


@pytest.mark.parametrize("organization_id", ["../other", "a/b", "", "org.db", "x" * 129])
def test_an_organization_id_cannot_escape_the_hosted_root(
    tmp_path: Path, organization_id: str
) -> None:
    stores = HostedStores(tmp_path)
    with pytest.raises(HostedStoreError) as refusal:
        stores.store_path(organization_id)
    assert refusal.value.reason == "organization_id_invalid"
    assert not (tmp_path.parent / "other.db").exists()


def test_a_task_selection_read_failure_is_not_a_different_task(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stores = HostedStores(tmp_path)
    store = stores.store("org_one")
    try:
        task = Task(
            title="selection",
            goal=TaskGoal(
                objective="hold a selection", success_criterion="read failure is explicit"
            ),
        )
        store.create_task(task)
        stores.select_task("org_one", store, task.task_id)
        selection = tmp_path / "org_one" / "current-task"
        original = Path.read_text

        def denied(path: Path, encoding: str | None = None, errors: str | None = None) -> str:
            if path == selection:
                raise PermissionError("selection denied")
            return original(path, encoding=encoding, errors=errors)

        monkeypatch.setattr(type(selection), "read_text", denied)
        with pytest.raises(HostedStoreError) as refusal:
            stores.current_task("org_one", store)
        assert refusal.value.reason == "hosted_task_selection_unreadable"
    finally:
        store.session.close()
        stores.close()
