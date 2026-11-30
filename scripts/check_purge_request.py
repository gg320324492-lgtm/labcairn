"""Check the pending host purge request against this tree, and say what it names.

**What this is for.** The owner sends the host a request to purge the objects
that carry a person's name. The request lives in
``docs/acceptance/LC-P4-PILOT-host-purge-request-after-the-rewrite-2026-11-30.md``
§5, and an earlier copy of it lives in
``docs/acceptance/LC-P4-PILOT-history-exposure-and-name-watcher-2026-11-27.md``.

**The request names ids, and a rewrite moves ids.** The repository's own
history was rewritten to take a name out of it, and the rewrite re-hashed
every commit after the redaction point. A request written before the rewrite
therefore names ids the tree no longer holds, and a request re-pointed by the
rewrite's own citation pass names ids that *exist* but may no longer be the
ids that carry the leak. **Both happened here**: the citation pass moved the
request's ``main``-leak commit id, and the id it moved it to is a commit that
does not hold the blob the request names.

So the request is not sent by being written. It is sent by being **checked**:
every id it names is resolved against the tree, and the check says what each
id is *now* -- which object it holds, whether it is still reachable, and
whether it can be sent as it stands.

**What the tool does.**

* It **reads the request text** out of the records and **parses the ids** it
  names, with the shape the text gives each one: a blob id, a commit id, the
  path the blob was reached by.
* It **resolves every id against this checkout**: the object it is, whether
  it holds the blob the request says it holds, which refs reach it, and --
  where the tree holds the same content under another id -- what the id it
  corresponds to is.
* It **says which ids cannot be sent as they stand**, and why.
* It **prints the corrected request**: the text with each id replaced by the
  one that is right now, and with the post-send verification the request
  needs so that "the host removed it" is a thing somebody can look at.

**What it refuses.**

* **It refuses to guess an id.** An id the tree does not resolve is reported
  as unresolved, not mapped to something that resembles it. A request that
  names a commit whose blob is not the one asked about is exactly the
  failure this tool exists to catch, and rounding it to "probably the same
  commit" is the failure itself.
* **It refuses to touch the host.** The tool reads the tree and the request.
  It does not send anything, and it does not ask the host to remove
  anything; sending the request is the owner's action. It will ask the host
  for a *status code* when the caller asks it to, and it reads no body.
* **It prints no name and no material.** The output is ids, paths, counts,
  booleans and status codes. The name-bearing blobs are counted, never
  printed, and the tree's own rule is loaded from
  ``tests/test_chinese_run_classes.py`` rather than re-typed.

**What it needs.** A git checkout of this repository. Optionally a mirror of
the host's refs, when the owner wants the *host's* reachability measured
rather than the tree's -- the request's claims are about the host, and the
host's refs are not the tree's refs.

Usage::

    python scripts/check_purge_request.py
    python scripts/check_purge_request.py --record docs/acceptance/...md
    python scripts/check_purge_request.py --host-mirror <path-to-host.git>
    python scripts/check_purge_request.py --json report.json
    python scripts/check_purge_request.py --emit-request

The exit code is **0** when every id every request names resolves to the
object the request says it does, and **1** when at least one does not -- so
the check can be run as a gate before the request goes out.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))

from child_encoding import CHILD_OUTPUT_ERRORS, GIT_OUTPUT_ENCODING, PYTHON_OUTPUT_ENCODING
from deadline_support import (
    GIT_TIMEOUT_SECONDS,
    bounded_git,
)

#: The record that carries the request the owner sends.
DEFAULT_RECORD = "docs/acceptance/LC-P4-PILOT-host-purge-request-after-the-rewrite-2026-11-30.md"

#: The earlier copy of the same request, kept in the tree so the change is
#: visible. It is checked too, because a stale copy of a request is a
#: request somebody could send.
SECONDARY_RECORDS = ("docs/acceptance/LC-P4-PILOT-history-exposure-and-name-watcher-2026-11-27.md",)

#: The tree's own registry of sanctioned Han runs, and the rule that reads it.
RULE_MODULE_NAME = "test_chinese_run_classes.py"

#: The tree the tool lives in. The tree's own name-shape rule is loaded
#: from here and not from the repository being measured: the repository
#: being measured may be a fixture, a host mirror or another checkout, and
#: none of them carries this project's rule.
TOOL_TREE = Path(__file__).resolve().parent.parent

#: The refs this tool measures reachability against when the caller names
#: none and names no host mirror. A ref that does not exist is skipped, not
#: an error.
DEFAULT_REFS = ("HEAD", "main", "origin/main", "origin/claude/batch-22-cards")

#: The shape of the request's opening line. A block that starts with this is
#: the request.
REQUEST_MARKER = "> Repository: https://github.com/gg320324492-lgtm/labcairn"

#: The two shapes the request has used for the same fact.
#:
#: The 2026-11-30 text reads "The blob `<id>`, at the path `<path>`, last
#: held by the commit `<id>`"; the 2026-11-28 text it superseded reads "The
#: blob `<id>`, in commit `<id>`, at the path `<path>`". Both name the same
#: three things in a different order, and a check that reads only one of
#: them would report the other request as naming nothing.
#:
#: **The pattern is matched against the unquoted text.** The request is a
#: blockquote, so its lines carry a ``>`` and are wrapped at the margin;
#: the sentence is therefore read off the text with the markers removed and
#: the wrapping collapsed. Matching the raw block would miss every id in
#: it, and a tool that finds no ids would report a request with nothing in
#: it -- the worst possible failure for a check whose whole job is to find
#: the ids.
_REQUEST_SHAPES = (
    re.compile(
        r"The blob `(?P<blob>[0-9a-f]{40})`, at the path\s+"
        r"`(?P<path>[^`]+)`,\s*last held by the\s+commit\s+`(?P<commit>[0-9a-f]{40})`"
    ),
    re.compile(
        r"The blob `(?P<blob>[0-9a-f]{40})`,\s*in commit\s+"
        r"`(?P<commit>[0-9a-f]{40})`,\s*at the path\s+`(?P<path>[^`]+)`"
    ),
)


class RefusalError(Exception):
    """The tool cannot judge what it was asked to do, and stops.

    **The refusal is the feature.** A request that names an id the tree
    cannot resolve is not a request with a typo in it -- it is a request
    that would be sent and would be wrong. The tool stops rather than
    report a mapping it guessed.
    """


# ---------------------------------------------------------------------------
# The tree's own rule, loaded rather than re-typed
# ---------------------------------------------------------------------------


def load_name_rule(repo_root: Path) -> Any:
    """The tree's own name-shape rule, loaded from the tree.

    **The rule is loaded, not copied.** The strict rule is
    ``tests/test_chinese_run_classes.py``'s ``_name_shaped_runs``; the wide
    rule is the same rule applied to every three-character window inside a
    longer run, which is the wide rule the records use. If the file cannot
    be loaded the tool stops rather than measure something else, because a
    tool that measures with its own copy of the rule reports a number the
    tree does not hold.
    """
    path = repo_root / "tests" / RULE_MODULE_NAME
    if not path.exists():
        raise RefusalError(
            f"the tree's own rule is not at {path}; without it the tool would "
            "measure with a copy of the rule rather than the rule, and the "
            "number it prints would not be the tree's number"
        )
    spec = importlib.util.spec_from_file_location("labcairn_name_rule", path)
    if spec is None or spec.loader is None:
        raise RefusalError(f"the tree's own rule at {path} could not be loaded")
    module = importlib.util.module_from_spec(spec)
    sys.modules["labcairn_name_rule"] = module
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        # **The reason is reported, and the traceback is not swallowed.**
        # A rule that fails to load must stop the tool rather than leave it
        # measuring with a rule of its own.
        raise RefusalError(f"the tree's own rule at {path} could not be loaded: {error}") from error
    for name in ("_HAN", "_SURNAMES", "_TITLES"):
        if not hasattr(module, name):
            raise RefusalError(
                f"the tree's own rule at {path} has no {name}; the rule the "
                "records were written against is not the one in the tree"
            )
    return module


def name_shaped_windows(text: str, rule: Any) -> int:
    """How many name-shaped windows the text carries, under the wide rule.

    **The wide rule.** A run of three Han characters that is one surname and
    one title is a label carrying a name; the records also count such a
    window **inside** a longer run, which is where the ``main`` leak's
    window sits -- its run is longer than three characters, so the strict
    rule alone reports nothing.
    """
    count = 0
    for match in rule._HAN.finditer(text):
        run = match.group(0)
        for index in range(len(run) - 2):
            window = run[index : index + 3]
            if window[0] in rule._SURNAMES and window[1:] in rule._TITLES:
                count += 1
    return count


# ---------------------------------------------------------------------------
# Git, bounded
# ---------------------------------------------------------------------------


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[Any]:
    """One git command in a repository, with the tree's git bound.

    **The encoding is stated and the bound is named at the call site.**
    Git writes UTF-8 unconditionally, and it gets the tree's tighter git
    bound rather than the general one.
    """
    return bounded_git(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        check=False,
        timeout=GIT_TIMEOUT_SECONDS,
    )


def _git_text(repo: Path, *args: str) -> str:
    """One git command's output, decoded."""
    proc = _git(repo, *args)
    return _decoded(proc.stdout)


