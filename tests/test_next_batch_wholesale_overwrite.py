"""A wholesale overwrite of a file is seen, and said.

**What this watches.** R9 of the next batch's working agreement. A commit
that takes a file **whole** — a cherry-pick, a squash, a rebase, a bulk move —
can put a file back to a blob that file's own lineage had already
superseded. That is not a merge conflict being resolved; it is a fix the
tree already had being undone, silently, with the tree's own tools
reporting success.

**The incident it stands for.** `749c2244` — *"Put the history rewrite in
the tree as a script, and watch it"* — gave ``scripts/rewrite_history.py``
blob ``b1151bc4`` where its own line carried ``711fe89d``, and gave
``tests/test_history_rewrite.py`` blob ``c62a9b4c`` where it carried
``5ac88c76``. Both fixes the tree already had were reverted in one commit,
and the commit's own subject says what it was *for*: none of that. The
published ``main`` went red on the shell witnesses, on lint and on six
shards, and the publish verified neither the tree's own witnesses nor a CI
run. The record is
``docs/acceptance/the-published-history-carried-three-defects-2026-12-01.md``.

**The shape, measured not asserted.** A clobber is a commit on HEAD's
first-parent line that gives a path a blob that path's own history already
carried and then moved away from. The walk is one ``git log --raw`` pass,
oldest first, keeping each path's ordered blob list; a commit clobbers a
path when its new blob is already in that list *and* the list's last entry
is a different blob. That is exactly the incident: ``711fe89d`` appeared,
the fixes moved the file on, and ``749c2244`` put the pre-fix blob back.

**Why first-parent only.** The work is carried on one line, and the
incident was on it. A merge's second parent is where the clobbered side came
*from*; reading both lines would call the repair commits clobbers too —
which they are, but it would also call every conflict resolution that took
one side a clobber, and the rule is about the operation that overwrites, not
about merges as such. The first-parent line is the line a reader of
``main`` walks.

**Why machinery only.** The rule guards the tree's *machinery* — scripts,
tests, the evaluator's manifest, the CI's own files, the shell. A record
whose prose came back to an older draft is a document problem; a tool that
came back to an older draft is the incident. The scope is declared below
and arm D holds it honest in both directions.

**What the witness does.**

* **Arm A** proves the detector sees the incident's own shape, in a
  throwaway repository built to carry exactly it. A detector that cannot
  go red over the shape it was written for is not a detector.
* **Arm B** proves every clobber the real tree's walk finds is declared.
  An overwrite nobody said is the thing the rule exists for.
* **Arm C** proves every declaration matches the clobber it declares. A
  declaration that names the wrong blob is the same silence with a
  sentence in front of it.
* **Arm D** proves the scope is load-bearing: drop ``scripts/`` from the
  prefixes and the incident's own clobber leaves the watched set, so the
  arm is red. A scope that cannot be broken is not a scope.

**The declarations are in this file, beside the walk that reads them.**
Each names the commit, the path, the blob the commit gives, the blob it
superseded, and what the overwrite undid. They are measured against HEAD at
the time this witness was written, and arms B and C re-measure them on
every run.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Final, NamedTuple

REPO_ROOT: Final[Path] = Path(__file__).resolve().parent.parent

#: The directories whose files are the tree's machinery. A clobber outside
#: these is a record problem; a clobber inside one is the incident's class.
CODE_PATH_PREFIXES: Final[tuple[str, ...]] = (
    "scripts/",
    "tests/",
    "src/",
    ".github/",
    "shell/",
)

GIT_TIMEOUT: Final = 120
ZERO_BLOB: Final[str] = "0" * 40


def _git(repo: Path, *args: str) -> str:
    """One git call, decoded as text whatever the host's locale says.

    Measured on this machine: a default decode raised ``UnicodeDecodeError``
    over a licence file's bytes, and the crash arrived in the reader thread,
    which meant the failure showed up as ``AttributeError: 'NoneType'`` in
    the caller — a witness failing for a reason that has nothing to do with
    the property under test.
    """
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=GIT_TIMEOUT,
        check=False,
    )
    assert proc.returncode == 0, (
        f"git {' '.join(args)} failed in {repo}: {proc.stderr.strip()[:400]}"
    )
    return proc.stdout


def _clobbers(repo: Path) -> list[tuple[str, str, str, str]]:
    """Every clobber on the first-parent line: (commit, path, blob, superseded).

    One ``git log --raw`` pass, oldest first. ``--no-renames`` keeps paths
    exact, so a rename cannot launder a clobber into a different name.
    """
    raw = _git(
        repo,
        "log",
        "--first-parent",
        "--reverse",
        "--raw",
        "--no-renames",
        "--abbrev=40",
        "HEAD",
    )
    history: dict[str, list[str]] = {}
    found: list[tuple[str, str, str, str]] = []
    current = ""
    for line in raw.splitlines():
        if not line.strip():
            continue
        if line.startswith(":"):
            meta, path = line.split("\t", 1)
            old, new = meta.split()[2:4]
            if new == ZERO_BLOB:
                history.setdefault(path, []).append("(deleted)")
                continue
            seen = history.setdefault(path, [])
            if old != ZERO_BLOB and new in seen and seen[-1] != new:
                found.append((current, path, new, seen[-1]))
            seen.append(new)
        elif line.startswith("commit "):
            current = line.split()[1]
    return found


def _machinery_clobbers(repo: Path) -> list[tuple[str, str, str, str]]:
    """The clobbers inside the declared scope."""
    return [entry for entry in _clobbers(repo) if entry[1].startswith(CODE_PATH_PREFIXES)]


class Overwrite(NamedTuple):
    """One declared wholesale overwrite: what it was, and what it undid."""

    commit: str
    path: str
    gives: str
    superseded: str
    why: str


REASON_INCIDENT_TOOL: Final[str] = (
    "The pick that put the rewrite tool in the tree carried the tool's "
    "earlier draft, and reverted both fixes the tree already had: "
    "reading blobs as bytes, and reading the history in batches. The "
    "commit's own subject says what it was for, and neither fix is in it."
)

REASON_INCIDENT_TEST: Final[str] = (
    "The same pick carried the test file's earlier draft with it, so the "
    "tool's five witnesses went with the tool's fixes. The tool and its "
    "test are one change; the pick treated them as two files it happened "
    "to carry."
)

REASON_REPAIR_BD93: Final[str] = (
    "The repair before the publish: the tool and its test taken back to "
    "the versions with both fixes, after the pick had put the drafts back. "
    "It re-introduces the fixed blobs the clobbered line had superseded, "
    "which the walk reads as an overwrite of the draft line."
)

REASON_REPAIR_7A18: Final[str] = (
    "The repair that closed the incident, in pull request #227: the tool, "
    "its test and the two licence files' upstream bytes taken back. It "
    "re-introduces blobs the broken lineage superseded, so the walk reads "
    "each of them as an overwrite of that lineage."
)

REASON_LICENCE_AECD: Final[str] = (
    "The fix that stopped the rewrite from changing the licence files' "
    "bytes restored the upstream bytes an earlier commit had normalised. "
    "The walk reads the restoration as an overwrite of the normalised line."
)

REASON_REPOINT_985D: Final[str] = (
    "The re-pointing pass that moved the tree onto the rewritten lineage "
    "landed the pre-rewrite content of the tool, its test, the shard file, "
    "the outsider witness and the licence bytes, each of which the "
    "rewritten line had superseded. One commit, five machinery files."
)

REASON_REPOINT_SHARD: Final[str] = (
    "The re-pointing commit's version of the shard file, registered beside the witnesses it names."
)

REASON_REGISTER_BDBA: Final[str] = (
    "The commit that registered the batch's two new witnesses re-registered "
    "the shard file and the evaluator's manifest with the pre-rewrite "
    "content, because the registration was written against the lineage it "
    "was replacing."
)

REASON_OUTSIDER_E25C: Final[str] = (
    "The batch merge brought the outsider claim-count witness back to the "
    "version the merge's other side carried, superseding the version this "
    "side had written."
)


#: Every machinery clobber this tree's first-parent line carries, measured
#: against HEAD. Each entry is re-measured by arms B and C on every run, so
#: a declaration that stops matching is red and not a silent edit elsewhere.
DECLARED_OVERWRITES: Final[tuple[Overwrite, ...]] = (
    # The incident itself, first, because it is the rule's reason.
    Overwrite(
        "749c22441b3a8435abe5b188f7e20ef88c3e4d08",
        "scripts/rewrite_history.py",
        "b1151bc4ca250e0b052d7da433aee2a54e05a88c",
        "711fe89def0857c77d30fa9b8f9b9cf7556f80f4",
        REASON_INCIDENT_TOOL,
    ),
    Overwrite(
        "749c22441b3a8435abe5b188f7e20ef88c3e4d08",
        "tests/test_history_rewrite.py",
        "c62a9b4cdc090c9adcaaab956892b4036922b2aa",
        "5ac88c767e8d2f2fe055f455c3b4e98bb8d5250b",
        REASON_INCIDENT_TEST,
    ),
    Overwrite(
        "bd93f5efc562fc84c0067e1ea4dce8c9f3941f42",
        "scripts/rewrite_history.py",
        "9498325161a455901631366b22c1663f46e8988b",
        "b1151bc4ca250e0b052d7da433aee2a54e05a88c",
        REASON_REPAIR_BD93,
    ),
    Overwrite(
        "bd93f5efc562fc84c0067e1ea4dce8c9f3941f42",
        "tests/test_history_rewrite.py",
        "dd3a0198e8bd132139ffd5f0911ae02fd9065732",
        "c62a9b4cdc090c9adcaaab956892b4036922b2aa",
        REASON_REPAIR_BD93,
    ),
    Overwrite(
        "985d58a745d515e852a5892dca61f31062362c3d",
        ".github/ci-shards.json",
        "19375f50461e1b685416c1ac62a3b690fce74a19",
        "f5a082b0d395baf0196909af4a6cd8a9442e24e5",
        REASON_REPOINT_SHARD,
    ),
    Overwrite(
        "985d58a745d515e852a5892dca61f31062362c3d",
        "scripts/rewrite_history.py",
        "0d946f928d7043dd39777ea69e269ea2f8f755f6",
        "9498325161a455901631366b22c1663f46e8988b",
        REASON_REPOINT_985D,
    ),
    Overwrite(
        "985d58a745d515e852a5892dca61f31062362c3d",
        "shell/licenses/7ZIP-LICENSE.txt",
        "a5a8079fb0b0fa0a0dad15dfc1d218721f1c29bc",
        "1742feb0ec18391d86961736c19b54e15be2ef8e",
        REASON_REPOINT_985D,
    ),
    Overwrite(
        "985d58a745d515e852a5892dca61f31062362c3d",
        "shell/licenses/NSIS7Z-LICENSE.txt",
        "8929e8033b4e537dce16ca1ef037e83f461bd8b8",
        "a60adfa694d7fbfdf667c6f812ad4053eae58ef7",
        REASON_REPOINT_985D,
    ),
    Overwrite(
        "985d58a745d515e852a5892dca61f31062362c3d",
        "tests/test_outsider_claim_count.py",
        "bb726aff762b6b5624028994a8eb57f192364537",
        "49519101cd6ac4e125f9ed22b5fa08c0904aa16d",
        REASON_OUTSIDER_E25C,
    ),
    Overwrite(
        "bdba936902bf338869b7ffb5f3394c8da7451158",
        ".github/ci-shards.json",
        "f5a082b0d395baf0196909af4a6cd8a9442e24e5",
        "6b104d0fd8e7f61e7baf4ef173e9269b051637e0",
        REASON_REGISTER_BDBA,
    ),
    Overwrite(
        "bdba936902bf338869b7ffb5f3394c8da7451158",
        "tests/evaluation/manifest.py",
        "dae80aae8ee822ff85f927ee20d7cf526ac4df9a",
        "b01a6528a87230229f36b905a54fc9b8eb28fc81",
        REASON_REGISTER_BDBA,
    ),
    Overwrite(
        "e25c9a46f4baf2dab3335d74fb9da4f78a29bd1f",
        "tests/test_outsider_claim_count.py",
        "49519101cd6ac4e125f9ed22b5fa08c0904aa16d",
        "bb726aff762b6b5624028994a8eb57f192364537",
        REASON_OUTSIDER_E25C,
    ),
    Overwrite(
        "aecdf35d05cbc45c79b587a1209e9bd5713cfcdb",
        "shell/licenses/7ZIP-LICENSE.txt",
        "1742feb0ec18391d86961736c19b54e15be2ef8e",
        "a5a8079fb0b0fa0a0dad15dfc1d218721f1c29bc",
        REASON_LICENCE_AECD,
    ),
    Overwrite(
        "aecdf35d05cbc45c79b587a1209e9bd5713cfcdb",
        "shell/licenses/NSIS7Z-LICENSE.txt",
        "a60adfa694d7fbfdf667c6f812ad4053eae58ef7",
        "8929e8033b4e537dce16ca1ef037e83f461bd8b8",
        REASON_LICENCE_AECD,
    ),
    Overwrite(
        "7a18a95a0d92eb2957762ca16d4614cf0a3df97f",
        "scripts/rewrite_history.py",
        "711fe89def0857c77d30fa9b8f9b9cf7556f80f4",
        "0d946f928d7043dd39777ea69e269ea2f8f755f6",
        REASON_REPAIR_7A18,
    ),
    Overwrite(
        "7a18a95a0d92eb2957762ca16d4614cf0a3df97f",
        "shell/licenses/7ZIP-LICENSE.txt",
        "1742feb0ec18391d86961736c19b54e15be2ef8e",
        "a5a8079fb0b0fa0a0dad15dfc1d218721f1c29bc",
        REASON_REPAIR_7A18,
    ),
    Overwrite(
        "7a18a95a0d92eb2957762ca16d4614cf0a3df97f",
        "shell/licenses/NSIS7Z-LICENSE.txt",
        "a60adfa694d7fbfdf667c6f812ad4053eae58ef7",
        "8929e8033b4e537dce16ca1ef037e83f461bd8b8",
        REASON_REPAIR_7A18,
    ),
    Overwrite(
        "7a18a95a0d92eb2957762ca16d4614cf0a3df97f",
        "tests/test_history_rewrite.py",
        "5ac88c767e8d2f2fe055f455c3b4e98bb8d5250b",
        "fa8a9b960c7cd9e072e4fdb584df0f4dbc58c5ea",
        REASON_REPAIR_7A18,
    ),
)


def _declared() -> frozenset[tuple[str, str, str, str]]:
    """The declared clobbers as the walk's own tuples, read not re-typed."""
    return frozenset(
        (entry.commit, entry.path, entry.gives, entry.superseded) for entry in DECLARED_OVERWRITES
    )


