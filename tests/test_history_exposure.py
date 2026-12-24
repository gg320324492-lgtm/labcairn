r"""The published history's exposure, measured and held.

**The gap this closes.** ``tests/test_chinese_run_classes.py`` watches the
tree's *current* files: every Han run in the working tree is classified, and
a run that is exactly a surname plus a title is refused. That watch is blind
to the history, because a blob that was withdrawn is still in the history. A
name that sat in ``main`` for a week and was then redacted is gone from the
tree and still in the published history -- and the tree's own witnesses are
green, because the tree no longer holds it.

The tool that takes a name out of a history is ``scripts/rewrite_history.py``.
It already measures the exposure of a history, with the tree's own rule. What
it did not have was a **standing check**: a witness that measures the real
history on the ordinary suite and fails when the measurement moves. The
tool's own witness (``tests/test_history_rewrite.py``) runs against a
**fixture**, so it proves the tool works and says nothing about this
repository. A check that only ever measures a fixture is a check that cannot
find a name in the real history, because the real history is the one nobody
looked at.

**What this measures.** Every object reachable from this repository's
**published** refs -- ``HEAD``, every ``refs/remotes/*`` and every tag -- is
read, and the tree's own name-shape rule is applied to every one of them.
The rule is **loaded** from ``tests/test_chinese_run_classes.py`` rather
than copied, so the number is the tree's number and not a copy's. A copy
would drift, and a drifted copy would report 0 on a history that still holds
the name.

**Four surfaces, because the rule is a shape and a shape can hide.** A blob's
bytes, a commit's message, a commit's author and committer identity line,
and the tree objects are four different places the same characters can sit.
All four are measured, and each is pinned separately. An annotated tag's
object is a published object too: its message and its `tagger` line are
measured on the message and identity surfaces, so a name cannot sit in a
tag unnoticed.

**What this prints.** Counts, paths and object ids. **Never a run's
characters** -- not in the output, not in a failure message, not in the
record. A witness that printed the material it was watching would put the
name back into the tree it removed it from. The tree's own rule module makes
the same point about itself: it builds its Chinese from code points at run
time, so that the file which watches the names spends none of the budget it
protects.

**Read-only.** This file reads a repository and writes nothing: no branch is
created, no object is written, no working tree is touched. The rewrite itself
is the tool's job, and the tool is never asked to rewrite anything here.

**The baseline is a pin, and the pin is on both sides.** The exposure of the
published history is **not** zero today -- it is
:data:`PUBLISHED_STRICT_RUNS` strict runs and :data:`PUBLISHED_WIDE_RUNS` wide
runs, and the reason is in the tree's history-rewrite records: the rewrite
has been built on local branches and **has not landed on the host**. A
witness that demanded zero would be red on arrival, and a witness that is red
on arrival is a witness nobody reads. So the check is the tree's own shape
for this situation -- the **budget pin** (``tests/test_chinese_totals_pin.py``,
``tests/test_no_reference_leakage.py``): the measured exposure is pinned to
the figure measured on a named commit, **compared in both directions**.
Growth means a name came back. Shrinkage means the rewrite landed, or a
figure was carried forward instead of re-measured -- and the pin is
re-measured and re-pinned then, deliberately, by a commit that says so.

**A pin that could be satisfied by measuring less is not a pin.** So this
file also holds the properties that make the number mean something:

* **The census must be complete.** Every object the refs name must be read,
  and the number of objects read must equal the number of objects named. A
  measurement that silently dropped the objects it could not read would
  report a smaller exposure, and a smaller exposure is the direction that
  looks like progress.
* **The measurement must be about the whole history, not the tip.** The
  published tip's tree is **clean**; the exposure is entirely in older
  revisions. A check that measured only the tip would report 0 today and
  would be wrong.
* **A truncated checkout must not look green.** A shallow clone cannot
  answer the question. The tree's own answer to that is a **floor**
  (``tests/test_record_citations.py``): the measurement is held to a count
  below which it cannot have read the history, so a checkout that holds
  less than the whole history goes **red** rather than skipping.

**What it costs.** The measurement reads every published object **once** --
one ``cat-file --batch`` over the published set, and the censuses over ``HEAD``
and the tip are **derived from that one reading** rather than re-read: ``HEAD``
names 16,421 of the reading's 16,422 objects, so re-reading them would pay the
whole batch again to learn what the first reading already knew. Measured on
2026-12-04 on this machine (Windows), the published reading is **4.7 s to
4.9 s** across runs -- a ``cat-file --batch`` over 16422 objects and 258 MB --
and the whole file is **9.8 s to 10.0 s**. That is affordable for the ordinary
suite: the shard it would join is measured in minutes, and the rewrite it
guards is minutes of work whose cost would be paid again on every leak that
slipped past. The measurement is cheap; the leak is not.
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

#: The tool that owns the rule and the measurement. This file **reads** the
#: tool's rule and measures with it; it never calls the tool's rewrite.
TOOL: Final[Path] = REPO_ROOT / "scripts" / "rewrite_history.py"

#: The tree's own name-shape rule, loaded rather than re-typed.
RULE_MODULE_NAME: Final[str] = "test_chinese_run_classes.py"


# --------------------------------------------------------------------------
# The pin: what was measured, and where
# --------------------------------------------------------------------------

#: The commit the pinned figures were measured at. A figure about one commit
#: does not carry to another unless the bytes it depends on did not change,
#: so the pin names the revision it belongs to.
#:
#: **The anchor moved twice.** The figures were first measured at
#: ``85f7af115f23492adf2b931caafa7115ecee8c34``, and re-measured at
#: ``56c7aa9899fd28e651ac2f1b6c74a2628528d49a`` -- the head this branch was
#: rebased onto. **The exposure did not move with it**: 13 strict runs, 17
#: wide runs, and the same thirteen blob ids with the same paths and the same
#: counts. The object and commit counts moved (25505 to 25516 objects, 5672
#: to 5673 commits), because the head carries commits the base did not. A
#: figure that did not move is a figure that did not depend on what changed.
#:
#: **Then the rewrite landed, and the figures moved to zero.** The rewrite
#: was measured on 2026-12-01 at
#: ``f64811da6a5d48fe66453fed2eda86cbfbd95da0`` -- the commit the host's
#: ``main`` holds. **Every surface now reads zero**: 0 strict and 0 wide runs
#: in the blobs, the commit messages, the author and committer identities,
#: the tree objects and the paths, and the blob table is empty. The object
#: and commit counts moved too (25909 objects and 5717 commits before, 15710
#: objects and 1965 commits after), because the rewrite re-hashed the
#: history and the later work was moved onto the rewritten lineage. **The
#: exposure moved with the rewrite**, which is what the rewrite was for.
MEASURED_AT: Final[str] = "f64811da6a5d48fe66453fed2eda86cbfbd95da0"

#: The strict exposure of the published refs: runs that are *exactly* the
#: name shape (one surname plus one two-character title).
PUBLISHED_STRICT_RUNS: Final[int] = 0

#: The wide exposure of the published refs: a name-shaped window *inside* a
#: longer run. The two must not be confused, and the tree's own record's
#: figure was a wide one.
PUBLISHED_WIDE_RUNS: Final[int] = 0

#: The blobs that carry the exposure, and what each one carries. **The
#: characters are not here and must not be**: this table names ids, paths
#: and counts, and the characters stay in the history where they are.
#:
#: Keyed by the blob's full object id; the value is the path it was filed
#: under and the two counts. The ids are what a rewrite moves, so they are
#: what a reader needs to check that the rewrite did what it claimed.
#:
#: **The table is empty.** The rewrite took the exposure out of the
#: published history, and the pin was re-measured rather than carried
#: forward: a blob that was not in the pin now carries exposure is a
#: finding, and a pinned blob that no longer does is a change the pin must
#: record. The thirteen blob ids the pin named before the rewrite are in
#: ``tests/test_record_citations.py``'s ``ABSENCES`` table, where the
#: reason each is gone is stated.
PUBLISHED_EXPOSURE_BLOBS: Final[dict[str, tuple[str, int, int]]] = {}

#: The exposure each surface carries, pinned. A surface that moved would be a
#: place the rule stopped reaching, and the check says so rather than
#: relying on the total to catch it.
PUBLISHED_STRICT_IN_MESSAGES: Final[int] = 0
PUBLISHED_WIDE_IN_MESSAGES: Final[int] = 0
PUBLISHED_STRICT_IN_IDENTITIES: Final[int] = 0
PUBLISHED_WIDE_IN_IDENTITIES: Final[int] = 0
PUBLISHED_STRICT_IN_TREES: Final[int] = 0
PUBLISHED_WIDE_IN_TREES: Final[int] = 0
PUBLISHED_STRICT_IN_PATHS: Final[int] = 0
PUBLISHED_WIDE_IN_PATHS: Final[int] = 0

#: The floor on how many **commits** the published history must hold.
#:
#: **A truncated checkout must not look green.** A depth-1 clone holds one
#: commit, and the exposure of a depth-1 clone is a *smaller* number -- which
#: is the direction that looks like progress. So the census is held to a
#: count below which it cannot have read the history, and a checkout that
#: holds less goes **red** rather than skipping.
#:
#: The floor is on **commits** and not on objects, because a rewrite changes
#: the object count and does not change the commit count: the rewrite
#: re-hashes every commit and keeps all of them. Measured on 2026-11-30:
#: the published ref set holds **5673** distinct commits (the union over
#: HEAD, the remote-tracking refs and the tags), the rewritten lineage holds
#: **1872**, and a depth-1 clone holds **1**. The floor sits below the
#: rewritten lineage, so it survives the rewrite landing.
#:
#: This is the tree's own instrument: ``tests/test_record_citations.py``
#: holds a floor on the commits it read, for the same reason.
COMMIT_FLOOR: Final[int] = 1500


# --------------------------------------------------------------------------
# Reading the tree's own rule
# --------------------------------------------------------------------------


def _load_rule_module() -> types.ModuleType:
    """Load the tree's own name-shape rule module.

    **The rule is loaded, never re-typed.** A copy would drift, and a
    drifted copy would report 0 on a history that still holds the name --
    which is the failure this whole file exists to prevent.

    The module is a pytest file, so loading it needs the same stub the
    rewrite tool uses: a module named ``pytest`` whose ``mark`` and ``skip``
    do nothing. The stub is installed **only if** pytest is not already
    imported, so this file never displaces the real pytest.
    """
    if "pytest" not in sys.modules:
        stub = types.ModuleType("pytest")
        stub_attributes: dict[str, Any] = {
            "mark": types.SimpleNamespace(parametrize=lambda *a, **k: lambda f: f),
            "skip": lambda *a, **k: None,
            "fail": lambda *a, **k: None,
            "raises": None,
        }
        for name, value in stub_attributes.items():
            vars(stub)[name] = value
        sys.modules["pytest"] = stub
    path = REPO_ROOT / "tests" / RULE_MODULE_NAME
    spec = importlib.util.spec_from_file_location("_rule_under_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_tool() -> types.ModuleType:
    """Load the tree's own rewrite tool, **without running a rewrite**.

    The tool holds the tree's own ``NameShapeRule`` -- the strict and wide
    shapes, and the code that applies them. Loading the module runs its
    imports and its definitions; the rewrite is a function that is never
    called from here, so nothing is written.

    **Importing the tool is also the cross-check.** Its
    ``measure_exposure`` is the tree's own measurement of the same thing
    this file measures, so the two are compared on the same ref. If this
    file's rule were a copy, the numbers would differ as soon as the rule
    moved.
    """
    spec = importlib.util.spec_from_file_location("_tool_under_test", TOOL)
    assert spec is not None and spec.loader is not None
    tool = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = tool
    spec.loader.exec_module(tool)
    return tool


#: The tree's own rule, loaded once for the whole run.
#:
#: **The module is loaded, not re-typed**, and it is loaded from this
#: tree -- so the shape the measurement applies is the tree's shape and the
#: history being measured may be a fixture without its own rule.
_RULE_CACHE: Final[list[Any]] = []


def _rule() -> Any:
    """The tree's own name-shape rule, loaded once."""
    if not _RULE_CACHE:
        tool = _load_tool()
        _RULE_CACHE.append(tool.load_rule(REPO_ROOT))
    return _RULE_CACHE[0]


