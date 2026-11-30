"""The drift check on the shard costs, watched.

**The property.** A re-measurement of the shard costs that moved because the
runner moved must be **said**, not carried into the documents as though the
tree had moved. `.github/shard_drift.py` compares this round's costs against
the previous round's and speaks when a platform's totals moved more than
10% **and** the movement is broad — and this file is its witness: a check
that can be silenced is a check that says nothing.

**Why the shape is the test.** The observation that made the check is on
2026-11-30: the same tree measured one round apart gave Ubuntu +0.5% and
Windows +22.2%, and the Windows jump sat on files the tree never touched
(the median ratio of the 200 common files was 1.094). Three shapes are
therefore distinguishable, and each one is a case the check must get right:

* **the runner's shape** — broad and big: Windows that day. Said.
* **the tree's shape** — one file's cost moving moves the total without
  moving the median. Silent: that is a fact about the tree, and the
  documents already carry it.
* **noise** — broad but small: Ubuntu that day, its median ratio 0.973 on a
  total that moved 0.5%. Silent: every quiet platform shows this scatter.

**The thresholds are watched too, not just used.** 10% and 5% sit between
two measured observations — the tree's largest attributable move never
reached 1.4%, and the runner's smallest measured shift was 22%. A witness
that only asserted the happy path would pass with the limits anywhere; so
the mutations below move each limit *past* one of the two observations and
require the verdict to follow it. A limit fitted to an outcome fails one of
them.

**What this file does not measure.** The totals and breadth in the fixtures
are the real 2026-11-30 rounds' figures, taken from the two tables git
history still holds; the per-file tables underneath them are built to carry
those two facts. The runner's numbers are re-measured, not retyped.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

from child_encoding import (
    CHILD_OUTPUT_ERRORS,
    PYTHON_OUTPUT_ENCODING,
    python_child_environment,
)
from deadline_support import bounded_run

#: The drift checker, loaded from beside the tools it reads.
SCRIPT = Path(".github") / "shard_drift.py"

#: The two real totals of 2026-11-30's two rounds, and the breadth each
#: movement had: the median ratio of the common files costing a second or
#: more. Ubuntu's +0.5% total moved with a median of 0.973; Windows's +22.2%
#: moved with a median of 1.094.
UBUNTU_TOTAL = (2529.3, 2542.0)
UBUNTU_BREADTH = 0.973
WINDOWS_TOTAL = (8288.9, 10127.0)
WINDOWS_BREADTH = 1.094

#: How many common files the real breadth came from.
COMMON_FILES = 200

#: The platforms the fixtures carry.
PLATFORMS = ("ubuntu-latest", "windows-latest")


def _load() -> Any:
    """The drift checker, as a module.

    It lives under ``.github/`` rather than ``tests/``, so it is loaded by
    path — the same way the other tools under that directory are.
    """
    spec = importlib.util.spec_from_file_location("shard_drift", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _broad_pair(
    totals: tuple[float, float], breadth: float
) -> tuple[dict[str, dict[str, float]], dict[str, dict[str, float]]]:
    """A previous/current pair whose movement has the given total and breadth.

    Every common file moves by the breadth, so the median ratio is the
    breadth exactly; one file absorbs the rest of the total, which is the
    tree's own part of the movement and does not touch the median.
    """
    before_total, after_total = totals
    unit = before_total / COMMON_FILES
    previous: dict[str, dict[str, float]] = {}
    current: dict[str, dict[str, float]] = {}
    for platform in PLATFORMS:
        previous[platform] = {
            f"test_file_{index}.py": round(unit, 3) for index in range(COMMON_FILES)
        }
        current[platform] = {
            f"test_file_{index}.py": round(unit * breadth, 3) for index in range(COMMON_FILES)
        }
        names = sorted(current[platform])
        current[platform][names[0]] = round(
            current[platform][names[0]] + (after_total - before_total * breadth),
            3,
        )
    return previous, current


def _concentrated_pair(
    totals: tuple[float, float],
) -> tuple[dict[str, dict[str, float]], dict[str, dict[str, float]]]:
    """A pair whose movement is one file's cost moving: total moves, breadth does not."""
    previous, current = _broad_pair(totals, 1.0)
    for platform in PLATFORMS:
        names = sorted(current[platform])
        current[platform][names[0]] = round(
            previous[platform][names[0]] + (totals[1] - totals[0]),
            3,
        )
    return previous, current


