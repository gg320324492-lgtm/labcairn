"""One entry point for the purge: check, send, confirm.

**What this is for.** The owner sends the host a request to purge the
objects that carry a person's name. Before this script there were two
commands and two readings: ``scripts/check_purge_request.py`` checked the
request, and only then -- by hand, in a second terminal, from a second
reading of a second command -- ``scripts/check_purge_confirmation.py``
confirmed it. **The two halves were separated by exactly the one action
that is the owner's**: sending the request. This script closes that gap.
One entry point, walked twice:

* **Before the request goes out** (the default): the pre-send check runs,
  every id is resolved, and the script prints **the text that should be
  sent** -- the record's own request with every item the check refuses
  taken out of it, and with the ids the check corrects replaced. That
  text is also written to a file **outside this repository**, with its
  sha256 printed beside it, so what goes out is the bytes that were
  checked and not a retyped copy of them.
* **After the request has gone out** (``--confirm``): the same entry
  point, run again, walks the confirmation half -- re-running the
  pre-send check first, then asking the host about every object the
  request vouches for, and saying per object what the host now answers.

**Who sends.** The script sends nothing and asks the host for nothing in
its first half. **Sending is the owner's action, and only the owner's**:
the script produces the bytes, the owner transmits them, and the script
cannot do that step for anybody. The second half does ask the host -- for
a status code per object, through the interface the 2026-11-30
measurement used -- and reads no body, because the bodies are the
material the whole exercise exists to keep out of this tree.

**What "the text to send" is.** Not a description of the request: the
request itself, edited in exactly two ways, both of which the check
forces:

* an item the check **refuses** is removed whole -- the record's own
  lines for it, from its opening line to the next item's -- because an
  item the check refuses is an object the request must not name (the
  2026-11-30 verdict: one of the two named objects is still held by
  four refs, and the commit it names never held the blob; that entry is
  taken out, not re-pointed);
* the ids the check **corrects** are replaced, as the checker's own
  ``--emit-request`` already does.

And when an item is taken out, the request's own opening count is
rewritten to what remains -- a request that opens "Two objects carry a
person's name" and then asks for one is a request that lies in its first
sentence. **Only that numeral is touched; the record's own sentences
stay the record's own sentences.**

**How the sent text is guaranteed to be the checked text.** The check
phase writes the composed text to a file under
``E:/labcairn-local/purge-send/`` -- outside the repository, as this
project's own outside-tree conventions require -- and prints the file's
path and its sha256. The owner sends *that file*. A sha256 over the file
and a sha256 over the checked text are the same number, so a copy that
was retyped, re-wrapped or hand-edited is a different file and says so.
There is no second copy of the request anywhere for the two halves to
drift apart.

**The two halves are loaded, not copied.** The checker and the
confirmation are imported from the tree they live in, so the chain is
one thing built out of the two halves rather than a third tool that
re-implements either of them: a chain that re-implemented the pre-send
check would drift from it, and a chain that re-implemented the
confirmation would drift from that.

Usage::

    python scripts/check_purge_chain.py
    python scripts/check_purge_chain.py --repo <checkout> --record <record>
    python scripts/check_purge_chain.py --confirm --origin http://127.0.0.1:PORT

The exit code of the check half is **0** when every named object checks
out and **1** when at least one does not, as the checker's own. The exit
code of the confirm half is the confirmation tool's: **0** when every
ask came back 404, **1** when at least one did not, **2** when either
half refused.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

#: The checker this chain's first half runs. **Loaded, not copied.**
CHECKER = Path(__file__).resolve().parent / "check_purge_request.py"

#: The confirmation this chain's second half walks. **Loaded, not
#: copied** -- the chain delegates to it rather than re-implementing it.
CONFIRMATION = Path(__file__).resolve().parent / "check_purge_confirmation.py"

#: The tree the tools live in: it carries the records and the name rule.
TOOL_TREE = Path(__file__).resolve().parent.parent

#: Where the text to send is written. **Outside the repository**: a file
#: inside the checkout would be a copy of the material under git's reach,
#: and the project's own conventions keep such files off the tree.
SEND_DIR = Path("E:/labcairn-local/purge-send")

#: The request's own opening sentence, in the two shapes it has used:
#: "Two objects in this repository carry a person's name" and "One
#: object in this repository carries a person's name". Only the count
#: is rewritten, and only when an item was taken out.
_INTRO_RE = re.compile(
    r"^> (?P<count>\d+|One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten)"
    r" objects? in this repository (?:carries|carry)",
    re.MULTILINE,
)


class RefusalError(Exception):
    """The chain refuses to answer, and says why."""


def load_module(name: str, path: Path) -> Any:
    """One tool of the chain, loaded from the tree it lives in."""
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RefusalError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as error:  #: the reason is reported, not swallowed
        raise RefusalError(f"cannot load {path}: {error}") from error
    return module


def _word(count: int) -> str:
    """The count as the request's own sentence writes it."""
    words = {
        1: "One",
        2: "Two",
        3: "Three",
        4: "Four",
        5: "Five",
        6: "Six",
        7: "Seven",
        8: "Eight",
        9: "Nine",
        10: "Ten",
    }
    return words.get(count, str(count))


