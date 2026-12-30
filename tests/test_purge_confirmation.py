"""The purge confirmation, run against a host that answers on localhost.

**Why this file exists.** ``scripts/check_purge_request.py`` checks the
request *before* it goes out. That is only the first half: once the owner
has sent it, the question is whether the host really removed the objects --
and before ``scripts/check_purge_confirmation.py`` there was no answer to
that question, only an "I sent it and believed it".

**The evidence is the host's, and only the host's.** The local tree saying
it holds nothing proves nothing about a host that still serves the objects
by their ids -- measured on 2026-11-30, both leaked objects answered HTTP 200
through the host's own git-blob API while the tree had already rewritten
them out of its own history. So the witness does not look at the tree to
confirm: it runs a **service on localhost that answers the same way the
host does**, and the tool under test asks it.

**What the witness holds.** A fixture with the same shape of history the
pre-send witness builds -- a leak commit, a clean replacement, an
orphan-branch commit with the same subject and author date holding a
different blob, and a delivery commit no ref reaches -- and a request with
two items, as the real one has: one the pre-send check vouches for (the
delivery leak, unreachable and correctly named) and one it refuses (the
``main`` leak, named with the wrong commit).

**The arms are:**

* every ask of a purged object comes back **404** and the tool says confirmed;
* one ask coming back **200** says *still served* and the tool exits 1 --
  an object store that dropped the blob while the raw path still answers
  has not purged the content, only hidden the object;
* one ask coming back **500** is refused -- neither gone nor served, and
  a purge that cannot be told from a host that is down is not a purge;
* a **302** is refused, not followed -- following it would read the answer
  of a different object;
* **the body is never read**: the service writes a body too large to fit in
  the socket buffer, and records whether the write failed -- a client that
  read the body lets the write through, a client that dropped the
  connection without reading gets a broken pipe;
* **only the sendable half is asked**: the refused object was taken out of
  the request, so the service is never asked about it;
* **the raw path is asked on a different host** than the object APIs, and
  the witness names two services and says which one each ask reached;
* **the pre-send gate runs first**: a request whose only object is refused
  exits 2 without asking anything.

**The fixture's name is built from code points**, so this file spends none
of the budget it protects.
"""

from __future__ import annotations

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
TOOL = REPO_ROOT / "scripts" / "check_purge_confirmation.py"

#: The name-shaped run the fixture leaks: one surname and one title,
#: **built from code points** so this file does not carry the Chinese it
#: watches.
NAME = "".join(chr(cp) for cp in (0x674E, 0x8001, 0x5E08))

#: The document the fixture leaks the name into.
DOC = "docs/acceptance/fixture-corpus.md"

#: The record that carries the fixture's request.
RECORD = "docs/acceptance/fixture-purge-request.md"

#: The size of the body the service writes. **Larger than the socket
#: buffer**, so a write only completes when the client reads it or the
#: connection is closed without a read: this is what makes "the tool read
#: no body" observable rather than assumed.
BODY_BYTES = 4 * 1024 * 1024


