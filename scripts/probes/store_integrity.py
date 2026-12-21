"""Snapshot and compare SQLite store integrity, row counts and table names.

**Why this exists.** Card P3b of
``docs/acceptance/three-propositions-verification-plan-2026-12-17.md`` asks for
post-restart and post-restore integrity to be compared against a pre-restart
snapshot: ``PRAGMA integrity_check`` plus per-table row counts. This script is
that snapshot and comparison helper. A snapshot opens each store read-only
(``mode=ro``) and records only the integrity result, table names and row
counts; no row contents enter the file. ``compare`` reports every table whose
count changed, every store present on only one side, and any integrity result
that is not ``ok``, exiting non-zero when it finds a difference.

**Single store or hosted root.** ``snapshot --db PATH`` accepts one SQLite file
or a directory. Given a directory -- the hosted layout holding ``accounts.db``
and one ``<organization_id>.db`` per organization -- it snapshots every
``*.db`` file directly under that directory, keyed by its relative path.

**Read-only and no contents.** The connection URI asks SQLite for
``mode=ro``; the snapshot records ``PRAGMA integrity_check``'s answer and
``SELECT COUNT(*)`` per table. SQLite's own ``sqlite_%`` internal tables are
excluded so that automatic sequence bookkeeping is not mistaken for user data
changing. A file that is corrupt is recorded as a non-ok integrity result
rather than crashing the snapshot, so ``compare`` can report it.

Usage::

    python scripts/probes/store_integrity.py snapshot \\
        --db /srv/labcairn/hosted --out before.json
    python scripts/probes/store_integrity.py snapshot \\
        --db /srv/labcairn/hosted --out after.json
    python scripts/probes/store_integrity.py compare \\
        --before before.json --after after.json

Exit codes:

    snapshot: 0 written; 2 path missing or directory holds no ``*.db``
    compare:  0 identical and all integrity results ``ok``; 1 a difference
              was found; 2 an input snapshot could not be read
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

SNAPSHOT_INSTRUMENT: Final = "store_integrity"
COMPARE_INSTRUMENT: Final = "store_integrity_compare"

#: A healthy SQLite ``PRAGMA integrity_check`` returns exactly this one row.
OK_INTEGRITY: Final[list[str]] = ["ok"]


def _utc_now() -> str:
    """The current UTC instant as an ISO-8601 string ending in ``Z``."""
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _quote_identifier(name: str) -> str:
    """Quote a table name for use in SQL."""
    return '"' + name.replace('"', '""') + '"'


def _read_only_uri(path: Path) -> str:
    """The SQLite URI that opens *path* read-only."""
    return f"file:{path.resolve().as_posix()}?mode=ro"


def snapshot_store(path: Path, *, name: str | None = None) -> dict[str, Any]:
    """Open one SQLite store read-only and return its integrity and row counts."""
    store_name = name if name is not None else path.name
    result: dict[str, Any] = {
        "store": store_name,
        "integrity": list(OK_INTEGRITY),
        "tables": {},
    }
    try:
        connection = sqlite3.connect(_read_only_uri(path), uri=True)
    except sqlite3.Error as exc:
        result["integrity"] = [f"open_error: {exc}"]
        return result
    try:
        try:
            rows = connection.execute("PRAGMA integrity_check").fetchall()
            integrity = [str(row[0]) for row in rows]
            result["integrity"] = (
                integrity if integrity else ["error: integrity_check returned no rows"]
            )
        except sqlite3.Error as exc:
            result["integrity"] = [f"error: {exc}"]

        try:
            table_rows = connection.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
            counts: dict[str, int] = {}
            for (table_name,) in table_rows:
                count_row = connection.execute(
                    f"SELECT COUNT(*) FROM {_quote_identifier(str(table_name))}"
                ).fetchone()
                counts[str(table_name)] = int(count_row[0]) if count_row is not None else 0
            result["tables"] = counts
        except sqlite3.Error as exc:
            result["tables_error"] = str(exc)
    finally:
        connection.close()
    return result


def discover_stores(db_path: Path) -> list[tuple[str, Path]]:
    """The stores a ``--db`` argument names: one file or every ``*.db`` in a root."""
    if db_path.is_dir():
        files = sorted(
            (path for path in db_path.iterdir() if path.is_file() and path.suffix == ".db"),
            key=lambda path: path.name,
        )
        if not files:
            raise FileNotFoundError(f"no *.db store under {db_path}")
        return [(path.relative_to(db_path).as_posix(), path) for path in files]
    if db_path.is_file():
        return [(db_path.name, db_path)]
    raise FileNotFoundError(f"store path not found: {db_path}")


def snapshot_document(db_path: Path) -> dict[str, Any]:
    """Snapshot one store file or every store under a hosted root directory."""
    stores = [snapshot_store(path, name=name) for name, path in discover_stores(db_path)]
    return {
        "instrument": SNAPSHOT_INSTRUMENT,
        "created_at": _utc_now(),
        "source": str(db_path),
        "stores": stores,
    }


def _load_snapshot(path: Path) -> dict[str, Any]:
    """Read a snapshot file, refusing a document that is not this instrument's."""
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError(f"{path}: snapshot must be a JSON object")
    if document.get("instrument") != SNAPSHOT_INSTRUMENT:
        raise ValueError(f"{path}: not a {SNAPSHOT_INSTRUMENT} snapshot")
    stores = document.get("stores")
    if not isinstance(stores, list):
        raise ValueError(f"{path}: snapshot has no stores list")
    return document