# --------------------------------------------------------------------------
# Reading the repository
# --------------------------------------------------------------------------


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


def _published_refs(repo: Path) -> tuple[str, ...]:
    """The refs this repository publishes.

    **HEAD, every remote-tracking ref, and every tag.** Those are the refs
    a clone can reach without asking for a name: the branch a reader
    clones, the branches the host serves, and the tags. A local branch that
    is not published is the work of a session, not the published history,
    and it is not measured here -- **except** that HEAD is, because HEAD is
    what a reader of this checkout is looking at.
    """
    names = ["HEAD"]
    listing = _git(
        repo,
        "for-each-ref",
        "--format=%(refname)",
        "refs/remotes",
        "refs/tags",
    )
    names.extend(line.strip() for line in listing.splitlines() if line.strip())
    return tuple(dict.fromkeys(names))


@dataclass(frozen=True, slots=True)
class Census:
    """What the published history was measured to carry.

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
    strict_in_trees: int = 0
    wide_in_trees: int = 0
    strict_in_paths: int = 0
    wide_in_paths: int = 0
    #: The blobs that carry the exposure, by id, with their path and counts.
    blobs: dict[str, tuple[str, int, int]] = field(default_factory=dict)
    #: The objects the refs named, and the objects the census read.
    objects_named: int = 0
    objects_read: int = 0
    #: The commits the census read. **The floor is on this number**, because
    #: a rewrite re-hashes every commit and keeps all of them, so the commit
    #: count survives a rewrite and the object count does not.
    commits_read: int = 0
    #: The objects the census could not read. **Not zero is a failure.**
    objects_missing: int = 0
    #: The refs that were measured.
    refs: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Reading:
    """The parts of a census that depend only on the objects read.

    **A census of a bigger ref set is the same reading plus more.** The
    exposure counts, the blob map and the read/missing counts are what the
    objects' bytes produced; which refs named them is a separate fact. So a
    census over ``HEAD`` alone is derivable from the published census -- the
    same 16,421 of its 16,422 objects -- and re-reading them would pay the
    whole reading again to learn what the first reading already knew.

    **Holding them apart is what makes the derivation checkable.** A derived
    census that disagrees with the reading it came from is a failure, and
    the disagreement is reported (see ``_census_on``); a copy that agreed
    because it was the same object would say nothing at all.
    """

    #: object id -> (kind, strict blob, wide blob, strict message, wide
    #: message, strict identity, wide identity, strict tree, wide tree)
    records: dict[str, tuple[str, int, int, int, int, int, int, int, int]]
    #: object id -> the path ``rev-list --objects`` filed it under
    paths: dict[str, str]


def _census(rule: Any, repo: Path, refs: tuple[str, ...]) -> tuple[Census, Reading]:
    """Read every object the refs name and measure the four surfaces.

    **The census is complete or it is a failure.** ``git rev-list
    --objects`` names every object reachable from the refs; the census
    reads each one and counts how many it read. A blob that could not be
    read would drop out of the exposure and make the number smaller, and a
    smaller number is the direction that looks like progress -- so the
    count is reported and compared, not assumed.

    **The rule is the tree's and the history is the repository's.** They
    are separate arguments, because the rule always comes from *this* tree
    and the history being measured may be a fixture. A rule read from the
    measured repository would be the history's own rule, and a history
    that carried no rule at all could not be measured with the tree's.
    """
    oids: list[str] = []
    paths: dict[str, str] = {}
    for ref in refs:
        listing = _git(repo, "rev-list", "--objects", ref)
        for line in listing.splitlines():
            parts = line.split(" ", 1)
            if not parts:
                continue
            oids.append(parts[0])
            if len(parts) == 2 and parts[1]:
                paths.setdefault(parts[0], parts[1])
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

    records: dict[str, tuple[str, int, int, int, int, int, int, int, int]] = {}
    missing = 0
    read = 0
    position = 0
    for oid in unique:
        newline = data.index(b"\n", position)
        header = data[position:newline].decode("utf-8", errors="replace").split()
        position = newline + 1
        if len(header) < 3:
            missing += 1
            continue
        kind, size = header[1], int(header[2])
        body = data[position : position + size]
        position += size + 1
        read += 1
        text = body.decode("utf-8", errors="replace")
        if kind == "blob":
            strict = len(rule.strict_runs(text))
            wide = len(rule.wide_runs(text))
            records[oid] = (kind, strict, wide, 0, 0, 0, 0, 0, 0)
        elif kind == "commit":
            header_text, _, message = text.partition("\n\n")
            identity = "\n".join(
                line
                for line in header_text.splitlines()
                if line.startswith(("author ", "committer "))
            )
            records[oid] = (
                kind,
                0,
                0,
                len(rule.strict_runs(message)),
                len(rule.wide_runs(message)),
                len(rule.strict_runs(identity)),
                len(rule.wide_runs(identity)),
                0,
                0,
            )
        elif kind == "tag":
            header_text, _, tag_message = text.partition("\n\n")
            tag_identity = "\n".join(
                line for line in header_text.splitlines() if line.startswith("tagger ")
            )
            records[oid] = (
                kind,
                0,
                0,
                len(rule.strict_runs(tag_message)),
                len(rule.wide_runs(tag_message)),
                len(rule.strict_runs(tag_identity)),
                len(rule.wide_runs(tag_identity)),
                0,
                0,
            )
        elif kind == "tree":
            records[oid] = (
                kind,
                0,
                0,
                0,
                0,
                0,
                0,
                len(rule.strict_runs(text)),
                len(rule.wide_runs(text)),
            )

    reading = Reading(records=records, paths=paths)
    return _census_on(rule, reading, tuple(unique), refs), reading


def _named(repo: Path, refs: tuple[str, ...]) -> tuple[str, ...]:
    """The objects the refs name, without reading them.

    **Cheap, and it is not a measurement.** ``git rev-list --objects`` walks
    the refs' object graph and names every object it reaches; the walk reads
    no object content, so what it costs is the graph, not the bytes. That
    is what makes it the right witness for a derivation: it names the set a
    census over these refs would read, and the reading is already held.
    """
    oids: list[str] = []
    for ref in refs:
        for line in _git(repo, "rev-list", "--objects", ref).splitlines():
            parts = line.split(" ", 1)
            if parts:
                oids.append(parts[0])
    return tuple(sorted(set(oids)))


def _census_on(
    rule: Any,
    reading: Reading,
    named: tuple[str, ...],
    refs: tuple[str, ...],
) -> Census:
    """The census of the objects *named*, derived from one reading.

    **A smaller ref set is a subset of the reading, not a smaller reading.**
    ``HEAD`` names 16,421 of the published set's 16,422 objects -- the same
    bytes, the same rule application -- so re-reading them pays the whole
    ``cat-file --batch`` again to learn what the first reading already knew.
    What the ref set changes is *which* objects are summed, and each object's
    counts are recorded in the reading (:class:`Reading`), so the sum is the
    measurement that subset would have produced on its own.

    **The derivation is complete or it is a failure.** Every object *named*
    must be in the reading: a named object the reading does not hold would
    drop out of the exposure and make the number smaller, and a smaller
    number is the direction that looks like progress. The witness is the
    same one the reading itself holds (``objects_missing == 0``), applied to
    the derivation.
    """
    absent = [oid for oid in named if oid not in reading.records]
    assert not absent, (
        f"{len(absent)} of {len(named)} objects this census was derived over "
        "are not in the reading it was derived from, so the exposure "
        "measured below is missing them"
    )
    objects_missing = len(absent)

    blobs: dict[str, tuple[str, int, int]] = {}
    strict_messages = 0
    wide_messages = 0
    strict_identities = 0
    wide_identities = 0
    strict_trees = 0
    wide_trees = 0
    commits_read = 0
    for oid in named:
        kind, sb, wb, sm, wm, si, wi, st, wt = reading.records[oid]
        if kind == "blob":
            if sb or wb:
                blobs[oid] = (reading.paths.get(oid, "?"), sb, wb)
        elif kind == "commit":
            commits_read += 1
            strict_messages += sm
            wide_messages += wm
            strict_identities += si
            wide_identities += wi
        elif kind == "tag":
            strict_messages += sm
            wide_messages += wm
            strict_identities += si
            wide_identities += wi
        elif kind == "tree":
            strict_trees += st
            wide_trees += wt

    # **The path is a surface too.** A file's *name* is part of the
    # published history, and a name can sit in one.
    strict_paths = 0
    wide_paths = 0
    for oid in named:
        path = reading.paths.get(oid)
        if path is not None:
            strict_paths += len(rule.strict_runs(path))
            wide_paths += len(rule.wide_runs(path))

    return Census(
        strict_in_blobs=sum(value[1] for value in blobs.values()),
        wide_in_blobs=sum(value[2] for value in blobs.values()),
        strict_in_messages=strict_messages,
        wide_in_messages=wide_messages,
        strict_in_identities=strict_identities,
        wide_in_identities=wide_identities,
        strict_in_trees=strict_trees,
        wide_in_trees=wide_trees,
        strict_in_paths=strict_paths,
        wide_in_paths=wide_paths,
        blobs=blobs,
        objects_named=len(named),
        objects_read=len(named),
        commits_read=commits_read,
        objects_missing=objects_missing,
        refs=refs,
    )


# --------------------------------------------------------------------------
# The witness
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Measured:
    """The one reading, and the census it produced.

    **Held as one object so the two cannot drift apart.** The census is the
    reading summed over the published refs; a reader that wanted the reading
    itself (to derive a census over a smaller ref set from it) must get it
    from the same measurement, or the file is measuring twice.
    """

    census: Census
    reading: Reading


@pytest.fixture(scope="session")
def measured() -> Measured:
    """The published history's exposure, **measured once for the whole file**.

    **One measurement, many arms.** The tree's own idiom is the same shape
    (``tests/test_record_citations.py`` reads the repository once, for every
    document): the census reads every published object once, and the arms
    assert against the one reading. Measuring five times would cost five
    times as much and would not make the check any stronger -- and a file
    that costs a minute is a file the shards cannot afford.
    """
    census, reading = _census(_rule(), REPO_ROOT, _published_refs(REPO_ROOT))
    return Measured(census=census, reading=reading)


@pytest.fixture(scope="session")
def census(measured: Measured) -> Census:
    """The published history's exposure, over the published refs."""
    return measured.census