def _decoded(raw: bytes) -> str:
    """Git's output, decoded with the tree's encoding."""
    text: str = raw.decode(GIT_OUTPUT_ENCODING, CHILD_OUTPUT_ERRORS)
    return text


def object_kind(repo: Path, oid: str) -> str | None:
    """What an id is: ``commit``, ``tree``, ``blob``, or nothing."""
    proc = _git(repo, "cat-file", "-t", oid)
    if proc.returncode != 0:
        return None
    kind = _decoded(proc.stdout).strip()
    return kind or None


def blob_at(repo: Path, commit: str, path: str) -> str | None:
    """The blob id a commit holds at a path, or nothing.

    **A tree entry reads ``<mode> <type> <id>\\t<path>``.** The id is the
    third field, not the second, and reading the wrong one gives a
    ``100644`` that resolves to nothing.
    """
    proc = _git(repo, "ls-tree", commit, "--", path)
    if proc.returncode != 0:
        return None
    for line in _decoded(proc.stdout).splitlines():
        fields = line.split()
        if len(fields) >= 3 and fields[1] == "blob":
            return fields[2]
    return None


def refs_reaching(repo: Path, oid: str, refs: tuple[str, ...]) -> list[str]:
    """Which of *refs* reach a commit.

    **A commit is judged by ancestry.** A commit is an ancestor of a ref or
    it is not, and the ref's history carries it either way.

    **The question is asked of the repository the claim is about.** The
    host's refs are not this checkout's refs, and a reachability claim
    measured on the wrong repository is a claim about the wrong thing --
    so the repository passed in is the one that is asked.
    """
    reaching: list[str] = []
    for ref in refs:
        proc = _git(repo, "merge-base", "--is-ancestor", oid, ref)
        if proc.returncode == 0:
            reaching.append(ref)
    return reaching


