r"""The storage refs' exposure, measured and held.

**The gap this closes.** ``tests/test_history_exposure.py`` measures the
**published** history: ``HEAD``, every ``refs/remotes/*`` and every tag. Its
docstring says why local branches are out of scope -- a local branch that is
not published is the work of a session, not the published history -- and
that is a deliberate line. But the line leaves a hole, and the hole was real:
on 2026-12-01 two local refs still held name-shaped objects that no witness
looked at. ``refs/backup/decl-fixes-before-trailer-rewrite`` carried 11
strict and 15 wide runs, and ``refs/stash`` carried 13 strict and 17 wide.
Neither was measured by any check, because every check measured the
published set only. A leak that no check looks at is a leak that sits
there until somebody reads the object store by hand -- and reading the
object store by hand is exactly what nobody does.

**What this measures.** Every ref that is **neither published nor a working
branch**: ``refs/stash``, ``refs/backup/*``, ``refs/codex/*``, ``refs/notes/*``
and any other storage namespace a tool or a person leaves behind. Those are
the refs a push can carry: ``refs/stash`` has been pushed by hand before,
and a backup branch is a branch whose whole point is to be pushed somewhere
when the rewrite goes wrong. The name-shape rule is applied to every object
they reach, on the same four surfaces the published witness measures.

**Why working branches stay out.** ``refs/heads/*`` is session work in
progress, it is not published, and a session's working tree routinely holds
drafts that are not yet redacted. Measuring it would make this witness red
on ordinary work, and a witness that is red on ordinary work is a witness
nobody reads. The published witness's line is kept here, for the same
reason it was drawn there.

**Why the pin is a ceiling and not an equality.** The published history's
exposure is pinned in **both directions**, because the published history is
one object that only ever moves by deliberate rewrite. Storage refs are not
that: a stash is dropped after it is popped, a backup is created and then
deleted, and the set of storage refs legitimately churns. A pin that goes
red every time a stash is dropped is a pin that teaches a reader to skim
past it. So this witness is **one-directional**: growth past the measured
figure fails, shrinkage passes -- and the figure is re-measured and re-pinned
deliberately, by a commit that says so, whenever the storage refs change.
That is the tree's own rule (*a value that can change is re-measured, not
carried forward*) applied to a surface whose value is *supposed* to change.

**Why an empty measurement is not a truncated one.** A fresh clone carries
no storage refs at all: no stash was ever taken there, and no backup was
ever made there. That is the normal state of a checkout, not a checkout
that failed to read its history -- so, unlike the published witness, there
is **no floor** here, and a storage-ref set that is empty measures zero
honestly. The floor the published witness needs (a shallow clone cannot
have read the history it claims to have read) has no analogue on a surface
that legitimately holds nothing.

**Read-only.** This file reads a repository and writes nothing, exactly as
the published witness does: no branch is created, no object is written, no
working tree is touched.

**What this prints.** Counts, paths and object ids. **Never a run's
characters** -- not in the output, not in a failure message. A witness that
printed the material it watches would put the name back into the tree it
removed it from.
"""

from __future__ import annotations

import importlib.util
import sys
import types
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

import pytest
from child_encoding import CHILD_OUTPUT_ERRORS, GIT_OUTPUT_ENCODING
from deadline_support import COMMAND_TIMEOUT_SECONDS, GIT_TIMEOUT_SECONDS, bounded_git

#: The repository root, read from this file's own location.
REPO_ROOT: Final[Path] = Path(__file__).resolve().parent.parent

#: The tool that owns the rule. This file **reads** the tool's rule and
#: measures with it; it never calls the tool's rewrite.
TOOL: Final[Path] = REPO_ROOT / "scripts" / "rewrite_history.py"


# --------------------------------------------------------------------------
# The pin: what was measured, and where
# --------------------------------------------------------------------------

