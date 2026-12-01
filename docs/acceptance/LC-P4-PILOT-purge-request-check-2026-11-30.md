# The host purge request, checked against the tree before it is sent

**Ticket:** the card of 2026-11-30 — turn the purge request into something
that can be checked.
**Date:** 2026-11-30.
**Tree:** `dc68749f` on `claude/batch-22-cards`.
**Status:** local evidence. **The request is not ready to send as it stands** —
see the verdict below.

## What the checker is

`scripts/check_purge_request.py` reads the pending host purge request out of
the records that carry it, and for every object it names, says:

- **what that object is** — a blob or a commit, and which one;
- **which refs reach it**, measured against a set of refs the caller names;
- **whether the commit it names actually holds the blob it asks about**;
- **how many name-shaped windows the blob holds**, by the tree's own rule
  (`tests/test_chinese_run_classes.py`, loaded rather than re-typed);
- **and whether the request can be sent as it stands** — or what to send
  instead, and why not.

`--emit-request` prints the corrected request text; `--host-mirror` says
where the reachability is measured against.

## The verdict on the request as it stands

**Two objects are named. One can be sent; one cannot.**

| object | blob reaches | commit reaches | the commit holds the blob | sendable |
| --- | --- | --- | --- | --- |
| `ecdfb94c…` / `a399bfb1…` | 0 refs | 0 refs | **yes** | **yes** |
| `0de14566…` / `0160ed57…` | **4 refs** | **6 refs** | **no** | **no** |

The first is a genuine purge candidate: no ref reaches it, and the commit
the request names does hold the blob it asks about. The second is not a
candidate at all — **the blob is still held by four refs** — and the commit
the request names **never held the blob it asks about**; it holds a
different blob at that path. So that entry does not need a different id
sent in its place: **it needs to be taken out of the request**, because the
object it points at is one the tree still uses.

**This is what checking the request before sending it is for.** The request
was written against the history as it stood before the rewrite moved it,
and a request that names an object the tree still holds would have the host
remove something that is in use.

## The witness, and what its mutations showed

`tests/test_purge_request_check.py` holds seven arms, and each was broken
on purpose and seen to go red: a tree entry's mode read as an id; "no ref
reaches it" treated as a fault; a commit id reported in a blob id's place;
the request's own id returned as the replacement; the request printed
unchanged; a replacement guessed for an id that will not parse; and the
checker always exiting zero.

**Two of the seven were green on the first attempt, and that is worth
recording.** "Says what each id is now" asserted only the *kind* — blob or
commit — so a check with the two columns swapped passed; it now binds each
id to its own kind. And "the corrected request carries the replacement"
took the **last** corrected block out of the output, which is the block of
the alternative record and holds only the correct item — so the arm stayed
green even when no replacement had been made at all; it now finds its own
block by the record name in the header.

## After the owner sends it: how the purge is confirmed

**Sending is the owner's action, and confirming is the tool's.** Once the
request has gone out, the question is whether the host really removed the
objects -- and the evidence is the host's and only the host's. The tree
saying it holds nothing proves nothing about a host that still serves the
objects by their ids: measured on 2026-11-30, both leaked objects answered
HTTP 200 through the host's own git-blob API while the local tree had
already rewritten them out of its own history.

`scripts/check_purge_confirmation.py` is that half. It **re-runs this
checker** (loaded as a module, not a second copy of it) to establish which
objects the request vouches for, then **asks the host for each of them** --
the blob by its id, the commit by its id, and the raw path at that commit,
the three ways the 2026-11-30 measurement asked. **404 is the only answer
that means gone.** A 200 says still served; anything else -- a 500, a 302,
a refused connection -- is *not evidence of either*, and the tool refuses
rather than guessing. The exit code is 0 when every ask came back 404, 1
when at least one came back 200, and 2 when the tool refused.

**The body is never read.** The bytes that come back are the material the
rewrite exists to keep out of this tree, so the connection is closed with
the status in hand and nothing is decoded or written. A witness
(`tests/test_purge_confirmation.py`) runs the tool against a service on
localhost whose answers the witness writes down, and records whether the
service's 4 MiB body could be written at all -- a client that read the
body lets every write through.

**The one command after the send**, with the corrected request's ids:

```
python scripts/check_purge_confirmation.py
```

It reads the same records this check reads, so there is no second request
text to keep in step with the first. A local run against the real host
measures the host; a run against a local service measures the tool.

**The chain, end to end.** Check the request (`check_purge_request.py`,
exit 0) -> the owner sends it -> confirm (`check_purge_confirmation.py`,
exit 0). A confirmation of a request the checker refuses is a confirmation
of nothing, so the confirmation runs the check first and refuses before it
asks the host about anything.

## The environment, and what it is not

Two failures were the machine, not the tree, and both are recorded rather
than fixed: the shared virtualenv's editable install points at
`E:\LabCairn\src` and not the worktree's, so
`test_application_layer.py::test_every_first_party_module_can_be_imported_first`
and `test_evaluation_harness.py::test_a_real_pytest_run_is_read_as_outcomes`
are red in any worktree that does not put its own `src` first on
`PYTHONPATH`. And the checkout this verdict was measured against is the
local one — **the request is about the host, so the host's own refs are
what it has to be measured against**, with `--host-mirror`.

## What is still the owner's

**Sending the request** — and the corrected text, from `--emit-request`,
after it has been measured against the host's refs rather than this
checkout's.

## Where each finding went

| Finding | Where it went |
| --- | --- |
| The request named an object the tree still holds, at a commit that never held it | closed — the checker says it cannot be sent as it stands, and says why |
| The request had never been checked against the tree | closed — `scripts/check_purge_request.py`, with seven mutation-checked arms |
| Two of the seven arms were green without their defect | closed — each binds its own ids, and each was seen red |
| The verdict was measured against the local checkout | named — the request is about the host, and `--host-mirror` is how it is measured there |