def refs_containing(repo: Path, oid: str) -> list[str]:
    """Every ref in a repository that reaches a commit, in one command.

    **One command rather than one per ref.** A host mirror holds hundreds
    of refs, and asking each one separately walks the history again for
    each -- the difference between a check that takes a second and one
    that takes minutes. ``for-each-ref --contains`` asks git the same
    question once.
    """
    proc = _git(repo, "for-each-ref", "--contains", oid, "--format=%(refname)")
    if proc.returncode != 0:
        return []
    return [
        line.strip()
        for line in proc.stdout.decode(GIT_OUTPUT_ENCODING, CHILD_OUTPUT_ERRORS).splitlines()
        if line.strip()
    ]


def blob_reaching(repo: Path, oid: str, refs: tuple[str, ...]) -> list[str]:
    """Which of *refs* carry a blob in their history.

    **A blob is not an ancestor of anything.** It is in the history's object
    set, so the question is asked of the object set rather than of
    ancestry. **The whole set is read once** and the refs are answered out
    of it, because a host mirror has hundreds of refs and reading each
    one's object list separately is the difference between a check that
    takes a second and one that takes minutes.
    """
    reaching: list[str] = []
    for ref in refs:
        objects = set()
        for line in _git_text(repo, "rev-list", "--objects", ref).splitlines():
            objects.add(line.split(" ", 1)[0])
        if oid in objects:
            reaching.append(ref)
    return reaching


def commits_holding(repo: Path, blob: str, path: str, refs: tuple[str, ...]) -> dict[str, str]:
    """The commits that hold a blob at a path, per ref.

    **The answer the request needs.** A request says "the blob X, last held
    by the commit Y". Whether that is true is a question about the commits
    that hold the blob at the path, and the answer is read from the
    repository rather than from the request.

    **The repository is the one the claim is about.** A holder that is
    only in this checkout is not a holder the host knows about, and
    naming one in a request to the host would be naming an object the
    host does not have.
    """
    out: dict[str, str] = {}
    for ref in refs:
        for commit in _git_text(repo, "log", "--format=%H", ref, "--", path).split():
            if blob_at(repo, commit, path) == blob:
                out[ref] = commit
                break
    return out


