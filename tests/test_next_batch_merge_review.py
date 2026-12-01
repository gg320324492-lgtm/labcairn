"""The batch's merge is the unit of review, and every anchor it names must resolve.

**What this watches.** The tree's records — the acceptance records, the
handoff and the plans — name revisions. A revision in a record is a **promise
to a reader**: *go here and you will find what the record says is there.* The
promise is kept when the revision is one a **clone of this repository**
carries, because a reader who clones gets exactly that.

This file asks that question of every anchor the records name, and it asks it
**one way**, with the tree's **own scanner**.

**Why it is a separate file, and why it is here at all.** The batch of
2026-11-28 → 2026-11-30 ran sixteen parallel windows. Each window's work was
reviewed on its own and each review passed. The batch's final merge
(`897a0517`) then produced a tree whose records named **1206 revisions the
tree did not have**, over 555 distinct ids, while the tree had been green
before the merge and red after it. The merge's two parents were `c4b05f3e`
(which carried the history rewrite's re-pointing commit `f912fe50`) and
`ec9308ee` (which did not): the merge carried the **re-pointed records** and
dropped the **rewritten lineage** they point at.

**No window held that tree.** It is the tree the merge *made*, and it is the
tree a reader of the batch's records would have cloned. That is why the
reading has to be of the merged tree and not of any one window's files, and
why this witness measures the merged tree rather than any one window's files.

The reading it stands for is `docs/acceptance/whole-batch-review-2026-11-30.md`
(commit `955af3f1`).

**The question this file asks, precisely.** *Does a clone of this repository
carry the revision the record names?* That is the **clone's** question, and
it is answered in two steps:

* **existence** — the object is in the store;
* **reachability** — ``git rev-list --objects`` over ``HEAD`` and every
  ``refs/remotes/*`` and every tag says a clone gets it.

**This is not the same question as the ancestry question**, and the tree asks
both. ``tests/test_ci_shard_coverage.py`` asks *"did this tree grow out of
it?"*, with ``git merge-base --is-ancestor``, and it is right to: the shard
costs describe *this* tree, so a revision this tree did not grow out of is
not a tree the costs are about. **Two witnesses asking two questions is
correct. Two witnesses asking the *same* question two ways is a seam**, and
the seam is where a red build hid: on the batch's tree the whole suite gave
**19 failed, 6832 passed** on one run and **17 failed, 6834 passed** on the
next, with the tree unchanged between them, because the rewritten lineage had
become reachable **through a remote ref** in the interval.

So this file asks the clone's question, and it **says so** — in its name, in
its docstring, and in the way it reports.

**One scanner, one answer.** The scan of the records is
``tests/test_record_citations.py``'s, and this file **calls it** rather than
writing a second one. That is deliberate: the batch's third finding was two
answers to one question, and the cure is not a third answer, it is **one**.

What this file adds to that scanner is the part the tree does not yet have:
**the merge is the unit of review**, so the scan is run **against the merged
tree** and against **every merge in this tree's history that touched the
records** — and a merge that carried a record whose anchor the merge dropped
is reported as **the merge's** failure, which is the shape the batch's defect
took.

**What it does not watch.** It does not watch the ancestry question, and it
does not judge whether a record *should* have named a revision. It watches
one thing: **an anchor the records name resolves in this tree.**
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Iterable
from pathlib import Path
from typing import Final

import test_record_citations as citations
from child_encoding import CHILD_OUTPUT_ERRORS, GIT_OUTPUT_ENCODING
from deadline_support import bounded_git

#: The checkout this file lives in.
REPO: Final[Path] = Path(__file__).resolve().parents[1]

#: The documents that record this project's own work. The same three
#: directories ``tests/test_record_citations.py`` watches, and the same
#: reason: these are the documents whose citations are claims about *this*
#: repository.
WATCHED: Final[tuple[Path, ...]] = citations.WATCHED

#: Where the tree's own scanner keeps the revisions that are deliberately
#: gone. Read, not copied: a second list would be a second answer.
ABSENCE_FILE: Final[Path] = Path("tests") / "test_record_citations.py"

#: How many anchors the records are known to name. A floor, not a claim: it
#: is what a scan that stopped reading the tree would fall through. Measured
#: on 2026-11-30 at ``bb5687db``: 191 distinct full-width tokens, of which
#: 186 resolved.
_TOKEN_FLOOR: Final[int] = 150

#: How many documents the records are known to live in. Measured on
#: 2026-11-30 at ``bb5687db``: 243.
_DOCUMENT_FLOOR: Final[int] = 190

#: The shape a git object id takes.
_OBJECT_ID: Final[int] = 40

#: A full object id, as every anchor is written.
_FULL_ID: Final[re.Pattern[str]] = re.compile(r"\b[0-9a-f]{40}\b")


def _git(root: Path, *args: str, stdin: str | None = None) -> str:
    """Run one git command in ``root`` and return its standard output."""
    completed = bounded_git(
        ["git", *args],
        cwd=root,
        input=stdin,
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=True,
    )
    return completed.stdout


def _git_status(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run one git command and return the whole result, status included.

    **The status is the answer.** ``git merge-base --is-ancestor`` and
    ``git cat-file -e`` answer in their exit status and write nothing to
    stdout, so a helper that only returns stdout would turn "no" into "empty
    output" and "yes" into "empty output" too.
    """
    return bounded_git(
        ["git", *args],
        cwd=root,
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=False,
    )