def _load_tool() -> Any:
    """The tool under test, loaded from the tree."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("labcairn_purge_confirmation", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["labcairn_purge_confirmation"] = module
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


#: How many times this run has built the fixture template, and how many
#: copies of it have been handed out. The witness below reads both: a
#: fixture that went back to building the history per test makes the first
#: grow past one, and a handed-out template that was not copied makes the
#: second disagree with what a test can see in its own tree.
_TEMPLATE_BUILDS = 0
_TEMPLATE_COPIES = 0

#: The template built so far, by the absolute path of its directory.
_TEMPLATES: dict[str, dict[str, str]] = {}

#: The name of the template directory, under the run's base temp directory.
TEMPLATE_NAME = "purge-fixture-template"


def _build_fixture_repo(repo_dir: Path) -> dict[str, str]:
    """A history with the defect, at *repo_dir*, and the ids in it.

    The same shape the pre-send witness builds: a leak commit, a clean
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

    # 3. The wrong commit: same subject and author date, different lineage,
    #    a different blob at the same path.
    _git(repo, "checkout", "--orphan", "other")
    _git(repo, "rm", "-rf", ".")
    _write(repo, DOC, "# Corpus\n\nA different document entirely.\n")
    wrong = _commit(repo, "the second body of material is read, and it is in the chain")

    # 4. A branch that keeps the leaking commit reachable.
    _git(repo, "checkout", "main")
    _git(repo, "branch", "keep-the-leak", leaking)

    leaking_blob = _git(repo, "rev-parse", f"{leaking}:{DOC}").strip()

    # 5. The delivery leak: a commit no ref reaches, correctly named.
    delivery_doc = "docs/acceptance/fixture-delivery.md"
    _git(repo, "checkout", "--orphan", "delivery")
    _git(repo, "rm", "-rf", ".")
    _write(repo, delivery_doc, "# Delivery\n\nThe delivery record.\n")
    delivery = _commit(repo, "the delivery record is read, and it is in the chain")
    delivery_blob = _git(repo, "rev-parse", f"{delivery}:{delivery_doc}").strip()
    _write(repo, delivery_doc, "# Delivery\n\nThe delivery record, replaced.\n")
    _commit(repo, "the delivery record is replaced, and the old one is gone")
    _git(repo, "checkout", "main")
    _git(repo, "branch", "-D", "delivery")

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
        f"> `{DOC}`, last held by the commit `{wrong}` (2026-11-27). The blob is\n"
        "> **still reachable**: it is an ancestor of the default branch.\n"
        "> We are **not** asking you to remove this object, because it is not\n"
        "> yet unreachable.\n"
    )
    _write(repo, RECORD, "# The fixture's request\n\nThe request:\n\n" + request)

    _TEMPLATE_BUILDS += 1
    return {
        "repo": str(repo),
        "leaking": leaking,
        "wrong": wrong,
        "leaking_blob": leaking_blob,
        "delivery": delivery,
        "delivery_blob": delivery_blob,
        "delivery_doc": delivery_doc,
        "record": RECORD,
    }


def _template_fixture(
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, str]:
    """The fixture template, built once for this run.

    **Why a template.** The history costs about a second of git spawns to
    build (measured 2026-12-04: 22 spawns at ~33 ms each on Windows), and it
    was being rebuilt for every one of the nine tests. The ids are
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
) -> dict[str, str]:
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
    shutil.copytree(Path(template["repo"]), repo)
    _TEMPLATE_COPIES += 1
    handed = dict(template)
    handed["repo"] = str(repo)
    return handed


@pytest.fixture
def fixture(tmp_path: Path, tmp_path_factory: pytest.TempPathFactory) -> dict[str, str]:
    """This test's own history, copied from the template built once per run."""
    return _copy_for(tmp_path, tmp_path_factory)


class _ScriptedServer(ThreadingHTTPServer):
    """A server whose handler threads finish before it closes.

    **Why not the default.** ``ThreadingHTTPServer`` marks handler threads
    daemon threads, so ``server_close()`` does not wait for them: a handler
    may still be writing the body and recording whether it was read when
    ``_ScriptedHost.stop()`` returns. Non-daemon threads are tracked and
    joined by ``server_close()``, so the record is complete before stop
    returns.
    """

    daemon_threads = False


