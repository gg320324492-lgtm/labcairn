#!/usr/bin/env python3
"""Find oversized and undeclared-binary files in the tree's own content.

**Why this exists.** The tree's rule is that *material never enters the
repository* — only desensitised metadata, digests, counts, ids and
timings. On 2026-12-01 a window added a watcher for the **text** half of
that rule (``scripts/identity_scan.py``): no tracked file carries a
person's name, email address, phone number or id number. The **size and
binary** half had no watcher at all: nothing said whether a sample, a
screenshot, an archive or a database had been swept in by ``git add -A``,
and nothing said how large a file may be. A PDF that a verification script
wrote into the working directory was swept into the tree four times in
this repository's history before a guard was written for it — and that
guard globs one directory and one extension, so it sees a stray PDF at
the root and nothing else.

**What it measures.** Every tracked file, for two properties:

* **oversized** — a tracked file above the size ceiling the registry
  states. The ceiling sits above every file the tree legitimately
  carries today, so a finding is a *new* large file and not a
  re-measurement of the fixtures.
* **undeclared binary** — a tracked file that is binary and is not
  declared in the registry. A file is binary when its extension is one
  of the shapes ``.gitattributes`` declares binary, when its first
  bytes carry one of the magic numbers below, or when it carries a
  text-looking extension and does not decode as UTF-8 — the last
  because a screenshot named ``notes.txt`` is still a screenshot.

**What it excludes, and why that matters as much as what it catches.**
The three real-paper fixtures under ``tests/fixtures/papers/`` are CC
BY 4.0, and that licence requires the file itself to be carried: the
attribution is the file's presence, its manifest and its hash, and the
segmenter's negative fixtures cannot be built from a description of a
column. They are declared in the registry with that reason, each with
the size it was measured at, and nothing else is. The registry is the
exclusion list, the way ``tests/identity_shape_registry.json`` is: an
entry with a reason is an exclusion, and an entry without one is a hole
in the watch.

**The exclusions are not a list of today's files.** A file added
tomorrow that is not declared is a finding, and the finding is what the
scan reports.

Run: ``python scripts/size_binary_scan.py`` prints the findings as JSON
and exits non-zero when it finds one. ``--explain`` prints the exclusion
list and the ceiling.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

#: The repository\'s shared test helpers, for the deadline this
#: script\'s waits carry.
import sys as _sys
from typing import Any, Final

_sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tests"))

from deadline_support import bounded_git

REPO_ROOT: Final = pathlib.Path(__file__).resolve().parent.parent

#: The tree's own registry of the binaries and sizes it is allowed to
#: carry. The name is used so the path is said once, and so the tool
#: beside the tree and the witness that reads it name the same file.
REGISTRY_NAME: Final = "size_binary_registry.json"

#: The extensions ``.gitattributes`` declares binary. The scanner's
#: shape list is the tree's own declaration, not a list this tool
#: invented: a shape the tree does not declare binary is a shape a
#: reviewer has not thought about, and the finding says so rather than
#: guessing.
BINARY_EXTENSIONS: Final[frozenset[str]] = frozenset(
    {
        ".7z",
        ".a",
        ".avi",
        ".bmp",
        ".class",
        ".doc",
        ".docx",
        ".dll",
        ".exe",
        ".flac",
        ".gif",
        ".gz",
        ".ico",
        ".jar",
        ".jpeg",
        ".jpg",
        ".mov",
        ".mp3",
        ".mp4",
        ".odt",
        ".ods",
        ".ogg",
        ".otf",
        ".pdf",
        ".png",
        ".ppt",
        ".pptx",
        ".pyd",
        ".rar",
        ".so",
        ".tar",
        ".tiff",
        ".ttf",
        ".wasm",
        ".wav",
        ".webp",
        ".whl",
        ".woff",
        ".woff2",
        ".xls",
        ".xlsx",
        ".xz",
    }
)

#: The magic numbers a file's first bytes may carry. Detection is by
#: content as well as by extension because the extension is a claim the
#: file's name makes, and the bytes are what the file is.
MAGIC_NUMBERS: Final[tuple[tuple[bytes, str], ...]] = (
    (b"\x89PNG\r\n\x1a\n", "PNG"),
    (b"\xff\xd8\xff", "JPEG"),
    (b"GIF8", "GIF"),
    (b"%PDF", "PDF"),
    (b"PK\x03\x04", "ZIP-family"),
    (b"PK\x05\x06", "ZIP-family-empty"),
    (b"\x1f\x8b", "gzip"),
    (b"7z\xbc\xaf\x27\x1c", "7z"),
    (b"\xfd7zXZ\x00", "xz"),
    (b"Rar!\x1a\x07", "RAR"),
    (b"SQLite format 3\x00", "SQLite"),
    (b"\x00\x01\x00\x00", "TTF"),
    (b"wOFF", "WOFF"),
    (b"\x00\x00\x01\x00", "ICO"),
    (b"BM", "BMP"),
    (b"\x00asm", "WASM"),
    (b"\x7fELF", "ELF"),
    (b"MZ", "PE/Windows-executable"),
    (b"ID3", "MP3"),
    (b"\xff\xfb", "MP3"),
)


def tracked_files(root: pathlib.Path = REPO_ROOT) -> list[pathlib.Path]:
    """The tracked files, read from Git's own index rather than a glob.

    A glob would read the working tree, and the working tree holds the
    editor's scratch files and the build products the tree is careful
    not to commit. The index is what the repository *is*.
    """
    completed = bounded_git(
        ["git", "ls-files", "-z"],
        cwd=root,
        capture_output=True,
        check=True,
    )
    names = [n for n in completed.stdout.decode("utf-8").split("\0") if n]
    return [pathlib.Path(name) for name in names]


def binary_shape(path: pathlib.Path, root: pathlib.Path) -> str | None:
    """The binary shape a tracked file carries, or None.

    Three routes, in order: the extension the tree declares binary; the
    magic number the file's first bytes carry; and a text-extension file
    that does not decode as UTF-8 — a binary file wearing a text
    extension is still binary, and the third route is what catches it.
    """
    suffix = path.suffix.lower()
    if suffix in BINARY_EXTENSIONS:
        return suffix.lstrip(".")
    try:
        head = (root / path).read_bytes()[:16]
    except OSError:
        return None
    for magic, label in MAGIC_NUMBERS:
        if head.startswith(magic):
            return label
    if suffix and suffix not in BINARY_EXTENSIONS:
        try:
            (root / path).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            return "undecodable-as-utf-8"
    return None


def load_registry(root: pathlib.Path = REPO_ROOT) -> dict[str, Any]:
    """The registry of the binaries and sizes the tree is allowed to carry.

    Read from the scanned tree when it carries one, and from the tree
    beside the scanner otherwise. **A scratch tree carries no registry** —
    a self-check builds a stand-in for this tree, not a second
    repository — and the ceiling is a property of this repository's
    rule, not of the tree under measurement. A scan that stopped applying
    its own ceiling because the directory it happened to read had no
    registry file would be a watch that silently stopped watching.
    """
    path = root / "tests" / REGISTRY_NAME
    if not path.is_file():
        path = REPO_ROOT / "tests" / REGISTRY_NAME
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document.get("schema") == "labcairn-size-binary-registry/v1", (
        "the registry's schema is not the one the scanner reads"
    )
    return dict(document)


def scan(root: pathlib.Path = REPO_ROOT) -> dict[str, dict[str, Any]]:
    """The findings: oversized files and undeclared binaries, per file.

    The shape of the answer mirrors ``identity_scan.py``'s: a mapping
    from file to what was found in it, so a reader can tell a file that
    was read and found clean from a file the scan never opened at all.
    """
    registry = load_registry(root)
    ceiling = float(registry["size_ceiling_bytes"])
    declared = {entry["path"]: entry for entry in registry["allowed"]}

    findings: dict[str, dict[str, Any]] = {}
    for path in tracked_files(root):
        relative = path.as_posix()
        size = (root / path).stat().st_size
        shape = binary_shape(path, root)
        problem: dict[str, Any] = {}
        if relative in declared:
            allowance = float(declared[relative]["size_bytes"])
            if size > allowance:
                problem["oversized_bytes"] = size
                problem["declared_ceiling_bytes"] = allowance
        elif size > ceiling:
            problem["oversized_bytes"] = size
            problem["ceiling_bytes"] = ceiling
        if shape is not None and relative not in declared:
            problem["binary_shape"] = shape
        if problem:
            findings[relative] = problem
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--explain", action="store_true", help="print the exclusion list and the ceiling and exit"
    )
    args = parser.parse_args(argv)

    if args.explain:
        registry = load_registry()
        print(
            json.dumps(
                {
                    "ceiling_bytes": registry["size_ceiling_bytes"],
                    "allowed": registry["allowed"],
                },
                indent=2,
            )
        )
        return 0

    findings = scan()
    print(json.dumps(findings, indent=2, sort_keys=True))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