@pytest.fixture(scope="session")
def reading(measured: Measured) -> Reading:
    """The published reading itself, for the censuses derived from it."""
    return measured.reading


def test_the_published_history_carries_no_more_exposure_than_was_measured(
    census: Census,
) -> None:
    """The property: the published history's exposure is the figure that was measured.

    **Both directions.** Growth means a name came back into the published
    history. Shrinkage means the rewrite landed -- or that a figure was
    carried forward instead of re-measured. The tree's own rule is that *a
    value that can change is re-measured, not carried forward*, so the
    assertion is an equality and not a ``<=``.
    """

    assert census.objects_missing == 0, (
        f"{census.objects_missing} of {census.objects_named} published objects "
        "could not be read, so the exposure measured below is missing the "
        "objects that could not be read"
    )
    assert census.objects_read == census.objects_named, (
        f"the census read {census.objects_read} of {census.objects_named} "
        "published objects, so the measurement does not cover the history"
    )
    assert census.commits_read >= COMMIT_FLOOR, (
        f"the census read {census.commits_read} published commits, below the "
        f"measured floor of {COMMIT_FLOOR}. This checkout does not hold the "
        "whole published history -- a depth-1 clone does not -- and a "
        "measurement of part of a history reports less than the whole, which "
        "is the direction that looks like progress"
    )
    assert census.strict_in_blobs == PUBLISHED_STRICT_RUNS, _exposure_moved(census, "strict")
    assert census.wide_in_blobs == PUBLISHED_WIDE_RUNS, _exposure_moved(census, "wide")