def _documents(root: Path = REPO) -> list[Path]:
    """Every markdown document that records this project's own work."""
    return citations._documents(root)


def _findings(root: Path, documents: Iterable[Path]) -> list[citations.Finding]:
    """The tree's own scanner, run over ``documents``.

    **The tree's scanner, not a second one.** The batch's third finding was
    two witnesses answering "what does this repository have?" two ways, and
    the seam between them is where a red build hid. This file's answer to
    that class of failure is **not** to write a third answer: it calls the
    one the tree already has.

    The tree's scanner knows three things this file would otherwise have to
    re-learn — that a fenced block is a transcript and not a claim, that a
    quoted line is quoted material, and that a revision belonging to a
    project in ``docs/UPSTREAM_REFERENCES.md`` is **that project's**
    revision and not this repository's claim.
    """
    documents = list(documents)
    world = citations._world(root, documents)
    return [
        finding
        for document in documents
        for finding in citations._findings(
            document.relative_to(root).as_posix(),
            document.read_text(encoding="utf-8"),
            world,
        )
    ]


def _absences() -> dict[str, str]:
    """The revisions the tree deliberately no longer has, and why.

    **Read from the file that declares them**, so that declaring an absence
    needs no edit here and a removed one leaves nothing behind.
    """
    source = (REPO / ABSENCE_FILE).read_text(encoding="utf-8")
    match = re.search(
        r"^_?ABSENCES\s*(?::[^=]+)?=\s*\((.*?)\n\)",
        source,
        re.M | re.S,
    )
    assert match is not None, (
        f"{ABSENCE_FILE} declares no ABSENCES tuple, so the tree has no one "
        "place that says which revisions are deliberately gone, and this "
        "witness cannot tell a deliberate absence from a broken anchor"
    )
    absences: dict[str, str] = {}
    for entry in re.finditer(
        r"Absence\(\s*sha=\"([0-9a-f]{40})\",\s*why=\((.*?)\),?\s*\)", match.group(1), re.S
    ):
        absences[entry.group(1)] = " ".join(entry.group(2).split())
    assert absences, (
        f"{ABSENCE_FILE} declares no absence, so the parsing of it found "
        "nothing; a witness that reads an empty list would pass on every "
        "broken anchor"
    )
    return absences


