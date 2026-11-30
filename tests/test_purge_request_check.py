"""The purge-request check, run against a fixture that carries the defect.

**Why this file exists.** The request the owner sends to the host names
object ids, and a history rewrite moves object ids. On 2026-11-30 the
request in this repository named a commit that **does not hold the blob it
asks about**: the rewrite's own citation pass had re-pointed the id, and
the id it re-pointed it to was a commit from a *different* rewrite lineage
that happened to share the subject line and the author date. The request
would have gone out naming a commit that never carried the object.

Nothing caught it. Every id in the request resolved, the request's own
prose was self-consistent, and the tree was green. **A request that names
an id which resolves is not a request that names the right id**, and only
a check that asks the content question can tell the difference.

So the check is ``scripts/check_purge_request.py``, and this file is its
witness. **The fixture is a small history built here, not this
repository's.** A witness that read the real request would only say that
the real request is right today, and the real request is wrong for a
reason that a fixture can reproduce exactly.

**What the witness holds.** The fixture carries the *same shape* of
defect the real request carries:

* a **blob** that holds a name, and a **commit** that holds it;
* a request that names that blob and **a different commit** -- one that
  holds a different blob at the same path, and reaches a different set of
  refs;

and the arms are:

* the check **finds** the bad id and says **what to send instead**;
* the check **does not** call a correct id bad -- an unreachable object is
  a purge candidate, not a fault;
* the check **says each id what it is now** -- the object it names, the
  refs that reach it, the commits that hold the blob;
* the check **refuses** rather than guesses when it cannot resolve an id;
* the corrected request it prints **carries the replacement id**.

**And the arms' mutations.** Each arm has a mutation that makes it fail,
and the mutation is what shows the arm has teeth. A witness that cannot
be broken cannot vouch for anything.

**The fixture's name is built from code points.** The example name is
assembled at run time from three code points, so this file spends **none**
of the budget it protects: the tree's own rule counts a Han run in this
file, and the file has none.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from child_encoding import CHILD_OUTPUT_ERRORS, GIT_OUTPUT_ENCODING
from deadline_support import COMMAND_TIMEOUT_SECONDS, bounded_git

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOL = REPO_ROOT / "scripts" / "check_purge_request.py"

#: The name-shaped run the fixture leaks: one surname and one title,
#: **built from code points** so this file does not carry the Chinese it
#: watches.
NAME = "".join(chr(cp) for cp in (0x674E, 0x8001, 0x5E08))

#: The document the fixture leaks the name into.
DOC = "docs/acceptance/fixture-corpus.md"

#: The record that carries the fixture's request.
RECORD = "docs/acceptance/fixture-purge-request.md"

#: The other record the tool reads by default, so the fixture has one.
RECORD_ALT = "docs/acceptance/fixture-purge-request-alt.md"


def _load_tool() -> Any:
    """The tool under test, loaded from the tree."""
    spec = importlib.util.spec_from_file_location("labcairn_purge_check", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["labcairn_purge_check"] = module
    spec.loader.exec_module(module)
    return module


def _git(repo: Path, *args: str, check: bool = True) -> str:
    """A git command in ``repo``, with an identity that is not the machine's."""
    finished = bounded_git(
        [
            "git",
            "-c",
            "user.email=fixture@example.invalid",
            "-c",
            "user.name=The Fixture",
            *args,
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        check=check,
        timeout=COMMAND_TIMEOUT_SECONDS,
    )
    if check:
        assert finished.returncode == 0, f"git {' '.join(args)} failed: {finished.stderr}"
    return finished.stdout


def _write(repo: Path, rel: str, text: str) -> None:
    """Write a file into the fixture, creating its directory."""
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")


def _commit(repo: Path, message: str) -> str:
    """Commit everything in the fixture and return the new commit's id."""
    _git(repo, "add", "--all")
    _git(repo, "commit", "-m", message)
    return _git(repo, "rev-parse", "HEAD").strip()


@pytest.fixture
def fixture(tmp_path: Path) -> dict[str, str]:
    """A history with the defect, and the ids the witness asks about.

    The history is:

    1. a commit that **leaks** the name into the document;
    2. a commit that **replaces** the document with a clean one -- so the
       leaking blob is no longer at the path, but the leaking commit still
       holds it;
    3. a **second** commit with the same subject and the same author date
       as the leaking one, on a different lineage, holding a *different*
       blob at the same path -- this is the id the request names, and it
       is wrong;
    4. a branch that keeps the leaking commit reachable.

    The request names the leaking blob and the *wrong* commit, which is
    the defect the real request carries.

    **The request has two items, as the real one has.** The first is the
    *delivery* leak: a blob no ref reaches, which is what makes it a purge
    candidate, and whose commit **does** hold it -- so the first item is
    correct as it stands. The second is the *main* leak: a blob many refs
    reach, named with the **wrong commit** -- the defect the real request
    carries.

    **Both items are needed.** A witness that only had the wrong one could
    not tell a correct id from a wrong one, because it would have no
    correct one to compare against -- and a check that called every id
    wrong would pass such a witness.
    """
    repo = tmp_path / "fixture"
    repo.mkdir()
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "fixture@example.invalid")
    _git(repo, "config", "user.name", "The Fixture")

    # 1. The leak.
    _write(repo, DOC, f"# Corpus\n\nThe advisor is {NAME}.\n\nThe review was thorough.\n")
    leaking = _commit(repo, "the second body of material is read, and it is in the chain")

    # 2. The document is replaced with a clean one. The leaking commit
    #    still holds the leaking blob; nothing holds it at the path now.
    _write(repo, DOC, "# Corpus\n\nThe record names no advisor.\n")
    _commit(repo, "the record names no advisor, and the first corpus's record named none")

    # 3. A commit with the **same subject and author date** as the
    #    leaking one, on a different lineage, holding a different blob at
    #    the same path. This is what the request names, and it never held
    #    the object the request asks about.
    _git(repo, "checkout", "--orphan", "other")
    _git(repo, "rm", "-rf", ".")
    _write(repo, DOC, "# Corpus\n\nA different document entirely.\n")
    wrong = _commit(repo, "the second body of material is read, and it is in the chain")

    # 4. A branch that keeps the leaking commit reachable, so the
    #    fixture has a ref that reaches the object the request is about.
    _git(repo, "checkout", "main")
    _git(repo, "branch", "keep-the-leak", leaking)

    # The blob the leaking commit holds, and the one the wrong commit
    # holds.
    leaking_blob = _git(repo, "rev-parse", f"{leaking}:{DOC}").strip()
    wrong_blob = _git(repo, "rev-parse", f"{wrong}:{DOC}").strip()

    # **The delivery item.** A blob no ref reaches, named with the commit
    # that does hold it -- the correct half of the real request. Its blob
    # carries no name; it is the *reachability* that is the point here, and
    # the item is correct as it stands.
    #
    # **The branch is deleted afterwards, and that is the whole point.** A
    # commit that no ref reaches is a purge candidate; a commit one branch
    # still reaches is not. The delivery commit is the one the request asks
    # the host to remove, so the fixture has to make it unreachable -- and
    # the check has to say so without calling it a fault.
    delivery_doc = "docs/acceptance/fixture-delivery.md"
    _git(repo, "checkout", "--orphan", "delivery")
    _git(repo, "rm", "-rf", ".")
    _write(repo, delivery_doc, "# Delivery\n\nThe delivery record.\n")
    delivery = _commit(repo, "the delivery record is read, and it is in the chain")
    delivery_blob = _git(repo, "rev-parse", f"{delivery}:{delivery_doc}").strip()
    # The delivery commit is rewritten out of the branch that became
    # `main`, so nothing reaches it -- which is what makes it purgeable.
    _write(repo, delivery_doc, "# Delivery\n\nThe delivery record, replaced.\n")
    _commit(repo, "the delivery record is replaced, and the old one is gone")
    _git(repo, "checkout", "main")
    _git(repo, "branch", "-D", "delivery")

    # The request: **item 1 is correct**, **item 2 names the wrong commit**.
    request = (
        "> Repository: https://github.com/gg320324492-lgtm/labcairn\n"
        ">\n"
        "> Two objects in this repository carry a person's name, and we are\n"
        "> asking for them to be removed from the repository's object store.\n"
        ">\n"
        f"> **1.** The blob `{delivery_blob}`, at the path\n"
        f"> `{delivery_doc}`, last held by the commit `{delivery}` (2026-11-27).\n"
        "> This commit was rewritten out of the branch that became `main`, and\n"
        "> the blob is **no longer reachable from any ref** in the repository.\n"
        "> Please remove it from the object store.\n"
        ">\n"
        f"> **2.** The blob `{leaking_blob}`, at the path\n"
        f"> `{DOC}`, last held by the commit `{wrong}` (2026-11-01). This one is\n"
        "> **still reachable**: it is an ancestor of the default branch.\n"
        "> We are **not** asking you to remove this object, because it is not\n"
        "> yet unreachable.\n"
    )
    _write(repo, RECORD, "# The fixture's request\n\nThe request:\n\n" + request)

    # **The second record, in the older sentence.** The tree's own earlier
    # copy of the request reads "The blob `<id>`, in commit `<id>`, at the
    # path `<path>`" rather than "..., at the path `<path>`, last held by the
    # commit `<id>`". The fixture carries both shapes, because a check that
    # reads only one of them would report the other request as naming
    # nothing -- the worst failure for a check whose job is to find ids.
    older_request = (
        "> Repository: https://github.com/gg320324492-lgtm/labcairn\n"
        ">\n"
        "> One object in this repository carries a person's name, and we are\n"
        "> asking for it to be removed from the repository's object store.\n"
        ">\n"
        f"> **1.** The blob `{delivery_blob}`, in commit `{delivery}`, at the\n"
        f"> path `{delivery_doc}` (2026-11-27). The blob is **no longer\n"
        "> reachable from any ref** in the repository.\n"
    )
    _write(repo, RECORD_ALT, "# The fixture's other request\n\nThe request:\n\n" + older_request)

    return {
        "repo": str(repo),
        "leaking": leaking,
        "wrong": wrong,
        "leaking_blob": leaking_blob,
        "wrong_blob": wrong_blob,
        "delivery": delivery,
        "delivery_blob": delivery_blob,
        "record": RECORD,
        "record_alt": RECORD_ALT,
    }


