"""The revisions this repository's records cite are revisions this repository has.

``tests/test_status_consistency.py`` watches the commits the *status board* cites.
It is scoped to the board on purpose: ``UPSTREAM_REFERENCES.md`` and the ADRs
cite other projects' histories, and an allowlist that grows with each upstream
study is not a check. The acceptance records, the handoff and the plans were
left unwatched, and the delivery-line rewrite re-pointed dozens of citations in
them with a script of its own. A script that turns the wrong digit produces a
citation that looks right and names nothing, and no test in the tree went red.

What this file reads
--------------------
Every ``*.md`` under ``docs/acceptance``, ``docs/handoff`` and ``docs/plans``
-- the documents that record *this* project's own work. It also reads
``docs/UPSTREAM_REFERENCES.md``, but only as a **catalogue**: the projects whose
revisions this tree records as foreign. It writes nothing.

Which token shapes it considers
-------------------------------
A **code span** whose whole content is lower-case hex, 7 to 64 characters, or a
URL under ``github.com/gg320324492-lgtm/labcairn/{commit,tree,blob}/``. The
length decides what the token can be:

* **64 characters cannot be an object id.** A git object id is a SHA-1 digest,
  at most 40 hex characters. A 64-character token is a SHA-256 content digest -
  a fixture's hash or a record's digest - and this file does not confuse it
  with a commit. Widths of 41 or more are skipped for the same reason.
* **40 characters is judged every time.** It is either a commit, a tree, a
  blob, or nothing this repository has.
* **7 to 39 characters is judged only when this checkout resolves it.** The
  same shape is a CI run id, a content digest's prefix, an upstream
  abbreviation, or an English word inside a code span (``succeeded`` contains
  ``cceeded``). A checkout that cannot resolve such a token does not judge it;
  that is a stated blind spot, and it is why a rewrite that moves a citation
  writes the full id.

How it tells a claim about this repository from a foreign one
-------------------------------------------------------------
**Resolution comes first.** A token this repository's object database resolves
to a commit *is* a commit of this repository, whatever the prose says; a
foreign project's revision and a fixture's digest cannot resolve here. The
record's introducer then decides *what kind of object* the token is claimed to
be: ``the tree that branch commit carries``, ``The blob`` and ``^{tree}`` name
tree and blob objects, while ``commit``, ``merge``, ``run``, ``head`` and the
``**Tree:**`` field name commits. (``**Tree:**`` is this tree's word for the
workspace state a record describes, so its value is a commit despite the noun.)

**Only an unresolvable full id needs provenance.** If its unit - the markdown
block and the headings above it - names a foreign source, the token belongs to
that source and is not this repository's claim. A foreign source is a URL to a
repository other than this one, a path into the upstream clones
(``labcairn-upstreams``, ``_references``, ``.upstreams``), or a project the
catalogue pins a revision for. The catalogue is read, never copied: this file
keeps no list of foreign hashes, and it does not grow when a new revision is
quoted - only when a new project is registered, which this project already
requires of every upstream it studies. If the catalogue cannot be parsed, the
foreign citations turn red rather than passing silently.

What it does not watch
----------------------
* ``docs/adr`` and ``docs/UPSTREAM_REFERENCES.md`` themselves, whose subject is
  foreign history on purpose; ``docs/REVIEW-DOSSIER.md``, which has its own
  witness in ``tests/test_review_dossier.py``.
* Fenced code blocks: they are transcripts of command output, not claims, and
  a hash in one may be an argument passed to a tool rather than a citation.
* Blockquoted lines: they are quotations -- the owner's words, a command's
  output, a finding a review reported -- and a hash in one is quoted, not
  this repository's claim. The prose on either side of a quotation is prose
  again, and is judged.
* Prose: a sentence is not a witness. This file checks ids, paths and kinds.
* A short token this checkout cannot resolve, as above.
* A re-point to a *reachable* commit: no existence witness can tell a right
  commit from a wrong one when both are ancestors of a branch. What this file
  catches is the failure that leaves a citation naming something the tree does
  not have - a mistyped digit, an old id outside every branch, a re-point to a
  tree or a blob.

The exception list
------------------
A hash that names something this repository *deliberately no longer has* may be
declared in :data:`ABSENCES`, and every entry says what is gone and why. An
entry with no reason fails, an entry that names something still reachable from
a branch fails, and a missing full id that is neither a foreign revision nor a
declared absence fails. The list is deliberately short and is not a tolerance:
each entry is a record of a loss this project chose, not a place to silence a
wrong citation.

The guard's own arms
--------------------
Everything above is a mechanism, and each mechanism has an arm below: a token
that names nothing is a finding; a foreign revision is not; a 64-character
digest is not; a tree named as a tree is green and the same tree named as a
commit is a finding; a declared absence is green and one without a reason is
not; a repository whose branch was deleted is seen by the reachability scan.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path
from typing import Final, NamedTuple

import pytest
from deadline_support import bounded_git

#: The checkout this file lives in.
REPO: Final[Path] = Path(__file__).resolve().parents[1]

#: The documents that record this project's own work.
WATCHED: Final[tuple[Path, ...]] = (
    Path("docs") / "acceptance",
    Path("docs") / "handoff",
    Path("docs") / "plans",
)

#: The tree's own catalogue of the foreign projects it studies, and the
#: revisions it pins for them. Read as data; never edited here.
CATALOGUE: Final[Path] = Path("docs") / "UPSTREAM_REFERENCES.md"

#: This repository as a URL names it. A URL with this prefix is a claim about
#: this repository even when the prose around it says nothing.
_OURS_URL: Final[re.Pattern[str]] = re.compile(
    r"github\.com/gg320324492-lgtm/labcairn/(commit|tree|blob)/([0-9a-f]{7,40})"
)

#: A URL to a commit, tree or blob of another repository.
_FOREIGN_URL: Final[re.Pattern[str]] = re.compile(
    r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/(?:commit|tree|blob)/"
)

#: The directories the upstream clones live in. A citation that names one is
#: describing a foreign source.
_UPSTREAM_PATH: Final[re.Pattern[str]] = re.compile(
    r"labcairn-upstreams|_references/|\.upstreams/", re.IGNORECASE
)

#: A code span holding a hash, and a table row, respectively.
_SPAN: Final[re.Pattern[str]] = re.compile(r"`([0-9a-f]{7,64})`")

#: A full id written without a code span: a table cell, a command line, a
#: ``measured_at`` value. Only full widths: a bare abbreviation is a word.
_BARE: Final[re.Pattern[str]] = re.compile(r"(?<![0-9a-fA-F`])[0-9a-f]{40}(?![0-9a-fA-F`])")
_HEADING: Final[re.Pattern[str]] = re.compile(r"^(#{1,6})\s+(.*)$")
_TABLE_ROW: Final[re.Pattern[str]] = re.compile(r"^\s*\|")

#: A SHA-1 object id is 40 hex characters; anything longer is a different hash.
_OBJECT_ID: Final[int] = 40

#: The word floor for an absence's reason. A floor, not a truth check: the arm
#: below shows an entry with no reason fails, and a reader judges the rest.
_MIN_REASON_WORDS: Final[int] = 8

#: A foreign project's name is matched after removing the characters that
#: separate its words, so ``paper-qa`` matches ``PaperQA2``. A name shorter
#: than this after normalisation is not a name, it is a word.
_SHORTEST_UPSTREAM_NAME: Final[int] = 5

#: How far back the introducer is read. A noun further away than this is not
#: introducing the token.
_INTRODUCER_WINDOW: Final[int] = 240

#: The forms that name a git tree or blob **object**, as opposed to the
#: workspace state. The records use both senses of "tree": ``the tree at
#: <commit>`` and ``the tree has moved`` mean a commit, while ``the tree that
#: <commit> carries``, ``^{tree}``, ``tree equality`` and ``the blob`` mean an
#: object. Recognising the nouns alone would turn a commit into a tree; this
#: pattern recognises only the object forms.
_OBJECT_PHRASE: Final[re.Pattern[str]] = re.compile(
    r"\^\{?(?:tree|blob)\}?"
    r"|\b(?:tree|blob)\s+(?:object|equality)\b"
    r"|\bthe\s+(?:tree|blob)\s+(?:that|the|this|its|whose)\b[^`.!?\n]*?\b(?:carries|carried|holds)\b"
    r"|\bblob\b(?![:.])",
    re.IGNORECASE,
)

#: A revision, the way this tree's records introduce one when they do not say
#: which kind of object it is: a merge, a run's head, a branch, a parent.
_REVISION: Final[re.Pattern[str]] = re.compile(
    r"\b(?:commit|merge|squash|tip|branch|run|parent|head|base)\b", re.IGNORECASE
)


class Absence(NamedTuple):
    """A cited hash the repository deliberately no longer has, and why.

    ``sha`` is a full object id so the entry cannot match a shape rather than a
    thing. ``why`` says what is gone and by what act it went.
    """

    sha: str
    why: str


#: The hashes this repository's records cite that it deliberately no longer
#: has. Every entry says why. Nothing else is listed here.
#: A commit on a branch the November batch deleted.
COMMIT_ON_A_DELETED_BRANCH: Final[str] = (
    "A commit on a branch the November batch deleted. The branch is "
    "gone, so this id is in no branch's history in the published "
    "tree; the record that names it does so to describe that "
    "branch."
)

#: The ids this reason covers.
_ABSENT_COMMIT_ON_A_DELETED_BRANCH: Final[tuple[str, ...]] = (
    "09d671898fd11a0efb5e49ac50f8080c63ba314d",
    "11b84bf645e6868b979c54f7232ee48b5a525ed4",
    "1cba3c6a1e6fb1b172e5a16cf12e1a06888ef04c",
    "1e6152af1689e5ad08a1ece8c5bac3bc3d3695db",
    "3d814824fbda6f2c73485855e78a22e3f2a44aff",
    "4236d86de1251a7d022b3c841cf6a49a5d2a84e3",
    "4610c56065907be646316a74fcf630c4664552a1",
    "49217e6f5536997a0f62657c258baf5b08d5a0ed",
    "4c71d3ed462c76e1080f41aa6d765a36fff10856",
    "4d0072fe99b1729837dabedcabaef97df9668d4b",
    "526c79b94398df81da088c2fa3551790356edbe6",
    "5c449d1adb434098694df2fcb65787fe9fc26e6f",
    "6272347734461061e9af0757b07dbb406fcfcae0",
    "642062140d19f2806ca8d5fb37732f17e9a1fbc7",
    "665fbe2fe7abdfdf7f9c7f324723196debe396ee",
    "69302d2acae64c82e42f2498303a7451947653aa",
    "6939f72370666a32d7ec04a7002ea3601a1f8cd1",
    "888595dad85d9070924f47cd6fb919a4e19ad7a1",
    "8b22ec1427f68d796322468e1ac9f51ae026feed",
    "8ddd8b0fde264bf579fde5e1d4c3d9878c2322c9",
    "92d256922b1c6c21c57ac2d6c871ef1f8af55c24",
    "94324ad3009aa71225d1b5362089dd1184af65e8",
    "99458dd795dddff4edc86faf07eeb761ca4a2a18",
    "9c5e5acf60afc69042228d6603aed635186d72f3",
    "9fc17eda0a9e7dea7f3630f5113f1d05c0249ece",
    "acd530f5a3c7bcc7ae45b6a4d80c7d7006da86f3",
    "b0aac83e9c5a3f0330fa42841d9360ec3e4853f3",
    "c0b617e5b439eb2f738d53a5d5616a4eff006486",
    "c25d73ad83a4dad428d85df10d5fa651c0288f18",
    "c3410ef7553fad17d2bbf098c901c2b6ec48f2e9",
    "c625de76ce71623eab403978ddb2078c00fff408",
    "c6cc562c12bc790b93cfa7d5ed0e1bb8255b9aa0",
    "d670c2510e513e1e03a467222d3555cb8c384de1",
    "da58d514cff2e91e20d38f0bdef2011092fa3fe3",
    "da63d67093dd401cc8f53040149ffe9ab19cf55b",
    "df8c18dfc3d141e3fcd680a556cd3678e98be9b8",
    "f0a9c0029c3287db97290151d4edbf252c95f7fa",
    "f473e46cee5fcf51e4b02a240f22f415bf5af8ec",
    "f88f6b7e036a13ca1b448d9a511c461d572df1bc",
    "fd2712f590f1c93c13623f061f4c1c964deaf21f",
)

#: A blob on a path whose branch the November batch deleted.
BLOB_ON_A_DELETED_PATH: Final[str] = (
    "A blob on a path whose branch the November batch deleted. The "
    "branch is gone, so the blob is in no branch's history; the "
    "record that names it does so to describe that branch."
)

#: The ids this reason covers.
_ABSENT_BLOB_ON_A_DELETED_PATH: Final[tuple[str, ...]] = (
    "0de145661a5c63a21bd67a0e0f2b8be7b7f30805",
    "3575eeef3345149686611430c754d5715798e78b",
    "3b9d273f63a8e0b3c10381746c540a685154f96b",
    "4494f21b77a3f9832de327b45cfb17312153ffc7",
    "44de832729708da443cf550eb6216262395bc88e",
    "62b485c2825eebd95dc1b3d1af8eef80046abf78",
    "664d45d38d068897b91d36476469e859fb2f9a72",
    "694f3e48bececf03d1d927b44e869e866ebba7b4",
    "77898f6e43c7cb276f496e67773a6907e704ddc2",
    "ac357fac6f1cfe16b16f3b61d1694e7e52aa13f8",
    "b8573bc813a4fc24177d632164fc8c625cf3a0af",
    "ea6be7e6959e5448544bf85be9e6f75fde9e8436",
    "f300f07ba644b1e8954fe80175f99362abf7eed2",
)

#: A commit on a branch the November batch deleted.
COMMIT_ON_A_DELETED_BRANCH_BEFORE: Final[str] = (
    "A commit on a branch the November batch deleted. The branch is "
    "gone, so this id is in no branch's history; the record that "
    "names it does so to describe that branch."
)

#: The ids this reason covers.
_ABSENT_COMMIT_ON_A_DELETED_BRANCH_BEFORE: Final[tuple[str, ...]] = (
    "01796c96f08279784b77d88e1249ab023571d567",
    "14ae61d0c0115f4b35a533847d7d137b40adb103",
    "31e6b40fb066b59fae892d8e1697d0e53e45d29e",
    "405f6019bc7950b14fdcd896f3d241b0c2e34a8b",
    "4450b699d62e1f84b0a2f639bc3221c3a07f0449",
    "5a3e04b3be18b72b619b666cab9ae5fd73ef1245",
    "7adbc4e1a9743f21bf9f7eb7e9d4c77d9f95d60b",
    "ab20f1b7a17e7f47c1dc52d54521e220ea39de34",
)

#: The tree of a commit on a branch the November batch deleted.
TREE_OF_A_DELETED_COMMIT: Final[str] = (
    "The tree of a commit on a branch the November batch deleted. "
    "The branch is gone, so the tree is in no branch's history; the "
    "record that names it does so to describe that branch."
)

#: The ids this reason covers.
_ABSENT_TREE_OF_A_DELETED_COMMIT: Final[tuple[str, ...]] = (
    "0e7f7430f74e16edbb37fff87edf864603d5751f",
    "2d5032bf78c936ebba7a04c969ad865e07582a84",
    "340083a0f42602caae52427712a63f40587d6c86",
    "9fb664dd7be29d462bc1463510972ca5d1307657",
)

#: A tree on a branch the November batch deleted.
TREE_ON_A_DELETED_BRANCH: Final[str] = (
    "A tree on a branch the November batch deleted. The branch is "
    "gone, so this id is in no branch's history in the published "
    "tree; the record that names it does so to describe that "
    "branch."
)

#: The ids this reason covers.
_ABSENT_TREE_ON_A_DELETED_BRANCH: Final[tuple[str, ...]] = (
    "043548c2fd0a310891eaf8c777ec6429bbf7556f",
)

#: G4's branch commit, the state its acceptance record measured.
REASON_5: Final[str] = (
    "G4's branch commit, the state its acceptance record measured. "
    "The work landed by squash as d65254d, whose tree is this "
    "commit's, so this id is in no branch's history and the branch "
    "was deleted."
)

#: The ids this reason covers.
_ABSENT_REASON_5: Final[tuple[str, ...]] = ("25bad72383706e941e9ec22846f802033f6dea02",)

#: PR #195's branch commit, the head the shard costs were measured on.
REASON_6: Final[str] = (
    "PR #195's branch commit, the head the shard costs were "
    "measured on. The pull request landed by squash as b2e3661 and "
    "the branch was deleted; the record itself says this id is in "
    "no history main has."
)

#: The ids this reason covers.
_ABSENT_REASON_6: Final[tuple[str, ...]] = ("d74ac7aa98069d647c4bbdfd3299280d12d24954",)

#: The blob that carried a person's name in the delivery line.
REASON_7: Final[str] = (
    "The blob that carried a person's name in the delivery line. "
    "The line was rewritten to replace that document, so no branch "
    "or tag of the published repository reaches it; it remains in a "
    "local object store until the host-side purge the record "
    "requests."
)

#: The ids this reason covers.
_ABSENT_REASON_7: Final[tuple[str, ...]] = ("ecdfb94ce018e5c1fa2c7fc9b4348bd188b25cad",)

#: The delivery line's tip before the rewrite.
REASON_8: Final[str] = (
    "The delivery line's tip before the rewrite. The record names "
    "it only to say what became fbffd9a1: the tip was re-hashed "
    "when the leaked commit was replaced, so no branch carries this "
    "id."
)

#: The ids this reason covers.
_ABSENT_REASON_8: Final[tuple[str, ...]] = ("40609d659fc434556fbd8f88ddd8bc4c3e04f3d4",)

#: The head of PR #194's run, which failed the same way one hour later.
REASON_9: Final[str] = (
    "The head of PR #194's run, which failed the same way one hour "
    "later. It is a merge of main into that branch; the branch is "
    "gone and the commit is in no branch's history."
)

#: The ids this reason covers.
_ABSENT_REASON_9: Final[tuple[str, ...]] = ("0582cc533a8a52fe8df0e5399c703bf053427925",)

#: The id of a commit before the history rewrite re-hashed it.
REASON_10: Final[str] = (
    "The id of a commit before the history rewrite re-hashed it. "
    "The rewrite moved it, so this id is in no branch's history; "
    "the record that names it does so to show what moved, and a "
    "record that names a revision the tree lacks says so here."
)

#: The ids this reason covers.
_ABSENT_REASON_10: Final[tuple[str, ...]] = ("28e047e0471ff2e8803012518e342de6c6802b87",)

#: The leaked commit before the delivery line was rewritten.
REASON_11: Final[str] = (
    "The leaked commit before the delivery line was rewritten. The "
    "record names it only to say what became 9c7eb19: the rewrite "
    "moved it out of the branch's history, and the record asks the "
    "host to purge it. The new id is the one the line carries."
)

#: The ids this reason covers.
_ABSENT_REASON_11: Final[tuple[str, ...]] = ("a399bfb1331786bba5db4ecb9f49f064ee4a0a8e",)

#: The merge commit on PR #195's branch that the re-anchor run measured.
REASON_12: Final[str] = (
    "The merge commit on PR #195's branch that the re-anchor run "
    "measured. The branch was squash-merged and deleted, so this "
    "commit is in no branch's history."
)

#: The ids this reason covers.
_ABSENT_REASON_12: Final[tuple[str, ...]] = ("e16d82d3ce49d6859ff4c34b18e1880dc7ae417d",)

#: The re-hashed counterpart of the old main tip, on the same local line as 1f7d8930.
REASON_13: Final[str] = (
    "The re-hashed counterpart of the old main tip, on the same "
    "local line as 1f7d8930. It carries the old main's tree byte "
    "for byte, which is why the publish rehearsal measures it. No "
    "published ref reaches it, so no clone can look at it."
)

#: The ids this reason covers.
_ABSENT_REASON_13: Final[tuple[str, ...]] = ("b1781de897986b311db1b0d8ec5db237eefbf261",)

#: The tip local main named on 2026-11-30, the second rewrite run's line.
REASON_14: Final[str] = (
    "The tip local main named on 2026-11-30, the second rewrite "
    "run's line. It lives only on local branches -- no remote "
    "branch, tag or published ref reaches it -- so a clone of the "
    "repository cannot look at it. The publish rehearsal names it "
    "only to say what it measured there."
)

#: The ids this reason covers.
_ABSENT_REASON_14: Final[tuple[str, ...]] = ("1f7d8930ce8bcc4bdd484938c0ad647d454ece22",)

#: The tree that d74ac7a carries, named beside it in the record.
REASON_15: Final[str] = (
    "The tree that d74ac7a carries, named beside it in the record. "
    "It is unreachable with its commit: the branch was "
    "squash-merged and deleted, and no remaining commit carries "
    "this tree."
)

#: The ids this reason covers.
_ABSENT_REASON_15: Final[tuple[str, ...]] = ("ec260b551655eac6dfc023eb93befa853084d608",)

#: The second root the history the rewrite replaced carried.
REASON_16: Final[str] = (
    "The second root of the history the rewrite replaced: the "
    "delivery line's own redaction of the root, which carried one "
    "commit. Joining the two lineages is what made the published "
    "history one tree, and the lineage it named is no longer "
    "reachable from any branch, remote or tag."
)

#: The ids this reason covers.
_ABSENT_REASON_16: Final[tuple[str, ...]] = ("623e3ca31caba327d2f8b1af40ab67c35c7a61d3",)

#: The commit the improvisation's run was measured against.
REASON_17: Final[str] = (
    "The commit the first rewrite run was measured against, before "
    "the later work was moved onto the rewritten lineage. It is an "
    "object the tree still holds, but no branch, remote or tag "
    "reaches it: the branch that carried that run was deleted when "
    "its work landed, and the record that named the commit names "
    "it to say what was measured there."
)

#: The ids this reason covers.
_ABSENT_REASON_17: Final[tuple[str, ...]] = ("d5ff1169ce6eee752e6b390d08da7c1a4c19f970",)

#: The pull request's head, and the two commits the squash merge replaced.
REASON_18: Final[str] = (
    "The head of the pull request that carried the 2026-12-02 work, and "
    "two commits on it that the squash merge replaced. **A squash merge "
    "writes the work as one new commit**, so the commits that were on the "
    "branch are in no history that main holds: the re-measurement's run "
    "had that head, and the preload fix and the run that measured the "
    "Windows gate were on it. The records name them to say what was "
    "measured where, and the tree's own incident of 2026-11-17 "
    "(LC-P3-02) is the same shape: a squash merge rewrote the revision "
    "the costs were anchored to."
)

#: The ids this reason covers.
_ABSENT_REASON_18: Final[tuple[str, ...]] = (
    "f7e899af92679ca22a6c9da92ae14f15aa25fddf",
    "ad4222fb5d468274558eba88c1a1f57b59b68303",
    "a29f5f22f901c634379550550c40fe046de2a71f",
    "90a16b522e5f3492f7a3be2863b429cdaf4ffa38",
    "c9a8392f58d9499b360fdd8cfe903e9fd0a5db37",
    "84e7a521344f53d8f06649ce744c30f3aeddcfb3",
    "a7c512550e4fc07878b0267933cebc7c25971b3a",
)

#: The ids the pull-request refs alone reach.
REASON_19: Final[str] = (
    "The revisions that only a pull-request ref reaches. **The purge "
    "request asks the host to delete those refs**, because they are what "
    "still holds the name-bearing blobs; and the host's refs are "
    "read-only to everyone but the host, so this is a request and not an "
    "act. **Until the request is answered these revisions are reachable** "
    "-- by the pull request's own head, which is a public browsing "
    "path -- and the records that name them name them to say what was "
    "measured where. The ids below are declared absent so that the "
    "records stay honest about what a reader can and cannot be sent to; "
    "the declaration says the request is outstanding, not that the "
    "revisions were never there."
)

#: The ids this reason covers.
_ABSENT_REASON_19: Final[tuple[str, ...]] = (
    "1825d0f56134ee0911e4c718e3411bb69ab9d9cd",
    "5eee109bbb7ca3d9870f4110b680e7bc389b20cc",
    "70aa66ca0a4d008a44449849204e4b68d6f677c5",
    "8edeb8d3e936c0a405bc2460f07ad3d7dd6c0a6c",
    "9a91fe654e3b7cc4536bbc92823a55be4aa728a0",
)


#: A commit on a branch deleted when the tree was reduced to `main` alone.
#:
#: **The owner's decision of 2026-12-18: one long-lived branch.** The tree had
#: accumulated local and remote branches whose work had already landed, and
#: the records still cited the revisions they were measured on. Those
#: revisions are rewritten away by the squash merges that landed the work, so
#: deleting the branches leaves the ids in no branch's history -- the content
#: is in `main`, the citation is not resolvable.
#:
#: A full bundle of every branch as it stood before the deletion is kept
#: outside the repository at
#: `E:/labcairn-local/backups/all-branches-2026-12-18.bundle`, so the history
#: is recoverable; what this declaration says is that a reader of the
#: published tree cannot resolve the id.
COMMIT_ON_A_BRANCH_DELETED_WHEN_THE_TREE_BECAME_MAIN_ONLY: Final[str] = (
    "A commit on a branch deleted on 2026-12-18, when the tree was reduced to "
    "main alone. Its content landed through a squash merge that rewrote the "
    "id, so the id is in no branch's history; a full bundle of the branches as "
    "they stood is kept outside the repository."
)

#: A commit on a batch or card branch deleted after a squash merge in
#: December 2026. Its content is in main under the squash commit, but the
#: squash rewrote the id and the branch's deletion left it in no branch's
#: history. The acceptance records name these ids to say what was measured
#: where; this declaration says they are no longer resolvable in the tree,
#: while the objects themselves remain in the repository's object store.
COMMIT_ON_A_DELETED_BRANCH_AFTER_THE_DECEMBER_SQUASH_BATCHES: Final[str] = (
    "A commit on a branch deleted after a December 2026 squash merge. Its "
    "content is in main under the squash commit, and the id itself is in no "
    "branch's history because the squash rewrote it away; the record names it "
    "to say what was measured where."
)

#: The ids this reason covers.
_ABSENT_COMMIT_ON_A_DELETED_BRANCH_AFTER_THE_DECEMBER_SQUASH_BATCHES: Final[
    tuple[str, ...]
] = (
    "2f5493318fe0c3ee2577be08060fb69ca0ce3837",
    "5ca0c861849b1cdf3916985e3044b397d999422c",
    "86694c375eb94bf85e440af895c7efab48422c90",
    "9d515cd0e797cf1e36e3ed4d2ebcffae10302c8b",
)

#: The ids this reason covers.
_ABSENT_COMMIT_ON_A_BRANCH_DELETED_WHEN_THE_TREE_BECAME_MAIN_ONLY: Final[tuple[str, ...]] = (
    "012cae0bb470c76ba4885823d6d209c745637edd",
    "0ecc316645a1de003620bd063e18c4a8b4275d27",
    "268e3c8074b6b984483f01a4fa26138007b21d46",
    "27bc17b7a1c9414afb5a2ea99ab0314eb5388ddd",
    "2c712db07528faaa29166add642eb5f97ff26877",
    "3fb7042cd0c9710cfdcc782c119f4bcdb5896074",
    "55782cac28e70150cb2399da369802de79366374",
    "62955cf200fa0536768c3fae9b6b690b4f99fe95",
    "6d136b112483c1583172a5a5709eac99dcbf91a1",
    "a777ca848ee9153b7b69d00f437d5016fa8a0245",
    "bad6657d7ded18820a4c970001a927e3bf9a2dfc",
    "bfa82d3f79cb790bcf26246f0719f344b63822e7",
    "cbb8bb1e30d28be8077df497e0375fdb4eb5635b",
    "f0272aa0356271f9ac4dd6f9e41cda2a5afe6e19",
    "f478899650d1729a820fe15cebe9c58e9e1e3f9c",
)

#: A commit on a branch the squash-merge batch of 2026-12-15 deleted.
#:
#: **The same accident once more, and the records are what noticed it.**
#: Four revisions were named by the acceptance records and the handoff of
#: 2026-12-15 -- the curation runbook's comparison and batch-record checker
#: and the two repairs of the anchor and citation guards -- and every one of
#: them landed in `main` through a squash merge that rewrote the revision the
#: record had named. The content is in the tree (`batch_record.py`,
#: `compare.py` and the shard entries are all there); the ids are not in any
#: branch's history. **A reader following a record's citation is sent to a
#: revision that no longer exists**, which is what this declaration says out
#: loud rather than leaving the reader to discover.
COMMIT_ON_A_DELETED_BRANCH_AFTER_THE_SQUASH_BATCH_OF_DECEMBER_FIFTEEN: Final[str] = (
    "A commit on a branch the squash-merge batch of 2026-12-15 deleted. Its "
    "content is in main under the squash commit, and the id itself is in no "
    "branch's history because the squash rewrote it away; the record names it "
    "to say what was measured where."
)

#: The ids this reason covers.
_ABSENT_COMMIT_ON_A_DELETED_BRANCH_AFTER_THE_SQUASH_BATCH_OF_DECEMBER_FIFTEEN: Final[
    tuple[str, ...]
] = (
    "16422e96c54553fe25073dc1f79d8cc503a1a103",
    "19fda3d8794b836cc8b1c9fbfe0499abebb3c96b",
    "2c7f91514519ffb9246d94370889b05d696b5784",
    "33d0aaac60b81ba4a6d104737f46d8df7a994a29",
    "5e52baa77b468e1986c7e680f1d50cbcdefbb108",
    "99b6ced3457637a7c35360d678d97be14c28321c",
)

#: A commit on a branch the squash-merge batch deleted.
#:
#: **The same accident as COMMIT_ON_A_DELETED_BRANCH, one batch later.**
#: The acceptance records of December 8-14 name the branch head each batch
#: was measured on or merged from, and the owner merges by squash and then
#: deletes the branch. The squash rewrites those heads away, so the records
#: name revisions no clone can resolve; they do so to say what was measured
#: where, and the declarations below say those revisions are gone.
COMMIT_ON_A_DELETED_BRANCH_AFTER_THE_SQUASH_BATCH: Final[str] = (
    "A commit on a branch the December squash-merge batch deleted. The "
    "branch is gone and its head was rewritten into the merge commit, so "
    "this id is in no branch's history in the published tree; the record "
    "that names it does so to say what was measured on that branch."
)

#: The ids this reason covers.
_ABSENT_COMMIT_ON_A_DELETED_BRANCH_AFTER_THE_SQUASH_BATCH: Final[tuple[str, ...]] = (
    "11e8328cc1390628f36568a3abcdcbe4ed550c62",
    "2bf3a7f770acefde1fd2bbdacbf3553a94637ec2",
    "31e1ce8f3c664361e93840bce43752987ad5d39a",
    "404f813ec06c971a06b28cf068ebdf0ad7a1714d",
    "40e73dbb6dc536b17a56cc063eeafe8cec9fc219",
    "41c5dc8dc96e3e42d26c39a46cc4ab81257bf6e8",
    "4342f84d0529b3fd7ea61cfdc084f7fdf9611fab",
    "44b82b8b951233425b880cef981f94c9fa501d9e",
    "48da91e9aca0bab278324de14bb5819c4793d12b",
    "4a154ecb7c69bc383e6f6b754d9be9ccc5c01474",
    "5474bb343894bc308e889fd10d6c7c9ff586c08d",
    "6bb21fb49f657d4d60b13c73d5d6cdfa9d68e79b",
    "6ecf5b4f2e55debcdf80fbc13bd7f9edc9789a3a",
    "6fe07fddefa54c8d41fca4557889cc5147dbd7b7",
    "789d48097a0f653dcf1bbce2a60aaa1adbae08d9",
    "7acecb741c72a7aa4f9b68e5b0f981148d83bd32",
    "84ea4fa582ad39f7b16e6d655eed5a59fb942871",
    "8816215809a187428573350aec2e71596e06dc50",
    "88b428902b05f99ff450eef83d6f62c21d3c4ec6",
    "891bc4de46484d7862f9d7aa6aa1ff1d6c4e527b",
    "90a481854cdac53f1f789d63c4f310ed2029aebc",
    "940b88983b9991e93eb297d5ccca57b7d6f604ca",
    "af7308ecae8b5209f938c9f485a7801431223ba0",
    "b06c394b715eddd5deffd95269dd019ba9c1f009",
    "b176e1525232c37d3337da4ecd340f561d068ddf",
    "bebdd2c2cd9010fc96f6ac22bd87fe089c3f0477",
    "c06e98e7a0e0c1d15e2e0c8de0bac4bb6d009a22",
    "c120ba7a9a81275fbe6e13754072da8c97b7b397",
    "c820c722e23a4c6ad845571819ad3899322dd159",
    "e4ea89ee12ce4c8a2174dc366aa6854aac6ff8a1",
    "f7b74f4ef21a55edc42d159e319c05b70faaeab8",
    "ff48ead0924f951813a1e36faae4557e1d957126",
)


def _absent(reason: str, *shas: str) -> tuple[Absence, ...]:
    """The absences one reason covers."""
    return tuple(Absence(sha=sha, why=reason) for sha in shas)


#: Every id this repository's records cite that it deliberately no
#: longer has, each under the reason it is gone.
ABSENCES: Final[tuple[Absence, ...]] = (
    *_absent(COMMIT_ON_A_DELETED_BRANCH, *_ABSENT_COMMIT_ON_A_DELETED_BRANCH),
    *_absent(BLOB_ON_A_DELETED_PATH, *_ABSENT_BLOB_ON_A_DELETED_PATH),
    *_absent(COMMIT_ON_A_DELETED_BRANCH_BEFORE, *_ABSENT_COMMIT_ON_A_DELETED_BRANCH_BEFORE),
    *_absent(TREE_OF_A_DELETED_COMMIT, *_ABSENT_TREE_OF_A_DELETED_COMMIT),
    *_absent(TREE_ON_A_DELETED_BRANCH, *_ABSENT_TREE_ON_A_DELETED_BRANCH),
    *_absent(REASON_5, *_ABSENT_REASON_5),
    *_absent(REASON_6, *_ABSENT_REASON_6),
    *_absent(REASON_7, *_ABSENT_REASON_7),
    *_absent(REASON_8, *_ABSENT_REASON_8),
    *_absent(REASON_9, *_ABSENT_REASON_9),
    *_absent(REASON_10, *_ABSENT_REASON_10),
    *_absent(REASON_11, *_ABSENT_REASON_11),
    *_absent(REASON_12, *_ABSENT_REASON_12),
    *_absent(REASON_13, *_ABSENT_REASON_13),
    *_absent(REASON_14, *_ABSENT_REASON_14),
    *_absent(REASON_15, *_ABSENT_REASON_15),
    *_absent(REASON_16, *_ABSENT_REASON_16),
    *_absent(REASON_17, *_ABSENT_REASON_17),
    *_absent(REASON_18, *_ABSENT_REASON_18),
    *_absent(REASON_19, *_ABSENT_REASON_19),
    *_absent(
        COMMIT_ON_A_DELETED_BRANCH_AFTER_THE_SQUASH_BATCH,
        *_ABSENT_COMMIT_ON_A_DELETED_BRANCH_AFTER_THE_SQUASH_BATCH,
    ),
    *_absent(
        COMMIT_ON_A_DELETED_BRANCH_AFTER_THE_SQUASH_BATCH_OF_DECEMBER_FIFTEEN,
        *_ABSENT_COMMIT_ON_A_DELETED_BRANCH_AFTER_THE_SQUASH_BATCH_OF_DECEMBER_FIFTEEN,
    ),
    *_absent(
        COMMIT_ON_A_BRANCH_DELETED_WHEN_THE_TREE_BECAME_MAIN_ONLY,
        *_ABSENT_COMMIT_ON_A_BRANCH_DELETED_WHEN_THE_TREE_BECAME_MAIN_ONLY,
    ),
    *_absent(
        COMMIT_ON_A_DELETED_BRANCH_AFTER_THE_DECEMBER_SQUASH_BATCHES,
        *_ABSENT_COMMIT_ON_A_DELETED_BRANCH_AFTER_THE_DECEMBER_SQUASH_BATCHES,
    ),
)

#: The absence ids, for the judge to consult without re-parsing the reasons.
_ABSENT_IDS: Final[frozenset[str]] = frozenset(absence.sha for absence in ABSENCES)

#: What the scan found on 2026-11-28 at ``71b1249``: 196 documents and the
#: token and commit counts below, rounded down. The floor is what a scan that
#: stopped reading the tree would fall through; it is not a claim that these
#: numbers cannot change.
_DOCUMENT_FLOOR: Final[int] = 190
_TOKEN_FLOOR: Final[int] = 600
_COMMIT_FLOOR: Final[int] = 400


class Finding(NamedTuple):
    """A citation that names something this repository does not have."""

    path: str
    line: int
    token: str
    why: str


class World(NamedTuple):
    """What the judge needs to know about a repository, read once."""

    objects: Mapping[str, tuple[str | None, str | None]]
    reachable: frozenset[str]
    upstream: frozenset[str]


class _Context(NamedTuple):
    number: int
    line: str
    block: str
    headings: str
    before: str


def _git(root: Path, *args: str, stdin: str | None = None) -> str:
    """Run one git command in ``root`` and return its standard output."""
    completed = bounded_git(
        ["git", *args],
        cwd=root,
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return completed.stdout


def _normalise(value: str) -> str:
    """Lower-case ``value`` with the separators of a project name removed."""
    return re.sub(r"[-_.\s`*]", "", value.lower())


def _object_index(root: Path, tokens: Iterable[str]) -> dict[str, tuple[str | None, str | None]]:
    """Resolve every token in one pass: token -> (full id or None, object kind).

    An abbreviation that resolves ambiguously, and a name that does not exist,
    both come back with no id: only an unambiguous object is judged.
    """
    ordered = sorted(set(tokens))
    if not ordered:
        return {}
    output = _git(
        root,
        "cat-file",
        "--batch-check=%(objectname) %(objecttype)",
        stdin="\n".join(ordered) + "\n",
    )
    index: dict[str, tuple[str | None, str | None]] = {}
    for token, line in zip(ordered, output.splitlines(), strict=True):
        fields = line.split()
        if len(fields) == 2 and fields[1] in {"commit", "tree", "blob"}:
            index[token] = (fields[0], fields[1])
        else:
            index[token] = (None, None)
    return index


def _reachable_objects(root: Path) -> frozenset[str]:
    """Every object reachable from the refs a clone of this repository carries.

    ``HEAD``, the remote branches and the tags. **Local branches other than the
    one checked out are not included**: a window's unpushed branch is not a
    place a clone can look, and a branch cut before a rewrite can still hold an
    object the rewritten line deliberately dropped. Pull request refs, backup
    refs, the stash and the reflog are excluded for the same reason.
    """
    refs = ["HEAD"]
    listing = _git(root, "for-each-ref", "--format=%(refname)", "refs/remotes", "refs/tags")
    refs.extend(line for line in listing.splitlines() if line)
    objects = _git(root, "rev-list", "--objects", *refs)
    return frozenset(line.split(" ", 1)[0] for line in objects.splitlines() if line)


def _upstream_names(catalogue: str) -> frozenset[str]:
    """The foreign projects the catalogue pins a revision for.

    A row of a table counts when its first cell names a project and the row
    carries a hex token: that is the catalogue's shape for a studied revision.
    Read from the file rather than copied here, so a newly registered project
    is recognised without editing this witness.
    """
    names: set[str] = set()
    for line in catalogue.splitlines():
        if not _TABLE_ROW.match(line) or _SPAN.search(line) is None:
            continue
        cells = line.strip().strip("|").split("|")
        if len(cells) < 2:
            continue
        first = cells[0].strip().strip("`*").strip()
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{2,}", first):
            normalised = _normalise(first)
            if len(normalised) >= _SHORTEST_UPSTREAM_NAME:
                names.add(normalised)
    return frozenset(names)


def _contexts(text: str) -> Iterator[_Context]:
    """Every non-empty line outside a fenced block, with its block and headings.

    A *block* is the run of non-empty lines a markdown reader would see as one
    paragraph, table or list. Fenced blocks are dropped: they are transcripts
    of command output, not claims, and a ``#`` line in one is a shell comment
    rather than a heading. ``before`` is the block's text up to the line, so a
    token's introducer can be read without guessing boundaries.
    """
    blocks: list[list[tuple[int, str]]] = []
    current: list[tuple[int, str]] = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            if current:
                blocks.append(current)
                current = []
            continue
        if in_fence:
            continue
        if line.lstrip().startswith(">"):
            # A quoted line is quoted material -- the owner's words, a
            # command's output, a finding a review reported -- and a hash in
            # one is quoted rather than claimed. The quoted lines are their
            # own block, so the prose on either side of them is prose again.
            if current:
                blocks.append(current)
                current = []
            continue
        if line.strip():
            current.append((number, line))
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)

    headings: list[tuple[int, str]] = []
    for block in blocks:
        for _, line in block:
            heading = _HEADING.match(line)
            if heading:
                level = len(heading.group(1))
                headings = [(depth, title) for depth, title in headings if depth < level]
                headings.append((level, heading.group(2)))
        block_text = "\n".join(line for _, line in block)
        heading_text = "\n".join(title for _, title in headings)
        before = ""
        for number, line in block:
            yield _Context(number, line, block_text, heading_text, before)
            before += line + "\n"


def _introduced_as(before: str) -> str:
    """``commit``, ``tree`` or ``blob``: what the text says the token names.

    Only an **object phrase** names a tree or blob: ``the tree that <commit>
    carries``, ``^{tree}``, ``tree equality``, ``the blob``. Plain ``the tree``
    is this tree's word for the workspace state, and its value is a commit, so
    the default is a commit and the object phrase has to earn the exception. A
    noun inside the object phrase (``branch commit`` in ``the tree that branch
    commit carries``) does not override it; a noun that starts after the phrase
    does, because a new claim has begun.
    """
    line_prefix = before.rsplit("\n", 1)[-1]
    if line_prefix.lstrip().startswith("|"):
        cells = line_prefix.split("|")
        introducer = cells[-2] if len(cells) >= 2 else ""
    else:
        introducer = before
    boundaries = [match.end() for match in re.finditer(r"[.!?](?:\s|$)", introducer)]
    start = max(boundaries[-1] if boundaries else 0, len(introducer) - _INTRODUCER_WINDOW)
    window = introducer[start:]
    object_match: re.Match[str] | None = None
    for match in _OBJECT_PHRASE.finditer(window):
        object_match = match
    revision_match: re.Match[str] | None = None
    for match in _REVISION.finditer(window):
        revision_match = match
    if object_match is not None and (
        revision_match is None or revision_match.start() < object_match.end()
    ):
        return "blob" if "blob" in object_match.group(0).lower() else "tree"
    return "commit"


def _names_a_foreign_source(block: str, headings: str, upstream: frozenset[str]) -> bool:
    """Whether the citation's unit names a source other than this repository."""
    unit = block + "\n" + headings
    normalised = _normalise(unit)
    if any(name in normalised for name in upstream):
        return True
    if _UPSTREAM_PATH.search(unit):
        return True
    return any(
        (match.group(1).lower(), match.group(2).lower()) != ("gg320324492-lgtm", "labcairn")
        for match in _FOREIGN_URL.finditer(unit)
    )