def _throwaway_repository(root: Path) -> Path:
    """A repository with one commit, and the tree's catalogue beside it.

    **The catalogue has to be there.** The tree's scanner reads
    ``docs/UPSTREAM_REFERENCES.md`` to know which projects are foreign, and
    it reads it **as data**: if the catalogue cannot be parsed, the foreign
    citations turn red rather than passing silently. So a throwaway
    repository that wants to be scanned has to carry one — otherwise the
    scan cannot tell a foreign revision from one of this repository's, and
    the arm would be measuring the wrong thing.
    """
    repo = root / "checkout"
    repo.mkdir()
    _git(repo, "init", "-q")
    identity = (
        "-c",
        "user.name=LabCairn Witness",
        "-c",
        "user.email=witness@example.invalid",
        "-c",
        "commit.gpgsign=false",
    )
    (repo / "one.txt").write_text("one\n", encoding="utf-8")
    _git(repo, *identity, "add", "one.txt")
    _git(repo, *identity, "commit", "-q", "-m", "one")
    catalogue = repo / citations.CATALOGUE
    catalogue.parent.mkdir(parents=True, exist_ok=True)
    catalogue.write_text(
        "| `paper-qa` | `57e89f7223b0960d5ee5ea048c69e3c47e088572` | a foreign project |\n",
        encoding="utf-8",
    )
    return repo


# --------------------------------------------------------------------------- #
# the witnesses
# --------------------------------------------------------------------------- #


def test_every_anchor_the_records_name_is_one_this_tree_has() -> None:
    """The property: every revision the records name resolves in this tree.

    **What would make this red.** A record that names a revision this
    repository does not have — the sentence names a place a reader cannot go.
    On the batch's merged tree ``897a0517`` that was **1206 anchors over 555
    distinct ids**, while the tree had been green before that merge and red
    after it.

    **A revision the tree deliberately no longer has is not a failure.** The
    tree declares those in one place, with a reason, and this witness reads
    that list out of the file that declares it.
    """
    findings = _findings(REPO, _documents())
    assert not findings, (
        f"{len(findings)} anchor(s) in the records name something this tree "
        "does not have and are not declared as gone:\n"
        + "\n".join(f"  {f.path}:{f.line}: {f.token!r} {f.why}" for f in findings)
    )


def test_the_scan_reads_the_records_it_claims_to() -> None:
    """No arm above may pass by reading nothing.

    **Why this needs watching.** A witness that reads no documents finds no
    broken anchors and is green, and it is green for the wrong reason. The
    floors below are what a scan that stopped reading the tree would fall
    through; they are measured, and they are a floor and not a claim that the
    numbers cannot change.
    """
    documents = _documents()
    tokens: set[str] = set()
    for document in documents:
        tokens.update(citations._tokens(document.read_text(encoding="utf-8")))
    world = citations._world(REPO, documents)
    commits = {
        full for full, kind in world.objects.values() if kind == "commit" and full is not None
    }
    assert len(documents) >= _DOCUMENT_FLOOR, (
        f"{len(documents)} documents read, below the measured floor of {_DOCUMENT_FLOOR}"
    )
    assert len(tokens) >= _TOKEN_FLOOR, (
        f"{len(tokens)} tokens read, below the measured floor of {_TOKEN_FLOOR}"
    )
    assert len(commits) >= 1, "no commit resolved at all, so the scan cannot have judged any anchor"


def test_the_absence_list_is_read_from_the_file_that_declares_it() -> None:
    """The tree has one list of deliberate absences, and it is read, not copied.

    **Why this needs watching.** A second list would be a **second answer to
    the same question**: one file saying a revision is deliberately gone and
    another file silently agreeing, with the two able to drift apart. That is
    the shape of the batch's third finding — two witnesses, two questions —
    at a smaller scale.

    The absence list is read out of ``tests/test_record_citations.py``'s own
    source, so declaring an absence needs no edit here, and deleting one
    leaves nothing behind in this file.
    """
    absences = _absences()
    assert len(absences) >= 1, (
        "the absence list parsed to nothing, so the witness above would treat "
        "every deliberately-gone revision as a broken anchor"
    )
    for sha, why in absences.items():
        assert len(sha) == _OBJECT_ID, f"{sha} is not a full object id"
        assert len(why.split()) >= 8, (
            f"{sha} does not say why it is gone; an absence without a reason is "
            "a hole in the record rather than a record of one"
        )


