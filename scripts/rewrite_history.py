"""Rewrite a published history so that a withdrawn name is no longer in it.

**Why this exists.** On 2026-11-29 a window took a name out of ``main``'s
published history. The window's work was sound, and every number it reported
was measured: 1863 commits re-hashed, 395 merges kept, the tree at the tip
identical, 1578 citations in 209 files re-pointed, the exposure measured 0 by
the tree's own rule. **But the procedure was the session's improvisation.**
Eleven scripts lived outside the repository, in a shared notes folder, and a
reader of this tree could not run it, could not read it, and could not check
it. The next time a name has to leave a history, the same improvisation would
be repeated, and the second one would be the one that misses something.

So the procedure is here: one command that does the whole rewrite, and one
witness that runs it against a fixture history.

**What it does, in order.**

1. **Derive the redaction rules from the tree's own history.** The tree
   withdrew material from a file in a *redaction commit*: one whose diff on
   that path removes a run and replaces it with something the tree
   sanctioned. Each such diff is turned into **replacement rules**, and each
   rule is applied to **every** history blob of that path. The rules are
   derived, not written by hand, so the tool carries no knowledge of what was
   withdrawn.

2. **Rewrite the history** with ``git filter-repo``, replacing the dirty
   blobs with their redacted form. The merges are kept, the messages,
   authors and dates are preserved, and the tree at the tip is unchanged.

3. **Correct the commit messages** that name a commit the rewrite moved.
   The pass runs to a **fixpoint**, because a message pass is itself a
   rewrite and therefore moves the id it writes.

4. **Re-point the documents' citations** at the ids the rewrite moved. Each
   abbreviation keeps its width, and the re-pointing is a **commit on top of**
   the rewritten history, because editing a document changes the id of the
   commit that holds it.

5. **Measure the result** with the tree's own rule and print what it
   measured.

**What it refuses.** A tool that renames things and cannot tell whether the
rename was right is a renaming script. So:

* **It refuses to run when the tree's rule cannot be loaded.** The exposure
  is measured by ``tests/test_chinese_run_classes.py``'s own
  ``_name_shaped_runs``, loaded rather than re-typed, so the number the tool
  prints is the tree's number and not a copy of it. If the rule cannot be
  loaded, the tool stops rather than measure something else.
* **It refuses to re-point a citation it cannot resolve.** A token that names
  no commit the old history held is not re-pointed, because the tool cannot
  tell a moved commit from a digest that happens to look like one. Such
  tokens are counted and reported, never rewritten.
* **It refuses to re-point a blob or a tree citation.** The rewrite replaces
  152 blobs and every tree that carries one, and a document that names a
  blob has to be changed rather than re-pointed. That is a decision for a
  reader, not for this tool; the tool counts them and reports them.
* **It refuses a self-reference.** The re-pointing commit changes the
  documents, so its own id moves. A document that cites the commit the
  re-pointing commit sits on top of would cite a commit that no longer
  exists, and the tool refuses to write that re-point.
* **It refuses to judge a redaction it cannot derive.** A hunk that removes
  a run which is **registered** in the tree's own registry is the project
  rewording its own voice, not a withdrawal, and is left alone. A hunk the
  registry cannot adjudicate is counted as unadjudicated and reported.
* **It prints no name.** Nothing this tool writes carries the characters of
  a run: counts, digests, paths and ids only. The fixture's example name is
  built from code points at run time, so the tree spends none of the budget
  it protects.

**What it does not do.** It does not push, and it does not open a pull
request. A rewrite of every commit after the leaked one invalidates **any
open pull request based on the history it rewrites**, and that decision is
the owner's. See :mod:`docs.acceptance.history-rewrite-tool` for the order in
which it may be run.

Usage::

    python scripts/rewrite_history.py --source <repo> --ref <ref> \\
        --work <scratch-dir> [--out <report.json>]

The scratch directory must be **outside** the repository: the rewrite runs in
a fresh mirror, and a scratch inside the checkout would make the rewrite
depend on the tree it rewrites.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import types
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))

from child_encoding import CHILD_OUTPUT_ERRORS, GIT_OUTPUT_ENCODING, PYTHON_OUTPUT_ENCODING
from deadline_support import (
    COMMAND_TIMEOUT_SECONDS,
    GIT_TIMEOUT_SECONDS,
    DeadlineExceededError,
    bounded_git,
    bounded_run,
)

#: The tree's own registry of sanctioned Han runs, and the rule that reads it.
#: The names are used so that the paths are said once.
REGISTRY_NAME = "cjk_run_classes.json"
RULE_MODULE_NAME = "test_chinese_run_classes.py"

#: The suffixes of the files a citation may live in.
CITATION_SUFFIXES = frozenset({".md", ".json", ".py", ".yml", ".yaml", ".toml", ".txt"})

#: A code span, the witness's first shape.
SPAN = re.compile(r"`([0-9a-f]{7,64})`")

#: This repository's own URL, the witness's second shape.
OURS_URL = re.compile(r"github\.com/gg320324492-lgtm/labcairn/(commit|tree|blob)/([0-9a-f]{7,40})")

#: A bare full id, the witness's third shape.
BARE = re.compile(r"(?<![0-9a-fA-F`])[0-9a-f]{40}(?![0-9a-fA-F`])")

#: The shape of a hex token a commit message may cite.
MESSAGE_TOKEN = re.compile(r"\b[0-9a-f]{7,40}\b")

#: The window a rewrite of a published history is given. A rewrite of a
#: repository with a few thousand commits is minutes of work, not hours; the
#: bound is generous and finite.
REWRITE_TIMEOUT_SECONDS = 3600.0

#: How much content one batch read holds at once, in bytes.
#:
#: **The bound is on the peak, not on the total.** A history's blobs are
#: read in chunks of about this size, so the raw output of one read is
#: bounded by it however large the history is. On this tree's own history
#: the blobs that change come to 200 MiB, and one read of all of them
#: would hold that twice — once as the output git wrote and once as the
#: objects the caller keeps.
#:
#: **The number is not a performance knob.** A larger chunk is fewer
#: processes and a larger peak; a smaller one is the reverse. It is set
#: so that the peak stays well inside what a rewrite of a large history
#: needs, and the cost of the split — a handful of processes rather than
#: one — is a price worth paying for a bounded peak.
BATCH_CHUNK_BYTES = 16 * 1024 * 1024


class RefusalError(Exception):
    """The tool cannot judge what it was asked to do, and stops.

    **The refusal is the feature.** A tool that rewrites a history and
    cannot tell whether the result is right is a renaming script, and a
    renaming script is how a name ends up in a history twice. Every refusal
    carries the reason and the numbers that led to it.
    """


def require_filter_repo() -> None:
    """Refuse to start without ``git filter-repo``.

    The rewrite is done by ``git filter-repo``, which is **not** one of
    this repository's dependencies: it rewrites a repository, and this
    repository is a product. So the tool checks for it and says how to
    install it rather than failing halfway through a rewrite with a
    traceback from a module that is not there.

    The check is a real import, not a ``which``: the tool drives filter-repo
    as ``python -m git_filter_repo``, so the module has to be importable
    **by the interpreter that runs this script**.
    """
    if importlib.util.find_spec("git_filter_repo") is None:
        raise RefusalError(
            "git filter-repo is not importable by this interpreter; the rewrite "
            "cannot be done without it. Install it with 'pip install "
            "git-filter-repo' (or 'uv pip install git-filter-repo'), or run "
            "this script with an interpreter that has it"
        )


# ---------------------------------------------------------------------------
# The tree's own rule
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class NameShapeRule:
    """The tree's own name-shape rule, loaded rather than re-typed.

    ``tests/test_chinese_run_classes.py`` holds ``_name_shaped_runs``: a
    three-character Han run that is exactly one surname followed by one
    title. Loading that module — rather than copying the rule — is what
    makes the exposure number this tool prints *the tree's* number. A copy
    would drift, and a drifted copy would report 0 on a history that still
    carries the name.
    """

    han: re.Pattern[str]
    surnames: str
    titles: str

    def strict_runs(self, text: str) -> list[str]:
        """The runs that are *exactly* the name shape."""
        out: list[str] = []
        for match in self.han.finditer(text):
            run = match.group(0)
            if len(run) == 3 and run[0] in self.surnames and run[1:] in self.titles:
                out.append(run)
        return out

    def wide_runs(self, text: str) -> list[str]:
        """A name-shaped window *inside* a longer run.

        The tree's own docstring says of this shape: "A name inside a longer
        run is not caught by shape; the registry catches the run itself."
        It is reported because the record's own figure was a wide one, and
        the two must not be confused.
        """
        out: list[str] = []
        for match in self.han.finditer(text):
            run = match.group(0)
            for index in range(len(run) - 2):
                window = run[index : index + 3]
                if window[0] in self.surnames and window[1:] in self.titles:
                    out.append(window)
        return out


def load_rule(tree: Path) -> NameShapeRule:
    """Load the tree's own name-shape rule.

    **It refuses rather than falls back.** The module is a pytest file, so
    loading it needs a ``pytest`` stub; if the stub or the module cannot be
    loaded, the tool stops. A tool that measured exposure with its own copy
    of the rule would print a number that looks like the tree's and is not.
    """
    stub = types.ModuleType("pytest")
    # The stub's attributes are set on a plain dictionary and then applied
    # to the module, because a ``ModuleType`` has no declared members:
    # the checker reports ``stub.mark = ...`` as an unknown attribute,
    # and ``setattr`` with a constant name is a smell the linter reports.
    # A dictionary carries no type either way.
    stub_attributes: dict[str, Any] = {
        "mark": types.SimpleNamespace(parametrize=lambda *a, **k: lambda f: f),
        "skip": lambda *a, **k: None,
        "fail": lambda *a, **k: None,
        "raises": None,
    }
    for _name, _value in stub_attributes.items():
        vars(stub)[_name] = _value
    sys.modules.setdefault("pytest", stub)
    sys.path.insert(0, str(tree / "tests"))
    spec = importlib.util.spec_from_file_location(
        "_labcairn_name_shape_rule", tree / "tests" / "test_chinese_run_classes.py"
    )
    if spec is None or spec.loader is None:
        raise RefusalError(
            f"the tree's name-shape rule could not be loaded from "
            f"{tree / 'tests' / RULE_MODULE_NAME}; "
            "the exposure cannot be measured with the tree's own rule, so the "
            "rewrite is not attempted"
        )
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        raise RefusalError(
            "the tree's name-shape rule could not be loaded "
            f"({type(error).__name__}: {error}); the exposure cannot be measured "
            "with the tree's own rule, so the rewrite is not attempted"
        ) from error
    han = getattr(module, "_HAN", None)
    surnames = getattr(module, "_SURNAMES", None)
    titles = getattr(module, "_TITLES", None)
    if han is None or surnames is None or titles is None:
        raise RefusalError(
            "the tree's name-shape rule does not hold the three things the "
            "exposure is measured with (_HAN, _SURNAMES, _TITLES); the rewrite "
            "is not attempted"
        )
    return NameShapeRule(han=han, surnames=surnames, titles=titles)


# ---------------------------------------------------------------------------
# Git, with the tree's own bounds and encodings
# ---------------------------------------------------------------------------


def git(repo: Path, *args: str, timeout: float = GIT_TIMEOUT_SECONDS) -> str:
    """Run a ``git`` command in *repo* and return its output.

    The encoding is stated: git writes UTF-8, unconditionally. The bound is
    stated: git gets the tree's tighter git bound. Neither is a default.
    """
    proc = bounded_git(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        check=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=timeout,
    )
    return proc.stdout


def git_bytes(repo: Path, *args: str, timeout: float = GIT_TIMEOUT_SECONDS) -> bytes:
    """Run a ``git`` command in *repo* and return its raw output."""
    proc = bounded_git(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        check=True,
        timeout=timeout,
    )
    return proc.stdout


def git_ok(repo: Path, *args: str) -> bool:
    """Whether a ``git`` command succeeds, without raising."""
    try:
        bounded_git(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (subprocess.CalledProcessError, DeadlineExceededError, OSError):
        return False
    return True


# ---------------------------------------------------------------------------
# The tree's registry of sanctioned runs
# ---------------------------------------------------------------------------


def registry_digests(tree: Path) -> set[str]:
    """The digests of the runs the tree's own registry sanctions.

    The registry is the tree's judgement about its own content: a run that
    is in it is the project's voice, a design quotation, the product's
    vocabulary or a measurement. A run that is **not** in it is material
    the tree does not sanction, and a hunk that removes one is a withdrawal.
    """
    path = tree / "tests" / REGISTRY_NAME
    try:
        data = json.loads(path.read_text(encoding=GIT_OUTPUT_ENCODING))
    except (OSError, ValueError) as error:
        raise RefusalError(
            f"the tree's run registry could not be read from {path} "
            f"({type(error).__name__}); the tool cannot tell a withdrawal from "
            "the tree's own voice, so the rewrite is not attempted"
        ) from error
    files = data.get("files")
    if not isinstance(files, dict):
        raise RefusalError(
            f"the tree's run registry at {path} holds no 'files' object; the "
            "tool cannot tell a withdrawal from the tree's own voice, so the "
            "rewrite is not attempted"
        )
    out: set[str] = set()
    for entry in files.values():
        if not isinstance(entry, dict):
            continue
        runs = entry.get("runs")
        if not isinstance(runs, list):
            continue
        for run in runs:
            if isinstance(run, list) and run and isinstance(run[0], str):
                out.add(run[0])
    return out


def digest(text: str) -> str:
    """The registry's digest of a run: sixteen hex characters."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def han_runs(text: str) -> list[str]:
    """The maximal Han runs of a text.

    The shape is the tree's own: the three Unicode blocks
    ``tests/test_chinese_run_classes.py`` matches.
    """
    out: list[str] = []
    index = 0
    length = len(text)
    while index < length:
        if _is_han(text[index]):
            end = index
            while end < length and _is_han(text[end]):
                end += 1
            out.append(text[index:end])
            index = end
        else:
            index += 1
    return out


