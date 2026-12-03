"""The tree's own witnesses, run against the tree that would be published.

**Why this exists.** The publish of 2026-12-01 turned the published ``main``
red in one go: the shell witnesses, the lint, and all six shards. The publish
verified the *exposure* and the *citations* -- and both were true -- and it
verified neither the tree's own witnesses nor a CI run. The tree was not
missing a rule; it was missing a step. The rule was already in the tree:
*a property that is stated and not watched is not held*, and the tree's own
witnesses are the watching. **What was missing was running them against the
thing that was about to be published.**

So this module is that step: it takes the tree that would be published and
asks it whether it agrees with itself.

**What it runs, and why that subset.** The full suite is far too expensive to
run before every publish -- six shards per platform, each about ten minutes on
a runner. So this runs a **declared subset**, and the subset is chosen to
cover the three defects the 2026-12-01 publish shipped. The incident record
is ``docs/acceptance/the-published-history-carried-three-defects-2026-12-01.md``:

============================  ==============================================
the defect                    the witness that catches it
============================  ==============================================
the licence texts' bytes      ``tests/test_release_workflow.py`` -- the
rewritten (CRLF to LF)        licence README's byte counts and digests
                              against the files
the ``ABSENCES`` table's      ``tests/test_record_citations.py`` -- an absence
``E501`` lint                 declared twice, an absence that is reachable
                              (and the lint itself, which is a separate step)
the five witnesses the        ``tests/test_history_rewrite.py`` -- the arms
cherry-pick reverted          that are not skipped, and the two
                              byte-exactness arms
============================  ==============================================

**The subset is a subset and says so.** Every witness the tree holds is in
the table, and the table names the one reason each entry is here. A reader
who wants the whole suite runs the whole suite; what this module promises is
narrower and checkable: **the three defects that shipped are caught**, and
**the tree's own witnesses are asked at all**, which is the step that was
missing.

**The environment is the one the tree declares.** R7 of
``docs/plans/next-batch-working-agreement-2026-11-30.md``: *a number about
the tree is measured in an environment the tree declares*. So the environment
is built with ``uv sync --frozen`` from the **candidate's own**
``pyproject.toml`` and ``uv.lock``, into a virtualenv **outside** the
repository, and the tree's own installed closure is what the witnesses see.
A hand-built environment would omit the dev group, and the omissions are
silent: the suite runs, and the missing things show up as failures in the
tree that are not the tree's.

**Nothing lands in the repository.** The environment, the temporary directory
and the base temp directory all live outside the checkout, and the run
reports **where** it ran and **what** it ran -- counts, paths and ids, never
a witness's own message body, because a witness's message can carry the
material the exposure witness exists to keep out of the tree.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))

from child_encoding import CHILD_OUTPUT_ERRORS, GIT_OUTPUT_ENCODING, PYTHON_OUTPUT_ENCODING
from deadline_support import bounded_git, bounded_run

#: The witnesses this module runs, and the one reason each is here.
#:
#: **The reasons are not decoration.** A subset with no stated reason is a
#: subset that drifts: a file is added, the table is not updated, and the
#: subset quietly stops covering a defect. So each entry says what it would
#: have caught, and the table is read from **the tree being published**, so a
#: candidate that changes the table changes what is run.
WITNESS_SUBSET: Final[tuple[tuple[str, str], ...]] = (
    (
        "tests/test_record_citations.py",
        "the ABSENCES table: an absence declared twice, and an absence that is "
        "still reachable from a branch",
    ),
    (
        "tests/test_release_workflow.py",
        "the licence texts' bytes: the README's byte counts and digests "
        "against the files, which is what caught the rewrite's CRLF-to-LF "
        "normalisation",
    ),
    (
        "tests/test_history_rewrite.py",
        "the rewrite tool's own arms: that they are not skipped, and the two "
        "byte-exactness arms the reverted pick took away",
    ),
)

#: The lint, which is a **separate step** and not a pytest file: the
#: ``ABSENCES`` table the publish added went red on ``E501`` -- 68 findings,
#: as the incident record says -- and a pytest witness does not run ruff.
LINT_COMMAND: Final[tuple[str, ...]] = ("ruff", "check", ".")

#: The bound on building the tree's declared environment. A ``uv sync`` of
#: this tree's closure takes about ten seconds on a warm cache and a few
#: minutes on a cold one; the bound is generous because the bound that
#: matters is the one that is stated.
ENVIRONMENT_TIMEOUT_SECONDS: Final[float] = 1800.0

#: The bound on one pytest run of the subset.
WITNESS_TIMEOUT_SECONDS: Final[float] = 1800.0

#: The bound on the lint step.
LINT_TIMEOUT_SECONDS: Final[float] = 600.0

#: The bound on the ledger step.
LEDGER_TIMEOUT_SECONDS: Final[float] = 600.0


# ---------------------------------------------------------------------------
# What a run found
# ---------------------------------------------------------------------------


@dataclass
class WitnessFinding:
    """One witness that went red, and what it said.

    **The message is not carried.** A witness's failure message can name the
    material the exposure witness exists to keep out of the tree -- a name,
    a fragment of a document. So the finding carries the *witness's name*,
    the *file* it lives in, and the *first line* of what it said, and the
    first line is the ``FAILED``/``ERROR`` summary pytest prints rather than
    the assertion's own text.
    """

    witness: str
    file: str
    summary: str = ""

    def as_dict(self) -> dict[str, str]:
        return {"witness": self.witness, "file": self.file, "summary": self.summary}


@dataclass
class WitnessRun:
    """What the tree's own witnesses said about the tree that would be published.

    **Every field here is a fact about the run, not about the machine.** The
    environment's path is recorded because *where* it ran is part of what the
    measurement is -- a run in a different environment is a different
    measurement. The durations are recorded in **seconds, rounded**, and they
    are the only machine-shaped numbers in the report; nothing derived from
    them lands in the repository.
    """

    environment: str = ""
    environment_built: bool = False
    environment_note: str = ""
    interpreter: str = ""
    lint_command: str = ""
    lint_returncode: int | None = None
    lint_findings: int = 0
    lint_summary: str = ""
    ledger_lost: int | None = None
    ledger_summary: str = ""
    red: list[WitnessFinding] = field(default_factory=list)
    ran: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    durations: dict[str, float] = field(default_factory=dict)
    returncode: int = 0

    def as_dict(self) -> dict[str, Any]:
        return {
            "environment": self.environment,
            "environment_built": self.environment_built,
            "environment_note": self.environment_note,
            "interpreter": self.interpreter,
            "lint_command": self.lint_command,
            "lint_returncode": self.lint_returncode,
            "lint_findings": self.lint_findings,
            "lint_summary": self.lint_summary,
            "ledger_lost": self.ledger_lost,
            "ledger_summary": self.ledger_summary,
            "red": [finding.as_dict() for finding in self.red],
            "ran": list(self.ran),
            "missing": list(self.missing),
            "durations": dict(self.durations),
            "returncode": self.returncode,
        }


# ---------------------------------------------------------------------------
# The subset
# ---------------------------------------------------------------------------


def witness_subset(tree: Path) -> tuple[tuple[str, str], ...]:
    """The subset to run, **read from the tree's own copy**.

    **The table lives in the tree being published, not in this module.** A
    subset chosen here would answer a question about *this* tree: the tree
    that would be published is a different tree, and it is the one whose
    defects matter. So the candidate's own copy of the table is read -- from
    the file that declares it -- and a candidate that does not carry the
    table is a candidate that cannot be measured this way.

    **The table is read by parsing the candidate's own source**, and the
    parse is a *reader*, not a copy: the entries are extracted from the
    candidate's text, so a candidate that changes the table changes what is
    run. A candidate whose table cannot be read falls back to the table this
    module declares, and the caller is told which one it used.
    """
    path = tree / "scripts" / "publish_witness_run.py"
    if not path.is_file():
        return WITNESS_SUBSET
    parsed = _parse_subset(path.read_text(encoding="utf-8"))
    return parsed if parsed else WITNESS_SUBSET


def _parse_subset(text: str) -> tuple[tuple[str, str], ...]:
    """The subset declared in *text*, or nothing.

    **The parse is deliberately narrow.** It looks for the literal name
    ``WITNESS_SUBSET`` and then reads the ``(path, reason)`` pairs that
    follow it, so a table written in the tree's own file is read without
    importing the module -- importing it would run its module-level code,
    and the module is being read *because* the candidate may not be this
    tree's copy of it.
    """
    marker = "WITNESS_SUBSET: Final[tuple[tuple[str, str], ...]] = ("
    start = text.find(marker)
    if start < 0:
        return ()
    body_start = text.find("(", start + len(marker) - 1)
    if body_start < 0:
        return ()
    depth = 0
    body_end = -1
    for index in range(body_start, len(text)):
        character = text[index]
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth == 0:
                body_end = index
                break
    if body_end < 0:
        return ()
    body = text[body_start + 1 : body_end]
    entries = _parse_entries(body)
    return tuple(entries)


def _parse_entries(body: str) -> list[tuple[str, str]]:
    """The ``(path, reason)`` pairs in *body*.

    **The reason may be split across two literals.** The table writes a
    long reason as two adjacent string literals, and a reader that took
    only the first would read a reason that is not the reason -- so the
    adjacent literals are joined, with a space, exactly as the interpreter
    would have joined them.
    """
    entries: list[tuple[str, str]] = []
    pattern = re.compile(r'"((?:[^"\\]|\\.)*)"\s*,\s*"((?:[^"\\]|\\.)*)"', re.DOTALL)
    position = 0
    while position < len(body):
        match = pattern.search(body, position)
        if match is None:
            break
        path = match.group(1)
        reason = match.group(2)
        position = match.end()
        # **The adjacent literal.** A reason written as ``"one " "two"`` is
        # one string, and the table's reason is the whole of it. The
        # literals are joined the way the interpreter would have joined
        # them: a literal that already ends in a space contributes no
        # second one.
        while True:
            following = re.match(r'\s*"((?:[^"\\]|\\.)*)"', body[position:])
            if following is None:
                break
            reason = reason + ("" if reason.endswith(" ") else " ") + following.group(1)
            position += following.end()
        entries.append((path, reason))
    return entries


# ---------------------------------------------------------------------------
# The environment the tree declares
# ---------------------------------------------------------------------------


def _uv_executable() -> str | None:
    """The ``uv`` on PATH, or nothing."""
    return shutil.which("uv")


def build_environment(tree: Path, work: Path) -> tuple[Path | None, str]:
    """The tree's declared environment, built **outside** the repository.

    **It is built with ``uv sync --frozen``**, from the candidate's own
    ``pyproject.toml`` and ``uv.lock``: that is the environment the tree
    declares, and R7 asks for the declared one. ``--frozen`` fails if the
    lockfile disagrees with the manifest rather than silently rewriting it,
    so the environment is the one the tree pins.

    **The virtualenv is outside the repository.** A workspace inside the
    checkout would make the run depend on the tree it measures and would
    leave the tree dirty.

    **The return is a pair, and the second half is the reason.** A tree with
    no ``uv`` on PATH cannot have its declared environment built, and that is
    a **refusal, not a red**: the tree was not measured, and a report that
    said "red" would be claiming a measurement that was not made. So the
    caller is told what happened, and the verdict says the run was not made.
    """
    uv = _uv_executable()
    if uv is None:
        return None, "uv is not on PATH, so the tree's declared environment could not be built"

    if not (tree / "uv.lock").is_file():
        return None, f"{tree} holds no uv.lock, so the tree declares no environment to build"

    environment = work / "venv"
    environment.parent.mkdir(parents=True, exist_ok=True)
    finished = bounded_run(
        [uv, "sync", "--frozen", "--project", str(tree)],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=ENVIRONMENT_TIMEOUT_SECONDS,
        env=_environment_for(environment),
    )
    if finished.returncode != 0:
        return None, (
            "the tree's declared environment could not be built "
            f"({finished.stderr.strip() or finished.stdout.strip()})"
        )
    return environment, "the tree's declared environment, built with uv sync --frozen"


def _environment_for(environment: Path) -> dict[str, str]:
    """The environment a child of this run sees.

    **The temporary directory is outside the repository, and it is this run's
    own.** Two runs sharing one temporary directory fight over it -- the tree
    pins ``MPLCONFIGDIR`` under the temporary directory, so a shared one means
    two processes writing the same font cache. And the base temp directory
    is named per run, because pytest clears it on the way in and two runs
    sharing one destroy each other's tree.

    **The editable install points at the candidate's own ``src``.** That is
    what ``uv sync`` builds, and it is why a witness that imports the product
    measures the candidate and not the working tree.
    """
    environment_variables = dict(os.environ)
    temp_root = environment.parent / "tmp"
    temp_root.mkdir(parents=True, exist_ok=True)
    environment_variables["TMPDIR"] = str(temp_root)
    environment_variables["TEMP"] = str(temp_root)
    environment_variables["TMP"] = str(temp_root)
    environment_variables["MPLCONFIGDIR"] = str(temp_root / "matplotlib")
    environment_variables["LABCAIRN_TEMP_ROOT"] = str(temp_root)
    environment_variables["UV_PROJECT_ENVIRONMENT"] = str(environment)
    environment_variables["PYTHONIOENCODING"] = PYTHON_OUTPUT_ENCODING
    return environment_variables


def _interpreter(environment: Path) -> Path:
    """The interpreter inside *environment*."""
    if os.name == "nt":
        return environment / "Scripts" / "python.exe"
    return environment / "bin" / "python"


# ---------------------------------------------------------------------------
# Running the witnesses
# ---------------------------------------------------------------------------


def _failed_line(text: str) -> str:
    """The ``FAILED``/``ERROR`` summary pytest printed, or nothing.

    **The witness's summary is what the report carries, not its evidence.**
    A pytest failure message can carry the material the exposure witness
    exists to keep out of the tree, so the summary is the line naming the
    witness and saying it failed -- and not the assertion's own text.

    **The line is cut at the witness's name, whatever follows it.** pytest's
    short summary carries the assertion's text on some versions and not on
    others: the same failure printed

    - ``FAILED tests/x.py::test_y`` on one,
    - ``FAILED tests/x.py::test_y - assert (2 + 2) == 5`` on another.

    So the report takes the part that names the witness and drops the rest,
    and the property holds on every version rather than on the one the
    development machine happens to run.
    """
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith(("FAILED ", "ERROR ")):
            continue
        kind, _, rest = stripped.partition(" ")
        # **The witness's name, and nothing after it.** A pytest version
        # that appends the assertion's text is exactly the case this cuts.
        name = rest.split(" - ", 1)[0].strip()
        return f"{kind} {name}"
    return ""


def _lint_findings(output: str) -> int:
    """How many findings the lint reported.

    **ruff prints the count in its own last line** -- ``Found 68 errors.`` --
    and a clean run prints nothing of the kind. So the count is read from
    there, and a run whose output does not carry the line is counted as one
    finding: the lint failed, and the report says so.
    """
    for line in reversed(output.splitlines()):
        stripped = line.strip()
        if stripped.startswith("Found ") and stripped.endswith("."):
            words = stripped.removeprefix("Found ").removesuffix(".").split()
            if words and words[0].isdigit():
                return int(words[0])
    return 1


def _ledger_lost(output: str) -> int | None:
    """How many witnesses the ledger says went missing, or nothing.

    **The ledger's own line is the count.** It prints ``LOST -- none.`` when
    nothing went and ``LOST -- 5 test function(s) ...`` when five did, so the
    number is read from there. A line that is neither means the ledger did
    not answer, and the caller is told that rather than being given zero --
    zero would be the answer "nothing went missing", which is not what an
    unreadable ledger says.
    """
    for line in output.splitlines():
        stripped = line.strip()
        if stripped.startswith("LOST -- none"):
            return 0
        if stripped.startswith("LOST --"):
            words = stripped.removeprefix("LOST --").split()
            if words and words[0].isdigit():
                return int(words[0])
    return None


def run_witnesses(
    tree: Path,
    work: Path,
    subset: tuple[tuple[str, str], ...] | None = None,
    environment: Path | None = None,
    before: str | None = None,
    source: Path | None = None,
) -> WitnessRun:
    """The tree's own witnesses, run against *tree*.

    **What is run is the candidate's own copy of each witness.** The files
    are read from the tree that would be published, and they are run with
    that tree as the working directory, so a witness that resolves its
    repository root from its own location measures the candidate.

    **The lint is run too.** The ``ABSENCES`` table went red on ``E501`` in
    the 2026-12-01 publish, and that is not a pytest file: no witness runs
    ruff on the tree. So the lint is a step of its own, and it is reported
    beside the pytest arms.

    **A witness the tree does not hold is reported, not skipped quietly.** A
    subset naming a file the tree does not have is a subset that cannot
    cover what it claims to cover, and the report says so.

    **The ledger runs when there is a *before* to compare with.** The
    2026-12-01 publish lost five witnesses without one going red, and the
    tree's own ledger names them; that step is what the incident record
    names as the second thing that would have caught it. *source* is the
    repository the candidate was cloned from, and it is where the ``before``
    revision is fetched from -- the candidate does not hold it.
    """
    run = WitnessRun()
    entries = subset if subset is not None else WITNESS_SUBSET

    if environment is None:
        environment, note = build_environment(tree, work)
        run.environment_note = note
        if environment is None:
            run.returncode = 2
            return run
    else:
        run.environment_note = "the tree's declared environment, built with uv sync --frozen"
    run.environment_built = True
    run.environment = str(environment)

    interpreter = _interpreter(environment)
    if not interpreter.is_file():
        run.environment_note = (
            f"the environment holds no interpreter at {interpreter}, so no witness was run"
        )
        run.returncode = 2
        return run
    run.interpreter = str(interpreter)

    child_environment = _environment_for(environment)
    base_temp = work / "basetemp"

    for relative, _reason in entries:
        witness = tree / relative
        if not witness.is_file():
            run.missing.append(relative)
            continue
        started = _now()
        finished = bounded_run(
            [
                str(interpreter),
                "-m",
                "pytest",
                relative,
                "-p",
                "no:cacheprovider",
                "--basetemp",
                str(base_temp),
                "-q",
            ],
            cwd=str(tree),
            capture_output=True,
            text=True,
            encoding=PYTHON_OUTPUT_ENCODING,
            errors=CHILD_OUTPUT_ERRORS,
            timeout=WITNESS_TIMEOUT_SECONDS,
            env=child_environment,
        )
        run.durations[relative] = round(_now() - started, 1)
        run.ran.append(relative)
        if finished.returncode != 0:
            run.red.append(
                WitnessFinding(
                    witness=_failed_line(finished.stdout) or f"exit status {finished.returncode}",
                    file=relative,
                )
            )

    run.lint_command = " ".join(LINT_COMMAND)
    lint = bounded_run(
        [str(interpreter), "-m", "ruff", *LINT_COMMAND[1:]],
        cwd=str(tree),
        capture_output=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=LINT_TIMEOUT_SECONDS,
        env=child_environment,
    )
    run.lint_returncode = lint.returncode
    if lint.returncode != 0:
        run.lint_findings = _lint_findings(lint.stdout + lint.stderr)
        run.lint_summary = f"the lint reported {run.lint_findings} finding(s)"

    if before is not None:
        run.ledger_lost, run.ledger_summary = _run_ledger(tree, work, before, source)

    run.returncode = 1 if (run.red or run.lint_findings or (run.ledger_lost or 0) > 0) else 0
    return run


def _run_ledger(
    tree: Path,
    work: Path,
    before: str,
    source: Path | None = None,
) -> tuple[int | None, str]:
    """The tree's own witness ledger, run across the rewrite.

    **The tool is the tree's own**, and it is run from the candidate's copy,
    so the tool that measures is the tool that would be published. It is
    **read-only over the two revisions**: it compares the test functions at
    ``before`` and at the candidate's own tip, and it publishes nothing.

    **The ``before`` revision is fetched into the candidate first**, and it
    is fetched from the **repository the candidate was cloned from** -- not
    from the candidate, which does not hold it. The candidate is a clone
    that holds only what its own refs reach, and the revision a rewrite
    replaced is reachable from **no** ref of the rewritten tree -- so the
    ledger would read an empty ``before`` and report that nothing was lost.
    That is the green report nobody questions: the ledger's answer was true
    of the object store it was given and false of the rewrite.

    **An unreadable ``before`` is not a zero.** The count is ``None`` when
    the ledger did not answer, and the caller is told that rather than being
    handed zero -- zero is the answer "nothing went missing".
    """
    script = tree / "scripts" / "witness_ledger.py"
    if not script.is_file():
        return None, f"{script} is not in the tree, so the ledger could not be run"

    tip = _git_output(tree, "rev-parse", "HEAD")
    if not tip:
        return None, "the candidate's own tip could not be read, so the ledger could not be run"

    origin = source if source is not None else tree
    fetched = bounded_git(
        ["git", "-C", str(tree), "fetch", "--no-tags", str(origin), before],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
        timeout=LEDGER_TIMEOUT_SECONDS,
    )
    if fetched.returncode != 0:
        return None, (
            f"the revision the rewrite replaced ({before}) could not be brought "
            "into the candidate, so the ledger could not be run"
        )

    run = bounded_run(
        [
            sys.executable,
            str(script),
            before,
            tip,
            str(tree),
        ],
        cwd=str(work),
        capture_output=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=LEDGER_TIMEOUT_SECONDS,
    )
    lost = _ledger_lost(run.stdout)
    if lost is None:
        return None, "the ledger did not report a count, so nothing is claimed about the witnesses"
    return lost, f"{lost} witness function(s) present before and absent now"


def _git_output(tree: Path, *args: str) -> str:
    """The output of a git command in *tree*, or nothing."""
    finished = bounded_git(
        ["git", "-C", str(tree), *args],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
    )
    if finished.returncode != 0:
        return ""
    return finished.stdout.strip()


def _now() -> float:
    """The clock, in seconds.

    **It is a monotonic clock**, so a run that takes an hour does not
    report a negative duration when the wall clock moves.
    """
    return time.monotonic()


#: The tree's own reading of branch protection's required status checks.
#: **Read, never written.** A second copy of the list would drift from the
#: host's protection, and a drifted copy would judge a commit against
#: contexts the host does not wait for -- which is a verdict that is red
#: for the wrong reason, and a verdict nobody trusts.
REQUIRED_CHECKS_RECORD: Final[Path] = Path("docs/ci/required-checks-reading.json")

#: The status code that means **the host does not have that commit**.
#:
#: **This is the answer that means "never ran", and it is the whole
#: answer.** The host says ``No commit found for SHA: …`` -- 422 -- when
#: the commit was never pushed, and the check runs of a commit the host
#: has never seen are empty by definition. **A commit that has never been
#: on the host cannot have had a run report on it**, so this one status
#: code settles the question.
NOT_ON_HOST_STATUS: Final[int] = 422

#: The status code that means the host answered and the commit is there.
HOST_ANSWERED_STATUS: Final[int] = 200

#: The bound on asking the host. **A wait with no deadline is a hang
#: waiting for a cause**, and the tree's own rule about that is stated in
#: ``tests/deadline_support.py``.
HOST_TIMEOUT_SECONDS: Final[float] = 120.0

#: The row marker. **The body is reduced by ``jq`` inside ``gh``**, so the
#: tool reads a status line and a table of rows -- and never a body.
_ROW_MARKER: Final[str] = "CIROW"


@dataclass
class HostCheck:
    """One check the host reported for a commit."""

    name: str
    status: str
    conclusion: str

    @property
    def succeeded(self) -> bool:
        """Whether this check passed.

        **Only ``success`` counts.** ``skipped`` is not a pass, and
        ``neutral`` is not a pass: a required context that did not run is
        a required context the host has not been satisfied by. The
        distinction matters because the host reports ``skipped`` for
        contexts a scheduled run does not perform, and a verdict that
        counted ``skipped`` as a pass would call a commit green that the
        host's own protection would not accept.
        """
        return self.conclusion == "success"


@dataclass
class HostCoverage:
    """What the host says about a commit, and what it does not say.

    **The four outcomes are told apart, because they are four different
    facts.**

    * ``green`` -- every required context succeeded.
    * ``red`` -- the host has the commit and a required context did not
      succeed. ``red_contexts`` names them.
    * ``never_ran`` -- no run has ever reported on this commit. **Either
      the host does not have the commit at all (422), or it has the
      commit and has never run anything on it** (no check runs at all).
      Both are the same fact about the *commit*: no run has reported on
      it.
    * ``cannot_tell`` -- the host could not be asked: no ``gh``, no
      credentials, a refused connection, a timeout, a status code that
      means neither "the commit is there" nor "the commit is not there".

    **The distinction between ``never_ran`` and ``cannot_tell`` is the
    point of this class.** "Never ran" is a fact about the *commit*,
    learned from the host's own answers: the host says it does not have
    that SHA, or it has it and has run nothing on it. "Cannot tell" is a
    fact about *our ability to ask*: the request never reached an answer
    about the commit. **A report that called the second one the first
    would send the reader to look for a commit that was never pushed
    when the real fault was the network**, and a report that called the
    first one the second would send the reader to look for a network that
    was never asked.
    """

    state: str = "cannot_tell"
    commit: str = ""
    checked: int = 0
    succeeded: int = 0
    red_contexts: tuple[str, ...] = ()
    absent_contexts: tuple[str, ...] = ()
    note: str = ""
    status_code: int | None = None

    @property
    def green(self) -> bool:
        """Whether every required context succeeded."""
        return self.state == "green"

    def as_dict(self) -> dict[str, Any]:
        return {
            "state": self.state,
            "commit": self.commit,
            "checked": self.checked,
            "succeeded": self.succeeded,
            "red_contexts": list(self.red_contexts),
            "absent_contexts": list(self.absent_contexts),
            "note": self.note,
            "status_code": self.status_code,
        }


def required_contexts(tree: Path) -> tuple[str, ...]:
    """The required status checks, **read from the tree's own reading**.

    **The reading is not copied.** A second list of the seventeen contexts
    would drift from the host's protection, and a drifted list judges a
    commit against contexts the host does not wait for. The tree already
    holds a reading of branch protection, taken from the host and recorded
    with the revision it was read at, and this reads that.
    """
    record = tree / REQUIRED_CHECKS_RECORD
    if not record.is_file():
        raise FileNotFoundError(
            f"the tree holds no reading of the required checks at "
            f"{REQUIRED_CHECKS_RECORD}, so the host's answer cannot be judged"
        )
    data = json.loads(record.read_text(encoding="utf-8"))
    contexts = data.get("required_contexts")
    if not isinstance(contexts, list) or not contexts:
        raise ValueError(
            f"{REQUIRED_CHECKS_RECORD} names no required contexts, so the "
            "host's answer cannot be judged"
        )
    return tuple(str(name) for name in contexts)


def _status_code(output: str) -> int | None:
    """The HTTP status code ``gh api --include`` printed, or nothing.

    **The status line is the whole answer, and the body is never read.**
    The status code is on the first line of stdout -- ``HTTP/2.0 200 OK``
    -- and everything after it is the body, which this drops on the floor
    for the same reason the purge confirmation does: a body can carry
    material this tree exists to keep out of it.

    The code is parsed from the line rather than read from the body's
    ``"status"`` field, because the body's field is the body.
    """
    for line in output.splitlines():
        stripped = line.strip()
        if not stripped.upper().startswith("HTTP/"):
            continue
        parts = stripped.split()
        if len(parts) < 2 or not parts[1].isdigit():
            continue
        return int(parts[1])
    return None


def _rows(output: str) -> list[HostCheck]:
    """The check rows ``gh`` printed, read from the reduced output.

    **The rows are what ``jq`` left behind, not a body.** The ``jq``
    program is part of the ask, so the fields that reach this module are
    the three that are the measurement -- the context's name, the run's
    status and its conclusion.
    """
    checks: list[HostCheck] = []
    for line in output.splitlines():
        stripped = line.strip()
        if not stripped.startswith(_ROW_MARKER + "\t"):
            continue
        fields = stripped.split("\t")
        if len(fields) < 4:
            continue
        checks.append(HostCheck(name=fields[1], status=fields[2], conclusion=fields[3]))
    return checks


def _latest_by_name(checks: list[HostCheck]) -> dict[str, HostCheck]:
    """The latest report of each context.

    **The host accumulates check runs for a commit.** A commit that was
    built twice -- a push and a pull request, or a re-run -- carries two
    reports of the same context, and the later one is the one the host's
    protection reads. So the **last** report of each name wins, which is
    the order the host returns them in.

    **The order is the host's, and this does not re-sort it.** A tool
    that sorted the rows by its own key would be reading an order the
    host did not give, and the host's order is the one that answers the
    question.
    """
    latest: dict[str, HostCheck] = {}
    for check in checks:
        latest[check.name] = check
    return latest


def _host_command(api_base: str, url: str) -> list[str]:
    """The command that asks a host about a commit's check runs.

    **The real API is asked with ``gh``.** ``gh api`` carries the
    credentials and the pagination, and it is the only client the tree
    trusts to answer for the real host.

    **Any other host is asked directly.** The tree's own witness runs
    this measurement against a service on localhost that answers with the
    host's own JSON shape -- and ``gh`` **refuses to make a request
    without a token**, even to a local address. On a runner that has no
    ``GH_TOKEN`` the answer was unreadable, and the witness was red for
    a reason of the machine rather than for the property it guards.

    So a host that is not the real API is asked with the interpreter's
    own HTTP client -- the same client the purge confirmation uses -- and
    the answer is reduced to the same three fields the ``gh`` path's
    ``jq`` program leaves behind: the context's name, the run's status
    and its conclusion. **Nothing else in the body reaches this
    module**, which is the discipline the ``gh`` path keeps too.
    """
    if api_base.rstrip("/").lower().endswith("api.github.com"):
        return [
            "gh",
            "api",
            "--include",
            "--jq",
            (r'.check_runs[]? | "' + _ROW_MARKER + r'\t\(.name)\t\(.status)\t\(.conclusion)"'),
            url,
        ]
    return [sys.executable, "-c", _DIRECT_ASK, url]


#: The direct ask, as a program. **It reads three fields of the body and
#: nothing else**, so the answer it leaves behind is the same answer the
#: ``gh`` path's ``jq`` program leaves behind.
_DIRECT_ASK: Final[str] = """
import json, sys, urllib.error, urllib.request

