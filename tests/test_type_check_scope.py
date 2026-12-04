"""The type checker's scope, watched.

**The property.** Every Python file the repository ships is inside the
type checker's scope, and the checker is clean over that scope.

**Why it needs watching.** The scope is a list of paths in
``pyproject.toml``'s ``[tool.mypy] files``. It was
``["src", "conftest.py", "tests"]``, and it left four directories out:
``scripts/``, ``examples/``, ``migrations/`` and ``shell/``. Measured on
2026-11-28, ``mypy --strict .`` over the whole tree found **95 errors** and
the package alone was clean — so the hole was not in the code the tree
holds to the checker, it was in the code the tree *ships* and that nobody
runs.

**Why the hole is the dangerous shape.** A file the checker never sees is
a file whose type errors nobody finds, and the checker staying green is
the *report* of that. The scripts are the ones a person runs by hand — the
outsider's path, the licence watch, the archive extraction, the twelve-row
closeout — and the demonstrations are the ones a gate was accepted on. This
witness is what says the scope is what the tree says it is, rather than
leaving it to a list nobody re-reads.

**The three claims, and what would make each red.**

* ``test_every_python_file_is_inside_the_type_checkers_scope`` — a Python
  file in no path the configuration names. It fails with the file's own
  path, so the gap is named rather than summarised. **A file outside the
  scope is a file the type checker never sees**, and every other check
  would stay green while it went.
* ``test_the_scope_covers_every_directory_that_ships_python`` — a
  top-level directory holding Python that the scope does not name. This
  is the coarser reading of the same property, and it fails for a
  *directory* so that the gap is obvious before the file is.
* ``test_the_type_checker_is_clean_over_its_scope`` — the checker itself,
  run the way the CI job runs it. It is the slowest witness in the file
  and it is marked so, because it takes seconds and the other three take
  milliseconds. **It runs on Windows only**: on POSIX the reading it
  would add is the ``lint`` job's (a required check, Ubuntu, the same
  command over the same scope), and on Windows it is the only check in CI
  that runs the checker at all — see the test's own docstring for the
  measurement that says the two readings are not the same reading.

**Why the scope is read from the configuration and not hard-coded here.**
A witness that carries its own copy of the paths it watches cannot notice
the paths being changed — it would keep checking the old list and stay
green. The list is read out of ``pyproject.toml``, so the check is against
what the checker will actually do.

**What the dot-directories are.** ``.github`` is named in the scope
because mypy skips dot-directories when it walks a tree: ``mypy --strict
.`` does not reach it, and ``files`` is the only way in. The two scripts
there build the CI partition, so a mistake in them is a mistake in which
tests CI runs at all. ``.git``, ``.venv`` and the build outputs are
excluded for the ordinary reason: they are not the repository's source.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

#: The directories that are not the repository's source, and are not the
#: repository's source because they are not *in* the repository: a virtual
#: environment, a checkout's metadata, and the caches the tools write.
_NOT_SOURCE = frozenset(
    {
        ".claude",
        ".git",
        ".venv",
        ".mypy_cache",
        ".ruff_cache",
        ".pytest_cache",
        "node_modules",
        "__pycache__",
        "dist",
        "build",
        ".eggs",
    }
)


def _python_files(root: Path) -> list[Path]:
    """Every Python file the repository ships.

    Walks the tree rather than reading the checker's own file list, because
    the claim is about the *repository* and the checker's list is one of the
    things under test.
    """
    # **The files the repository ships, and not the files on the disk.**
    # A walk finds what is there: another window's worktree, this project's
    # own scratch directory, a half-written file from a killed run. None of
    # them is shipped, and mypy's scope names paths, not whatever happens
    # to be under them -- so the list to judge is the tracked one.
    listed = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--", "*.py"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120.0,
        check=True,
    ).stdout
    found: list[Path] = []
    for name in listed.splitlines():
        if not name:
            continue
        path = root / name
        parts = set(path.relative_to(root).parts)
        if parts & _NOT_SOURCE:
            continue
        found.append(path)
    return sorted(found)


def _scope(root: Path) -> list[str]:
    """The paths the type checker is told to look at."""
    document = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    files = document["tool"]["mypy"].get("files")
    assert isinstance(files, list), (
        "[tool.mypy] files must be a list of paths; the type checker's scope is "
        f"read from it and found {files!r}"
    )
    return [str(entry) for entry in files]


def _covered(root: Path, scope: list[str]) -> set[Path]:
    """The files the scope names, resolved the way the checker resolves them.

    A path in the scope is a *file* or a *directory*. A directory covers
    every Python file under it; a file covers itself.
    """
    covered: set[Path] = set()
    for entry in scope:
        candidate = root / entry
        if candidate.is_file():
            if candidate.suffix == ".py":
                covered.add(candidate.resolve())
            continue
        if not candidate.is_dir():
            # A path that names nothing is a scope entry that cannot cover
            # anything. It is reported by the coverage test rather than
            # silently ignored here, so it cannot hide a real gap.
            continue
        for path in candidate.rglob("*.py"):
            parts = set(path.relative_to(root).parts)
            if parts & _NOT_SOURCE:
                continue
            covered.add(path.resolve())
    return covered


def _top_level_python_directories(root: Path) -> set[str]:
    """The top-level directories that hold Python the repository ships."""
    directories: set[str] = set()
    for path in _python_files(root):
        relative = path.relative_to(root)
        if len(relative.parts) > 1:
            directories.add(relative.parts[0])
    return directories


def test_every_python_file_is_inside_the_type_checkers_scope(repo_root: Path) -> None:
    """No Python file is outside the paths the type checker is told to look at.

    **What would make this red.** A script, a demonstration, a migration or
    a fixture added outside the scope. The failure names the file's own
    path, because "one file is uncovered" is not an actionable message and
    "scripts/new_tool.py" is.
    """
    scope = _scope(repo_root)
    covered = _covered(repo_root, scope)
    uncovered = [
        path.relative_to(repo_root).as_posix()
        for path in _python_files(repo_root)
        if path.resolve() not in covered
    ]
    assert not uncovered, (
        "these Python files are in no path the type checker's scope names, so "
        "the type checker never sees them and every other check stays green "
        "while they rot:\n"
        + "\n".join(f"  {name}" for name in uncovered)
        + f"\nthe scope is: {scope}"
    )


def test_the_scope_covers_every_directory_that_ships_python(repo_root: Path) -> None:
    """Every top-level directory holding Python is named in the scope.

    **The coarser reading of the same property, and it exists because the
    finer one is easy to satisfy by accident.** A single file left out
    names one file; a directory left out names a *class* of file, and the
    next one added to it is out too. The failure names the directory.

    The directories that are not the repository's source are excluded, and
    the exclusion list is stated in the module: a virtual environment, a
    checkout's metadata, and the caches the tools write.
    """
    scope = _scope(repo_root)
    named = {entry.rstrip("/").replace("\\", "/") for entry in scope}
    uncovered = sorted(
        directory
        for directory in _top_level_python_directories(repo_root)
        if directory not in named
    )
    assert not uncovered, (
        "these directories ship Python and the type checker's scope does not "
        "name them, so every Python file in them is invisible to the "
        "checker:\n" + "\n".join(f"  {name}" for name in uncovered) + f"\nthe scope is: {scope}"
    )


def test_the_scope_names_only_paths_that_exist(repo_root: Path) -> None:
    """Every path in the scope names something that is there.

    **What would make this red.** A directory renamed, or a scope entry
    left behind after a move. The scope would still name it, the checker
    would still pass, and the directory it was written to protect would
    have stopped being checked — silently, because a scope entry that
    names nothing is not an error to the checker.
    """
    missing = [entry for entry in _scope(repo_root) if not (repo_root / entry).exists()]
    assert not missing, (
        "these paths are in the type checker's scope but name nothing in the "
        "tree, so they protect nothing:\n" + "\n".join(f"  {name}" for name in missing)
    )


@pytest.mark.e2e
@pytest.mark.skipif(os.name != "nt", reason="the Windows reading only, meaningless on POSIX")
def test_the_type_checker_is_clean_over_its_scope(repo_root: Path) -> None:
    """The checker itself, run over the scope it is configured with.

    **The way the CI job runs it**: ``mypy --strict`` with no path argument,
    so the ``files`` list in ``pyproject.toml`` is what decides. A checker
    run over some other set of paths would pass whether or not the
    configured scope was clean, and then it would be a witness of nothing.

    **Why it is marked e2e.** It takes seconds and the other three
    witnesses take milliseconds, and a witness that makes every run of the
    file slow is a witness people stop running.

    **Why it is skipped on POSIX, and what that hand-over keeps watching.**
    On Windows this is the *only* check in CI that runs the type checker:
    the ``lint`` job (one job, no matrix, ``ubuntu-latest``) runs the same
    command on Linux, and the two readings are not the same reading.

    The tree records why, in ``src/labcairn/editing/evidence.py``: on
    Linux the whole ``winreg`` module is empty — typeshed's ``winreg.pyi``
    is gated behind ``if sys.platform == "win32"`` — so the *use sites* of
    ``winreg`` are not type-checked there at all, while on Windows the
    real signatures apply. Measured on this machine, 2026-12-04, with
    ``--platform linux`` and a fresh cache (the simulation flips the stub
    gate: a bare use of ``winreg.OpenKey`` reads clean on Windows and
    ``attr-defined`` under the simulation):

    * a use-site mutation — ``OpenKey``'s second argument typed ``int``
      where the signature wants ``str | None`` — turns this test red on
      Windows (``arg-type``) and stays invisible to the Linux reading,
      because on Linux the call is not checked;
    * deleting the ``unused-ignore`` arm of the import-line ignore turns
      this test red on Windows in about 2.4 s; under the Linux
      simulation the same deletion is *also* visible (``unused-ignore`` —
      the arm is a self-suppression arm, not a platform-filtered one;
      ``import-unreachable`` is not a code this mypy reports), so that
      particular mutation is not what separates the platforms. What
      separates them is the use-site checking above.

    **A reading that differs between the platforms is a reading the
    Linux-only job cannot witness**, and this test is the witness of the
    Windows one.

    So the hand-over is not "the check moved to ``lint``" — it is: on POSIX,
    ``lint`` (a required check) already runs this exact command over this
    exact scope, and the reading it produces is the reading this test
    would have produced; on Windows, nothing else runs the checker, so this
    test stays. The three millisecond witnesses above are untouched either
    way: they watch the *scope* (which files the checker is told about),
    which is a property of ``pyproject.toml`` and not of the platform, and
    this test watches the *reading* over that scope.

    **What this costs, and what it saves.** The file cost 36.6 s of the
    Ubuntu shard that holds it and 63.8 s of the Windows one, measured at
    ``19057bb5``; this test was 57.80 s of the 58.06 s a local run of the
    file spent on Windows, 2026-12-04. Skipping it on POSIX removes the
    36.6 s from the Ubuntu shard and leaves the Windows shard's 63.8 s —
    the wall clock of the required checks moves by less, because the
    Windows shard is the slowest one either way.
    """
    result = subprocess.run(
        [sys.executable, "-m", "mypy", "--strict"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120.0,
        check=False,
    )
    assert result.returncode == 0, (
        "the type checker is not clean over the scope it is configured with:\n"
        f"{result.stdout}\n{result.stderr}"
    )