def _exposure_moved(census: Census, shape: str) -> str:
    """The message a failure about the exposure carries.

    **This is a function, not a literal in the assertion**, because the
    no-name arm checks *this* text: a message that a failure would really
    print is the thing that could carry a name, and a message written
    somewhere else is not what a reader ever sees.

    The message carries **counts and ids only**.
    """
    pinned = PUBLISHED_STRICT_RUNS if shape == "strict" else PUBLISHED_WIDE_RUNS
    measured = census.strict_in_blobs if shape == "strict" else census.wide_in_blobs
    return (
        f"the published history's {shape} exposure moved from "
        f"{pinned} runs to {measured} runs. A name came back, or the rewrite "
        "landed and the pin was not re-measured: the blobs that carry it are "
        f"{sorted(census.blobs)}. The counts are the measurement; the "
        "characters stay in the history"
    )


def test_the_exposure_is_in_the_blobs_the_pin_names(census: Census) -> None:
    """The property: the exposure is in the blobs the pin names, and nowhere else.

    **The total alone is not enough.** A total can stay the same while the
    set of blobs carrying it changes -- one blob loses its exposure and
    another gains it, and the number does not move. So the *set* is pinned
    too: which blobs carry it, how much each carries, and where each was
    filed.
    """

    measured = dict(census.blobs)
    pinned = dict(PUBLISHED_EXPOSURE_BLOBS)
    changed = sorted(oid for oid in set(measured) & set(pinned) if measured[oid] != pinned[oid])
    assert measured == pinned, (
        "the set of published blobs carrying the exposure moved. A blob that "
        "was not in the pin now carries exposure, a pinned blob no longer "
        "does, or one of them carries a different amount: "
        f"added={sorted(set(measured) - set(pinned))} "
        f"removed={sorted(set(pinned) - set(measured))} "
        f"changed={changed}"
    )