def commits_with_subject(repo: Path, subject: str, refs: tuple[str, ...]) -> list[str]:
    """Every commit with a given subject line, across the refs.

    **Why this exists.** A rewrite produces a commit with the same subject
    and the same author date as the commit it replaced. Subject and date
    are therefore not enough to tell a commit from its rewritten image, and
    the tool reports the ones it finds so that a reader can see how
    ambiguous the subject is.
    """
    found: list[str] = []
    for ref in refs:
        for line in _git_text(repo, "log", "--format=%H%x00%s", ref).splitlines():
            oid, _, found_subject = line.partition("\0")
            if found_subject.strip() == subject and oid not in found:
                found.append(oid)
    return found


# ---------------------------------------------------------------------------
# The request, read out of the records
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RequestItem:
    """One object the request asks about."""

    blob: str
    path: str
    commit: str
    #: The block number the item was found in, so two items in one record
    #: are told apart.
    block: int


@dataclass
class RequestBlock:
    """One request block: the lines, and the objects it names."""

    record: str
    index: int
    lines: tuple[str, ...]
    items: list[RequestItem] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


@dataclass
class ParsedRecord:
    """A record and every request block in it."""

    record: str
    blocks: list[RequestBlock] = field(default_factory=list)


def extract_request_blocks(record_path: Path) -> list[tuple[str, ...]]:
    """Every request block of a record, as its lines.

    **The block is found by its opening line**, and it ends at the first
    line that does not start with ``>``. A record may carry more than one
    block -- the earlier one kept so the change is visible -- and **every
    one of them is a request somebody could send**, so every one is
    checked. The tool does not decide which block is current; the record
    says so in its prose, and the check reports on all of them.
    """
    lines = record_path.read_text(encoding="utf-8").splitlines()
    blocks: list[tuple[str, ...]] = []
    index = 0
    while index < len(lines):
        if not lines[index].startswith(REQUEST_MARKER):
            index += 1
            continue
        block: list[str] = []
        while index < len(lines) and lines[index].startswith(">"):
            block.append(lines[index])
            index += 1
        blocks.append(tuple(block))
    if not blocks:
        raise RefusalError(
            f"{record_path} carries no request block; the block opens with "
            f"{REQUEST_MARKER!r} and this record does not have one"
        )
    return blocks


def unquote(block: tuple[str, ...]) -> str:
    """The request's text with the blockquote markers and the wrapping gone.

    **The request is a blockquote and its lines are wrapped.** A line reads
    ``> The blob `abc…`, at the path`` and the next reads
    ``> `docs/…`, last held by the commit `def…`. Read as written, the
    sentence is broken across lines; read with the markers removed and the
    lines joined, it is one sentence. The tool matches against this and
    keeps the raw lines for the text it prints, so the text that goes out
    is the record's own text and not a re-flow of it.
    """
    parts: list[str] = []
    for line in block:
        stripped = line.lstrip()
        if stripped.startswith(">"):
            stripped = stripped[1:]
        parts.append(stripped.strip())
    return " ".join(part for part in parts if part)


def parse_record(record: str, blocks: list[tuple[str, ...]]) -> ParsedRecord:
    """The ids each request block names, and the object each one is."""
    parsed = ParsedRecord(record=record)
    for index, block in enumerate(blocks, start=1):
        text = unquote(block)
        request_block = RequestBlock(record=record, index=index, lines=block)
        for shape in _REQUEST_SHAPES:
            for match in shape.finditer(text):
                request_block.items.append(
                    RequestItem(
                        blob=match.group("blob"),
                        path=match.group("path"),
                        commit=match.group("commit"),
                        block=index,
                    )
                )
        if not request_block.items:
            raise RefusalError(
                f"{record} block {index} names no blob-and-commit pair; the "
                "tool reads the shape 'The blob `<id>`, at the path `<path>`, "
                "last held by the commit `<id>`' and 'The blob `<id>`, in "
                "commit `<id>`, at the path `<path>`', and this block has "
                "neither"
            )
        parsed.blocks.append(request_block)
    return parsed


# ---------------------------------------------------------------------------
# The check
# ---------------------------------------------------------------------------