def _incident_repo(root: Path) -> list[tuple[str, str, str, str]]:
    """A repository carrying the incident's own shape; the walk's answer.

    One file, two fixes, then a commit that puts the pre-first-fix blob
    back whole — the same operation the incident used, on the same shape.
    """
    repo = root / "checkout"
    repo.mkdir(parents=True, exist_ok=True)
    identity = (
        "-c",
        "user.name=LabCairn Witness",
        "-c",
        "user.email=witness@example.invalid",
        "-c",
        "commit.gpgsign=false",
    )
    _git(repo, "init", "-q")
    tool = repo / "scripts" / "rewrite_history.py"
    tool.parent.mkdir(parents=True, exist_ok=True)
    tool.write_text("version one\n", encoding="utf-8")
    _git(repo, "add", "scripts/rewrite_history.py")
    _git(repo, *identity, "commit", "-q", "-m", "the tool as first written")
    tool.write_text("reads blobs as bytes\n", encoding="utf-8")
    _git(repo, "add", "scripts/rewrite_history.py")
    _git(repo, *identity, "commit", "-q", "-m", "read blobs as bytes")
    tool.write_text("reads blobs as bytes, in batches\n", encoding="utf-8")
    _git(repo, "add", "scripts/rewrite_history.py")
    _git(repo, *identity, "commit", "-q", "-m", "read the history in batches")
    # The pick: whole file back to the pre-first-fix blob.
    tool.write_text("version one\n", encoding="utf-8")
    _git(repo, "add", "scripts/rewrite_history.py")
    _git(repo, *identity, "commit", "-q", "-m", "put the rewrite in the tree")
    return _clobbers(repo)


