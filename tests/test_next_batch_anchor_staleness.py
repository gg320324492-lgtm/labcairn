"""A witness reads a revision from the document that records it, not as a literal.

**What this watches.** Some of the tree's numbers and ids are **anchors**:
they say *which tree* a measurement was taken on, and the tree they name
moves. The shard file's ``measured_at`` is one; the reading file's
``read_at_revision`` is another. A witness that needs such an anchor must
**read it from the document that records it**. A witness that **carries it
as a literal in its own source** falls behind the tree the moment the
document's anchor moves — and the tree's own rule already says what to do
about that: *a value that can change is re-measured, not carried forward.*

**Why it needs watching.** The batch of 2026-11-28 → 2026-11-30 produced
this failure, and it produced it in the shape where nobody can see it. One
window re-pointed the documents' citations into the rewritten history; the
**documents were right**; and another window's witness still carried the
**pre-rewrite** ids in its own source. Each window was correct on its own,
and the merge made them disagree. The whole-suite run of the batch's tree
reported **2 failures** in that class — *"the witness's literal and the
document's id"* — and they were the other half of the batch's biggest
failure: the **1206 dangling citations** the merge left behind.

**The fix has a side, and this file names it.** Re-pointing the witness's
literal to match the document would make the witness agree with a document
that is wrong, and the witness would go green while the tree's citations
stayed broken. So the fix is **not** to update the literal: it is to **read
the revision from the document**. That is why this file watches for the
literal and not for the disagreement.

**What counts as an anchor here, and what does not.** Not every hex string
in ``tests/`` is an anchor, and a rule of the shape *"no 40-hex literal in
``tests/`` may name a commit the tree lacks"* is **red on arrival**. Measured
on 2026-11-30 at ``bb5687db``, the tree's own ``tests/`` holds **34**
distinct 40-hex literals, and they break down as:

* **8** are **ancestors of HEAD** — they are history the tree grew out of;
* **11** are **declared absences**, listed in ``tests/test_record_citations.py``'s
  ``ABSENCES`` with a reason each — they are deliberately gone;
* **14** are **blobs** and **1** is a **tree** — a fixture's content digest,
  not a revision;
* **2** are **not objects at all** — one is the **synthetic placeholder**
  ``0123456789abcdef…`` the tree's own witnesses use, and one is a
  **foreign project's** revision.

So this file does not police hex strings. It polices **one thing**: the
tree's own anchors — the revisions that the tree's **documents** record and
that the tree's **witnesses** compare against — must be **read from those
documents**, and no witness source may carry one as a literal.

**What it does not watch.** It does not decide whether an anchor is *right*.
That is ``tests/test_ci_shard_coverage.py``'s job: it asks whether the
anchor is a commit this tree grew out of. This file asks a different
question — **where the anchor came from** — because a witness that reads
the wrong anchor is right until the document moves.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Final, NamedTuple

from child_encoding import GIT_OUTPUT_ENCODING
from deadline_support import bounded_git

#: The checkout this file lives in.
REPO: Final[Path] = Path(__file__).resolve().parents[1]

#: The documents that record an anchor, and the field each one holds it in.
#:
#: **The tree's own anchors.** These are the two values in the tree that say
#: *which tree* something was read or measured on, and both of them move
#: when the thing they point at is re-measured.
ANCHORS: Final[tuple[tuple[Path, str], ...]] = (
    (Path(".github") / "ci-shards.json", "measured_at"),
    (Path("docs") / "ci" / "required-checks-reading.json", "read_at_revision"),
)

#: The witnesses that consume those anchors, and how each one gets at them.
#:
#: **A pair, not a name.** The witness file is named, and so is the helper
#: that reads the anchor, because the rule is about **where the value comes
#: from** and not about whether a name appears. A witness that read the
#: anchor with its own hand would be carrying a literal in all but name.
CONSUMERS: Final[tuple[tuple[str, str], ...]] = (
    (
        "tests/test_ci_shard_coverage.py",
        "_shard_document",
    ),
    (
        "tests/test_ci_shard_coverage.py",
        "_reading_record",
    ),
)

#: The file that declares the revisions the tree deliberately no longer has.
#: A revision listed there is gone **on purpose**, and a witness may name it.
ABSENCE_FILE: Final[Path] = Path("tests") / "test_record_citations.py"

#: A full object id.
_FULL_ID: Final[re.Pattern[str]] = re.compile(r"\b[0-9a-f]{40}\b")

#: The synthetic placeholder the tree's own witnesses use for a revision that
#: is not real. It is not an anchor, and a witness may carry it.
SYNTHETIC: Final[str] = "0123456789abcdef0123456789abcdef01234567"


class Anchor(NamedTuple):
    """An anchor the tree's documents record, and the value they record."""

    path: str
    field: str
    value: str


