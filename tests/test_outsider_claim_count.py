"""The walk's claim count is watched, so the records cannot drift from it.

**What this file is for.** ``docs/QUICKSTART.md`` and
``docs/acceptance/LC-P1-14-outsider-path.md`` both print a number: how many
claims the outsider's path makes. Before this file existed, **no test read
either number**. The records carried the figure and nothing held it to the
walk, so a claim added to the walk left both records stale and green — which
is the exact failure this repository's own rule names: *"a record is not
evidence; the measurement says what is true"*.

**The number means two different things, and the mode is part of it.** The
script has two modes and they do not make the same number of claims:

* the **reviewer** mode runs every README command as the README writes it,
  including the whole suite and the five web-package commands, and
* the **witness** mode reduces the whole-suite command to a collection and
  does not run the web package's commands at all.

So the count is a property of *(the mode, the commit)* and never of the walk
alone. **A check that compares the wrong mode is worse than no check**, so
every claim here is tied to a named mode, and a count printed beside the
wrong mode's name fails.

**The count is made of four parts, and this file derives it rather than
carrying it forward.** The walk's own claims are the same in both modes; what
differs is the sweep of the README's commands, which makes two claims per
command that ran. So::

    total = 12 clone facts + 2 x (commands that ran) + 1 held-check + walk body

Every part is read out of a report the run itself wrote — never out of a
number written down in a record, and never out of a number written down here.
A number that can change is re-measured, not carried forward.

**What it costs, and why the witness mode is the one that is watched.** The
reviewer mode's run costs **6619.3 s** — 6515.4 s of it the whole suite in
the clone — because it runs the whole suite as one process. That is hours, and
the ordinary suite cannot pay it on every run. The witness mode's run costs
**119.1 s**: a clone, an install, a collection, and the walk. **So the
witness mode's count is watched against a real run**, and the reviewer mode's
count is watched against the reviewer's own report and against the
arithmetic the mode's difference implies. Measured on 2026-11-29; the
numbers are in ``docs/acceptance/LC-P1-14-outsider-path-count-2026-11-29.md``.

**The environment the walk is given is part of the measurement.** The script
builds its children's environment from ``os.environ``, so an inherited
``PYTHONPATH`` reaches the clone's own interpreter and the clone's walk then
loads the *developer's* tree. That is not a hypothesis: this file's
mutation run measured it, and the walk's own claim caught it — *"the walk runs
the clone's own code, not the developer's"*. So **the environment the shared
run is given has ``PYTHONPATH`` removed** (``tests/outsider_support.py``
states it), and the test says which tree the run loaded.

**Every wait has a deadline and every child's bytes are decoded as the
encoding they were written in.** The child is a Python program, so it writes
UTF-8; the parent's read names that encoding, and the read replaces an
undecodable byte rather than dying on it.

**The run is shared with ``tests/test_outsider_path.py``.** That file holds
the walk's every claim against the same report this file counts; both read
``tests/outsider_support.py``'s one run, and the two files are kept in one
shard so the process that collects one collects the other. What this file
asserts is its own: the count the records print, derived from the report.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

import pytest
from child_encoding import CHILD_OUTPUT_ERRORS, PYTHON_OUTPUT_ENCODING
from deadline_support import bounded_git
from outsider_support import OutsiderRun
from outsider_support import outsider_run as _shared_witness_run

#: The walk this file watches is ``tests/outsider_support.py``'s run, and it
#: is the same run ``tests/test_outsider_path.py`` reads — one walk per
#: process, which is what the shared module is for. The two files were split
#: apart so each one's assertions stay readable; they are kept in one shard
#: so the process that collects one collects the other.
#:
#: pytest resolves a fixture by the parameter name in a test's signature, so
#: the shared fixture is bound here under the name this file's tests ask for.
#: This is the same pattern ``tests/test_api.py`` uses for the store's ``env``.
witness_run = _shared_witness_run

#: The records that print the count. Both are watched, and each one is
#: watched in its own right: a record that drifts is corrected, not excused.
QUICKSTART: Path = Path(__file__).resolve().parent.parent / "docs" / "QUICKSTART.md"
RECORD: Path = (
    Path(__file__).resolve().parent.parent / "docs" / "acceptance" / "LC-P1-14-outsider-path.md"
)

#: The record that carries this measurement.
COUNT_RECORD: Path = (
    Path(__file__).resolve().parent.parent
    / "docs"
    / "acceptance"
    / "LC-P1-14-outsider-path-count-2026-11-29.md"
)

#: The modes the script has, and what each one does.
MODES: tuple[str, ...] = ("reviewer", "witness")

#: The claim the sweep makes for each README command that ran: one that the
#: command succeeded, and one that it left the lockfiles alone.
SWEEP_CLAIM = re.compile(r"^the README's `.*` (succeeded|left the lockfiles alone)$")

#: The check the script makes about the walk it ran, at the end of the run.
HELD_CLAIM = "the walk itself held every claim it made"

#: The mode's name, as a record writes it.
MODE_NAME = re.compile(r"\b(reviewer|witness)\b", re.IGNORECASE)

#: A cardinal in a sentence. **A section reference is not a cardinal**, so
#: ``§5`` is not read as the number five: a record that cites a section
#: beside its count is citing where to look, not how many there are.
#: **Nor is the tail of a decimal.** A record that prints the seconds a run
#: took prints ``6619.3``, and reading that as the two numbers ``6619`` and
#: ``3`` would be a check comparing the wrong quantity. So a digit run that
#: is followed by a decimal point and more digits is not a cardinal at all.
CARDINAL = re.compile(r"(?<![\w.§])(\d+)(?![\w.])")

#: A date, which is a number that is not a count.
DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b")

#: A revision, which is a number that is not a count either.
REVISION = re.compile(r"\b[0-9a-f]{7,40}\b")

#: A section reference, which is a number that is not a count.
SECTION = re.compile(r"§\s*\d+(?:\.\d+)?")

#: A decimal number, which is a number that is not a count. The seconds a
#: run took are printed as ``6619.3``, and reading that as the two integers
#: ``6619`` and ``3`` would put a number in the claim that the record never
#: made.
DECIMAL = re.compile(r"\d+\.\d+")

#: A code span whose contents are not a revision. **A revision is read from
#: the code span** — the records write ``at commit `b2d0001` `` — but a
#: version or an exit status is not a count either: ``pnpm@9.15.9`` and
#: ``exited 0`` are literals a reader sees, not numbers the walk makes.
#: So a code span that is not a revision is a span whose numbers are not
#: counts.
CODE_SPAN = re.compile(r"`([^`]+)`")

#: The word that says the number counts the walk's checks. A record that
#: prints a count of the seconds a run took is not making a claim about the
#: count of checks, and reading it as one would be a check that compares the
#: wrong quantity.
CHECK_WORD = re.compile(r"\bchecks?\b", re.IGNORECASE)

#: A duration, in seconds or in the words that stand for them. **This is
#: what a cost looks like**, and a record that names a mode without a
#: duration has not said what the mode costs to run.
DURATION = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:s\b|sec|secs|second|seconds|minutes|min|mins|hours|hour|hrs|h\b)"
)


def record_paragraphs(text: str) -> list[tuple[int, str]]:
    """Paragraphs, headings and table rows, each with its first line.

    **Paragraphs, not lines.** A record wraps a sentence across lines, and a
    reader that read the file line by line cut *"there are **118** checks,
    all held"* away from the sentence that states the mode it belongs to. The
    count would then be read without the mode, and the mode is the whole
    difference between the two numbers.

    **A table row is a paragraph of its own**, because the acceptance
    record's counts live in a table row as well as in prose, and a reader
    that skipped the rows dropped the row that names the run's count.

    **A heading ends a paragraph**, and a fenced code block is skipped
    entirely: a count inside a code fence is an example, not a claim.
    """
    out: list[tuple[int, str]] = []
    buffer: list[str] = []
    start = 0
    inside_fence = False

    def flush() -> None:
        nonlocal buffer
        if buffer:
            out.append((start, " ".join(buffer)))
            buffer = []

    for number, raw in enumerate(text.split("\n"), start=1):
        line = raw.strip()
        if line.startswith("```"):
            flush()
            inside_fence = not inside_fence
            continue
        if inside_fence:
            continue
        if line.startswith("|"):
            flush()
            out.append((number, line))
            continue
        if line.startswith("#"):
            flush()
            out.append((number, line.lstrip("#").strip()))
            continue
        if not line:
            flush()
            continue
        if not buffer:
            start = number
        buffer.append(line)
    flush()
    return out


def strip_markup(text: str) -> str:
    """Markdown emphasis, code spans and table pipes, replaced by spaces.

    The records write ``**118**`` and ``the `reviewer` mode``, and a table
    row separates its cells with ``|``. Left in, each one splits a cardinal
    from the word it counts, and the claim becomes unreadable for a
    typographic reason.

    **A link's target is not read.** The records write
    ``[the acceptance record](acceptance/LC-P1-14-outsider-path.md)``, and
    the ``14`` in its name is a chapter number rather than a count — reading
    it as one would put a number in the claim that the record never made,
    and would hold the record to it.

    **A code span's contents are kept, and read separately.** The records
    write a revision as ``at commit `b2d0001` ``, and that revision is the
    claim's anchor — so it has to survive. What is *not* a count inside a
    code span is handled by :data:`CODE_SPAN`, not by deleting the span.
    """
    without_targets = re.sub(r"\]\([^)]*\)", "] ", text)
    return re.sub(r"[*_|]+", " ", without_targets)


def sentences(paragraph: str) -> list[str]:
    """The sentences of a paragraph.

    **Anchors are read from the sentence, never the paragraph.** A sentence
    that prints a count has to name its mode *in that sentence*, because a
    paragraph's mode does not cover a sentence that names the other mode.
    That is the whole point of the check: a count that drifts to the wrong
    mode has to fail, not be excused by a neighbour.

    **A decimal is not a sentence boundary.** The seconds a run took are
    printed as ``6619.3``, and splitting a sentence at the point would cut
    *"6619"* off from the number it is part of and leave the reader with a
    sentence that says the mode made fourteen checks. So the split looks for
    a point that is **not between two digits**, and the decimal's own point
    is left where it is.
    """
    parts = re.split(r"(?<=[.!?])\s+", paragraph)
    return [part.strip() for part in parts if part.strip()]


def count_claims(text: str) -> list[dict[str, Any]]:
    """Every claim that prints a count beside a mode's name.

    Each claim says which mode it belongs to, what it counts, and where it
    sits. **The mode and the number are paired by proximity, not by
    sentence.** A record that writes *"the reviewer mode makes 118 checks
    and the witness mode makes 108 checks"* is making two claims, and
    reading them as one — *"both modes make 118 or 108"* — would be a check
    that compares the wrong mode, which is the one failure this file exists
    to prevent.

    **So each number is given the mode it sits nearest to**: the last mode
    named before it, or, if there is none, the first one after it.

    **Only the number the word "checks" counts is a count.** The records
    print *"the witness mode makes 115 checks, all held, in 215.5 s"* and
    *"all five web commands ran and exited 0"* in one line, and the exit
    status is not a count of the walk's checks. **The count is the number
    that sits next to the word**, before it or after it, and nothing else in
    the sentence is read as one.
    """
    claims: list[dict[str, Any]] = []
    for line, paragraph in record_paragraphs(text):
        plain = strip_markup(paragraph)
        for sentence in sentences(plain):
            mentions = list(MODE_NAME.finditer(sentence))
            if not mentions:
                continue
            numbers = counted_numbers(sentence)
            if not numbers:
                continue
            for number in numbers:
                mode = nearest_mode(mentions, number.start())
                if mode is None:
                    continue
                claims.append(
                    {
                        "line": line,
                        "mode": mode,
                        "number": number.group(1),
                        "modes": [mode],
                        "numbers": [number.group(1)],
                        "sentence": sentence,
                    }
                )
    return claims


def counted_numbers(sentence: str) -> list[re.Match[str]]:
    """The numbers the word "checks" counts, and no others.

    **The number next to the word is the count**, before it or after it:
    *"makes 115 checks"* and *"118 checks, all held"* are both how a record
    writes it. A number elsewhere in the sentence is something else — the
    seconds a run took, an exit status, a version — and reading it as a
    count would hold the record to a number it never claimed.

    **A number that cannot be given a mode is not a count either.** It is
    in a sentence that names no mode, so there is no run to hold it to.
    """
    words = list(CHECK_WORD.finditer(sentence))
    if not words:
        return []
    spans = skipped_spans(sentence)
    counted: list[re.Match[str]] = []
    for number in CARDINAL.finditer(sentence):
        if any(number.start() < end and start < number.end() for start, end in spans):
            continue
        if not any(
            abs(number.start() - word.end()) <= 1 or abs(word.start() - number.end()) <= 1
            for word in words
        ):
            continue
        counted.append(number)
    return counted


def skipped_spans(sentence: str) -> list[tuple[int, int]]:
    """The spans of a sentence that hold a number which is not a count.

    **A date, a revision, a section reference and a decimal are not
    counts.** A record that says *"the reviewer mode makes 118 checks,
    measured on 2026-11-28 at 6b4a8c6"* is making one count claim and
    carrying two anchors and a date; reading all three as counts would make
    the sentence fail for saying when it was measured.

    **A code span that is not a revision is not a count either.** ``pnpm@9.15.9``
    and ``exited 0`` are literals; the revision in ``at commit `b2d0001` ``
    is the anchor, and it is read as one.
    """
    spans: list[tuple[int, int]] = []
    for pattern in (DATE, REVISION, SECTION, DECIMAL):
        spans.extend(match.span() for match in pattern.finditer(sentence))
    for match in CODE_SPAN.finditer(sentence):
        if not REVISION.fullmatch(match.group(1).strip()):
            spans.append(match.span())
    return spans


def nearest_mode(mentions: list[re.Match[str]], position: int) -> str | None:
    """The mode a number belongs to: the one it sits nearest to.

    **The last mode named before the number, or the first one after it.**
    A record writes *"the reviewer mode makes 118 checks and the witness
    mode makes 108 checks"*, and the number after each mode's name belongs
    to that mode. Pairing them any other way would make the check compare
    the wrong mode — the failure this file exists to prevent.
    """
    before = [match for match in mentions if match.end() <= position]
    if before:
        return before[-1].group(1).lower()
    after = [match for match in mentions if match.start() >= position]
    if after:
        return after[0].group(1).lower()
    return None


def claims_about_checks(text: str) -> list[dict[str, Any]]:
    """The claims that are about the count of checks the walk makes.

    A record prints other numbers beside a mode's name — the seconds a run
    took, the number of commands the README shows — and those are not this
    file's business. **A claim is about the check count when it says so**,
    which is what makes the selection readable rather than a guess.
    """
    return [claim for claim in count_claims(text) if CHECK_WORD.search(claim["sentence"])]


def anchored_revision(sentence: str) -> str | None:
    """The revision a claim says it was measured at, if it says one.

    **A claim that names a revision is a claim about that revision.** The
    acceptance record's earlier rows print the count the walk made at
    ``b2d0001``, ``4b0d4926`` and ``cc1a4bdc``, and those counts are not the
    count this tree makes — the walk body has grown since. So a claim with an
    anchor is held against the revision it names, and a claim without one is
    held against the run this file made.

    **This is the exemption the house pattern already uses** — *"anchors earn
    the exemption by having produced the number"* — with the anchor verified:
    the revision has to be one this tree grew out of, so a claim cannot buy
    its exemption by naming a revision that never existed.
    """
    found = REVISION.findall(sentence)
    return found[0] if found else None


def is_an_archived_claim(claim: dict[str, Any], ancestors: frozenset[str]) -> bool:
    """Whether this claim is about an earlier revision rather than about today.

    **The sentence's own revision decides it.** *"The reviewer mode makes 118
    checks"* is about today; *"the witness mode makes 115 checks, all held,
    at commit ``b2d0001``"* is about the run at that commit. A record that
    names a revision in the same sentence as the count has said which run it
    is talking about, and that is the only thing that tells the two apart.

    **The revision has to be one this tree grew out of.** A claim that named
    a revision from another tree would be exempting itself with a pointer
    that means nothing here, so the check is made against the tree's own
    history rather than against a list written down here.
    """
    revision = anchored_revision(claim["sentence"])
    if revision is None:
        return False
    return revision in ancestors


def a_revisions_script(revision: str, into: Path) -> Path:
    """The script a revision carried, read out of this tree's own history.

    **The wait has a deadline** — ``git`` is the one command in this tree
    that can block on something outside the run — and the child's bytes are
    decoded as the encoding they were written in.
    """
    shown = bounded_git(
        ["git", "show", f"{revision}:scripts/outsider_path.py"],
        capture_output=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
    )
    assert shown.returncode == 0, (
        f"the script at {revision} could not be read, so the count that "
        f"revision makes could not be checked; git said:\n{shown.stderr[-2000:]}"
    )
    into.parent.mkdir(parents=True, exist_ok=True)
    into.write_text(shown.stdout, encoding="utf-8")
    return into


def a_revisions_walk_body(script: Path) -> int:
    """How many claims the walk body makes, read out of the script's own source.

    **The walk body's count is the number of ``recorder.check`` call sites in
    the script, less the one the script makes about the walk itself.** Every
    other part of the count comes out of a run's report; this part cannot,
    because a run is a whole clone and an install, and the ordinary suite is
    not going to do that at every revision the records mention.

    **So it is read out of the source instead, and that has to be true
    rather than plausible.** It was checked against six runs on 2026-11-29:
    the walk body at ``b2d0001``, ``4b0d4926``, ``cc1a4bdc`` and ``783a2ed1``
    is 80 and the call-site count there is 81; the walk body at ``7c138f9``
    and at the tip is 83 and the call-site count is 84. **The call sites that
    sit inside a loop are counted once**, which is what the runs show: the
    loops the walk body has run a fixed number of times by the time it
    finishes.
    """
    tree = ast.parse(script.read_text(encoding="utf-8"))
    held = 0
    total = 0

    def walk(node: ast.AST) -> None:
        nonlocal held, total
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.Call):
                function = child.func
                if (
                    isinstance(function, ast.Attribute)
                    and function.attr == "check"
                    and isinstance(function.value, ast.Name)
                    and function.value.id == "recorder"
                ):
                    total += 1
                    if (
                        child.args
                        and isinstance(child.args[0], ast.Constant)
                        and child.args[0].value == HELD_CLAIM
                    ):
                        held += 1
            walk(child)

    walk(tree)
    assert held == 1, (
        f"{script} makes {held} checks named {HELD_CLAIM!r}, and the walk body "
        "is read as the call sites less one"
    )
    return total - held


def a_revisions_command_count(script: Path) -> int:
    """How many commands the README shows, as the script's own table says.

    **The table is the script's, not the README's**, because the table and
    the README have to agree — that agreement is one of the clone facts the
    run checks — and a revision's table is the one its own run used.
    """
    tree = ast.parse(script.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "README_COMMANDS"
        ):
            value = node.value
            assert isinstance(value, ast.Tuple), "the command table is not a tuple"
            return len(value.elts)
    raise AssertionError(f"{script} names no command table")


def a_revisions_skips_the_web_commands(script: Path) -> bool:
    """Whether the revision's witness mode leaves the web commands alone.

    **The tell is the script's own sentence.** It records a web command as
    not run with the reason that the web package's commands are the
    web-quality workflow's job — and its absence means the revision ran
    them, which is what the runs at ``b2d0001`` and ``4b0d4926`` show.
    """
    source = script.read_text(encoding="utf-8")
    return "web package's commands are the web-quality workflow's job" in source


def a_revisions_total(script: Path, mode: str) -> int:
    """What a revision's walk makes in a mode, derived from the revision's own source.

    **The same four parts, read out of the revision's own script:**

        12 clone facts + 2 x (commands that ran) + 1 held-check + walk body

    **The clone facts are twelve because they are the same in every
    revision measured** — the clone's own facts about itself, which do not
    change as the walk grows. The commands that ran are the script's own
    table, less the web commands when the revision's witness mode skips
    them.

    **This is what makes an archived count watchable.** The acceptance
    record's earlier rows print counts that this tree does not make, and
    they are held against the revision they name rather than against
    today's run.
    """
    commands = a_revisions_command_count(script)
    if mode == "witness" and a_revisions_skips_the_web_commands(script):
        ran = commands - 5
    else:
        ran = commands
    return 12 + 2 * ran + 1 + a_revisions_walk_body(script)


def parts_of(report: dict[str, Any]) -> dict[str, int]:
    """The four parts a run's count is made of, read out of the report.

    * ``base`` — the clone facts, which are the same in both modes.
    * ``sweep`` — two claims per README command that ran.
    * ``held`` — the check the script makes about the walk it ran.
    * ``walk`` — the walk body's own claims, the same in both modes.

    **Every number here is counted out of the report the run wrote.** None of
    them is carried forward from a record or from a previous run.
    """
    checks = report.get("checks")
    assert isinstance(checks, list), "the report carries no checks"
    sections = [check.get("section") for check in checks]
    labels = [str(check.get("label", "")) for check in checks]
    return {
        "base": sum(
            1
            for section, label in zip(sections, labels, strict=True)
            if section == "clone" and label != HELD_CLAIM and not SWEEP_CLAIM.match(label)
        ),
        "sweep": sum(
            1 for section, label in zip(sections, labels, strict=True) if SWEEP_CLAIM.match(label)
        ),
        "held": sum(1 for label in labels if label == HELD_CLAIM),
        "walk": sum(1 for section in sections if section == "walk"),
        "total": len(checks),
    }


def commands_that_ran(report: dict[str, Any]) -> int:
    """How many of the README's commands the run actually ran.

    The sweep makes two claims per command that ran, so this is the number
    the mode's sweep count is derived from — **read out of the report**, not
    out of a table written down here.
    """
    commands = report.get("readme_commands_run")
    assert isinstance(commands, list), "the report names no commands"
    return sum(1 for command in commands if command.get("ran"))


def documented_commands(report: dict[str, Any]) -> int:
    """How many commands the README shows, as the run recorded them."""
    documented = report.get("readme_commands_documented")
    assert isinstance(documented, list), "the report names no documented commands"
    return len(documented)


#: The history this process has read, and how many reads it took. The second
#: is what the witness reads: three tests hold claims against revisions this
#: tree grew out of, and each one needs the same list, so a read that happens
#: once per test is three reads of one fact. The memo hands the same frozenset
#: to all three, and the counter is what says so.
_ANCESTORS: dict[str, frozenset[str]] = {}
_ANCESTOR_READS: list[int] = [0]


def ancestors_reads() -> int:
    """How many times this process has read the tree's history.

    One per process is what the memo buys; a number above one is the cost
    coming back, and the witness fails on it rather than on a number nobody
    reads.
    """
    return _ANCESTOR_READS[0]


def the_tree_s_ancestors() -> frozenset[str]:
    """Every revision this tree grew out of, named by its short and full hash.

    **A claim that names one of these is a claim about that revision.** The
    acceptance record's earlier rows print the count the walk made at
    ``b2d0001``, ``4b0d4926`` and ``cc1a4bdc`` — counts that are not the count
    this tree makes, because the walk body has grown since. Holding them
    against today's run would be holding them against the wrong number.

    **The list is read from this tree's own history**, so a claim cannot buy
    its exemption by naming a revision that never grew out of here.

    **The read is paid once per process and copied per test.** Three tests
    call this for the same list, and the list does not change while the
    process lives — the tests hold claims against revisions, not against a
    history that moves. So the first caller pays and the rest read the same
    frozenset, and ``ancestors_reads`` is the witness that the paying stopped.

    **The wait has a deadline**: ``git`` is the one command in this tree that
    can block on something outside the run, and it has its own bound.
    """
    if "ancestors" not in _ANCESTORS:
        _ANCESTOR_READS[0] += 1
        listed = bounded_git(
            ["git", "rev-list", "--all"],
            capture_output=True,
            text=True,
            encoding=PYTHON_OUTPUT_ENCODING,
            errors=CHILD_OUTPUT_ERRORS,
            check=False,
        )
        assert listed.returncode == 0, (
            "the tree's own history could not be read, so no claim could be "
            f"checked against the revision it names; git said:\n{listed.stderr[-2000:]}"
        )
        revisions: set[str] = set()
        for line in listed.stdout.split("\n"):
            line = line.strip()
            if not line:
                continue
            revisions.add(line)
            revisions.add(line[:7])
            revisions.add(line[:8])
        _ANCESTORS["ancestors"] = frozenset(revisions)
    return _ANCESTORS["ancestors"]


@pytest.fixture(scope="module")
def quickstart() -> str:
    """The quickstart, read as UTF-8."""
    return QUICKSTART.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def record() -> str:
    """The acceptance record, read as UTF-8."""
    return RECORD.read_text(encoding="utf-8")


pytestmark = pytest.mark.scheduled


@pytest.mark.e2e
def test_the_walk_was_run_in_the_witness_mode_and_held(
    witness_run: OutsiderRun,
) -> None:
    """The run this file watches happened, in the mode it says it did.

    Everything below is held against this run, so the run itself has to have
    held: a walk that refused leaves a report with a failure in it, and a
    count read out of a failed run is a count of a run that did not finish.
    """
    assert witness_run.completed.returncode == 0, (
        "the walk did not hold every claim it made, so there is no count to "
        f"watch; its output was:\n{witness_run.completed.stdout[-3000:]}"
    )
    report = witness_run.report
    assert report, "the walk wrote no report, so there is no count to watch"
    assert report.get("mode") == "witness", (
        f"the run was in the {report.get('mode')!r} mode, and this file watches "
        "the witness mode; a run in the other mode makes a different count"
    )
    assert report.get("failure") is None, f"the report carries a failure: {report.get('failure')!r}"


@pytest.mark.e2e
def test_the_run_loaded_the_clones_own_tree_and_not_the_developers(
    witness_run: OutsiderRun,
) -> None:
    """The count this file watched was made against the clone, not this tree.

    A run that loaded the developer's ``src`` would make the developer's
    claims and call them the clone's. The report names the package the walk
    loaded, and it has to be inside the clone.

    **This is the claim that catches an inherited ``PYTHONPATH``**, and it
    is why the environment this file hands the walk has ``PYTHONPATH``
    removed: measured on 2026-11-29, a run that inherited one failed here.
    """
    walk = witness_run.report.get("walk")
    assert isinstance(walk, dict), "the report carries no walk"
    package = Path(str(walk.get("package", ""))).resolve()
    clone = Path(str(witness_run.report.get("clone", {}).get("path", ""))).resolve()
    assert package.is_relative_to(clone), (
        f"the package under test was loaded from {package}, which is not inside "
        f"the clone {clone}; the count would be the developer's, not the clone's"
    )


@pytest.mark.e2e
def test_the_count_the_witness_mode_makes_is_the_count_the_records_print(
    witness_run: OutsiderRun,
    quickstart: str,
    record: str,
) -> None:
    """The number the records print for the witness mode is the number the run makes.

    This is the claim the whole file exists for. The run's own report says
    how many checks it made, and the records say how many the walk makes in
    the witness mode — **and the two have to be the same number.**

    **Every claim is tied to a mode**, so a count that drifts to the wrong
    mode's sentence fails instead of passing.

    **A claim that names a revision is held against that revision.** The
    acceptance record's earlier rows print the count the walk made at
    ``b2d0001``, ``4b0d4926`` and ``cc1a4bdc``, and those counts are not the
    count this tree makes — the walk body has grown since. So they are held
    against the revision they name, and the revision's count is derived from
    that revision's own source.
    """
    report = witness_run.report
    measured = parts_of(report)
    expected = measured["total"]
    assert expected > 0, "the run made no checks at all"

    ancestors = the_tree_s_ancestors()

    for name, text in (
        ("docs/QUICKSTART.md", quickstart),
        ("docs/acceptance/LC-P1-14-outsider-path.md", record),
    ):
        claims = claims_about_checks(text)
        assert claims, f"{name} prints no count of the walk's checks, so nothing watches it"
        for claim in claims:
            if claim["mode"] != "witness":
                continue
            if is_an_archived_claim(claim, ancestors):
                continue
            assert claim["number"] == str(expected), (
                f"{name}:{claim['line']} says the witness mode makes "
                f"{claim['number']} checks, and the run made {expected}; the "
                "records cannot drift from what the walk claims"
            )


@pytest.mark.e2e
def test_an_archived_count_is_the_count_its_own_revision_makes(
    quickstart: str,
    record: str,
    tmp_path: Path,
) -> None:
    """A count that names a revision is the count that revision makes.

    **The acceptance record carries three rows from 2026-10-25**, and each of
    them prints a count the walk made then: 115, in the witness mode, at
    ``b2d0001``, ``4b0d4926`` and ``cc1a4bdc``. **Those counts are not the
    count this tree makes** — the walk body has grown since — so they cannot
    be held against today's run, and they cannot simply be left alone
    either.

    **So they are held against the revision they name.** The revision's
    count is derived from the revision's own script: its walk body is the
    number of ``recorder.check`` call sites less the one it makes about the
    walk itself, its command table says how many commands the README shows,
    and its own source says whether the witness mode left the web commands
    alone.

    **This is what makes an archived count watchable at all.** Re-running the
    walk at each of those revisions costs about 135 s each — minutes the
    ordinary suite should not pay for a row nobody will read again. The
    derivation costs nothing, and it was checked against six real runs on
    2026-11-29 before it was relied on.
    """
    ancestors = the_tree_s_ancestors()
    checked = 0

    for name, text in (
        ("docs/QUICKSTART.md", quickstart),
        ("docs/acceptance/LC-P1-14-outsider-path.md", record),
    ):
        for claim in claims_about_checks(text):
            if not is_an_archived_claim(claim, ancestors):
                continue
            revision = anchored_revision(claim["sentence"])
            assert revision is not None
            script = a_revisions_script(revision, tmp_path / revision / "outsider_path.py")
            expected = a_revisions_total(script, claim["mode"])
            assert claim["number"] == str(expected), (
                f"{name}:{claim['line']} says the {claim['mode']} mode made "
                f"{claim['number']} checks at {revision}, and that "
                f"revision's own script makes {expected}"
            )
            checked += 1

    assert checked, (
        "no count in either record names a revision, so the archived counts are not watched at all"
    )


@pytest.mark.e2e
def test_the_count_is_made_of_four_parts_that_are_counted_not_carried(
    witness_run: OutsiderRun,
) -> None:
    """The count is derived from the run's report, and the parts are the ones measured.

    The count is **12 clone facts + 2 x (commands that ran) + 1 held-check +
    the walk body**. Every part is counted out of the report the run wrote,
    so a claim added to the walk changes the total and the derivation with
    it, and the records have to be corrected rather than the number being
    carried forward.
    """
    report = witness_run.report
    parts = parts_of(report)
    ran = commands_that_ran(report)
    derived = parts["base"] + 2 * ran + parts["held"] + parts["walk"]
    assert derived == parts["total"], (
        f"the count does not decompose: {parts['base']} clone facts + 2 x {ran} "
        f"commands that ran + {parts['held']} held-check + {parts['walk']} walk "
        f"claims = {derived}, and the report holds {parts['total']}"
    )
    assert parts["held"] == 1, (
        f"the report holds {parts['held']} checks named {HELD_CLAIM!r}, and the "
        "derivation expects one"
    )


@pytest.mark.e2e
def test_the_reviewers_count_is_derived_from_the_witness_runs_own_report(
    witness_run: OutsiderRun,
    quickstart: str,
    record: str,
) -> None:
    """The number the records print for the reviewer mode is what that mode makes.

    **The reviewer mode's run cannot be repeated by the ordinary suite** —
    it costs 6619.3 s, of which 6515.4 s is the whole suite in the clone run
    as one process. So it is not re-measured here. What *is* watched is the
    arithmetic the two modes differ by: the clone facts, the held-check and
    the walk body are the same in both modes, and the sweep is two claims per
    command that ran — and the reviewer mode runs every command the README
    shows, including the five web commands the witness mode leaves alone.

    So the reviewer mode's count is derived from this run's report:

        base + 2 x (commands the README shows) + held + walk body

    **and the records' reviewer count has to be that number.**
    """
    report = witness_run.report
    parts = parts_of(report)
    documented = documented_commands(report)
    derived = parts["base"] + 2 * documented + parts["held"] + parts["walk"]
    assert derived > 0, "the reviewer mode's count derived to nothing"
    ancestors = the_tree_s_ancestors()

    for name, text in (
        ("docs/QUICKSTART.md", quickstart),
        ("docs/acceptance/LC-P1-14-outsider-path.md", record),
    ):
        claims = claims_about_checks(text)
        assert claims, f"{name} prints no count of the walk's checks, so nothing watches it"
        for claim in claims:
            if claim["mode"] != "reviewer":
                continue
            if is_an_archived_claim(claim, ancestors):
                continue
            assert claim["number"] == str(derived), (
                f"{name}:{claim['line']} says the reviewer mode makes "
                f"{claim['number']} checks, and the mode's own arithmetic makes "
                f"{derived} ({parts['base']} clone facts + 2 x {documented} "
                f"documented commands + {parts['held']} held-check + "
                f"{parts['walk']} walk claims)"
            )


@pytest.mark.e2e
def test_each_record_says_which_mode_each_count_belongs_to(
    quickstart: str,
    record: str,
) -> None:
    """Every count a record prints names the mode it belongs to, in its own sentence.

    **A count that does not name its mode is not watched, and that is the
    failure this closes.** The two modes' counts differ, so a bare number is
    ambiguous: the reader cannot tell which run it came from, and a check
    that guessed would be worse than no check.

    So a sentence that prints a count of the walk's checks **has to name a
    mode**, and the modes it names have to be the ones the script has.

    **The check is on the sentence, not on the claim.** A sentence that
    prints a count and names no mode fails — even when the other sentences
    in the same paragraph are fine. **And a sentence that prints a count
    and names a mode it does not have fails too**: *"the inspect mode makes
    118 checks"* is a claim about a mode the script does not have.
    """
    for name, text in (
        ("docs/QUICKSTART.md", quickstart),
        ("docs/acceptance/LC-P1-14-outsider-path.md", record),
    ):
        for line, paragraph in record_paragraphs(text):
            plain = strip_markup(paragraph)
            for sentence in sentences(plain):
                numbers = counted_numbers(sentence)
                if not numbers:
                    continue
                mentions = list(MODE_NAME.finditer(sentence))
                for mode in mentions:
                    assert mode.group(1).lower() in MODES, (
                        f"{name}:{line} names the mode {mode.group(1)!r}, and "
                        f"the script's modes are {MODES}"
                    )
                for number in numbers:
                    assert mentions, (
                        f"{name}:{line} prints {number.group(1)!r} checks in a "
                        f"sentence that names no mode: {sentence[:200]!r}"
                    )
                    assert nearest_mode(mentions, number.start()) is not None, (
                        f"{name}:{line} prints {number.group(1)!r} in a sentence "
                        f"that names no mode it belongs to: {sentence[:200]!r}"
                    )


@pytest.mark.e2e
def test_the_records_say_where_the_count_is_printed(
    quickstart: str,
    record: str,
) -> None:
    """Both records say where the number is printed.

    A number in a record answers *"how many"* and not *"where do I see it"*,
    and a reader who has to go looking for the run's own report has no
    address for the number they are being asked to believe. So both records
    have to name the report the count is printed in.
    """
    for name, text in (
        ("docs/QUICKSTART.md", quickstart),
        ("docs/acceptance/LC-P1-14-outsider-path.md", record),
    ):
        assert "outsider-path-report.json" in text, (
            f"{name} does not say that the count is printed in "
            "`outsider-path-report.json`, so a reader has no address for it"
        )


@pytest.mark.e2e
def test_the_records_say_what_the_count_costs_to_run(
    quickstart: str,
    record: str,
) -> None:
    """Both records say what it costs to run the walk in each mode.

    **The cost is part of the claim.** The reviewer's count is hours and the
    witness's count is minutes, and that difference is *why* only one of them
    is watched against a run. A record that prints a count without its cost
    leaves a reader unable to tell which of the two numbers could be
    re-measured, and so which one is held.
    """
    for name, text in (
        ("docs/QUICKSTART.md", quickstart),
        ("docs/acceptance/LC-P1-14-outsider-path.md", record),
    ):
        for mode in MODES:
            sentences_naming = [
                sentence
                for _, paragraph in record_paragraphs(text)
                for sentence in sentences(strip_markup(paragraph))
                if mode in {match.group(1).lower() for match in MODE_NAME.finditer(sentence)}
            ]
            assert sentences_naming, f"{name} never mentions the {mode} mode by name"
            costs = [sentence for sentence in sentences_naming if DURATION.search(sentence)]
            assert costs, (
                f"{name} names the {mode} mode but states no cost for it, so a "
                "reader cannot tell what re-measuring the count would take"
            )


def test_the_history_is_read_once_for_every_test_that_needs_it() -> None:
    """Three tests hold claims against revisions this tree grew out of, and they read one history.

    **The claim this witness exists beside.** ``the_tree_s_ancestors`` is
    called by three of this file's tests, and the list it returns does not
    change while the process lives — the tests hold claims against
    revisions, not against a history that moves. So the read is paid once
    per process and the same frozenset is handed to every caller.

    **The witness asks for the list twice and reads it once.** A memo that
    has stopped memoising makes the second ask a second read, and the
    counter says so — which is the mutation this file has to catch, the
    same one ``tests/test_outsider_path.py``'s start-count witness catches
    for the walk itself.

    **The list is not empty.** A read that returned nothing would satisfy
    the count of one while having read no history at all, so the size is
    held too — this tree's history named thousands of revisions when this
    was written.
    """
    first = the_tree_s_ancestors()
    second = the_tree_s_ancestors()
    assert first == second, (
        "two reads of one history disagree, so the memo is not handing out one list"
    )
    assert ancestors_reads() == 1, (
        f"this process read the tree's history {ancestors_reads()} times; "
        "three tests need the same list, and a read per test is the cost "
        "the memo exists to avoid"
    )
    assert first, "the read named no revisions, so it read no history at all"


@pytest.mark.e2e
def test_the_count_record_carries_the_measurement_it_records(
    quickstart: str,
    record: str,
) -> None:
    """The record that carries this measurement names both counts and both modes.

    **A record that drifts is corrected, not excused**, so the measurement
    that corrected them is kept: the two numbers, the two modes they belong
    to, and the cost of each.
    """
    text = COUNT_RECORD.read_text(encoding="utf-8")
    claims = claims_about_checks(text)
    assert claims, "the count record prints no count of the walk's checks"
    for mode in MODES:
        assert any(claim["mode"] == mode for claim in claims), (
            f"the count record names no count for the {mode} mode"
        )
    for name, text in (
        ("docs/QUICKSTART.md", quickstart),
        ("docs/acceptance/LC-P1-14-outsider-path.md", record),
    ):
        assert "outsider-path-count-2026-11-29" in text, (
            f"{name} does not point at the record that carries the measurement of the count"
        )