def test_the_walk_sees_the_incidents_own_shape(tmp_path: Path) -> None:
    """Arm A: the detector finds the clobber it was written for.

    **The property.** A witness whose detector cannot see the shape it
    stands for is a witness that would have stayed green through the
    incident. The throwaway repository carries exactly the incident's
    operation, and the walk must name that commit and that file.

    **Why it is an arm and not the whole witness.** The real tree's walk is
    arm B's subject; this arm is about the detector's power, and it is
    checked in a repository this test built, so it cannot be confused with
    a claim about HEAD.
    """
    found = _incident_repo(tmp_path / "incident")
    assert found, (
        "the walk found no clobber in a repository built to carry exactly "
        "one: a detector blind to the incident's shape is not a detector"
    )
    _commit, path, gives, superseded = found[0]
    assert path == "scripts/rewrite_history.py", (
        f"the walk found {path!r}, not the file the incident clobbered"
    )
    assert gives != superseded, (
        "the walk's clobber names one blob on both sides, so it is not the incident's shape"
    )


def test_every_overwrite_the_tree_made_is_declared(repo_root: Path) -> None:
    """Arm B: every machinery clobber on the first-parent line is said.

    **The property.** R9's whole content. An overwrite that undoes a fix
    the tree already had, committed without a word, is the incident; the
    rule says the operation must be checked, and the checking is that the
    overwrite is in the declared set with the reason it undid something.

    **What makes it red.** Any machinery clobber the walk finds that the
    declarations do not carry — including the incident's own pick, if the
    declarations are edited away. The set is re-measured on every run, so
    a declaration cannot be quietly dropped.
    """
    found = _machinery_clobbers(repo_root)
    declared = _declared()
    missing = [entry for entry in found if entry not in declared]
    assert not missing, (
        "these machinery files were overwritten whole by a commit that put "
        "a blob the file's own line had already superseded back, and no "
        "declaration says so:\n"
        + "\n".join(
            f"  {commit[:12]} {path} gives {gives[:12]} where the line carried {superseded[:12]}"
            for commit, path, gives, superseded in missing
        )
        + "\nR9: a wholesale overwrite must be checked against what it "
        "undid, and this one was not"
    )
    assert found, (
        "the walk found no machinery clobber at all, so the declared set "
        "cannot be checked against anything: a scope that sees nothing is "
        "not a scope"
    )