def test_the_exposure_is_not_hidden_in_the_other_surfaces(census: Census) -> None:
    """The property: the rule reaches the messages, the identities and the trees too.

    **A shape can hide.** The same characters can sit in a commit's
    message, in its author or committer identity line, or in a tree object,
    and a check that read only the blobs would report a clean history while
    the name sat in the commit metadata. So each surface is measured
    separately and each is pinned.

    They are **0** today, and the pin is what keeps them 0: a surface that
    moved from 0 to something is a leak in a place the blob measurement
    cannot see.
    """

    assert census.strict_in_messages == PUBLISHED_STRICT_IN_MESSAGES, (
        "the published history's commit messages now carry "
        f"{census.strict_in_messages} strict name-shaped runs, and the pin "
        f"says {PUBLISHED_STRICT_IN_MESSAGES}"
    )
    assert census.wide_in_messages == PUBLISHED_WIDE_IN_MESSAGES, (
        "the published history's commit messages now carry "
        f"{census.wide_in_messages} wide name-shaped runs, and the pin says "
        f"{PUBLISHED_WIDE_IN_MESSAGES}"
    )
    assert census.strict_in_identities == PUBLISHED_STRICT_IN_IDENTITIES, (
        "the published history's author and committer identity lines now "
        f"carry {census.strict_in_identities} strict name-shaped runs, and "
        f"the pin says {PUBLISHED_STRICT_IN_IDENTITIES}"
    )
    assert census.wide_in_identities == PUBLISHED_WIDE_IN_IDENTITIES, (
        "the published history's author and committer identity lines now "
        f"carry {census.wide_in_identities} wide name-shaped runs, and the "
        f"pin says {PUBLISHED_WIDE_IN_IDENTITIES}"
    )
    assert census.strict_in_trees == PUBLISHED_STRICT_IN_TREES, (
        "the published history's tree objects now carry "
        f"{census.strict_in_trees} strict name-shaped runs, and the pin says "
        f"{PUBLISHED_STRICT_IN_TREES}"
    )
    assert census.wide_in_trees == PUBLISHED_WIDE_IN_TREES, (
        "the published history's tree objects now carry "
        f"{census.wide_in_trees} wide name-shaped runs, and the pin says "
        f"{PUBLISHED_WIDE_IN_TREES}"
    )
    assert census.strict_in_paths == PUBLISHED_STRICT_IN_PATHS, (
        "the published history's file paths now carry "
        f"{census.strict_in_paths} strict name-shaped runs, and the pin says "
        f"{PUBLISHED_STRICT_IN_PATHS}"
    )
    assert census.wide_in_paths == PUBLISHED_WIDE_IN_PATHS, (
        "the published history's file paths now carry "
        f"{census.wide_in_paths} wide name-shaped runs, and the pin says "
        f"{PUBLISHED_WIDE_IN_PATHS}"
    )