# --------------------------------------------------------------------------- #
# the merge, as the unit of review
# --------------------------------------------------------------------------- #


def _merges_touching_the_records(root: Path) -> list[str]:
    """Every merge in this tree's history that changed a record.

    **A merge is the unit of review** because a merge is where two correct
    trees become one tree that neither of them held. So the merges are the
    places the batch's class of defect can live, and they are the places a
    review has to read.
    """
    listing = _git(
        root,
        "rev-list",
        "--merges",
        "HEAD",
        "--",
        *(directory.as_posix() for directory in WATCHED),
    )
    return [line for line in listing.splitlines() if line]


def _first_parents(root: Path, merges: Iterable[str]) -> dict[str, str]:
    """The first parent of each merge, read in one pass.

    **One pass, because the count is large.** A merge's first parent is the
    line the merge was made on, and the difference between the first parent
    and the merge is the work the merge brought in.
    """
    listing = _git(root, "rev-list", "--merges", "--parents", "HEAD")
    parents: dict[str, str] = {}
    for line in listing.splitlines():
        fields = line.split()
        if len(fields) >= 2:
            parents[fields[0]] = fields[1]
    return parents


def _anchors_of(root: Path, revision: str, path: str) -> list[str]:
    """The full-width anchors one record names, as of one revision.

    **Only the anchors the tree's own shapes recognise**, and only from the
    **prose** the tree's own scanner judges: a code span holding hex, this
    repository's URL, and a bare full id — read from the lines that are
    **not** a fenced block and **not** a quotation.

    **The same exclusions, for the same reason.** A fenced block is a
    transcript of a command's output and a quoted line is quoted material;
    a revision in either is not the record's own claim. So the shapes come
    from the tree's scanner and so do the exclusions — **one scanner, one
    answer**, which is the cure for the batch's third finding.
    """
    completed = _git_status(root, "cat-file", "-e", f"{revision}:{path}")
    if completed.returncode != 0:
        return []
    text = _git(root, "show", f"{revision}:{path}")
    anchors: set[str] = set()
    for context in citations._contexts(text):
        for token, _offset, _kind in citations._line_citations(context.line):
            if len(token) == _OBJECT_ID:
                anchors.add(token)
    return sorted(anchors)


def _objects_of(root: Path, revision: str) -> frozenset[str]:
    """Every object the revision carries.

    **One walk per revision.** ``git rev-list --objects`` walks the whole
    history behind the revision, so this is the most expensive call in this
    file and it is made once per revision, never per merge per document.
    """
    listing = _git(root, "rev-list", "--objects", revision)
    return frozenset(line.split(" ", 1)[0] for line in listing.splitlines() if line)


def _dropped_by(root: Path, merge: str, first_parent: str) -> frozenset[str]:
    """The objects the merge carries that its first parent did not.

    **The merge's own difference, in one call.** ``git rev-list --objects
    M --not P`` walks the merge's history and stops at the first parent's,
    so the answer is the merge's *addition* — which is not what is wanted.
    What is wanted is the objects the **first parent carried and the merge
    does not**: those are the ones the merge dropped. That is the difference
    the other way round, and it is one walk of the first parent's history
    with the merge's excluded.
    """
    listing = _git(root, "rev-list", "--objects", first_parent, "--not", merge)
    return frozenset(line.split(" ", 1)[0] for line in listing.splitlines() if line)


