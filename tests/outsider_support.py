"""The outsider's walk, run once and handed to every witness that reads it.

**Why this module exists.** Two files watch one run of
``scripts/outsider_path.py --mode witness``: ``tests/test_outsider_path.py``
holds the walk's every claim against the report, and
``tests/test_outsider_claim_count.py`` holds the records' printed count
against it. Before this module existed each file ran the script itself, so
the same walk — a clone, an install, a collection and the walk body — was
paid for twice. Measured on the CI shards at ``e5c7ab08``: 71.2 s + 116.3 s
on Ubuntu and 194.5 s + 179.2 s on Windows.

**One process, one run.** The run is memoised at module level and the
fixture is session-scoped, so a pytest process that collects both files
starts the script once and both witnesses read the same report. The two
files are also kept in the same shard (``.github/ci-shards.json``'s
``together`` list), so the process that collects one collects the other.

**The work root is outside the repository**, in the temporary directory
pytest hands the fixture: a run inside the checkout would make the run
depend on the tree it runs in, and would leave the checkout dirty — which
is the opposite of what the script claims to demonstrate.

**The run is skipped, loudly, on a machine that cannot run the README's
web commands** — that is, one with no pnpm, no corepack and no npm. The
README asks for Node ≥ 24.16 with pnpm ≥ 9.15.9, so such a machine has not
met the requirements the README states, and the script refuses to pretend
otherwise. This mirrors what ``tests/test_readme_accuracy.py`` does with
the same commands, and a CI runner has Node, so the skip does not happen
there.

**The environment is part of the measurement, and it is the strict one.**
The script builds its children's environment from ``os.environ``, so an
inherited ``PYTHONPATH`` reaches the clone's own interpreter and the
clone's walk then loads the *developer's* tree. That is not a hypothesis:
the count witness's mutation run measured it, and the walk's own claim
caught it — *"the walk runs the clone's own code, not the developer's"*.
So ``PYTHONPATH`` is removed here, for both files. The encoding is pinned
on both halves: ``PYTHONIOENCODING`` sets the streams' encoding and
``PYTHONUTF8`` puts the interpreter itself in UTF-8 mode, which also
covers the files it opens. Either alone leaves a gap.

**Every wait has a deadline**, through the tree's own ``deadline_support``,
and the child's bytes are decoded as the encoding they were written in.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final, NamedTuple

import pytest
from child_encoding import CHILD_OUTPUT_ERRORS, PYTHON_OUTPUT_ENCODING
from deadline_support import COMMAND_TIMEOUT_SECONDS, bounded_run

#: The script, as a person runs it.
SCRIPT: Path = Path(__file__).resolve().parent.parent / "scripts" / "outsider_path.py"

#: The file the script writes its machine-readable report into, under the
#: work root it is given.
REPORT_NAME: Final[str] = "outsider-path-report.json"

#: How long the walk is given. The witness mode's run measured 119.1 s on a
#: development machine and 101.5 s on the 2026-11-30 run; the bound is four
#: times the tree's command deadline, which is a deadline and not a
#: prediction.
WALK_TIMEOUT_SECONDS: Final[float] = COMMAND_TIMEOUT_SECONDS * 4.0

#: The memo key the shared fixture uses. A test that drives the memo with its
#: own key does not disturb the real run.
SHARED_RUN: Final[str] = "outsider-path-witness"


class OutsiderRun(NamedTuple):
    """One run of the script, and the report it wrote."""

    completed: subprocess.CompletedProcess[str]
    report: dict[str, Any]
    work_root: Path


#: The runs this process has made, by key, and how many times each key's
#: factory was started. The second is what the witnesses read to show that
#: the script was started once for the process rather than once per file.
_RUNS: dict[str, OutsiderRun] = {}
_STARTS: dict[str, int] = {}


def run_once(key: str, start: Callable[[], OutsiderRun]) -> OutsiderRun:
    """The run named by *key*, started at most once per process.

    **The memo is module level and the key is explicit.** A fixture imported
    into two test modules is two fixture definitions as far as pytest is
    concerned, so a module- or session-scoped fixture alone still runs twice
    — measured on this tree's pytest on 2026-12-03. The memo is what makes
    the second import read the first run's report instead of paying for the
    walk again.

    **A failed start is not memoised.** ``pytest.skip`` raises, and the next
    caller re-asks and skips for the same reason; nothing is left in the
    table that would be read as a run that happened.
    """
    if key not in _RUNS:
        _STARTS[key] = _STARTS.get(key, 0) + 1
        _RUNS[key] = start()
    return _RUNS[key]


def starts(key: str) -> int:
    """How many times this process started the run named by *key*."""
    return _STARTS.get(key, 0)


def read_report(path: Path) -> dict[str, Any]:
    """The report a run wrote, read as UTF-8.

    The report is written by ``json.dumps`` with ``ensure_ascii`` left at its
    default and the paths it holds are written with ``default=str``, so it is
    UTF-8 by construction. A report that is not there is an empty mapping,
    and the caller says what it expected.
    """
    if not path.is_file():
        return {}
    loaded: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return loaded


def walk_environment() -> dict[str, str]:
    """The environment the walk is given, with the developer's tree removed.

    **``PYTHONPATH`` is removed, and this is the load-bearing part.** The
    script hands its children ``dict(os.environ)``, so an inherited
    ``PYTHONPATH`` reaches the clone's own interpreter — and the clone's walk
    then loads the developer's ``src`` instead of the clone's. The walk
    notices and refuses, which is the walk working: measured on 2026-11-29,
    a run with ``PYTHONPATH`` set to the worktree's ``src`` failed with
    *"the walk runs the clone's own code, not the developer's"*.

    **The encoding is pinned on both halves.** ``PYTHONIOENCODING`` sets the
    streams' encoding and ``PYTHONUTF8`` puts the interpreter itself in UTF-8
    mode, which also covers the files it opens. Either alone leaves a gap.
    """
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment["PYTHONIOENCODING"] = PYTHON_OUTPUT_ENCODING
    environment["PYTHONUTF8"] = "1"
    environment["COLUMNS"] = "200"
    return environment


def _start_the_walk(work: Path) -> OutsiderRun:
    """Run the script in the witness mode, in *work*, and read its report."""
    if not (shutil.which("pnpm") or shutil.which("corepack") or shutil.which("npm")):
        pytest.skip(
            "no pnpm, corepack or npm is available, so the README's web commands "
            "cannot be run; the README asks for Node >= 24.16 with pnpm >= 9.15.9"
        )
    completed = bounded_run(
        [sys.executable, str(SCRIPT), "--mode", "witness", "--work-root", str(work)],
        capture_output=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        env=walk_environment(),
        timeout=WALK_TIMEOUT_SECONDS,
        check=False,
    )
    return OutsiderRun(
        completed=completed,
        report=read_report(work / REPORT_NAME),
        work_root=work,
    )


@pytest.fixture(scope="session")
def outsider_run(tmp_path_factory: pytest.TempPathFactory) -> OutsiderRun:
    """The script's run, once for the whole pytest process.

    Both ``tests/test_outsider_path.py`` and
    ``tests/test_outsider_claim_count.py`` request this fixture; the memo in
    :func:`run_once` makes the second request read the first run's report
    rather than start the walk again. ``.github/ci-shards.json`` keeps the
    two files in one shard, so the process that collects one collects the
    other.

    The work root is outside the repository, in the temporary directory
    pytest hands this fixture. It is made inside the factory, so a second
    module that imports the fixture does not leave an unused directory
    behind.
    """
    return run_once(
        SHARED_RUN,
        lambda: _start_the_walk(tmp_path_factory.mktemp("outsider-path")),
    )