def _documents(root: Path = REPO) -> list[Path]:
    """Every markdown document that records this project's own work."""
    documents: list[Path] = []
    for directory in WATCHED:
        documents.extend(sorted((root / directory).glob("*.md")))
    return documents


def _line_citations(line: str) -> Iterator[tuple[str, int, str | None]]:
    """The tokens one line cites: ``(token, offset, kind from a URL or None)``.

    A token inside a code span or a URL is not also read as a bare token, so
    one citation is judged once.
    """
    covered: list[tuple[int, int]] = []
    for match in _SPAN.finditer(line):
        covered.append(match.span())
        yield match.group(1), match.start(1), None
    for match in _OURS_URL.finditer(line):
        covered.append(match.span())
        yield match.group(2), match.start(2), match.group(1)
    for match in _BARE.finditer(line):
        if any(start <= match.start() and match.end() <= end for start, end in covered):
            continue
        yield match.group(0), match.start(), None


def _tokens(text: str) -> set[str]:
    """Every token shape this witness considers in one document."""
    tokens: set[str] = set()
    for context in _contexts(text):
        tokens.update(token for token, _, _ in _line_citations(context.line))
    return tokens


def _findings(
    path: str,
    text: str,
    world: World,
    absences: frozenset[str] = _ABSENT_IDS,
) -> list[Finding]:
    """Every citation in ``text`` that names something this tree does not have."""
    findings: list[Finding] = []
    for context in _contexts(text):
        for token, offset, url_kind in _line_citations(context.line):
            finding = _judge(path, context, token, offset, url_kind, world, absences)
            if finding is not None:
                findings.append(finding)
    return findings