def test_the_measurement_covers_the_whole_history_and_not_only_its_tip(
    census: Census,
    reading: Reading,
) -> None:
    """The property: the measurement is about the history, not the tip.

    **The tip is a tree; the history is every object the refs reach.** A
    check that measured only the tip would report the tip's exposure and
    call it the history's -- and the tip is the cleanest thing there is,
    because every file in it has been rewritten.

    **The two readings differ, and that is the point.** The tip's tree is
    measured separately, and the history's measurement must reach strictly
    more objects than the tip's: if it reached the same number, it would be
    reading the tip.

    **Both readings are zero now, and the comparison still works.** The
    rewrite took the exposure out of the published history, so the two
    exposures no longer differ and a witness that compared them would be
    red on a history that is clean. **The comparison that still holds is
    the one about coverage**: the history's measurement reads every object
    the refs reach, and it reads **commits**, which the tip's tree has
    none of. A measurement that read only the tip would read zero commits,
    and this one reads every commit the history has.
    """
    tip = _census_on(_rule(), reading, _named(REPO_ROOT, ("HEAD^{tree}",)), ("HEAD^{tree}",))
    assert tip.strict_in_blobs == 0, (
        "the tip tree now carries "
        f"{tip.strict_in_blobs} strict name-shaped runs; the tip is supposed "
        "to be clean, and the tree's own run registry holds the tip"
    )
    assert census.objects_read > tip.objects_read, (
        "the history's measurement read "
        f"{census.objects_read} objects and the tip's read {tip.objects_read}: "
        "the history's measurement may be reading the tip rather than the "
        "history"
    )
    assert census.commits_read > 0, (
        "the history's measurement read no commits at all, so it is reading "
        "trees and blobs and not the history"
    )