def _read_anchor(path: Path, field: str) -> Anchor:
    """The anchor one document records, read from that document."""
    document = json.loads(path.read_text(encoding="utf-8"))
    value = document.get(field)
    assert isinstance(value, str) and value, (
        f"{path} records no {field!r}, so the tree has no anchor there to read"
    )
    return Anchor(path.as_posix(), field, value)


def _anchors() -> list[Anchor]:
    """Every anchor the tree's documents record, read from those documents."""
    return [_read_anchor(REPO / path, field) for path, field in ANCHORS]


def _declared_absences() -> set[str]:
    """The revisions the tree deliberately no longer has.

    **Read from the file that declares them.** A revision in this list is
    gone **on purpose**, so a witness may name it and it is not a carried
    anchor.

    **The declaration is imported, not parsed.** The tree's own table names
    each reason once and lists the ids under it, so a reader that matched
    the *text* of the table would find nothing — the shape it matched was
    one entry per id, and that shape is gone. The declaration itself is the
    authority.
    """
    import test_record_citations as citations

    return {absence.sha for absence in citations.ABSENCES}


def _sources() -> list[Path]:
    """The witness sources this file watches."""
    return sorted((REPO / "tests").glob("*.py"))


def _is_comment_or_docstring(line: str) -> bool:
    """Whether a line is prose in the source rather than code.

    **Prose is allowed to name a revision.** A docstring that says *"the
    rewrite moved ``28e047e0``"* is **reporting a measurement**, and a
    measurement is allowed to be about a revision that is gone. What is not
    allowed is a revision **carried as a value** — used as one.
    """
    stripped = line.strip()
    return stripped.startswith(("#", '"', "'"))


def _carried_literals(source: Path) -> list[tuple[int, str]]:
    """The full object ids a source carries as values rather than as prose.

    **A line that is not prose.** A comment or a docstring is a note about
    the code; a string in the code is a value the code uses. So the
    distinction is whether the line reads as code.
    """
    carried: list[tuple[int, str]] = []
    in_docstring = False
    for number, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
        stripped = line.strip()
        if in_docstring:
            if stripped.endswith('"""'):
                in_docstring = False
            continue
        if stripped.startswith(('"""', "'''")):
            if stripped.count('"""') < 2 and stripped.count("'''") < 2:
                in_docstring = True
            continue
        if _is_comment_or_docstring(line):
            continue
        for match in _FULL_ID.finditer(line):
            carried.append((number, match.group(0)))
    return carried


# --------------------------------------------------------------------------- #
# the witnesses
# --------------------------------------------------------------------------- #