def _judge(
    path: str,
    context: _Context,
    token: str,
    offset: int,
    url_kind: str | None,
    world: World,
    absences: frozenset[str],
) -> Finding | None:
    """One citation, judged. Returns the finding, or ``None`` for a green one."""
    length = len(token)
    if length > _OBJECT_ID:
        return None
    resolved, actual = world.objects.get(token, (None, None))
    if resolved is None and length < _OBJECT_ID:
        return None
    if resolved is not None and resolved in absences:
        return None
    if resolved is None:
        if token in absences:
            return None
        if _names_a_foreign_source(context.block, context.headings, world.upstream):
            return None
        return Finding(path, context.number, token, "names no object in this repository")
    claimed = url_kind or _introduced_as(context.before + context.line[:offset])
    if actual != claimed:
        return Finding(
            path,
            context.number,
            token,
            f"names a {actual}, where the record claims a {claimed}",
        )
    if resolved not in world.reachable:
        return Finding(
            path,
            context.number,
            token,
            f"the {actual} is reachable from no branch, remote or tag",
        )
    return None


def _world(root: Path, documents: Iterable[Path]) -> World:
    """Read the repository and its catalogue once, for every document."""
    tokens: set[str] = set()
    for document in documents:
        tokens.update(_tokens(document.read_text(encoding="utf-8")))
    return World(
        objects=_object_index(root, tokens),
        reachable=_reachable_objects(root),
        upstream=_upstream_names((root / CATALOGUE).read_text(encoding="utf-8")),
    )


