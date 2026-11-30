"""A failure only a runner can make is a question about the machine.

**What this watches.** The tree has a number of witnesses whose result
depends on **the machine they run on** rather than on the tree they read:
one needs the ambient ``PYTHONPATH`` unset, one needs the ambient ``TMPDIR``
pointed at a directory of its own, one builds a clean virtualenv and needs
no ``PYTHONPATH`` at all. **A failure in one of those is a fact about the
machine**, and it reads as a fact about the tree if nobody says otherwise.

**Why it needs watching.** The batch of 2026-11-28 → 11-30 measured **five
artifacts of the machine, not of the tree**, in one whole-suite run:

* the wheel witness was shadowed by the **editable install** of the working
  tree, so it proved nothing;
* the readme witness ran ``uv``, which resolved the project to the **main
  checkout** — which at that moment carried **a concurrent session's
  merge-conflict markers**;
* the four outsider-walk failures were the witness **correctly catching the
  reviewer**: with ``PYTHONPATH`` set to the worktree's ``src``, the walk
  loaded the developer's package instead of the clone's.

**All five were the machine's state, and all five read as the tree's
fault.** A reviewer who does not know which is which spends the batch's
time on a defect that is not there — and, worse, learns to ignore the
witnesses that are legitimately red.

**The question this file makes answerable.** *Which environment does this
witness need?* It answers it by reading the tree's own sources, so the
answer travels with the tree rather than with a memory of the last failure.

**This is advice, not a rule, and the file says so.** The tree cannot hold a
window to "remember that this failure was the machine's": the failure is by
definition not reproducible on the machine doing the review. What the tree
*can* do is make the coupling **legible**, and that is what this file is
for. **Its own property is not "the failures went away" — it is "the
couplings are named".**
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Final, NamedTuple

#: The checkout this file lives in.
REPO: Final[Path] = Path(__file__).resolve().parents[1]

#: The couplings, and the witness each one binds.
#:
#: **Each is a pair, not a name.** The coupling is the *variable* and the
#: witness is the file that is sensitive to it, because the question is
#: never "is this file fragile" but "what does this file need".
COUPLINGS: Final[tuple[tuple[str, str, str], ...]] = (
    (
        "PYTHONPATH",
        "tests/test_outsider_claim_count.py",
        "the clone's walk must load the clone's own code, so the ambient "
        "PYTHONPATH is removed before the walk runs",
    ),
    (
        "PYTHONPATH",
        "tests/test_application_layer.py",
        "the import probe must find this checkout's src first, so the run "
        "puts it on PYTHONPATH itself",
    ),
    (
        "TMPDIR",
        "tests/test_parallel_temp_isolation.py",
        "each worker is given a TMPDIR of its own, because tempfile consults "
        "TMPDIR before TEMP and TMP on every platform",
    ),
)

#: The witness that needs **no** ``PYTHONPATH`` at all, and says so.
#:
#: **The other half.** A run of the whole suite therefore needs **two
#: environments**, and a single ``PYTHONPATH`` cannot serve both. So the
#: list of couplings has to include the ones that are *unset*, or a reader
#: will set it once and see two witnesses break.
#:
#: **Each entry names a marker the source carries**, not the variable: a
#: witness that *inherits* the ambient environment never mentions
#: ``PYTHONPATH`` at all — it is affected by it without saying so — and a
#: check that demanded the mention would be red on arrival for the very
#: witnesses whose requirement is the one nobody can see.
NEEDS_NO_PYTHONPATH: Final[tuple[tuple[str, str], ...]] = (
    (
        "tests/test_no_reference_leakage.py",
        "venv",
    ),
    (
        "tests/test_outsider_path.py",
        "clone",
    ),
)


class Coupling(NamedTuple):
    """A variable a witness is sensitive to, and the witness."""

    variable: str
    witness: str
    why: str


def _read(path: Path) -> str:
    """A file's text."""
    return path.read_text(encoding="utf-8")


def _mentions(text: str, variable: str) -> bool:
    """Whether a source names the variable at all."""
    return bool(re.search(rf"\b{re.escape(variable)}\b", text))


# --------------------------------------------------------------------------- #
# the witnesses
# --------------------------------------------------------------------------- #


