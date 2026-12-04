"""The history-rewrite tool, run against a fixture history.

**Why this file exists.** On 2026-11-29 a window took a name out of
``main``'s published history. Every number it reported was measured and
every witness it ran passed. **But the procedure was the session's
improvisation**: nine scripts lived outside the repository, in a shared
notes folder, where a reader of this tree could not run them, read them or
check them. The next time a name has to leave a history, the same
improvisation would be repeated, and the second one would be the one that
misses something.

So the procedure is now ``scripts/rewrite_history.py``, and this file is
its witness. **The fixture is a small history built here, not ``main``.** A
witness that rewrote the repository's own history would cost minutes a run
and would leave the tree dirty; a fixture keeps the test cheap and keeps
the tool honest, because the tool has to work on a history it has never
seen.

**What the witness holds.** The tool is asked to do the whole job on the
fixture, and the fixture is then asked the questions the job is judged by:

* the merges are **kept** — a rewrite that drops a merge is a different
  history;
* the tree at the tip is **identical** — a rewrite of the history must not
  change what the tree holds;
* the citations are **re-pointed** — a document that names a commit the
  rewrite moved has to name the commit's new id, at the same width;
* the exposure is **measured at zero** — by the tree's own rule, loaded
  rather than re-typed, so the number is the tree's number.

**And the arms.** Each of those is a separate test, so a failure names the
property that broke rather than "the rewrite went wrong". Each has a
mutation that makes it fail, and the mutation is what shows the arm has
teeth.

**The fixture's name is built from code points.** The example name is
assembled at run time from three code points, so this file spends **none**
of the budget it protects: the tree's own rule counts a Han run in this
file if it were written out, and the point of the tree's rule is that it
counts.
"""

from __future__ import annotations

import importlib.util
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest
from child_encoding import (
    CHILD_OUTPUT_ERRORS,
    GIT_OUTPUT_ENCODING,
    PYTHON_OUTPUT_ENCODING,
    python_child_environment,
)
from deadline_support import COMMAND_TIMEOUT_SECONDS, bounded_git, bounded_run

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOL = REPO_ROOT / "scripts" / "rewrite_history.py"

#: The name-shaped run the fixture leaks: one surname and one title,
#: **built from code points** so this file does not carry the Chinese it
#: watches. The tree's own rule matches a three-character Han run that is
#: exactly one surname followed by one title.
NAME = "".join(chr(cp) for cp in (0x674E, 0x8001, 0x5E08))

#: The document the fixture leaks the name into.
DOC = "docs/adr/ADR-0001-example.md"

#: The document that cites the commit the fixture leaks into.
CITING = "docs/acceptance/fixture-citation.md"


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


def _git_bytes(repo: Path, *args: str) -> bytes:
    """A git command's **raw** output, in bytes.

    **A blob is bytes, and a text pipe is not a byte pipe.** The arms that
    compare what the batch read answered against what the blob holds have
    to compare bytes: a blob that is not valid UTF-8 comes back from a
    text-mode read mangled, and the comparison would then be about the
    mangling rather than about the answer.
    """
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
        check=True,
        timeout=COMMAND_TIMEOUT_SECONDS,
    )
    return finished.stdout


def _write(repo: Path, rel: str, text: str) -> None:
    """Write a file into the fixture, creating its directory."""
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")


def _commit(repo: Path, message: str) -> str:
    """Commit everything in the fixture and return the new commit's id."""
    _git(repo, "add", "--all")
    _git(repo, "commit", "-m", message)
    return _git(repo, "rev-parse", "HEAD").strip()


def _build_fixture(repo: Path) -> dict[str, str]:
    """Build the fixture history and return what the witness asks about.

    The history is:

    1. a commit that **leaks** the name into a document;
    2. a commit that **cites** the leaking commit, in a document and in a
       commit message;
    3. a side branch and a **merge**, so there is a merge to keep;
    4. a commit whose message cites the **side branch**, which is merged
       later — so the citation points forward in the import stream and
       filter-repo cannot translate it on its own;
    5. the **redaction commit**: the tree withdraws the name.
    """
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "fixture@example.invalid")
    _git(repo, "config", "user.name", "The Fixture")

    # 1. The leak.
    _write(repo, DOC, f"# ADR-0001\n\nThe advisor is {NAME}.\n\nThe review was thorough.\n")
    leaked = _commit(repo, "Record the advisor")

    # 2. A document that cites the leaking commit, and a message that
    #    cites it too.
    _write(repo, CITING, f"The advisor record is `{leaked}`.\n")
    _commit(repo, "Cite the advisor record")

    # 3. A side branch, and a merge of it.
    _git(repo, "checkout", "-b", "side")
    _write(repo, "side.txt", "side work\n")
    side = _commit(repo, "Side work")
    _git(repo, "checkout", "main")
    _write(repo, "main.txt", "main work\n")
    _commit(repo, "Main work")

    # 4. A **commit message** that cites the **side branch**, which is
    #    merged later. The citation points forward in filter-repo's import
    #    stream, so filter-repo's own hash translation cannot resolve it:
    #    this is the case the message pass exists for. The id has to be
    #    in the **message**, not in a file — a file's bytes are rewritten
    #    as content, and a message's are rewritten as text.
    _write(repo, "forward.txt", "the side branch is recorded\n")
    _commit(repo, f"Mention the side branch {side}")
    _git(repo, "merge", "--no-ff", "side", "-m", "Merge the side branch")
    merge = _git(repo, "rev-parse", "HEAD").strip()

    # 5. The redaction: the tree withdraws the name.
    _write(repo, DOC, "# ADR-0001\n\nThe advisor is redacted.\n\nThe review was thorough.\n")
    _commit(repo, "The record names no advisor")

    return {
        "leaked": leaked,
        "side": side,
        "merge": merge,
        "tip": _git(repo, "rev-parse", "HEAD").strip(),
        "tree": _git(repo, "rev-parse", "HEAD^{tree}").strip(),
        "merges": str(len(_git(repo, "rev-list", "--merges", "HEAD").splitlines())),
        "commits": str(len(_git(repo, "rev-list", "HEAD").splitlines())),
    }


def _build_abbreviation_fixture(repo: Path) -> dict[str, str]:
    """A history whose document cites a commit by an abbreviation.

    The history is:

    1. a commit that **leaks** the name into a document;
    2. a document that cites the leaking commit by its **abbreviation** —
       seven characters, which is how the tree's own records cite;
    3. the **redaction commit**.
    """
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "fixture@example.invalid")
    _git(repo, "config", "user.name", "The Fixture")

    _write(repo, DOC, f"# ADR-0001\n\nThe advisor is {NAME}.\n")
    leaked = _commit(repo, "Record the advisor")

    _write(repo, CITING, f"The advisor record is `{leaked[:7]}`.\n")
    _commit(repo, "Cite the advisor record")

    _write(repo, DOC, "# ADR-0001\n\nThe advisor is redacted.\n")
    _commit(repo, "The record names no advisor")

    return {"leaked": leaked, "abbreviated": leaked[:7]}


# --------------------------------------------------------------------------- #
# the fixture templates: built once a process, copied per test
# --------------------------------------------------------------------------- #

#: The template directory names, under the run's base temp directory.
FIXTURE_TEMPLATE_NAME = "history-rewrite-fixture-template"
ABBREVIATION_TEMPLATE_NAME = "history-rewrite-abbreviation-template"
RESTRUCTURE_TEMPLATE_NAME = "history-rewrite-restructure-template"
VERBATIM_TEMPLATE_NAME = "history-rewrite-verbatim-template"

#: How many times a fixture's history has been built: once per template, and
#: once per test under the old shape. The witness at the foot of this file
#: reads it: a fixture that went back to building per test moves it on every
#: call, and a template built once a process moves it four times a run.
_BUILDS = 0

#: How many templates this process has built. The same witness reads it: a
#: template built per test rather than per process moves it on the second
#: call, which is the saving the module exists for.
_TEMPLATES = 0

#: The templates built so far, by their absolute path.
_TEMPLATE_DIRS: dict[str, Path] = {}