url = sys.argv[1]
try:
    with urllib.request.urlopen(url, timeout=60) as response:
        status, body = response.status, response.read()
except urllib.error.HTTPError as error:
    status, body = error.code, error.read()
except Exception as error:
    print("CIASKERR", type(error).__name__)
    raise SystemExit(3)
print("HTTP/1.1", status, "X")
try:
    rows = json.loads(body).get("check_runs") or []
except Exception:
    rows = []
for row in rows:
    print("CIROW\t%s\t%s\t%s" % (
        row.get("name", ""), row.get("status", ""), row.get("conclusion") or ""
    ))
"""


def measure_host_coverage(
    commit: str,
    tree: Path,
    *,
    slug: str,
    api_base: str = "https://api.github.com",
    timeout: float = HOST_TIMEOUT_SECONDS,
) -> HostCoverage:
    """Ask the host whether a CI run covered *commit*.

    **The host's answer, or the reason there is none.** Nothing here is
    inferred from the local tree: the local tree cannot know what the host
    has run, and a publish that trusts the local tree's own opinion is the
    publish of 2026-12-01 again.

    **The ask is bounded.** It goes through the tree's own
    :func:`bounded_run`, so a host that never answers ends the wait with
    a stated reason rather than a hang.
    """
    coverage = HostCoverage(commit=commit)

    try:
        contexts = required_contexts(tree)
    except (FileNotFoundError, ValueError) as error:
        coverage.state = "cannot_tell"
        coverage.note = f"the tree holds no reading of the required checks: {error}"
        return coverage

    url = (
        api_base.rstrip("/") + "/repos/" + slug + "/commits/" + commit + "/check-runs?per_page=100"
    )
    command = _host_command(api_base, url)
    try:
        finished = bounded_run(
            command,
            capture_output=True,
            text=True,
            encoding=PYTHON_OUTPUT_ENCODING,
            errors=CHILD_OUTPUT_ERRORS,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError:
        coverage.state = "cannot_tell"
        coverage.note = "the host was not asked: `gh` is not on this machine"
        return coverage
    except Exception as error:  # pragma: no cover - the deadline's own error
        coverage.state = "cannot_tell"
        coverage.note = f"the host was not asked: {error}"
        return coverage

    status = _status_code(finished.stdout)
    coverage.status_code = status

    if status == NOT_ON_HOST_STATUS:
        # **The host does not have this commit.** No run has ever reported
        # on it, and this is the answer that says so -- not a guess from
        # an empty list, which the host also returns for a commit it has
        # and has never run anything on.
        coverage.state = "never_ran"
        coverage.note = "the host does not have this commit, so no CI run has ever reported on it"
        return coverage

    if status != HOST_ANSWERED_STATUS:
        coverage.state = "cannot_tell"
        coverage.note = (
            f"the host answered with status {status}, which is neither the "
            "commit being there nor the commit being absent, so the answer "
            "cannot be read"
        )
        return coverage

    checks = _rows(finished.stdout)
    if not checks:
        # **The host has the commit and has run nothing on it.** This is
        # the same fact as the 422 above -- no run has ever reported on
        # this commit -- reached by a different answer, and it is told as
        # the same thing for the same reason: a reader told "red" here
        # would go looking for a broken build that was never started.
        coverage.state = "never_ran"
        coverage.note = (
            "the host has this commit and has reported no CI run on it, so "
            "no run has ever covered it"
        )
        return coverage

    latest = _latest_by_name(checks)
    required = [name for name in contexts if name in latest]
    absent = tuple(name for name in contexts if name not in latest)
    coverage.checked = len(required)
    coverage.succeeded = sum(1 for name in required if latest[name].succeeded)
    coverage.absent_contexts = absent
    coverage.red_contexts = tuple(name for name in required if not latest[name].succeeded)

    if absent:
        # **A required context the host has not reported on is not a
        # pass.** It is a context the host's protection is still waiting
        # for, so the commit is not green.
        coverage.state = "red"
        coverage.note = f"{len(absent)} required check(s) have not reported on this commit"
        return coverage
    if coverage.red_contexts:
        coverage.state = "red"
        coverage.note = f"{len(coverage.red_contexts)} required check(s) did not succeed"
        return coverage
    coverage.state = "green"
    coverage.note = f"all {len(required)} required check(s) succeeded"
    return coverage


__all__ = [
    "HOST_ANSWERED_STATUS",
    "LINT_COMMAND",
    "NOT_ON_HOST_STATUS",
    "REQUIRED_CHECKS_RECORD",
    "WITNESS_SUBSET",
    "HostCheck",
    "HostCoverage",
    "WitnessFinding",
    "WitnessRun",
    "build_environment",
    "measure_host_coverage",
    "required_contexts",
    "run_witnesses",
    "witness_subset",
]
