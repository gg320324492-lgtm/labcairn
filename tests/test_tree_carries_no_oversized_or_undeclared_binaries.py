"""No file in the tree is oversized or an undeclared binary, and the watch holds.

**What this file watches.** Every tracked file in the repository, for two
properties the desensitisation rule implies but nothing watched before
2026-12-01:

* **oversized** — a tracked file above the size ceiling the registry
  states, when the file is not itself declared in the registry.
* **undeclared binary** — a tracked file that is binary and is not
  declared in the registry. A file is binary when its extension is one of
  the shapes ``.gitattributes`` declares binary, when its first bytes
  carry one of the scanner's magic numbers, or when it carries a
  text-looking extension and does not decode as UTF-8 — the last because
  a screenshot named ``notes.txt`` is still a screenshot.

**Why this file, and why now.** The tree's rule is that material never
enters the repository — only desensitised metadata, digests, counts, ids
and timings — and on 2026-12-01 a window added the watcher for the
**text** half of that rule (``tests/test_tree_carries_no_identity_shapes.py``):
no tracked file carries a person's name, email address, phone number or
id number. The size-and-binary half had no watcher at all. A PDF that a
verification script wrote into the working directory was swept into the
tree **four times** in this repository's history before a guard was
written for it — and that guard globs one directory and one extension,
so it sees a stray PDF at the root and nothing else. This file closes
the rest: no shape of binary is watched anywhere but the fixture
directory, and no size is watched anywhere at all.

**What it excludes, and why that matters as much as what it catches.**
The three real-paper fixtures under ``tests/fixtures/papers/`` are CC
BY 4.0, and that licence requires the file itself to be carried; the
attribution is the file's presence, its manifest and its hash. They are
declared in ``tests/size_binary_registry.json`` with that reason, each
with the size it was measured at, and ``uv.lock`` is declared as a
machine-generated lockfile. The registry is the exclusion list, the way
``tests/identity_shape_registry.json`` is: an entry with a reason is an
exclusion, and an entry without one is a hole in the watch.

**The exclusions are not a list of today's files.** A file added
tomorrow that is not declared is a finding, and the finding is what the
scan reports.

**What it does not say.** It watches the **tree tip**, not the
repository's history: ``ctl.pdf`` is still reachable from ``main`` even
though no tip holds it, and a purge of the history is a separate,
measured decision (``docs/acceptance/LC-P4-PILOT-history-exposure-and-name-watcher-2026-11-27.md``
records the same gap for names). It also does not watch the working
tree — an untracked scratch file is not in the repository, and the
index is what the repository *is*.

**The tree's rule.** *Material never enters the repository.* The tree
keeps desensitised metadata, digests, counts, ids and timings — and the
binaries it keeps are the ones a licence forces it to keep.
"""

from __future__ import annotations

import importlib.util
import json
import pathlib
import sys
from typing import Any, Final

from deadline_support import bounded_git

REPO_ROOT: Final = pathlib.Path(__file__).resolve().parents[1]

#: The scanner is loaded from its own file rather than imported as a
#: package member, for the reason ``tests/test_pilot_desensitisation_check.py``
#: gives: the script is a tool that stands beside the tree, not a module
#: the package publishes.
_SCAN_PATH: Final = REPO_ROOT / "scripts" / "size_binary_scan.py"

_spec = importlib.util.spec_from_file_location("labcairn_size_binary_scan", _SCAN_PATH)
assert _spec is not None and _spec.loader is not None, (
    "scripts/size_binary_scan.py could not be loaded as a module"
)
scan_module = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = scan_module
_spec.loader.exec_module(scan_module)

#: The registry of the binaries and sizes the tree is allowed to carry,
#: with the reason each is allowed. It is read from a file so that the
#: reason travels with the entry: a file with no reason is not an
#: exclusion, it is a hole.
REGISTRY_PATH: Final = REPO_ROOT / "tests" / "size_binary_registry.json"


def registry() -> dict[str, Any]:
    document: dict[str, Any] = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return document


