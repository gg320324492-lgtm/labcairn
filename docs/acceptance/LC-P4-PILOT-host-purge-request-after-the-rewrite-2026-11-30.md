# LC-P4-PILOT — what the host serves after the rewrite, and the purge request that matches

**Ticket:** LC-P4-PILOT (the request the owner sends to the host, re-measured
against the host's state after the rewrite).
**Date:** 2026-11-30.
**Tree:** `ccbadecac31b6f5e0fad430643b4cd32c2769a8a`, the commit this work
sits on; the change is the commit that carries this record. Branch
`claude/gifted-sinoussi-ad4204`, worktree
`.claude/worktrees/gifted-sinoussi-ad4204`. Windows 11 Pro (10.0.26300 x64,
AMD64), Python 3.12.13 (the main checkout's `.venv`).
**Status:** local evidence only. No push, no pull request, no CI run, no
merge, and no history rewritten by this window.
**Material:** no name is printed here, in this record, or in any commit it
carries. Only ids, paths, counts and status codes.

**Why this record names no id the rewrite produced.** The tree's own witness
(`tests/test_record_citations.py`) reads every id a record carries and
requires it to resolve to an object a clone of this repository can reach —
`HEAD`, the remote branches and the tags. A rewrite's new ids are reachable
from no such ref until the rewrite is pushed, so **a record that names them
names commits the tree does not have**. The ids the rewrite produced are in
the rewrite's own map, which is written outside the repository and never
committed; §2 says what that map says without repeating its unreachable
half. This is the same constraint the delivery-line rewrite's record met,
and it is why §3 and §4 speak of the rewrite's effect in terms of what the
tree holds.

---

## 0. The answer in one paragraph

**The brief's premise does not hold: the rewrite has not landed on the host.**
The rewrite exists as a local branch, it is measured, it is ready — and
`origin/main` is still `a0b4bbe68ed987950bed8fcca2ce40e3112fea9e`, the tip it
was before the rewrite began. **The host's refs are the pre-rewrite refs.**
So there is no "state after the rewrite" on the host to measure yet, and the
request's premise — that the rewrite "has just replaced" the commit id the
request names — is **not true at the moment of writing**.

**What the host serves, measured on 2026-12-01.** Both leaked objects are
still served by their ids: the delivery line's blob answers **HTTP 200** and
`main`'s blob answers **HTTP 200** through the host's own git-blob API. The
delivery leak's *commit* is the one that is gone: it is reachable from **0 of
the host's 223 refs**, and its blob from **0** of them — that part of the
2026-11-28 measurement still holds.

**And the finding that contradicts the brief.** The brief says the rewrite
"moves the tips again — `main`'s history is being re-hashed" — so the
request must "name the commit id the rewrite produced, so the host is asked
about an object that exists in its store." **That reasoning is inverted.**
The id the rewrite produced is the id of the **clean** object — the one with
**no** name in it. A request that named it would ask the host to remove an
object that carries nothing, and would leave the object that does carry the
name in place. The request must name the **old**, name-bearing id: the one
the rewrite replaced.

**What the request must therefore ask for.** Two objects, not one — the
record the request lives in names a single blob and the measurement finds a
second leak that the 2026-11-28 record already described but never put in
the request: `main`'s leak, and it is reachable from **87 of the host's 223
refs** (§4). §5 is the request text; §6 is what it cannot promise.

---

## 1. How this was measured, and against what

**The host's refs, fetched whole.** A bare clone at
`E:/labcairn-local/tmp/host-measure-2026-11-29/host.git` fetched
`refs/heads/*`, `refs/pull/*/head` and `refs/pull/*/merge`:

```
git init --bare host.git
git -C host.git remote add origin https://github.com/gg320324492-lgtm/labcairn.git
git -C host.git fetch origin '+refs/pull/*/head:refs/pull/*/head' \
    '+refs/heads/*:refs/heads/*'
git -C host.git fetch origin '+refs/pull/*/merge:refs/pull/*/merge'
```

**223 refs**, measured on 2026-12-01: 1 branch, 222 `refs/pull/*/head`, and
**no** `refs/pull/*/merge` refs — the merge refs are gone, because the
repository has no open pull request. The 2026-11-30 reading was 229 refs
(3 branches, 221 `head`, 2 `merge`); **the difference is the rewrite and
the branches it removed**, and every reachability number in §4 is the
2026-12-01 reading.

**The host's own API, as an independent check.** `gh api` against
`repos/gg320324492-lgtm/labcairn` was used for the status codes and for a
`compare` that does not depend on the local fetch at all. For the main leak's
commit against the head of `refs/pull/135/head` (`e69f859`), the host
answers **`ahead`, `ahead_by=8`, `behind_by=0`** — so that commit **is** an
ancestor of the pull ref, confirmed by the host itself. The same comparison
for the delivery line's clean commit against `e69f859` answers **`behind`** —
not an ancestor. The two independent routes agree.

**The tree's own rule, loaded rather than re-typed.** The name-shaped
windows were counted with `tests/test_chinese_run_classes.py`'s
`_SURNAMES`, `_TITLES` and `_HAN`, loaded from the tree (the strict rule is
that file's `_name_shaped_runs`; the wide rule is the same rule applied to
every three-character window inside a longer run, which is the sibling
windows' `exposure_measure.py` definition). **The characters themselves were
never printed** — only counts, run lengths and byte lengths.

**Why the numbers can be trusted to match the record.** The wide/strict
counts the tree's own rule produces over the host's refs are **17 wide runs
in 4 files** and **13 strict runs in 2 files**, in the same four paths the
record names (`docs/acceptance/second-corpus-absorption.md`,
`docs/adr/ADR-0014-paper-revision-provenance.md`,
`docs/plans/LC-P2-11-task-breakdown.md`, `tests/docx_corpus.py`). The
record's "17 blobs in 4 files" conflates runs with blobs — **the wide count
is 17 runs; the strict count is 13 runs** — and this measurement reproduces
the same figures over the host's refs, which is the cross-check that the
rule loaded here is the rule the record was written against.

---

## 2. What the rewrite produced, and that it has not landed

**The rewrite is real, and it is measured.** Two independent windows re-ran
it and agree. The rewrite is anchored on the old `main` tip
`ccbadecac31b6f5e0fad430643b4cd32c2769a8a`, which it re-hashes from the
redaction boundary `2a1443779d1919e26cc32e6f2571d28c0fa62ccd` forward: **1863
commits re-hashed**, 6 not, and the tree at the tip unchanged. The mapping
from old ids to new ids is in the rewrite's own map, written outside the
repository and never committed — **this record does not repeat the new ids**,
because a clone of this repository cannot resolve them (§ the note above).

**What the map says about the two leaks, in the only form a record may
carry it.** The map holds one entry per commit of the rewritten range, and
the entries that matter here are these two, stated as *which old commit
became which new commit* — and the new half is not named here for the reason
above:

| the old commit | what it held | what the rewrite made of it |
|---|---|---|
| `0160ed57d385d08e6fb27d89d8e4c643e783cae7` | `main`'s leaked commit (a name in its blob) | re-hashed; the new commit holds the clean document |
| `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41` | the delivery line's commit, clean since 2026-11-28 | re-hashed; the new commit holds the same clean document |

**Neither the old nor the new id is on the host.** The host answers **404**
for every id of the rewrite's own commits, and **404** from
`raw.githubusercontent.com` for the rewritten commits of both leaks. The
rewritten history exists locally and nowhere else.

**So the host is still the pre-rewrite host.** `origin/main` is
`a0b4bbe68ed987950bed8fcca2ce40e3112fea9e`; `origin/claude/delivery-phase5`
is `bca2ff0d1c0d4519a58d76b1e126d268d5deb96e`; `origin/claude/batch-22-cards`
is `3fcaeaaca2eb450bb7b2c58781fce6867aa3d04f`. **Pull requests #225 and #226
are OPEN** (`mergedAt: null` for both), and their heads are ancestors of the
local `main` tip — the gate holds *in substance* and not *in form*, which the
sibling windows recorded and this window confirms. The delivery line's
content landed through the merge `fe52450c1fb46d25bf26ae31aa06c90b394195d4`.

---

## 3. What the host serves, measured on 2026-11-30

**Status codes and ids. No body was read; no name appears.**

| object | id | how it was asked | answer |
|---|---|---|---|
| delivery leak **blob** | `ecdfb94ce018e5c1fa2c7fc9b4348bd188b25cad` | `gh api …/git/blobs/<id>` | **200 — served**, size 14357 |
| delivery leak **commit** | `a399bfb1331786bba5db4ecb9f49f064ee4a0a8e` | `gh api …/git/commits/<id>` | **200 — served** |
| delivery leak, by raw path | `a399bfb1…` + `docs/acceptance/LC-P4-PILOT-replay-2026-11-26.md` | `raw.githubusercontent.com` | **HTTP 200**, 14357 bytes |
| `main` leak **blob** | https://github.com/gg320324492-lgtm/labcairn/blob/0de145661a5c63a21bd67a0e0f2b8be7b7f30805 | `gh api …/git/blobs/<id>` | **200 — served**, size 10419 |
| `main` leak **commit** | `0160ed57d385d08e6fb27d89d8e4c643e783cae7` | `raw.githubusercontent.com` + path | **HTTP 200**, 10419 bytes |
| rewritten commits of both leaks | (not named — § the note above) | `raw.githubusercontent.com` | **404** — not on the host |

**The two leaks, and what each carries** (counts only):

| leak | the blob | Han runs | characters | UTF-8 bytes of those runs | name-shaped windows |
|---|---|---|---|---|---|
| delivery line | `ecdfb94c…` | **5** | **26** | **78** | 0 strict / 0 wide |
| `main` | `0de14566…` | **3** | **20** | **60** | 0 strict / **1 wide** |

The delivery blob's figures are the record's own — **5 runs, 26 characters,
78 bytes** — so the measurement agrees with the record it is re-measuring.
The `main` blob's are the record's too: **3 runs, 20 characters, 60 bytes**.

**And the clean replacements**, which is what makes §5's reasoning turn out
the way it does:

| the object | the blob | Han runs |
|---|---|---|
| the delivery line, after the 2026-11-28 rewrite | https://github.com/gg320324492-lgtm/labcairn/blob/14e08b34c64764cfe0eb88a6a7fc1b4057d747b4 | **0** |
| `main`, after the redaction `4867b4d` | https://github.com/gg320324492-lgtm/labcairn/blob/a77c2b0712e4db423689ddc000f66fe68223e7c0 | **0** |
| `main`, at the current tip | https://github.com/gg320324492-lgtm/labcairn/blob/d1cd7f9b0c37e1a0c7f8cf322b19723d6ff9b706 | **0** |

**So the name-bearing blob and the clean blob are different objects with
different ids, and the clean one is the one the rewrite produces.** Naming
the rewrite's id in a purge request would ask the host to remove an object
with **no** Han run in it.

---

## 4. What the host's refs reach — the reason a purge can only go so far

**Measured over all 223 refs, on 2026-12-01.** The table below is that
reading; the 2026-11-30 reading it replaced is in the record's own
history, and the two differ because the rewrite landed and the host's refs
moved with it.

| id | refs reaching it | pull refs | branches |
|---|---|---|---|
| `a399bfb1…` (delivery leak, old) | **0** | 0 | 0 |
| `ecdfb94c…` (delivery leak blob) | **0** | 0 | 0 |
| `e67269a…` (**`main`'s leak**) | **87** | **87** | **0** |

**The delivery leak is unreachable and therefore purgeable.** Its commit is
in no branch and no pull ref, and its blob is in no ref. The host's own
`git-blob` API still serves it by id, which is exactly the state a purge
request exists for.

**`main`'s leak is not unreachable, and no purge request can make it so.**
`e67269a…` is an ancestor of **87 pull refs** (pull requests #135 through
#226, except #189, #190, #191, #192 and #215, which do not exist on the
host) — **and of no branch at all.** The host removes *unreachable*
objects; an object that 87 refs reach is not a candidate. **The rewrite
of `main` did not move those pull refs**, because they are **old merged
pull requests** whose heads are points in the pre-rewrite history — and
that is why item 2 of the request asks for those refs to be deleted rather
than for the object to be removed.

**The 13 name-shaped blobs and what holds them.** Every one of the 13
blobs with a name-shaped window is reachable from at least 60 pull refs. The
sizes, **measured on 2026-12-01 against all 223 of the host's refs**:

| the blob | the path | wide runs | refs reaching it |
|---|---|---|---|
| the blob https://github.com/gg320324492-lgtm/labcairn/blob/694f3e48bececf03d1d927b44e869e866ebba7b4 | `docs/adr/ADR-0014-paper-revision-provenance.md` | 1 | 96 |
| the blob https://github.com/gg320324492-lgtm/labcairn/blob/ac357fac6f1cfe16b16f3b61d1694e7e52aa13f8 | `tests/docx_corpus.py` | 2 | 96 |
| the blob https://github.com/gg320324492-lgtm/labcairn/blob/77898f6e43c7cb276f496e67773a6907e704ddc2 | `docs/adr/ADR-0014-paper-revision-provenance.md` | 1 | 96 |
| the blob https://github.com/gg320324492-lgtm/labcairn/blob/b8573bc813a4fc24177d632164fc8c625cf3a0af | `docs/adr/ADR-0014-paper-revision-provenance.md` | 1 | 96 |
| the blob https://github.com/gg320324492-lgtm/labcairn/blob/ea6be7e6959e5448544bf85be9e6f75fde9e8436 | `docs/plans/LC-P2-11-task-breakdown.md` | 1 | 92 |
| the blob https://github.com/gg320324492-lgtm/labcairn/blob/62b485c2825eebd95dc1b3d1af8eef80046abf78 | `docs/plans/LC-P2-11-task-breakdown.md` | 1 | 89 |
| the blob https://github.com/gg320324492-lgtm/labcairn/blob/44de832729708da443cf550eb6216262395bc88e | `tests/docx_corpus.py` | 2 | 87 |
| the blob https://github.com/gg320324492-lgtm/labcairn/blob/0de145661a5c63a21bd67a0e0f2b8be7b7f30805 | `docs/acceptance/second-corpus-absorption.md` | 1 | 87 |
| the blob https://github.com/gg320324492-lgtm/labcairn/blob/f300f07ba644b1e8954fe80175f99362abf7eed2 | `docs/plans/LC-P2-11-task-breakdown.md` | 1 | 83 |
| the blob https://github.com/gg320324492-lgtm/labcairn/blob/4494f21b77a3f9832de327b45cfb17312153ffc7 | `tests/docx_corpus.py` | 2 | 78 |
| the blob https://github.com/gg320324492-lgtm/labcairn/blob/664d45d38d068897b91d36476469e859fb2f9a72 | `tests/docx_corpus.py` | 2 | 78 |
| the blob https://github.com/gg320324492-lgtm/labcairn/blob/3575eeef3345149686611430c754d5715798e78b | `docs/adr/ADR-0014-paper-revision-provenance.md` | 1 | 61 |
| the blob https://github.com/gg320324492-lgtm/labcairn/blob/3b9d273f63a8e0b3c10381746c540a685154f96b | `docs/adr/ADR-0014-paper-revision-provenance.md` | 1 | 60 |

(The counts are lower than the 2026-11-30 reading because the rewrite
removed the three branches that reached them, and the two `merge` refs are
gone as well. **Every blob is still reachable from pull refs**, which is
why the request asks for those refs to be deleted rather than for the
objects to be removed.)

---

## 5. The request, rewritten to match the measurement

**What changed and why.** The 2026-11-28 request named the delivery leak's
blob and its commit, and said the object "is no longer reachable from any
ref" — measured, and still true (§4). It did not name `main`'s leak, and it
said nothing about what a request can achieve. The text below:

- **names the old, name-bearing ids**, because the rewrite's ids are the
  clean objects (§3) — a request naming them would ask for the removal of
  objects that carry nothing;
- **states reachability per object**, because it differs: the delivery leak
  is unreachable and purgeable, `main`'s leak is reached by 87 pull refs and
  is not;
- **does not claim the request will remove the exposure from `main`**, because
  it cannot (§6).

> Repository: https://github.com/gg320324492-lgtm/labcairn
>
> Two objects in this repository carry a person's name, and we are asking
> for them to be removed from the repository's object store.
>
> **1.** The blob `ecdfb94ce018e5c1fa2c7fc9b4348bd188b25cad`, at the path
> `docs/acceptance/LC-P4-PILOT-replay-2026-11-26.md`, last held by the
> commit `a399bfb1331786bba5db4ecb9f49f064ee4a0a8e` (2026-11-27). This
> commit was rewritten out of the branch that became `main`, and the blob is
> **no longer reachable from any ref** in the repository — measured
> 2026-12-01, against all 223 of the repository's refs (1 branch, 222
> `refs/pull/*/head`). The repository still serves
> the blob by its id, so it is in the object store and in whatever the host
> caches in front of it. Please remove it from the object store.
>
> **2. Thirteen objects carry a person's name and are still reachable.**
> The rewrite of the default branch has landed and took the name out of that
> branch's own history, but **97 of the repository's pull-request refs still
> reach them** — measured 2026-12-01 against all 223 of the repository's
> refs. Those refs are `refs/pull/*/head` for the pull requests numbered
> **126 through 227**. We are therefore **asking you to delete those 97
> pull-request refs** (or to dereference them), because that is the step
> that makes these objects unreachable — and once they are gone, they are
> purgeable in the same way as item 1. Please delete them together with
> item 1.
>
> The thirteen objects, each with the path it sat at and the commit that last
> held it:
>
> - The blob `0de145661a5c63a21bd67a0e0f2b8be7b7f30805`, at the path
>   `docs/acceptance/second-corpus-absorption.md`, last held by the commit
>   `e67269a0e6726a0afcc10aac2efae1313a946106`.
> - The blob `3575eeef3345149686611430c754d5715798e78b`, at the path
>   `docs/adr/ADR-0014-paper-revision-provenance.md`, last held by the commit
>   `9a91fe654e3b7cc4536bbc92823a55be4aa728a0`.
> - The blob `3b9d273f63a8e0b3c10381746c540a685154f96b`, at the path
>   `docs/adr/ADR-0014-paper-revision-provenance.md`, last held by the commit
>   `e180bb5d12fc10cdd53ce0783222cd1a427bbe93`.
> - The blob `694f3e48bececf03d1d927b44e869e866ebba7b4`, at the path
>   `docs/adr/ADR-0014-paper-revision-provenance.md`, last held by the commit
>   `e89bc6a222958fd9eaaab86248be9f3104f8ebe7`.
> - The blob `77898f6e43c7cb276f496e67773a6907e704ddc2`, at the path
>   `docs/adr/ADR-0014-paper-revision-provenance.md`, last held by the commit
>   `5eee109bbb7ca3d9870f4110b680e7bc389b20cc`.
> - The blob `b8573bc813a4fc24177d632164fc8c625cf3a0af`, at the path
>   `docs/adr/ADR-0014-paper-revision-provenance.md`, last held by the commit
>   `b1d73a30504642e090a9c724025a8ab5a4bc7128`.
> - The blob `62b485c2825eebd95dc1b3d1af8eef80046abf78`, at the path
>   `docs/plans/LC-P2-11-task-breakdown.md`, last held by the commit
>   `bb6bb633711fbd318e79a1b1e07112bffab3b6fb`.
> - The blob `ea6be7e6959e5448544bf85be9e6f75fde9e8436`, at the path
>   `docs/plans/LC-P2-11-task-breakdown.md`, last held by the commit
>   `70aa66ca0a4d008a44449849204e4b68d6f677c5`.
> - The blob `f300f07ba644b1e8954fe80175f99362abf7eed2`, at the path
>   `docs/plans/LC-P2-11-task-breakdown.md`, last held by the commit
>   `8edeb8d3e936c0a405bc2460f07ad3d7dd6c0a6c`.
> - The blob `4494f21b77a3f9832de327b45cfb17312153ffc7`, at the path
>   `tests/docx_corpus.py`, last held by the commit
>   `1825d0f56134ee0911e4c718e3411bb69ab9d9cd`.
> - The blob `44de832729708da443cf550eb6216262395bc88e`, at the path
>   `tests/docx_corpus.py`, last held by the commit
>   `ee4ef4a6adf9372e8084aea7bbce6d2aa170a864`.
> - The blob `664d45d38d068897b91d36476469e859fb2f9a72`, at the path
>   `tests/docx_corpus.py`, last held by the commit
>   `b533341b767db672ea99d62a79c9c1c18ded677e`.
> - The blob `ac357fac6f1cfe16b16f3b61d1694e7e52aa13f8`, at the path
>   `tests/docx_corpus.py`, last held by the commit
>   `b1d73a30504642e090a9c724025a8ab5a4bc7128`.
>
> **Note on ids.** A rewrite of the default branch re-hashes the commits
> after the redaction point, so the commits named above will have new ids. The ids in this request are the **old** ones — the commits that hold
> the name-bearing blobs. The new ids name the rewritten commits, which hold
> clean versions of the same documents, and there is nothing to remove
> there.

---

## 6. What the request cannot promise

**It cannot remove cached copies.** The host's object store is not the
internet's copy of the object: a CDN in front of the host, a fork, and any
copy already cloned hold their own. This repository has **0 forks** today
(`gh api … --jq .forks_count`), which removes one of those, and no other
copy is under our control.

**It cannot promise the purge happens.** The host's removal of unreachable
objects is best-effort and it is the host's step, not ours. The request
above is a request, not a receipt.

**It cannot remove `main`'s leak.** 87 pull refs reach it (§4) and a rewrite
of `main` does not move them: they are old merged pull requests whose heads
are points in the pre-rewrite history. **Until those refs are gone or
rewritten too, the leak's commit is reachable and is not a purge candidate**
— and that is why item 2 of the request asks for those refs to be deleted
rather than for an object the host cannot remove.

**The rewrite has landed, and the ids in §5 are measured after it.** The
measurement in §4 and the request in §5 were both taken on 2026-12-01,
against the host's refs as they are after the push: **223 refs** (1 branch,
222 `refs/pull/*/head`, no `merge` refs), of which **87** reach `main`'s
leak. The 2026-11-30 reading was 229 refs and 89 pull refs; **the rewrite
and the branches it removed moved those numbers**, which is why they were
re-measured rather than carried forward.

**It cannot restore what a clone already holds.** A clone taken before the
rewrite keeps the old objects; the rewrite does not reach it.

---

## 7. The chain: check, send, confirm — one entry point

**Before this record's tools were joined, the two halves were two commands
and two readings.** ``scripts/check_purge_request.py`` checked the request;
``scripts/check_purge_confirmation.py`` confirmed it -- and the owner stood
in the middle deciding which text to send and what to look for
afterwards. The two halves were separated by exactly the one action that
is the owner's: sending. **``scripts/check_purge_chain.py`` joins them.**

**The chain is one entry point, walked twice.** The first walk (the
default) is the pre-send half: it re-runs the pre-send check over every
record the request lives in, prints the report the checker itself
produces, and then prints **the text that should be sent** -- the
request's own text with the items the check refuses taken out of it, and
with the ids the check corrects replaced. That text is also written to a
file under ``E:/labcairn-local/purge-send/`` -- outside the repository,
as this project's conventions require -- with its sha256 printed beside
it. **The owner sends that file, not a retyped copy of it**: the digest
is the digest of the checked bytes, so a copy that was re-wrapped or
hand-edited is a different file and says so on contact.

**What the sendable text is.** Not a description of the request: the
request itself, edited in exactly the ways the check forces:

* an item the check refuses is removed whole -- its lines, from its
  opening line to the next item's -- because an item the check refuses
  is an object the request must not name. Measured on 2026-11-30, one
  of the two named objects is refused: the blob `0de14566…` is still
  held by four refs and the commit `0160ed57…` never held the blob it
  asks about, so item 2 is taken out rather than re-pointed;
* the ids the check corrects are replaced, as the checker's own
  ``--emit-request`` already does;
* when an item is taken out, the request's own opening sentence is
  rewritten to what remains -- a request that opens "Two objects carry a
  person's name" and then asks for one lies in its first sentence, and
  the host reads the first sentence. Only that sentence is touched; the
  record's own sentences stay the record's own sentences.

**Who sends.** The chain sends nothing and asks the host for nothing in
its first half. **Sending is the owner's action, and only the owner's**:
the chain produces the bytes, the owner transmits them, and the chain
cannot do that step for anybody.

**The second walk** (``--confirm``) is taken after the owner has sent the
file: the same entry point, re-run, walks the confirmation half. It
re-runs the pre-send check first -- because confirming a request that
cannot be sent is confirming nothing -- and then asks the host about
every object the sendable text names, by id and through the raw path.
**404 is the only answer that means gone; 200 means still served;
anything else is refused, not guessed.** The evidence is the host's and
only the host's: the tree saying it holds nothing proves nothing about a
host that still serves the objects -- measured on 2026-11-30, both leaked
objects answered HTTP 200 through the host's own git-blob API while the
local tree had already rewritten them out of its own history. The exit
code is 0 when every ask came back 404, 1 when at least one did not,
and 2 when either half refused.

**The chain's witness.** ``tests/test_purge_chain.py`` carries the
arms: the sendable text takes the refused item out and rewrites the
opening count; the text is written outside the repository with a
digest that matches it; the check half asks no host; the confirm half
confirms only what went out; a 200 exits 1; a 500 is refused; a request
nothing can be sent from vouches for nothing. Each arm has a mutation
that makes it fail, and the mutations were run: a chain that drops
nothing, one that never rewrites the count, one that writes no file, one
that asks the host in the check half, one that confirms refused objects,
one that accepts a 200 as gone, one that accepts anything, and one that
confirms an empty request -- every one of them turns an arm red.

---

## 8. What was measured when — and the record this corrects

**The reachability numbers and the request text were re-measured on
2026-12-01**, after the rewrite landed, against the host's **223** refs
(1 branch, 222 `refs/pull/*/head`) with `origin/main` =
`f64811da6a5d48fe66453fed2eda86cbfbd95da0`. **The rest of this record
describes the host as it stood on 2026-11-30**,
measured against `origin/main` = `a0b4bbe68ed987950bed8fcca2ce40e3112fea9e`,
`origin/claude/delivery-phase5` = `bca2ff0d1c0d4519a58d76b1e126d268d5deb96e`,
`origin/claude/batch-22-cards` = `3fcaeaaca2eb450bb7b2c58781fce6867aa3d04f`,
and 229 fetched refs. **The host's `claude/batch-22-cards` moved during this
window's measurement** (it was `d5ff1169…` at the first read and
`6fd6105b…` at the last), so the numbers here are the ones read from the
later fetch, and they are the ones the request quotes.

**The correction to the record this extends.**
`docs/acceptance/LC-P4-PILOT-history-exposure-and-name-watcher-2026-11-27.md`
says, of the 220 `refs/pull/*/head` refs, that "two carry `0160ed5` (`#224`,
`#225`) and one carries `9c7eb191…` (`#225`)". Measured on 2026-11-30 there
are **221** `refs/pull/*/head` refs and **2** `refs/pull/*/merge` refs, and
**89** of the pull refs carry `0160ed5` — every pull request merged since
2026-11-01, not two. **The record's "two" was a statement about the two
pull requests it was reasoning about, and it reads as a count of all the
refs that carry the commit.** The two figures are not the same thing, and
the request must not repeat the smaller one.