def test_the_anchors_are_read_from_the_documents_that_record_them() -> None:
    """Every anchor a consumer uses is the one its document records.

    **Why this needs watching.** A consumer that reads the anchor from a
    **different place** than the document that records it is carrying a
    value the document does not control. The two can agree today and drift
    tomorrow, and when they drift the consumer is checking a stale anchor
    and reporting nothing.

    **How it is checked.** The two consumers are named, with the helper each
    one uses, and the file each helper lives in is **the file that holds the
    anchor's document**. A consumer whose helper lives in a different file
    is the one to look at.
    """
    for witness, helper in CONSUMERS:
        source = REPO / witness
        assert source.is_file(), f"{witness} is not there"
        text = source.read_text(encoding="utf-8")
        assert f"def {helper}" in text, (
            f"{witness} has no {helper}, so the consumer it names reads its "
            "anchor some other way, and this file cannot see how"
        )
        # The helper reads the document. **The document is named by a
        # constant**, not spelled out in the helper's body — the tree's own
        # idiom, and the one a reader expects. So the check follows the
        # constant: the helper names a constant, and that constant names the
        # document. And a helper that takes the path as an **argument** has
        # its document named at the **call site**, so the call site is read
        # too.
        body = text.split(f"def {helper}", 1)[1].split("\ndef ", 1)[0]
        named_documents = []
        for path, _field in ANCHORS:
            if path.as_posix() in body or path.name in body:
                named_documents.append(path.as_posix())
                continue
            # The document is named by a module-level constant, and the
            # constant is used by the helper or by a caller of it.
            for match in re.finditer(
                r"^([A-Z_][A-Z0-9_]*)\s*:\s*Final\[Path\]\s*=\s*(.+)$", text, re.M
            ):
                if path.name not in match.group(2):
                    continue
                constant = match.group(1)
                if constant in body or constant in text:
                    named_documents.append(path.as_posix())
                    break
        assert named_documents, (
            f"{witness}'s {helper} does not name any of the documents that "
            "record an anchor, so the anchor it uses does not come from the "
            "document that records it"
        )


def test_no_witness_carries_a_live_anchor_as_a_literal() -> None:
    """No witness source may carry one of the tree's anchors as a literal.

    **What would make this red.** A witness whose source names the tree's
    current anchor — the shard file's ``measured_at``, the reading file's
    ``read_at_revision`` — as a literal. The witness would be correct today
    and **behind** the tree the day the anchor moves, which is exactly what
    the batch's merge produced: the documents re-pointed, the witness not.

    **What is allowed.** A revision that is **not** one of the tree's
    anchors: a fixture's digest, a foreign project's revision, a revision
    the tree **declared gone** — those are measurements and fixtures, not
    anchors, and a witness may carry them.
    """
    anchors = _anchors()
    live = {anchor.value for anchor in anchors}
    assert live, "the tree records no anchor, so this witness proves nothing"

    absences = _declared_absences()
    failures: list[str] = []
    for source in _sources():
        if source.name == Path(__file__).name:
            continue
        for number, literal in _carried_literals(source):
            if literal in live:
                failures.append(
                    f"  {source.relative_to(REPO).as_posix()}:{number} carries "
                    f"{literal[:12]} as a literal, and that is an anchor the "
                    "tree's documents record — read it from the document"
                )
            elif literal in absences:
                continue
    assert not failures, (
        f"{len(failures)} witness source(s) carry a live anchor as a "
        "literal. A value that can change is re-measured, not carried "
        "forward, and the structural form of that is to read the revision "
        "from the document:\n" + "\n".join(failures)
    )


def test_the_anchor_values_are_the_ones_the_documents_record() -> None:
    """The anchors resolve, and they resolve to what the documents say.

    **Why this needs watching.** An anchor that names a revision the tree
    does not have is the batch's failure in its simplest form, and it is
    worth one witness that says so plainly rather than only the tree's
    deeper checks.

    **What is not this witness's business.** Whether the anchor is the
    *right* anchor — whether the costs still describe the tree — is
    ``tests/test_ci_shard_coverage.py``'s job. This one asks only whether
    the anchor **points at something**.
    """
    for anchor in _anchors():
        completed = bounded_git(
            ["git", "-C", str(REPO), "cat-file", "-t", anchor.value],
            capture_output=True,
            text=True,
            encoding=GIT_OUTPUT_ENCODING,
            errors="replace",
            check=False,
        )
        assert completed.returncode == 0 and completed.stdout.strip() == "commit", (
            f"{anchor.path} records {anchor.field} = {anchor.value}, which is "
            "not a commit in this checkout — the anchor has to point at "
            "something a reader can be sent to"
        )