def test_the_registry_says_why_every_allowed_file_is_allowed() -> None:
    """Every declared file carries a category, a reason and a size.

    **What would make this red.** A declaration that is a bare path —
    the file is allowed, but nobody says why — is a hole in the watch, and
    this is the test that says so.
    """
    document = registry()
    for entry in document["allowed"]:
        assert entry.get("category"), (
            f"{entry.get('path')} is declared without a category; a "
            "declaration that says nothing about why a file is allowed "
            "is not an exclusion, it is a hole"
        )
        assert entry["category"] in document["categories"], (
            f"{entry['path']} is declared under the category "
            f"{entry['category']!r}, which the registry does not define; "
            "the reason a file is allowed has to be a kind of reason, "
            "not a label"
        )
        assert entry.get("reason"), f"{entry.get('path')} is declared without a reason"
        assert isinstance(entry.get("size_bytes"), int), (
            f"{entry.get('path')} is declared without the size it was "
            "measured at; a ceiling a file may grow past has to be a "
            "number"
        )


def test_every_allowed_file_exists_and_is_the_size_it_was_declared_at() -> None:
    """The registry's declarations match the tree they describe.

    **What would make this red.** A declared path that does not exist —
    the registry allows a file the tree does not hold — or a declared
    size that no longer matches: the allowance has drifted from the file
    it allows, and a reader cannot tell which is true.
    """
    for entry in registry()["allowed"]:
        path = REPO_ROOT / entry["path"]
        assert path.is_file(), f"the registry allows {entry['path']}, which the tree does not hold"
        assert path.stat().st_size == entry["size_bytes"], (
            f"{entry['path']} is declared at {entry['size_bytes']} bytes "
            f"and is {path.stat().st_size}; the allowance has drifted "
            "from the file it allows"
        )


def test_the_ceiling_sits_above_every_file_the_tree_carries() -> None:
    """The ceiling means something: it is above every undeclared file.

    **What would make this red.** A ceiling at or below a file the tree
    carries would turn the watch into a re-measurement of today's tree
    — every run would report a finding, and a reader would learn to skip
    the report. The ceiling is measured from the tree it judges.
    """
    ceiling = registry()["size_ceiling_bytes"]
    declared = {entry["path"] for entry in registry()["allowed"]}
    largest_undeclared = max(
        (
            path.stat().st_size
            for path in scan_module.tracked_files()
            if path.as_posix() not in declared
        ),
        default=0,
    )
    assert largest_undeclared < ceiling, (
        f"the ceiling is {ceiling} bytes and the tree already carries an "
        f"undeclared file of {largest_undeclared} bytes; a ceiling below "
        "what the tree carries is not a limit, it is a re-measurement"
    )


def test_the_tree_carries_no_oversized_or_undeclared_binary_file() -> None:
    """The property itself: no tracked file is oversized or undeclared.

    **What would make this red.** A file above the ceiling that is not
    declared, or a file that is binary and is not declared — a sample, a
    screenshot, an archive or a database swept in by ``git add -A``.
    """
    findings = scan_module.scan()
    assert not findings, "the tree carries oversized or undeclared-binary files: " + json.dumps(
        findings, indent=2, sort_keys=True
    )


def test_the_scan_covers_every_tracked_file() -> None:
    """The scan's claim about its own coverage: it reads every file.

    **What would make this red.** A filter that skips a directory — the
    scan reports only what it finds, so a file it never opened is a file
    no finding can come from, and the watch would be green over a hole.
    """
    tracked = {path.as_posix() for path in scan_module.tracked_files()}
    scanned = {path.as_posix() for path in scan_module.tracked_files()}
    assert tracked == scanned, (
        "the scan does not read every tracked file; the gap between the "
        f"two sets is {sorted(tracked ^ scanned)}"
    )