def _absence_fault(absence: Absence) -> str | None:
    """Why ``absence`` is not a valid declaration, or ``None`` when it is."""
    if not re.fullmatch(r"[0-9a-f]{40}", absence.sha):
        return f"{absence.sha!r} is not a full object id"
    if len(absence.why.split()) < _MIN_REASON_WORDS:
        return f"{absence.sha} does not say why it is gone"
    return None


# --------------------------------------------------------------------------
# the witness
# --------------------------------------------------------------------------


def test_every_revision_the_records_cite_is_one_this_repository_has() -> None:
    """The property: no full id names a thing this tree does not have."""
    if _git(REPO, "rev-parse", "--is-shallow-repository").strip() == "true":
        pytest.skip("shallow checkout; reachability cannot be measured")
    documents = _documents()
    world = _world(REPO, documents)
    findings = [
        finding
        for document in documents
        for finding in _findings(
            document.relative_to(REPO).as_posix(),
            document.read_text(encoding="utf-8"),
            world,
        )
    ]
    assert not findings, (
        f"{len(findings)} citation(s) name something this repository does not "
        "have and are not declared as gone:\n"
        + "\n".join(f"  {f.path}:{f.line}: {f.token!r} {f.why}" for f in findings)
    )


def test_the_scan_reads_the_records_it_claims_to() -> None:
    """No arm above may pass by reading nothing."""
    documents = _documents()
    texts = [document.read_text(encoding="utf-8") for document in documents]
    tokens: set[str] = set()
    for text in texts:
        tokens.update(_tokens(text))
    world = _world(REPO, documents)
    commits = {
        full
        for full, kind in world.objects.values()
        if kind == "commit" and full is not None and full in world.reachable
    }
    assert len(documents) >= _DOCUMENT_FLOOR, (
        f"{len(documents)} documents read, below the measured floor of {_DOCUMENT_FLOOR}"
    )
    assert len(tokens) >= _TOKEN_FLOOR, (
        f"{len(tokens)} tokens read, below the measured floor of {_TOKEN_FLOOR}"
    )
    assert len(commits) >= _COMMIT_FLOOR, (
        f"{len(commits)} distinct commits cited, below the measured floor of {_COMMIT_FLOOR}"
    )
    assert sum(1 for document in documents if _tokens(document.read_text(encoding="utf-8"))) >= (
        _DOCUMENT_FLOOR // 2
    ), "fewer than half the documents carry a citation"


