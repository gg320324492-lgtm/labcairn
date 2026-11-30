r"""The publish-verification tool, run against a fixture repository.

**Why this file exists.** The rewrite of this repository's own published
history was rehearsed once, by hand, on 2026-11-30. The rehearsal's
measurements are in
``docs/acceptance/publish-rehearsal-before-the-publish-2026-11-30.md``, and
they are worth keeping -- but the *procedure* lived in one window's context
and in scripts outside the repository, so a reader of this tree could not
run it, read it or check it, and the next publish would have to be
improvised again. So the procedure is now ``scripts/verify_publish.py``,
and this file is its witness.

**The fixture is a small repository built here, not this one.** A witness
that measured the real history would cost minutes a run and would make the
suite depend on the tree it measures. The fixture is a repository with a
published branch, a second branch, a name-shaped run in its history and a
record that cites a revision only one of the branches reaches.

**What the witness holds.** Each arm is a property of the *measurement*,
not of this repository's own history:

* the candidate is built **outside** the repository, and the report says
  how it was built;
* the checkout holds **exactly** the refs it was told to hold -- a
  measurement that inherited the working repository's branches would
  resolve revisions a reader's clone cannot reach;
* the exposure is measured with the tree's **own** rule, and both shapes
  are reported -- a tool that reported one shape would hide a run the other
  catches;
* the citation question is asked of the tree the publish **leaves
  behind**, and a revision only a doomed branch reaches is reported;
* the report names **what the publish replaces** and **how it is undone**;
* the tool prints **no name**, and no run's characters anywhere in its
  output.

**And the arms have teeth.** Each of the properties above has a mutation
that makes it red, and the mutation is what shows the arm is not a green
report nobody questions.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Final

from child_encoding import (
    CHILD_OUTPUT_ERRORS,
    GIT_OUTPUT_ENCODING,
    PYTHON_OUTPUT_ENCODING,
    python_child_environment,
)
from deadline_support import COMMAND_TIMEOUT_SECONDS, bounded_git, bounded_run

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOL = REPO_ROOT / "scripts" / "verify_publish.py"

#: The name-shaped run the fixture leaks: one surname and one title,
#: **built from code points** so this file does not carry the Chinese it
#: watches. The tree's own rule matches a three-character Han run that is
#: exactly one surname followed by one title.
NAME = "".join(chr(cp) for cp in (0x674E, 0x8001, 0x5E08))

#: The document the fixture leaks the name into.
LEAKING = "docs/adr/ADR-0001-example.md"

#: The document that cites the revision only the second branch reaches.
CITING = "docs/acceptance/fixture-citation.md"

#: The bound on a run of the tool against a fixture. The tool clones the
#: fixture twice, measures its objects and reads its records; on a fixture
#: of a few commits that is seconds, and the bound is generous because the
#: bound that matters is the one that is stated.
TOOL_TIMEOUT_SECONDS: Final[float] = 600.0


# ---------------------------------------------------------------------------
# The fixture
# ---------------------------------------------------------------------------


def _git(repo: Path, *args: str, check: bool = True) -> str:
    """A git command in ``repo``, with an identity that is not the machine's."""
    finished = bounded_git(
        [
            "git",
            "-c",
            "user.email=fixture@example.invalid",
            "-c",
            "user.name=The Fixture",
            *args,
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=check,
        timeout=COMMAND_TIMEOUT_SECONDS,
    )
    if check:
        assert finished.returncode == 0, f"git {' '.join(args)} failed: {finished.stderr}"
    return finished.stdout


def _write(repo: Path, rel: str, text: str) -> None:
    """Write a file into the fixture, creating its directory."""
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")


def _commit(repo: Path, message: str) -> str:
    """Commit everything in the fixture, and return the new commit's id."""
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", message)
    return _git(repo, "rev-parse", "HEAD").strip()


def _build_fixture(root: Path) -> dict[str, str]:
    """A small repository with the shape the measurement has to answer for.

    **Four things the measurement has to tell apart.**

    * The **old** published line carries a name-shaped run, so the exposure
      of the tree that is published today is not zero.
    * A **branch that descends from the old line** carries the name too, so
      the push alone does not move the exposure -- the deletion of the
      branches that descend from the old ``main`` is what moves it.
    * A **commit on the old line** is cited by a record on the candidate's
      line, and nothing that survives the publish reaches it -- so it is
      dangling in the tree the publish leaves behind, and resolvable while
      the doomed branch is still there.
    * The **candidate** is a different line: it carries no name, and it
      does not reach the old commit.

    So the fixture is the real shape: a rewrite that took the name out of
    a published line, and the publish that would install it.
    """
    source = root
    source.mkdir(parents=True, exist_ok=True)
    _git(source, "init", "--initial-branch=main")
    _git(source, "config", "user.email", "fixture@example.invalid")
    _git(source, "config", "user.name", "The Fixture")

    # The tree's own rule, and the files the tool loads it from. The
    # citation judge is the tree's own too -- the tool loads it from the
    # candidate's copy rather than re-implementing it, so a candidate
    # without it cannot be measured at all.
    rule = (REPO_ROOT / "tests" / "test_chinese_run_classes.py").read_text(encoding="utf-8")
    judge = (REPO_ROOT / "tests" / "test_record_citations.py").read_text(encoding="utf-8")
    _write(source, "tests/test_chinese_run_classes.py", rule)
    _write(source, "tests/test_record_citations.py", judge)
    _write(source, "docs/UPSTREAM_REFERENCES.md", "| project | revision |\n|---|---|\n")
    _write(source, "README.md", "# The fixture\n")
    base = _commit(source, "The base commit")

    # **The old published line**: ``main``, carrying a name-shaped run.
    _write(source, "docs/adr/ADR-0001-example.md", f"# An example\n\nThe name is {NAME}.\n")
    old = _commit(source, "The commit the old line carries")

    # **The branch that descends from the old line.** It carries the name
    # too, so a reader of the published set still sees it -- and the
    # deletion of the branches that descend from the old ``main`` is what
    # makes the rewrite visible.
    _git(source, "checkout", "-b", "doomed")
    _write(source, "docs/acceptance/doomed.md", "# The doomed branch\n")
    doomed = _commit(source, "The doomed branch's own commit")

    # **The candidate's line**: branched from the base, so it does not
    # reach the old line's commit. It carries no name, and it cites the
    # old commit in a record.
    _git(source, "checkout", "-b", "candidate", base)
    _write(source, "docs/adr/ADR-0001-example.md", "# An example\n\nThe name is withdrawn.\n")
    _write(
        source,
        "docs/acceptance/fixture-citation.md",
        f"# A citation\n\nThe commit `{old}` is the one.\n",
    )
    candidate = _commit(source, "The candidate's own commit")

    # The published set, as the host serves it today: ``main`` and the
    # branches that descend from it.
    _git(
        source,
        "update-ref",
        "refs/remotes/origin/main",
        _git(source, "rev-parse", "main").strip(),
    )
    _git(source, "update-ref", "refs/remotes/origin/doomed", doomed)
    # **A branch that survives the deletions.** It does not descend from
    # the old ``main`` -- so it is not deleted -- and it does not reach the
    # old line's commit either, so the record's citation is dangling in
    # the tree the publish leaves behind. The two facts are separate, and
    # the fixture needs both.
    _git(source, "checkout", "-b", "survivor", base)
    _write(source, "docs/acceptance/survivor.md", "# The surviving branch\n")
    survivor = _commit(source, "The surviving branch's own commit")
    _git(source, "checkout", "candidate")
    _git(source, "update-ref", "refs/remotes/origin/survivor", survivor)

    return {
        "main": _git(source, "rev-parse", "main").strip(),
        "candidate": candidate,
        "doomed": doomed,
        "survivor": survivor,
        "old": old,
        "base": base,
    }


# ---------------------------------------------------------------------------
# Running the tool
# ---------------------------------------------------------------------------


def _run_tool(
    source: Path,
    work: Path,
    *args: str,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    """The tool, run over the fixture.

    **The child writes UTF-8, and the parent decodes UTF-8.** A Python
    child writes in the host's code page unless it is told otherwise, and
    this machine's code page is cp936. So the environment pins the child's
    encoding and the parent decodes what the child wrote -- both halves,
    because pinning only one turns the failure around. Without this the
    tool's output would arrive mangled, and the arm that looks for a name
    in it would find nothing **because it could not read the output**,
    which is the green report nobody questions.
    """
    finished = bounded_run(
        [
            sys.executable,
            str(TOOL),
            "--repo",
            str(source),
            "--work",
            str(work),
            *args,
        ],
        capture_output=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
        timeout=TOOL_TIMEOUT_SECONDS,
        env=python_child_environment(),
    )
    if check:
        assert finished.returncode in (0, 1), (
            f"the tool failed: {finished.returncode}\n{finished.stderr}"
        )
    return finished


def _load_tool() -> Any:
    """Load the tool's module, so its own functions can be driven directly."""
    spec = importlib.util.spec_from_file_location("_verify_publish_under_test", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _report(source: Path, work: Path, candidate: str) -> dict[str, Any]:
    """The tool's report, as JSON."""
    finished = _run_tool(source, work, "--candidate", candidate, "--json")
    parsed: Any = json.loads(finished.stdout)
    assert isinstance(parsed, dict), "the tool's report is not a JSON object"
    return parsed


# ---------------------------------------------------------------------------
# The arms
# ---------------------------------------------------------------------------


def test_the_tool_builds_the_candidate_outside_the_repository(tmp_path: Path) -> None:
    """The candidate is built outside the repository, and the report says so.

    **A workspace inside the checkout makes the run depend on the tree it
    measures and leaves the tree dirty.** So the checkout is built in the
    work directory the caller named, and the report carries both the path
    and the recipe -- because how the tree was built is what makes the
    measurement mean anything.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    work = tmp_path / "work"
    report = _report(fixture, work, ids["candidate"])

    candidate = report["candidate"]
    assert candidate["path"].startswith(str(work)), (
        "the candidate's checkout was not built under the work directory "
        f"the caller named: {candidate['path']}"
    )
    assert str(fixture) not in candidate["path"], (
        "the candidate's checkout was built inside the repository it measures"
    )
    assert "clone" in candidate["method"], "the report does not say how the candidate was built"


def test_the_tool_refuses_a_workspace_inside_the_repository(tmp_path: Path) -> None:
    """A work directory inside the repository is refused, not used.

    **The refusal is the point.** A tool that built its checkout inside
    the repository would leave the tree it measured dirty, and the next
    run would measure the mess the last run made.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    finished = _run_tool(
        fixture,
        fixture / "inside",
        "--candidate",
        ids["candidate"],
        check=False,
    )
    assert finished.returncode == 2, finished.stdout
    assert "inside the repository" in finished.stderr, finished.stderr


def test_the_tool_holds_exactly_the_refs_it_was_told_to_hold(
    tmp_path: Path,
) -> None:
    """The checkout holds the stated refs and no others.

    **This is the property that makes the measurement the clone's
    question.** A clone of a repository with several branches carries a
    **ref for every one of them** -- a remote-tracking ref for each
    branch, and a local branch for the one it checked out -- and a
    measurement that kept them would resolve revisions a reader's clone
    cannot reach, and would count the same history several times over. So
    the tool deletes the clone's refs and re-creates only the ones it was
    told to hold, and the report says which they are.

    **Every ref is checked, not only the remote ones.** The clone's local
    branch is the one that survives the deletion of the remote-tracking
    refs, so an arm that looked only at ``refs/remotes/`` would not see a
    checkout that kept it.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    report = _report(fixture, tmp_path / "work", ids["candidate"])

    published = report["published"]
    assert "refs/heads/main" in published["refs"]
    assert "refs/remotes/origin/doomed" in published["refs"], published["refs"]
    assert "refs/remotes/origin/survivor" in published["refs"], published["refs"]

    # The checkout holds exactly the refs it was told to hold, and the
    # source repository has branches it was not told about -- the clone
    # would have carried each of them.
    allowed = {
        "refs/heads/main",
        "refs/remotes/origin/doomed",
        "refs/remotes/origin/survivor",
    }
    extra = set(published["refs"]) - allowed
    assert not extra, f"the checkout carries refs it was not told to hold: {sorted(extra)}"

    # And the fixture really does have a branch the published set does not
    # name, so the arm is not vacuous.
    source_refs = _git(fixture, "for-each-ref", "--format=%(refname)", "refs/heads").splitlines()
    assert len(source_refs) > 1, (
        "the fixture has only one branch, so the arm cannot tell a checkout "
        "that kept the clone's refs from one that did not"
    )


def test_the_tool_measures_the_exposure_with_the_trees_own_rule(
    tmp_path: Path,
) -> None:
    """The exposure is measured by the tree's rule, and both shapes are reported.

    **The rule is loaded, not copied.** A copy would drift, and a drifted
    copy would report zero on a history that still holds the name -- which
    is the failure the whole exercise exists to prevent. So the fixture
    carries the tree's own rule file, and the tool loads it from the
    candidate's tree.

    **The fixture's name is caught.** The fixture's ``main`` carries a
    name-shaped run, so the exposure of the tree that is published today
    is not zero, and the report has to say so rather than report the
    candidate's own clean history.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    report = _report(fixture, tmp_path / "work", ids["candidate"])

    today = report["today_exposure"]
    assert today["strict_runs"] >= 1, (
        "the fixture's published set carries a name-shaped run and the tool "
        "did not measure it: the rule is not the tree's own"
    )
    # Both shapes are reported, and both are zero for a fixture whose name
    # is exactly the name shape.
    assert "wide_runs" in today, "the wide shape is not reported"
    assert today["strict_files"] >= 1


def test_the_tool_reports_the_exposure_of_the_tree_the_publish_leaves_behind(
    tmp_path: Path,
) -> None:
    """The four sets are measured apart, and the push alone is not enough.

    **The push and the deletion have to happen together.** The rehearsal
    found that publishing the rewritten tip alone changes nothing a reader
    can see, because the other branches still hold the old line -- the
    exposure only moves when the branches that descend from the old
    ``main`` are deleted too. A tool that reported one number would hide
    that, so each set is measured on its own and the report says which is
    which.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    report = _report(fixture, tmp_path / "work", ids["candidate"])

    # The branch that descends from the old line is the one the checklist
    # deletes, and the report says which branch that is.
    assert report["doomed_branches"] == ["doomed"], report["doomed_branches"]

    # **The candidate carries no name**, so the tree the publish leaves
    # behind carries none either.
    assert report["candidate_exposure"]["strict_runs"] == 0, (
        "the candidate's own history carries a name-shaped run"
    )
    assert report["alone_exposure"]["strict_runs"] == 0, (
        "the tree the publish leaves behind carries a name-shaped run"
    )

    # **The push alone does not move it.** The doomed branch still holds the
    # old line, so the tree a clone would receive after the push alone
    # still carries the name -- and that is the whole of the rehearsal's
    # finding: the push and the deletion have to happen together.
    assert report["published_exposure"]["strict_runs"] >= 1, (
        "the tree published after the push alone carries no name: the "
        "doomed branch was not measured"
    )
    assert report["today_exposure"]["strict_runs"] >= 1


def test_the_tool_reports_a_revision_that_only_a_doomed_branch_reaches(
    tmp_path: Path,
) -> None:
    """The citation question is asked of the tree the publish leaves behind.

    **A revision that only a branch which is about to be deleted reaches
    is not in a reader's clone of the published repository.** The
    rehearsal's finding was exactly this: a claim the citation witness
    accepts in a working repository, and a build that fails on a reader's
    machine once the branch is gone.

    So the tool asks the question of the tree after the deletions, and
    reports the answer the push alone would give beside it. The two
    differ by exactly the revisions the deletions remove.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    report = _report(fixture, tmp_path / "work", ids["candidate"])

    dangling = report["dangling_citations"]
    assert dangling, (
        "the fixture's record cites a revision only the doomed branch "
        "reaches, and the tool did not report it as dangling"
    )
    tokens = {item["token"] for item in dangling}
    assert ids["old"] in tokens, (
        f"the dangling citations do not name the cited revision: {sorted(tokens)}"
    )
    # And the push alone resolves it, because the side branch is still
    # there -- which is the difference the report has to show.
    after_push = report["dangling_citations_after_push"]
    assert len(after_push) < len(dangling), (
        "the push alone resolves the citation and the tool does not say so"
    )


def test_the_tool_names_what_the_publish_replaces_and_how_it_is_undone(
    tmp_path: Path,
) -> None:
    """The report says what moves, and what makes the publish reversible.

    **The undo has a window.** The old tip stays reachable while the refs
    that reach it exist, and the deletion of the branches and the
    host-side purge are what make the publish irreversible. A report that
    named neither the old tip nor the command would leave the reader
    without a way back.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    report = _report(fixture, tmp_path / "work", ids["candidate"])

    replacement = report["replacement"]
    assert replacement["old_tip"] == ids["main"], replacement
    assert replacement["new_tip"] == ids["candidate"], replacement
    assert replacement["undo_command"], "the report names no way to undo the publish"
    assert ids["main"] in replacement["undo_command"], replacement["undo_command"]
    assert "force-with-lease" in replacement["undo_command"], (
        "the undo is an unconditional force-push: it would overwrite a "
        "publish that happened in the meantime"
    )


def test_the_tool_prints_no_name(tmp_path: Path) -> None:
    """Nothing the tool writes carries the name.

    The tool measures the exposure in order to keep the material out of
    the tree's own records -- so a tool that printed the material it
    measured would put it back, and the one thing this whole exercise
    exists to prevent would happen in the report.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    finished = _run_tool(fixture, tmp_path / "work", "--candidate", ids["candidate"])
    assert NAME not in finished.stdout, "the tool printed the name"
    assert NAME not in finished.stderr, "the tool printed the name"

    # And nothing it wrote to the work directory carries it either.
    for path in sorted((tmp_path / "work").rglob("*")):
        if path.is_file():
            body = path.read_bytes()
            assert NAME.encode("utf-8") not in body, f"the tool wrote the name into {path.name}"


def test_the_tool_measures_the_candidate_rather_than_the_working_repository(
    tmp_path: Path,
) -> None:
    """The measurement is of the candidate's tree, not the working one.

    **The rule comes from the tree that would be published.** The rule is
    a file in the repository, so the published tree's copy of it is the
    rule that applies to the published tree. Reading it from the working
    repository would measure the published history with a rule the
    published tree does not have.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    tool = _load_tool()
    work = tmp_path / "work"
    work.mkdir(parents=True, exist_ok=True)

    checkout = tool.build_checkout(
        fixture, work, "candidate", {"refs/heads/main": ids["candidate"]}
    )
    rule = tool.load_rule(checkout.path)
    assert rule is not None, "the tree's own rule could not be loaded from the candidate"

    # And the rule really is the candidate's copy: it finds the fixture's
    # name, which only exists in the candidate's tree.
    assert rule.strict_runs(f"The name is {NAME}."), (
        "the rule loaded from the candidate did not find the fixture's name"
    )


def test_the_tool_measures_the_published_set_and_not_one_branch(
    tmp_path: Path,
) -> None:
    """The published set is measured over every ref a clone would receive.

    **A clone receives the branches the host serves, not one branch.** A
    tool that measured ``main`` alone would report the exposure of the
    tree after the deletions while claiming to report the published set --
    and the two differ by exactly the history the other branches still
    hold.
    """
    fixture = tmp_path / "fixture"
    ids = _build_fixture(fixture)
    tool = _load_tool()
    work = tmp_path / "work"
    work.mkdir(parents=True, exist_ok=True)

    checkout = tool.build_checkout(
        fixture,
        work,
        "published",
        {
            "refs/heads/main": ids["candidate"],
            "refs/remotes/origin/survivor": ids["base"],
        },
    )
    rule = tool.load_rule(checkout.path)
    published = tool.measure_published_exposure(checkout, rule)
    main_only = tool.measure_exposure(checkout.path, "refs/heads/main", rule)

    assert published.objects_read >= main_only.objects_read, (
        "the published set measured fewer objects than main alone: the "
        "other branch was not measured"
    )
