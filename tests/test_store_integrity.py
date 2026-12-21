"""The store-integrity helper snapshots counts only and reports every difference.

**What this file watches.** ``scripts/probes/store_integrity.py`` is Card
P3b's snapshot/compare helper for post-restart and post-restore integrity. Its
claims are:

* identical stores compare clean, and the snapshot carries table names and
  counts plus ``PRAGMA integrity_check`` -- never row contents;
* one added row in one table is reported with that table's name, its before
  and after counts, and a non-zero exit;
* a corrupt store (a non-ok integrity result) is reported with a non-zero
  exit rather than crashing the snapshot;
* a hosted root directory snapshots every ``*.db`` store under it, keyed by
  its name, and a change in one store is attributed to that store.

The helper is run as a subprocess against SQLite files this file creates, so
the outcome depends only on the stores. Each witness is mutation-checked:
ignoring integrity, dropping the table-count comparison, or snapshotting only
one file of a root directory turns its witness red.
"""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any, cast

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "probes" / "store_integrity.py"

#: A value placed in a row; a snapshot must carry the count, never this text.
ROW_SENTINEL = "store-integrity-row-content-sentinel"


def _run(*args: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *(str(arg) for arg in args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )


def _make_db(path: Path, tables: dict[str, int]) -> None:
    """Create a SQLite file with the named tables and row counts."""
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        for table, rows in tables.items():
            quoted = '"' + table.replace('"', '""') + '"'
            connection.execute(f"CREATE TABLE {quoted} (id INTEGER PRIMARY KEY, value TEXT)")
            for index in range(rows):
                connection.execute(
                    f"INSERT INTO {quoted} (value) VALUES (?)",
                    (f"{ROW_SENTINEL}-{index}",),
                )
        connection.commit()
    finally:
        connection.close()


def _snapshot(db: Path, out: Path) -> subprocess.CompletedProcess[str]:
    return _run("snapshot", "--db", db, "--out", out)


def _compare(before: Path, after: Path) -> tuple[subprocess.CompletedProcess[str], dict[str, Any]]:
    finished = _run("compare", "--before", before, "--after", after)
    report = cast(dict[str, Any], json.loads(finished.stdout)) if finished.stdout.strip() else {}
    return finished, report


def test_identical_snapshots_compare_clean_and_carry_no_row_contents(tmp_path: Path) -> None:
    """The same stores on both sides: clean, counts present, no row text."""
    before_db = tmp_path / "before" / "labcairn.db"
    after_db = tmp_path / "after" / "labcairn.db"
    _make_db(before_db, {"accounts": 2, "projects": 1})
    _make_db(after_db, {"accounts": 2, "projects": 1})
    original_bytes = before_db.read_bytes()

    before_out = tmp_path / "before.json"
    after_out = tmp_path / "after.json"
    first = _snapshot(before_db, before_out)
    second = _snapshot(after_db, after_out)
    assert first.returncode == 0, first.stderr
    assert second.returncode == 0, second.stderr
    assert before_db.read_bytes() == original_bytes

    before_document = cast(dict[str, Any], json.loads(before_out.read_text(encoding="utf-8")))
    assert before_document["instrument"] == "store_integrity"
    assert len(before_document["stores"]) == 1
    store = before_document["stores"][0]
    assert store["store"] == "labcairn.db"
    assert store["integrity"] == ["ok"]
    assert store["tables"] == {"accounts": 2, "projects": 1}
    assert ROW_SENTINEL not in before_out.read_text(encoding="utf-8")

    finished, report = _compare(before_out, after_out)
    assert finished.returncode == 0, finished.stderr
    assert report["clean"] is True
    assert report["changed_tables"] == []
    assert report["integrity_failures"] == []
    assert report["store_differences"] == []


def test_one_added_row_is_reported_with_the_table_name(tmp_path: Path) -> None:
    """A count that moved is named, with both counts, and exits non-zero."""
    before_db = tmp_path / "before" / "labcairn.db"
    after_db = tmp_path / "after" / "labcairn.db"
    _make_db(before_db, {"accounts": 2, "projects": 1})
    _make_db(after_db, {"accounts": 3, "projects": 1})
    before_out = tmp_path / "before.json"
    after_out = tmp_path / "after.json"
    assert _snapshot(before_db, before_out).returncode == 0
    assert _snapshot(after_db, after_out).returncode == 0

    finished, report = _compare(before_out, after_out)
    assert finished.returncode != 0
    assert report["clean"] is False
    assert report["changed_tables"] == [
        {"store": "labcairn.db", "table": "accounts", "before": 2, "after": 3}
    ]
    assert "accounts" in finished.stdout
    assert "difference found" in finished.stderr.lower()


def test_a_corrupt_store_is_reported_as_a_non_ok_integrity_result(tmp_path: Path) -> None:
    """A damaged file does not crash the snapshot, and compare reports it."""
    healthy_db = tmp_path / "before" / "labcairn.db"
    corrupt_db = tmp_path / "after" / "labcairn.db"
    _make_db(healthy_db, {"accounts": 2})
    _make_db(corrupt_db, {"accounts": 2})
    payload = bytearray(corrupt_db.read_bytes())
    # Replace the file header's magic with non-SQLite bytes: the file remains
    # readable on disk, and opening it through SQLite yields a non-ok result.
    payload[:16] = b"not a sqlite db!"
    corrupt_db.write_bytes(payload)

    before_out = tmp_path / "before.json"
    after_out = tmp_path / "after.json"
    before_done = _snapshot(healthy_db, before_out)
    after_done = _snapshot(corrupt_db, after_out)
    assert before_done.returncode == 0, before_done.stderr
    assert after_done.returncode == 0, after_done.stderr

    after_document = cast(dict[str, Any], json.loads(after_out.read_text(encoding="utf-8")))
    assert after_document["stores"][0]["integrity"] != ["ok"]

    finished, report = _compare(before_out, after_out)
    assert finished.returncode != 0
    assert report["clean"] is False
    assert report["integrity_failures"]
    assert report["integrity_failures"][0]["after"] != ["ok"]
    assert "difference found" in finished.stderr.lower()


def test_a_hosted_root_snapshots_every_store_and_attributes_the_change(tmp_path: Path) -> None:
    """A root directory yields one entry per ``*.db`` store, matched by name."""
    root_before = tmp_path / "hosted-before"
    root_after = tmp_path / "hosted-after"
    _make_db(root_before / "accounts.db", {"accounts": 1})
    _make_db(root_before / "org_a.db", {"projects": 2})
    _make_db(root_after / "accounts.db", {"accounts": 1})
    _make_db(root_after / "org_a.db", {"projects": 3})

    before_out = tmp_path / "before.json"
    after_out = tmp_path / "after.json"
    assert _snapshot(root_before, before_out).returncode == 0
    assert _snapshot(root_after, after_out).returncode == 0
    before_document = cast(dict[str, Any], json.loads(before_out.read_text(encoding="utf-8")))
    assert [store["store"] for store in before_document["stores"]] == ["accounts.db", "org_a.db"]
    assert before_document["stores"][1]["tables"] == {"projects": 2}

    finished, report = _compare(before_out, after_out)
    assert finished.returncode != 0
    assert report["changed_tables"] == [
        {"store": "org_a.db", "table": "projects", "before": 2, "after": 3}
    ]


def test_a_root_with_no_stores_is_refused(tmp_path: Path) -> None:
    """An empty directory is not a clean snapshot of nothing."""
    empty = tmp_path / "empty"
    empty.mkdir()
    finished = _snapshot(empty, tmp_path / "empty.json")
    assert finished.returncode != 0
    assert "no *.db store" in finished.stderr