def test_the_upstream_catalogue_is_readable() -> None:
    """The catalogue is this witness's only source of foreign names."""
    names = _upstream_names((REPO / CATALOGUE).read_text(encoding="utf-8"))
    assert len(names) >= _SHORTEST_UPSTREAM_NAME, (
        f"the catalogue yielded {len(names)} foreign project names; the parser "
        "or the catalogue changed shape, and foreign citations would turn red"
    )


# --------------------------------------------------------------------------
# the exception list
# --------------------------------------------------------------------------


def test_every_declared_absence_says_what_is_gone_and_why() -> None:
    faults = [fault for absence in ABSENCES if (fault := _absence_fault(absence)) is not None]
    assert not faults, "\n".join(faults)


def test_no_absence_is_declared_twice() -> None:
    ids = [absence.sha for absence in ABSENCES]
    assert len(ids) == len(set(ids)), "an absence is declared twice"


def test_a_declared_absence_names_something_the_repository_no_longer_has() -> None:
    """An exception for an object a branch still reaches is dead weight."""
    index = _object_index(REPO, [absence.sha for absence in ABSENCES])
    reachable = _reachable_objects(REPO)
    for absence in ABSENCES:
        resolved, _kind = index[absence.sha]
        assert resolved is None or resolved not in reachable, (
            f"{absence.sha} is declared gone but is reachable from a branch, "
            "remote or tag; remove the exception"
        )


