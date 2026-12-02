"""Measure the tree that a publish would install, before it is published.

**Why this exists.** The rewrite of this repository's own published history
was rehearsed once, by hand, on 2026-11-30. The rehearsal's measurements are
in ``docs/acceptance/publish-rehearsal-before-the-publish-2026-11-30.md``,
and they are worth keeping -- but the *procedure* lived in one window's
context and in scripts outside the repository, so the next publish would have
to be improvised again. This is the procedure, in the tree, as one command.

**What it answers.** Four questions, each of which the rehearsal had to
answer by hand, and each of which is a property of *the tree that would be
published* rather than of the working repository.

1. **What would be published?** The candidate is built as an **independent
   checkout outside the repository** -- its own ``.git``, its own object
   store, no alternates -- because that is what a clone of the published
   repository is. A measurement taken in the working repository answers a
   different question: this checkout holds branches a clone would not have,
   so a revision that only a remote branch reaches reads as present here
   and as absent in a reader's clone. The report says how the checkout was
   built, because how it was built is what makes the measurement mean
   anything.

2. **Does the published set carry the name?** The tree's own rule,
   **loaded** from ``tests/test_chinese_run_classes.py`` through the tree's
   own loader (``scripts/rewrite_history.py``'s :func:`load_rule`) rather
   than copied. A copy would drift, and a drifted copy would report zero
   on a history that still holds the name -- the failure this whole
   exercise exists to prevent. Two shapes are reported, **strict** (a run
   that is exactly a surname plus a title) and **wide** (a name-shaped
   window inside a longer run), and the two must not be confused.

3. **Does every revision the records cite exist in the tree that would be
   published?** This is the question the rehearsal called the review's
   question, and it is the one a publish turns into a broken build on
   somebody else's machine. **A revision that only a remote branch reaches
   is a claim the citation witness accepts and the shard witness refuses**,
   and publishing is the moment that disagreement becomes a build that fails
   on a reader's machine rather than a disagreement in this checkout.

   The answer comes from the tree's **own** citation judge -- the module
   ``tests/test_record_citations.py`` -- loaded from the candidate's own
   copy and pointed at the published set. Nothing about a citation is
   re-implemented here: the token shapes, the declared absences, the
   block context and the judge are the tree's.

4. **What does the publish replace, and how is it undone?** The commits
   that move, the boundary the rewrite re-hashes from, whether the tip's
   tree changes, and the old tip that makes the force-push reversible --
   with the refs whose existence is the undo's window.

5. **Does the tree that would be published agree with itself?** This is the
   question the publish of 2026-12-01 did not ask, and the omission cost
   the published ``main`` its green. The incident record is
   ``docs/acceptance/the-published-history-carried-three-defects-2026-12-01.md``:
   the publish verified the exposure and the citations -- and both were
   true -- and it verified neither the tree's own witnesses nor a CI run, so
   a red history was published. The tree was not missing a rule; it was
   missing a step.

   So the tree's own witnesses are run **against the tree that would be
   published**, in **the environment that tree declares**, and the ones that
   went red are named. The subset is declared in the tree being published
   and each entry says which defect it covers; the reasoning is in
   ``scripts/publish_witness_run.py``. **The tree's own lint is a step of
   its own** -- no witness runs ruff, and the ``ABSENCES`` table went red
   on it -- and so is **the tree's own witness ledger** across the rewrite,
   which names the witnesses a cherry-pick took away.

   **A tree that could not be measured is not a red one.** If the declared
   environment cannot be built, the report says the run was not made, and
   the verdict is about that -- a report claiming "red" over a measurement
   that was never taken would be the green report nobody questions, with
   the arrow turned round.

**What it prints.** Counts, paths, commit ids and object ids. **Never a
run's characters.** The tool measures the exposure in order to keep the
material out of the tree; printing it would put it back.

**It publishes nothing.** There is no push here, no branch deletion, no
purge request. A publish is a force-push to a protected branch, and that is
the owner's. This command is the step before it: the measurement that makes
the publish a measured step rather than a leap.

    python scripts/verify_publish.py --candidate <revision>
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import json
import os
import stat
import sys
import time
import types
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from child_encoding import CHILD_OUTPUT_ERRORS, GIT_OUTPUT_ENCODING, PYTHON_OUTPUT_ENCODING
from deadline_support import GIT_TIMEOUT_SECONDS, bounded_git

#: The tree's own witnesses, run against the tree that would be published.
#: **Loaded rather than re-implemented**, like the rule and the citation
#: judge: the subset, the environment and the reasons are the tree's.
from publish_witness_run import (
    HostCoverage,
    WitnessRun,
    measure_host_coverage,
    run_witnesses,
    witness_subset,
)

#: The repository this script lives in.
REPO_ROOT: Final[Path] = Path(__file__).resolve().parent.parent

#: The tree's own name-shape rule, and the tool that loads it.
RULE_MODULE_NAME: Final[str] = "test_chinese_run_classes.py"
REWRITE_TOOL_NAME: Final[str] = "rewrite_history.py"

#: The tree's own citation judge, loaded rather than re-implemented.
CITATION_MODULE_NAME: Final[str] = "test_record_citations.py"

#: The bound on a checkout built outside the repository.
CHECKOUT_TIMEOUT_SECONDS: Final[float] = 600.0

#: The bound on reading a history's objects.
CENSUS_TIMEOUT_SECONDS: Final[float] = 900.0

#: Where the checkouts are built when the caller names no directory.
#: **Outside the repository**: a workspace inside the checkout would make the
#: run depend on the tree it measures and would leave the tree dirty.
DEFAULT_WORK_ROOT: Final[Path] = Path("E:/labcairn-local/verify-publish")


class RefusalError(Exception):
    """The measurement cannot be made, and saying so is the correct answer."""


# ---------------------------------------------------------------------------
# Git, with the tree's own bounds and encodings
# ---------------------------------------------------------------------------


def git(repo: Path, *args: str, check: bool = True) -> str:
    """Run a ``git`` command in *repo* and return its output."""
    completed = bounded_git(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=GIT_TIMEOUT_SECONDS,
        check=check,
    )
    return completed.stdout


def git_ok(repo: Path, *args: str) -> bool:
    """Whether a ``git`` command succeeds."""
    completed = bounded_git(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    return completed.returncode == 0


# ---------------------------------------------------------------------------
# The tree's own modules, loaded rather than copied
# ---------------------------------------------------------------------------


def _pytest_stub() -> None:
    """Install a ``pytest`` stub, if pytest is not already imported.

    **The tree's rule and its citation judge are pytest files.** Loading
    one needs a ``pytest`` module whose ``mark``, ``skip`` and ``fail`` do
    nothing. The stub is installed **only if** pytest is not already
    imported, so this never displaces the real pytest.
    """
    if "pytest" in sys.modules:
        return
    stub = types.ModuleType("pytest")
    attributes: dict[str, Any] = {
        "mark": types.SimpleNamespace(parametrize=lambda *a, **k: lambda f: f),
        "skip": lambda *a, **k: None,
        "fail": lambda *a, **k: None,
        "raises": None,
    }
    for name, value in attributes.items():
        vars(stub)[name] = value
    sys.modules["pytest"] = stub


def _load_module(path: Path, name: str) -> types.ModuleType:
    """Load the module at *path* under the name *name*.

    **The module is registered before it is executed.** ``dataclasses``
    resolves a class's annotations through ``sys.modules[cls.__module__]``,
    and a module that is executed without being registered is not there --
    so a loaded module holding a dataclass raises ``AttributeError`` at
    import, and the failure names a ``NoneType`` rather than the cause.
    """
    _pytest_stub()
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RefusalError(
            f"the tree's own {path.name} could not be loaded from {path}; the "
            "measurement cannot be made with the tree's own rule, so the "
            "publish is not measured"
        )
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as error:  # pragma: no cover - depends on the tree
        del sys.modules[name]
        raise RefusalError(
            f"the tree's own {path.name} could not be loaded "
            f"({type(error).__name__}: {error}); the measurement cannot be "
            "made with the tree's own rule, so the publish is not measured"
        ) from error
    return module


def load_rule(tree: Path) -> Any:
    """Load the tree's own name-shape rule from *tree*.

    **The rule comes from the tree that would be published.** The rule is a
    file in the repository, so the published tree's copy of it is the rule
    that applies to the published tree. Reading it from the working
    repository would measure the published history with a rule the published
    tree does not have.

    **The loader is the tree's own**, from ``scripts/rewrite_history.py``,
    so the rule is read the way the rewrite reads it -- and the refusal
    when it cannot be read is the tree's too.
    """
    tool = _load_module(REPO_ROOT / "scripts" / REWRITE_TOOL_NAME, "_labcairn_rewrite_tool")
    try:
        return tool.load_rule(tree)
    except tool.RefusalError as error:
        raise RefusalError(str(error)) from error


# ---------------------------------------------------------------------------
# The candidate tree, built outside the repository
# ---------------------------------------------------------------------------


@dataclass
class Checkout:
    """A checkout built outside the repository, and how it was built.

    **The build is part of the measurement.** A checkout that shared the
    working repository's object store, or carried its extra branches, would
    answer a question nobody asked. So the report carries the recipe.
    """

    name: str
    path: Path
    tip: str
    commits: int
    roots: tuple[str, ...]
    merges: int
    refs: tuple[str, ...] = ()
    method: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "path": str(self.path),
            "tip": self.tip,
            "commits": self.commits,
            "roots": list(self.roots),
            "merges": self.merges,
            "refs": list(self.refs),
            "method": self.method,
        }


def build_checkout(
    repo: Path,
    work: Path,
    name: str,
    refs: dict[str, str],
    tags: bool = False,
) -> Checkout:
    """Build an independent checkout holding exactly *refs*, outside the repository.

    **It is independent on purpose.** The checkout gets its own ``.git``
    and its own object store -- ``--no-hardlinks``, ``--no-local``, no
    alternates -- so nothing it holds can be reached through a ref the
    working repository happens to carry. A measurement taken in the working
    repository answers *"what does this repository have?"*; this answers
    *"what would a clone of the published repository have?"*, which is the
    question a publish is about.

    **The refs are stated, not inherited.** *refs* names every ref the
    checkout will hold, each at its own commit, and *tags* says whether the
    tags come too. A checkout that inherited the working repository's refs
    would resolve revisions a reader's clone cannot reach, and the report
    would say the tree holds what the tree does not hold.
    """
    checkout = work / name
    _remove_tree(checkout)
    checkout.parent.mkdir(parents=True, exist_ok=True)
    cloned = bounded_git(
        [
            "git",
            "clone",
            "--no-hardlinks",
            "--no-local",
            "--no-checkout",
            "--no-tags",
            str(repo),
            str(checkout),
        ],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=CHECKOUT_TIMEOUT_SECONDS,
        check=False,
    )
    if cloned.returncode != 0:
        raise RefusalError(
            "the candidate could not be cloned out of the repository "
            f"({cloned.stderr.strip()}); the tree that would be published "
            "could not be built, so the publish is not measured"
        )

    # The clone carries the repository's branches and tags, and it creates a
    # **local** branch for each branch it cloned. All of them are removed
    # and re-created from the stated list, so what the checkout holds is
    # what this function was told to give it and nothing else.
    #
    # **The local branches matter.** A clone of a repository with three
    # branches has four local branches, and a measurement that counted
    # their commits would count the history three times over.
    for namespace in ("refs/heads", "refs/remotes", "refs/tags"):
        for line in git(checkout, "for-each-ref", "--format=%(refname)", namespace).splitlines():
            existing = line.strip()
            if existing:
                git(checkout, "update-ref", "-d", existing)

    for ref, commit in refs.items():
        _fetch_object(checkout, repo, commit)
        git(checkout, "update-ref", ref, commit)
    if tags:
        for line in git(repo, "for-each-ref", "--format=%(refname)", "refs/tags").splitlines():
            tag = line.strip()
            if tag:
                revision = git(repo, "rev-parse", tag).strip()
                _fetch_object(checkout, repo, revision)
                git(checkout, "update-ref", tag, revision)

    head = refs.get("refs/heads/main") or next(iter(refs.values()))
    checked_out = bounded_git(
        ["git", "-C", str(checkout), "checkout", "--force", head],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=CHECKOUT_TIMEOUT_SECONDS,
        check=False,
    )
    if checked_out.returncode != 0:
        raise RefusalError(
            f"the candidate could not be checked out "
            f"({checked_out.stderr.strip()}); the tree that would be published "
            "could not be built, so the publish is not measured"
        )

    held = tuple(
        line.strip()
        for line in git(
            checkout,
            "for-each-ref",
            "--format=%(refname)",
            "refs/heads",
            "refs/remotes",
            "refs/tags",
        ).splitlines()
        if line.strip()
    )
    method = (
        "git clone --no-hardlinks --no-local --no-checkout --no-tags out of "
        "the repository; the branches and tags were then deleted and "
        "re-created from an explicit list, so the checkout holds no ref the "
        "working repository had that this list did not name"
    )
    return Checkout(
        name=name,
        path=checkout,
        tip=git(checkout, "rev-parse", "HEAD").strip(),
        commits=int(git(checkout, "rev-list", "--count", "HEAD").strip()),
        roots=tuple(
            line.strip()
            for line in git(checkout, "rev-list", "--max-parents=0", "HEAD").splitlines()
            if line.strip()
        ),
        merges=int(git(checkout, "rev-list", "--merges", "--count", "HEAD").strip() or "0"),
        refs=held,
        method=method,
    )


# ---------------------------------------------------------------------------
# The exposure, measured with the tree's own rule
# ---------------------------------------------------------------------------


@dataclass
class Exposure:
    """The name-shape exposure of a history, measured two ways.

    **Counts only.** No field holds a run's characters, so a reader of a
    failure message cannot be shown the material the measurement exists to
    keep out of the tree.
    """

    strict_runs: int = 0
    strict_files: int = 0
    wide_runs: int = 0
    wide_files: int = 0
    strict_in_messages: int = 0
    wide_in_messages: int = 0
    strict_in_identities: int = 0
    wide_in_identities: int = 0
    strict_in_trees: int = 0
    wide_in_trees: int = 0
    strict_in_paths: int = 0
    wide_in_paths: int = 0
    objects_read: int = 0
    objects_missing: int = 0

    def as_dict(self) -> dict[str, int]:
        return {
            "strict_runs": self.strict_runs,
            "strict_files": self.strict_files,
            "wide_runs": self.wide_runs,
            "wide_files": self.wide_files,
            "strict_in_messages": self.strict_in_messages,
            "wide_in_messages": self.wide_in_messages,
            "strict_in_identities": self.strict_in_identities,
            "wide_in_identities": self.wide_in_identities,
            "strict_in_trees": self.strict_in_trees,
            "wide_in_trees": self.wide_in_trees,
            "strict_in_paths": self.strict_in_paths,
            "wide_in_paths": self.wide_in_paths,
            "objects_read": self.objects_read,
            "objects_missing": self.objects_missing,
        }

    @property
    def total_strict(self) -> int:
        """Every strict run, in every surface."""
        return (
            self.strict_runs
            + self.strict_in_messages
            + self.strict_in_identities
            + self.strict_in_trees
            + self.strict_in_paths
        )

    @property
    def total_wide(self) -> int:
        """Every wide run, in every surface."""
        return (
            self.wide_runs
            + self.wide_in_messages
            + self.wide_in_identities
            + self.wide_in_trees
            + self.wide_in_paths
        )


def _objects(repo: Path, *refs: str) -> tuple[list[str], dict[str, str]]:
    """Every object the refs reach, and the path each blob is known by."""
    oids: list[str] = []
    paths: dict[str, str] = {}
    listing = git(repo, "rev-list", "--objects", *refs)
    for line in listing.splitlines():
        parts = line.split(" ", 1)
        if not parts or not parts[0]:
            continue
        oids.append(parts[0])
        if len(parts) == 2 and parts[1]:
            paths.setdefault(parts[0], parts[1])
    return sorted(set(oids)), paths


def measure_exposure(repo: Path, ref: str, rule: Any) -> Exposure:
    """Measure the name-shape exposure of *ref* in *repo*.

    **Every object reachable from *ref* is read**, and the tree's own rule
    is applied to each one. Four surfaces are measured, because a shape can
    hide: a blob's bytes, a commit's message, a commit's identity lines and
    the tree objects. The path is a surface too -- a file's name is part of
    the published history.

    **The census is complete or it is a failure.** A blob that could not be
    read would drop out of the exposure and make the number smaller, and a
    smaller number is the direction that looks like progress -- so the
    count of objects read and the count of objects missing are reported.
    """
    oids, paths = _objects(repo, ref)
    return _measure_oids(repo, oids, paths, rule)


def measure_published_exposure(checkout: Checkout, rule: Any) -> Exposure:
    """Measure the exposure of every ref a clone of the published set holds.

    **A clone receives the branches the host serves, not one branch.** So
    the published exposure is measured over the whole published ref set --
    ``HEAD``, every remote branch and every tag -- and not over one branch.
    Measuring one branch and calling it the published exposure is the
    mistake the rehearsal found: the rewrite's effect is not visible until
    the branches that descend from the old ``main`` are deleted too, and a
    measurement of one branch cannot see that.
    """
    refs = ["HEAD"]
    for line in git(
        checkout.path, "for-each-ref", "--format=%(refname)", "refs/remotes", "refs/tags"
    ).splitlines():
        name = line.strip()
        if name:
            refs.append(name)
    oids, paths = _objects(checkout.path, *refs)
    return _measure_oids(checkout.path, oids, paths, rule)


def _measure_oids(repo: Path, oids: list[str], paths: dict[str, str], rule: Any) -> Exposure:
    """Measure the exposure of a set of objects, read in one batch."""
    exposure = Exposure()
    if not oids:
        return exposure
    payload = ("\n".join(oids) + "\n").encode("utf-8")
    completed = bounded_git(
        ["git", "-C", str(repo), "cat-file", "--batch"],
        input=payload,
        capture_output=True,
        timeout=CENSUS_TIMEOUT_SECONDS,
        check=True,
    )
    data = completed.stdout
    strict_files: set[str] = set()
    wide_files: set[str] = set()
    position = 0
    for _ in oids:
        newline = data.index(b"\n", position)
        header = data[position:newline].decode("utf-8", errors="replace").split()
        position = newline + 1
        if len(header) < 3:
            exposure.objects_missing += 1
            continue
        oid, kind, size = header[0], header[1], int(header[2])
        body = data[position : position + size]
        position += size + 1
        exposure.objects_read += 1
        text = body.decode("utf-8", errors="replace")
        if kind == "blob":
            strict = len(rule.strict_runs(text))
            wide = len(rule.wide_runs(text))
            if strict:
                strict_files.add(paths.get(oid, oid))
                exposure.strict_runs += strict
            if wide:
                wide_files.add(paths.get(oid, oid))
                exposure.wide_runs += wide
        elif kind == "commit":
            header_text, _, message = text.partition("\n\n")
            identity = "\n".join(
                line
                for line in header_text.splitlines()
                if line.startswith(("author ", "committer "))
            )
            exposure.strict_in_messages += len(rule.strict_runs(message))
            exposure.wide_in_messages += len(rule.wide_runs(message))
            exposure.strict_in_identities += len(rule.strict_runs(identity))
            exposure.wide_in_identities += len(rule.wide_runs(identity))
        elif kind == "tree":
            exposure.strict_in_trees += len(rule.strict_runs(text))
            exposure.wide_in_trees += len(rule.wide_runs(text))
    exposure.strict_files = len(strict_files)
    exposure.wide_files = len(wide_files)
    for path in paths.values():
        exposure.strict_in_paths += len(rule.strict_runs(path))
        exposure.wide_in_paths += len(rule.wide_runs(path))
    return exposure


# ---------------------------------------------------------------------------
# The citations: does every revision the records cite exist in the published set
# ---------------------------------------------------------------------------


@dataclass
class DanglingCitation:
    """A revision the records cite that the published set does not hold."""

    path: str
    line: int
    token: str
    why: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "line": self.line,
            "token": self.token,
            "why": self.why,
        }


def resolve_citations(candidate: Checkout, published: Checkout) -> list[DanglingCitation]:
    """Every revision the candidate's records cite that the published set lacks.

    **The question is asked of the published set, and it is asked with the
    tree's own judge.** The judge is
    ``tests/test_record_citations.py``, loaded from the candidate's own
    copy -- so the token shapes, the declared absences, the block context
    and the verdict are the tree's, and this tool re-implements none of it.

    **The reachability is the published set's.** The judge reads the world
    out of the repository it is given, and the published checkout is what a
    clone of the published repository would hold: ``HEAD``, every remote
    branch and every tag. A revision that only the working repository's
    extra branches reach is not in that set, which is exactly the case the
    rehearsal found -- a claim the citation witness accepts in a working
    repository and a reader's clone would not.

    **The records read are the candidate's own.** The claim a reader
    checks is the one the published tree makes, so the documents are the
    candidate's copy -- not the working repository's, which may not be the
    tree that would be published at all.

    **The set to ask is the final one.** A revision that only a branch
    which is about to be deleted reaches is not in what a clone of the
    published repository will hold *after* the deletions -- and that is the
    set the publish leaves behind. So the caller asks this of the set
    after the deletions, and reports the push-only answer beside it: the
    two differ by exactly the revisions the deletions would remove.
    """
    judge = _load_module(
        candidate.path / "tests" / CITATION_MODULE_NAME, "_labcairn_citation_judge"
    )
    documents = judge._documents(candidate.path)
    world = judge._world(published.path, documents)
    findings: list[DanglingCitation] = []
    for document in documents:
        text = document.read_text(encoding="utf-8")
        relative = document.relative_to(candidate.path).as_posix()
        for finding in judge._findings(relative, text, world):
            findings.append(
                DanglingCitation(
                    path=finding.path,
                    line=finding.line,
                    token=finding.token,
                    why=finding.why,
                )
            )
    return findings


# ---------------------------------------------------------------------------
# What the publish replaces, and how it is undone
# ---------------------------------------------------------------------------


@dataclass
class Replacement:
    """What the publish moves, and what makes it reversible."""

    old_tip: str = ""
    old_commits: int = 0
    old_roots: tuple[str, ...] = ()
    new_tip: str = ""
    new_commits: int = 0
    new_roots: tuple[str, ...] = ()
    boundary: str = ""
    boundary_depth: int = 0
    commits_moved: int = 0
    tree_changed: bool = False
    old_tip_tree: str = ""
    new_tip_tree: str = ""
    undo_refs: tuple[str, ...] = ()
    undo_command: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "old_tip": self.old_tip,
            "old_commits": self.old_commits,
            "old_roots": list(self.old_roots),
            "new_tip": self.new_tip,
            "new_commits": self.new_commits,
            "new_roots": list(self.new_roots),
            "boundary": self.boundary,
            "boundary_depth": self.boundary_depth,
            "commits_moved": self.commits_moved,
            "tree_changed": self.tree_changed,
            "old_tip_tree": self.old_tip_tree,
            "new_tip_tree": self.new_tip_tree,
            "undo_refs": list(self.undo_refs),
            "undo_command": self.undo_command,
        }


def measure_replacement(repo: Path, old: str, new: str) -> Replacement:
    """What the publish moves, measured.

    **The commits that move.** A rewrite re-hashes every commit after the
    boundary it re-hashes from, so the boundary is the merge-base of the
    published tip and the candidate: the commits at and before it keep
    their ids, and everything after gets a new one.

    **The tip's tree does not change.** The tree at the tip is what a
    reader checks out, so a rewrite that leaves it alone changes the
    history's ids and nothing a reader can see in the files.
    """
    old_tip = git(repo, "rev-parse", old).strip()
    new_tip = git(repo, "rev-parse", new).strip()
    boundary = git(repo, "merge-base", old_tip, new_tip).strip()
    boundary_depth = 0
    commits_moved = 0
    if boundary:
        boundary_depth = int(git(repo, "rev-list", "--count", boundary).strip())
        commits_moved = int(
            git(repo, "rev-list", "--count", f"{boundary}..{new_tip}").strip() or "0"
        )
    old_tree = git(repo, "rev-parse", f"{old_tip}^{{tree}}").strip()
    new_tree = git(repo, "rev-parse", f"{new_tip}^{{tree}}").strip()
    return Replacement(
        old_tip=old_tip,
        old_commits=int(git(repo, "rev-list", "--count", old_tip).strip()),
        old_roots=tuple(
            line.strip()
            for line in git(repo, "rev-list", "--max-parents=0", old_tip).splitlines()
            if line.strip()
        ),
        new_tip=new_tip,
        new_commits=int(git(repo, "rev-list", "--count", new_tip).strip()),
        new_roots=tuple(
            line.strip()
            for line in git(repo, "rev-list", "--max-parents=0", new_tip).splitlines()
            if line.strip()
        ),
        boundary=boundary,
        boundary_depth=boundary_depth,
        commits_moved=commits_moved,
        tree_changed=old_tree != new_tree,
        old_tip_tree=old_tree,
        new_tip_tree=new_tree,
        undo_command=(
            f"git push --force-with-lease=main:{new_tip} origin {old_tip}"
            if old_tip and new_tip
            else ""
        ),
    )


def reachable_refs(repo: Path, old_tip: str) -> tuple[str, ...]:
    """The refs that keep the old tip reachable after the publish.

    **These are the undo window.** A branch that descends from the old
    ``main`` keeps the old history in the host's object store, so a second
    force-push can put it back. When the branches are deleted and the host
    purges the unreachable objects, the old history is gone from the host
    and the undo is no longer possible.

    **Only the host's branches count.** A local branch is a session's work,
    and the host does not serve it -- so a list that included the local
    branches would name an undo that a reader of the host could not use.
    The remote-tracking refs are what the host serves, and the list says
    which of them reach the old tip.
    """
    refs: list[str] = []
    for line in git(
        repo,
        "for-each-ref",
        "--format=%(refname) %(objectname)",
        "refs/remotes",
    ).splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        name, tip = parts
        if name.endswith("/HEAD"):
            continue
        if git_ok(repo, "merge-base", "--is-ancestor", old_tip, tip):
            refs.append(name)
    return tuple(sorted(refs))


# ---------------------------------------------------------------------------
# The report
# ---------------------------------------------------------------------------


@dataclass
class Report:
    """Everything the measurement found."""

    measured_at: str = ""
    repo: str = ""
    candidate: Checkout | None = None
    published: Checkout | None = None
    today: Checkout | None = None
    alone: Checkout | None = None
    candidate_exposure: Exposure | None = None
    published_exposure: Exposure | None = None
    today_exposure: Exposure | None = None
    alone_exposure: Exposure | None = None
    dangling: list[DanglingCitation] = field(default_factory=list)
    dangling_after_push: list[DanglingCitation] = field(default_factory=list)
    doomed_branches: tuple[str, ...] = ()
    replacement: Replacement | None = None
    witnesses: WitnessRun | None = None
    coverage: HostCoverage | None = None
    verdicts: list[tuple[str, bool, str]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "measured_at": self.measured_at,
            "repo": self.repo,
            "candidate": self.candidate.as_dict() if self.candidate else None,
            "published": self.published.as_dict() if self.published else None,
            "today": self.today.as_dict() if self.today else None,
            "alone": self.alone.as_dict() if self.alone else None,
            "candidate_exposure": (
                self.candidate_exposure.as_dict() if self.candidate_exposure else None
            ),
            "published_exposure": (
                self.published_exposure.as_dict() if self.published_exposure else None
            ),
            "today_exposure": (self.today_exposure.as_dict() if self.today_exposure else None),
            "alone_exposure": (self.alone_exposure.as_dict() if self.alone_exposure else None),
            "dangling_citations": [item.as_dict() for item in self.dangling],
            "dangling_citations_after_push": [item.as_dict() for item in self.dangling_after_push],
            "doomed_branches": list(self.doomed_branches),
            "replacement": self.replacement.as_dict() if self.replacement else None,
            "witnesses": self.witnesses.as_dict() if self.witnesses else None,
            "coverage": self.coverage.as_dict() if self.coverage else None,
            "verdicts": [
                {"name": name, "passed": passed, "detail": detail}
                for name, passed, detail in self.verdicts
            ],
        }


def _unread(*exposures: Exposure) -> int:
    """How many objects the census could not read, across every set."""
    return sum(exposure.objects_missing for exposure in exposures)


def judge(
    candidate_exposure: Exposure,
    published_exposure: Exposure,
    alone_exposure: Exposure,
    dangling: list[DanglingCitation],
    witnesses: WitnessRun | None = None,
    coverage: HostCoverage | None = None,
) -> list[tuple[str, bool, str]]:
    """The verdicts, each one a property with a number behind it.

    **The published set and the set after the deletions are judged
    separately, and both are judged.** The rehearsal's finding is that the
    push and the deletion have to happen together: publishing the
    rewritten tip alone leaves the old line reachable through the other
    branches, and a single verdict over "the published set" would report
    the number after the push and hide the fact that the push alone does
    not move it. So there is one verdict for each, and a reader can see
    which of the two is the reason a publish is not yet good.

    **The tree's own witnesses are judged too, and the verdict is about the
    run rather than only about the reds.** A tree that could not be
    measured is **not** a green tree and **not** a red one: the verdict
    says the run was not made, and it fails, because a publish that was
    not measured is a publish that is not yet good. The two are told apart
    in the detail, so a reader knows which one they are looking at.
    """
    verdicts: list[tuple[str, bool, str]] = []
    verdicts.append(
        (
            "the candidate's own history carries no name",
            candidate_exposure.total_strict == 0 and candidate_exposure.total_wide == 0,
            f"strict {candidate_exposure.total_strict}, wide {candidate_exposure.total_wide}",
        )
    )
    verdicts.append(
        (
            "the tree that would be published carries no name",
            published_exposure.total_strict == 0 and published_exposure.total_wide == 0,
            f"strict {published_exposure.total_strict}, wide {published_exposure.total_wide}",
        )
    )
    verdicts.append(
        (
            "the tree that would be published after the branch deletions carries no name",
            alone_exposure.total_strict == 0 and alone_exposure.total_wide == 0,
            f"strict {alone_exposure.total_strict}, wide {alone_exposure.total_wide}",
        )
    )
    verdicts.append(
        (
            "every revision the records cite exists in the tree that would be published",
            not dangling,
            f"{len(dangling)} dangling citation(s)",
        )
    )
    verdicts.append(
        (
            "the census read every object it named",
            candidate_exposure.objects_missing == 0
            and published_exposure.objects_missing == 0
            and alone_exposure.objects_missing == 0,
            f"{_unread(candidate_exposure, published_exposure, alone_exposure)} object(s) unread",
        )
    )
    verdicts.append(_judge_witnesses(witnesses))
    verdicts.append(_judge_coverage(coverage))
    return verdicts


def _judge_coverage(coverage: HostCoverage | None) -> tuple[str, bool, str]:
    """The verdict on the host's CI run over the candidate.

    **Four things can have happened, and they are told apart.** The
    distinction is the whole point of the verdict, because a reader who
    is told "red" when the real answer is "never ran" goes and looks for
    a broken build that was never started, and a reader who is told
    "never ran" when the real answer is "cannot tell" goes and looks for
    a commit that was never pushed when the fault was the network.

    * **green** -- every required context the host reports succeeded.
      The verdict passes.
    * **red** -- the host has the commit and a required context did not
      succeed. The verdict fails and names them.
    * **never ran** -- no run has ever reported on this commit. The
      verdict fails: **this is the state a candidate is in before it is
      pushed**, and the tree's own incident record says the run has to
      happen before the push.
    * **cannot tell** -- the host could not be asked. The verdict fails,
      and the failure is the *measurement*, not the tree -- the same
      distinction the witness verdict draws.

    **All four fail except green, and that is deliberate.** A publish that
    was not measured is a publish that is not yet good, so "cannot tell"
    and "never ran" both fail; **they differ in what the reader is told,
    not in whether the verdict passes.**
    """
    if coverage is None:
        return (
            "a successful CI run on the host covers the candidate",
            False,
            "the host was not asked, so the candidate was not measured",
        )
    if coverage.state == "green":
        return (
            "a successful CI run on the host covers the candidate",
            True,
            f"{coverage.succeeded} of {coverage.checked} required check(s) succeeded",
        )
    if coverage.state == "red":
        detail = coverage.note
        if coverage.red_contexts:
            detail += ": " + ", ".join(coverage.red_contexts)
        return (
            "a successful CI run on the host covers the candidate",
            False,
            detail,
        )
    if coverage.state == "never_ran":
        return (
            "a successful CI run on the host covers the candidate",
            False,
            coverage.note,
        )
    return (
        "a successful CI run on the host covers the candidate",
        False,
        f"the host could not be asked: {coverage.note}",
    )


def _judge_witnesses(witnesses: WitnessRun | None) -> tuple[str, bool, str]:
    """The verdict on the tree's own witnesses, over the tree that would be published.

    **Three things can happen, and they are told apart.**

    * **The run was not made.** The declared environment could not be
      built, or the tree holds no lockfile to build it from. Then the
      verdict fails and says so: a publish that was not measured is a
      publish that is not yet good, and the failure is the *measurement*,
      not the tree.
    * **The run was made and something went red.** Then the verdict fails
      and names the count.
    * **The run was made and nothing went red.** Then the verdict passes.

    **A witness the tree does not hold counts against the run.** The subset
    is declared in the tree being published, and a file it names that the
    tree does not have is a subset that cannot cover what it claims to
    cover -- so it is a finding, not a shrug.
    """
    if witnesses is None:
        return (
            "the tree's own witnesses pass on the tree that would be published",
            False,
            "the witnesses were not run, so the tree was not measured",
        )
    if not witnesses.environment_built:
        return (
            "the tree's own witnesses pass on the tree that would be published",
            False,
            f"the witnesses were not run: {witnesses.environment_note}",
        )
    red = len(witnesses.red)
    missing = len(witnesses.missing)
    lint = witnesses.lint_findings
    lost = witnesses.ledger_lost
    failures: list[str] = []
    if red:
        failures.append(f"{red} witness file(s) red")
    if missing:
        failures.append(f"{missing} witness file(s) the tree does not hold")
    if lint:
        failures.append(f"{lint} lint finding(s)")
    if lost:
        failures.append(f"{lost} witness function(s) lost by the rewrite")
    if failures:
        return (
            "the tree's own witnesses pass on the tree that would be published",
            False,
            ", ".join(failures),
        )
    return (
        "the tree's own witnesses pass on the tree that would be published",
        True,
        f"{len(witnesses.ran)} witness file(s) run, none red",
    )


def render(report: Report) -> str:
    """The report, as text.

    **Counts, paths and ids.** No run's characters: the tool measures the
    exposure in order to keep the material out of the tree's own records.
    """
    lines: list[str] = []
    candidate = report.candidate
    published = report.published
    today = report.today
    alone = report.alone
    exposure = report.candidate_exposure
    published_exposure = report.published_exposure
    today_exposure = report.today_exposure
    alone_exposure = report.alone_exposure
    replacement = report.replacement

    lines.append("# The publish, measured before it happens")
    lines.append("")
    lines.append(f"The repository measured: {report.repo}")
    if candidate is not None:
        lines.append(
            f"The candidate: {candidate.tip} "
            f"({candidate.commits} commits, {len(candidate.roots)} root(s), "
            f"{candidate.merges} merges)"
        )
        lines.append(f"The candidate's checkout: {candidate.path}")
        lines.append(f"Built by: {candidate.method}")
    for label, checkout in (
        ("The tree that would be published", published),
        ("The tree that is published today", today),
        ("The tree that would be published after the branch deletions", alone),
    ):
        if checkout is None:
            continue
        lines.append("")
        lines.append(f"{label}: {checkout.path} ({len(checkout.refs)} ref(s))")
        for ref in checkout.refs:
            lines.append(f"- `{ref}`")
    lines.append("")

    if exposure is not None and published_exposure is not None:
        lines.append("## The exposure, with the tree's own rule")
        lines.append("")
        lines.append("| set | strict | wide |")
        lines.append("|---|---:|---:|")
        lines.append(
            f"| the candidate's own history | {exposure.total_strict} | {exposure.total_wide} |"
        )
        if today_exposure is not None:
            lines.append(
                f"| the tree that is published today | {today_exposure.total_strict} | "
                f"{today_exposure.total_wide} |"
            )
        lines.append(
            f"| the tree that would be published | {published_exposure.total_strict} | "
            f"{published_exposure.total_wide} |"
        )
        if alone_exposure is not None:
            lines.append(
                f"| … and after the branch deletions | {alone_exposure.total_strict} | "
                f"{alone_exposure.total_wide} |"
            )
        lines.append("")
        lines.append(
            "**The push and the deletion have to happen together.** The row "
            "above the last one is what a clone of the published repository "
            "would receive after the push alone; the last row is what it "
            "would receive after the branches that descend from the old "
            "`main` are deleted too. The difference between them is the "
            "whole of the rewrite's visible effect."
        )
        lines.append("")
        lines.append(
            f"Objects read: {exposure.objects_read} in the candidate, "
            f"{published_exposure.objects_read} in the tree that would be "
            f"published, {today_exposure.objects_read if today_exposure else 0} "
            f"in the tree that is published today, "
            f"{alone_exposure.objects_read if alone_exposure else 0} in the "
            "tree after the deletions; unread: "
            f"{exposure.objects_missing + published_exposure.objects_missing}"
            + (f" + {today_exposure.objects_missing}" if today_exposure else "")
            + (f" + {alone_exposure.objects_missing}" if alone_exposure else "")
            + "."
        )
        lines.append("")

    lines.append("## The citations")
    lines.append("")
    lines.append(
        "**The question is asked of the tree the publish leaves behind** -- "
        "`main` alone, after the branches that descend from the old `main` "
        "are deleted. A revision that only one of those branches reaches is "
        "not in a reader's clone of the published repository."
    )
    lines.append("")
    if report.dangling:
        lines.append(
            f"**{len(report.dangling)}** revision(s) the records cite are not in that tree:"
        )
        lines.append("")
        for item in report.dangling[:40]:
            lines.append(f"- `{item.path}:{item.line}` `{item.token}` — {item.why}")
        if len(report.dangling) > 40:
            lines.append(f"- … and {len(report.dangling) - 40} more")
        lines.append("")
        if report.dangling_after_push:
            lines.append(
                f"After the push alone, before the deletions, "
                f"**{len(report.dangling_after_push)}** of them resolve -- the "
                "branches that descend from the old `main` are what still "
                "reach them."
            )
    else:
        lines.append(
            "Every revision the records cite exists in the tree the publish leaves behind."
        )
        if report.dangling_after_push:
            lines.append("")
            lines.append(
                f"After the push alone, before the deletions, "
                f"**{len(report.dangling_after_push)}** would not resolve."
            )
    lines.append("")

    if replacement is not None:
        lines.append("## What the publish replaces")
        lines.append("")
        lines.append("| | before | after |")
        lines.append("|---|---|---|")
        lines.append(f"| the tip | `{replacement.old_tip[:8]}` | `{replacement.new_tip[:8]}` |")
        lines.append(f"| the commits | {replacement.old_commits} | {replacement.new_commits} |")
        lines.append(f"| the roots | {len(replacement.old_roots)} | {len(replacement.new_roots)} |")
        lines.append(
            f"| the tip's tree | `{replacement.old_tip_tree[:8]}` | "
            f"`{replacement.new_tip_tree[:8]}` |"
        )
        lines.append("")
        lines.append(
            f"The boundary the rewrite re-hashes from: `{replacement.boundary[:8]}`, "
            f"{replacement.boundary_depth} commit(s) deep. "
            f"{replacement.commits_moved} commit(s) after it change their ids."
        )
        lines.append(
            "The tip's tree " + ("changes." if replacement.tree_changed else "does not change.")
        )
        lines.append("")
        lines.append("### How it is undone")
        lines.append("")
        if replacement.undo_refs:
            lines.append("The old tip stays reachable from:")
            lines.append("")
            for ref in replacement.undo_refs:
                lines.append(f"- `{ref}`")
            lines.append("")
        lines.append("```")
        lines.append(replacement.undo_command)
        lines.append("```")
        lines.append("")
        lines.append(
            "The undo is only possible while those refs exist. The deletion of "
            "the branches and the host-side purge are what make the publish "
            "irreversible."
        )
        lines.append("")

    _render_witnesses(lines, report)
    _render_coverage(lines, report)

    lines.append("## The verdicts")
    lines.append("")
    for name, passed, detail in report.verdicts:
        lines.append(f"- **{'PASS' if passed else 'FAIL'}** — {name} ({detail})")
    lines.append("")
    lines.append(
        "Publishing is the owner's. This command measures the tree that a "
        "publish would install; it publishes nothing."
    )
    return "\n".join(lines)


def _render_witnesses(lines: list[str], report: Report) -> None:
    """The tree's own witnesses, run against the tree that would be published.

    **The environment is named, because where the run happened is part of
    what the measurement is.** A run in a different environment is a
    different measurement, and a reader who cannot see which environment
    was used cannot tell whether the numbers are comparable.

    **A witness's own failure message is not printed.** The report names
    the witness and says it failed; the assertion's text can carry the
    material the exposure witness exists to keep out of the tree.
    """
    witnesses = report.witnesses
    lines.append("## The tree's own witnesses")
    lines.append("")
    if witnesses is None:
        lines.append(
            "They were not run, so the tree that would be published was not "
            "measured by the tree's own witnesses."
        )
        lines.append("")
        return
    if not witnesses.environment_built:
        lines.append(
            f"**They were not run.** {witnesses.environment_note}. "
            "A tree that could not be measured is not a green one, and not a "
            "red one: the publish is not measured."
        )
        lines.append("")
        return

    lines.append(f"The environment: `{witnesses.environment}`")
    lines.append(f"How it was built: {witnesses.environment_note}")
    lines.append(f"The interpreter: `{witnesses.interpreter}`")
    lines.append("")
    lines.append(
        f"**{len(witnesses.ran)}** witness file(s) run, "
        f"**{len(witnesses.red)}** red, "
        f"**{len(witnesses.missing)}** the tree does not hold."
    )
    lines.append("")
    for finding in witnesses.red:
        lines.append(f"- `{finding.file}` — {finding.witness}")
    for missing in witnesses.missing:
        lines.append(
            f"- `{missing}` — **the tree does not hold it**, so the subset "
            "cannot cover what it claims to cover"
        )
    lines.append("")
    if witnesses.lint_command:
        lines.append(f"The lint (`{witnesses.lint_command}`):")
        if witnesses.lint_findings:
            lines.append(f"**{witnesses.lint_summary}**.")
        else:
            lines.append("clean.")
        lines.append("")
    if witnesses.ledger_summary:
        lines.append(f"The witness ledger across the rewrite: {witnesses.ledger_summary}.")
        lines.append("")


def _sentence(text: str) -> str:
    """The note, as a sentence.

    **The note is written lower-case, because it is used in two places.**
    Here it follows a label -- "**Never ran.**" -- and there it follows
    "the host could not be asked:", and a capital letter in the middle of
    either reads as a mistake.
    """
    if not text:
        return text
    return text[0].upper() + text[1:]


def _render_coverage(lines: list[str], report: Report) -> None:
    """What the host says about a CI run over the candidate.

    **The four states are printed as four states.** The reader is told
    which one they are looking at, because the three that fail all fail
    the verdict and differ in what the reader should do next: a commit
    that has never had a run needs a push and a run, a red commit needs a
    fix, and a host that could not be asked needs a network.

    **No body is printed.** The names of the contexts are the tree's own
    job names, and the count is a count.
    """
    coverage = report.coverage
    lines.append("## The host's CI run over the candidate")
    lines.append("")
    if coverage is None:
        lines.append(
            "The host was not asked, so the candidate was not measured against the host's own runs."
        )
        lines.append("")
        return
    lines.append(f"The candidate: `{coverage.commit}`")
    if coverage.status_code is not None:
        lines.append(f"The host's status code: **{coverage.status_code}**")
    lines.append("")
    if coverage.state == "green":
        lines.append(
            f"**Green.** {coverage.succeeded} of {coverage.checked} required "
            f"check(s) succeeded. {coverage.note}."
        )
        lines.append("")
        return
    if coverage.state == "red":
        lines.append(f"**Red.** {_sentence(coverage.note)}.")
        if coverage.red_contexts:
            lines.append("")
            for name in coverage.red_contexts:
                lines.append(f"- `{name}`")
        if coverage.absent_contexts:
            lines.append("")
            lines.append("These required checks have not reported on this commit at all:")
            for name in coverage.absent_contexts:
                lines.append(f"- `{name}`")
        lines.append("")
        return
    if coverage.state == "never_ran":
        lines.append(f"**Never ran.** {_sentence(coverage.note)}.")
        lines.append("")
        lines.append(
            "**The run has to happen before the push, not after it.** The "
            "branch protection waits for the required checks on the commit "
            "being pushed, and a rewritten tip has never run CI, so the "
            "check-run and the push each wait for the other. The remedy is "
            "to drop the required checks for the push and restore them "
            "afterwards, and the window between dropping them and restoring "
            "them is the window in which a red tip can be pushed."
        )
        lines.append("")
        return
    lines.append(f"**Cannot tell.** The host could not be asked: {_sentence(coverage.note)}.")
    lines.append("")
    lines.append(
        "This is a fact about the measurement and not about the candidate: the "
        "host was never asked, so nothing is known about its runs. It is not "
        "the same answer as 'never ran', which is a fact about the commit."
    )
    lines.append("")


# ---------------------------------------------------------------------------
# The command line
# ---------------------------------------------------------------------------


def _write_utf8(stream: Any) -> None:
    """Ask *stream* for UTF-8, if it can be asked.

    **This machine's code page is cp936, which cannot spell a Han
    character.** A tool that printed a name would print it mangled, and a
    reader comparing the output against the name would find nothing
    **because it could not read the output** -- the green report nobody
    questions.
    """
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is None:
        return
    try:
        reconfigure(encoding=PYTHON_OUTPUT_ENCODING)
    except (OSError, ValueError):  # pragma: no cover - depends on the stream
        return


def _is_inside(inner: Path, outer: Path) -> bool:
    """Whether *inner* is inside *outer*."""
    try:
        inner.relative_to(outer)
    except ValueError:
        return False
    return True


def _remove_tree(path: Path) -> None:
    """Remove a directory tree, including the files git leaves read-only.

    **A plain ``shutil.rmtree`` does not remove a clone on this machine.**
    It walks the tree, unlinks the files, and then fails to remove the
    ``.git`` directory -- and it fails *quietly*: its error handler is
    called for the files it cannot unlink and never for the directory it
    cannot remove, so the tree survives with an empty ``.git`` inside it.
    The next run of the command then refuses to clone into a directory that
    already exists, and the measurement never happens.

    So the tree is removed **bottom up, by hand**: every file is made
    writable and unlinked, every directory is removed after its contents,
    and the whole thing is retried a few times. The retry is for the one
    case the manual walk cannot cover -- a file git still holds open for a
    moment after the clone returns.
    """
    for attempt in range(4):
        if not path.exists():
            return
        try:
            _remove_tree_once(path)
        except OSError:
            if attempt == 3:
                raise
            time.sleep(0.5)
    if path.exists():  # pragma: no cover - the retries above cover it
        raise OSError(f"the directory {path} could not be removed")


def _remove_tree_once(path: Path) -> None:
    """Remove a tree bottom up, making every file writable first."""
    for root, directories, files in os.walk(path, topdown=False):
        for name in files:
            target = Path(root) / name
            with contextlib.suppress(OSError):  # a file already gone
                target.chmod(stat.S_IWRITE)
            target.unlink()
        for name in directories:
            target = Path(root) / name
            with contextlib.suppress(OSError):  # a directory already gone
                target.chmod(stat.S_IWRITE | stat.S_IEXEC)
            target.rmdir()
    path.rmdir()


def host_slug(repo: Path) -> str:
    """The owner and repository the host is asked about, as ``owner/name``.

    **It is read from the repository's own origin remote**, because that
    is the repository the publish would go to: a slug written into this
    script would be a second copy of the repository's identity, and a
    copy drifts. The remote's URL is the tree's own record of where the
    host is.

    **Nothing is returned when the remote says nothing.** A repository
    with no origin has no host to ask, and the caller is told so rather
    than being given a slug that answers for the wrong repository.
    """
    url = git(repo, "remote", "get-url", "origin", check=False).strip()
    if not url:
        return ""
    # **Both shapes the tree's own remotes take.** An SSH remote is
    # ``git@github.com:owner/name.git`` and an HTTPS one is
    # ``https://github.com/owner/name.git``. Both end in the same two
    # path segments, and the slug is those two segments.
    tail = url.rstrip("/").removesuffix(".git")
    parts = tail.replace(":", "/").split("/")
    if len(parts) < 2:
        return ""
    return "/".join(parts[-2:])


def host_branches(repo: Path) -> dict[str, str]:
    """The branches the host serves, each at its own tip.

    **The remote-tracking refs are what the host serves.** A local branch
    is a session's work and the host does not have it, so a list that
    included the local branches would name an undo a reader of the host
    could not use -- and a published set a clone would never receive.
    """
    branches: dict[str, str] = {}
    for line in git(
        repo,
        "for-each-ref",
        "--format=%(refname:strip=3) %(objectname)",
        "refs/remotes",
    ).splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        name, tip = parts
        if not name or name in {"main", "HEAD"}:
            continue
        branches[name] = tip
    return branches


def _fetch_object(checkout: Path, repo: Path, revision: str) -> None:
    """Make sure the checkout's object store holds *revision*.

    **Why this is needed.** The clone is made with ``--no-local``, so it
    gets its own object store and copies only the objects the clone's refs
    reach. A remote-tracking ref in the working repository can be **stale**:
    it names a branch the host has since deleted, and the object it names
    is in the working repository but in no branch the clone fetched. Writing
    that ref into the checkout then fails -- *"cannot update ref ... with
    nonexistent object"* -- and the whole measurement stops.

    **Measured on 2026-12-02.** The working repository carried
    ``refs/remotes/origin/publish/note`` for a branch the host no longer
    served, and the tool could not build any checkout at all.

    **The fetch is of one object, from the repository being measured.** It
    does not bring the working repository's refs into the checkout -- the
    checkout's refs are still the ones this function was told to give it --
    and it does not create an alternate: the object store is still its own.
    """
    present = bounded_git(
        ["git", "-C", str(checkout), "cat-file", "-e", f"{revision}^{{commit}}"],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
    )
    if present.returncode == 0:
        return
    fetched = bounded_git(
        ["git", "-C", str(checkout), "fetch", "--no-tags", str(repo), revision],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
        timeout=CHECKOUT_TIMEOUT_SECONDS,
    )
    if fetched.returncode != 0:
        raise RefusalError(
            f"the revision {revision} could not be brought into the checkout "
            f"({fetched.stderr.strip()}); the tree that would be published "
            "could not be built, so the publish is not measured"
        )


def doomed_branches(repo: Path, old_tip: str, branches: dict[str, str]) -> tuple[str, ...]:
    """The branches that descend from the old ``main``, and so would be deleted.

    **The deletion is part of the publish.** The owner's own checklist
    deletes the branches that descend from the old ``main`` after the
    push, and the rehearsal found that the rewrite's visible effect does
    not happen until they are gone: while they are there, a clone still
    receives the old line.

    So the tool works out which branches those are -- by asking whether
    the old tip is an ancestor of each one -- and reports them. A branch
    that does not descend from the old line survives, and is part of the
    tree the publish leaves behind.
    """
    doomed: list[str] = []
    for name, tip in branches.items():
        if git_ok(repo, "merge-base", "--is-ancestor", old_tip, tip):
            doomed.append(name)
    return tuple(sorted(doomed))


def main(argv: list[str] | None = None) -> int:
    """The command line."""
    _write_utf8(sys.stdout)
    _write_utf8(sys.stderr)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--candidate",
        required=True,
        help="the revision that would become main",
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=REPO_ROOT,
        help="the repository to read the histories from (default: this one)",
    )
    parser.add_argument(
        "--work",
        type=Path,
        default=None,
        help=(
            f"where the checkouts are built, outside the repository (default: {DEFAULT_WORK_ROOT})"
        ),
    )
    parser.add_argument(
        "--published",
        default=None,
        help="the revision main holds today (default: the repository's main)",
    )
    parser.add_argument(
        "--no-other-branches",
        action="store_true",
        help=(
            "measure the published set as main alone, which is what the host "
            "would serve once the branches that descend from the old main are "
            "deleted"
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="print the report as JSON instead of as text",
    )
    parser.add_argument(
        "--no-witnesses",
        action="store_true",
        help=(
            "do not run the tree's own witnesses against the tree that would "
            "be published. The verdict about them then says the run was not "
            "made, and the publish is not measured"
        ),
    )
    parser.add_argument(
        "--witness-before",
        default=None,
        help=(
            "the revision the tree's own witness ledger compares against, so "
            "the witnesses the rewrite lost are named"
        ),
    )
    parser.add_argument(
        "--no-host-coverage",
        action="store_true",
        help=(
            "do not ask the host whether a CI run covered the candidate. The "
            "verdict about it then says the host was not asked, and the "
            "publish is not measured"
        ),
    )
    parser.add_argument(
        "--host",
        default=None,
        help=(
            "the owner and repository the host is asked about, as "
            "`owner/name` (default: the repository's own origin remote)"
        ),
    )
    parser.add_argument(
        "--host-api",
        default="https://api.github.com",
        help=(
            "the host's API root (default: https://api.github.com). A local "
            "address is what the tree's own witness uses to ask a host it "
            "made up"
        ),
    )
    parser.add_argument(
        "--keep",
        action="store_true",
        help="keep the checkouts after the run",
    )
    args = parser.parse_args(argv)

    repo = args.repo.resolve()
    work = (args.work or DEFAULT_WORK_ROOT).resolve()
    if _is_inside(work, repo):
        print(
            f"refusing: the work directory {work} is inside the repository "
            f"{repo}. A workspace inside the checkout makes the run depend on "
            "the tree it measures and leaves the tree dirty.",
            file=sys.stderr,
        )
        return 2

    try:
        candidate_revision = git(repo, "rev-parse", args.candidate).strip()
        published_revision = (
            git(repo, "rev-parse", args.published).strip()
            if args.published
            else git(repo, "rev-parse", "main").strip()
        )

        # **The candidate's own tree**: one branch, no remotes, no tags. This
        # is the tree that would become ``main``, and it is the tree whose
        # records the citation question is about.
        candidate = build_checkout(
            repo,
            work,
            "candidate",
            {"refs/heads/main": candidate_revision},
        )

        # **The branches the host serves**, and which of them descend from
        # the old ``main``. The owner's checklist deletes those after the
        # push, and the rehearsal found that the rewrite's visible effect
        # does not happen until they are gone.
        branches = host_branches(repo)
        doomed = (
            () if args.no_other_branches else doomed_branches(repo, published_revision, branches)
        )
        surviving = {name: tip for name, tip in branches.items() if name not in doomed}

        # **The tree that would be published after the push alone**: the
        # candidate as ``main``, plus every other branch the host still
        # serves, plus the tags. **A clone receives the branches the host
        # serves, not one branch**, so the published exposure is measured
        # over the whole of this set -- and the difference between this set
        # and the one below is exactly what the deletions change.
        after_refs: dict[str, str] = {"refs/heads/main": candidate_revision}
        for name, tip in branches.items():
            after_refs[f"refs/remotes/origin/{name}"] = tip
        after = build_checkout(repo, work, "after", after_refs, tags=True)

        # **The tree that is published today**: ``main`` as it stands, plus
        # the branches the host serves. This is the set the publish
        # replaces, and it is the baseline the rewrite is measured against.
        today_refs: dict[str, str] = {"refs/heads/main": published_revision}
        for name, tip in branches.items():
            today_refs[f"refs/remotes/origin/{name}"] = tip
        today = build_checkout(repo, work, "today", today_refs, tags=True)

        # **The tree the publish leaves behind**: the candidate as ``main``,
        # plus the branches that survive the deletions, plus the tags.
        # **This is the set a reader's clone will hold**, so it is the set
        # the citation question is asked of -- a revision that only a
        # doomed branch reaches is not in it, and that is the case the
        # rehearsal found.
        alone_refs: dict[str, str] = {"refs/heads/main": candidate_revision}
        for name, tip in surviving.items():
            alone_refs[f"refs/remotes/origin/{name}"] = tip
        alone = build_checkout(repo, work, "alone", alone_refs, tags=True)

        rule = load_rule(candidate.path)
        replacement = replace(
            measure_replacement(repo, published_revision, candidate_revision),
            undo_refs=reachable_refs(repo, published_revision),
        )
        dangling = resolve_citations(candidate, alone)
        dangling_after_push = resolve_citations(candidate, after)
        candidate_exposure = measure_exposure(candidate.path, "HEAD", rule)
        after_exposure = measure_published_exposure(after, rule)
        today_exposure = measure_published_exposure(today, rule)
        alone_exposure = measure_published_exposure(alone, rule)
    except RefusalError as error:
        print(f"refusing: {error}", file=sys.stderr)
        return 2

    # **The tree's own witnesses, run against the tree that would be
    # published.** This is the step the publish of 2026-12-01 did not take,
    # and the omission cost the published ``main`` its green. The subset is
    # read from the candidate's own copy, the environment is the one the
    # candidate declares, and the ones that went red are named.
    #
    # **The run is outside the repository.** The environment, the temporary
    # directory and the base temp directory are built under the work
    # directory, which the caller has already been refused if it is inside
    # the checkout.
    witnesses: WitnessRun | None = None
    if not args.no_witnesses:
        witnesses = run_witnesses(
            candidate.path,
            work / "witnesses",
            subset=witness_subset(candidate.path),
            before=args.witness_before,
            source=repo,
        )

    # **And the host is asked whether a CI run covered the candidate.**
    # This is the third remedy the incident record names, and the one the
    # publish of 2026-12-01 did not take: the tip had never been on the
    # host, so no run had reported on it, and the push's own mechanics make
    # the required checks wait for the very push that has to wait for them.
    #
    # **The reading of the required checks is the candidate's own.** The
    # candidate is the tree that would be published, and the contexts the
    # host waits for are the tree's own reading of them -- not this
    # script's copy, and not the live protection's, which is a setting
    # nobody here may change.
    coverage: HostCoverage | None = None
    if not args.no_host_coverage:
        slug = args.host or host_slug(repo)
        if not slug:
            coverage = HostCoverage(
                state="cannot_tell",
                commit=candidate_revision,
                note=(
                    "the repository names no origin remote, so the host that "
                    "would receive the push is not known"
                ),
            )
        else:
            coverage = measure_host_coverage(
                candidate_revision,
                candidate.path,
                slug=slug,
                api_base=args.host_api,
            )

    report = Report(
        measured_at=candidate.tip,
        repo=str(repo),
        candidate=candidate,
        published=after,
        today=today,
        alone=alone,
        candidate_exposure=candidate_exposure,
        published_exposure=after_exposure,
        today_exposure=today_exposure,
        alone_exposure=alone_exposure,
        dangling=dangling,
        dangling_after_push=dangling_after_push,
        doomed_branches=doomed,
        replacement=replacement,
        witnesses=witnesses,
        coverage=coverage,
        verdicts=judge(
            candidate_exposure,
            after_exposure,
            alone_exposure,
            dangling,
            witnesses,
            coverage,
        ),
    )

    if args.json:
        print(json.dumps(report.as_dict(), indent=2, sort_keys=True))
    else:
        print(render(report))

    if not args.keep:
        _remove_tree(work)

    return 0 if all(passed for _, passed, _ in report.verdicts) else 1


if __name__ == "__main__":  # pragma: no cover - the command line
    raise SystemExit(main())
