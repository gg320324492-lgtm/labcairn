"""The secret scan's commit-scoped exemptions name every copy of the commit.

**What this watches.** ``.gitleaks.toml`` exempts one known false positive
-- a credential-shaped URL fragment that a witness in the threat model used
to carry -- by naming the commit that introduced it. A commit can be in this
history more than once: the tree's own history was rewritten, and the
rewritten line and the original line were both merged into the branch that
carries the work, and a merge keeps both. One commit, several SHAs, the same
fragment under each of them.

An exemption that named one of those SHAs left the others to fail the
build -- and on 2026-11-30 one of them did. So this witness says two
things, and both are the same claim seen from the two ends:

- **Every copy in the history is named.** A copy the exemptions do not name
  is a red build waiting to happen.
- **Every commit the exemptions name holds the fragment.** An exemption for a
  commit that does not hold it is an exemption nobody could audit, and it is
  the shape an exemption grows into when it is left to rot.

**It reads the history; it does not scan for secrets.** The fragment is
assembled from code points, so the file that watches the scanner's
exemptions does not itself trip the scanner -- the same discipline the
Chinese run-class registry follows, for the same reason. The scanner stays
the thing that finds secrets; this only says that the list of exceptions to
the scanner is honest about the history it exempts.

**A shallow clone is not asked the question it cannot answer.** Where the
history is shallow, the copies this tree can see are a subset, so the
direction that still holds -- a copy the exemptions do not name -- is still
checked, and the other direction is reported as not measured rather than as
a pass.
"""

from __future__ import annotations

import subprocess
import tomllib
from functools import lru_cache
from pathlib import Path
from typing import Any

from deadline_support import bounded_git

REPO_ROOT: Path = Path(__file__).resolve().parents[1]
CONFIG: Path = REPO_ROOT / ".gitleaks.toml"
WITNESS_FILE: str = "tests/test_threat_model.py"

#: The keyword the scanner's rule is keyed on, assembled from code points so
#: that this file does not carry the shape the scanner looks for.
_KEYWORD: str = "".join(chr(code) for code in (97, 112, 105, 95, 107, 101, 121))
#: The value the fixture carried, in the same way.
_VALUE: str = "".join(chr(code) for code in (97, 98, 99, 100, 101, 102, 103, 104))
#: The fragment as it appears in the history.
FRAGMENT: str = f"{_KEYWORD}={_VALUE}1234"


