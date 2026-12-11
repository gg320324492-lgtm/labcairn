"""Adopt one local workspace into an organization's hosted store.

The copy is verified by every table's row count and typed-value digest, not by
SQLite page bytes. A temporary database is migrated, checked and installed with
an atomic, no-overwrite operation. An identical re-run reports the adoption
without changing it; a different existing store is refused.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import sqlite3
import tempfile
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import inspect

from labcairn.db.migrations import current_revision, head_revision, upgrade_to_head
from labcairn.db.session import create_db_engine
from labcairn.hosted.errors import AdoptionRefusedError
from labcairn.hosted.stores import HostedStores

_ORGANIZATION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$")
logger = logging.getLogger("labcairn.hosted.migration")


@dataclass(frozen=True, slots=True)
class TableDigest:
    name: str
    count: int
    sha256: str


@dataclass(frozen=True, slots=True)
class AdoptionReport:
    organization_id: str
    source: str
    destination: str
    adopted: bool
    digest: str
    tables: tuple[TableDigest, ...]


def _digest(tables: tuple[TableDigest, ...]) -> str:
    payload = json.dumps(
        [(table.name, table.count, table.sha256) for table in tables],
        separators=(",", ":"),
    ).encode("ascii")
    return hashlib.sha256(payload).hexdigest()


def _snapshot(source: Path) -> Path:
    """A WAL-safe snapshot of a local store in a private temporary directory."""
    directory = Path(tempfile.mkdtemp(prefix="labcairn-adopt-"))
    snapshot = directory / "source.db"
    try:
        with sqlite3.connect(source) as read, sqlite3.connect(snapshot) as write:
            read.backup(write)
    except Exception:
        _remove_snapshot_directory(directory)
        raise
    return snapshot


def _remove_snapshot_directory(directory: Path) -> None:
    """Remove a private snapshot and report a cleanup failure without hiding it."""
    try:
        shutil.rmtree(directory)
    except OSError:
        logger.exception("could not remove adoption snapshot at %s", directory)


def _table_digests(path: Path, *, omit_organization: str | None = None) -> tuple[TableDigest, ...]:
    """Every table's ordered row count and typed-value content digest.

    The organization's own identity row is written on first hosted use to
    satisfy the Skills foreign key. It is not local workspace data, so an
    adoption re-run excludes exactly that row when comparing the destination.
    Every other row, including later tenant writes, still participates.
    """
    engine = create_db_engine(path)
    try:
        with engine.connect() as connection:
            tables = sorted(inspect(connection).get_table_names())
            result: list[TableDigest] = []
            for table in tables:
                quoted = '"' + table.replace('"', '""') + '"'
                rows = list(connection.exec_driver_sql(f"SELECT * FROM {quoted}").mappings().all())
                rows.sort(key=lambda row: repr(tuple(row.values())))
                if table == "organizations" and omit_organization is not None:
                    rows = [row for row in rows if row["organization_id"] != omit_organization]
                payload = repr([(tuple(row.keys()), tuple(row.values())) for row in rows]).encode(
                    "utf-8"
                )
                result.append(TableDigest(table, len(rows), hashlib.sha256(payload).hexdigest()))
            return tuple(result)
    finally:
        engine.dispose()


def adopt_workspace(
    *, source_root: Path, hosted_root: Path, organization_id: str
) -> AdoptionReport:
    """Copy, verify, and atomically install a local store for one organization."""
    if not _ORGANIZATION_ID.fullmatch(organization_id):
        raise AdoptionRefusedError(
            "organization_id_invalid", "the organization id is not safe as a file name"
        )
    source = source_root.expanduser().resolve() / "labcairn.db"
    destination = HostedStores(hosted_root).store_path(organization_id)
    if not source.is_file():
        raise AdoptionRefusedError("local_store_missing", f"there is no local store at {source}")
    if source.resolve() == destination.resolve():
        raise AdoptionRefusedError(
            "source_is_destination", "the local store already is the organization's hosted store"
        )

    snapshot = _snapshot(source)
    try:
        upgrade_to_head(snapshot)
        source_tables = _table_digests(snapshot, omit_organization=organization_id)
        if destination.exists():
            if source_tables == _table_digests(destination, omit_organization=organization_id):
                return AdoptionReport(
                    organization_id,
                    str(source),
                    str(destination),
                    False,
                    _digest(source_tables),
                    source_tables,
                )
            raise AdoptionRefusedError(
                "hosted_store_conflict",
                f"the organization already has a different store at {destination}; "
                "it was not overwritten",
            )
        destination.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{organization_id}-", suffix=".db", dir=destination.parent
        )
        os.close(descriptor)
        temporary = Path(temporary_name)
        try:
            shutil.copyfile(snapshot, temporary)
            if source_tables != _table_digests(temporary, omit_organization=organization_id):
                raise AdoptionRefusedError(
                    "adoption_digest_mismatch",
                    "the copied store's table counts and digests differ from the source",
                )
            if current_revision(temporary) != head_revision():
                raise AdoptionRefusedError(
                    "adoption_revision_mismatch", "the copied store is not at the migration head"
                )
            try:
                os.link(temporary, destination)
            except FileExistsError as error:
                raise AdoptionRefusedError(
                    "hosted_store_conflict",
                    "another adoption created the organization's store first; "
                    "it was not overwritten",
                ) from error
        finally:
            temporary.unlink(missing_ok=True)
        return AdoptionReport(
            organization_id,
            str(source),
            str(destination),
            True,
            _digest(source_tables),
            source_tables,
        )
    finally:
        _remove_snapshot_directory(snapshot.parent)


__all__ = ["AdoptionRefusedError", "AdoptionReport", "TableDigest", "adopt_workspace"]