def test_the_runner_shape_is_said_and_the_tree_and_noise_shapes_are_silent() -> None:
    """The three shapes the check has to tell apart, each asserted.

    **What fails if the check is wrong.** A checker that reported every
    movement would say the tree's own moving file out loud — noise the quiet
    platform shows daily. A checker that stayed silent on the runner's shape
    is the failure this whole check exists for: the 2026-11-30 Windows
    numbers would have been carried into the documents as the tree's
    property for as long as nobody asked.
    """
    module = _load()

    runner_previous, runner_current = _broad_pair(WINDOWS_TOTAL, WINDOWS_BREADTH)
    said = module.report(module.compare(runner_previous, runner_current, PLATFORMS))
    assert said, (
        "the runner's shape — a +22% total moved by a median ratio of 1.094 "
        "across 200 files — is not said"
    )
    assert any("windows-latest" in sentence for sentence in said)
    assert any("runner" in sentence for sentence in said)

    tree_previous, tree_current = _concentrated_pair(WINDOWS_TOTAL)
    silent = module.report(module.compare(tree_previous, tree_current, PLATFORMS))
    assert not silent, (
        "one file's cost moving moves the total without moving the median, "
        "and that is the tree's own fact, not the runner's"
    )

    noisy_previous, noisy_current = _broad_pair(UBUNTU_TOTAL, UBUNTU_BREADTH)
    quiet = module.report(module.compare(noisy_previous, noisy_current, PLATFORMS))
    assert not quiet, (
        "a +0.5% total moved by a median of 0.973 is the quiet platform's "
        "daily scatter, and saying it would cry wolf every day"
    )


def test_the_thresholds_sit_between_the_two_measured_observations() -> None:
    """10% and 5% are between the tree's largest move and the runner's smallest.

    **Why this is a test and not a comment.** A limit stated and not watched
    is a limit that can be moved to make a red check green. Each mutation
    below puts a limit *past* one of the two observations and requires the
    verdict to follow it.

    **The first pair is the tree's own largest move, wearing the runner's
    breadth.** A measured 1.4% total — three changed files together — moved
    broadly, because a tree that changes three files moves them together. At
    the shipped limits it is silent, which is the whole point of the total
    limit sitting above the tree's move; with the limit dropped under that
    move it is said, which is what a limit low enough to cry wolf looks like.

    **The second mutation is the runner's measured shift with the breadth
    limit lifted above it.** 22% moved by a median of 1.094 goes quiet —
    exactly the silence the check exists to prevent, and exactly what a
    breadth limit set to hide the fact would do.
    """
    module = _load()
    runner_previous, runner_current = _broad_pair(WINDOWS_TOTAL, WINDOWS_BREADTH)
    # The tree's largest attributable move: +1.4% on the Windows total.
    tree_sized_previous, tree_sized_current = _broad_pair((8288.9, 8397.7), WINDOWS_BREADTH)

    original_total = module.TOTAL_DRIFT_LIMIT
    original_breadth = module.BREADTH_LIMIT
    try:
        assert not module.report(
            module.compare(tree_sized_previous, tree_sized_current, PLATFORMS)
        ), (
            "the tree's own largest move — 1.4% moved broadly — is said, so "
            "the total limit does not sit above the tree's largest move"
        )

        module.TOTAL_DRIFT_LIMIT = 0.001
        assert module.report(module.compare(tree_sized_previous, tree_sized_current, PLATFORMS)), (
            "a total limit under the tree's own move says a tree-sized "
            "movement out loud, so the limit must sit above the tree's "
            "largest move"
        )

        module.TOTAL_DRIFT_LIMIT = original_total
        module.BREADTH_LIMIT = 0.30
        assert not module.report(module.compare(runner_previous, runner_current, PLATFORMS)), (
            "a breadth limit above the runner's measured shift lets the "
            "runner's shape through in silence, so the limit must sit below "
            "the runner's smallest shift"
        )
    finally:
        module.TOTAL_DRIFT_LIMIT = original_total
        module.BREADTH_LIMIT = original_breadth