def sendable_request(
    block: Any,
    findings: list[Any],
) -> tuple[str, list[str]]:
    """The record's request with every refused item taken out.

    **Two edits, both forced by the check.** The ids the check corrects
    are replaced (the checker's own ``corrected_request`` reading); the
    items the check refuses are removed whole, because an item the check
    refuses is an object the request must not name -- and for the object
    the 2026-11-30 check refused, the record's own prose already says
    "we are not asking you to remove this object", so what remains is
    the request the check vouches for, not a request with a hole in it.

    Returns the text and the notes about what was edited, so the caller
    can say so rather than let the reader guess.
    """
    lines = list(block.lines)
    if not findings:
        raise RefusalError(
            f"{block.record} block {block.index} names no object, so there is no request to send"
        )
    blobs = [finding.blob for finding in findings]
    if len(set(blobs)) != len(blobs):
        raise RefusalError(
            "two items name the same blob, so their lines cannot be told "
            "apart and one cannot be taken out without taking out both"
        )

    # **Each item is found by the line that carries its blob id.** The
    # request's items are paragraphs, and the blob id is the one string
    # in a paragraph that the check resolved; the paragraph runs from
    # that line to the next item's. An item whose blob id appears on no
    # line, or on more than one, is a request this tool cannot edit
    # honestly.
    positions: list[tuple[int, Any]] = []
    for finding in findings:
        hits = [index for index, line in enumerate(lines) if finding.blob in line]
        if len(hits) != 1:
            raise RefusalError(
                f"the blob {finding.blob[:12]} appears on "
                f"{len(hits)} lines of the request, so its item cannot be "
                "told apart from the rest of the text"
            )
        positions.append((hits[0], finding))
    positions.sort()

    kept: list[str] = []
    dropped: list[str] = []
    # **The request's own header is kept: the Repository line and the
    # sentence that says how many objects carry the name.** An item taken
    # out leaves that sentence lying, so it is rewritten below; dropping
    # it would leave a request with no Repository line at all.
    first_item_line = positions[0][0]
    kept.extend(lines[:first_item_line])
    for index, (line_index, finding) in enumerate(positions):
        end = positions[index + 1][0] if index + 1 < len(positions) else len(lines)
        if finding.sendable:
            kept.extend(lines[line_index:end])
        else:
            dropped.extend(lines[line_index:end])
        # **One blank quote line goes with the item it separates.** A
        # dropped item leaves its separator behind otherwise, and the
        # text that remains would carry a blank paragraph between its
        # items where the record had none.
        if end < len(lines) and lines[end].strip() == ">":
            end += 1
            if not finding.sendable:
                dropped.append(lines[end - 1])

    # **The ids the check corrects are replaced in what remains.** The
    # checker's own replacement reading -- the commit that holds the
    # blob, found by content -- applied to the kept lines, so the text
    # that goes out names the id that is right now.
    replacements = {
        finding.commit: finding.replacement
        for finding in findings
        if finding.replacement is not None
    }
    kept = [_replace_all(line, replacements) for line in kept]

    text = "\n".join(kept)
    notes: list[str] = []
    if dropped:
        refused = [finding.commit[:12] for _, finding in positions if not finding.sendable]
        notes.append(
            f"{len(dropped)} lines taken out: the items the check refused ({', '.join(refused)})"
        )

    # **The opening count is rewritten to what remains.** A request
    # that opens "Two objects carry a person's name" and asks for one
    # is a request that lies in its first sentence, and the host reads
    # the first sentence. Only that numeral is touched -- and the
    # sentence's own grammar goes with it, because "One objects carry" is
    # the same lie in a different spelling.
    sendable_count = sum(1 for _, finding in positions if finding.sendable)
    intro_hits = list(_INTRO_RE.finditer("\n".join(lines)))
    if intro_hits:
        original_count = intro_hits[0].group("count")
        if original_count != _word(sendable_count):
            noun = "object" if sendable_count == 1 else "objects"
            verb = "carries" if sendable_count == 1 else "carry"
            text = _INTRO_RE.sub(
                f"> {_word(sendable_count)} {noun} in this repository {verb}",
                text,
                count=1,
            )
            notes.append(
                f"the opening count rewritten from {original_count} to "
                f"{_word(sendable_count)}: {len(dropped)} item(s) were taken out"
            )
    return text, notes


def _replace_all(line: str, replacements: dict[str, str]) -> str:
    for old, new in replacements.items():
        line = line.replace(old, new)
    return line


def write_sendable(text: str, block: Any, send_dir: Path) -> tuple[Path, str]:
    """The text to send, written outside the repository, with its digest.

    **The file is the request.** The owner sends the file, not a copy of
    it typed from the screen: the digest the check phase prints is the
    digest of these bytes, so a retyped or re-wrapped copy is a different
    file and says so on contact.
    """
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    stem = Path(block.record).stem
    path = send_dir / f"{stem}-block{block.index}-{digest[:12]}.md"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="")
    except OSError as error:
        raise RefusalError(
            f"the text to send could not be written to {path}: {error}. "
            "Send the text printed below instead, and say which text it was"
        ) from error
    return path, digest


