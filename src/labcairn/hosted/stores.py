"""Physical tenant stores: one SQLite file for each organization.

The organization id is a domain identity, never a request-selected path. The
resolver accepts one only after the account service has authenticated a session
and read its membership. A hosted root holds ``<organization_id>.db`` and an
organization-private workspace directory; the local-first path never constructs
this resolver.
"""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from sqlalchemy import Engine, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from labcairn.accounts.models import OrganizationRow
from labcairn.core.ids import TaskId, parse_task_id
from labcairn.db.migrations import MigrationsUnavailableError, upgrade_to_head
from labcairn.db.models import TaskRow
from labcairn.db.repository import TaskStore
from labcairn.db.session import create_db_engine, create_session_factory
from labcairn.hosted.errors import HostedStoreError
from labcairn.workspace.roots import Workspace

_ORGANIZATION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$")
_RESERVED_ORGANIZATIONS = frozenset({"accounts", "accounts-workspace"})
_EMPTY_TASK_ID = parse_task_id("00000000-0000-7000-8000-000000000000")

#: The directory a hosted organization's material is copied into, and the
#: source root every material read is bound through. The batch ingestion names
#: the same directory; keeping the name here too lets every other read bind it.
_MATERIAL_DIRECTORY = "materials"


@dataclass(frozen=True, slots=True)
class OrganizationIdentity:
    """The authenticated organization identity copied into its own store."""

    organization_id: str
    display_name: str
    created_at: datetime