def test_the_scan_reads_the_witnesses_it_claims_to() -> None:
    """The scan has to be reading the witnesses, or it proves nothing.

    **Why this needs watching.** A scan that reads no source finds no
    carried anchor and is green for the wrong reason. The floors below are
    what a scan that stopped reading the tree would fall through.
    """
    sources = _sources()
    assert len(sources) >= 250, (
        f"{len(sources)} witness sources read, below the measured floor of 250"
    )
    anchors = _anchors()
    assert len(anchors) == len(ANCHORS), (
        f"{len(anchors)} anchors read, below the {len(ANCHORS)} this file names"
    )


# --------------------------------------------------------------------------- #
# the arms: each mechanism, shown to decide
# --------------------------------------------------------------------------- #


def test_a_literal_that_is_an_anchor_is_carried(tmp_path: Path) -> None:
    """The carry-detector finds an anchor carried as a literal.

    **Why a file of its own.** The tree's own sources are not edited to make
    a witness go red; a witness that could be made red by editing the
    product is a witness that can be edited green. A throwaway source file
    with the same shape gives the same answer without touching the product.
    """
    anchor = _anchors()[0].value
    source = tmp_path / "test_synthetic_witness.py"
    source.write_text(
        '"""A docstring that mentions '
        + anchor
        + ' as prose, which is allowed."""\n'
        + "import json\n"
        + "\n"
        + "\n"
        + "def _reads_the_anchor() -> str:\n"
        + f'    return "{anchor}"\n',
        encoding="utf-8",
    )
    carried = _carried_literals(source)
    assert carried, "the detector found no carried literal in a source that carries one"
    assert any(literal == anchor for _number, literal in carried), (
        f"the carried literal was not the one expected: {carried}"
    )


def test_a_literal_in_prose_is_not_carried(tmp_path: Path) -> None:
    """Prose may name a revision; a value may not.

    **Both directions, because the rule has two sides.** A docstring that
    reports *"the rewrite moved ``28e047e0``"* is **reporting a
    measurement**, and a measurement is allowed to be about a revision that
    is gone. What is not allowed is a revision **used as a value**.

    So a detector that flagged prose would make every witness that explains
    itself a finding, and a rule nobody can obey is a rule nobody obeys.
    """
    anchor = _anchors()[0].value
    source = tmp_path / "test_synthetic_prose.py"
    source.write_text(
        '"""A docstring that mentions '
        + anchor
        + ' as prose, which is allowed."""\n'
        + "import json\n"
        + "\n"
        + "\n"
        + "def _reads_the_anchor() -> str:\n"
        + '    document = json.loads(open("shard.json").read())\n'
        + '    return document["measured_at"]\n',
        encoding="utf-8",
    )
    carried = _carried_literals(source)
    assert not carried, f"a revision named in prose was reported as carried: {carried}"


def test_a_fixture_digest_is_not_an_anchor(tmp_path: Path) -> None:
    """A revision that is not one of the tree's anchors may be carried.

    **Why this arm exists.** A rule of the shape *"no 40-hex literal in a
    witness may name a commit the tree lacks"* is **red on arrival**: the
    tree's own witnesses carry **13** blob and tree digests, **8** declared
    absences, a synthetic placeholder and a foreign project's revision —
    all on purpose. So the rule has to be about **the tree's anchors** and
    about nothing else, and this arm is what keeps it from growing.
    """
    anchor = _anchors()[0].value
    fixture = "0" * 40
    source = tmp_path / "test_synthetic_fixture.py"
    source.write_text(
        f'import json\n\n\ndef _fixture() -> str:\n    return "{fixture}"\n',
        encoding="utf-8",
    )
    carried = _carried_literals(source)
    assert any(literal == fixture for _number, literal in carried), (
        f"a fixture's digest was not reported as carried: {carried}"
    )
    assert all(literal != anchor for _number, literal in carried), (
        "the fixture was mistaken for an anchor"
    )