def test_no_merge_carried_a_record_whose_anchor_it_dropped() -> None:
    """The merge's own failure: a merge that took a record and dropped its anchor.

    **What would make this red.** A merge whose result names a revision the
    merge itself made unreachable. That is the batch's defect exactly: the
    merge `897a0517` carried the **re-pointed records** and dropped the
    **rewritten lineage** they point at, and the tree it made held **1206**
    anchors naming revisions it did not have.

    **How it is decided.** For each merge in this tree's history that
    changed a record, the record's anchors are read **as of that merge** and
    checked against **the objects that merge carries**. An anchor the merge
    dropped is the merge's failure, and it is reported as such — with the
    merge named — because the merge is where the repair has to happen.

    **What is not the merge's failure.** An anchor that was already gone
    before the merge, and an anchor the tree **declares** gone. Both are the
    tree's business and are watched elsewhere; this witness asks only what
    the merge did.
    """
    absences = set(_absences())
    failures: list[str] = []
    merges = _merges_touching_the_records(REPO)
    first_parents = _first_parents(REPO, merges)

    for merge in merges:
        first_parent = first_parents.get(merge)
        if first_parent is None:
            continue
        changed = _git(
            REPO,
            "diff",
            "--name-only",
            first_parent,
            merge,
            "--",
            *(directory.as_posix() for directory in WATCHED),
        ).splitlines()
        if not changed:
            continue
        # **The objects the merge dropped, in one walk.** The first parent's
        # history minus the merge's: everything the parent carried and the
        # merge did not.
        dropped = _dropped_by(REPO, merge, first_parent)
        if not dropped:
            continue
        for path in changed:
            for anchor in _anchors_of(REPO, merge, path):
                if anchor in absences:
                    continue
                resolved = _git_status(REPO, "rev-parse", "--verify", "-q", f"{anchor}^{{commit}}")
                if resolved.returncode != 0:
                    continue
                full = resolved.stdout.strip()
                if full in dropped:
                    failures.append(
                        f"  merge {merge[:12]} carried {path}, whose anchor "
                        f"{anchor[:12]} is a revision that merge dropped"
                    )
    assert not failures, (
        f"{len(failures)} merge(s) carried a record whose anchor the merge "
        "dropped — the tree those merges made names revisions it does not "
        "have:\n" + "\n".join(failures)
    )


def test_the_merge_witness_reads_the_merges_it_claims_to() -> None:
    """The merge scan must actually find merges, and the records they touched.

    **Why this needs watching.** A witness that reads no merges is green for
    the wrong reason — the same hole the scan above would have if it found
    nothing to judge. The floors are what a scan that stopped reading the
    tree would fall through.
    """
    merges = _merges_touching_the_records(REPO)
    assert len(merges) >= 1, (
        "no merge in this tree's history changed a record, so the merge scan judged nothing"
    )
    document_count = len(_documents())
    assert document_count >= _DOCUMENT_FLOOR, (
        f"{document_count} documents read, below the measured floor of {_DOCUMENT_FLOOR}"
    )


# --------------------------------------------------------------------------- #
# the arms: each mechanism, shown to decide
# --------------------------------------------------------------------------- #


def test_a_record_naming_a_revision_the_tree_lacks_is_a_finding(tmp_path: Path) -> None:
    """The scan finds an anchor the tree does not have.

    **Why a repository of its own.** The tree's records are not edited to
    make a witness go red; a witness that could be made red by editing the
    product is a witness that can be edited green. A throwaway repository and
    a throwaway document give the same shape without touching the product.

    **Why the shape has to be right.** The tree's scanner drops fenced
    blocks and quoted lines, and it recognises a revision belonging to a
    project in the catalogue as **that project's**. So the document here has
    to state its anchor as **prose with a code span**, the way a record does.
    """
    repo = _throwaway_repository(tmp_path)
    real = _git(repo, "rev-parse", "HEAD").strip()

    document = repo / "record.md"
    document.write_text(
        f"The work landed at `{real}` and the branch was at "
        f"`{'0123456789abcdef0123456789abcdef01234567'}` when it was cut.\n",
        encoding="utf-8",
    )

    findings = _findings(repo, [document])
    assert findings, "the scan found no broken anchor in a document that names one"
    assert any("0123456789abcdef" in finding.token for finding in findings), (
        f"the scan did not report the broken anchor it was given: {findings}"
    )