class HostedStores:
    """The organization stores beneath one deployment-owned root."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).expanduser().resolve()
        self._lock = threading.Lock()
        self._engines: dict[str, Engine] = {}
        self._sessions: dict[str, sessionmaker[Session]] = {}
        self._readonly_engines: dict[str, Engine] = {}
        self._readonly_sessions: dict[str, sessionmaker[Session]] = {}

    def store_path(self, organization_id: str) -> Path:
        """The only path a validated organization can address."""
        if (
            not _ORGANIZATION_ID.fullmatch(organization_id)
            or organization_id in _RESERVED_ORGANIZATIONS
        ):
            raise HostedStoreError(
                "organization_id_invalid",
                "an organization id contains 1 to 128 ASCII letters, digits, "
                "underscores or hyphens",
            )
        return self.root / f"{organization_id}.db"

    def workspace_root(self, organization_id: str) -> Path:
        """The organization's own file boundary, beside its database."""
        self.store_path(organization_id)
        path = self.root / organization_id / "workspace"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def workspace(self, organization_id: str, task_id: TaskId) -> Workspace:
        """The organization's workspace, with its material directory as a source root.

        **The material directory is a source root, and binding it is what makes
        the material readable.** ``source.inventory`` and ``source.read`` are
        restricted to ``source`` roots (``security/capabilities.py``), and a
        root the workspace does not hold is a path the policy refuses — so a
        workspace bound without ``materials/`` answers every material read with
        an empty list, silently. The hosted batch ingestion binds it
        (``hosted/ingestion.py``); this is the same binding for every other
        read, so the service sees the material the batch copied.

        The directory is created on demand: a workspace with no material yet
        has an empty ``materials/`` rather than a root that cannot resolve,
        because ``bind_root`` is strict.
        """
        root = self.workspace_root(organization_id)
        material_dir = root / _MATERIAL_DIRECTORY
        material_dir.mkdir(parents=True, exist_ok=True)
        return Workspace.bind(root, task_id=task_id, source_dirs=(material_dir,))

    def ensure_organization(self, identity: OrganizationIdentity, store: TaskStore) -> None:
        """Copy the authenticated identity into this organization's own file.

        The Skills schema references ``organizations`` in the same database.
        Keeping the identity row here, and writing only the caller's own file,
        lets that foreign key hold without putting tenant data in the accounts
        authority or opening another organization's store.
        """
        with self._lock:
            existing = store.session.scalar(
                select(OrganizationRow).where(
                    OrganizationRow.organization_id == identity.organization_id
                )
            )
            if existing is None:
                store.session.add(
                    OrganizationRow(
                        organization_id=identity.organization_id,
                        display_name=identity.display_name,
                        created_at=identity.created_at,
                    )
                )
                store.session.commit()

    def current_task(self, organization_id: str, store: TaskStore) -> TaskId:
        """The organization's selection, falling back to its first task.

        The selection is a file inside the organization's own directory, not a
        column in the deployment-wide accounts store and not a process-global
        setting. A stale selection is ignored rather than allowed to name a
        task this store does not hold.
        """
        self.store_path(organization_id)
        selection = self.root / organization_id / "current-task"
        candidates: list[str] = []
        try:
            selected = selection.read_text(encoding="ascii").strip()
        except FileNotFoundError:
            selected = ""
        except OSError as error:
            raise HostedStoreError(
                "hosted_task_selection_unreadable",
                f"the organization's task selection at {selection} could not be read: {error}",
            ) from error
        if selected:
            candidates.append(selected)
        rows = store.session.scalars(select(TaskRow.task_id).order_by(TaskRow.id)).all()
        candidates.extend(str(row) for row in rows)
        for candidate in candidates:
            try:
                task_id = parse_task_id(candidate)
            except (TypeError, ValueError):
                continue
            if (
                store.session.scalar(select(TaskRow.task_id).where(TaskRow.task_id == str(task_id)))
                is not None
            ):
                return task_id
        return _EMPTY_TASK_ID

    def select_task(self, organization_id: str, store: TaskStore, task_id: TaskId) -> None:
        """Persist a task selection only after this store proves it exists."""
        if (
            store.session.scalar(select(TaskRow.task_id).where(TaskRow.task_id == str(task_id)))
            is None
        ):
            raise HostedStoreError(
                "task_not_found", f"the organization has no task with the id {task_id!r}"
            )
        directory = self.root / organization_id
        directory.mkdir(parents=True, exist_ok=True)
        selection = directory / "current-task"
        temporary = directory / "current-task.tmp"
        temporary.write_text(str(task_id), encoding="ascii")
        temporary.replace(selection)

    def store(self, organization_id: str) -> TaskStore:
        """A store on a session of its own, migrated to head on first use."""
        path = self.store_path(organization_id)
        with self._lock:
            engine = self._engines.get(organization_id)
            if engine is None:
                path.parent.mkdir(parents=True, exist_ok=True)
                try:
                    upgrade_to_head(path)
                except MigrationsUnavailableError as error:
                    raise HostedStoreError("hosted_migrations_unavailable", str(error)) from error
                engine = create_db_engine(path)
                self._engines[organization_id] = engine
            factory = self._sessions.get(organization_id)
            if factory is None:
                factory = create_session_factory(engine)
                self._sessions[organization_id] = factory
        return TaskStore(factory())

    def read_store(self, organization_id: str) -> TaskStore:
        """A store on a read-only session of its own, without migrating.

        The organization's file must already exist and be migrated: a read
        path never creates or upgrades a database. The engine begins deferred
        transactions and carries ``PRAGMA query_only=ON``, so a read takes a
        snapshot instead of SQLite's write lock and a write is refused by
        SQLite rather than silently becoming a writer.
        """
        path = self.store_path(organization_id)
        if not path.exists():
            raise HostedStoreError(
                "hosted_store_missing",
                f"the organization store at {path} does not exist; a read path never creates one",
            )
        with self._lock:
            engine = self._readonly_engines.get(organization_id)
            if engine is None:
                engine = create_db_engine(path, readonly=True)
                self._readonly_engines[organization_id] = engine
            factory = self._readonly_sessions.get(organization_id)
            if factory is None:
                factory = create_session_factory(engine)
                self._readonly_sessions[organization_id] = factory
        return TaskStore(factory(), readonly=True)

    def has_organization(self, organization_id: str) -> bool:
        """Whether this organization's file already holds its identity row.

        A missing file, or one that has not been migrated yet, answers
        ``False`` so the caller takes the write path that creates and migrates
        it. The check itself reads on the read-only engine and takes no write
        lock.
        """
        path = self.store_path(organization_id)
        if not path.exists():
            return False
        store = self.read_store(organization_id)
        try:
            return (
                store.session.scalar(
                    select(OrganizationRow.organization_id).where(
                        OrganizationRow.organization_id == organization_id
                    )
                )
                is not None
            )
        except OperationalError:
            return False
        finally:
            store.session.close()

    def close(self) -> None:
        """Release this deployment's tenant engines."""
        with self._lock:
            for engine in self._engines.values():
                engine.dispose()
            for engine in self._readonly_engines.values():
                engine.dispose()
            self._engines.clear()
            self._sessions.clear()
            self._readonly_engines.clear()
            self._readonly_sessions.clear()


__all__ = ["HostedStoreError", "HostedStores", "OrganizationIdentity"]
