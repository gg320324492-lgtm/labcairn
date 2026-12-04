"""The purge chain, walked from one entry point: check, send, confirm.

**Why this file exists.** ``scripts/check_purge_request.py`` checks the
request before it goes out and ``scripts/check_purge_confirmation.py``
confirms it after -- two commands, two readings, and the owner in the
middle deciding which text to send and what to look for afterwards.
``scripts/check_purge_chain.py`` closes that gap: one entry point, walked
twice, whose first half prints the text that should be sent and writes it
outside the repository with its digest, and whose second half re-runs the
check and then asks the host.

**What the witness holds.** The same shape of fixture the two halves'
witnesses build -- a leak commit, a clean replacement, an orphan-branch
commit with the same subject holding a different blob, a delivery commit
no ref reaches -- and a request with two items, as the real one has: one
the check vouches for and one it refuses.

**The arms are:**

* the check half **takes the refused item out** of the text to send, and
  rewrites the request's own opening count to what remains;
* the check half **writes that text outside the repository** and prints
  its sha256, so the text sent is the text checked;
* the check half **sends nothing** -- a host that answers on localhost
  receives no ask from it;
* the confirm half **re-runs the check** and asks only about the objects
  the sendable text names;
* a confirmation whose host still answers **200** exits 1, and one whose
  host answers **500** is refused;
* the entry point is **one command**: the confirm half is reached by the
  same script the check half ran, not by a second tool.

**The fixture's name is built from code points**, so this file spends
none of the budget it protects.
"""

from __future__ import annotations

import contextlib
import hashlib
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from child_encoding import CHILD_OUTPUT_ERRORS, GIT_OUTPUT_ENCODING
from deadline_support import COMMAND_TIMEOUT_SECONDS, bounded_git

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOL = REPO_ROOT / "scripts" / "check_purge_chain.py"

#: The name-shaped run the fixture leaks: one surname and one title,
#: **built from code points** so this file does not carry the Chinese it
#: watches.
NAME = "".join(chr(cp) for cp in (0x674E, 0x8001, 0x5E08))

#: The document the fixture leaks the name into.
DOC = "docs/acceptance/fixture-corpus.md"

#: The record that carries the fixture's request.
RECORD = "docs/acceptance/fixture-purge-request.md"

#: A record whose only item the check refuses -- for the arm that says a
#: request nothing can be sent from vouches for nothing.
RECORD_ALL_REFUSED = "docs/acceptance/fixture-purge-request-all-refused.md"

#: Where the chain writes the text to send. The witness points the chain
#: at a directory of its own, so the arm can read what was written without
#: touching the machine's real one.
SEND_DIR_KEY = "send_dir"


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


#: How many times this run has built the fixture template, and how many
#: copies of it have been handed out. The witnesses below read both: a
#: fixture that went back to building the history per test makes the first
#: grow past one, and a handed-out template that was not copied makes the
#: second disagree with what a test can see in its own tree.
_TEMPLATE_BUILDS = 0
_TEMPLATE_COPIES = 0

#: The template built so far, by the absolute path of its directory.
_TEMPLATES: dict[str, dict[str, Any]] = {}

#: The name of the template directory, under the run's base temp directory.
TEMPLATE_NAME = "purge-chain-fixture-template"