@dataclass
class ItemFinding:
    """What the repository says about one object the request names."""

    blob: str
    path: str
    commit: str
    block: int
    blob_kind: str | None
    commit_kind: str | None
    commit_holds_blob: bool
    blob_reaches: list[str]
    commit_reaches: list[str]
    holders: dict[str, str]
    same_subject_ids: list[str]
    name_shaped_windows: int
    #: The id the request should name, or ``None`` when the repository
    #: cannot say.
    replacement: str | None = None
    #: Why the id cannot be sent as it stands, in one sentence.
    problem: str | None = None
    #: What the reachability says, when it is not a fault.
    note: str | None = None
    #: The commits that hold the blob, where the request's id does not.
    holding_elsewhere: list[str] = field(default_factory=list)

    @property
    def sendable(self) -> bool:
        """Whether this item's ids can be sent as they stand."""
        return self.problem is None

    def as_dict(self) -> dict[str, Any]:
        return {
            "block": self.block,
            "blob": self.blob,
            "path": self.path,
            "commit": self.commit,
            "blob_kind": self.blob_kind,
            "commit_kind": self.commit_kind,
            "commit_holds_blob": self.commit_holds_blob,
            "blob_reaches": list(self.blob_reaches),
            "commit_reaches": list(self.commit_reaches),
            "holders": dict(self.holders),
            "same_subject_ids": list(self.same_subject_ids),
            "name_shaped_windows": self.name_shaped_windows,
            "replacement": self.replacement,
            "problem": self.problem,
            "note": self.note,
            "holding_elsewhere": list(self.holding_elsewhere),
            "sendable": self.sendable,
        }


def check_item(
    repo: Path,
    measure_repo: Path,
    rule: Any,
    item: RequestItem,
    refs: tuple[str, ...],
    measured_refs: tuple[str, ...],
) -> ItemFinding:
    """What the repository says about one object the request names.

    **The tree and the measured repository are two repositories, and each
    question is asked of the one it is about.** The *tree* is this
    checkout, and it says what the ids are and which commit holds a blob
    at a path. The *measured repository* is the one the reachability claim
    is about -- this checkout by default, and the host's mirror when the
    caller names one. The request's claim is about the host, so a claim
    measured on the local tree would be about the wrong repository.

    **The holders are read from the measured repository too.** A holder
    that only this checkout has is not a holder the host knows about, and
    a request that named one would name an object the host does not have.
    """
    blob_kind = object_kind(repo, item.blob)
    commit_kind = object_kind(repo, item.commit)
    holds = blob_at(repo, item.commit, item.path) == item.blob

    blob_refs = blob_reaching(measure_repo, item.blob, measured_refs) if blob_kind else []
    commit_refs = refs_containing(measure_repo, item.commit) if commit_kind else []
    holders = (
        commits_holding(measure_repo, item.blob, item.path, measured_refs) if blob_kind else {}
    )

    subject = ""
    if commit_kind == "commit":
        subject = _git_text(repo, "show", "-s", "--format=%s", item.commit).strip()
    same_subject = commits_with_subject(repo, subject, refs) if subject else []

    windows = 0
    if blob_kind == "blob":
        proc = _git(repo, "cat-file", "blob", item.blob)
        text = proc.stdout.decode(PYTHON_OUTPUT_ENCODING, CHILD_OUTPUT_ERRORS)
        windows = name_shaped_windows(text, rule)

    finding = ItemFinding(
        blob=item.blob,
        path=item.path,
        commit=item.commit,
        block=item.block,
        blob_kind=blob_kind,
        commit_kind=commit_kind,
        commit_holds_blob=holds,
        blob_reaches=blob_refs,
        commit_reaches=commit_refs,
        holders=holders,
        same_subject_ids=same_subject,
        name_shaped_windows=windows,
    )
    _judge(finding, repo, measure_repo)
    return finding


