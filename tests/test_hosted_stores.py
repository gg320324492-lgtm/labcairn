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


def test_a_read_store_never_creates_a_missing_organization_file(tmp_path: Path) -> None:
    """A read path refuses a missing tenant file instead of creating an empty one."""
    stores = HostedStores(tmp_path)
    try:
        assert stores.has_organization("org_missing") is False
        with pytest.raises(HostedStoreError) as refusal:
            stores.read_store("org_missing")
        assert refusal.value.reason == "hosted_store_missing"
        assert not stores.store_path("org_missing").exists()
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


def test_a_workspace_binds_the_material_directory_as_a_source_root(tmp_path: Path) -> None:
    """The organization's workspace holds ``materials/`` as a **source** root.

    **The defect this witnesses.** ``HostedStores.workspace`` bound the
    workspace with no ``source_dirs``, so ``materials/`` fell inside the
    output root. ``source.inventory`` and ``source.read`` are restricted to
    ``source`` roots, so every hosted material read answered with an empty
    list while the rows sat in the store — a silent empty answer, not a
    refusal. The batch ingestion already bound the directory; this is the
    same binding for every other read.

    Red when: the binding drops ``source_dirs`` (the directory then resolves
    into the output root and no ``source`` root exists), or the directory is
    not created so ``bind_root``'s strict resolve fails.
    """
    stores = HostedStores(tmp_path)
    try:
        store = stores.store("org_one")
        task = Task(
            title="material",
            goal=TaskGoal(objective="bind the source root", success_criterion="source root exists"),
        )
        created = store.create_task(task)
        store.session.close()

        workspace = stores.workspace("org_one", created.task_id)

        kinds = {root.root_id: root.kind for root in workspace.roots}
        assert kinds.get("source:0") == "source", (
            "the material directory must be bound as a source root; without it "
            "every source.inventory read resolves into output and is refused"
        )
        material_root = next(root for root in workspace.roots if root.root_id == "source:0")
        assert material_root.path == (stores.workspace_root("org_one") / "materials").resolve()
        assert material_root.path.is_dir(), "bind_root resolves strictly, so the directory exists"
    finally:
        stores.close()