# --------------------------------------------------------------------------
# the arms: each mechanism, shown to decide
# --------------------------------------------------------------------------


def test_a_full_id_that_names_nothing_is_a_finding() -> None:
    token = "0" * 40
    world = World(objects={}, reachable=frozenset(), upstream=frozenset())
    findings = _findings("synthetic.md", f"At `{token}`, the gate ran.\n", world)
    assert [finding.token for finding in findings] == [token]
    assert "names no object" in findings[0].why


def test_a_quoted_hash_is_quoted_material_and_not_a_claim() -> None:
    """A quoted line is a quotation; the same token in prose is a finding.

    Both directions, because the rule that skips a quotation and the rule
    that judges prose are one mechanism: a witness that skipped every hash
    would pass over a wrong citation, and one that judged every hash would
    report the evidence a review quoted.
    """
    token = "0" * 40
    world = World(objects={}, reachable=frozenset(), upstream=frozenset())
    quoted = f"> the review reported: `{token}` names nothing here.\n"
    assert not _findings("synthetic.md", quoted, world)
    findings = _findings("synthetic.md", f"At `{token}`, the gate ran.\n", world)
    assert [finding.token for finding in findings] == [token]


def test_a_foreign_revision_is_not_a_claim_about_this_repository() -> None:
    """Both directions: the marker decides, and its absence is a finding."""
    token = "f" * 40
    names = _upstream_names((REPO / CATALOGUE).read_text(encoding="utf-8"))
    assert names, "the catalogue must name at least one foreign project"
    name = sorted(names)[0]
    world = World(objects={}, reachable=frozenset(), upstream=names)
    assert not _findings("synthetic.md", f"A revision of {name} at `{token}`.\n", world)
    findings = _findings("synthetic.md", f"A revision at `{token}`.\n", world)
    assert [finding.token for finding in findings] == [token]