#: The commit the pinned figure was measured at. The storage refs were
#: measured on the tree this commit names, after the two refs that carried
#: the leak were deleted: ``refs/backup/decl-fixes-before-trailer-rewrite``
#: (11 strict, 15 wide) and ``refs/stash`` (13 strict, 17 wide). Both were
#: deleted after every file they carried was content-compared against the
#: published tree and found landed, so the only storage ref left was the
#: ``refs/codex`` checkpoint, whose three exposure blobs are the pin below.
MEASURED_AT: Final[str] = "a29f5f22f901c634379550550c40fe046de2a71f"

#: The strict exposure of the storage refs: runs that are *exactly* the
#: name shape (one surname plus one two-character title).
STORAGE_STRICT_RUNS: Final[int] = 3

#: The wide exposure of the storage refs: a name-shaped window *inside* a
#: longer run.
STORAGE_WIDE_RUNS: Final[int] = 4

#: The exposure each surface carries, pinned. A surface that grew past its
#: figure is a name that came back into a storage ref.
STORAGE_MESSAGES: Final[int] = 0
STORAGE_IDENTITIES: Final[int] = 0

#: The blobs that carry the exposure, by id, with the path each was filed
#: under and the two counts. **The characters are not here and must not
#: be**: this table names ids, paths and counts, and the characters stay
#: in the object store where they are measured.
STORAGE_EXPOSURE_BLOBS: Final[dict[str, tuple[str, int, int]]] = {
    "3b9d273f63a8e0b3c10381746c540a685154f96b": (
        "docs/adr/ADR-0014-paper-revision-provenance.md",
        1,
        1,
    ),
    "4494f21b77a3f9832de327b45cfb17312153ffc7": (
        "tests/docx_corpus.py",
        2,
        2,
    ),
    "f300f07ba644b1e8954fe80175f99362abf7eed2": (
        "docs/plans/LC-P2-11-task-breakdown.md",
        0,
        1,
    ),
}


# --------------------------------------------------------------------------
# Reading the repository
# --------------------------------------------------------------------------