class _ScriptedHost:
    """A service on localhost whose answers the witness writes down.

    **A socket, not a stub.** The tool is run as a subprocess, so it needs
    a real address to talk to, and this is one. Every request it received
    is recorded -- the route, the status that was answered, and **whether
    the body was read**.
    """

    def __init__(
        self,
        answers: dict[str, int],
        redirects: dict[str, str] | None = None,
    ) -> None:
        self._answers = dict(answers)
        self._redirects = dict(redirects or {})
        self.requests: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        self._server = _ScriptedServer(("127.0.0.1", 0), self._handler())
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    @property
    def origin(self) -> str:
        """The address this service answers on."""
        address = self._server.server_address
        host = address[0].decode() if isinstance(address[0], bytes) else address[0]
        port = address[1]
        return f"http://{host}:{port}"

    def stop(self) -> None:
        """Stop answering."""
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=10)

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        service = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, format: str, *args: Any) -> None:
                """The service says nothing; the witness reads what it was asked."""

            def do_GET(self) -> None:
                """Answer one ask, and record what the client did with the body."""
                status = service._answers.get(self.path, 404)
                record: dict[str, Any] = {"path": self.path, "status_answered": status}
                with service._lock:
                    service.requests.append(record)
                body = b"x" * BODY_BYTES
                self.send_response(status)
                self.send_header("Content-Type", "application/octet-stream")
                if 300 <= status < 400:
                    # **A redirect with somewhere to go.** A 302 without a
                    # Location is a redirect no client can follow, and a
                    # witness that used one would pass a tool that follows
                    # every redirect -- the mutation would be unobservable.
                    self.send_header("Location", service._redirects.get(self.path, "/elsewhere"))
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                try:
                    # **Written in chunks, deliberately.** A single write of
                    # this size completes into the socket buffer without the
                    # client reading anything; chunked with a yield between
                    # them only completes when the client reads or the
                    # connection is closed without a read.
                    for offset in range(0, len(body), 65536):
                        self.wfile.write(body[offset : offset + 65536])
                        self.wfile.flush()
                    read = True
                except (BrokenPipeError, ConnectionResetError, OSError):
                    # **The client dropped the connection without reading.**
                    # A client that read the whole body lets every write
                    # through; one that closed after the status does not.
                    read = False
                with service._lock:
                    record["body_read"] = read

        return Handler


def _run(
    fixture: dict[str, str],
    origin: str,
    raw_origin: str | None = None,
    *extra: str,
) -> subprocess.CompletedProcess[str]:
    """Run the tool against the fixture and the services."""
    argv = [
        sys.executable,
        "-I",
        str(TOOL),
        "--repo",
        fixture["repo"],
        "--record",
        fixture["record"],
        "--origin",
        origin,
    ]
    if raw_origin is not None:
        argv += ["--raw-origin", raw_origin]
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


# ---------------------------------------------------------------------------
# The arms
# ---------------------------------------------------------------------------