#: How many copies of each template have been handed out, by the template's
#: name. The witnesses at the foot of this file read them: a fixture that
#: handed out a template itself, or one directory to two tests, leaves these
#: at zero while the tests still pass.
_TEMPLATE_COPIES: dict[str, int] = {}


def builds() -> int:
    """How many times a fixture's history has been built this process."""
    return _BUILDS


def template_builds() -> int:
    """How many templates this process has built."""
    return _TEMPLATES


def template_copies(name: str) -> int:
    """How many copies of the template *name* this process has handed out."""
    return _TEMPLATE_COPIES.get(name, 0)


def _template(
    tmp_path_factory: pytest.TempPathFactory,
    name: str,
    build: Builder,
) -> Path:
    """The template *name*, built by *build* on first use in this run.

    The base temp directory is the run's own, and pytest clears it on the
    way in, so a template found here was built by this run. A directory a
    half-finished build left behind is removed before the build is retried:
    a template with no ``.git`` is not a repository, and handing one out
    would fail in the arm that copies it rather than here.
    """
    global _TEMPLATES, _BUILDS
    root = tmp_path_factory.getbasetemp() / name
    key = str(root)
    if key not in _TEMPLATE_DIRS:
        shutil.rmtree(root, ignore_errors=True)
        root.mkdir(parents=True)
        build(root)
        _BUILDS += 1
        _TEMPLATES += 1
        _TEMPLATE_DIRS[key] = root
    return _TEMPLATE_DIRS[key]


def _copy_template(template: Path, target: Path) -> Path:
    """*target*, a real copy of *template*.

    **The copy is the point, and it has to be a real one.** ``copytree``
    writes every byte under the target, so a test that commits, edits a
    document or deletes a branch changes only its own repository. A hard
    link would be one object under two names, and the first test that
    committed would be committing into the next test's history.

    **The copy is counted by the template's name, not its path.** The name
    is what an arm asks for and what the witness reads; the path is the
    run's own base temp directory, which changes from run to run.
    """
    shutil.copytree(template, target)
    _TEMPLATE_COPIES[template.name] = _TEMPLATE_COPIES.get(template.name, 0) + 1
    return target


#: The builders, and the name of the template each one builds.
#:
#: The four histories are **different repositories** — a leak, a citation, a
#: side branch and a merge in one; an abbreviation in another; a restructured
#: table in a third; CRLF and a byte-for-byte licence text in the fourth — so
#: they are four templates, not one. What they share is the *shape*: every arm
#: wants a repository that already exists, and building one costs 26 ``git``
#: processes.
Builder = Callable[[Path], dict[str, str]]

#: The commit each builder's ``leaked`` fact names, as a revision of the tip.
#:
#: **Named, not carried.** The facts an arm asks about are read back from the
#: copy it was handed, so an arm that measured the wrong repository would say
#: so; the only thing stated here is *which* commit of the template's history
#: the leak is. The full fixture's leak is the root, because the merge sits
#: between it and the tip and no single ``~n`` counts past a merge.
LEAKED_AT: Final = {
    "_build_fixture": "main~5",
    "_build_abbreviation_fixture": "main~2",
    "_build_restructure_fixture": "main~2",
    "_build_verbatim_fixture": "main~4",
}

#: The builders, by the template name each one's history is kept as. **Read
#: by name, so the table is checked against the module** — an arm that asks
#: for a template no builder makes is a mistake the witness below names.
BUILDERS: Final = {
    FIXTURE_TEMPLATE_NAME: "_build_fixture",
    ABBREVIATION_TEMPLATE_NAME: "_build_abbreviation_fixture",
    RESTRUCTURE_TEMPLATE_NAME: "_build_restructure_fixture",
    VERBATIM_TEMPLATE_NAME: "_build_verbatim_fixture",
}


def _builder(name: str) -> Builder:
    """The builder the template *name* is made by.

    **Read out of the module, so the table cannot name a builder that is
    not there.** A table of function objects would be a second copy of this
    file, and a builder renamed would leave the table naming nothing; this
    reads the name the table holds and fails if the module has no such
    function.
    """
    build = globals().get(BUILDERS[name])
    assert build is not None, (
        f"the template {name!r} names the builder {BUILDERS[name]!r}, and this "
        "module has no such function"
    )
    assert callable(build), f"the builder {BUILDERS[name]!r} is not callable"
    return build  # type: ignore[no-any-return]


def _facts(repo: Path, build: Builder) -> dict[str, str]:
    """What the witness asks about, read from *repo* itself.

    The ids are the repository's own, so a copy that was not the template's
    history — or a template that changed under it — is a different answer
    rather than the same one carried forward.
    """
    name = build.__name__
    facts: dict[str, str] = {"leaked": _git(repo, "rev-parse", LEAKED_AT[name]).strip()}
    if build is _build_abbreviation_fixture:
        facts["abbreviated"] = facts["leaked"][:7]
    elif build is _build_verbatim_fixture:
        facts["verbatim"] = (repo / VERBATIM).read_text(encoding="utf-8")
    else:
        # The full fixture and the restructured one both end in a single
        # commit with no merge, so the tip's tree is the fact the arms ask
        # about; the full fixture's merge and side branch are found by
        # asking which parents exist rather than by counting from the tip.
        facts["tip"] = _git(repo, "rev-parse", "main").strip()
        facts["tree"] = _git(repo, "rev-parse", "main^{tree}").strip()
    if build is _build_fixture:
        # The merge is the tip's first parent; the side branch is the
        # second, and only a merge has one.
        facts["side"] = _git(repo, "rev-parse", "main^1^2").strip()
        facts["merge"] = _git(repo, "rev-parse", "main^1").strip()
        facts["merges"] = str(len(_git(repo, "rev-list", "--merges", "main").splitlines()))
        facts["commits"] = str(len(_git(repo, "rev-list", "main").splitlines()))
    return facts


def _fixture(
    target: Path,
    tmp_path_factory: pytest.TempPathFactory,
    build: Builder,
) -> dict[str, str]:
    """*target*, a copy of the template *build* made, and what to ask it.

    The template is built **once a process** and copied per test; the copy
    is ``shutil.copytree``, so a test that commits, edits a document or
    deletes a branch changes only its own repository.
    """
    name = next(key for key, value in BUILDERS.items() if value == build.__name__)
    _copy_template(_template(tmp_path_factory, name, build), target)
    return _facts(target, build)


def _run_tool(source: Path, work: Path, tree: Path = REPO_ROOT) -> subprocess.CompletedProcess[str]:
    """The tool, run over the fixture.

    **The child writes UTF-8, and the parent decodes UTF-8.** A Python
    child writes in the host's code page unless it is told otherwise, and
    this machine's code page is cp936. So the environment pins the child's
    encoding and the parent decodes what the child wrote — both halves,
    because pinning only one turns the failure around. Without this the
    tool's output would arrive mangled, and the arm that looks for a name
    in it would find nothing **because it could not read the output**,
    which is the green report nobody questions.
    """
    return bounded_run(
        [
            sys.executable,
            str(TOOL),
            "--source",
            str(source),
            "--ref",
            "main",
            "--work",
            str(work),
            "--tree",
            str(tree),
        ],
        capture_output=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
        timeout=COMMAND_TIMEOUT_SECONDS * 6,
        env=python_child_environment(),
    )


def _mirror(work: Path) -> Path:
    """The mirror the tool leaves behind."""
    return work / "mirror.git"


def _rewritten(work: Path, *args: str, check: bool = True) -> str:
    """A git command in the rewritten mirror."""
    return _git(_mirror(work), *args, check=check)