def _run(fixture: dict[str, str], *extra: str) -> dict[str, Any]:
    """Run the tool against the fixture and return its JSON report."""
    out = fixture["repo"] + "/report.json"
    finished = subprocess.run(
        [
            sys.executable,
            "-I",
            str(TOOL),
            "--repo",
            fixture["repo"],
            "--record",
            fixture["record"],
            "--record",
            fixture["record_alt"],
            "--json",
            out,
            *extra,
        ],
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=COMMAND_TIMEOUT_SECONDS,
        check=False,
    )
    assert finished.returncode in (0, 1), (
        f"the tool exited {finished.returncode}, which is neither the "
        f"'all good' code nor the 'something cannot be sent' code:\n"
        f"{finished.stdout}\n{finished.stderr}"
    )
    payload: dict[str, Any] = json.loads(
        (Path(fixture["repo"]) / "report.json").read_text(encoding="utf-8")
    )
    payload["_stdout"] = finished.stdout
    payload["_returncode"] = finished.returncode
    return payload


def _items(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Every item the report holds, across every record."""
    out: list[dict[str, Any]] = []
    for record in payload["records"]:
        for block in record["blocks"]:
            out.extend(block["items"])
    return out


# ---------------------------------------------------------------------------
# The arms
# ---------------------------------------------------------------------------


def test_the_check_finds_the_id_that_does_not_hold_the_blob(fixture: dict[str, str]) -> None:
    """The check must name the wrong id, and say why.

    **The mutation.** Point the tool's holder lookup at the wrong field of
    a tree entry -- the mode instead of the id -- and every commit appears
    to hold nothing. The arm then fails, because the check no longer finds
    the wrong id: it finds every id wrong.
    """
    payload = _run(fixture)
    items = _items(payload)
    assert items, "the check reported no item at all"

    bad = [item for item in items if not item["sendable"]]
    assert len(bad) == 1, (
        f"exactly one of the request's ids should be wrong, and {len(bad)} "
        f"were called wrong: "
        f"{[(item['commit'][:12], item['problem']) for item in bad]}"
    )
    wrong = bad[0]
    assert wrong["commit"] == fixture["wrong"], (
        "the check called an id wrong that is not the one the request names"
    )
    assert wrong["commit_holds_blob"] is False, (
        "the check said the wrong id holds the blob, which it does not"
    )
    assert "does not hold the blob" in (wrong["problem"] or ""), (
        f"the reason given is not the reason: {wrong['problem']!r}"
    )


def test_the_check_does_not_call_an_unreachable_object_a_fault(
    fixture: dict[str, str],
) -> None:
    """An unreachable object is a purge candidate, not a mistake.

    **The mutation.** Treat "no ref reaches this commit" as a fault -- the
    reading that every unreachable object is broken -- and the arm fails,
    because the request's *first* object is deliberately unreachable and
    the check then refuses the whole request.
    """
    payload = _run(fixture)
    items = _items(payload)
    # **The fixture's request names one blob at one path.** The id that
    # holds it is unreachable from the refs the check measures -- that is
    # what makes it purgeable -- and the check must not call that a fault.
    unreachable = [item for item in items if not item["commit_reaches"]]
    assert unreachable, "the fixture's leaking commit reaches no ref, as intended"
    for item in unreachable:
        if item["commit_holds_blob"]:
            assert item["sendable"], (
                f"the check called an unreachable but correct id a fault: {item['problem']!r}"
            )


def test_the_check_says_what_each_id_is_now(fixture: dict[str, str]) -> None:
    """Each id is reported as an object, with the refs that reach it.

    **The mutation.** Report the blob id in place of the commit id --
    reading the wrong column of the tree entry -- and the arm fails,
    because the report no longer says which object each id is.

    **The arm asks for each id *by name*.** It does not only ask that the
    kinds are right -- "some id is a blob, some id is a commit" -- because
    a check that swapped the two ids would answer exactly that, and the
    request would then name a commit where a blob belongs. The fixture
    knows which id is which, and the arm says so.
    """
    payload = _run(fixture)
    items = _items(payload)
    for item in items:
        assert item["blob_kind"] == "blob", (
            f"the check did not resolve the blob id: {item['blob_kind']!r}"
        )
        assert item["commit_kind"] == "commit", (
            f"the check did not resolve the commit id: {item['commit_kind']!r}"
        )
    # **Each id is reported as itself.** The delivery item's blob is the
    # delivery blob and its commit is the delivery commit; the corpus
    # item's blob is the leaking blob and its commit is the wrong commit.
    # A check that swapped the two columns of a row would fail here.
    by_blob = {item["blob"]: item for item in items}
    by_commit = {item["commit"]: item for item in items}
    for blob, commit in (
        (fixture["delivery_blob"], fixture["delivery"]),
        (fixture["leaking_blob"], fixture["wrong"]),
    ):
        assert blob in by_blob, f"the report does not carry the blob id {blob[:12]} at all"
        assert commit in by_commit, f"the report does not carry the commit id {commit[:12]} at all"
        assert by_blob[blob]["commit"] == commit, (
            "the report attached the wrong commit to a blob: "
            f"{by_blob[blob]['commit'][:12]} instead of {commit[:12]}"
        )
        assert by_commit[commit]["blob"] == blob, (
            "the report attached the wrong blob to a commit: "
            f"{by_commit[commit]['blob'][:12]} instead of {blob[:12]}"
        )
    # **The leaking blob really does carry a name-shaped window**, and the
    # check counts it under the tree's own wide rule. A check that counted
    # nothing would pass this arm for the wrong reason.
    counts = {item["name_shaped_windows"] for item in items}
    assert max(counts) == 1, (
        f"the check counted {sorted(counts)} name-shaped windows in the "
        "fixture's leaking blob; the tree's own wide rule finds one"
    )


def test_the_check_says_what_to_send_instead(fixture: dict[str, str]) -> None:
    """The wrong id is replaced by the commit that does hold the blob.

    **The mutation.** Return the request's own id as the replacement --
    the reading that a wrong id is best fixed by confirming it -- and the
    arm fails, because the corrected request would still carry the id that
    holds the wrong blob.
    """
    payload = _run(fixture)
    items = _items(payload)
    bad = [item for item in items if not item["sendable"]]
    assert len(bad) == 1
    replacement = bad[0]["replacement"]
    assert replacement == fixture["leaking"], (
        f"the replacement is not the commit that holds the blob: {replacement!r}"
    )
    assert replacement != fixture["wrong"], (
        "the replacement is the id the request already named, which is the defect itself"
    )


def test_the_corrected_request_carries_the_replacement(
    fixture: dict[str, str],
) -> None:
    """The text that would go out names the right id.

    **The mutation.** Print the request's own text unchanged -- the
    reading that the report and the request are two separate things -- and
    the arm fails, because the text that goes out still carries the wrong
    id.
    """
    payload = _run(fixture, "--emit-request")
    stdout = payload["_stdout"]
    bad = [item for item in _items(payload) if not item["sendable"]]
    assert len(bad) == 1
    replacement = bad[0]["replacement"]
    assert replacement is not None

    # The request's own text still names the wrong id -- the tool does not
    # rewrite the record.
    assert fixture["wrong"] in (Path(fixture["repo"]) / fixture["record"]).read_text(
        encoding="utf-8"
    )

    # **The corrected block for *this* record, and not the other one.** The
    # tool prints a corrected block per record, and the alt record's block
    # names only the delivery item -- so an arm that looked at the last
    # block would find no wrong id in it, and would pass even if the
    # correction had not been made at all. The block is found by the record
    # its header names.
    marker = "--- corrected request ("
    sections = stdout.split(marker)
    own = [
        section
        for section in sections[1:]
        if section.splitlines()[0].startswith(f"{fixture['record']},")
    ]
    assert len(own) == 1, (
        f"the tool printed {len(own)} corrected blocks for the fixture's own "
        f"record; exactly one is expected"
    )
    corrected = own[0]

    # **And the corrected block carries the replacement, not the old id.**
    # This is the whole arm: the text that would go out names the commit
    # that holds the blob.
    assert fixture["wrong"] not in corrected, (
        "the corrected request still carries the id that holds the wrong blob"
    )
    assert replacement in corrected, "the corrected request does not carry the replacement id"
    # **And the replacement is on the blob's own paragraph.** The
    # corrected text is a blockquote and it is wrapped, so the blob id and
    # the commit id sit on neighbouring lines; what matters is that they
    # belong to the same item. A correction that put the right id in the
    # wrong item's paragraph would read correctly and say nothing.
    lines = corrected.splitlines()
    for index, line in enumerate(lines):
        if replacement in line:
            paragraph = " ".join(other for other in lines[max(0, index - 3) : index + 4])
            assert fixture["leaking_blob"] in paragraph, (
                "the replacement id is not in the paragraph that carries the "
                f"blob it belongs to: {paragraph!r}"
            )
            break
    else:
        raise AssertionError("the corrected request does not carry the replacement id at all")


def test_the_check_refuses_an_id_it_cannot_resolve(fixture: dict[str, str]) -> None:
    """An unresolvable id is reported, not guessed at.

    **The mutation.** Map an unresolvable id onto the nearest id that
    does resolve -- the reading that a request with one bad id is nearly
    right -- and the arm fails, because the tool then reports the request
    as sendable.
    """
    module = _load_tool()
    tool_repo = Path(fixture["repo"])
    rule = module.load_name_rule(REPO_ROOT)
    missing = "0" * 40
    item = module.RequestItem(
        blob=fixture["leaking_blob"],
        path=DOC,
        commit=missing,
        block=1,
    )
    finding = module.check_item(tool_repo, tool_repo, rule, item, ("main",), ("main",))
    assert finding.commit_kind is None, "the check resolved an id that resolves to nothing"
    assert finding.sendable is False, "the check called an unresolvable id sendable"
    assert "does not resolve" in (finding.problem or ""), (
        f"the reason given is not the reason: {finding.problem!r}"
    )
    assert finding.replacement is None, (
        "the check guessed a replacement for an id it could not resolve"
    )


def test_the_exit_code_says_whether_the_request_can_go_out(
    fixture: dict[str, str],
) -> None:
    """The tool's exit code is the gate.

    **The mutation.** Always exit 0 -- the reading that the report is the
    answer and the code is decoration -- and the arm fails, because a
    request with a wrong id would then pass the check.
    """
    payload = _run(fixture)
    assert payload["_returncode"] == 1, (
        "the tool exited 0 while the request names an id that does not hold the blob it asks about"
    )
    assert payload["all_sendable"] is False