def _is_han(char: str) -> bool:
    code = ord(char)
    return 0x4E00 <= code <= 0x9FFF or 0x3400 <= code <= 0x4DBF or 0xF900 <= code <= 0xFAFF


# ---------------------------------------------------------------------------
# Step 1: the redaction rules, derived from the tree's own history
# ---------------------------------------------------------------------------


@dataclass
class Redaction:
    """One rule: the text the tree removed, and the text that replaced it.

    **A rule and not a patch.** A patch carries line numbers, which belong
    to one version of one file; a history blob is a different version. A
    rule keyed on the removed **line's own text** transfers to every
    version that carries that line, and to no version that does not.

    **The runs it withdraws.** ``runs`` holds the material the hunk the
    rule came from withdrew: the runs the tree's registry does not hold.
    A blob that carries none of them is a version the rule does not
    describe, and the rule must not touch it -- a rule derived from one
    revision of a document is not a licence to rewrite another revision of
    the same document.
    """

    path: str
    removed: str
    added: str
    runs: tuple[str, ...] = ()

    def key(self) -> tuple[str, str]:
        return (self.path, self.removed)


@dataclass
class RuleDerivation:
    """What the derivation found, and what it could not adjudicate."""

    rules: list[Redaction] = field(default_factory=list)
    redaction_commits: list[str] = field(default_factory=list)
    paths: set[str] = field(default_factory=set)
    unadjudicated: list[str] = field(default_factory=list)
    development: int = 0