def _filter_repo_available() -> bool:
    """Whether ``git filter-repo`` is importable by this interpreter.

    **The rewrite arms need it and the refusal arms do not.** The tool
    rewrites the history with ``git filter-repo``.

    **It is a declared dependency now.** On 2026-11-30 it was not: it was
    absent from the ``dev`` group, so ``uv sync`` did not install it, so
    **seven of the ten arms skipped on the CI runners as well as on a
    developer machine** — and the arms that skipped are the ones that check
    the rewrite itself. A check that never runs is not a check, so the
    dependency is declared (``pyproject.toml``'s ``dev`` group) and locked
    (``uv.lock``), and this function now finds it.

    **It is still checked, because a declared dependency is a claim, not a
    guarantee.** A runner that installs from a lockfile the tree does not
    hold, a developer whose environment drifted, and a future removal of
    the dependency all reach this function with the same answer: absent.
    When it is absent the arms skip — and the skip says **what was not
    checked**, because a skip that only names the missing tool reads as a
    green report with a footnote.

    So the reason names the arms that did not run, and
    ``test_the_rewrite_arms_are_not_skipped`` holds the tree to it: the
    skip is **watched**, not merely **stated**.
    """
    return importlib.util.find_spec("git_filter_repo") is not None


#: The arms that need ``git filter-repo``. **Named, not counted**, so the
#: skip reason can list what did not run and the watcher can check the
#: list against the arms that carry the marker.
REWRITE_ARMS: Final = (
    "test_the_tool_rewrites_the_fixture_and_measures_zero",
    "test_the_tool_re_points_the_citation_at_the_new_id",
    "test_the_tool_corrects_a_message_that_names_a_moved_commit",
    "test_the_tool_measures_the_exposure_with_the_trees_own_rule",
    "test_the_tool_refuses_a_citation_it_cannot_resolve",
    "test_the_tool_refuses_a_blob_citation",
    "test_the_tool_prints_no_name",
    "test_the_tool_leaves_a_later_revision_of_a_document_alone",
    "test_the_tool_re_points_an_abbreviated_citation",
    "test_the_tool_leaves_a_file_it_never_touched_byte_for_byte",
    "test_the_tool_re_points_a_document_without_touching_its_other_bytes",
)

#: The arms that run **without** ``git filter-repo``: the two refusals
#: that come from the tree and the one that comes from the missing tool
#: itself. They are the arms a runner without the dependency can still
#: judge, which is why the tool checks the tree's own rule **before** it
#: asks whether it has filter-repo.
REFUSAL_ARMS: Final = (
    "test_the_tool_refuses_when_the_trees_rule_cannot_be_loaded",
    "test_the_tool_refuses_a_tree_without_the_registry",
    "test_the_tool_refuses_without_git_filter_repo",
)

#: What the skip says when the dependency is missing. **It names what was
#: not checked**, so the report says more than "something was skipped":
#: the rewrite arms — the ones that hold the tool to the properties the
#: job is judged by — did not run.
SKIP_REASON: Final = (
    "git-filter-repo is not installed, so the rewrite arms did not run: "
    "the history was not rewritten, the citation was not re-pointed, the "
    "commit message was not corrected, the exposure was not measured and "
    "the rewritten history was not checked for the name. Only the refusal "
    "arms ran. git-filter-repo is a declared dev dependency; if this skip "
    "is reported, the environment did not get it."
)

needs_filter_repo = pytest.mark.skipif(
    not _filter_repo_available(),
    reason=SKIP_REASON,
)


def _build_restructure_fixture(repo: Path) -> dict[str, str]:
    """A history whose redaction commit also restructured the document.

    The history is:

    1. a commit that **leaks** the name into a table;
    2. the **redaction commit**, which withdraws the name and restructures
       the table around it — so the hunk the tool derives from carries
       more than the withdrawal: a line the tree never withdrew, and the
       blank line that separated the two parts of the table;
    3. a commit that revises the table again and keeps one of those lines
       and none of the name, so the tip of the history holds a version the
       rule does not describe.
    """
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "fixture@example.invalid")
    _git(repo, "config", "user.name", "The Fixture")

    head = "| row | note |\n| --- | --- |\n"
    advisor = f"| the advisor | {NAME} |\n"
    redacted = "| the advisor | redacted |\n"
    beta = "| row two | beta |\n"
    gamma = "| row two | gamma |\n"
    delta = "| row three | delta |\n"

    _write(repo, DOC, f"# ADR-0001\n\n{head}{advisor}{beta}\n{delta}")
    leaked = _commit(repo, "Record the advisor")

    # A document that cites the leaking commit, so that the tool has a
    # citation to re-point and the rewrite has a re-pointing commit on top
    # of it.
    _write(repo, CITING, f"The advisor record is `{leaked}`.\n")
    _commit(repo, "Cite the advisor record")

    _write(repo, DOC, f"# ADR-0001\n\n{head}{redacted}{gamma}{delta}")
    _commit(repo, "Withdraw the advisor")

    # The later revision: one of the lines the redaction commit's hunk
    # touched, and none of the name.
    _write(repo, DOC, f"# ADR-0001\n\n{head}{redacted}{beta}{delta}")
    _commit(repo, "Revise the table again")

    return {
        "tree": _git(repo, "rev-parse", "main^{tree}").strip(),
        "commits": _git(repo, "rev-list", "--count", "main").strip(),
        "leaked": leaked,
    }


@needs_filter_repo
def test_the_tool_leaves_a_later_revision_of_a_document_alone(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """A rule derived from one revision must not rewrite another revision.

    **The case.** A redaction commit took a name out of a document *and*
    restructured the table around it, so the hunk the tool derives from
    carries more than the withdrawal. A later commit revised the table
    again, keeping one of the lines the hunk touched and none of the name,
    so the tip of the history holds a version the rule does not describe.

    **What the tool must do.** Withdraw the name, rewrite the history,
    and leave the document at the tip alone. Without the guards the rule
    rewrites that line, and the whitespace rule the same hunk carries
    takes every line break in the document with it — so the tree at the
    tip changes, and the tool refuses to report the rewrite as a success.
    """
    source = tmp_path / "fixture"
    facts = _fixture(source, tmp_path_factory, _build_restructure_fixture)
    work = tmp_path / "work"

    finished = _run_tool(source, work)
    assert finished.returncode == 0, (
        f"the tool did not complete:\n{finished.stdout}\n{finished.stderr}"
    )

    # The tree at the tip of the **rewrite** is identical: the rule the
    # tool derived describes the revision the withdrawal was made in, and
    # not the revision the tip holds.
    tree = _rewritten(work, "rev-parse", "main^^{tree}").strip()
    assert tree == facts["tree"], (
        f"the rewrite changed the tree at the tip: {facts['tree']} -> {tree}"
    )
    assert f"tip tree before       {facts['tree']}" in finished.stdout, (
        f"the tool did not measure the tree at the tip as it was:\n{finished.stdout}"
    )
    assert f"tip tree rewritten    {facts['tree']}" in finished.stdout, (
        f"the tool measured a tree at the tip that is not the tree it started "
        f"from:\n{finished.stdout}"
    )

    # The document at the tip is byte for byte the one the fixture holds.
    document = _rewritten(work, "show", f"main^:{DOC}")
    expected = (source / DOC).read_text(encoding="utf-8")
    assert document == expected, (
        "the rewrite changed the document at the tip, and the tree at the tip "
        "is supposed to be identical"
    )

    # **The document in the history keeps its line breaks.** The hunk the
    # tool derives from carries a rule whose removed text is a line break
    # -- the blank line the table lost -- and an unbounded replace of a
    # line break takes every line break in the document with it. The
    # document at the leaking commit is the one the rule fires on, so it is
    # the one that shows the damage.
    leaking = _rewritten(work, "rev-list", "--reverse", "main").splitlines()[0]
    in_history = _rewritten(work, "show", f"{leaking}:{DOC}")
    original = _git(source, "show", f"{facts['leaked']}:{DOC}")
    assert in_history.count("\n") == original.count("\n"), (
        "the rewrite took the document's line breaks with it: "
        f"{original.count(chr(10))} line breaks became {in_history.count(chr(10))}"
    )
    assert NAME not in in_history, "the name is still in the history the rewrite produced"

    # The name is still gone: the withdrawal happened, and the exposure the
    # tree's own rule measures is zero.
    assert "exposure strict       1 runs in 1 files -> 0 runs in 0 files" in finished.stdout, (
        f"the tool did not measure the exposure as zero:\n{finished.stdout}"
    )


#: A file the history holds byte for byte, the way the tree holds its
#: licence texts: copied from an upstream source and never rewritten.
VERBATIM: Final = "licenses/verbatim.txt"

#: An id, in a document's bytes.
_ID_BYTES: Final = re.compile(rb"[0-9a-f]{7,40}")


def _write_bytes(repo: Path, rel: str, data: bytes) -> None:
    """Write bytes into the fixture, creating its directory."""
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _without_ids(data: bytes) -> bytes:
    """The bytes with every id taken out of them."""
    return _ID_BYTES.sub(b"", data)


def _build_verbatim_fixture(repo: Path) -> dict[str, str]:
    """A fixture whose history holds a file copied byte for byte.

    **The case.** The tree keeps its licence texts exactly as their
    upstream sources publish them, and a document that cites a commit may
    itself be written with CRLF. The re-point reads every document the
    tree holds, replaces the ids in it, and writes the documents back on
    top of the rewritten history -- and a re-point that reads its documents
    through a text pipe loses the line breaks on the way, and writes back
    files whose bytes it never meant to change.

    **What the fixture holds.** A document that cites the leaking commit
    and ends its lines with CRLF; a line-ending rule that keeps the
    licence texts as their upstream sources published them; and a licence
    text copied byte for byte, which no rule and no citation ever touches.
    """
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "fixture@example.invalid")
    _git(repo, "config", "user.name", "The Fixture")
    _git(repo, "config", "core.autocrlf", "false")

    # The leak, and the document that cites it -- written with CRLF, and
    # committed before the line-ending rule exists, so the history holds
    # its line breaks.
    _write(repo, DOC, f"# ADR-0001\n\nThe advisor is {NAME}.\n\nThe review was thorough.\n")
    leaked = _commit(repo, "Record the advisor")
    _write_bytes(repo, CITING, f"The advisor record is `{leaked}`.\r\n".encode())
    _commit(repo, "Cite the advisor record")

    # The withdrawal: the tree takes the name back out, so the commit that
    # carried it moves -- and the citation in the document has to move with
    # it.
    _write(repo, DOC, "# ADR-0001\n\nThe advisor is redacted.\n\nThe review was thorough.\n")
    _commit(repo, "The record names no advisor")

    # The line-ending rule, and the file it protects.
    _write_bytes(repo, ".gitattributes", b"* text=auto eol=lf\nlicenses/*.txt -text\n")
    _commit(repo, "Declare the line endings")
    payload = b"First line of the licence.\r\nSecond line of the licence.\r\n"
    _write_bytes(repo, VERBATIM, payload)
    _commit(repo, "Copy a licence text byte for byte")

    return {"leaked": leaked, "verbatim": payload.decode("utf-8")}