def _build_fixture_repo(repo_dir: Path) -> dict[str, Any]:
    """A history with the defect, at *repo_dir*, and the ids in it.

    The same shape the two halves' witnesses build: a leak commit, a clean
    replacement, an orphan-branch commit with the same subject and author
    date holding a different blob at the same path, and a delivery commit
    no ref reaches. The request names the delivery leak with the commit
    that does hold it -- the sendable half -- and the ``main`` leak with
    the wrong commit -- the refused half.

    **Every real build counts here**, in the builder itself rather than in
    the memo: a fixture that went back to building the history per test
    calls this function directly, and a counter that only the memo moved
    would stay where it was while the work it watches came back.
    """
    global _TEMPLATE_BUILDS
    repo = repo_dir / "fixture"
    repo.mkdir(parents=True)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "fixture@example.invalid")
    _git(repo, "config", "user.name", "The Fixture")

    # 1. The leak.
    _write(repo, DOC, f"# Corpus\n\nThe advisor is {NAME}.\n\nThe review was thorough.\n")
    leaking = _commit(repo, "the second body of material is read, and it is in the chain")

    # 2. The clean replacement.
    _write(repo, DOC, "# Corpus\n\nThe record names no advisor.\n")
    _commit(repo, "the record names no advisor, and the first corpus's record named none")

    # 3. The wrong commit: same subject, different blob.
    _git(repo, "checkout", "--orphan", "other")
    _git(repo, "rm", "-rf", ".")
    _write(repo, DOC, "# Corpus\n\nA different document entirely.\n")
    wrong = _commit(repo, "the second body of material is read, and it is in the chain")

    # 4. A branch that keeps the leaking commit reachable.
    _git(repo, "checkout", "main")
    _git(repo, "branch", "keep-the-leak", leaking)

    leaking_blob = _git(repo, "rev-parse", f"{leaking}:{DOC}").strip()
    wrong_blob = _git(repo, "rev-parse", f"{wrong}:{DOC}").strip()

    # **The delivery item.** A blob no ref reaches, named with the commit
    # that does hold it -- the correct half of the real request. Its blob
    # carries no name; it is the record the tree still points readers at.
    _git(repo, "checkout", "--orphan", "delivery")
    delivery_doc = "docs/acceptance/fixture-delivery.md"
    _write(repo, delivery_doc, "# Delivery\n\nThe second body of material is read.\n")
    delivery = _commit(repo, "the second body of material is read, and it is in the chain")
    delivery_blob = _git(repo, "rev-parse", f"{delivery}:{delivery_doc}").strip()
    _git(repo, "checkout", "main")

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

    # **A record whose only item the check refuses.** The confirm half
    # has to stop at the check for this one: there is nothing the host
    # was asked to remove, so there is nothing to confirm.
    all_refused = (
        "> Repository: https://github.com/gg320324492-lgtm/labcairn\n"
        ">\n"
        "> One object in this repository carries a person's name, and we are\n"
        "> asking for it to be removed from the repository's object store.\n"
        ">\n"
        f"> **1.** The blob `{leaking_blob}`, at the path\n"
        f"> `{DOC}`, last held by the commit `{wrong}` (2026-11-01). This one is\n"
        "> **still reachable**: it is an ancestor of the default branch.\n"
        "> We are **not** asking you to remove this object, because it is not\n"
        "> yet unreachable.\n"
    )
    _write(
        repo,
        RECORD_ALL_REFUSED,
        "# The fixture's request, nothing sendable in it\n\nThe request:\n\n" + all_refused,
    )

    _TEMPLATE_BUILDS += 1
    return {
        "repo": repo,
        "record": RECORD,
        "record_all_refused": RECORD_ALL_REFUSED,
        "leaking": leaking,
        "leaking_blob": leaking_blob,
        "wrong": wrong,
        "wrong_blob": wrong_blob,
        "delivery": delivery,
        "delivery_doc": delivery_doc,
        "delivery_blob": delivery_blob,
        SEND_DIR_KEY: repo_dir / "send",
    }


def _template_fixture(
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, Any]:
    """The fixture template, built once for this run.

    **Why a template.** The history costs about a second of git spawns to
    build (measured 2026-12-04: 22 spawns at ~33 ms each on Windows), and it
    was being rebuilt for every one of the eight tests. The ids are
    content-addressed, so every copy of the template holds the same objects;
    what a test varies is its own tree, which is why the fixture below hands
    out a copy rather than the template itself.

    **The base temp directory is the run's own**, and pytest clears it on the
    way in, so a template found here was built by this run. A directory left
    by a half-finished build has no request record -- the file this build
    writes last -- and is removed before the build is retried.
    """
    root = tmp_path_factory.getbasetemp() / TEMPLATE_NAME
    key = str(root)
    if key not in _TEMPLATES and not (root / "fixture" / RECORD).exists():
        shutil.rmtree(root, ignore_errors=True)
        _TEMPLATES[key] = _build_fixture_repo(root)
    return _TEMPLATES[key]