def _load_tool() -> Any:
    """The rewrite tool, loaded without importing pytest-dependent paths.

    The tool module imports ``pytest`` only inside the functions that need
    it, so a plain import is enough; the stub keeps that true if the import
    order ever changes.
    """
    if "pytest" not in sys.modules:
        stub = types.ModuleType("pytest")
        vars(stub).update(
            {
                "mark": types.SimpleNamespace(parametrize=lambda *a, **k: lambda f: f),
                "skip": lambda *a, **k: None,
                "fail": lambda *a, **k: None,
                "raises": None,
            }
        )
        sys.modules["pytest"] = stub
    spec = importlib.util.spec_from_file_location("_rewrite_history_tool", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


_RULE_CACHE: list[Any] = []


def _rule() -> Any:
    """The tree's own name-shape rule, loaded once.

    **Loaded, not copied.** The published witness loads the same rule, and a
    copy here would drift from it: the two files would disagree about what a
    name-shaped run is, and the disagreement would be invisible until a
    history held one shape and not the other.
    """
    if not _RULE_CACHE:
        _RULE_CACHE.append(_load_tool().load_rule(REPO_ROOT))
    return _RULE_CACHE[0]


def _git(repo: Path, *args: str) -> str:
    """The output of a git command in *repo*, as text."""
    completed = bounded_git(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=GIT_TIMEOUT_SECONDS,
        check=True,
    )
    return completed.stdout


def _published_refs(repo: Path) -> set[str]:
    """The refs the published witness measures: HEAD, remotes, tags."""
    names = {"HEAD"}
    listing = _git(
        repo,
        "for-each-ref",
        "--format=%(refname)",
        "refs/remotes",
        "refs/tags",
    )
    names.update(line.strip() for line in listing.splitlines() if line.strip())
    return names


def _storage_refs(repo: Path) -> tuple[str, ...]:
    """The refs this witness measures: neither published nor a working branch.

    **The complement, not a list.** Enumerating the storage namespaces
    (``refs/stash``, ``refs/backup``, ``refs/codex``, ...) would go stale the
    day a tool leaves a ref under a namespace nobody predicted. Taking
    *every* ref and subtracting the published set and ``refs/heads`` keeps
    the measurement ahead of the namespaces: a new storage namespace is
    measured the day it appears, not the day somebody remembers to add its
    name here.
    """
    published = _published_refs(repo)
    listed = _git(repo, "for-each-ref", "--format=%(refname)", "refs/heads")
    published.update(line.strip() for line in listed.splitlines() if line.strip())
    all_refs = _git(repo, "for-each-ref", "--format=%(refname)")
    storage = tuple(
        dict.fromkeys(
            line.strip()
            for line in all_refs.splitlines()
            if line.strip() and line.strip() not in published
        )
    )
    return storage


@dataclass(frozen=True, slots=True)
class Census:
    """What the storage refs were measured to carry.

    **Counts and ids only.** No field of this class holds a run's
    characters, so a reader of a failure message cannot be shown the
    material the check exists to keep out.
    """

    strict_in_blobs: int = 0
    wide_in_blobs: int = 0
    strict_in_messages: int = 0
    wide_in_messages: int = 0
    strict_in_identities: int = 0
    wide_in_identities: int = 0
    #: The blobs that carry the exposure, by id, with their path and counts.
    blobs: dict[str, tuple[str, int, int]] = field(default_factory=dict)
    #: The objects the refs named, and the objects the census read.
    objects_named: int = 0
    objects_read: int = 0
    #: The objects the census could not read. **Not zero is a failure.**
    objects_missing: int = 0
    #: The storage refs that were measured.
    refs: tuple[str, ...] = ()
    #: The exposure in the tree objects' names, and in the paths.
    strict_in_trees: int = 0
    wide_in_trees: int = 0
    strict_in_paths: int = 0
    wide_in_paths: int = 0


def _census(rule: Any, repo: Path) -> Census:
    """Read every object the storage refs name and measure the surfaces.

    **The census is complete or it is a failure.** A blob that could not
    be read would drop out of the exposure and make the number smaller,
    and a smaller number is the direction that looks like progress -- so
    the count is reported and compared, not assumed. The empty case is
    the honest one: a checkout that holds no storage refs names nothing
    and reads nothing, and that is measured as such rather than skipped.
    """
    refs = _storage_refs(repo)
    oids: list[str] = []
    paths: dict[str, str] = {}
    for ref in refs:
        listing = _git(repo, "rev-list", "--objects", ref)
        for line in listing.splitlines():
            parts = line.split(" ", 1)
            if not parts:
                continue
            oids.append(parts[0])
            paths.setdefault(parts[0], parts[1] if len(parts) == 2 else "?")
    unique = sorted(set(oids))
    payload = ("\n".join(unique) + "\n").encode("utf-8")
    completed = bounded_git(
        ["git", "-C", str(repo), "cat-file", "--batch"],
        input=payload,
        capture_output=True,
        timeout=COMMAND_TIMEOUT_SECONDS,
        check=True,
    )
    data = completed.stdout

    blobs: dict[str, tuple[str, int, int]] = {}
    strict_blobs = wide_blobs = 0
    strict_messages = wide_messages = 0
    strict_identities = wide_identities = 0
    strict_trees = wide_trees = 0
    missing = 0
    read = 0
    position = 0
    for _ in unique:
        newline = data.index(b"\n", position)
        header = data[position:newline].decode("utf-8", errors="replace").split()
        position = newline + 1
        if len(header) < 3:
            missing += 1
            continue
        oid, kind, size = header[0], header[1], int(header[2])
        body = data[position : position + size]
        position += size + 1
        read += 1
        text = body.decode("utf-8", errors="replace")
        if kind == "blob":
            strict = len(rule.strict_runs(text))
            wide = len(rule.wide_runs(text))
            strict_blobs += strict
            wide_blobs += wide
            if strict or wide:
                blobs[oid] = (paths.get(oid, "?"), strict, wide)
        elif kind == "commit":
            header_text, _, message = text.partition("\n\n")
            identity = "\n".join(
                line
                for line in header_text.splitlines()
                if line.startswith(("author ", "committer "))
            )
            strict_messages += len(rule.strict_runs(message))
            wide_messages += len(rule.wide_runs(message))
            strict_identities += len(rule.strict_runs(identity))
            wide_identities += len(rule.wide_runs(identity))
        elif kind == "tree":
            strict_trees += len(rule.strict_runs(text))
            wide_trees += len(rule.wide_runs(text))

    # **The path is a surface too.** A file's *name* is part of the
    # history, and a name can sit in one.
    strict_paths = wide_paths = 0
    for path in paths.values():
        strict_paths += len(rule.strict_runs(path))
        wide_paths += len(rule.wide_runs(path))

    return Census(
        strict_in_blobs=strict_blobs,
        wide_in_blobs=wide_blobs,
        strict_in_messages=strict_messages,
        wide_in_messages=wide_messages,
        strict_in_identities=strict_identities,
        wide_in_identities=wide_identities,
        strict_in_trees=strict_trees,
        wide_in_trees=wide_trees,
        strict_in_paths=strict_paths,
        wide_in_paths=wide_paths,
        blobs=blobs,
        objects_named=len(unique),
        objects_read=read,
        objects_missing=missing,
        refs=refs,
    )


# --------------------------------------------------------------------------
# The witness
# --------------------------------------------------------------------------


@pytest.fixture(scope="session")
def storage_census() -> Census:
    """The storage refs' exposure, **measured once for the whole file**."""
    return _census(_rule(), REPO_ROOT)


def test_the_storage_refs_carry_no_more_exposure_than_was_measured(
    storage_census: Census,
) -> None:
    """The property: no storage ref carries more exposure than the pin.

    **One direction, and why.** Growth past the figure means a name came
    back into a storage ref -- a stash taken over a draft that was never
    redacted, a backup made before a redaction. Shrinkage means a storage
    ref went away or was cleaned, which is the ordinary churn of a surface
    that is not the published history; it passes here and is re-pinned by
    a commit that says so.
    """
    assert storage_census.objects_missing == 0, (
        f"{storage_census.objects_missing} of {storage_census.objects_named} "
        "storage-ref objects could not be read, so the exposure measured "
        "below is missing the objects that could not be read"
    )
    assert storage_census.objects_read == storage_census.objects_named, (
        f"the census read {storage_census.objects_read} of "
        f"{storage_census.objects_named} objects, so the measurement is "
        "not a census of the refs it names"
    )
    assert storage_census.strict_in_blobs <= STORAGE_STRICT_RUNS, (
        f"the storage refs carry {storage_census.strict_in_blobs} strict "
        f"runs in blobs, and the pin measured {STORAGE_STRICT_RUNS}; a "
        "storage ref gained exposure since the pin"
    )
    assert storage_census.wide_in_blobs <= STORAGE_WIDE_RUNS, (
        f"the storage refs carry {storage_census.wide_in_blobs} wide runs "
        f"in blobs, and the pin measured {STORAGE_WIDE_RUNS}"
    )
    assert storage_census.strict_in_messages <= STORAGE_MESSAGES, (
        f"the storage refs carry {storage_census.strict_in_messages} strict "
        f"runs in commit messages, and the pin measured {STORAGE_MESSAGES}"
    )
    assert storage_census.strict_in_identities <= STORAGE_IDENTITIES, (
        f"the storage refs carry {storage_census.strict_in_identities} "
        f"strict runs in identities, and the pin measured {STORAGE_IDENTITIES}"
    )


def test_the_pin_names_the_blobs_that_carry_the_exposure(
    storage_census: Census,
) -> None:
    """The pin's blob table is the measurement, not a decoration.

    A pin that names no blobs cannot say *which* storage ref grew, and a
    witness that can only say "the number moved" sends the reader to read
    the object store by hand -- which is the failure this file exists to
    end.
    """
    measured = set(storage_census.blobs)
    pinned = set(STORAGE_EXPOSURE_BLOBS)
    grew = measured - pinned
    assert not grew, (
        "these storage-ref blobs carry exposure the pin does not name:\n  "
        + "\n  ".join(
            f"{oid} {storage_census.blobs[oid][0]}"
            for oid in sorted(grew)
        )
    )