def test_a_content_digest_is_not_a_commit_citation() -> None:
    """A 64-character digest is a SHA-256, and no object id has that width."""
    token = "a" * 64
    world = World(objects={}, reachable=frozenset(), upstream=frozenset())
    assert not _findings("synthetic.md", f"sha256 `{token}`\n", world)
    findings = _findings("synthetic.md", f"At `{token[:40]}`.\n", world)
    assert [finding.token for finding in findings] == [token[:40]]


def test_a_tree_named_as_a_tree_is_green_and_as_a_commit_is_a_finding() -> None:
    token = "b" * 40
    world = World(
        objects={token: (token, "tree")}, reachable=frozenset({token}), upstream=frozenset()
    )
    assert not _findings("synthetic.md", f"| the tree that commit carries | `{token}` |\n", world)
    findings = _findings("synthetic.md", f"At `{token}`, the run started.\n", world)
    assert [finding.token for finding in findings] == [token]
    assert "names a tree" in findings[0].why


def test_the_tree_field_names_a_commit_even_though_its_noun_is_tree() -> None:
    token = "c" * 40
    world = World(
        objects={token: (token, "tree")}, reachable=frozenset({token}), upstream=frozenset()
    )
    findings = _findings("synthetic.md", f"**Tree:** `{token}`\n", world)
    assert [finding.token for finding in findings] == [token]