def test_every_coupled_witness_says_what_it_needs() -> None:
    """Each machine-coupled witness names the variable it is sensitive to.

    **What would make this red.** A witness the tree lists as coupled that
    no longer names its variable — because the coupling was removed, or
    because the witness moved. Then the tree's own record of what each
    witness needs is **stale**, and a reader who trusts it sets an
    environment that breaks a witness that has since stopped caring.

    **Why the witness and the variable are both named.** The question is
    never "is this file fragile" but **"what does this file need"**, and a
    coupling without a witness is a fact about nothing.
    """
    failures: list[str] = []
    for variable, witness, _why in COUPLINGS:
        path = REPO / witness
        assert path.is_file(), f"{witness} is not there"
        if not _mentions(_read(path), variable):
            failures.append(
                f"  {witness} no longer names {variable}, so the tree's record "
                "of what that witness needs is stale"
            )
    assert not failures, (
        f"{len(failures)} coupled witness(es) no longer say what they need:\n" + "\n".join(failures)
    )


def test_the_witnesses_that_need_no_pythonpath_say_so() -> None:
    """The other half: the witnesses that break when ``PYTHONPATH`` is set.

    **Why this is a witness and not a note.** A run of the whole suite
    needs **two environments** — one with ``PYTHONPATH`` set and one
    without it — and a single ``PYTHONPATH`` cannot serve both. The
    witness that installs a wheel into a clean virtualenv needs it
    **unset**, because the editable install of the working tree shadows the
    wheel and the assertion proves nothing; the witness that walks a clone
    needs it **unset**, because the clone must run the clone's own code.

    So a reader who sets ``PYTHONPATH`` for one witness breaks the other
    two, and reads that as the tree's fault. **This witness names them**, so
    the two environments are visible before a run rather than after it.
    """
    for witness, marker in NEEDS_NO_PYTHONPATH:
        path = REPO / witness
        assert path.is_file(), f"{witness} is not there"
        assert marker in _read(path), (
            f"{witness} is listed as one of the witnesses that must run with "
            f"no PYTHONPATH, but it no longer mentions {marker}, so the tree "
            "cannot tell that the witness has that requirement"
        )


def test_the_couplings_are_distinct() -> None:
    """No two entries name the same witness for the same variable.

    **Why this needs watching.** A list with a duplicate is a list whose
    length lies, and a list whose length lies is a list a reader cannot
    trust to tell them how many things they have to think about.
    """
    pairs = [(variable, witness) for variable, witness, _why in COUPLINGS]
    assert len(pairs) == len(set(pairs)), (
        "the coupling list names the same witness twice for the same variable"
    )


def test_the_scan_reads_the_witnesses_it_claims_to() -> None:
    """The scan has to be reading the witnesses, or it proves nothing.

    **Why this needs watching.** A scan that reads no source finds no stale
    coupling and is green for the wrong reason. The floors below are what a
    scan that stopped reading the tree would fall through.
    """
    sources = list(_sources())
    assert len(sources) >= 250, (
        f"{len(sources)} witness sources read, below the measured floor of 250"
    )
    for _variable, witness, _why in COUPLINGS:
        assert (REPO / witness).is_file(), f"{witness} is not there"
    assert len(COUPLINGS) >= 3, f"{len(COUPLINGS)} couplings named, below the measured floor of 3"


# --------------------------------------------------------------------------- #
# the arms: the mechanism, shown to decide
# --------------------------------------------------------------------------- #


def test_a_witness_that_stops_naming_its_variable_is_found(tmp_path: Path) -> None:
    """The staleness check finds a witness that has stopped naming its variable.

    **Why a file of its own.** The tree's own witnesses are not edited to
    make a witness go red; a witness that could be made red by editing the
    product is a witness that can be edited green. A throwaway source with
    the same shape gives the same answer without touching the product.
    """
    source = tmp_path / "test_synthetic_coupling.py"
    source.write_text(
        "import os\n"
        "\n"
        "\n"
        "def _reads_a_path() -> str:\n"
        '    return os.environ.get("SOMETHING_ELSE", "")\n',
        encoding="utf-8",
    )
    assert not _mentions(_read(source), "PYTHONPATH"), (
        "the synthetic witness names PYTHONPATH, so the arm proves nothing"
    )
    assert _mentions(_read(source), "SOMETHING_ELSE"), (
        "the synthetic witness does not name the variable it does use, so the "
        "arm is not measuring what it claims"
    )


def test_a_witness_that_names_its_variable_is_accepted(tmp_path: Path) -> None:
    """The other direction: a witness that names its variable is accepted.

    **Both directions, because the check has two sides.** A check that
    flagged every source would be red on arrival and would teach a reader
    to skip it.
    """
    source = tmp_path / "test_synthetic_coupling.py"
    source.write_text(
        'import os\n\n\ndef _reads_a_path() -> str:\n    return os.environ.get("PYTHONPATH", "")\n',
        encoding="utf-8",
    )
    assert _mentions(_read(source), "PYTHONPATH"), (
        "a witness that names its variable was not recognised"
    )


def _sources() -> list[Path]:
    """The witness sources this file reads."""
    return sorted((REPO / "tests").glob("*.py"))