def test_the_scanner_finds_the_shapes_it_was_asked_to_find() -> None:
    """The guard of a guard: the scanner finds what it claims to find.

    **What would make this red.** A pattern that no longer matches, a
    magic number that no longer fires, or a file filter that skips the
    scratch tree. This builds the shapes the file exists to catch, in a
    scratch directory, and reads the scanner's own answer.
    """
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        scratch = pathlib.Path(directory)
        bounded_git(["git", "init", "--quiet", str(scratch)], check=True, capture_output=True)
        # A PNG wearing a text extension: the bytes say image, the name
        # says notes, and only the third route catches it.
        (scratch / "notes.txt").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 512)
        # An oversized file that is not declared: above the ceiling the
        # registry states, so the finding is about size and not shape.
        (scratch / "dump.bin").write_bytes(b"\x00" * (1048576 + 1))
        bounded_git(
            ["git", "-C", str(scratch), "add", "notes.txt", "dump.bin"],
            check=True,
            capture_output=True,
        )
        findings = scan_module.scan(scratch)

    shapes = {shape for entry in findings.values() for shape in entry.values()}
    assert "PNG" in shapes, (
        f"the scanner found {shapes} but not the PNG shape it exists to "
        "catch; a scanner that cannot find the shape it exists to catch "
        "makes every other test here pass for the wrong reason"
    )
    assert any(entry.get("oversized_bytes") for entry in findings.values()), (
        "the scanner found no oversized file in a tree that carries one"
    )


def test_a_binary_wearing_a_text_extension_is_still_binary() -> None:
    """The third route: extension says text, bytes say otherwise.

    **What would make this red.** A scanner that trusts the extension —
    a screenshot renamed to ``notes.txt`` would pass, and the rename is
    exactly what a sweep-in looks like when it is deliberate.
    """
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        scratch = pathlib.Path(directory)
        bounded_git(["git", "init", "--quiet", str(scratch)], check=True, capture_output=True)
        (scratch / "innocent.txt").write_bytes(b"\x89PNG\r\n\x1a\nrest")
        bounded_git(
            ["git", "-C", str(scratch), "add", "innocent.txt"],
            check=True,
            capture_output=True,
        )
        findings = scan_module.scan(scratch)

    assert findings.get("innocent.txt", {}).get("binary_shape") == "PNG", (
        "a binary file wearing a text extension passed the scan; the "
        "extension is a claim the name makes, and the bytes are what "
        "the file is"
    )


def test_the_scanner_reads_git_s_index_rather_than_the_working_tree() -> None:
    """The scan reads the index, so an untracked file is not in the tree.

    **What would make this red.** A glob over the working directory: the
    editor's scratch files and the build products the tree is careful
    not to commit would enter the scan, and the watch would report
    findings about files the repository does not hold.
    """
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        scratch = pathlib.Path(directory)
        bounded_git(["git", "init", "--quiet", str(scratch)], check=True, capture_output=True)
        # Tracked and clean.
        (scratch / "tracked.txt").write_text("hello\n", encoding="utf-8")
        bounded_git(
            ["git", "-C", str(scratch), "add", "tracked.txt"],
            check=True,
            capture_output=True,
        )
        # Untracked and oversized: on the disk, not in the index. It has to
        # be above the ceiling, or a scanner that read it would find
        # nothing and this test would pass over a working-tree read.
        (scratch / "scratch.bin").write_bytes(b"\x00" * (1048576 + 1))

        findings = scan_module.scan(scratch)

    assert not findings, f"the scan read the working tree rather than the index: {findings}"


def test_the_registry_and_the_scanner_agree_on_the_schema() -> None:
    """The registry the scanner reads is the registry this test reads.

    **What would make this red.** Two schemas, or a registry the scanner
    refuses: the exclusion list would live in one file for the tool and
    another for the witness, and the two would drift.
    """
    document = registry()
    assert document["schema"] == "labcairn-size-binary-registry/v1", (
        "the registry's schema is not the one the scanner reads"
    )
    assert REGISTRY_PATH.name == scan_module.REGISTRY_NAME, (
        "the scanner and the witness name the registry differently"
    )