def _stores_by_name(document: dict[str, Any], path: Path) -> dict[str, dict[str, Any]]:
    by_name: dict[str, dict[str, Any]] = {}
    for entry in document["stores"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("store"), str):
            raise ValueError(f"{path}: malformed store entry")
        name = str(entry["store"])
        if name in by_name:
            raise ValueError(f"{path}: store {name} appears twice")
        tables = entry.get("tables")
        if not isinstance(tables, dict):
            raise ValueError(f"{path}: store {name} has no tables object")
        by_name[name] = entry
    return by_name


def _integrity_ok(entry: dict[str, Any]) -> bool:
    return entry.get("integrity") == OK_INTEGRITY


def compare_documents(
    before: dict[str, Any],
    after: dict[str, Any],
    *,
    before_path: Path,
    after_path: Path,
) -> dict[str, Any]:
    """Compare two snapshots and list every count, store and integrity difference."""
    before_stores = _stores_by_name(before, before_path)
    after_stores = _stores_by_name(after, after_path)

    changed_tables: list[dict[str, Any]] = []
    integrity_failures: list[dict[str, Any]] = []
    store_differences: list[dict[str, Any]] = []

    for name in sorted(set(before_stores) | set(after_stores)):
        before_entry = before_stores.get(name)
        after_entry = after_stores.get(name)
        if before_entry is None or after_entry is None:
            store_differences.append(
                {
                    "store": name,
                    "kind": "store_missing",
                    "before": before_entry is not None,
                    "after": after_entry is not None,
                }
            )
            continue
        if not _integrity_ok(before_entry) or not _integrity_ok(after_entry):
            failure: dict[str, Any] = {
                "store": name,
                "before": before_entry.get("integrity"),
                "after": after_entry.get("integrity"),
            }
            for side, entry in (("before", before_entry), ("after", after_entry)):
                if "tables_error" in entry:
                    failure[f"{side}_tables_error"] = entry["tables_error"]
            integrity_failures.append(failure)
        for side, entry in (("before", before_entry), ("after", after_entry)):
            if "tables_error" in entry:
                store_differences.append(
                    {
                        "store": name,
                        "kind": "tables_error",
                        "side": side,
                        "error": entry["tables_error"],
                    }
                )
        before_tables = {str(key): int(value) for key, value in before_entry["tables"].items()}
        after_tables = {str(key): int(value) for key, value in after_entry["tables"].items()}
        for table in sorted(set(before_tables) | set(after_tables)):
            before_count = before_tables.get(table)
            after_count = after_tables.get(table)
            if before_count != after_count:
                changed_tables.append(
                    {
                        "store": name,
                        "table": table,
                        "before": before_count,
                        "after": after_count,
                    }
                )

    clean = not changed_tables and not integrity_failures and not store_differences
    return {
        "instrument": COMPARE_INSTRUMENT,
        "before": str(before_path),
        "after": str(after_path),
        "clean": clean,
        "changed_tables": changed_tables,
        "integrity_failures": integrity_failures,
        "store_differences": store_differences,
    }


def _snapshot_command(db_path: Path, out_path: Path) -> int:
    try:
        document = snapshot_document(db_path)
    except FileNotFoundError as exc:
        print(f"store_integrity: {exc}", file=sys.stderr)
        return 2
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    ok_count = sum(1 for store in document["stores"] if store["integrity"] == OK_INTEGRITY)
    print(f"snapshot: stores={len(document['stores'])} integrity_ok={ok_count} out={out_path}")
    return 0


def _compare_command(before_path: Path, after_path: Path) -> int:
    try:
        before = _load_snapshot(before_path)
        after = _load_snapshot(after_path)
        report = compare_documents(before, after, before_path=before_path, after_path=after_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"store_integrity: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    if not report["clean"]:
        print(
            f"store_integrity: difference found: "
            f"changed_tables={len(report['changed_tables'])} "
            f"integrity_failures={len(report['integrity_failures'])} "
            f"store_differences={len(report['store_differences'])}",
            file=sys.stderr,
        )
        return 1
    return 0


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Snapshot SQLite integrity and row counts, and compare two snapshots.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    snapshot_parser = subparsers.add_parser("snapshot", help="snapshot one store or a hosted root")
    snapshot_parser.add_argument("--db", type=Path, required=True, help="SQLite file or root dir")
    snapshot_parser.add_argument("--out", type=Path, required=True, help="snapshot JSON file")
    compare_parser = subparsers.add_parser("compare", help="compare two snapshots")
    compare_parser.add_argument("--before", type=Path, required=True, help="before snapshot JSON")
    compare_parser.add_argument("--after", type=Path, required=True, help="after snapshot JSON")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    if args.command == "snapshot":
        return _snapshot_command(args.db, args.out)
    return _compare_command(args.before, args.after)


if __name__ == "__main__":
    raise SystemExit(main())
