"""Confirm, against the host, that a purge request has been carried out.

**What this is for.** The owner sends the host a request to purge the objects
that carry a person's name. ``scripts/check_purge_request.py`` checks the
request *before* it goes out -- every id it names is resolved against the
tree, and the request is not sent by being written but by being checked.
**That is only the first half.** Once the request has gone out, the question
is whether the host really removed the objects -- and before this tool there
was no answer to that question: no command, no check, no record, only an
"I sent it and believed it".

**The evidence is the host's, and only the host's.** The tree saying it
holds nothing is not evidence: the host still served both leaked objects by
their ids on 2026-11-30 (HTTP 200 through its own git-blob API) while the
local tree had already rewritten them out of its own history. **A tree that
has purged itself proves nothing about a host that has not.** So this tool
asks the host -- by id, through the interface that was measured to serve the
objects -- and reads the status code that answers.

**What "gone" means.** The host answers a status code for an object asked by
its id. **404 is the only answer that means gone.** 200 means the object is
still served. Anything else -- a redirect, a 500, a refused connection, a
timeout -- is *not evidence of either*, and this tool refuses to call it
confirmed: a purge that cannot be told from a host that is merely down is
not a purge anybody can rely on. **The status code is the whole answer and
no body is read**: the bodies are the material the rewrite exists to take
out of this tree, so they are never decoded, never printed and never
written anywhere -- the bytes are dropped on the floor.

**What this tool does.**

* It **re-runs the pre-send check** -- the same tool, loaded as a module, not
  a second copy of it -- because confirming a request that cannot be sent is
  confirming nothing.
* It **says which ids the request asks the host to remove**, and which of
  them the pre-send check vouches for.
* It **asks the host for each of those ids**: the blob, the commit, and the
  raw path at the commit -- the three ways the measurement of 2026-11-30
  asked, and the three that have to be gone.
* It **says, per id, what the host answered**, and whether that answer means
  gone.
* It **refuses** when any of the three asks is not a clean 404: the purge
  is not confirmed for that object, and the tool says which ask failed.

**What this tool does not do.**

* **It sends nothing.** It asks for objects; it does not send a purge
  request, and it does not ask the host to remove anything. Sending the
  request is the owner's action, and this tool runs after it.
* **It reads no body.** Every answer's bytes are dropped unread. A body that
  was read would be material in this tree, which is what the whole
  exercise refuses.
* **It never touches the local tree as evidence.** The tree is used to say
  *which ids to ask* -- that is the pre-send check's business -- and never
  to say whether the host still serves them.

**What it needs.** A checkout of this repository, and an address the host
answers on. The default address is the host this request is about; a witness
runs it against a local server that answers the same way, because a real
request leaves the machine and costs money and this tool must be runnable
without either.

Usage::

    python scripts/check_purge_confirmation.py
    python scripts/check_purge_confirmation.py --record docs/acceptance/...md
    python scripts/check_purge_confirmation.py --origin http://127.0.0.1:PORT
    python scripts/check_purge_confirmation.py --json report.json

The exit code is **0** when every ask the request vouches for came back 404,
**1** when at least one did not, and **2** when the tool refused -- a request
that cannot be sent, an id that does not resolve, or a host that answered
something that is neither gone nor there.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))

#: The checker this tool re-runs. **One chain, not two tools.** A
#: confirmation that re-implemented the pre-send check would drift from it,
#: and a confirmation of a request the checker would refuse is worth nothing.
CHECKER = Path(__file__).resolve().parent / "check_purge_request.py"

#: The tree the tools live in: it carries the records and the name rule.
TOOL_TREE = Path(__file__).resolve().parent.parent

#: The host's git-blob API, by id -- the interface the 2026-11-30
#: measurement used and found answering 200 for both leaked objects.
BLOB_ROUTE = "/git/blobs/{id}"

#: The host's git-commit API, by id.
COMMIT_ROUTE = "/git/commits/{id}"

#: The raw file, at a commit and a path -- the third ask, and the one that
#: says the *content* is gone rather than only the object. **A different
#: origin from the object APIs**: the measurement asked the raw path of the
#: delivery leak through ``raw.githubusercontent.com`` and the blobs through
#: the API, and the two hosts answer separately.
RAW_ROUTE = "/{commit}/{path}"

#: The only answer that means gone.
GONE_STATUS = 404

#: The answer that means still served.
SERVED_STATUS = 200

#: How long to wait for the host, in seconds. A confirmation that hangs is
#: not a confirmation, and the tool says so rather than waiting forever.
TIMEOUT_SECONDS = 30.0


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect handler that does not redirect.

    **A redirect is not an answer about the object.** A host that answers
    302 for a purged object is telling the caller to look somewhere else,
    and following it would read the answer of a different object. Returning
    ``None`` makes urllib raise the 3xx as an HTTP error, which the caller
    then reads as neither gone nor served.
    """

    def redirect_request(
        self,
        req: Any,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> None:
        return None


#: The opener that asks and does not follow.
_OPENER = urllib.request.build_opener(_NoRedirect)


class RefusalError(Exception):
    """The tool refuses to answer, and says why."""


@dataclass
class Ask:
    """One ask of the host, and what it is for.

    ``status`` is ``None`` when the ask never got an answer -- the host
    could not be reached. **That is not a status code:** the host said
    nothing, and a report row that read it as gone would be the exact
    mistake this tool exists to avoid.

    ``origin`` is which host was asked. **The object APIs and the raw path
    are two hosts**, and the measurement asked them separately: a raw path
    that still answers while the object store has dropped the blob is a
    host that has not purged the content, only hidden the object.
    """

    item: dict[str, Any]
    route: str
    what: str
    origin: str
    status: int | None = None

    @property
    def id(self) -> str:
        """The id this ask is about, for the report's one column."""
        if self.route.startswith("/git/blobs/"):
            return str(self.item["blob"])
        if self.route.startswith("/git/commits/"):
            return str(self.item["commit"])
        return str(self.item["commit"])

    @property
    def gone(self) -> bool:
        """Whether the answer this ask received means gone."""
        return self.status == GONE_STATUS


@dataclass
class Confirmation:
    """What one object's confirmation says."""

    blob: str
    path: str
    commit: str
    asks: list[Ask] = field(default_factory=list)

    @property
    def confirmed(self) -> bool:
        """Whether every ask of this object came back gone."""
        return bool(self.asks) and all(ask.gone for ask in self.asks)

    def as_dict(self) -> dict[str, Any]:
        return {
            "blob": self.blob,
            "path": self.path,
            "commit": self.commit,
            "asks": [
                {
                    "what": ask.what,
                    "route": ask.route,
                    "origin": ask.origin,
                    "id": ask.id,
                    "status": ask.status,
                    "gone": ask.gone,
                }
                for ask in self.asks
            ],
            "confirmed": self.confirmed,
        }


def load_checker() -> Any:
    """The pre-send checker, loaded from the tree it lives in.

    **Loaded, not copied.** The confirmation is the second half of one
    chain: the ids it asks the host about are the ones the checker vouches
    for, and a second copy of the parsing would be a second thing to keep
    in step -- the failure the corrected-request half of the chain exists
    to avoid.
    """
    spec = importlib.util.spec_from_file_location("labcairn_purge_check", CHECKER)
    if spec is None or spec.loader is None:
        raise RefusalError(f"cannot load the checker at {CHECKER}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["labcairn_purge_check"] = module
    spec.loader.exec_module(module)
    return module


def ask_host(origin: str, route: str) -> int:
    """Ask the host for one object, and return the status code alone.

    **The body is never read -- not one byte, not drained, not decoded.**
    The request is a GET because that is the interface the measurement
    used: a HEAD is not known to be answered the same way by every route,
    and a 405 would be indistinguishable from a refusal to serve. The
    bytes that come back are the material the whole exercise exists to
    keep out of this tree, so the stream is left where it is and the
    connection is closed with the status in hand. ``urllib`` does not read
    anything until asked; the context manager closes the response, and
    that is the only thing that happens to the body.

    **A failure to reach the host is not an answer about the object.** A
    refused connection, a timeout, a TLS error -- the host did not say
    anything, and the caller must not be told "gone".
    """
    url = origin.rstrip("/") + route
    request = urllib.request.Request(url, method="GET")
    try:
        with _OPENER.open(request, timeout=TIMEOUT_SECONDS) as response:
            return int(response.status)
    except urllib.error.HTTPError as error:
        # **An HTTP error *is* an answer.** A 404 is the answer the whole
        # tool exists to hear, and it arrives here rather than as a
        # success. ``error.read`` is deliberately never called.
        return error.code
    except urllib.error.URLError as error:
        # **A redirect is not an answer about the object.** The default
        # opener follows one, and a host that redirects a purged object to
        # a still-served copy would answer 200 through the redirect. The
        # opener does not follow, so the 3xx is the answer.
        reason: object = error.reason
        if isinstance(reason, int):
            raise RefusalError(
                f"the host at {origin} answered {reason} for {route}, which "
                "is neither gone nor served"
            ) from error
        raise RefusalError(
            f"the host at {origin} could not be asked for {route}: {reason}"
        ) from error
    except (OSError, TimeoutError) as error:
        raise RefusalError(
            f"the host at {origin} could not be asked for {route}: {type(error).__name__}"
        ) from error


def confirm_object(
    finding: dict[str, Any],
    origin: str,
    raw_origin: str,
) -> Confirmation:
    """Ask the host about every way one object is reached.

    **The asks are the three the measurement made.** The blob by its id
    (the object store), the commit by its id (the history that holds it),
    and the raw path at that commit (the content as a file). All three have
    to be gone: an object store that dropped the blob while the raw path
    still answers is a host that has not purged it, only hidden it.
    """
    # **The id the request will name is the replacement, where there is
    # one** -- the same reading the checker's own verification section
    # takes. A confirmation that asked about the old id would confirm an
    # object the request no longer mentions.
    commit = finding["replacement"] or finding["commit"]
    item = dict(finding)
    item["commit"] = commit
    confirmation = Confirmation(
        blob=finding["blob"],
        path=finding["path"],
        commit=commit,
    )
    raw_route = RAW_ROUTE.format(commit=commit, path=finding["path"])
    for route, what, host in (
        (BLOB_ROUTE.format(id=finding["blob"]), "the blob, by its id", origin),
        (COMMIT_ROUTE.format(id=commit), "the commit, by its id", origin),
        (raw_route, "the raw path, at that commit", raw_origin),
    ):
        status = ask_host(host, route)
        # **An answer that is neither gone nor served refuses the whole
        # confirmation.** A 500, a 403, a 429 -- the host said something,
        # but not the one thing this tool exists to hear, and a purge that
        # cannot be told from a host that is broken is not a purge anybody
        # can rely on. Refusing is what keeps the tool from reporting an
        # ambiguous object as one thing or the other.
        if status not in (GONE_STATUS, SERVED_STATUS):
            raise RefusalError(
                f"the host at {host} answered {status} for {route}, which "
                "is neither gone nor served"
            )
        confirmation.asks.append(Ask(item=item, route=route, what=what, origin=host, status=status))
    return confirmation


def confirm(
    findings: list[dict[str, Any]],
    origin: str,
    raw_origin: str,
) -> list[Confirmation]:
    """Confirm every object the request vouches for.

    **Only the sendable half is confirmed.** An object the pre-send check
    refuses is an object the request does not ask the host to remove --
    confirming it would be answering a question nobody asked, and an
    answer about an object the request does not name is noise in a report
    whose whole value is that it is about exactly the objects that went
    out.
    """
    out: list[Confirmation] = []
    for finding in findings:
        if finding["sendable"]:
            out.append(confirm_object(finding, origin, raw_origin))
    if not out:
        raise RefusalError(
            "the request vouches for no object at all; there is nothing "
            "the host was asked to remove"
        )
    return out


def report(
    confirmations: list[Confirmation],
    measured: str,
) -> str:
    """The confirmation's own report, for a person reading it."""
    lines: list[str] = []
    lines.append(f"measured against: {measured}")
    lines.append("")
    for confirmation in confirmations:
        lines.append(
            f"blob {confirmation.blob[:12]} at {confirmation.path}, "
            f"commit {confirmation.commit[:12]}"
        )
        for ask in confirmation.asks:
            status = getattr(ask, "status", None)
            if status is None:
                lines.append(f"  {ask.what}: not asked")
            elif ask.gone:
                lines.append(f"  {ask.what}: {status} -- gone")
            elif status == SERVED_STATUS:
                lines.append(f"  {ask.what}: {status} -- still served")
            else:
                lines.append(f"  {ask.what}: {status} -- neither gone nor served")
        lines.append(f"  confirmed: {'yes' if confirmation.confirmed else 'no'}")
        lines.append("")
    bad = [c for c in confirmations if not c.confirmed]
    if bad:
        lines.append(f"{len(bad)} of {len(confirmations)} objects are not confirmed gone")
    else:
        lines.append(f"all {len(confirmations)} objects are gone")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--origin",
        default="https://github.com",
        help=("the address the host answers on; a witness runs a local server and names it here"),
    )
    parser.add_argument(
        "--record",
        action="append",
        default=None,
        help="the record carrying the request; repeatable (default: the checker's)",
    )
    parser.add_argument(
        "--raw-origin",
        default="https://raw.githubusercontent.com",
        help=(
            "the host the raw path answers on; a different host from the "
            "object APIs, and the measurement asked them separately"
        ),
    )
    parser.add_argument("--repo", default=None, help="the checkout to measure (default: this repo)")
    parser.add_argument("--json", dest="json_out", default=None, help="write a JSON report here")
    args = parser.parse_args(argv)

    try:
        checker = load_checker()
        repo = Path(args.repo).resolve() if args.repo else TOOL_TREE
        if not (repo / ".git").exists() and not (repo / "HEAD").exists():
            print(f"not a git checkout: {repo}", file=sys.stderr)
            return 2
        records = args.record or [
            checker.DEFAULT_RECORD,
            *checker.SECONDARY_RECORDS,
        ]
        findings: list[dict[str, Any]] = []
        for record in records:
            found = checker.resolve_record(TOOL_TREE, (repo,), record)
            if found is None:
                print(f"no such record: {record}", file=sys.stderr)
                return 2
            record_path, id_repo = found
            blocks = checker.extract_request_blocks(record_path)
            parsed = checker.parse_record(record, blocks)
            refs = checker.existing_refs(id_repo, checker.DEFAULT_REFS)
            for request_block in parsed.blocks:
                for item in request_block.items:
                    finding = checker.check_item(
                        id_repo, repo, checker.load_name_rule(TOOL_TREE), item, refs, refs
                    )
                    findings.append(finding.as_dict())
        # **The pre-send gate runs first, and its verdict is the premise.**
        # An object the checker refuses is an object the corrected request
        # does not name -- it was taken out of the request, so it was never
        # sent, and there is nothing to confirm about it. The objects that
        # went out are the sendable ones.
        if not findings:
            print("the request names no object", file=sys.stderr)
            return 2
        refused = [f for f in findings if not f["sendable"]]
        sendable = [f for f in findings if f["sendable"]]
        if not sendable:
            print(
                "the request vouches for no object at all -- every object "
                "it names is refused by the pre-send check, so nothing was "
                "sent and there is nothing to confirm",
                file=sys.stderr,
            )
            for finding in refused:
                print(f"  {finding['commit'][:12]}: {finding['problem']}", file=sys.stderr)
            return 2
        if refused:
            print(
                f"{len(refused)} of {len(findings)} objects were refused by "
                "the pre-send check and were not sent; not confirmed:"
            )
            for finding in refused:
                print(f"  {finding['commit'][:12]}: {finding['problem']}")
            print()
        confirmations = confirm(sendable, args.origin, args.raw_origin)
        print(report(confirmations, str(repo)))
        if args.json_out:
            payload = {
                "host": args.origin,
                "raw_host": args.raw_origin,
                "measured_against": str(repo),
                "confirmed": all(c.confirmed for c in confirmations),
                "objects": [c.as_dict() for c in confirmations],
            }
            Path(args.json_out).write_text(
                json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
        return 0 if all(c.confirmed for c in confirmations) else 1
    except RefusalError as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