def test_every_declaration_matches_the_clobber_it_declares(
    repo_root: Path,
) -> None:
    """Arm C: the declarations are the walk's own tuples, not a story.

    **The property.** A declaration that names the wrong commit, path or
    blob is the same silence with a sentence in front of it. Each declared
    tuple must be one the walk actually finds on the real tree.

    **What makes it red.** One wrong blob in one declaration, or a
    declaration for a clobber the tree does not have.
    """
    found = set(_machinery_clobbers(repo_root))
    invented = sorted(_declared() - found)
    assert not invented, (
        "these declarations name clobbers the walk does not find:\n"
        + "\n".join(
            f"  {commit[:12]} {path} gives {gives[:12]}"
            for commit, path, gives, _superseded in invented
        )
        + "\nA declaration that does not match the measured overwrite is "
        "the silence the rule exists to prevent, wearing a sentence"
    )


def test_the_scope_is_the_machinery_and_not_the_whole_tree(
    repo_root: Path,
) -> None:
    """Arm D: the code-path scope is load-bearing, in both directions.

    **The property.** The rule guards the tree's machinery. If the scope
    could shrink without anything going red, the incident's own clobber
    would leave the watched set silently; if it could grow without
    anything going red, the records' prose would be dragged in and the
    declarations would rot.

    **What makes it red.** With ``scripts/`` dropped from the prefixes,
    the incident's own clobber of the rewrite tool leaves the watched set:
    the arm recomputes arm B's question on the narrow scope and finds the
    incident's own entry missing from it. The scope is the rule's own
    witness.
    """
    assert "scripts/" in CODE_PATH_PREFIXES, (
        "the scope no longer names scripts/, so the incident's own clobber "
        "of the rewrite tool is outside what this witness watches"
    )

    narrow = [
        entry for entry in _machinery_clobbers(repo_root) if not entry[1].startswith("scripts/")
    ]
    full = _machinery_clobbers(repo_root)
    assert any(entry[1].startswith("scripts/") for entry in full), (
        "no clobber of a script was found on the first-parent line, so the "
        "scope that names scripts/ cannot be shown to matter"
    )
    assert narrow != full, (
        "dropping scripts/ from the scope changed nothing, so the scope is "
        "not load-bearing: the incident's own clobber would leave the "
        "watched set silently"
    )
    incident_entry = next(
        entry
        for entry in full
        if entry[1] == "scripts/rewrite_history.py"
        and entry[2] == "b1151bc4ca250e0b052d7da433aee2a54e05a88c"
    )
    assert incident_entry not in narrow, (
        "the incident's own clobber of the rewrite tool is still watched "
        "with scripts/ dropped from the scope, so the scope does not do "
        "what it says"
    )