def test_the_remeasurement_keeps_the_previous_round_on_disk(tmp_path: Path) -> None:
    """The write path, on a mini tree whose arithmetic a reader can check.

    **Why a mini tree.** The re-measurement is one command, and its write
    path is the thing that decides whether the drift check has a previous
    round to read. Running it against the real table would rewrite the real
    one; the mini tree carries the same three paths the tool derives from
    ``__file__``, so the copy moves all of them at once.

    **Why the log is shaped this way.** The second round's files all cost
    1.5x the first's — the runner's shape at small scale — so the drift
    check has something to say, and the witness can read its sentence out
    of the command's own output.
    """
    repo_root = Path(__file__).resolve().parent.parent
    destination = tmp_path / "mini"
    tools = destination / ".github"
    tools.mkdir(parents=True)
    (destination / "tests").mkdir()
    for name in ("remeasure_shards.py", "make_ci_shards.py", "shard_drift.py"):
        (tools / name).write_bytes((repo_root / ".github" / name).read_bytes())
    (destination / "tests" / "deadline_support.py").write_bytes(
        (repo_root / "tests" / "deadline_support.py").read_bytes()
    )
    for index in range(3):
        (destination / "tests" / f"test_file_{index}.py").write_text(
            "def test_one() -> None:\n    assert True\n", encoding="utf-8"
        )

    # The first table: three files, 10 / 20 / 30 seconds.
    first = {"test_file_0.py": 10.0, "test_file_1.py": 20.0, "test_file_2.py": 30.0}
    # The second round: every file at 1.5x, which is the runner's shape.
    second = {name: round(cost * 1.5, 2) for name, cost in first.items()}
    (tools / "ci-shards.json").write_text(
        json.dumps(
            {
                "measured_at": "1111111111111111111111111111111111111111",
                "shards": {
                    "ubuntu-latest": [["tests/test_file_0.py"]],
                    "windows-latest": [["tests/test_file_1.py"]],
                },
                "costs": {
                    "ubuntu-latest": dict(first),
                    "windows-latest": dict(first),
                },
            }
        ),
        encoding="utf-8",
    )
    for platform in PLATFORMS:
        body = "".join(
            f"{cost * 1.5:.2f}s call     tests/test_file_{index}.py::test_one\n"
            for index, cost in enumerate((10.0, 20.0, 30.0))
        )
        body += f"===== 3 passed in {sum(second.values()):.2f}s (0:00:01) ====="
        (tmp_path / f"shard ({platform}).log").write_text(body, encoding="utf-8")

    command = [
        sys.executable,
        str(tools / "remeasure_shards.py"),
        "--from",
        str(tmp_path),
        "--measured-at",
        "2222222222222222222222222222222222222222",
    ]
    proc = bounded_run(
        command,
        capture_output=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        env=python_child_environment(),
        check=False,
    )
    assert proc.returncode == 0, proc.stderr

    document = json.loads((tools / "ci-shards.json").read_text(encoding="utf-8"))
    assert document.get("previous") == {
        "measured_at": "1111111111111111111111111111111111111111",
        "costs": {
            "ubuntu-latest": dict(first),
            "windows-latest": dict(first),
        },
    }, (
        "the round the re-measurement replaced is gone, so the drift check "
        "has no previous round to read"
    )
    assert document["costs"]["ubuntu-latest"] == second
    assert any(
        "windows-latest" in line and "runner" in line for line in proc.stdout.splitlines()
    ), "the re-measurement measured a runner-shaped shift and said nothing"