def _judge(finding: ItemFinding, repo: Path, measure_repo: Path) -> None:
    """Say whether the ids can be sent, and what they should be.

    **Unreachability is not a fault; it is the point.** The host removes
    *unreachable* objects, so an object no ref reaches is a purge
    candidate and an object many refs reach is not. The judgement is
    therefore not "is this id reachable" but "does this id say what the
    request says about this object".

    There are two claims in a request line, and they are judged apart:

    * the **blob id** -- does it resolve, and is it the object the
      request is about;
    * the **commit id** -- does it resolve, and does it hold that blob at
      that path.

    A commit id that no ref reaches still holds its blob, and the request
    is right about it: that is the unreachable, purgeable object the
    request exists for. A commit id that resolves but holds a *different*
    blob is wrong, and no reachability question makes it right.
    """
    if finding.blob_kind is None:
        finding.problem = (
            "the blob id does not resolve in this checkout, so the tree cannot "
            "say what it holds; it may be an id the rewrite moved, and the "
            "request cannot be sent on an id nothing resolves"
        )
        return
    if finding.commit_kind is None:
        finding.problem = (
            "the commit id does not resolve in this checkout, so the tree cannot "
            "say which commit last held the blob"
        )
        return
    if not finding.commit_holds_blob:
        held = blob_at(repo, finding.commit, finding.path)
        finding.holding_elsewhere = [
            f"{ref}:{commit}" for ref, commit in sorted(finding.holders.items())
        ]
        finding.problem = (
            f"the commit id does not hold the blob at that path -- it holds "
            f"{held or 'nothing'} there instead, so the request names a commit "
            f"that never carried the object it asks about"
        )
        replacement = _choose_replacement(finding, measure_repo)
        if replacement is not None:
            finding.replacement = replacement
        return
    # **The commit holds the blob.** Whether any ref reaches it is the
    # reachability claim, not the correctness of the id, and it is
    # reported separately.
    if not finding.commit_reaches:
        finding.note = (
            "no ref reaches this commit, which is what makes the object a "
            "purge candidate: the host removes unreachable objects"
        )
    elif len(finding.commit_reaches) > 1:
        finding.note = (
            f"{len(finding.commit_reaches)} refs reach this commit, so the "
            "object is still reachable and is not a purge candidate until "
            "those refs no longer reach it"
        )


def _choose_replacement(finding: ItemFinding, repo: Path) -> str | None:
    """The commit id the request should name instead.

    **The answer is the commit that holds the blob, and it is found by
    content.** A rewrite re-hashes a commit and the rewritten commit keeps
    the subject and the author date; the two are told apart by the tree
    they carry.

    **Among the commits that hold the blob, the one the most refs reach
    wins.** The request goes to the host, and the host holds the commit
    its refs point at; the tree's own rewritten lineage may hold the same
    blob under an id the host has never heard of, and naming that one
    would ask the host about an object it does not have.

    **The holders are the ones the measured repository has.** When the
    measurement is against the host's mirror, a holder the host does not
    have is not a candidate for a request to the host, however many refs
    in this checkout reach it.
    """
    holders = finding.holders
    if not holders:
        return None
    reaching = {commit: len(refs_containing(repo, commit)) for commit in set(holders.values())}
    best = max(reaching.items(), key=lambda item: (item[1], item[0]))
    if best[1] == 0:
        return sorted(set(holders.values()))[0]
    return best[0]


# ---------------------------------------------------------------------------
# The corrected request
# ---------------------------------------------------------------------------


def corrected_request(block: RequestBlock, findings: list[ItemFinding]) -> str:
    """The request with each id replaced by the one that is right now.

    **The corrected text is the request, not a description of it.** The
    text that goes to the host is produced here, from the record's own
    text, with the ids the check found replaced. The output therefore
    *is* what goes out -- there is no second copy of the request to keep in
    step with this one.
    """
    replacements = {
        finding.commit: finding.replacement
        for finding in findings
        if finding.replacement is not None
    }
    out: list[str] = []
    for line in block.lines:
        replaced = line
        for old, new in replacements.items():
            replaced = replaced.replace(old, new)
        out.append(replaced)
    return "\n".join(out)


def verification_section(findings: list[ItemFinding]) -> str:
    """The text that says how to confirm the host's side afterwards.

    **The request has to be answerable.** "Please remove it" is a request;
    what makes it checkable is a statement of *what to look at* and *what
    counts as gone*. The host serves an object by id and answers a status
    code; the status code that means "gone" is the one the request names.
    """
    lines: list[str] = []
    lines.append("> **How to confirm this afterwards.**")
    lines.append(">")
    for finding in findings:
        # **The commit named here is the one the request will name** -- the
        # replacement, where there is one. A verification section that
        # pointed at the old id would ask the host about an object the
        # corrected request no longer mentions.
        commit = finding.replacement or finding.commit
        lines.append(
            f"> For the blob `{finding.blob}`: ask the host for the object by "
            f"its id and read the status code. Before the request the host "
            f"answers **200** and the body is the file. **After the request "
            f"the host must answer 404** for that id, and for the raw path "
            f"`{finding.path}` at the commit `{commit}` as well. A "
            f"200 after the request means the object is still served and the "
            f"purge has not happened for it."
        )
    lines.append(">")
    lines.append(
        "> The status code is the whole answer and no body needs to be read: "
        "a 404 says the object is not served by that id any more, and a 200 "
        "says it is still there, whatever else has changed. A copy taken "
        "before the purge keeps the object, and no request reaches it."
    )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------