def _copy_for(
    target: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, Any]:
    """*target*, a copy of the template, with the ids it hands out.

    **The copy is the point.** ``shutil.copytree`` writes every byte under
    the target, so a test that writes a record of its own (the one that asks
    about a request nothing can send) changes only its own tree. Handing
    out the template itself would be one file under two names, and the
    first test that wrote would be writing into the next test's repository.
    """
    global _TEMPLATE_COPIES
    template = _template_fixture(tmp_path_factory)
    repo = target / "fixture"
    shutil.copytree(template["repo"], repo)
    _TEMPLATE_COPIES += 1
    handed = dict(template)
    handed["repo"] = repo
    handed[SEND_DIR_KEY] = target / "send"
    return handed


@pytest.fixture
def fixture(tmp_path: Path, tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    """A history with the defect, and the ids the chain is asked about.

    A copy of the template, built once for the run. The ids it hands out
    are the template's, and they are right for any copy: git history is
    content-addressed, so every copy holds the same objects.
    """
    return _copy_for(tmp_path, tmp_path_factory)


class _ScriptedHost:
    """A service on localhost that answers the way the host does.

    **The witness reads what the client asked and whether it read the
    body**, so an arm can tell a tool that asks from one that follows a
    redirect, and a tool that reads a body from one that reads none.
    """

    def __init__(self, answers: dict[str, int]) -> None:
        self._answers = answers
        self._redirects: dict[str, str] = {}
        self.requests: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        service = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, format: str, *args: Any) -> None:
                """The service says nothing; the witness reads what it was asked."""

            def do_GET(self) -> None:
                status = service._answers.get(self.path, 404)
                with service._lock:
                    service.requests.append({"path": self.path, "status_answered": status})
                body = b"x" * (64 * 1024)
                self.send_response(status)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                with contextlib.suppress(OSError):
                    self.wfile.write(body)

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    @property
    def origin(self) -> str:
        address = self._server.server_address
        host = address[0].decode() if isinstance(address[0], bytes) else address[0]
        return f"http://{host}:{address[1]}"

    def stop(self) -> None:
        """Stop answering."""
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=10)