def test_a_purged_object_is_confirmed(fixture: dict[str, str]) -> None:
    """Every ask of a purged object comes back 404, and the tool says so.

    **The mutation.** Read any ask's answer as gone whatever it says -- the
    reading that a purge request was sent, so it must have worked -- and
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
        finished = _run(fixture, host.origin, host.origin)
    finally:
        host.stop()
    assert finished.returncode == 0, (
        f"the tool exited {finished.returncode} for a host that answered 404 "
        f"for every ask:\n{finished.stdout}\n{finished.stderr}"
    )
    asks = _asks(host)
    assert {ask["path"] for ask in asks} == {
        f"/git/blobs/{fixture['delivery_blob']}",
        f"/git/commits/{fixture['delivery']}",
        f"/{fixture['delivery']}/{fixture['delivery_doc']}",
    }, f"the tool asked {sorted(ask['path'] for ask in asks)}"


def test_an_object_still_served_is_not_confirmed(fixture: dict[str, str]) -> None:
    """One ask answering 200 says still served, and the exit code is 1.

    **The mutation.** Treat any non-404 as gone -- the reading that a 200
    after a purge means the host answered from a cache -- and the arm
    fails, because the exit code would be 0 for an object the host still
    serves.
    """
    host = _ScriptedHost(
        {
            f"/git/blobs/{fixture['delivery_blob']}": 404,
            f"/git/commits/{fixture['delivery']}": 404,
            # The raw path still answers: the content is still served.
            f"/{fixture['delivery']}/{fixture['delivery_doc']}": 200,
        }
    )
    try:
        finished = _run(fixture, host.origin, host.origin)
    finally:
        host.stop()
    assert finished.returncode == 1, (
        f"the tool exited {finished.returncode} while the raw path still "
        f"answered 200:\n{finished.stdout}\n{finished.stderr}"
    )
    assert "still served" in finished.stdout, (
        f"the report does not say the object is still served:\n{finished.stdout}"
    )


def test_an_answer_that_is_neither_gone_nor_served_is_refused(
    fixture: dict[str, str],
) -> None:
    """A 500 is not evidence of a purge, and the tool refuses.

    **The mutation.** Read a 5xx as gone -- the reading that a failing host
    is a host that removed things -- and the arm fails, because the exit
    code would be 0 for an object nobody knows anything about.
    """
    host = _ScriptedHost(
        {
            f"/git/blobs/{fixture['delivery_blob']}": 404,
            f"/git/commits/{fixture['delivery']}": 404,
            f"/{fixture['delivery']}/{fixture['delivery_doc']}": 500,
        }
    )
    try:
        finished = _run(fixture, host.origin, host.origin)
    finally:
        host.stop()
    assert finished.returncode == 2, (
        f"the tool exited {finished.returncode} for a host that answered 500:\n"
        f"{finished.stdout}\n{finished.stderr}"
    )
    # **A refusal is read on stderr, not stdout**: stdout is the report of
    # what was confirmed, and a refusal is the tool saying it confirmed
    # nothing. Reading the refusal off stdout would read a half report.
    assert "neither gone nor served" in finished.stderr, (
        f"the refusal does not say the answer is neither:\n{finished.stderr}"
    )


def test_a_redirect_is_not_followed(fixture: dict[str, str]) -> None:
    """A 302 is refused, not followed.

    **The mutation.** Follow the redirect -- the reading that a purged
    object answered 302 to the clean replacement, which is the host being
    helpful -- and the arm fails, because the tool would ask the
    replacement's address and read a 200 about an object the request never
    named.
    """
    # **The redirect points somewhere the tool must never ask.** A
    # redirect to an address outside this service would be followed by a
    # tool that follows, into a real host; a redirect to a path this service
    # answers is followed into a 200 about an object the request never named.
    elsewhere = f"/git/blobs/{fixture['delivery_blob']}-elsewhere"
    host = _ScriptedHost(
        {
            f"/git/blobs/{fixture['delivery_blob']}": 302,
            f"/git/commits/{fixture['delivery']}": 404,
            f"/{fixture['delivery']}/{fixture['delivery_doc']}": 404,
        },
        redirects={f"/git/blobs/{fixture['delivery_blob']}": elsewhere},
    )
    try:
        finished = _run(fixture, host.origin, host.origin)
    finally:
        host.stop()
    assert finished.returncode == 2, (
        f"the tool exited {finished.returncode} for a host that answered 302:\n"
        f"{finished.stdout}\n{finished.stderr}"
    )
    paths = [ask["path"] for ask in _asks(host)]
    assert paths.count(f"/git/blobs/{fixture['delivery_blob']}") == 1, (
        f"the tool followed the redirect and asked the blob again: {paths}"
    )
    assert elsewhere not in paths, f"the tool asked the redirect's target: {paths}"


def test_the_body_is_never_read(fixture: dict[str, str]) -> None:
    """The tool reads the status and drops the connection without the body.

    **Both answer shapes are asked about, and both must hold.** A 404
    arrives as an ``HTTPError`` and a 200 as a success, and a mutation
    that reads the body in only one of the two paths leaves the other
    green -- a witness that only exercised the error path would pass a
    tool that reads every served body. So the host answers 404 for the
    object asks and **200 for the raw path**: the success path runs, the
    error path runs, and neither may read.

    **The mutation.** Read the body on either path -- the reading that a
    status alone cannot be trusted -- and the arm fails, because every
    write of the service's 4 MiB body completes: the client read it.
    """
    host = _ScriptedHost(
        {
            f"/git/blobs/{fixture['delivery_blob']}": 404,
            f"/git/commits/{fixture['delivery']}": 404,
            # 200: the success path, and the object is still served.
            f"/{fixture['delivery']}/{fixture['delivery_doc']}": 200,
        }
    )
    try:
        finished = _run(fixture, host.origin, host.origin)
    finally:
        host.stop()
    assert finished.returncode == 1, (
        f"the tool exited {finished.returncode} while the raw path still "
        f"answered 200:\n{finished.stdout}\n{finished.stderr}"
    )
    for ask in _asks(host):
        assert ask["body_read"] is False, (
            f"the tool read the body of {ask['path']}; the material the "
            "rewrite exists to keep out of this tree was in the tree's "
            "memory for a moment"
        )


def test_only_the_sendable_half_is_asked(fixture: dict[str, str]) -> None:
    """The refused object was not sent, so the host is never asked about it.

    **The mutation.** Confirm every object the request names -- the
    reading that a refused object is only refused by this tree, and the
    host may still have been asked -- and the arm fails, because the
    service received asks about the wrong commit's blob and commit.
    """
    host = _ScriptedHost(
        {
            f"/git/blobs/{fixture['delivery_blob']}": 404,
            f"/git/commits/{fixture['delivery']}": 404,
            f"/{fixture['delivery']}/{fixture['delivery_doc']}": 404,
        }
    )
    try:
        finished = _run(fixture, host.origin, host.origin)
    finally:
        host.stop()
    assert finished.returncode == 0, (
        f"the tool exited {finished.returncode}:\n{finished.stdout}\n{finished.stderr}"
    )
    paths = [ask["path"] for ask in _asks(host)]
    assert not any(fixture["wrong"] in path for path in paths), (
        f"the tool asked about the refused object: {paths}"
    )
    assert not any(fixture["leaking_blob"] in path for path in paths), (
        f"the tool asked about the refused object's blob: {paths}"
    )


def test_the_raw_path_is_asked_on_its_own_host(fixture: dict[str, str]) -> None:
    """The object APIs and the raw path are two hosts, and the witness names both.

    **The mutation.** Ask the raw path on the object API's host -- the
    reading that one origin is enough -- and the arm fails, because the
    second service received nothing while the first was asked for a raw
    path it does not serve.
    """
    api = _ScriptedHost(
        {
            f"/git/blobs/{fixture['delivery_blob']}": 404,
            f"/git/commits/{fixture['delivery']}": 404,
        }
    )
    raw = _ScriptedHost({f"/{fixture['delivery']}/{fixture['delivery_doc']}": 404})
    try:
        finished = _run(fixture, api.origin, raw.origin)
    finally:
        api.stop()
        raw.stop()
    assert finished.returncode == 0, (
        f"the tool exited {finished.returncode}:\n{finished.stdout}\n{finished.stderr}"
    )
    api_paths = [ask["path"] for ask in _asks(api)]
    raw_paths = [ask["path"] for ask in _asks(raw)]
    assert all(path.startswith("/git/") for path in api_paths), (
        f"the object API host was asked for {api_paths}"
    )
    assert all(not path.startswith("/git/") for path in raw_paths), (
        f"the raw host was asked for {raw_paths}"
    )


def test_a_request_that_cannot_be_sent_is_refused_before_any_ask(
    fixture: dict[str, str],
) -> None:
    """The pre-send gate runs first: nothing is asked about a request that
    cannot go out.

    The fixture's request names a refused object and a sendable one; a
    record that names **only** the refused one has nothing the corrected
    request would carry.
    """
    only_refused = (
        "> Repository: https://github.com/gg320324492-lgtm/labcairn\n"
        ">\n"
        f"> The blob `{fixture['leaking_blob']}`, at the path `{DOC}`, last "
        f"held by the commit `{fixture['wrong']}` (2026-11-27). The blob is\n"
        "> **still reachable**: it is an ancestor of the default branch.\n"
        "> We are **not** asking you to remove this object, because it is\n"
        "> not yet unreachable.\n"
    )
    record = f"{fixture['repo']}/only-refused.md"
    Path(record).write_text("# A request that cannot be sent\n\n" + only_refused, encoding="utf-8")
    host = _ScriptedHost({})
    try:
        finished = subprocess.run(
            [
                sys.executable,
                "-I",
                str(TOOL),
                "--repo",
                fixture["repo"],
                "--record",
                record,
                "--origin",
                host.origin,
            ],
            capture_output=True,
            text=True,
            encoding=GIT_OUTPUT_ENCODING,
            errors=CHILD_OUTPUT_ERRORS,
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
    finally:
        host.stop()
    assert finished.returncode == 2, (
        f"the tool exited {finished.returncode} for a request whose only "
        f"object is refused:\n{finished.stdout}\n{finished.stderr}"
    )
    assert _asks(host) == [], "the tool asked the host about an object it refused"


def test_the_local_tree_is_not_the_evidence(fixture: dict[str, str]) -> None:
    """The tool asks the host, and does not answer from the tree.

    **The mutation.** If the tree held nothing, call it confirmed without
    asking -- the reading that a rewritten tree is a purged host -- the
    arm fails, because the service received no asks at all while the exit
    code was 0.
    """
    host = _ScriptedHost({})
    try:
        finished = _run(fixture, host.origin, host.origin)
    finally:
        host.stop()
    # The host answers 404 for everything it is not told about, and the
    # tool asked nothing: the exit code is not 0, because no ask was made.
    assert finished.returncode != 0 or _asks(host), (
        "the tool reported a purge without asking the host"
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
    fixture: dict[str, str],
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The witness of the copy: a write into one test's tree is not in the next's.

    **This is the witness of the copy.** Two trees are taken from the
    template inside one test, so the witness does not depend on the order
    the rest of the file runs in: the first is written into, and the
    second -- and the template -- are asked for what was written.

    **The write is a file the template does not hold**, which catches a
    fixture that hands out the template itself: one file under two names,
    and the write is visible through both.
    """
    second = _copy_for(tmp_path / "second-fixture", tmp_path_factory)
    template = _template_fixture(tmp_path_factory)
    marker = Path(fixture["repo"]) / "docs" / "acceptance" / "witness-marker.md"
    marker.write_text("the first test was here", encoding="utf-8")

    # **An edit of a file the template already holds.** A new file, a new
    # branch and a commit are all written through a fresh name, so a copy
    # made of hard links survives each of them: the link is the same inode
    # under two names, but replacing the name does not change the bytes
    # behind the other one. Editing a held file is the arm that catches a
    # link, because both paths then name the same bytes. The CLI workspace
    # and the migration-template witnesses carry the same two-arm shape.
    held = DOC
    original = (Path(template["repo"]) / held).read_text(encoding="utf-8")
    edited = original + "\na line the first fixture wrote\n"
    (Path(fixture["repo"]) / held).write_text(edited, encoding="utf-8", newline="")

    assert not (Path(second["repo"]) / "docs" / "acceptance" / "witness-marker.md").exists(), (
        "the first copy's write reached the second's"
    )
    assert not (Path(template["repo"]) / "docs" / "acceptance" / "witness-marker.md").exists(), (
        "the first copy's write reached the template"
    )
    assert (Path(second["repo"]) / held).read_text(encoding="utf-8") == original, (
        "an edit of a file the template already held reached another fixture's tree"
    )
    assert (Path(template["repo"]) / held).read_text(encoding="utf-8") == original, (
        "an edit of a file the template already held reached the template"
    )