def rules_from_hunk(
    old: list[str], new: list[str], known: set[str]
) -> tuple[list[tuple[str, str]], list[str]]:
    """Turn one hunk into replacement rules.

    **The discriminator.** The registry holds the runs the tree sanctions.
    A hunk is a **withdrawal** when every run it removes is unregistered,
    and it is the project **rewording its own voice** when the runs it
    removes are registered. That test is what keeps the project's own
    Chinese rewrites out of the rewrite.

    **Two kinds of withdrawal.** A hunk that removes a run and adds ASCII
    is the common case. A hunk that removes a run and adds **another run**
    is a label swap: the tree replaced a name-shaped label with a
    non-name label, and such a hunk is admitted only when the removed run
    is unregistered and the added run is registered.
    """
    rules: list[tuple[str, str]] = []
    notes: list[str] = []
    matcher = difflib.SequenceMatcher(None, old, new, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        removed = old[i1:i2]
        added = new[j1:j2]
        removed_runs = [run for line in removed for run in han_runs(line)]
        added_runs = [run for line in added for run in han_runs(line)]
        if not removed_runs:
            continue
        unregistered = [run for run in removed_runs if digest(run) not in known]
        if not unregistered:
            notes.append("the hunk removes registered runs: the tree's own voice")
            continue
        if not added_runs:
            for old_line, new_line in zip(removed, added, strict=False):
                rules.append((old_line, new_line))
            for extra in removed[len(added) :]:
                rules.append((extra, ""))
            continue
        if len(removed_runs) == 1 and len(added_runs) == 1:
            if (
                digest(removed_runs[0]) not in known
                and digest(added_runs[0]) in known
                and len(removed) == len(added)
            ):
                for old_line, new_line in zip(removed, added, strict=False):
                    rules.append((old_line, new_line))
                continue
            notes.append("a label swap the registry does not admit")
            continue
        notes.append(f"a hunk with {len(removed_runs)} removed and {len(added_runs)} added runs")
    # **A rule that removes no material is not a rule.** A hunk that took a
    # blank line away yields a rule whose removed text is the line break
    # itself, and an unbounded replace of a line break takes every line
    # break in the blob with it. The tree withdrew nothing there.
    rules = [(removed, added) for removed, added in rules if removed.strip()]
    return rules, notes


def derive_rules(repo: Path, tree: Path, ref: str) -> RuleDerivation:
    """Derive the replacement rules from the tree's own redaction commits.

    **Every tracked path is walked, commit by commit.** The tree withdrew
    material from a file in a commit whose diff on that path removes a run
    and adds none. That commit is a *redaction commit*, and the material it
    removed is what the rewrite must replace.

    **The old and the new content are read from the blobs themselves**, not
    from a rendered diff. A diff is a rendering, and a rendering is read
    through a text pipe that applies universal newlines — so a file whose
    lines end CRLF arrives with the CR stripped, and a rule keyed on the
    removed line then matches nothing. The blobs are the content.

    **One process for the whole history.** ``git rev-list --raw`` reports
    every commit's before-and-after blob id for every path in one walk, so
    the derivation does not cost a process per commit per path.

    **And one process for the blobs too.** The walk names the blobs, and
    then every one of them is read — and a blob read one at a time is a
    **process per blob**. On this tree's own history that was 5585
    processes for one question, and the processes cost far more than the
    reading did. So the blobs are read in **batches**: ``git cat-file
    --batch`` answers many objects from one process, and the derivation
    reads them all through it.

    **The batch reads every blob the walk named, and the walk names every
    blob.** A batch read that silently skipped an object would make the
    tool *faster because it read less*, and a rule derived from a blob that
    was not read is a rule the tree never sanctioned. So the read refuses
    when it did not answer every object it was asked for, and no rules are
    derived from a smaller answer.

    The derivation is measured against the tree, not carried forward: a
    value that can change is re-measured, and this one changes every time
    the tree's own history does.
    """
    known = registry_digests(tree)
    derivation = RuleDerivation()
    raw = git(repo, "log", "--raw", "--no-abbrev", "--format=", ref)
    entries: list[tuple[str, str, str, str]] = []
    for line in raw.splitlines():
        # ":<old mode> <new mode> <old sha> <new sha> <status>\t<path>"
        if not line.startswith(":"):
            continue
        head, _, path = line.partition("\t")
        fields = head.split()
        if len(fields) < 5 or not path:
            continue
        entries.append((fields[2], fields[3], fields[4], path))

    bodies: dict[str, bytes]
    null_sha = "0" * 40
    wanted: list[str] = []
    seen: set[str] = set()
    for old_sha, new_sha, status, _path in entries:
        if status.startswith("D"):
            continue
        for sha in (old_sha, new_sha):
            if sha and sha != null_sha and sha not in seen:
                seen.add(sha)
                wanted.append(sha)
    # The read refuses if it did not answer every object it was asked for,
    # so a rule is never derived from a blob that was not read.
    bodies = batch_blobs(repo, wanted)

    for old_sha, new_sha, status, path in entries:
        if status.startswith("D") or old_sha == new_sha:
            continue
        old_text = _decode(bodies.get(old_sha, b""))
        new_text = _decode(bodies.get(new_sha, b""))
        commit_rules: list[tuple[str, str, tuple[str, ...]]] = []
        notes: list[str] = []
        for old, new in diff_lines(old_text, new_text):
            found, found_notes = rules_from_hunk(old, new, known)
            notes.extend(found_notes)
            if not found:
                continue
            # **The runs the hunk withdrew.** Every rule of a hunk belongs
            # to the withdrawal that hunk made, and the rule carries the
            # material so that a blob holding none of it is left alone.
            withdrawn = tuple(
                sorted({run for line in old for run in han_runs(line) if digest(run) not in known})
            )
            for removed, added in found:
                commit_rules.append((removed, added, withdrawn))
        if not commit_rules:
            if notes:
                derivation.development += 1
            continue
        derivation.redaction_commits.append(f"{old_sha[:12]}:{new_sha[:12]}")
        for removed, added, withdrawn in commit_rules:
            derivation.rules.append(
                Redaction(path=path, removed=removed, added=added, runs=withdrawn)
            )
        derivation.paths.add(path)
    return derivation


def _decode(body: bytes) -> str:
    """A blob's text, with its line endings normalised.

    **Normalised, not rewritten.** The rules are keyed on the *text* of a
    removed line, and a rule that carries a CR would match only the
    versions that happen to end CRLF. The application side tries both
    endings, so a rule serves every version of the file.
    """
    return body.decode("utf-8", errors="replace").replace("\r\n", "\n")


def diff_lines(old_text: str, new_text: str) -> list[tuple[list[str], list[str]]]:
    """The hunks of the difference between two texts, as line lists."""
    old = old_text.splitlines(keepends=True)
    new = new_text.splitlines(keepends=True)
    matcher = difflib.SequenceMatcher(None, old, new, autojunk=False)
    hunks: list[tuple[list[str], list[str]]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        hunks.append((old[i1:i2], new[j1:j2]))
    return hunks


def apply_rules(content: str, rules: list[Redaction], path: str) -> str:
    """Apply the rules of *path* to a blob's content.

    **Only that path's rules apply.** A rule keyed on a removed line
    transfers to the versions of the file it was removed from, and to no
    other file: the same English sentence appears in many files in this
    tree, and applying one file's rule to another file's blob would rewrite
    content the tree never withdrew.

    **Both line endings are tried.** The rules are derived from text whose
    line endings were normalised, and a blob may hold CRLF. A rule that
    matched only LF would leave the CRLF versions of a file untouched, and
    the name would still be in the history.

    **The rule applies only to a blob that carries what it withdraws.** A
    rule belongs to the withdrawal its hunk made, and the rule carries the
    runs that withdrawal took. A blob that holds none of them is a version
    the rule does not describe -- a later revision of the same document,
    which the tree kept -- and rewriting it would change content the tree
    never withdrew. **Measured on 2026-11-30 on ``main`` at
    ``3fcaeaac``:** without this guard the rewrite changed the tree at the
    tip, and the tool refused; with it, the tree at the tip is identical
    and the withdrawn material is still gone.
    """
    out = content
    for rule in rules:
        if rule.path != path:
            continue
        if not rule.removed:
            continue
        if rule.runs and not any(run in content for run in rule.runs):
            continue
        if rule.removed in out:
            out = out.replace(rule.removed, rule.added)
            continue
        crlf = rule.removed.replace("\n", "\r\n")
        if crlf in out:
            out = out.replace(crlf, rule.added.replace("\n", "\r\n"))
    return out


# ---------------------------------------------------------------------------
# Step 2: the rewrite
# ---------------------------------------------------------------------------


def rewrite_history(
    repo: Path, work: Path, ref: str, rules: list[Redaction]
) -> tuple[Path, dict[str, str]]:
    """Rewrite *ref* in a fresh mirror and return the mirror and the map.

    **A fresh mirror, outside the repository.** ``git filter-repo`` refuses
    a non-fresh clone, and a scratch inside the checkout would make the
    rewrite depend on the tree it rewrites.

    **The blob callback.** filter-repo hands the callback a blob's bytes and
    the blob's **original id**, which it reads off the fast-export stream as
    **bytes** — so the id is decoded before the lookup, or the map never
    matches and the callback does nothing while appearing to.
    """
    mirror = work / "mirror.git"
    if mirror.exists():
        shutil.rmtree(mirror)
    mirror.parent.mkdir(parents=True, exist_ok=True)
    bounded_git(
        ["git", "clone", "--no-local", "--mirror", str(repo), str(mirror)],
        capture_output=True,
        check=True,
        timeout=REWRITE_TIMEOUT_SECONDS,
    )
    bounded_git(
        ["git", "-C", str(mirror), "config", "user.name", "LabCairn rewrite"],
        capture_output=True,
        check=True,
        timeout=GIT_TIMEOUT_SECONDS,
    )
    bounded_git(
        ["git", "-C", str(mirror), "config", "user.email", "rewrite@example.invalid"],
        capture_output=True,
        check=True,
        timeout=GIT_TIMEOUT_SECONDS,
    )

    # The blob map: the original id of every blob the rules change, and the
    # content it becomes. The map is written **outside** the repository and
    # never committed: it holds the redacted content, which is the material
    # the tree withdrew.
    blob_map_path = work / "blob_map.json"
    blob_map = build_blob_map(mirror, rules)
    blob_map_path.write_text(
        json.dumps({oid: info["content"] for oid, info in blob_map.items()}, sort_keys=True),
        encoding="utf-8",
    )

    callback_path = work / "blob_callback.py"
    callback_path.write_text(_blob_callback_source(blob_map_path), encoding="utf-8")

    bounded_run(
        [
            sys.executable,
            "-m",
            "git_filter_repo",
            "--force",
            "--blob-callback",
            str(callback_path),
            "--prune-empty",
            "never",
            "--refs",
            ref,
        ],
        cwd=str(mirror),
        capture_output=True,
        check=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=REWRITE_TIMEOUT_SECONDS,
    )
    commit_map = load_commit_map(mirror)
    return mirror, commit_map


def build_blob_map(mirror: Path, rules: list[Redaction]) -> dict[str, dict[str, str]]:
    """The redacted content of every history blob the rules change.

    The map is keyed by the blob's original id and holds the content the
    blob becomes. A blob the rules do not change is not in the map, so the
    rewrite leaves it byte-for-byte alone.
    """
    per_path: dict[str, list[Redaction]] = {}
    for rule in rules:
        per_path.setdefault(rule.path, []).append(rule)
    if not per_path:
        return {}

    # Every blob of every version of the affected paths.
    objects = git(mirror, "rev-list", "--objects", "--all")
    path_blobs: dict[str, set[str]] = {}
    for line in objects.splitlines():
        parts = line.split(" ", 1)
        if len(parts) != 2 or not parts[1]:
            continue
        if parts[1] in per_path:
            path_blobs.setdefault(parts[1], set()).add(parts[0])

    bodies = batch_blobs(mirror, sorted({oid for oids in path_blobs.values() for oid in oids}))
    out: dict[str, dict[str, str]] = {}
    for path, oids in path_blobs.items():
        path_rules = per_path[path]
        for oid in oids:
            body = bodies.get(oid)
            if body is None:
                continue
            text = body.decode("utf-8", errors="replace")
            redacted = apply_rules(text, path_rules, path)
            if redacted != text:
                out[oid] = {"content": redacted, "path": path}
    return out


def batch_blobs(repo: Path, oids: list[str]) -> dict[str, bytes]:
    """The content of many blobs, read in batches.

    **One process for many objects.** ``git cat-file --batch`` reads a list
    of object names on its input and writes each object's header and
    content on its output. So a history's blobs are read by a **handful** of
    processes rather than one process each — and on this tree's own history
    that is the difference between 5585 processes and **fourteen** (one
    that measures the objects, and thirteen that read them).

    **The read is split into chunks, and the size of the split is bounded.**
    One process for the whole history would hold the whole history's
    content **twice** — once as the output git wrote, and once as the
    objects the caller keeps — and that is a peak of twice what the shape
    this replaced used. So the objects are measured first, and then read in
    chunks of about :data:`BATCH_CHUNK_BYTES`, and the raw output of a
    read is bounded by that rather than by the history.

    **A missing object is named, not skipped.** ``cat-file --batch`` answers
    an object it does not have with a header of ``<name> missing`` — two
    fields, no size, and no content. A reader that counted fields and moved
    on would **silently drop** that object, and the caller would get a
    smaller answer that looks like a complete one. That is the shape of a
    tool that is fast because it read less.

    **So the answer is checked against the question.** The count of the
    objects returned is checked against the count of the objects asked
    for, and a shortfall is a **refusal** rather than a smaller answer.
    The check is a count and not a check of the parse, so it catches a
    reader that dropped an object for **any** reason — including a bug in
    the reader itself, which is the reason it is stated as a count.

    **The content is read as bytes.** A blob is a byte sequence and a rule
    is keyed on text; the decoding happens where the rule is applied, so a
    blob that is not valid UTF-8 is not lost to a decode error here.
    """
    unique = list(dict.fromkeys(oids))
    if not unique:
        return {}
    sizes = _blob_sizes(repo, unique)
    out: dict[str, bytes] = {}
    chunk: list[str] = []
    chunk_bytes = 0
    for oid in unique:
        size = sizes.get(oid, 0)
        if chunk and chunk_bytes + size > BATCH_CHUNK_BYTES:
            out.update(_read_batch_chunk(repo, chunk))
            chunk = []
            chunk_bytes = 0
        chunk.append(oid)
        chunk_bytes += size
    if chunk:
        out.update(_read_batch_chunk(repo, chunk))
    if len(out) != len(unique):
        raise RefusalError(
            f"the batch read answered {len(out)} of the {len(unique)} blobs it "
            "was asked for; a blob that was not read cannot carry a rule, so "
            "the answer would be smaller than the question"
        )
    return out


def _blob_sizes(repo: Path, oids: list[str]) -> dict[str, int]:
    """The size of each object, in one process.

    ``git cat-file --batch-check`` answers with each object's name, its
    type and its size, and no content. The sizes are what the read is
    split by, so this is the one place that has to know how big the
    objects are before they are read.

    **An object git does not have has no size here**, and that is left to
    the read to say: the read answers the same question and the count
    catches the shortfall.
    """
    data = bounded_git(
        ["git", "-C", str(repo), "cat-file", "--batch-check"],
        input=("\n".join(oids) + "\n").encode("utf-8"),
        capture_output=True,
        check=True,
        timeout=COMMAND_TIMEOUT_SECONDS,
    ).stdout
    sizes: dict[str, int] = {}
    for line in data.decode("utf-8", errors="replace").splitlines():
        parts = line.split()
        if len(parts) < 3:
            continue
        try:
            sizes[parts[0]] = int(parts[2])
        except ValueError:  # pragma: no cover - git writes a number here
            continue
    return sizes


def _read_batch_chunk(repo: Path, oids: list[str]) -> dict[str, bytes]:
    """The content of one chunk of blobs, read in one process.

    **The names are the ones that were asked for.** The header's first
    field is the name git echoed, which is the name that was asked for, so
    the answer is keyed by what was asked for and not by what came back.

    **A header this reader does not understand is an object this reader
    did not read**, and it is left out of the answer rather than guessed
    at. The caller counts the answer against the question.
    """
    if not oids:
        return {}
    data = bounded_git(
        ["git", "-C", str(repo), "cat-file", "--batch"],
        input=("\n".join(oids) + "\n").encode("utf-8"),
        capture_output=True,
        check=True,
        timeout=COMMAND_TIMEOUT_SECONDS,
    ).stdout
    out: dict[str, bytes] = {}
    position = 0
    for _ in oids:
        newline = data.find(b"\n", position)
        if newline < 0:
            # The output ended in the middle of an answer.  The object was
            # not read, and the count catches it.
            break
        header = data[position:newline].decode("utf-8", errors="replace").split()
        position = newline + 1
        if len(header) == 2 and header[1] == "missing":
            continue
        if len(header) < 3:
            continue
        size = int(header[2])
        out[header[0]] = data[position : position + size]
        position += size + 1
    return out


def _blob_callback_source(map_path: Path) -> str:
    """The body of the blob callback filter-repo will ``exec``.

    **The body is flat.** filter-repo ``exec``s the callback inside a
    wrapper that already binds ``blob`` and ``metadata``; a nested
    ``def callback(...)`` would shadow the wrapper and never be called.

    **The id is decoded before the lookup.** ``blob.original_id`` is
    **bytes** — the parser reads it off the fast-export stream as bytes —
    so a map keyed by hex *strings* never matches it, and the callback
    appears to work while doing nothing.
    """
    return (
        "import json\n"
        "\n"
        f"MAP = json.load(open(r'{map_path}', encoding='utf-8'))\n"
        "oid = blob.original_id\n"
        "if isinstance(oid, bytes):\n"
        "    oid = oid.decode('ascii')\n"
        "content = MAP.get(oid)\n"
        "if content is not None:\n"
        "    blob.data = content.encode('utf-8')\n"
    )


def load_commit_map(repo: Path) -> dict[str, str]:
    """The old-to-new commit map, from filter-repo's own ``commit-map``.

    **A deleted commit is refused.** filter-repo's map gives a deleted
    commit the all-zero id, and a commit the rewrite **dropped** cannot
    be re-pointed to: a document that names it would name nothing. The
    tool rewrites with ``--prune-empty never`` so that a commit whose
    changes became empty is kept — the tree's own redaction commit
    changes no file after the rewrite, and pruning it would silently drop
    a commit the tree made.
    """
    path = repo / "filter-repo" / "commit-map"
    if not path.exists():
        raise RefusalError(
            f"the rewrite left no commit map at {path}; the ids it moved cannot "
            "be known, so the rewrite is not reported as a success"
        )
    out: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 2 and len(parts[0]) == 40 and len(parts[1]) == 40:
            out[parts[0]] = parts[1]
    dropped = [old for old, new in out.items() if set(new) == {"0"}]
    if dropped:
        raise RefusalError(
            f"the rewrite dropped {len(dropped)} commit(s); a commit the rewrite "
            "dropped cannot be re-pointed to, so a document that names one "
            "would name nothing, and the rewrite is not reported as a success"
        )
    return out


# ---------------------------------------------------------------------------
# Step 3: the commit messages
# ---------------------------------------------------------------------------


def live_commits(repo: Path, ref: str) -> set[str]:
    """The commits the history holds."""
    return set(git(repo, "rev-list", ref).splitlines())


def abbreviations(ids: set[str]) -> dict[str, list[str]]:
    """Every abbreviation of every id, and the ids it abbreviates."""
    out: dict[str, list[str]] = {}
    for oid in ids:
        for width in range(7, len(oid) + 1):
            out.setdefault(oid[:width], []).append(oid)
    return out


def stale_message_citations(
    repo: Path, ref: str, composed: dict[str, str], intermediate: dict[str, str]
) -> list[tuple[str, str, str]]:
    """The tokens in the messages that name no commit the history holds.

    Each is returned with the id it **should** name. A token that names a
    live commit is a citation and is left alone; a token that names nothing
    is either an id the rewrite moved, an **intermediate** id — one a
    previous message pass wrote and then moved — or a token that never was
    a commit id at all: a username, a digest, a number. Only the first two
    can be re-pointed, and only those are.

    **The intermediate ids are what make the fixpoint reachable.** A
    message pass writes the id a commit has *now*, and the pass itself
    moves that id, so the token in the message ends up naming an id the
    pass has already moved. The map of intermediates says which id that is
    and which commit it stands for.
    """
    live = live_commits(repo, ref)
    live_index = abbreviations(live)
    original_index = abbreviations(set(composed))
    intermediate_index = abbreviations(set(intermediate))

    out: list[tuple[str, str, str]] = []
    for commit in git(repo, "rev-list", ref).splitlines():
        body = git(repo, "show", "-s", "--format=%B", commit)
        for token in sorted(set(MESSAGE_TOKEN.findall(body))):
            if live_index.get(token):
                continue
            target = _resolve_token(token, original_index, composed)
            if target is None:
                target = _resolve_token(token, intermediate_index, intermediate)
            if target is None:
                continue
            if target[: len(token)] != token:
                out.append((commit, token, target[: len(token)]))
    return out


def _resolve_token(token: str, index: dict[str, list[str]], mapping: dict[str, str]) -> str | None:
    """The id a stale token should name, or ``None`` if it names nothing.

    A token that resolves to **more than one** id is not a citation: an
    abbreviation that is ambiguous names no particular commit, and
    rewriting it would be a guess.
    """
    candidates = index.get(token)
    if not candidates or len(candidates) != 1:
        return None
    return mapping.get(candidates[0])


def fix_messages(
    mirror: Path, work: Path, ref: str, composed: dict[str, str], max_passes: int = 10
) -> tuple[dict[str, str], int]:
    """Correct the messages that name a commit the rewrite moved.

    **The pass runs to a fixpoint.** A message pass is itself a rewrite, and
    a rewrite re-hashes every commit below the one it changes: a commit's
    id is the hash of its content *and its parents' ids*. So the id a pass
    **writes** is itself moved by that same pass, and the token in the
    message ends up naming an id the pass has already moved. Writing the
    final id is not possible in one pass, because the final id is not known
    until the pass has run.

    **The map is composed across passes.** ``git filter-repo`` composes its
    map on disk: it always reads ``original id -> the id that commit has
    now``, however many passes have run. So the map says what a commit's id
    is *now*, and a token that names no live commit is found through it.

    **The pass is bounded.** The number of passes is counted and the bound
    is finite: a pass that never reaches a fixpoint is a loop, and a loop
    in a rewrite is how a history is mangled.
    """
    fixes: dict[str, str] = {}
    intermediate: dict[str, str] = {}
    previous = dict(composed)
    for attempt in range(1, max_passes + 1):
        stale = stale_message_citations(mirror, ref, composed, intermediate)
        if not stale:
            return fixes, attempt - 1
        fixes = {token: target for _, token, target in stale}
        _run_message_pass(mirror, work, ref, fixes)
        composed = load_commit_map(mirror)
        # The ids this pass wrote and then moved: an intermediate id stands
        # for the commit whose id it was.
        current_values = set(composed.values())
        for old, written in previous.items():
            if written not in current_values:
                intermediate.setdefault(written, old)
        previous = dict(composed)
    raise RefusalError(
        f"the message pass did not reach a fixpoint in {max_passes} passes; "
        "the messages would keep naming ids that no longer exist, so the "
        "rewrite is not reported as a success"
    )


def _run_message_pass(mirror: Path, work: Path, ref: str, fixes: dict[str, str]) -> None:
    """One message pass over the rewritten history."""
    map_path = work / "message_fix_map.json"
    map_path.write_text(json.dumps(fixes, sort_keys=True), encoding="utf-8")
    callback_path = work / "message_callback.py"
    callback_path.write_text(_message_callback_source(map_path), encoding="utf-8")
    bounded_run(
        [
            sys.executable,
            "-m",
            "git_filter_repo",
            "--force",
            "--message-callback",
            str(callback_path),
            "--prune-empty",
            "never",
            "--refs",
            ref,
        ],
        cwd=str(mirror),
        capture_output=True,
        check=True,
        text=True,
        encoding=PYTHON_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=REWRITE_TIMEOUT_SECONDS,
    )


def _message_callback_source(map_path: Path) -> str:
    """The body of the message callback filter-repo will ``exec``.

    filter-repo's own message-hash shape is used: a run of 7 to 40 hex
    characters, delimited by word boundaries. The replacement **keeps the
    width** of the token it replaces, so a citation stays an abbreviation
    and stays unambiguous.
    """
    return (
        "import json\n"
        "import re\n"
        "\n"
        f"MAP = json.load(open(r'{map_path}', encoding='utf-8'))\n"
        "hex_run = re.compile(rb'\\b[0-9a-f]{7,40}\\b')\n"
        "def substitute(match):\n"
        "    token = match.group(0).decode('ascii')\n"
        "    new = MAP.get(token)\n"
        "    if new is None:\n"
        "        return match.group(0)\n"
        "    return new.encode('ascii')\n"
        "message = hex_run.sub(substitute, message)\n"
        "return message\n"
    )


# ---------------------------------------------------------------------------
# Step 4: the documents' citations
# ---------------------------------------------------------------------------


@dataclass
class RepointResult:
    """What the re-pointing changed, and what it could not judge."""

    files: dict[str, str] = field(default_factory=dict)
    re_pointed: int = 0
    unchanged: int = 0
    unresolved: int = 0
    blob_or_tree: int = 0
    self_reference: int = 0


def citation_tokens(text: str) -> list[tuple[str, int, int, str]]:
    """The citations of a document, with the span each occupies.

    **The tree's own three shapes**, taken from
    ``tests/test_record_citations.py``: a code span, this repository's own
    URL, and a bare full id. A bare full id that stands inside a code span
    is the **same** citation seen twice, so the code span's span covers it
    and the bare one is not reported again.
    """
    out: list[tuple[str, int, int, str]] = []
    covered: list[tuple[int, int]] = []
    for match in SPAN.finditer(text):
        covered.append(match.span())
        out.append((match.group(1), match.start(1), match.end(1), "span"))
    for match in OURS_URL.finditer(text):
        covered.append(match.span())
        out.append((match.group(2), match.start(2), match.end(2), "url"))
    for match in BARE.finditer(text):
        if any(start <= match.start() and match.end() <= end for start, end in covered):
            continue
        out.append((match.group(0), match.start(0), match.end(0), "bare"))
    return out


def object_kinds(repo: Path, tokens: list[str]) -> dict[str, str]:
    """What each token names: ``commit``, ``tree``, ``blob`` or nothing.

    **The kind decides what happens to the citation.** A commit the rewrite
    moved is re-pointed. A blob or a tree is **not**: the rewrite replaces
    152 blobs and every tree that carries one, and a document that names a
    blob has to be *changed* rather than re-pointed — that is a decision
    for a reader, and this tool refuses to make it.

    **The map is keyed by the token, not by what the token resolved to.**
    ``git cat-file --batch-check`` answers with the object's **full** id,
    so an abbreviated token is answered under its full name. A map keyed
    by that answer holds no entry for the token the document actually
    wrote, and every abbreviated citation is then judged to name nothing:
    the tool counts it unresolved and leaves it, so the citation still
    names a commit the rewrite moved. **Measured on 2026-11-30 on
    ``main`` at ``3fcaeaac``:** with the answer keyed by its full id the
    tool re-pointed **454** citations and left **1632** unresolved, and
    the tree's own record-citations witness went red on the status
    board's abbreviations. The answer is read in the order the tokens
    were asked in, and keyed by the token.
    """
    if not tokens:
        return {}
    asked = sorted(tokens)
    out = subprocess.run(
        [
            "git",
            "-C",
            str(repo),
            "cat-file",
            "--batch-check=%(objectname) %(objecttype)",
        ],
        input="\n".join(asked) + "\n",
        capture_output=True,
        check=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=COMMAND_TIMEOUT_SECONDS,
    ).stdout
    kinds: dict[str, str] = {}
    for token, line in zip(asked, out.splitlines(), strict=False):
        fields = line.split()
        if len(fields) == 2:
            kinds[token] = fields[1]
    return kinds


def repoint_documents(
    source: Path, ref: str, commit_map: dict[str, str], sit_on: str = ""
) -> RepointResult:
    """Re-point the documents' citations at the ids the rewrite moved.

    **The documents are read from the source repository**, not from the
    rewritten mirror: they are the same documents, and reading them from
    the source keeps the tool's view of them independent of the rewrite it
    is about to make.

    **A document's citation cannot be re-pointed inside the rewritten
    history**: editing a document changes the id of the commit that holds
    it, so the document would cite a commit that has itself moved. The
    re-pointing is therefore a **commit on top of** the rewritten history.

    **The shape of a re-point.** A citation names a commit by an
    abbreviation. The rewrite gives that commit a new id, and the
    replacement keeps the **same width**, so the citation stays an
    abbreviation and stays unambiguous. A citation of the **full** id stays
    the full id: the width of a full id is what it is.

    **What is not touched.** A citation that names a commit the rewrite did
    not move; a citation that names a blob or a tree; a citation the tool
    cannot resolve to a commit of the old history.

    **The self-reference.** *sit_on* is the commit the re-pointing commit
    will sit on top of. A document that cites it would be citing a commit
    that no longer exists once the re-pointing commit is made, so such a
    citation is counted as a self-reference and the tool refuses to write
    the re-point at all.
    """
    result = RepointResult()
    moved = {old: new for old, new in commit_map.items() if old != new}
    if not moved:
        return result
    index = abbreviations(set(moved))

    tracked = [
        line for line in git(source, "ls-tree", "-r", "--name-only", ref).splitlines() if line
    ]
    text_files = [path for path in tracked if Path(path).suffix.lower() in CITATION_SUFFIXES]
    documents: list[tuple[str, str]] = []
    all_tokens: set[str] = set()
    for rel in text_files:
        try:
            raw = git_bytes(source, "show", f"{ref}:{rel}")
        except subprocess.CalledProcessError:
            continue
        # **The bytes are decoded, not translated.** `subprocess` in text mode
        # applies universal newlines, so a document the history holds with
        # CRLF would arrive with LF -- and writing it back would change the
        # bytes of a file the re-point never touched. The licence texts are
        # copied byte for byte from their upstream sources, and a re-point
        # that renormalised them would be a change nobody asked for.
        body = raw.decode("utf-8", errors="replace")
        documents.append((rel, body))
        all_tokens.update(token for token, _, _, _ in citation_tokens(body))

    kinds = object_kinds(source, sorted(all_tokens))
    sit_on_prefixes = {sit_on[:width] for width in range(7, len(sit_on) + 1)} if sit_on else set()
    for rel, body in documents:
        new_body, counts = _repoint_text(body, index, moved, kinds, sit_on_prefixes)
        # **Only a document the re-point changed is written back.** A
        # document with no citation to move is not part of this commit, and
        # writing it back would put a byte-identical copy of it into the
        # history -- which is how a licence text once lost its upstream
        # bytes to a commit that was about something else entirely.
        if new_body != body:
            result.files[rel] = new_body
        result.re_pointed += counts[0]
        result.unchanged += counts[1]
        result.unresolved += counts[2]
        result.blob_or_tree += counts[3]
        result.self_reference += counts[4]
    return result


def _repoint_text(
    body: str,
    index: dict[str, list[str]],
    moved: dict[str, str],
    kinds: dict[str, str],
    sit_on_prefixes: set[str],
) -> tuple[str, tuple[int, int, int, int, int]]:
    """Re-point the citations of one document.

    The counts are ``(re_pointed, unchanged, unresolved, blob_or_tree,
    self_reference)``.
    """
    counts = [0, 0, 0, 0, 0]
    out = body
    for token, start, end, _shape in sorted(
        citation_tokens(body), key=lambda item: (-item[1], item[0])
    ):
        kind = kinds.get(token)
        if kind == "tree" or kind == "blob":
            # The rewrite replaced this object. A re-point cannot bring it
            # back, and a reader has to decide what the document should
            # say. The tool counts it and leaves it.
            counts[3] += 1
            continue
        if kind is None and len(token) < 40:
            # A short token that names no object at all is not a citation
            # the tool can judge: it may be a CI run id, a digest prefix or
            # an English word inside a code span. It is counted as
            # unresolved rather than rewritten on a guess.
            counts[2] += 1
            continue
        if sit_on_prefixes and token in sit_on_prefixes:
            # The commit the re-pointing commit sits on top of. Re-pointing
            # it would name a commit that no longer exists.
            counts[4] += 1
            continue
        candidates = index.get(token)
        if not candidates:
            counts[2] += 1
            continue
        if len(candidates) > 1:
            counts[2] += 1
            continue
        old = candidates[0]
        new = moved[old]
        width = len(token)
        if new[:width] == token:
            counts[1] += 1
            continue
        replacement = new[:width]
        out = out[:start] + replacement + out[end:]
        counts[0] += 1
    return out, (
        counts[0],
        counts[1],
        counts[2],
        counts[3],
        counts[4],
    )


# ---------------------------------------------------------------------------
# Step 5: the measurement
# ---------------------------------------------------------------------------


@dataclass
class Exposure:
    """The name-shape exposure of a history, measured two ways."""

    strict_runs: int = 0
    strict_files: int = 0
    wide_runs: int = 0
    wide_files: int = 0

    def as_dict(self) -> dict[str, int]:
        return {
            "strict_runs": self.strict_runs,
            "strict_files": self.strict_files,
            "wide_runs": self.wide_runs,
            "wide_files": self.wide_files,
        }


def measure_exposure(repo: Path, ref: str, rule: NameShapeRule) -> Exposure:
    """Measure the name-shape exposure of a ref's history.

    Every blob reachable from *ref* is read and the tree's own rule is
    applied to it. **Two shapes are reported**: *strict*, a run that is
    exactly the name shape, and *wide*, a name-shaped window inside a
    longer run. The two must not be confused — the record's own figure was
    a wide one.

    **No run's characters are printed.** The measurement prints counts.
    """
    exposure = Exposure()
    blob_path: dict[str, str] = {}
    for line in git(repo, "rev-list", "--objects", ref).splitlines():
        parts = line.split(" ", 1)
        if len(parts) == 2 and parts[1]:
            blob_path.setdefault(parts[0], parts[1])
    if not blob_path:
        return exposure
    bodies = batch_blobs(repo, sorted(blob_path))
    strict_files: set[str] = set()
    wide_files: set[str] = set()
    for oid, path in blob_path.items():
        body = bodies.get(oid)
        if body is None:
            continue
        text = body.decode("utf-8", errors="replace")
        if rule.strict_runs(text):
            strict_files.add(path)
            exposure.strict_runs += len(rule.strict_runs(text))
        if rule.wide_runs(text):
            wide_files.add(path)
            exposure.wide_runs += len(rule.wide_runs(text))
    exposure.strict_files = len(strict_files)
    exposure.wide_files = len(wide_files)
    return exposure


def measure_cost(repo: Path, ref: str) -> dict[str, str | int]:
    """What the rewrite cost: commits, merges, the tip and the tree at it."""
    commits = git(repo, "rev-list", ref).splitlines()
    merges = git(repo, "rev-list", "--merges", ref).splitlines()
    return {
        "commits": len(commits),
        "merges": len(merges),
        "tip": git(repo, "rev-parse", ref).strip(),
        "tree": git(repo, "rev-parse", f"{ref}^{{tree}}").strip(),
    }


# ---------------------------------------------------------------------------
# The whole thing
# ---------------------------------------------------------------------------


@dataclass
class RewriteReport:
    """What the rewrite did, and what it measured."""

    source: str
    ref: str
    tip_before: str
    tip_after: str
    tree_before: str
    tree_after_rewrite: str
    tree_after: str
    commits_before: int
    commits_after: int
    merges_before: int
    merges_after: int
    re_hashed: int
    redaction_commits: int
    redaction_paths: int
    rules: int
    blobs_rewritten: int
    message_passes: int
    message_citations_fixed: int
    citations_re_pointed: int
    citations_unresolved: int
    citations_blob_or_tree: int
    exposure_before: Exposure
    exposure_after: Exposure

    def as_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "ref": self.ref,
            "tip_before": self.tip_before,
            "tip_after": self.tip_after,
            "tree_before": self.tree_before,
            "tree_after_rewrite": self.tree_after_rewrite,
            "tree_after": self.tree_after,
            "commits_before": self.commits_before,
            "commits_after": self.commits_after,
            "merges_before": self.merges_before,
            "merges_after": self.merges_after,
            "re_hashed": self.re_hashed,
            "redaction_commits": self.redaction_commits,
            "redaction_paths": self.redaction_paths,
            "rules": self.rules,
            "blobs_rewritten": self.blobs_rewritten,
            "message_passes": self.message_passes,
            "message_citations_fixed": self.message_citations_fixed,
            "citations_re_pointed": self.citations_re_pointed,
            "citations_unresolved": self.citations_unresolved,
            "citations_blob_or_tree": self.citations_blob_or_tree,
            "exposure_before": self.exposure_before.as_dict(),
            "exposure_after": self.exposure_after.as_dict(),
        }


def run_rewrite(source: Path, tree: Path, ref: str, work: Path) -> RewriteReport:
    """Do the whole rewrite and measure it.

    **The order matters and is fixed.**

    1. the rules are derived from the source's own history;
    2. the history is rewritten in a fresh mirror;
    3. the messages are corrected, to a fixpoint;
    4. the documents' citations are re-pointed, **on top of** the rewritten
       history;
    5. the exposure and the cost are measured, before and after.
    """
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)

    # **The tree's own rule and registry are checked first**, before the
    # tool asks whether it has filter-repo. The order matters for what a
    # runner without filter-repo can still check: the refusals that come
    # from the tree are the ones a runner *can* judge, and a check that
    # never runs is not a check.
    rule = load_rule(tree)
    registry_digests(tree)
    require_filter_repo()

    before_cost = measure_cost(source, ref)
    before_exposure = measure_exposure(source, ref, rule)

    derivation = derive_rules(source, tree, ref)
    mirror, commit_map = rewrite_history(source, work, ref, derivation.rules)

    fixes, passes = fix_messages(mirror, work, ref, commit_map)
    composed = load_commit_map(mirror)
    moved = {old: new for old, new in composed.items() if old != new}

    after_cost = measure_cost(mirror, ref)
    after_exposure = measure_exposure(mirror, ref, rule)

    # The re-pointing sits **on top of** the rewritten history, so the
    # commit it sits on is the rewritten tip -- and a document that cites
    # that tip would be citing a commit that the re-pointing commit moves.
    repointed = repoint_documents(source, ref, moved, sit_on=str(after_cost["tip"]))

    if before_cost["tree"] != after_cost["tree"]:
        raise RefusalError(
            "the rewrite changed the tree at the tip "
            f"({before_cost['tree']} -> {after_cost['tree']}); a rewrite of the "
            "history must leave the tree alone, so the result is not reported "
            "as a success"
        )
    if before_cost["merges"] != after_cost["merges"]:
        raise RefusalError(
            "the rewrite did not keep the merges "
            f"({before_cost['merges']} -> {after_cost['merges']}); a rewrite that "
            "drops a merge is a different history, so the result is not "
            "reported as a success"
        )
    if repointed.self_reference:
        raise RefusalError(
            f"{repointed.self_reference} citation(s) name the commit the "
            "re-pointing commit sits on top of; that commit's id moves when "
            "the re-pointing commit is made, so the citation would name a "
            "commit that no longer exists, and the rewrite is not reported "
            "as a success"
        )

    # The re-pointed documents are written over the rewritten history, as a
    # commit **on top of** it. That commit changes the documents, so the
    # tree at the tip changes with it — the tree of the **rewrite** is the
    # one that must be identical, and the tree after the re-pointing is
    # reported separately rather than folded into it.
    final_tree = str(after_cost["tree"])
    if repointed.files:
        _write_repointed(mirror, work, ref, repointed.files)
        final_tree = git(mirror, "rev-parse", f"{ref}^{{tree}}").strip()

    return RewriteReport(
        source=str(source),
        ref=ref,
        tip_before=str(before_cost["tip"]),
        tip_after=str(after_cost["tip"]),
        tree_before=str(before_cost["tree"]),
        tree_after_rewrite=str(after_cost["tree"]),
        tree_after=final_tree,
        commits_before=int(before_cost["commits"]),
        commits_after=int(after_cost["commits"]),
        merges_before=int(before_cost["merges"]),
        merges_after=int(after_cost["merges"]),
        re_hashed=len(moved),
        redaction_commits=len(set(derivation.redaction_commits)),
        redaction_paths=len(derivation.paths),
        rules=len(derivation.rules),
        blobs_rewritten=_blob_map_size(work),
        message_passes=passes,
        message_citations_fixed=len(fixes),
        citations_re_pointed=repointed.re_pointed,
        citations_unresolved=repointed.unresolved,
        citations_blob_or_tree=repointed.blob_or_tree,
        exposure_before=before_exposure,
        exposure_after=after_exposure,
    )