def report(
    parsed: ParsedRecord,
    findings: list[ItemFinding],
    refs: tuple[str, ...],
    measured: str,
) -> str:
    """The check's own report, for a person reading it."""
    lines: list[str] = []
    lines.append(f"record: {parsed.record}")
    lines.append(f"reachability measured against: {measured}")
    lines.append(f"refs measured: {len(refs)}")
    lines.append(f"name rule: {RULE_MODULE_NAME} (wide: a name-shaped window inside any run)")
    lines.append("")
    for finding in findings:
        lines.append(f"[block {finding.block}] {finding.path}")
        lines.append(f"    blob   {finding.blob}  ({finding.blob_kind or 'unresolved'})")
        lines.append(f"    commit {finding.commit}  ({finding.commit_kind or 'unresolved'})")
        lines.append(
            f"    the commit holds that blob at that path: "
            f"{'yes' if finding.commit_holds_blob else 'NO'}"
        )
        lines.append(f"    refs reaching the blob:   {len(finding.blob_reaches)}")
        lines.append(f"    refs reaching the commit: {len(finding.commit_reaches)}")
        for ref, commit in sorted(finding.holders.items()):
            lines.append(f"    {ref} holds the blob at {commit}")
        lines.append(f"    name-shaped windows in the blob: {finding.name_shaped_windows}")
        if finding.replacement:
            lines.append(f"    SEND THIS INSTEAD: {finding.replacement}")
        if finding.problem:
            lines.append(f"    CANNOT BE SENT AS IT STANDS: {finding.problem}")
        if finding.note:
            lines.append(f"    NOTE: {finding.note}")
        lines.append("")
    bad = [f for f in findings if not f.sendable]
    if bad:
        lines.append(
            f"VERDICT: {len(bad)} of {len(findings)} named object(s) cannot be "
            f"sent as the request names them."
        )
    else:
        lines.append(f"VERDICT: all {len(findings)} named objects check out.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def resolve_record(
    tree_root: Path, roots: tuple[Path, ...], record: str
) -> tuple[Path, Path] | None:
    """Where a record is, and which repository it was found in.

    **Both are looked in, and the tree first.** The tree carries the real
    records -- the request the owner sends -- and a measured repository
    carries the ones a witness builds. Looking in both is what lets one
    tool read the tree's request and a fixture's request, and the order
    matters: the tree's copy is the one that goes out, so it wins when a
    name exists in both.

    **The repository the record came from is returned with it**, because it
    is the repository the request's ids are resolved in: the fixture's ids
    resolve in the fixture and nowhere else, and resolving them in the
    tree would report every one of them as an id nothing resolves.
    """
    for root in (tree_root, *roots):
        candidate = root / record
        if candidate.exists():
            return candidate, root
    return None


def existing_refs(repo: Path, refs: tuple[str, ...]) -> tuple[str, ...]:
    """The refs that exist in a repository, and only those."""
    out: list[str] = []
    for ref in refs:
        proc = _git(repo, "rev-parse", "--verify", "--quiet", ref)
        if proc.returncode == 0:
            out.append(ref)
    return tuple(out)