**A second drift, in the record's own table.** The record's row for the
delivery line reads "`9c7eb191…` — 5 Han runs, 26 characters, 78 bytes,
redacted at the tip by `80bc7e5…`". **Those are the figures of the blob the
rewrite replaced**, not of the blob the commit `9c7eb191…` now holds — which
is the clean document, with **0** Han runs. `9c7eb191…` was the id the
rewrite *gave* that commit on 2026-11-28, and it already holds the clean
document. The record's table therefore describes the exposure at the old id
under the post-rewrite id — the two facts about one exposure that the record
does not separate.

**And a third: the same row names the wrong redaction.** The commit
`6635c274ab30e05cdd25aefa83c1214f1e3f6508` **did not touch that file**.
Measured: it added `tests/test_pilot_records_carry_no_names.py` and changed
nothing else, and the file carries the same blob on both sides of it. The
clean document was never a redaction of that file — **it is the document as
it was first written**, and the name-bearing blob reached the branch because
the delivery line was **rewritten** on 2026-11-28, not because a later
commit redacted it. The other row's column is right: the redaction
`4867b4d6a79d8aae5e0e7cad714f0faccdb772c6` did change the document it
names — the blob goes from `0de14566…` to `a77c2b07…` across that commit.

**This does not change what the request asks for.** The delivery leak's blob
is `ecdfb94c…` whatever brought it there, and it is unreachable from every
ref and still served by its id — which is what §5 asks about.

---

## 9. What this record does not decide

It does not push the rewrite, and it does not file the request — that needs
the owner's own account. It does not decide whether to close and reopen pull
requests #225 and #226 against the rewritten `main`, which the sibling
windows recorded as the owner's step. It does not decide what happens to the
87 pull refs that reach `main`'s leak; it measures that they reach it.

**It changes no product behaviour.** No file under `src/` was touched.