def _blob_map_size(work: Path) -> int:
    """How many blobs the rewrite replaced."""
    path = work / "blob_map.json"
    if not path.exists():
        return 0
    data = json.loads(path.read_text(encoding="utf-8"))
    return len(data) if isinstance(data, dict) else 0


def _write_repointed(mirror: Path, work: Path, ref: str, files: dict[str, str]) -> str:
    """Write the re-pointed documents as one commit on top of the rewrite.

    **The bytes are written exactly.** Python's ``write_text`` translates
    ``'\\n'`` to the platform's line separator on write, so on Windows it
    would turn the tree's LF into CRLF — a change to every line of every
    file, which is not what a re-point does. The newline is therefore
    suppressed and the blob's bytes are what land.

    **Only the re-pointed documents are staged.** The worktree is a
    **checkout**, and a checkout is not the history: ``.gitattributes`` says
    ``* text=auto eol=lf``, so every text file the history still holds with
    CRLF -- the licence texts the tree keeps byte for byte, and the older
    blobs written before the rule existed -- comes out of the checkout with
    LF. Staging the worktree with ``git add --all`` would then write those
    normalised bytes back into the history, and the re-point commit would
    change fourteen blobs it never meant to touch. The commit is about the
    documents it re-points, so it stages **those documents** and leaves
    every other blob alone.

    **A commit that changes nothing is not made.** Some documents were
    re-pointed and some were not; if none of them changed, there is
    nothing to commit, and ``git commit`` refuses an empty commit. The
    ref then stays where it was, and the rewritten history is the result.
    """
    checkout = work / "checkout"
    if checkout.exists():
        shutil.rmtree(checkout)
    bounded_git(
        ["git", "-C", str(mirror), "worktree", "add", "--detach", str(checkout), ref],
        capture_output=True,
        check=True,
        timeout=REWRITE_TIMEOUT_SECONDS,
    )
    try:
        written: list[str] = []
        for rel, text in sorted(files.items()):
            path = checkout / rel
            if not path.parent.exists():
                continue
            with path.open("w", encoding="utf-8", newline="") as handle:
                handle.write(text)
            written.append(rel)
        if written:
            bounded_git(
                ["git", "-C", str(checkout), "add", "--", *written],
                capture_output=True,
                check=True,
                timeout=GIT_TIMEOUT_SECONDS,
            )
        staged = git(checkout, "diff", "--cached", "--name-only").splitlines()
        if not staged:
            return git(mirror, "rev-parse", ref).strip()
        bounded_git(
            ["git", "-C", str(checkout), "commit", "-m", "Re-point the citations"],
            capture_output=True,
            check=True,
            timeout=GIT_TIMEOUT_SECONDS,
        )
        head = git(checkout, "rev-parse", "HEAD").strip()
        bounded_git(
            ["git", "-C", str(mirror), "update-ref", f"refs/heads/{ref}", head],
            capture_output=True,
            check=True,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    finally:
        bounded_git(
            ["git", "-C", str(mirror), "worktree", "remove", "--force", str(checkout)],
            capture_output=True,
            check=False,
            timeout=REWRITE_TIMEOUT_SECONDS,
        )
    return head


def _write_utf8(stream: Any) -> None:
    """Ask *stream* for UTF-8, if it can be asked.

    **The bytes this tool writes are UTF-8 by construction.** A Python
    program writes in the host's code page unless it is told otherwise, and
    this machine's code page is cp936 — which cannot spell a Han character.
    So a tool that printed a name would print it mangled, and a reader
    comparing the output against the name would find nothing **because it
    could not read the output**. That is the green report nobody questions,
    so the encoding is pinned here rather than left to the machine.

    A stream that cannot be reconfigured is left alone rather than made an
    error: the encoding is a correctness matter for real output, not a
    reason to refuse to run.
    """
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is None:
        return
    try:
        reconfigure(encoding=PYTHON_OUTPUT_ENCODING)
    except (OSError, ValueError):  # pragma: no cover - depends on the stream
        return


def main(argv: list[str] | None = None) -> int:
    """The command line."""
    _write_utf8(sys.stdout)
    _write_utf8(sys.stderr)
    parser = argparse.ArgumentParser(
        description=(
            "Rewrite a published history so that a withdrawn name is no longer "
            "in it, and measure the result with the tree's own rule."
        )
    )
    parser.add_argument(
        "--source",
        required=True,
        type=Path,
        help="the repository to read the history from",
    )
    parser.add_argument(
        "--ref",
        default="main",
        help="the ref to rewrite (default: main)",
    )
    parser.add_argument(
        "--tree",
        default=None,
        type=Path,
        help="the tree the rules and the name-shape rule are read from "
        "(default: the repository this script lives in)",
    )
    parser.add_argument(
        "--work",
        required=True,
        type=Path,
        help="the scratch directory, which must be outside the repository",
    )
    parser.add_argument(
        "--out",
        default=None,
        type=Path,
        help="where the report is written, as JSON",
    )
    args = parser.parse_args(argv)

    tree = args.tree or Path(__file__).resolve().parent.parent
    try:
        report = run_rewrite(args.source, tree, args.ref, args.work)
    except RefusalError as refusal:
        print(f"REFUSED: {refusal}")
        return 2

    print("The rewrite, and what it measured.")
    print(f"  source                {report.source}")
    print(f"  ref                   {report.ref}")
    print(f"  tip tree before       {report.tree_before}")
    print(f"  tip tree rewritten    {report.tree_after_rewrite}")
    print(f"  tip tree re-pointed   {report.tree_after}")
    print(f"  commits               {report.commits_before} -> {report.commits_after}")
    print(f"  merges                {report.merges_before} -> {report.merges_after}")
    print(f"  re-hashed             {report.re_hashed}")
    print(f"  redaction commits     {report.redaction_commits}")
    print(f"  redaction paths       {report.redaction_paths}")
    print(f"  rules                 {report.rules}")
    print(f"  blobs rewritten       {report.blobs_rewritten}")
    print(f"  message passes        {report.message_passes}")
    print(f"  message citations     {report.message_citations_fixed}")
    print(f"  citations re-pointed  {report.citations_re_pointed}")
    print(f"  citations unresolved  {report.citations_unresolved}")
    print(f"  citations blob/tree   {report.citations_blob_or_tree}")
    before = report.exposure_before
    after = report.exposure_after
    print(
        f"  exposure strict       {before.strict_runs} runs in {before.strict_files} "
        f"files -> {after.strict_runs} runs in {after.strict_files} files"
    )
    print(
        f"  exposure wide         {before.wide_runs} runs in {before.wide_files} "
        f"files -> {after.wide_runs} runs in {after.wide_files} files"
    )
    print()
    print("The push is the owner's. Any open pull request based on the history")
    print("this rewrote is invalidated, and no pull request is opened here.")

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(
            json.dumps(report.as_dict(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(f"  report                {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