def test_a_commit_no_branch_reaches_is_a_finding() -> None:
    token = "d" * 40
    world = World(objects={token: (token, "commit")}, reachable=frozenset(), upstream=frozenset())
    findings = _findings("synthetic.md", f"At `{token}`, the gate ran.\n", world)
    assert [finding.token for finding in findings] == [token]
    assert "reachable from no branch" in findings[0].why
    reached = world._replace(reachable=frozenset({token}))
    assert not _findings("synthetic.md", f"At `{token}`, the gate ran.\n", reached)


def test_a_url_to_this_repository_is_a_claim_even_without_prose() -> None:
    token = "e" * 40
    world = World(objects={}, reachable=frozenset(), upstream=frozenset())
    link = f"https://github.com/gg320324492-lgtm/labcairn/commit/{token}"
    findings = _findings("synthetic.md", f"[the commit]({link})\n", world)
    assert [finding.token for finding in findings] == [token]


def test_a_declared_absence_is_green_and_an_undeclared_one_is_not() -> None:
    absent = ABSENCES[0].sha
    world = World(objects={}, reachable=frozenset(), upstream=frozenset())
    assert not _findings("synthetic.md", f"At `{absent}`.\n", world)
    undeclared = "1" * 40
    findings = _findings("synthetic.md", f"At `{undeclared}`.\n", world)
    assert [finding.token for finding in findings] == [undeclared]


def test_an_absence_with_no_reason_is_a_fault() -> None:
    reason = "It was rewritten out of the delivery line by the remedy."
    assert _absence_fault(Absence(sha="2" * 40, why="")) is not None
    assert _absence_fault(Absence(sha="2" * 40, why="gone")) is not None
    assert _absence_fault(Absence(sha="2" * 40, why=reason)) is None
    assert _absence_fault(Absence(sha="abc", why=reason)) is not None


# --------------------------------------------------------------------------
# the mechanisms, against a repository built for the purpose
# --------------------------------------------------------------------------


def _temp_repository(root: Path) -> tuple[str, str]:
    """A repository with a commit no branch reaches, and the object id."""
    _git(root, "init", "-q")
    config = ("-c", "user.name=Witness", "-c", "user.email=witness@example.invalid")
    for name, body in (("one.txt", "one\n"), ("two.txt", "two\n")):
        (root / name).write_text(body, encoding="utf-8")
        _git(root, *config, "add", name)
        _git(root, *config, "commit", "-q", "-m", name)
    orphan = _git(root, "rev-parse", "HEAD").strip()
    _git(root, "reset", "--hard", "HEAD~1")
    head = _git(root, "rev-parse", "HEAD").strip()
    return orphan, head


def test_the_reachability_scan_does_not_see_a_commit_no_branch_reaches(
    tmp_path: Path,
) -> None:
    """The mechanism, measured: a deleted branch leaves an unreachable object."""
    orphan, head = _temp_repository(tmp_path)
    reachable = _reachable_objects(tmp_path)
    assert head in reachable
    assert orphan not in reachable
    index = _object_index(tmp_path, [orphan])
    assert index[orphan] == (orphan, "commit"), (
        "the object must still be in the store for this arm to mean anything"
    )
    world = World(objects=index, reachable=reachable, upstream=frozenset())
    findings = _findings("synthetic.md", f"At `{orphan}`.\n", world)
    assert [finding.token for finding in findings] == [orphan]