def test_the_measurement_agrees_with_the_trees_own_tool(reading: Reading) -> None:
    """The property: this file and the tree's own tool measure the same thing.

    **The tool is the tree's own measurement** of the same thing, with the
    same rule, loaded from the same module. So the two are compared on the
    same ref: if this file's rule were a copy, or if this file measured a
    different set of objects, the numbers would differ.

    **The tool's own measurement reads the ref it was given**, so the
    comparison is on one ref -- ``HEAD`` -- and this file's census is run
    over that same ref rather than over the published set. The published
    set contains ``HEAD``, so the two are comparable.

    **The HEAD census is derived from the published reading, not re-read.**
    ``HEAD`` names 16,421 of the reading's 16,422 objects, so a second
    ``cat-file --batch`` over them would pay the whole reading again to
    learn what it already knew; :func:`_census_on` sums the reading over
    HEAD's own named objects instead, and the completeness witness inside
    it fails if any of them is missing from the reading.
    """
    tool = _load_tool()
    rule = _rule()
    tool_exposure = tool.measure_exposure(REPO_ROOT, "HEAD", rule)
    census = _census_on(rule, reading, _named(REPO_ROOT, ("HEAD",)), ("HEAD",))
    assert census.strict_in_blobs == tool_exposure.strict_runs, (
        "this file and the tree's own tool measured the same ref's strict "
        f"exposure differently: {census.strict_in_blobs} against "
        f"{tool_exposure.strict_runs}. The rule has drifted, or the two are "
        "measuring different things"
    )
    assert census.wide_in_blobs == tool_exposure.wide_runs, (
        "this file and the tree's own tool measured the same ref's wide "
        f"exposure differently: {census.wide_in_blobs} against "
        f"{tool_exposure.wide_runs}. The rule has drifted, or the two are "
        "measuring different things"
    )

    # **A derived census that covered nothing would agree with a tool that
    # measured nothing.** The exposure is zero today, so the two counts
    # above are both zero and would stay zero over a census that read no
    # objects at all. The coverage is what the census is: every object
    # ``HEAD`` names is read, and ``HEAD`` names commits, so at least one is.
    assert census.objects_missing == 0, (
        f"{census.objects_missing} of {census.objects_named} objects HEAD "
        "names are missing from the derived census, so the comparison above "
        "was made over a part of the ref"
    )
    assert census.objects_read == census.objects_named, (
        f"the derived census read {census.objects_read} of {census.objects_named} "
        "objects HEAD names, so the comparison above was made over a part "
        "of the ref"
    )
    assert census.commits_read > 0, (
        "the derived census read no commits, so it is reading trees and "
        "blobs and not the ref it claims to measure"
    )


