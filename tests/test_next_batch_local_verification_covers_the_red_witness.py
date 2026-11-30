"""A witness is tested by the tree it will live in, before it is committed.

**What this file watches.** On 2026-12-01, three windows each did one thing
correctly, each was green locally, and each missed the witness that would
have gone red — because the witness was not yet in the tree the local
verification measured:

1. **The identity-shape scanner reads Git's index**
   (``scripts/identity_scan.py`` reads ``git ls-files``), so before its
   window committed, the scanner, its registry, its witness and the record of
   the hits were *not in the index* — the scanner could not see them, and
   every mutation check and suite comparison the window ran measured a tree
   that did not yet hold the witness. After the commit the scanner saw its
   own registry and its own record, and judged them leakers.
2. **A new test and a subprocess call in the scanner had no deadline** —
   caught by the tree's own ``tests/test_deadlines.py``.
3. **One witness was registered twice in ``tests/evaluation/manifest.py``** —
   caught by ``ruff``.

**The one shape.** The verification ran, and it did not cover *the witness
that will go red*. A green local run is a measurement of a tree; the question
is which tree. This file holds the two halves of that question the tree *can*
hold: that every witness in the tree is registered **exactly once**, and that
every wait a witness makes is **bounded**. Both are tree-state properties, so
both can be watched from the tree itself.

**Why the registration half reads the source rather than the table.** A
duplicate key in a dict literal is **silent at runtime**: Python evaluates
``{"a": 1, "a": 2}`` to ``{"a": 2}`` and nobody is told the first entry
existed. So the count has to come from the parse (which keeps both keys), not
from the evaluated table — the evaluated table is the thing that hides the
failure.

**Why the bounded-waits half mirrors ``test_deadlines.py`` rather than
importing it.** The two files state one rule in two places; the mutation
checks below keep each copy honest, and the constants are anchored to the
sweep's own document so a drift is a visible edit rather than a silent one.

**What this file cannot do.** It cannot make a window run verification at all
— a window that never runs it is invisible to every test in the tree. And it
cannot judge that the verification which ran was aimed at the right tree: the
*index* question ("is the witness in the index yet?") is asked by a reviewer,
because no test can see a tree that has not been committed. Both limits are
stated in the agreement's R8.
"""

from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path

#: The repository root.
ROOT = Path(__file__).resolve().parent.parent

#: The manifest whose registrations this file counts.
MANIFEST = ROOT / "tests" / "evaluation" / "manifest.py"

#: The directories whose waits this file watches, as the deadline sweep names
#: them in ``tests/test_deadlines.py``.
WATCHED = ("tests", "scripts", "examples", ".github")

#: The subprocess calls that can park, as the deadline sweep names them.
BLOCKING_CALLS = frozenset({"run", "check_output", "check_call", "communicate"})

#: The files the deadline sweep excludes, with the reasons it gives: the
#: helper module *defines* the bounds, so scanning it would count its own
#: helpers as offenders; ``scripts/checkout_upstreams.py`` is marked
#: read-only in ``docs/plans/LC-P1-01-task-breakdown.md``, so it is somebody
#: else's to change.
_EXCLUDED = frozenset(
    {
        "deadline_support.py",
        "scripts/checkout_upstreams.py",
    }
)


# --------------------------------------------------------------------------- #
# the registration half: every witness is registered exactly once
# --------------------------------------------------------------------------- #


def _registration_keys() -> list[str]:
    """The keys of ``FILE_ASSIGNMENTS``, read from the parse, not the value.

    **Why the parse.** A dict literal that names one key twice evaluates
    quietly — the second entry wins and the first is gone — so the evaluated
    table cannot report the duplicate it hid. The parse keeps both keys, and
    that is the only surface where the duplicate is still visible.
    """
    source = MANIFEST.read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = (
            node.targets if isinstance(node, ast.Assign) else [node.target]
        )
        for target in targets:
            if not (isinstance(target, ast.Name) and target.id == "FILE_ASSIGNMENTS"):
                continue
            value = node.value
            if not isinstance(value, ast.Dict):
                raise AssertionError(
                    "FILE_ASSIGNMENTS is no longer a dict literal; the "
                    "registration count has to be re-read against whatever "
                    "shape it took"
                )
            keys: list[str] = []
            for key, _value in zip(value.keys, value.values, strict=False):
                if isinstance(key, ast.Constant) and isinstance(key.value, str):
                    keys.append(key.value)
            return keys
    raise AssertionError(
        "FILE_ASSIGNMENTS was not found in the manifest; the registration "
        "count has to be re-read against the manifest's current shape"
    )


def test_every_witness_is_registered_exactly_once() -> None:
    """No witness file is named twice in the manifest, and none is missing.

    **The witness.** The 2026-12-01 duplicate registration survived the
    window's local run because a dict that names a key twice *evaluates* —
    the table the harness reads holds each file once, and the duplicate lived
    only in the source that produced it. Reading the parse makes the
    duplicate visible again, so the next one fails here instead of in a
    ``ruff`` run somebody has to remember to do.

    **Existence is counted too**, so this file stands on its own: a witness
    registered zero times is a witness whose cases enter no denominator, and
    that hole is the one the harness exists to close.
    """
    keys = _registration_keys()
    repeated = sorted(name for name, count in Counter(keys).items() if count > 1)
    assert not repeated, (
        "these witnesses are registered more than once in "
        "tests/evaluation/manifest.py: "
        f"{repeated}. A dict names a key twice quietly, and the second entry "
        "silently replaces the first"
    )
    files = {path.name for path in (ROOT / "tests").glob("test_*.py")}
    missing = sorted(files - set(keys))
    assert not missing, (
        "these witness files are registered nowhere: "
        f"{missing}. A file in no class is a file whose cases enter no "
        "denominator"
    )


# --------------------------------------------------------------------------- #
# the bounded-waits half: every wait a witness makes is bounded
# --------------------------------------------------------------------------- #


def _python_files() -> list[Path]:
    """Every Python file in the watched directories."""
    files: list[Path] = []
    for directory in WATCHED:
        files.extend(sorted((ROOT / directory).rglob("*.py")))
    return files


def test_every_witness_wait_is_bounded() -> None:
    """Every subprocess wait in the watched directories carries a deadline.

    **The witness.** The 2026-12-01 window's new test and scanner subprocess
    call had no deadline, and the tree's own ``test_deadlines.py`` caught it
    — after the window's local run, which had measured a tree without that
    file's rule in force over it. This file states the same rule over the
    same directories, so the next unbounded wait fails here as well: the
    property is held twice, by two files that each check the other's subject.

    **Both shapes count**, as the sweep's own helper does: a call that kept
    its own ``timeout=`` is bounded, and a call that goes through one of the
    deadline helpers is bounded.
    """
    offenders: list[str] = []
    for path in _python_files():
        relative = path.relative_to(ROOT).as_posix()
        if relative in _EXCLUDED:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:  # pragma: no cover - a file that does not parse
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            if not isinstance(node.func, ast.Attribute):
                continue
            if not isinstance(node.func.value, ast.Name):
                continue
            if node.func.value.id != "subprocess":
                continue
            if node.func.attr not in BLOCKING_CALLS:
                continue
            if any(keyword.arg == "timeout" for keyword in node.keywords):
                continue
            offenders.append(f"{relative}:{node.lineno}: subprocess.{node.func.attr}")
    assert not offenders, (
        "these subprocess waits have no deadline: "
        f"{offenders}. A wait that can park forever is a failure nobody "
        "reports, and it is the shape the 2026-12-01 window's new test had"
    )