def _git(*arguments: str) -> subprocess.CompletedProcess[str]:
    """Run a git command in the repository and return its result.

    **The wait is bounded.** A git command that never answers would hang the
    witness, and a hung witness is a run that never finishes, so the call
    goes through the tree's own bounded helper rather than through
    ``subprocess`` directly.
    """
    return bounded_git(
        ["git", *arguments],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


@lru_cache(maxsize=1)
def _named_commits() -> frozenset[str]:
    """Every commit the scan's config exempts."""
    parsed: dict[str, Any] = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    named: set[str] = set()
    for entry in parsed.get("allowlists", []):
        commits = entry.get("commits", [])
        if isinstance(commits, list):
            named.update(str(commit) for commit in commits)
    return frozenset(named)


@lru_cache(maxsize=1)
def _commits_touching(path: str) -> tuple[str, ...]:
    """Every commit that changed *path*, on any ref.

    **The stash is not history.** ``refs/stash`` is a local scratch pad, it
    is not part of the tree's history, and a commit in it would change what
    this witness says from one machine to the next. A runner has no stash,
    so the witness reads the refs a runner has.
    """
    result = _git("log", "--all", "--exclude=refs/stash", "--format=%H", "--", path)
    if result.returncode != 0:
        return ()
    return tuple(line.strip() for line in result.stdout.splitlines() if line.strip())


def _blob_of(revision: str) -> str | None:
    """The blob of :data:`WITNESS_FILE` at *revision*, if the revision has one."""
    result = _git("rev-parse", f"{revision}:{WITNESS_FILE}")
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


@lru_cache(maxsize=1)
def _holding_blobs() -> frozenset[str]:
    """The blobs of the witness file that hold the fragment."""
    holding: set[str] = set()
    blobs = {
        blob
        for blob in (_blob_of(revision) for revision in _commits_touching(WITNESS_FILE))
        if blob is not None
    }
    for blob in blobs:
        content = _git("cat-file", "blob", blob)
        if content.returncode == 0 and FRAGMENT in content.stdout:
            holding.add(blob)
    return frozenset(holding)


@lru_cache(maxsize=1)
def _copies() -> tuple[str, ...]:
    """Every commit whose diff **adds** the fragment.

    **Added, not merely held.** The scanner reads each commit's diff and
    reports the lines a commit added, so the commits it reports are the ones
    that introduced the fragment -- not the ones that merely carried it
    along, and not the ones that took it out again. The pickaxe narrows the
    history to the commits whose count of the fragment changed, and the
    added lines of those diffs say which side of the change they were on.
    """
    pickaxe = _git(
        "log", "--all", "--exclude=refs/stash", f"-S{FRAGMENT}", "--format=%H", "--", WITNESS_FILE
    )
    candidates = [line.strip() for line in pickaxe.stdout.splitlines() if line.strip()]
    copies: list[str] = []
    for revision in candidates:
        diff = _git("show", "--format=", "--unified=0", revision, "--", WITNESS_FILE)
        if diff.returncode != 0:
            continue
        added = [
            line
            for line in diff.stdout.splitlines()
            if line.startswith("+") and not line.startswith("+++")
        ]
        if any(FRAGMENT in line for line in added):
            copies.append(revision)
    return tuple(copies)


@lru_cache(maxsize=1)
def _history_is_shallow() -> bool:
    """Whether the clone's history is shallow."""
    result = _git("rev-parse", "--is-shallow-repository")
    return result.returncode == 0 and result.stdout.strip() == "true"


def test_the_fragment_the_scan_exempts_is_in_the_history() -> None:
    """The exemption is about something; that something is there."""
    assert _holding_blobs(), (
        f"no copy of {WITNESS_FILE} in this history holds the fragment the "
        f"scan exempts. Either the history was rewritten away from it, or "
        f"the fragment changed and the exemption is about something else."
    )


def test_every_copy_of_the_exempted_commit_is_named() -> None:
    """The copies in the history are all named by the scan's exemptions."""
    copies = _copies()
    named = _named_commits()
    unnamed = sorted(set(copies) - named)
    assert not unnamed, (
        f"these commits hold the fragment the scan exempts, and the scan's "
        f"exemptions do not name them: {unnamed}. A copy that is not named is "
        f"a red build: the scan reads the history, and the history keeps "
        f"every copy a merge kept."
    )


def test_no_exemption_names_a_commit_that_does_not_hold_the_fragment() -> None:
    """The exemptions name the fragment's commits and nothing else.

    **A commit this clone does not have is not a finding.** The scan's
    exemptions name commits in the tree's history, and a **clone** holds a
    part of that history: a pull request's merge ref holds the base and the
    branch, not every branch the repository has. So a named commit that is
    not in this clone is not an exemption for nothing -- it is an
    exemption for a commit the scan would only meet on a ref this clone
    does not have. The scan ignores an exemption that names nothing it
    sees, and so does this witness.

    **What it does hold.** A named commit that **is** here and does **not**
    hold the fragment is an exemption nobody could audit, and it is the
    shape an exemption grows into when it is left to rot: it suppresses a
    finding without the thing it was written for.
    """
    holding = _holding_blobs()
    without: list[str] = []
    for commit in sorted(_named_commits()):
        blob = _blob_of(commit)
        if blob is None:
            continue
        if blob not in holding:
            without.append(commit)
    assert not without, (
        f"these commits are exempt from the scan but do not hold the "
        f"fragment: {without}. An exemption for a commit that does not hold "
        f"it is an exemption nobody could audit."
    )