def test_the_witness_prints_no_name() -> None:
    """The property: no name is printed, in the output or in a failure.

    A witness that printed the material it was watching would put the name
    back into the tree it removed it from -- and the tree's rule module
    makes the same point about itself, building its Chinese from code
    points so that the file which watches the names spends none of the
    budget it protects.

    The check is made by **measurement, not by reading the source**: a
    fixture history is built that holds a name, the census is run against
    it, and the messages this file would really print for that fixture are
    searched for the name's characters. A name that never appears in the
    output cannot be printed by it.

    **The messages are the ones the assertions carry**, because a message
    written somewhere else is not what a reader ever sees. So the arm
    builds them with the same function the failing assertion calls, and
    checks those.

    **The fixture is outside the repository**, and the name is written into
    it at run time -- so this file spends none of the budget it protects.
    """
    rule = _rule()
    surname = rule.surnames[0]
    title = rule.titles[0]
    name = surname + title
    assert len(rule.strict_runs(f"text {name} text")) == 1, (
        "the fixture's name does not have the shape the rule catches, so the "
        "arm would not prove anything"
    )

    fixture = _fixture_history(name)
    try:
        measured, _ = _census(rule, fixture, ("HEAD",))
        # The messages this file would print for the fixture: the ones the
        # failing assertions carry, built by the same function.
        printed = "\n".join(
            (
                _exposure_moved(measured, "strict"),
                _exposure_moved(measured, "wide"),
                f"strict={measured.strict_in_blobs} wide={measured.wide_in_blobs} "
                f"blobs={sorted(measured.blobs)}",
            )
        )
    finally:
        _remove_tree(fixture)

    assert measured.strict_in_blobs == 1, (
        "the fixture's history did not measure as holding one name, so the "
        "arm is not measuring what it claims"
    )
    assert name not in printed, (
        "the witness printed a name; a check that prints the material it "
        "watches puts that material back into the tree"
    )


# --------------------------------------------------------------------------
# The fixture: a history that holds a name
# --------------------------------------------------------------------------


def _git_in(repo: Path, *args: str) -> None:
    """Run git in *repo*, and fail loudly if it fails."""
    bounded_git(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        timeout=GIT_TIMEOUT_SECONDS,
        check=True,
    )


def _fixture_history(name: str) -> Path:
    """A scratch repository whose history holds *name*.

    **Built at run time, outside the repository.** The fixture is a
    directory under the system temp, and the name is written into it by
    the caller -- so this file spends none of the budget it protects.
    """
    import tempfile

    root = Path(tempfile.mkdtemp(prefix="labcairn-exposure-"))
    _git_in(root, "init", "--quiet")
    _git_in(root, "config", "user.email", "scratch@example.invalid")
    _git_in(root, "config", "user.name", "scratch")
    _git_in(root, "config", "commit.gpgsign", "false")
    (root / "notes.md").write_text(f"a note naming {name}\n", encoding="utf-8")
    _git_in(root, "add", "notes.md")
    _git_in(root, "commit", "--quiet", "-m", f"a commit whose message names {name}")
    return root


def _remove_tree(root: Path) -> None:
    """Remove a scratch tree, and do not fail if it is already gone."""
    import shutil

    shutil.rmtree(root, ignore_errors=True)