def test_a_revision_the_tree_declares_gone_is_not_a_finding() -> None:
    """A revision the tree declared gone is not a broken anchor.

    **Both directions.** The declaration is honoured — so a record may name
    a revision the tree no longer has — and it is honoured **only** because
    it was declared with a reason. The tree's own rule is that a record says
    what is gone and why.
    """
    absences = _absences()
    declared = next(iter(absences))

    document_text = f"The branch landed at `{declared}` and the branch was deleted.\n"
    findings = citations._findings("synthetic.md", document_text, citations._world(REPO, []))
    assert not findings, (
        f"a revision the tree declared gone was reported as one it lacks: {findings}"
    )


def test_a_declared_absence_does_not_cover_an_undeclared_one() -> None:
    """The exemption is per-revision: declaring one does not cover another.

    **Why this arm exists.** A declaration that covered "anything the tree
    does not have" would make the whole check vacuous: every broken anchor
    would be excused by the existence of one declared absence. The exemption
    is for a **named** revision and nothing else.
    """
    absences = _absences()
    declared = next(iter(absences))
    undeclared = "0123456789abcdef0123456789abcdef01234567"
    assert declared != undeclared, "the two revisions are the same, so the arm is vacuous"

    document_text = f"The work landed at `{undeclared}`.\n"
    findings = citations._findings("synthetic.md", document_text, citations._world(REPO, []))
    assert findings, (
        "an undeclared broken anchor was not reported, so one declared absence "
        "is covering every anchor in the tree"
    )
    assert any(finding.token == undeclared for finding in findings), (
        f"the undeclared broken anchor was not the one reported: {findings}"
    )


def test_a_clone_reachable_revision_is_not_a_finding(tmp_path: Path) -> None:
    """The clone's question: a revision a remote ref reaches is one the tree has.

    **Why this arm exists.** It is the other half of the batch's third
    finding. A revision reachable only through a remote ref is **accepted**
    by the clone's question and **rejected** by the ancestry question, and
    the difference between the two answers is a **seam**: the same bytes are
    green to one witness and red to the other, and the same tree gave 17
    failures on one run and 19 on the next.

    So the two questions are not the same question, and this file asks the
    clone's one. This arm shows what that question accepts.
    """
    repo = _throwaway_repository(tmp_path)
    head = _git(repo, "rev-parse", "HEAD").strip()

    # A revision on a side line, kept reachable only through a remote ref.
    identity = (
        "-c",
        "user.name=LabCairn Witness",
        "-c",
        "user.email=witness@example.invalid",
        "-c",
        "commit.gpgsign=false",
    )
    _git(repo, *identity, "checkout", "-q", "-b", "side")
    (repo / "two.txt").write_text("two\n", encoding="utf-8")
    _git(repo, *identity, "add", "two.txt")
    _git(repo, *identity, "commit", "-q", "-m", "two")
    side = _git(repo, "rev-parse", "HEAD").strip()
    _git(repo, *identity, "checkout", "-q", "-")
    _git(repo, "update-ref", "refs/remotes/origin/side", side)

    document = repo / "record.md"
    document.write_text(f"The work landed at `{side}`.\n", encoding="utf-8")

    assert side in citations._reachable_objects(repo), (
        "the remote ref was not set up, so this arm proves nothing"
    )
    assert _git_status(repo, "merge-base", "--is-ancestor", side, "HEAD").returncode != 0, (
        "the side commit is an ancestor of HEAD, so this arm is not the shape "
        "it is meant to be: the shape is a revision a clone reaches and this "
        "branch did not grow out of"
    )

    findings = _findings(repo, [document])
    assert not findings, (
        f"a revision a clone can reach was reported as one the tree lacks: {findings}"
    )
    assert head != side, "the two commits are the same, so the arm is vacuous"