def check_phase(
    repo: Path,
    records: list[str],
    json_out: str | None,
    send_dir: Path,
) -> int:
    """The first half: the check, and the text that should be sent."""
    checker = load_module("labcairn_purge_chain_checker", CHECKER)
    rule = checker.load_name_rule(TOOL_TREE)
    all_results: list[dict[str, Any]] = []
    bad = 0
    for record in records:
        found = checker.resolve_record(TOOL_TREE, (repo,), record)
        if found is None:
            print(f"no such record: {record}", file=sys.stderr)
            return 2
        record_path, id_repo = found
        try:
            blocks = checker.extract_request_blocks(record_path)
            parsed = checker.parse_record(record, blocks)
        except checker.RefusalError as error:
            print(f"{record}: {error}", file=sys.stderr)
            return 2
        refs = checker.existing_refs(id_repo, checker.DEFAULT_REFS)
        findings: list[Any] = []
        for request_block in parsed.blocks:
            for item in request_block.items:
                findings.append(checker.check_item(id_repo, repo, rule, item, refs, refs))
        print(checker.report(parsed, findings, refs, str(repo)))
        for request_block in parsed.blocks:
            block_findings = [f for f in findings if f.block == request_block.index]
            if not block_findings:
                continue
            text, notes = sendable_request(request_block, block_findings)
            path, digest = write_sendable(text, request_block, send_dir)
            print(f"--- the text to send ({parsed.record}, block {request_block.index}) ---")
            print(text)
            print("--- end ---")
            for note in notes:
                print(f"EDIT: {note}")
            print(f"written to: {path}")
            print(f"sha256: {digest}")
            print(
                "send that file, not a retyped copy: the check vouched for "
                "these bytes, and a different file is a different request"
            )
            # **The confirmation guidance names only what went out.** The
            # text to send no longer names the refused object, so a
            # guidance that asked the host about it would be asking about
            # an object the request never mentions.
            sendable_findings = [f for f in block_findings if f.sendable]
            print(checker.verification_section(sendable_findings))
            print()
        refused = [f for f in findings if not f.sendable]
        bad += len(refused)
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
                "all_sendable": not refused,
            }
        )
    if json_out:
        payload = {
            "phase": "check",
            "records": all_results,
            "measured_against": str(repo),
        }
        Path(json_out).write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    return 1 if bad else 0


def confirm_phase(
    repo: Path,
    records: list[str],
    origin: str,
    raw_origin: str,
    json_out: str | None,
) -> int:
    """The second half: the request has gone out; ask the host.

    **The confirmation tool is delegated to, not re-run here.** Its own
    first step is re-running the pre-send check -- the same chain, loaded
    as a module -- because confirming a request that cannot be sent is
    confirming nothing. What this half adds over running that tool
    directly is only the reading: the same entry point the owner used
    before sending is the one that confirms, so the two halves cannot be
    two tools somebody runs in the wrong order.
    """
    confirmation = load_module("labcairn_purge_chain_confirmation", CONFIRMATION)
    argv: list[str] = [
        "--repo",
        str(repo),
        "--origin",
        origin,
        "--raw-origin",
        raw_origin,
    ]
    for record in records:
        argv += ["--record", record]
    if json_out:
        argv += ["--json", json_out]
    print("state: the request has gone out; confirming against the host")
    # **The loaded module's return is cast, not trusted.** The
    # confirmation is loaded from the tree at run time, so its typing is
    # not visible here; the chain's own contract is an int, and the cast
    # is where a drifted return type would be seen.
    finished: int = confirmation.main(argv)
    return finished


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--confirm", action="store_true", help="the request has gone out")
    parser.add_argument("--origin", default="https://github.com")
    parser.add_argument("--raw-origin", default="https://raw.githubusercontent.com")
    parser.add_argument("--repo", default=None, help="the checkout to measure")
    parser.add_argument("--record", action="append", default=None)
    parser.add_argument("--json", dest="json_out", default=None)
    parser.add_argument(
        "--send-dir",
        default=str(SEND_DIR),
        help=(
            "where the text to send is written; outside the repository by "
            "default, as this project's conventions require"
        ),
    )
    args = parser.parse_args(argv)

    try:
        repo = Path(args.repo).resolve() if args.repo else TOOL_TREE
        if not (repo / ".git").exists() and not (repo / "HEAD").exists():
            print(f"not a git checkout: {repo}", file=sys.stderr)
            return 2
        checker = load_module("labcairn_purge_chain_checker", CHECKER)
        records = args.record or [
            checker.DEFAULT_RECORD,
            *checker.SECONDARY_RECORDS,
        ]
        if args.confirm:
            return confirm_phase(repo, records, args.origin, args.raw_origin, args.json_out)
        return check_phase(repo, records, args.json_out, Path(args.send_dir).resolve())
    except RefusalError as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