@needs_filter_repo
def test_the_tool_leaves_a_file_it_never_touched_byte_for_byte(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """A file the re-point never mentions comes back byte for byte.

    **The case.** The re-point reads every document the tree holds and
    writes them back on top of the rewritten history. A file no citation
    ever mentions is not part of that commit -- and writing it back would
    put a copy of it into the history whose bytes differ from the ones it
    had, because the read went through a text pipe and the line breaks
    came back normalised.

    **What the tool must do.** Rewrite the history, re-point the documents
    that carry a citation, and leave every other file exactly as the
    history held it. **This is not a detail.** The tree's licence texts are
    copied byte for byte from their upstream sources, and the tree records
    their upstream hashes; a rewrite that normalised them would make the
    record a lie, and the licence a copy of a copy.

    **The measurement is the bytes.** The file is read out of the rewritten
    mirror and compared with the bytes the fixture committed.
    """
    source = tmp_path / "fixture"
    _fixture(source, tmp_path_factory, _build_verbatim_fixture)
    work = tmp_path / "work"

    finished = _run_tool(source, work)
    assert finished.returncode == 0, (
        f"the tool did not complete:\n{finished.stdout}\n{finished.stderr}"
    )

    before = _git_bytes(source, "show", f"main:{VERBATIM}")
    after = _git_bytes(_mirror(work), "show", f"main:{VERBATIM}")
    assert after == before, (
        f"the rewrite changed a file it never touched: {before!r} -> {after!r}. "
        f"The re-point writes back the documents it re-points, and a document "
        f"it did not re-point is not part of that commit."
    )


@needs_filter_repo
def test_the_tool_re_points_a_document_without_touching_its_other_bytes(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The re-point changes the id in a document and nothing else.

    **The case.** The document is written with CRLF, so a re-point that
    reads it through a text pipe gets a document whose line breaks are
    LF, and writes that back. The id in it moves -- which is the re-point's
    job -- and the line breaks move with it, which is not.

    **What the tool must do.** Change the id, and leave the rest of the
    document's bytes exactly as they were. The measurement is the document
    with the ids taken out: it has to be the same document before and
    after, and the line breaks have to be the same line breaks.
    """
    source = tmp_path / "fixture"
    facts = _fixture(source, tmp_path_factory, _build_verbatim_fixture)
    work = tmp_path / "work"

    finished = _run_tool(source, work)
    assert finished.returncode == 0, (
        f"the tool did not complete:\n{finished.stdout}\n{finished.stderr}"
    )

    before = _git_bytes(source, "show", f"main:{CITING}")
    after = _git_bytes(_mirror(work), "show", f"main:{CITING}")
    assert b"\r\n" in before, (
        "the fixture's citing document does not hold CRLF, so this arm would be measuring nothing"
    )
    assert after.count(b"\r\n") == before.count(b"\r\n"), (
        "the re-point changed the document's line breaks: "
        f"{before.count(bytes([13, 10]))} became {after.count(bytes([13, 10]))}"
    )
    assert _without_ids(after) == _without_ids(before), (
        "the re-point changed more of the document than the id it re-points: "
        f"{_without_ids(before)!r} -> {_without_ids(after)!r}"
    )
    assert facts["leaked"] not in after.decode("utf-8"), (
        "the re-point did not re-point the citation at all, so this arm "
        "measured a document that was never rewritten"
    )


# --------------------------------------------------------------------------- #
# the arms
# --------------------------------------------------------------------------- #


@needs_filter_repo
def test_the_tool_rewrites_the_fixture_and_measures_zero(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The whole job, on a history that held a name.

    The tool is run once, and the fixture is asked every question the job
    is judged by. This is the arm that says the tool *does the thing*.
    """
    source = tmp_path / "fixture"
    facts = _fixture(source, tmp_path_factory, _build_fixture)
    work = tmp_path / "work"

    finished = _run_tool(source, work)
    assert finished.returncode == 0, (
        f"the tool did not complete:\n{finished.stdout}\n{finished.stderr}"
    )

    # The exposure, measured by the tree's own rule: the fixture held the
    # name before, and holds none of it after.
    assert "exposure strict       1 runs in 1 files -> 0 runs in 0 files" in finished.stdout, (
        f"the tool did not measure the exposure as zero:\n{finished.stdout}"
    )
    assert "exposure wide         1 runs in 1 files -> 0 runs in 0 files" in finished.stdout, (
        f"the tool did not measure the wide exposure as zero:\n{finished.stdout}"
    )

    # The merges are kept.
    merges = len(_rewritten(work, "rev-list", "--merges", "main").splitlines())
    assert merges == int(facts["merges"]), (
        f"the rewrite kept {merges} merges and the fixture had {facts['merges']}"
    )

    # The tree at the tip of the **rewrite** is identical: a rewrite of the
    # history must not change what the tree holds. The re-pointing commit
    # that sits on top of it does change the documents, and its tree is a
    # different tree — so the tool reports the two separately, and the
    # witness asks for the rewrite's.
    tree = _rewritten(work, "rev-parse", "main^^{tree}").strip()
    assert tree == facts["tree"], (
        f"the rewrite changed the tree at the tip: {facts['tree']} -> {tree}"
    )

    # The commit count: the rewrite keeps every commit the fixture had,
    # and the re-pointing commit the tool puts **on top of** the rewritten
    # history adds exactly one.
    commits = len(_rewritten(work, "rev-list", "main").splitlines())
    rewritten_commits = len(_rewritten(work, "rev-list", "main^").splitlines())
    assert rewritten_commits == int(facts["commits"]), (
        f"the rewritten history holds {rewritten_commits} commits and the "
        f"fixture had {facts['commits']}; a rewrite must not add or drop a commit"
    )
    assert commits == rewritten_commits + 1, (
        "the tool did not put exactly one re-pointing commit on top of the rewritten history"
    )


@needs_filter_repo
def test_the_tool_re_points_the_citation_at_the_new_id(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """A document that names a moved commit names the commit's new id.

    The width is kept too: the citation was an abbreviation, and a
    re-point that turned it into a full id would change what the document
    says rather than what it points at.
    """
    source = tmp_path / "fixture"
    facts = _fixture(source, tmp_path_factory, _build_fixture)
    work = tmp_path / "work"
    finished = _run_tool(source, work)
    assert finished.returncode == 0, finished.stderr

    cited = _rewritten(work, "show", f"main:{CITING}")
    assert facts["leaked"] not in cited, (
        "the re-pointed document still names the commit the rewrite moved"
    )

    # The new id it names must **resolve** to the commit the old id named.
    # A re-point that produced a token that names nothing would look right
    # and be wrong, which is the whole rot this arm exists for.
    new_ids = [
        token.strip("`")
        for token in cited.split("`")
        if len(token.strip("`")) >= 7 and all(c in "0123456789abcdef" for c in token.strip("`"))
    ]
    assert new_ids, f"the re-pointed document names no id at all: {cited!r}"
    resolved = _rewritten(work, "rev-parse", f"{new_ids[0]}^{{commit}}").strip()
    old_subject = _git(source, "show", "-s", "--format=%s", facts["leaked"]).strip()
    new_subject = _rewritten(work, "show", "-s", "--format=%s", resolved).strip()
    assert new_subject == old_subject, (
        f"the re-pointed citation names {new_subject!r}, and the commit the old "
        f"id named was {old_subject!r}"
    )

    # The width is kept: the citation was the full id, and the re-point
    # gives the full id. A re-point that shortened it to an abbreviation
    # would change what the document says rather than what it points at.
    assert len(new_ids[0]) == len(facts["leaked"]), "the re-point changed the width of the citation"


@needs_filter_repo
def test_the_tool_re_points_an_abbreviated_citation(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """A document that cites a moved commit by an abbreviation is re-pointed.

    **The shape.** ``git cat-file --batch-check`` answers with the object's
    **full** id, so an answer keyed by what the token resolved to holds no
    entry for the token the document wrote. The tool then judges every
    abbreviated citation to name nothing, counts it unresolved and leaves
    it — and the document still names the commit the rewrite moved.

    **Measured on 2026-11-30 on ``main`` at ``3fcaeaac``:** with the
    answer keyed by its full id the tool re-pointed **454** citations and
    left **1632** unresolved, and the tree's own record-citations witness
    went red on the status board's abbreviations.
    """
    source = tmp_path / "fixture"
    facts = _fixture(source, tmp_path_factory, _build_abbreviation_fixture)
    work = tmp_path / "work"
    finished = _run_tool(source, work)
    assert finished.returncode == 0, finished.stderr

    cited = _rewritten(work, "show", f"main:{CITING}")
    assert facts["abbreviated"] not in cited, (
        "the document still cites the commit the rewrite moved, by the abbreviation it had"
    )

    # The width is kept: the citation was an abbreviation, and a re-point
    # that turned it into a full id would change what the document says
    # rather than what it points at.
    tokens = re.findall(r"`([0-9a-f]+)`", cited)
    assert len(tokens) == 1, f"the document does not hold one citation: {cited}"
    assert len(tokens[0]) == len(facts["abbreviated"]), (
        f"the re-point changed the citation's width: "
        f"{len(facts['abbreviated'])} became {len(tokens[0])}"
    )

    # And it names the commit the old abbreviation named: the rewrite keeps
    # the message, and the message is what says which commit this is.
    resolved = _rewritten(work, "rev-parse", tokens[0]).strip()
    assert _rewritten(work, "show", "-s", "--format=%B", resolved) == _git(
        source, "show", "-s", "--format=%B", facts["leaked"]
    ), f"the re-pointed citation names another commit: {tokens[0]}"


@needs_filter_repo
def test_the_tool_corrects_a_message_that_names_a_moved_commit(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """A commit message that names a moved commit names the new id.

    **The case is the forward citation.** The message names a commit that
    is merged *later*, so at the time filter-repo translates the message
    the commit has not been imported and the translation cannot resolve it.
    The message pass is what resolves it, and it runs to a fixpoint
    because the pass itself moves the id it writes.
    """
    source = tmp_path / "fixture"
    facts = _fixture(source, tmp_path_factory, _build_fixture)
    work = tmp_path / "work"
    finished = _run_tool(source, work)
    assert finished.returncode == 0, finished.stderr

    # The pass must have **run**: a pass that found nothing would leave
    # the citation standing, and the arm below would be measuring a
    # fixture that never exercised the mechanism.
    assert "message passes        1" in finished.stdout, (
        f"the message pass did not run:\n{finished.stdout}"
    )
    assert "message citations     1" in finished.stdout, (
        f"the message pass fixed no citation:\n{finished.stdout}"
    )

    messages = _rewritten(work, "log", "--format=%B", "main")
    assert facts["side"] not in messages, (
        "a commit message still names the commit the rewrite moved"
    )

    # And the token it now names must resolve to a commit that exists.
    import re

    tokens = set(re.findall(r"\b[0-9a-f]{7,40}\b", messages))
    stale = [
        token
        for token in tokens
        if _rewritten(work, "cat-file", "-t", token, check=False).strip() == ""
    ]
    assert not stale, f"a message names ids the rewritten history does not hold: {stale}"

    # The token must name the **same commit** the old id named. A message
    # that named some other commit would be a re-point that produced a
    # plausible answer.
    new_ids = sorted(token for token in tokens if token != facts["side"])
    resolved = _rewritten(work, "rev-parse", f"{new_ids[0]}^{{commit}}").strip()
    old_subject = _git(source, "show", "-s", "--format=%s", facts["side"]).strip()
    new_subject = _rewritten(work, "show", "-s", "--format=%s", resolved).strip()
    assert new_subject == old_subject, (
        f"the corrected message names {new_subject!r}, and the commit the old "
        f"id named was {old_subject!r}"
    )


@needs_filter_repo
def test_the_tool_measures_the_exposure_with_the_trees_own_rule(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The number the tool prints is the tree's number.

    The rule is ``tests/test_chinese_run_classes.py``'s own
    ``_name_shaped_runs``, loaded rather than re-typed. This arm holds two
    things: that the tool measures the fixture's name before the rewrite,
    and that it uses the tree's rule rather than a copy of it.
    """
    source = tmp_path / "fixture"
    _fixture(source, tmp_path_factory, _build_fixture)
    work = tmp_path / "work"
    finished = _run_tool(source, work)
    assert finished.returncode == 0, finished.stderr

    # The rule the tree holds, loaded the way the tool loads it.
    sys.path.insert(0, str(REPO_ROOT / "tests"))
    import test_chinese_run_classes as rule_module

    assert rule_module._name_shaped_runs(f"text {NAME} text") == [NAME], (
        "the fixture's name is not of the shape the tree's rule catches, so "
        "the fixture does not exercise the rule"
    )
    assert rule_module._name_shaped_runs("no name here") == []

    # The tool's own report says the exposure was one before and zero
    # after, which is the number the tree's rule gives for the fixture.
    assert "exposure strict       1 runs in 1 files -> 0 runs in 0 files" in finished.stdout


@needs_filter_repo
def test_the_tool_refuses_a_citation_it_cannot_resolve(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """A token that names nothing is counted, not rewritten.

    The tool re-points a citation it can resolve to a commit of the old
    history. A token that names no object at all — a CI run id, a digest
    prefix — is not a citation the tool can judge, and rewriting it would
    be a guess. It is counted as unresolved and left alone.

    **The tokens are lowercase hex**, because that is the shape the tree's
    own citation witness judges: a code span whose whole content is
    lowercase hex of 7 to 64 characters. A code span holding ``succeeded``
    is not a citation the tree judges at all, so a tool that rewrote it
    would be rewriting something the tree never claimed was a citation.
    """
    source = tmp_path / "fixture"
    _fixture(source, tmp_path_factory, _build_fixture)
    _write(
        source,
        CITING,
        "The advisor record is in `deadbee` and the run was `abcdef1`.\n",
    )
    _git(source, "add", "--all")
    _git(source, "commit", "-m", "Cite things that are not commits")
    work = tmp_path / "work"
    finished = _run_tool(source, work)
    assert finished.returncode == 0, finished.stderr

    assert "citations unresolved  2" in finished.stdout, (
        f"the tool did not count the unresolvable citations:\n{finished.stdout}"
    )
    cited = _rewritten(work, "show", f"main:{CITING}")
    assert "deadbee" in cited, "the tool rewrote a token it could not resolve"
    assert "abcdef1" in cited, "the tool rewrote a token it could not resolve"


@needs_filter_repo
def test_the_tool_refuses_a_blob_citation(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """A citation that names a blob is counted, not re-pointed.

    The rewrite replaces the blobs it redacts, and a document that names a
    blob has to be **changed** rather than re-pointed — which is a decision
    for a reader, not for this tool.
    """
    source = tmp_path / "fixture"
    _fixture(source, tmp_path_factory, _build_fixture)
    blob = _git(source, "rev-parse", f"main:{DOC}").strip()
    _write(source, CITING, f"The document is `{blob}`.\n")
    _git(source, "add", "--all")
    _git(source, "commit", "-m", "Cite the document by blob")
    work = tmp_path / "work"
    finished = _run_tool(source, work)
    assert finished.returncode == 0, finished.stderr

    assert "citations blob/tree   1" in finished.stdout, (
        f"the tool did not count the blob citation:\n{finished.stdout}"
    )
    cited = _rewritten(work, "show", f"main:{CITING}")
    assert blob in cited, "the tool re-pointed a citation that names a blob"


def test_the_tool_refuses_when_the_trees_rule_cannot_be_loaded(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """A rewrite whose exposure cannot be measured is not attempted.

    The tool measures the exposure with the tree's own rule, loaded from
    the tree. A tree that does not hold the rule cannot be measured with,
    and a tool that measured with a copy of it would print a number that
    looks like the tree's and is not.
    """
    source = tmp_path / "fixture"
    _fixture(source, tmp_path_factory, _build_fixture)

    # A tree with no rule module at all.
    empty_tree = tmp_path / "empty-tree"
    (empty_tree / "tests").mkdir(parents=True)
    work = tmp_path / "work"
    finished = _run_tool(source, work, tree=empty_tree)
    assert finished.returncode != 0, "the tool ran without the tree's rule"
    assert "REFUSED" in finished.stdout, finished.stdout
    assert "name-shape rule" in finished.stdout, finished.stdout


def test_the_tool_refuses_a_tree_without_the_registry(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """A tree whose registry cannot be read is not rewritten.

    The registry is what tells a **withdrawal** from the project rewording
    its own voice. Without it the tool would apply every rule it derived,
    including the ones that rewrite the tree's own Chinese — so it stops.
    """
    source = tmp_path / "fixture"
    _fixture(source, tmp_path_factory, _build_fixture)

    partial_tree = tmp_path / "partial-tree"
    (partial_tree / "tests").mkdir(parents=True)
    shutil_copy = (REPO_ROOT / "tests" / "test_chinese_run_classes.py").read_text(encoding="utf-8")
    (partial_tree / "tests" / "test_chinese_run_classes.py").write_text(
        shutil_copy, encoding="utf-8"
    )
    work = tmp_path / "work"
    finished = _run_tool(source, work, tree=partial_tree)
    assert finished.returncode != 0, "the tool ran without the tree's registry"
    assert "REFUSED" in finished.stdout, finished.stdout
    assert "run registry" in finished.stdout, finished.stdout


@needs_filter_repo
def test_the_tool_prints_no_name(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """Nothing the tool writes carries the name.

    The tool prints counts, paths and ids. A tool that printed the
    material it removed would put the name back into the tree's own
    records — which is the one thing the rewrite exists to prevent.
    """
    source = tmp_path / "fixture"
    _fixture(source, tmp_path_factory, _build_fixture)
    work = tmp_path / "work"
    finished = _run_tool(source, work)
    assert finished.returncode == 0, finished.stderr
    assert NAME not in finished.stdout, "the tool printed the name"
    assert NAME not in finished.stderr, "the tool printed the name"

    # And nothing it wrote to the scratch carries the name either.
    for path in sorted(work.rglob("*")):
        if path.is_file():
            body = path.read_bytes()
            assert NAME.encode("utf-8") not in body, f"the tool wrote the name into {path.name}"


def test_the_tool_refuses_without_git_filter_repo(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The tool says what is missing rather than failing halfway through.

    ``git filter-repo`` is **not** one of this repository's dependencies: it
    rewrites a repository, and this repository is a product. A runner that
    has only the declared dependencies therefore cannot run the rewrite.

    **The refusal carries the install line.** A traceback from a missing
    module names the symptom; a refusal that says which module and how to
    get it names the cause.
    """
    source = tmp_path / "fixture"
    _fixture(source, tmp_path_factory, _build_fixture)

    # The tool is asked to run with a tree that has no filter-repo: the
    # check is the tool's own, so the arm drives it through the tool's
    # entry point rather than through a second copy of the rule.
    script = f"""
import importlib.util, sys
sys.path.insert(0, r"{TOOL.parent}")
real = importlib.util.find_spec
def fake(name, *a, **k):
    return None if name == "git_filter_repo" else real(name, *a, **k)
importlib.util.find_spec = fake
import rewrite_history
try:
    rewrite_history.require_filter_repo()
except rewrite_history.RefusalError as error:
    print("REFUSED:", error)
    raise SystemExit(2)
print("NO REFUSAL")
"""
    finished = bounded_run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
        timeout=COMMAND_TIMEOUT_SECONDS,
        env=python_child_environment(),
    )
    assert finished.returncode != 0, "the tool did not refuse"
    assert "REFUSED:" in finished.stdout, finished.stdout
    assert "git-filter-repo" in finished.stdout, (
        "the refusal did not say how to get the missing tool"
    )


# --------------------------------------------------------------------------- #
# the watcher of the skip
# --------------------------------------------------------------------------- #


def test_the_rewrite_arms_are_not_skipped() -> None:
    """The rewrite arms run, or the run says which of them did not.

    **Why this arm exists.** Until 2026-11-30 ``git filter-repo`` was not a
    declared dependency, so ``uv sync`` did not install it and **seven of
    the ten arms skipped** — in CI as well as on a developer machine. The
    skip was visible in the report, but a visible skip is not a checked
    arm: the arms that skipped are the ones that hold the tool to the
    properties the job is judged by, and a run that skips them looks green
    while checking nothing about the rewrite.

    **So the dependency is declared and the skip is watched.** This arm
    fails when the rewrite arms are skipped, and it fails **by name** — it
    says which arms did not run, rather than that "some tests were
    skipped".

    **The tree's own rule is the rule this arm applies.** The evaluation
    harness says it in a line: *"A skipped witness is a failed witness."*
    A skip that names a platform fact is accepted and recorded; a skip
    that names nothing standing is a failure. **A missing dependency is
    neither** — it is not a fact about the machine, it is the tree's
    environment failing to have what it declared. So this arm **fails**
    when the rewrite arms are skipped, and the message says what to do.

    **The watch has five parts, and each catches a different way the arms
    could stop running.**

    *The arms are the ones this file names.* The list is read off the
    module's own functions rather than trusted, so an arm renamed or
    added cannot drift away from the list that says which arms matter.

    *The arms are not skipped.* The mark on each arm carries the
    condition; this reads it. If the dependency is absent, the arms
    carry ``skipif(True)`` and this fails, naming each arm.

    *The refusal arms are never skipped.* They need no dependency, so a
    skip on one of them is a broken marker and not an honest gap.

    *The dependency is declared, locked and installed.* A declaration in
    ``pyproject.toml`` that no lock carries is a claim nothing installs,
    and a workflow that syncs without the dev group is an environment
    that does not get the tool even when it is locked. All three are
    checked, and the last is checked by reading the workflow's install
    step rather than by assuming what it says.

    *The skip reason names what was not checked.* Checked whether or not
    the skip is active, because a reason that names only the missing tool
    reads as a green report with a footnote.
    """
    arms = _arms_in_this_module()

    # 1. The arms are the ones this file names. **Read off the module,
    #    not off the list**, so an arm renamed or added cannot drift.
    marked = {name for name, (carries, _) in arms.items() if carries}
    assert marked == set(REWRITE_ARMS), (
        "the arms carrying the rewrite marker are not the arms this file "
        "names, so the watcher below would watch the wrong set:\n"
        f"  marked but not named: {sorted(marked - set(REWRITE_ARMS))}\n"
        f"  named but not marked: {sorted(set(REWRITE_ARMS) - marked)}"
    )

    # 2. The refusal arms carry no marker at all: they need no
    #    dependency, so a skip on one is a broken marker.
    for name in REFUSAL_ARMS:
        assert name in arms, f"the refusal arm {name} is not in this module"
        carries, _ = arms[name]
        assert not carries, (
            f"the refusal arm {name} carries the rewrite marker, so it would "
            "be skipped where the dependency is absent — but it needs no "
            "dependency, and a skip there is a broken marker"
        )

    # 3. The rewrite arms are **not skipped**. This is the watch.
    skipped = sorted(name for name, (carries, condition) in arms.items() if carries and condition)
    assert not skipped, (
        "the rewrite arms did not run:\n  "
        + "\n  ".join(skipped)
        + "\n\nThe dependency is declared in pyproject.toml's dev group and "
        "locked in uv.lock, so a runner that syncs it has it. If this is "
        "reported, the environment did not get it — run `uv sync` — or the "
        "mark is skipping an arm whose dependency is present.\n\n"
        f"What was not checked: {SKIP_REASON}"
    )

    # 4. The dependency is declared, locked and installed by the CI.
    assert _dependency_is_declared(), (
        "git-filter-repo is not in pyproject.toml's dev group, so a runner "
        "that installs the declared dependencies will not have it and the "
        "rewrite arms will skip there"
    )
    assert _lock_declares_git_filter_repo(), (
        "git-filter-repo is not in uv.lock, so a runner that installs from "
        "the lock with --frozen will not have it and the rewrite arms will "
        "skip there"
    )
    assert _ci_installs_the_dev_group(), (
        "the python workflow does not install the dev group, so the "
        "rewrite arms will skip on the runners even though the dependency "
        "is declared and locked"
    )

    # 5. The skip reason names what was not checked. **Checked whether or
    #    not the skip is active**, because a reason that says only "a tool
    #    was missing" is the green report with a footnote.
    assert "did not run" in SKIP_REASON, "the skip reason does not say what was not checked"
    for phrase in ("rewritten", "re-pointed", "corrected", "measured", "name"):
        assert phrase in SKIP_REASON, (
            f"the skip reason does not say that the {phrase} was not checked"
        )


def _arms_in_this_module() -> dict[str, tuple[bool, bool]]:
    """Each test in this module, and whether it carries the rewrite marker.

    **The marker's condition, read off the function itself.** The value is
    a plain bool — ``skipif(True)`` when the dependency is absent,
    ``skipif(False)`` when it is there — so the watcher can say what the
    skip *will* do without running the arms.

    **Read from the module, not from a list.** A hand-written list of the
    arms is a second copy of this file, and it drifts: an arm renamed
    leaves the copy naming a test that no longer exists, and the watcher
    passes while watching nothing. This reads the arms as they are, so
    the watch cannot go stale quietly.
    """
    found: dict[str, tuple[bool, bool]] = {}
    for name, obj in globals().items():
        if not name.startswith("test_") or not callable(obj):
            continue
        carries = False
        condition = False
        for mark in getattr(obj, "pytestmark", []):
            if mark.name != "skipif":
                continue
            carries = True
            condition = any(bool(argument) for argument in mark.args)
        found[name] = (carries, condition)
    return found


def _dependency_is_declared() -> bool:
    """Whether ``pyproject.toml``'s ``dev`` group declares the dependency.

    **The declaration is what ``uv sync`` resolves.** The lock records
    what a resolution found; the declaration is what the tree *asks* for.
    A dependency in the lock but not in the declaration is carried by
    nothing, and the next re-lock drops it.
    """
    pyproject = REPO_ROOT / "pyproject.toml"
    if not pyproject.is_file():
        return False
    return "git-filter-repo" in pyproject.read_text(encoding="utf-8")


def _lock_declares_git_filter_repo() -> bool:
    """Whether ``uv.lock`` carries ``git-filter-repo``.

    **The lock is what a runner installs.** ``pyproject.toml`` says what
    the tree wants; ``uv.lock`` says what every runner gets, and
    ``uv sync --frozen`` — the command the CI uses — installs the lock and
    fails if the two disagree. A dependency that is declared but not
    locked is a claim nothing installs.
    """
    lock = REPO_ROOT / "uv.lock"
    if not lock.is_file():
        return False
    return 'name = "git-filter-repo"' in lock.read_text(encoding="utf-8")


def _ci_installs_the_dev_group() -> bool:
    """Whether the python workflow installs the dev group.

    **Read off the workflow, not assumed.** ``uv sync`` installs the dev
    group by default, and the workflow's install step is what the runners
    run. A workflow that changed to ``uv sync --no-dev`` would leave
    every runner without the dependency while the declaration and the
    lock both still named it — so the workflow is read, and a sync that
    excludes the dev group is the thing it would catch.

    **The check is deliberately narrow.** It looks for the install step
    and asks whether it excludes the dev group. It does not try to
    re-implement what ``uv sync`` does.
    """
    workflow = REPO_ROOT / ".github" / "workflows" / "python.yml"
    if not workflow.is_file():
        return False
    syncs = [
        line
        for line in workflow.read_text(encoding="utf-8").splitlines()
        if "uv sync" in line and not line.strip().startswith("#")
    ]
    if not syncs:
        return False
    return not any("--no-dev" in line for line in syncs)


# the batch read
# --------------------------------------------------------------------------- #


def _tool_module() -> Any:
    """The tool, loaded as a module, so an arm can drive its reader.

    **The arm drives the tool's own code and not a copy of it.** A reader
    that answers fewer objects than it was asked about is the failure this
    file's last two arms are about, and a copy of the reader would test the
    copy. So the module is loaded from the tool's own path, and the arm
    calls the tool's own function.

    **The module is registered before it is executed.** A dataclass looks
    its own module up by name when it is defined, and a module that is
    not in :data:`sys.modules` yet has no entry to be found under — so
    the registration comes first, and the load fails loudly rather than
    half way through.
    """
    sys.path.insert(0, str(TOOL.parent))
    name = "rewrite_history_under_test"
    spec = importlib.util.spec_from_file_location(name, TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_the_batch_read_answers_every_object_it_is_asked_about(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The batch read answers the whole question.

    The tool reads a history's blobs in **batches** rather than one
    process per blob, and the reason it can be fast is that one process
    answers many objects. So the reader has to answer **all** of them: a
    reader that answers fewer objects than it was asked about would make
    the tool fast by reading less, and a rule derived from a blob that was
    not read is a rule the tree never sanctioned.

    **The arms ask for the blobs of a real history** — the fixture's, which
    has commits, merges, a redaction and the versions before it — and the
    answer has to have one entry per object asked about.
    """
    tool = _tool_module()
    source = tmp_path / "fixture"
    _fixture(source, tmp_path_factory, _build_fixture)

    wanted = _history_blobs(source)
    assert wanted, "the fixture holds no blobs, so the arm would prove nothing"

    bodies = tool.batch_blobs(source, wanted)
    assert set(bodies) == set(wanted), (
        f"the batch read answered {len(bodies)} of the {len(wanted)} objects it was asked for"
    )
    for oid in wanted:
        single = _git_bytes(source, "cat-file", "blob", oid)
        assert bodies[oid] == single, (
            f"the batch read answered {oid[:12]} with content that is not the blob's own content"
        )


def test_the_batch_read_refuses_when_it_cannot_answer_every_object(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """A read that missed an object refuses rather than answering less.

    **This is the arm that gives the speed its meaning.** The batch read
    made the derivation ten times faster, and a faster reader that drops
    an object would be a tool that is fast because it reads less. So the
    reader **counts** what it answered against what it was asked, and a
    shortfall is a **refusal** — a refusal the caller can see and the
    tool can report.

    **The mutation that matters is in this arm, not in the reader.** The
    object asked for here is one the repository does not have, so ``git
    cat-file --batch`` answers ``<name> missing`` — two fields, no size,
    no content. A reader that counted fields and moved on would answer
    one object fewer, look successful, and derive its rules from a blob
    it never read.
    """
    tool = _tool_module()
    source = tmp_path / "fixture"
    _fixture(source, tmp_path_factory, _build_fixture)

    wanted = _history_blobs(source)
    assert wanted, "the fixture holds no blobs, so the arm would prove nothing"

    # An object the repository does not have, among the ones it does.
    missing = "0" * 39 + "1"
    try:
        tool.batch_blobs(source, [*wanted, missing])
    except tool.RefusalError as refusal:
        message = str(refusal)
        assert "asked for" in message, message
        assert "smaller than the question" in message, message
    else:
        pytest.fail(
            "the batch read answered fewer objects than it was asked for and "
            "did not refuse; a tool that is fast because it reads less is not "
            "a tool that is fast"
        )


def _history_blobs(repo: Path) -> list[str]:
    """The blob ids a history's raw walk names.

    **The same walk the tool does.** The tool derives its rules from
    ``git log --raw``, and this asks the same question the same way, so
    the objects the arms read are the objects the tool reads.
    """
    raw = _git(repo, "log", "--raw", "--no-abbrev", "--format=", "main")
    null_sha = "0" * 40
    wanted: list[str] = []
    seen: set[str] = set()
    for line in raw.splitlines():
        if not line.startswith(":"):
            continue
        head, _, _path = line.partition("\t")
        fields = head.split()
        if len(fields) < 5:
            continue
        status = fields[4]
        if status.startswith("D"):
            continue
        for sha in (fields[2], fields[3]):
            if sha and sha != null_sha and sha not in seen:
                seen.add(sha)
                wanted.append(sha)
    return wanted


# --------------------------------------------------------------------------- #
# the template, and the isolation the copy buys
# --------------------------------------------------------------------------- #

#: A file no fixture holds. A copy that is handed out twice would carry the
#: first copy's write into the second, and a fixture that handed out the
#: template itself would leave it in the template for every later arm.
_ISOLATION_MARKER = "written-by-the-isolation-witness.txt"


def test_one_tests_writes_are_invisible_to_the_next(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """Two fixtures from one template, and a write into one is not in the other.

    **This is the witness of the copy.** Two copies are taken inside one
    test, so the witness does not depend on the order the rest of the file
    runs in: the first is committed into and edited, and the second — and
    the template — are asked for what was written.

    **Two writes, because there are two ways to copy.** A new file catches a
    fixture that hands out the template itself, or one directory to two
    tests. An *edit of a file the template already holds* catches a copy made
    of hard links, which a new file would not: the link is the same file under
    two names, so the edit is visible through both. The file edited here is
    the document the leak went into, because it is the file a test's own
    rewrite reads and writes.
    """
    first = tmp_path / "first"
    second = tmp_path / "second"
    _fixture(first, tmp_path_factory, _build_fixture)
    _fixture(second, tmp_path_factory, _build_fixture)
    template = _template(tmp_path_factory, FIXTURE_TEMPLATE_NAME, _build_fixture)
    template_doc = (template / DOC).read_bytes()
    second_doc = (second / DOC).read_bytes()

    (first / _ISOLATION_MARKER).write_text("the first test was here", encoding="utf-8")
    (first / DOC).write_text("the first test rewrote this document\n", encoding="utf-8")
    _commit(first, "The first test committed")

    assert first != second
    assert template != first
    assert not (second / _ISOLATION_MARKER).exists(), (
        "the first fixture's write reached the second's"
    )
    assert not (template / _ISOLATION_MARKER).exists(), (
        "a fixture's write reached the template, so every later copy carries it"
    )
    assert (template / DOC).read_bytes() == template_doc, (
        "the first fixture's edit reached the template's document"
    )
    assert (second / DOC).read_bytes() == second_doc, (
        "the first fixture's edit reached the second's document"
    )


def test_the_templates_are_built_once_and_handed_out_as_copies(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """Asking for a fixture twice builds its history once, and a fixture is a copy.

    **This is the witness of the saving, and it does not depend on the order
    the file runs in.** The counters are read around the calls this test
    makes itself: the first call may build (an earlier test may already
    have), the second must not. So the numbers it compares are deltas, and a
    template an earlier test built does not make it pass or fail.

    **Three ways back to the old shape turn it red.** A fixture that builds
    per test moves the build count on the second call. One that builds the
    template per module moves it on the second call too. One that hands out
    the template instead of a copy leaves the copy count where it was, and
    the last assertion says so.

    **A template of its own, because the copy count is per name.** The
    earlier arms have already copied the run's own template, so this test
    builds one under a name no other arm uses and reads the deltas around
    that. The last assertion is what says the run's own template was copied
    rather than handed out.
    """
    name = "history-rewrite-witness-template"
    build = _builder(FIXTURE_TEMPLATE_NAME)
    builds_before = builds()
    templates_before = template_builds()
    copies_before = template_copies(name)

    first = tmp_path / "arms-first"
    second = tmp_path / "arms-second"
    _copy_template(_template(tmp_path_factory, name, build), first)
    builds_after_first = builds()
    _copy_template(_template(tmp_path_factory, name, build), second)
    builds_after_second = builds()

    assert builds_after_second == builds_after_first, (
        "the second fixture's history was built again; the template is not being reused"
    )
    assert builds_after_first - builds_before == 1, (
        f"the first fixture built its history {builds_after_first - builds_before} "
        "times; one template is the most a first use can cost"
    )
    assert template_builds() - templates_before == 1, (
        f"the first fixture built {template_builds() - templates_before} templates; "
        "one is the most a first use can cost"
    )
    assert template_copies(name) - copies_before == 2, (
        "the fixtures were not both handed out as copies of the template"
    )
    assert template_copies(FIXTURE_TEMPLATE_NAME) >= 2, (
        "the run's own template handed out no copies, so the arms did not use it"
    )


def test_the_copy_is_not_a_hard_link(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """A fixture's objects are its own bytes, not the template's.

    **The mutation this arm exists for.** ``shutil.copytree(..., copy_function=os.link)``
    makes every file in the copy a hard link to the template's, and every
    test still passes: the bytes are the same, the ids are the same, and the
    rewrite reads the right history. The difference shows only when a test
    writes — and a commit is a write to an object file the template already
    holds. So the arm commits into a copy and then asks the template for the
    object the commit created.

    **A new file would not catch it.** A commit's object is written
    write-then-rename, so the new object is a new directory entry; the link
    is only visible on the file the template *already* had, which is the one
    the commit's tree object is. So the arm compares the template's object
    list before and after, and the copy's own commit must add an object the
    template does not have.
    """
    source = tmp_path / "fixture"
    _fixture(source, tmp_path_factory, _build_fixture)
    template = _template(tmp_path_factory, FIXTURE_TEMPLATE_NAME, _build_fixture)

    def objects(repo: Path) -> set[str]:
        root = repo / ".git" / "objects"
        return {str(path.relative_to(repo)) for path in root.rglob("*") if path.is_file()}

    template_before = objects(template)
    _write(source, "a-file-the-copy-added.txt", "the copy wrote this\n")
    _commit(source, "The copy committed")
    template_after = objects(template)

    assert template_after == template_before, (
        "the copy's commit reached the template's object library, so the copy is "
        "made of hard links rather than real copies"
    )
    assert objects(source) - template_before, (
        "the copy's commit added no object of its own, so this arm measured nothing"
    )