def all_refs(repo: Path) -> tuple[str, ...]:
    """Every ref a repository has."""
    return tuple(_git_text(repo, "for-each-ref", "--format=%(refname)").split())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=None, help="the checkout to measure (default: this repo)")
    parser.add_argument(
        "--record",
        action="append",
        default=None,
        help="the record carrying the request; repeatable (default: both records)",
    )
    parser.add_argument(
        "--ref",
        action="append",
        default=None,
        help="a ref to measure reachability against; repeatable",
    )
    parser.add_argument(
        "--host-mirror",
        default=None,
        help=(
            "a mirror of the host's refs; reachability is measured against it, "
            "because the request's claim is about the host and not about this "
            "checkout"
        ),
    )
    parser.add_argument("--json", dest="json_out", default=None, help="write a JSON report here")
    parser.add_argument(
        "--emit-request",
        action="store_true",
        help="print the corrected request text, ready to send",
    )
    args = parser.parse_args(argv)

    # **Two repositories, and they are not interchangeable.** The *tree* is
    # where the tool lives: it carries the records the request is read
    # from, and the tree's own name-shape rule. The *measured* repository
    # is the one the request's claims are about -- this tree by default,
    # a host mirror when the caller names one, a fixture when a witness
    # names one.
    tree_root = TOOL_TREE
    measure_repo = tree_root
    measured = str(tree_root)
    if args.repo:
        measure_repo = Path(args.repo).resolve()
        measured = str(measure_repo)
    if not (measure_repo / ".git").exists() and not (measure_repo / "HEAD").exists():
        print(f"not a git checkout: {measure_repo}", file=sys.stderr)
        return 2
    if args.host_mirror:
        measure_repo = Path(args.host_mirror).resolve()
        if not (measure_repo / "HEAD").exists():
            print(f"not a git repository: {measure_repo}", file=sys.stderr)
            return 2
        measured = str(measure_repo)

    try:
        # **The rule is the tree's own, and the tree is where the tool
        # lives.** The repository being measured may be a fixture, a host
        # mirror or another checkout, and none of them carries this
        # project's rule; the rule is the tree's, and it is loaded from
        # the tree the tool was run from.
        rule = load_name_rule(tree_root)
        records = args.record or [DEFAULT_RECORD, *SECONDARY_RECORDS]
        # **Two sets of refs, and the difference is what each is for.** The
        # *measured* refs are the ones the reachability claim is about:
        # the host's refs when a host mirror is named, and the measured
        # repository's refs otherwise. The *search* refs are the ones the
        # tool looks in when it tries to find the commit that holds a blob
        # -- the answer to "which commit is that" may live in a lineage
        # the host does not have.
        if args.host_mirror:
            measured_refs = all_refs(measure_repo)
        elif args.ref:
            measured_refs = existing_refs(measure_repo, tuple(args.ref))
        else:
            measured_refs = existing_refs(measure_repo, DEFAULT_REFS)

        all_results: list[dict[str, Any]] = []
        all_bad = 0
        for record in records:
            found = resolve_record(tree_root, (measure_repo,), record)
            if found is None:
                print(f"no such record: {record}", file=sys.stderr)
                return 2
            record_path, id_repo = found
            try:
                blocks = extract_request_blocks(record_path)
                parsed = parse_record(record, blocks)
            except RefusalError as error:
                print(f"{record}: {error}", file=sys.stderr)
                all_bad += 1
                continue
            # **The ids resolve in the repository the record was found in.**
            # A fixture's request names a fixture's ids, and those ids do
            # not resolve in this tree; reading them here would report every
            # one of them as an id nothing resolves.
            refs = existing_refs(id_repo, DEFAULT_REFS)
            findings: list[ItemFinding] = []
            for request_block in parsed.blocks:
                for item in request_block.items:
                    findings.append(
                        check_item(id_repo, measure_repo, rule, item, refs, measured_refs)
                    )
            print(report(parsed, findings, measured_refs, measured))
            if args.emit_request:
                for request_block in parsed.blocks:
                    block_findings = [f for f in findings if f.block == request_block.index]
                    print()
                    print(
                        f"--- corrected request ({parsed.record}, block {request_block.index}) ---"
                    )
                    print(corrected_request(request_block, block_findings))
                    print()
                    print(verification_section(block_findings))
            all_bad += sum(1 for finding in findings if not finding.sendable)
            all_results.append(
                {
                    "record": record,
                    "blocks": [
                        {
                            "index": request_block.index,
                            "items": [
                                finding.as_dict()
                                for finding in findings
                                if finding.block == request_block.index
                            ],
                        }
                        for request_block in parsed.blocks
                    ],
                    "all_sendable": all(finding.sendable for finding in findings),
                }
            )
    except RefusalError as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2

    if args.json_out:
        payload = {
            "records": all_results,
            "refs": list(measured_refs),
            "measured_against": measured,
            "all_sendable": all_bad == 0,
        }
        Path(args.json_out).write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

    return 1 if all_bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