def _run(
    fixture: dict[str, Any],
    *extra: str,
    confirm: bool = False,
    records: list[str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Walk the chain, against the fixture.

    **The records are a parameter, not a constant.** An arm that needs a
    record whose every item the check refuses passes that record here;
    a helper that always passed the two-item record would make that arm
    read a request somebody else sent.
    """
    argv = [
        sys.executable,
        "-I",
        str(TOOL),
        "--repo",
        str(fixture["repo"]),
        "--send-dir",
        str(fixture[SEND_DIR_KEY]),
    ]
    for record in records if records is not None else [fixture["record"]]:
        argv += ["--record", record]
    if confirm:
        argv.append("--confirm")
    argv += list(extra)
    return subprocess.run(
        argv,
        capture_output=True,
        text=True,
        encoding=GIT_OUTPUT_ENCODING,
        errors=CHILD_OUTPUT_ERRORS,
        timeout=COMMAND_TIMEOUT_SECONDS,
        check=False,
    )


def _asks(host: _ScriptedHost) -> list[dict[str, Any]]:
    """Every ask the service received."""
    return list(host.requests)


def _sendable_section(stdout: str, record: str) -> str:
    """The text the check half printed between its own markers.

    **The section is found by the record its header names**, not by
    position: the tool prints one section per request block, and an arm
    that looked at the last one would find nothing in it if the fixture's
    block were not the last.
    """
    marker = "--- the text to send ("
    sections = stdout.split(marker)
    own = [section for section in sections[1:] if section.splitlines()[0].startswith(f"{record},")]
    assert len(own) == 1, f"the tool printed {len(own)} sections for {record}"
    # **The section's first line is its own header**, which the split
    # leaves behind; the text to send is what follows it.
    return "\n".join(own[0].splitlines()[1:])


# ---------------------------------------------------------------------------
# The check half
# ---------------------------------------------------------------------------


def test_the_check_half_takes_the_refused_item_out(
    fixture: dict[str, Any],
) -> None:
    """The text to send is the request with the refused item gone.

    **The mutation.** Send the request's own text unchanged -- the reading
    that the check and the text are two separate things -- and the arm
    fails, because the text that would go out still names the object the
    check refused, and the host would be asked to remove an object this
    repository still holds.
    """
    payload = _run(fixture)
    assert payload.returncode == 1, (
        f"the check half exited {payload.returncode} for a request with one "
        f"refused item:\n{payload.stdout}\n{payload.stderr}"
    )
    section = _sendable_section(payload.stdout, fixture["record"])
    text = section.split("--- end ---")[0].lstrip()

    # **The refused item is gone whole.** Its blob id names no line of
    # what remains, and neither does the commit the check refused.
    # **The refused item is gone whole, and its blob id is the test.** The
    # check may replace a *correctable* commit id with the one that holds
    # the blob, so a commit id is not a stable identity of an item: the
    # id that goes out is not the id that was refused. The blob id is the
    # item's own, and it is never replaced -- so if the item was taken
    # out, its blob id names no line of what remains.
    assert fixture["wrong_blob"] not in text, (
        "the refused item's blob is still named in the text to send"
    )
    assert fixture["leaking_blob"] not in text, (
        "the blob the refused item asks about is still named in the text"
    )
    # **The sentable item is still there, with its own ids.**
    assert fixture["delivery"] in text, (
        "the item the check vouches for was taken out with the refused one"
    )
    assert fixture["delivery_blob"] in text, (
        "the sendable item's blob is gone from the text to send"
    )


def test_the_check_half_rewrites_the_opening_count(fixture: dict[str, Any]) -> None:
    """The request's first sentence says how many objects remain.

    **The mutation.** Leave the opening sentence untouched -- the reading
    that the count is the record's business, not the text's -- and the arm
    fails, because a request that opens "Two objects carry a person's
    name" and asks for one lies in its first sentence, and the host reads
    the first sentence.
    """
    payload = _run(fixture)
    section = _sendable_section(payload.stdout, fixture["record"])
    text = section.split("--- end ---")[0].lstrip()

    assert "Two objects" not in text, (
        f"the opening count still says Two after an item was taken out:\n{text}"
    )
    first = next(
        line
        for line in text.splitlines()
        if "repository carries" in line or "repository carry" in line
    )
    assert "One object in this repository carries" in first, (
        f"the opening sentence does not say what remains: {first!r}"
    )


def test_the_check_half_writes_the_text_outside_the_repository(
    fixture: dict[str, Any],
) -> None:
    """The text to send is a file, outside the repository, with its digest.

    **The mutation.** Print the text and write no file -- the reading that
    the owner will copy it out by hand -- and the arm fails, because there
    is then nothing that says the bytes sent are the bytes checked.
    """
    payload = _run(fixture)
    section = _sendable_section(payload.stdout, fixture["record"])
    # **The trailing newline is print's, not the text's.** The tool prints
    # the text and then its end marker, so the section carries one
    # newline the file does not; stripping it is what makes the two
    # comparable.
    text = section.split("--- end ---")[0].rstrip("\n")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()

    written = sorted(fixture[SEND_DIR_KEY].glob("*.md"))
    assert len(written) == 1, f"the check half wrote {len(written)} file(s)"
    assert written[0].parent != REPO_ROOT, "the text to send was written inside the repository"
    assert written[0].read_text(encoding="utf-8") == text, (
        "the file written is not the text the check printed"
    )
    printed = [line for line in payload.stdout.splitlines() if line.startswith("sha256: ")]
    assert printed, "the check half printed no digest"
    assert printed[0].split(": ", 1)[1] == digest, (
        "the printed digest is not the digest of the text checked"
    )
    assert str(written[0]) in payload.stdout, "the printed path is not the file that was written"


def test_the_check_half_sends_nothing(fixture: dict[str, Any]) -> None:
    """The check half asks no host for anything.

    **The mutation.** Let the check half ask the host as well -- the
    reading that checking and confirming are one step -- and the arm
    fails, because the host receives asks from a phase whose whole job is
    to say what may be sent, and a host that is asked before the request
    goes out is a host that is asked by the wrong half.
    """
    host = _ScriptedHost({})
    try:
        payload = _run(fixture, "--origin", host.origin, "--raw-origin", host.origin)
    finally:
        host.stop()
    assert payload.returncode == 1, f"the check half exited {payload.returncode}:\n{payload.stderr}"
    assert not _asks(host), (
        "the check half asked the host; sending the request is the "
        "owner's action and only the owner's"
    )


# ---------------------------------------------------------------------------
# The confirm half
# ---------------------------------------------------------------------------


def test_the_confirm_half_confirms_a_purged_object(fixture: dict[str, Any]) -> None:
    """Every ask of the object the text names comes back 404.

    **The mutation.** Read any ask's answer as gone whatever it says --
    the reading that a request was sent, so it must have worked -- and
    the arm fails, because a host that still answers 200 is reported as
    confirmed gone.
    """
    host = _ScriptedHost(
        {
            f"/git/blobs/{fixture['delivery_blob']}": 404,
            f"/git/commits/{fixture['delivery']}": 404,
            f"/{fixture['delivery']}/{fixture['delivery_doc']}": 404,
        }
    )
    try:
        payload = _run(fixture, "--origin", host.origin, "--raw-origin", host.origin, confirm=True)
    finally:
        host.stop()
    assert payload.returncode == 0, (
        f"the confirm half exited {payload.returncode} for a host that "
        f"answered 404 for every ask:\n{payload.stdout}\n{payload.stderr}"
    )
    assert {ask["path"] for ask in _asks(host)} == {
        f"/git/blobs/{fixture['delivery_blob']}",
        f"/git/commits/{fixture['delivery']}",
        f"/{fixture['delivery']}/{fixture['delivery_doc']}",
    }, f"the confirm half asked {sorted(ask['path'] for ask in _asks(host))}"

    # **The refused object is never asked about.** It was taken out of the
    # text that went out, so there is nothing to confirm about it, and an
    # ask about it would be noise in a report about what went out.
    refused = {
        f"/git/blobs/{fixture['leaking_blob']}",
        f"/git/commits/{fixture['wrong']}",
    }
    assert not refused & {ask["path"] for ask in _asks(host)}, (
        "the confirm half asked about the object the text to send left out"
    )


def test_the_confirm_half_refuses_an_object_still_served(
    fixture: dict[str, Any],
) -> None:
    """One ask answering 200 exits 1 and says still served.

    **The mutation.** Treat any non-404 as gone -- the reading that a 200
    after a purge is the host answering from a cache -- and the arm fails,
    because a host that still serves the object is reported as purged.
    """
    host = _ScriptedHost(
        {
            f"/git/blobs/{fixture['delivery_blob']}": 200,
            f"/git/commits/{fixture['delivery']}": 404,
            f"/{fixture['delivery']}/{fixture['delivery_doc']}": 404,
        }
    )
    try:
        payload = _run(fixture, "--origin", host.origin, "--raw-origin", host.origin, confirm=True)
    finally:
        host.stop()
    assert payload.returncode == 1, (
        f"the confirm half exited {payload.returncode} for a host that "
        f"still serves the object:\n{payload.stdout}"
    )
    assert "still served" in payload.stdout, "the report does not say the object is still served"


def test_the_confirm_half_refuses_a_host_that_answers_nothing(
    fixture: dict[str, Any],
) -> None:
    """A 500 is neither gone nor served, and the chain refuses it.

    **The mutation.** Round any failure to gone -- the reading that a
    purge that cannot be told from a host that is down is a purge -- and
    the arm fails, because the chain exits 0 over a host that refused to
    answer.
    """
    host = _ScriptedHost(
        {
            f"/git/blobs/{fixture['delivery_blob']}": 500,
            f"/git/commits/{fixture['delivery']}": 404,
            f"/{fixture['delivery']}/{fixture['delivery_doc']}": 404,
        }
    )
    try:
        payload = _run(fixture, "--origin", host.origin, "--raw-origin", host.origin, confirm=True)
    finally:
        host.stop()
    assert payload.returncode == 2, (
        f"the chain exited {payload.returncode} for a host that answered 500:\n"
        f"{payload.stdout}\n{payload.stderr}"
    )
    assert "refused" in payload.stderr, (
        "the refusal is not said on stderr, where a reader looks for it"
    )


def test_the_confirm_half_re_runs_the_check(fixture: dict[str, Any]) -> None:
    """Confirming a request that cannot be sent confirms nothing.

    **The mutation.** Skip the pre-send re-run in the confirm half -- the
    reading that the request went out, so it was checked -- and the arm
    fails, because a record whose every item the check refuses is then
    confirmed against a host that was never asked for anything.
    """
    # **The request is refused whole.** Every item it names is refused, so
    # the text to send is empty and there is nothing the host was asked
    # about: the confirm half must stop at the check, not at the host.
    payload = _run(fixture, confirm=True, records=[fixture["record_all_refused"]])
    assert payload.returncode == 2, (
        f"the confirm half exited {payload.returncode} for a request whose "
        f"every item the check refuses:\n{payload.stdout}\n{payload.stderr}"
    )
    assert "nothing was sent" in payload.stderr, (
        "the confirm half did not say that the request vouches for nothing"
    )


# ---------------------------------------------------------------------------
# The witnesses of the template
# ---------------------------------------------------------------------------


def test_the_history_is_built_once_for_the_run(
    tmp_path_factory: pytest.TempPathFactory,
    request: pytest.FixtureRequest,
) -> None:
    """The witness of the saving: the template is built once, not per test.

    **This is the witness of the saving, and it does not depend on the order
    the file runs in.** The counters are read around the calls this test
    makes itself: the first ``_template_fixture`` may build (an earlier test
    may already have), the second must not, and asking the fixture for a
    history must not either. So the numbers it compares are deltas, and a
    template an earlier test built does not make it pass or fail.

    **Three ways back to the old shape turn it red.** A fixture that
    rebuilds the history per test moves the build count when the fixture is
    asked for. One that builds the template per module moves it on the
    second call. One that hands out the template instead of a copy returns
    the template itself, and the last assertion says so.
    """
    builds_before = _TEMPLATE_BUILDS
    first = _template_fixture(tmp_path_factory)
    builds_after_first = _TEMPLATE_BUILDS
    second = _template_fixture(tmp_path_factory)

    assert second == first
    assert builds_after_first - builds_before <= 1, (
        "asking for the template the first time built it more than once"
    )
    assert builds_after_first == _TEMPLATE_BUILDS, (
        "asking for the template a second time built it again"
    )

    handed = request.getfixturevalue("fixture")
    assert handed != first, "the fixture handed out the template itself, not a copy"
    assert builds_after_first == _TEMPLATE_BUILDS, "asking for a fixture built the history again"


def test_a_write_into_one_copy_is_invisible_to_the_next(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The witness of the copy: a write into one tree reaches no other.

    **The copy is the point.** Two trees handed out from the same template,
    a marker written into the first, and the second and the template itself
    must not see it. A hard link is one file under two names, so a copy that
    linked instead of writing would make the first test's write the next
    test's starting state.
    """
    first_target = tmp_path_factory.getbasetemp() / "witness-first"
    second_target = tmp_path_factory.getbasetemp() / "witness-second"
    first = _copy_for(first_target, tmp_path_factory)
    second = _copy_for(second_target, tmp_path_factory)

    # **The write is into a file the template already holds.** A write of a
    # new file would not catch a linked copy -- a link is one file under two
    # names, so only the file that already exists can show it. This rewrites
    # the corpus the fixture's history holds, byte for byte.
    _write(first["repo"], DOC, "# written by the first copy\n")

    assert (second["repo"] / DOC).read_text(encoding="utf-8") != (
        "# written by the first copy\n"
    ), "the first copy's write reached the second's"
    template = _template_fixture(tmp_path_factory)
    assert (template["repo"] / DOC).read_text(encoding="utf-8") != (
        "# written by the first copy\n"
    ), "the first copy's write reached the template"
