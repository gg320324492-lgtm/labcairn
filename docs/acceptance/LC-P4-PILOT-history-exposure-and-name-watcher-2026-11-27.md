# LC-P4-PILOT — what the two name watchers actually catch, and what the published history already exposes

**Ticket:** LC-P4-PILOT (the name watchers, measured; the published-history
exposure, costed).
**Date:** 2026-11-27. **Re-measured on 2026-11-30** — the request to the
host was rewritten against a fresh measurement of the host's state, and two
numbers in this record were corrected; see
`docs/acceptance/LC-P4-PILOT-host-purge-request-after-the-rewrite-2026-11-30.md`.
**Tree:** `e6d6abafbc50d9bc93ab6fff0746733079b55ec4` (worktree `sad-proskuriakova-79abb4`), Windows 11 Pro
(10.0.26300 x64, AMD64), Python 3.12.13.
**Status:** local evidence only. No push, no pull request, no CI run, no
merge, and no history rewritten. This record measures and costs; it does
not act on the published history.
**Scope:** the exposure measurements are about the **remote** refs
(`origin/main`, `origin/claude/delivery-phase5`, the `refs/pull/*` set) and
are therefore independent of the local commits this window adds; the
tree-side measurements are about the tree at `e6d6abafbc50d9bc93ab6fff0746733079b55ec4`.

**What is claimed here.** Two things, and only those. First, the tree's two
name mechanisms, stated precisely: what each catches and what it lets past,
and the smallest gap that is closed inside the tree by a pin that fails for
that property. Second, what the published history already exposes, and the
cost of the only remedy that reaches it — handed to the owner as a choice
with measured costs, not performed.

## The two tree mechanisms, precisely

**Mechanism 1 — the longest-Han-run budget.**
`scripts/cjk_ceilings.py --json` measures, per tracked file, the **longest**
run of Han characters, and `tests/test_no_reference_leakage.py` pins those
numbers in `CJK_RUN_CEILINGS`, comparing the tree against the table in both
directions (`test_the_tree_carries_no_more_chinese_than_was_measured`). It
is a budget, not a ban: a new **long** Chinese run is an act someone
registers deliberately, in the commit that adds it.

**What it catches.** A new long Chinese run anywhere in the tree — the shape
of a quoted comment, a distilled rule statement or a manuscript paragraph.
It also catches a carried-forward number, because the pin is an equality,
not a `<=`.

**What it lets past.** A short addition that does not move the longest run.
A four-character name appended to a file whose longest run is seven leaves
`longest_run` at seven; the table is unchanged and the witness is green.
Measured against the current pin: **44** of the 56 pinned files carry a
longest run of four or more, and **49** carry one of three or more — so a
short name has a hiding place in the large majority of the files the budget
watches. This was confirmed by probe: a four-character name appended to a
file whose longest run was seven left the measurement at seven and the
witness green.

**Mechanism 2 — the zero-tolerance name watch.**
`tests/test_pilot_records_carry_no_names.py` holds the pilot's own records
to three checks: no Han character run, no fullwidth enumeration comma, and
no identifier shape a real name or affiliation leaves behind (email, phone,
grant or project number, ORCID). It is scoped to two globs —
`docs/acceptance/LC-P4-PILOT-*.md` and
`docs/acceptance/batch-*-review-*.md` — and its rule is a **ban** over that
scope: any Han character in one of those records is a failure.

**What it catches.** A name in any of the pilot's own records, of any
length, because that scope's rule is zero-tolerance rather than a budget.

**What it lets past.** A name anywhere **outside** the two globs — the
earlier acceptance records, the source files, the handoff — and, inside a
file that already carries a longer run, a name is caught only because the
rule is a ban, not because the budget sees it. The two mechanisms together
still leave the case unwatched: **a short name in a file outside the
pilot's globs, or inside a file that already carries a longer run.**

## The gap this window closes, and where the pin lives

The smallest closing is a companion pin: **the whole Han load of every
tracked file**, measured by a new `--totals` path in the same script and
pinned in a new file, `tests/test_chinese_totals_pin.py`. A name of any
length moves a file's total even when it does not move the file's longest
run, so the pin reddens in exactly the case Mechanism 1 is blind to, in a
file anywhere in the tree — not just the two globs.

The two rules are deliberately **not** merged into one place, and this is
the stated reason:

- The existing budget (`test_no_reference_leakage.py`, the longest-run
  table) keeps working as a budget: the new pin does not widen it or turn
  it into a ban. Adding a new long run still moves a longest-run value and
  still has to be registered; the two tables are independent.
- The new pin measures a **different property** (a file's whole Han load)
  over a **different scope** (every tracked file, not the two globs).
  Folding it into the longest-run file would conflate two properties and
  two scopes; folding it into the no-names file would make a global
  measurement answer to a two-glob rule. A third, single-property witness
  is the smallest honest shape, and its guard-of-a-guard demonstration
  (the mutation test that appends a shorter run to a longer one and asserts
  the longest run did **not** move while the total did) has nowhere to
  live but alongside it.

The mutation was checked to turn the new pin red: a four-character name
appended to a file that already carries a seven-character run left the
longest-run measurement unchanged and moved the total by the name's
length. A broken `--totals` that merely re-reported the longest run would
leave the total unchanged and redden instead of blessing the tree.

## What the published history carries

The repository is public; anything in its git history is anonymously
readable over plain HTTPS. Two commits hold a Chinese personal name in a
document, and both are reachable from a public ref:

| commit | date | the document | Han runs | characters | UTF-8 bytes | redacted at the tip by |
|---|---|---|---|---|---|---|
| `0160ed5` | 2026-11-01 | `docs/acceptance/second-corpus-absorption.md` | 3 | 20 | 60 | `4867b4d` |
| `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41` | 2026-11-27 | `docs/acceptance/LC-P4-PILOT-replay-2026-11-26.md` | 5 | 26 | 78 | `6635c274ab30e05cdd25aefa83c1214f1e3f6508` |

**A correction to this table, measured on 2026-11-30.** The second row's
figures are the figures of the blob the rewrite **replaced**, not of the
one the commit `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41` holds. That commit
was the id the 2026-11-28 rewrite **gave** the delivery line's commit, and it
holds the clean document: the blob it now holds is
`14e08b34c64764cfe0eb88a6a7fc1b4057d747b4`, with **0** Han runs. The
name-bearing blob is `ecdfb94ce018e5c1fa2c7fc9b4348bd188b25cad`, and the
commit that held it is `a399bfb1331786bba5db4ecb9f49f064ee4a0a8e` — the
**old** id of the same commit, the one the rewrite replaced. The table
therefore describes the exposure at `a399bfb1…` under the post-rewrite id,
and the two facts about one exposure are not separated by it.

**And the second row's last column names the wrong redaction.** The table
says the delivery line's document was "redacted at the tip by `80bc7e5…`".
Measured on 2026-11-30, **that commit did not touch that file**: it added
`tests/test_pilot_records_carry_no_names.py` and changed nothing else, and
the file carries the same blob `14e08b34…` on both sides of it. The clean
document was never a redaction of that file — **it is the file as it was
first written**, and the name-bearing blob reached `main` because the
delivery line was **rewritten** on 2026-11-28, not because a later commit
redacted it. The first row's column is right: `4867b4d` did redact the
document it names (the blob changes from `0de14566…` to `a77c2b07…` across
that commit).

The measurement is in
`docs/acceptance/LC-P4-PILOT-host-purge-request-after-the-rewrite-2026-11-30.md`
§3.

Fetching either file at its commit over
`https://raw.githubusercontent.com/gg320324492-lgtm/labcairn/<sha>/<path>`,
with no credential, answers **HTTP 200** with the runs in the body. The
counts and byte lengths above are what was measured; the characters
themselves are not printed here, in a commit, or in any other file.

The redactions (`4867b4d`, `6635c274ab30e05cdd25aefa83c1214f1e3f6508`) cleaned the **tree tips** only; the
blobs stayed in history, and history is what the remote serves. A name is
material, so this is a disclosure, not a stale tree.

**Which public refs carry the name.**

| ref | `0160ed5` | `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41` |
|---|---|---|
| `origin/main` | yes | no |
| `origin/claude/delivery-phase5` | yes | yes |
| `refs/pull/224/head` | yes | no |
| `refs/pull/225/head` | yes | yes |
| `refs/pull/225/merge` | yes | yes |

Of the **220** public `refs/pull/*/head` refs, two carry `0160ed5`
(`#224`, `#225`) and one carries `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41` (`#225`). The repository has
**0** forks today. `0160ed5` is in the default branch already; `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41`
is not — it reaches `main` only when pull request #225 merges.

**A correction to that count, measured on 2026-11-30.** The repository has
**221** `refs/pull/*/head` refs and **2** `refs/pull/*/merge` refs now, and
**89** of the pull refs carry `0160ed5` — every pull request merged since
2026-11-01, not two. The "two" above names the two pull requests this
record was reasoning about; it reads as a count of all the refs that carry
the commit, and it is not one. The rewrite's own measurement says the same
thing: the record's "17 blobs in 4 files" is 13 runs in 2 files strictly and
17 runs in 4 files widely, and the host's refs carry the same 17 wide runs in
the same 4 files. The measurement is in
`docs/acceptance/LC-P4-PILOT-host-purge-request-after-the-rewrite-2026-11-30.md`
§4.

## What a rewrite would and would not do on a public host

A rewrite makes the rewritten branch **tips** stop serving the old blobs
through refs. It does **not** erase the objects:

- Any other ref, fork, or already-cloned copy that holds the objects keeps
  them, and the remote continues to serve an object by sha while it is
  reachable from any ref.
- Cached views (the host's object cache and any CDN in front of it) persist
  past the rewrite; the host's support process for purging unreachable
  objects is the lever that reaches them, and it is the one step only the
  owner can start. It is best-effort, not guaranteed.

So a rewrite of `main` plus the delivery line removes the name from the
default branch's tips and from the delivery tip; it is the **host-side
purge** that removes the name from the internet's cached copies, and that
step is outside this window's authority.

## What a rewrite would break

A rewrite re-hashes every commit from the named commit forward, and every
tracked citation of a re-hashed commit dangles. Measured:

- **Rewriting `main` to drop `0160ed5`** re-hashes **1088** commits
  (the range from `0160ed5` to the `origin/main` tip), **252** of them
  merge commits. Tracked-document citations inside that range: **414**
  distinct commit ids across **126** files, the upper bound of what would
  dangle. The assertions that would redden are the **ancestor** checks —
  a "measured at" or "describes the tree at" anchor is legal only while
  the revision is an ancestor of `HEAD`, and every one of them
  (`test_status_consistency.py` holding the six "measured at" anchors
  `3eeede3`, `ee74bba`, `9309b1a`, `0b9a7dd`, `6d70361`, `8760ab6` and
  the board-cited merge commits; `test_ci_shard_coverage.py` holding the
  required-check reading revisions `1e183b1`, `ec3870e`, `f11fc33` and
  the shard cost anchor) stops being satisfied. The **existence**
  checks ("cites a commit that is in this checkout") would still be
  satisfied, because the old objects stay reachable through the other
  refs — which is precisely why the host-side purge is the step that
  matters. A force-push to the protected `main` also requires the owner
  to relax branch protection, and it invalidates the open pull request
  #225.
- **Rewriting the delivery line to drop `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41`** re-hashes **21**
  commits (from `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41` to the `delivery-phase5` tip). Tracked
  citations inside that range: **24** across **8** files, **17**
  distinct. It would also require closing and recreating pull request
  #225 and one new run. It does **not** reach `0160ed5`, which is already
  in `main`.

## A name, not a credential

What is exposed is a person's name tied to the owner's unpublished
corpus, not a key or a secret. There is nothing to rotate and no active
breach to contain. What follows:

- **Urgency is set by the disclosure's blast radius, not by a security
  incident.** The name identifies the people behind the material; the cost
  of a remedy is measured in disruption to 1088 commits, 252 merges, 126
  files and a host-side purge, not in an emergency.
- **The remedy is a deliberate choice, not an obligation.** A credential
  would be rotated the moment it leaked; a name cannot be, so the owner
  weighs whether the disclosure's impact justifies the cost of a
  history rewrite and a support request.

## Options, with the measured costs

| Option | What it does | Measured cost | What it does not do |
|---|---|---|---|
| **1. Do nothing.** | Both names stay anonymously fetchable; `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41` also enters `main` when #225 merges. The tree tips and the pilot's records stay clean, and the new total-Han pin watches the tree going forward. | 0 — no commits, no refs, no run. | Reach any copy of the name. |
| **2. Rewrite the delivery line only** (drop `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41` from `origin/claude/delivery-phase5`, recreate #225, request a host purge), **before** #225 merges. | The second leak stops reaching `main`; the delivery tip no longer serves the blob. | 21 commits re-hashed; 24 tracked citations in 8 files (17 distinct) re-measured; #225 closed and recreated; one new run; a host-side purge for the old objects. | `0160ed5`, already in `main`, is untouched. |
| **3. Rewrite both** (drop `0160ed5` from `main` and `6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41` from the delivery line, request a host purge). | The only option that removes **both** names from the default branch's tips. | 1088 commits re-hashed (252 merges); 414 tracked citations in 126 files re-measured (upper bound); the required-check revisions, the shard cost anchor and the six `test_status_consistency` "measured at" anchors all move; a force-push to protected `main` under relaxed branch protection; the open PR #225 closed and recreated; a host-side purge — the 220 `refs/pull/*/head` refs (nearly all merged PRs) keep the old objects reachable, so the purge is the only step that reaches them. | Erase cached or already-cloned copies outright; the purge is best-effort. |

None of these was performed when this record was written, and none was
recommended as the owner's: the record states the measured cost of each so
the owner can choose. **The owner chose option 2 on 2026-11-28, and it was
performed — the section below says what that cost and what it reached.**

## The remedy, carried out on 2026-11-28

**The owner chose option 2** — rewrite the delivery line only — and split the
rest out: `main`'s own history is a batch of its own, with its own run and
its own anchors to move. This section says what was done, what it cost, what
it reached and what it did not.

**What was done.** The delivery line was rebuilt with the leaked commit's
file replaced by the redacted version that already existed later in the
line, so the name never entered the history that becomes `main`. The rebase
kept the merges (`--rebase-merges`), and **two commit messages that cited a
hash the rewrite moves were corrected in the same pass**, so no message
names a commit that no longer exists. The old commit
`a399bfb1331786bba5db4ecb9f49f064ee4a0a8e` became
`6fa8d7f404ab195cc33c18af03de3d7ba8ad8e41`, and the delivery tip
`40609d659fc434556fbd8f88ddd8bc4c3e04f3d4` became
`fbffd9a16fad…`.

**What it cost.** **54 commits were re-hashed** and 6 were not (they are
older than the leak). **72 citations in 18 tracked files** were re-pointed at
the new hashes, each file's citations moved by one pass over the file, and
**0 stale citations remain** (measured).

**The table above says "21 commits" and "24 tracked citations in 8 files".
That was the reading when the table was written**, and the tree has grown
since — a value that can change is re-measured, not carried forward, and
the numbers above are the re-measured ones.

**What it reached.** The blob that carried the name —
`ecdfb94ce018e5c1fa2c7fc9b4348bd188b25cad` — **is no longer reachable from
the rewritten branch**: `git rev-list --objects` over the new head does not
name it (measured). The tree at the tip is **identical** to the tree before
the rewrite, apart from the citations that name the commits.

**And it is no longer reachable from any ref at all** (measured on
2026-11-28): the fetched pull-request refs — the pull request's pre-rewrite
head and its merge ref — still reached it locally, and the branch that
carried it went with the other window branches. The remote's refs have moved
the same way: the pull request's head is the rewritten line, its merge ref
is recomputed from it, and the only other ref that could have descended from
the leaked commit does not reach it (measured). **The object itself stays in
the local object store until a garbage collection, and the host still serves
it by its id** — `HTTP 200`, measured, and the body was not read.

**What it did not reach.**

- `0160ed5` is in `main` and was not touched, by this option's own terms.
- **The history `main` already holds.** Measured on 2026-11-28, with the
  tree's own definition of a name-shaped run (one surname and one title),
  over `origin/main` and the delivery head: **17 blobs in 4 files**
  (`docs/adr/ADR-0014-paper-revision-provenance.md` 5,
  `tests/docx_corpus.py` 8, `docs/plans/LC-P2-11-task-breakdown.md` 3,
  `docs/acceptance/second-corpus-absorption.md` 1), plus the corpus labels
  in three more files' histories. Every one of them is an **ancestor of
  `origin/main`**, and the earliest affected commit has **1,306 commits**
  after it in `main`. The tree's tip is clean; `main`'s history is not, and
  clearing it is the batch the owner split out.
- The old objects remain in the remote's object store until a host-side
  purge. The request text is below.

**The request to the host.**

**This text was rewritten on 2026-11-30 and re-measured on 2026-12-01,
against a measurement of the host as it stood that day.** The rewrite is in
`docs/acceptance/LC-P4-PILOT-host-purge-request-after-the-rewrite-2026-11-30.md`
§5, which says what was asked, of which host, and what the numbers were.
The version below it is the earlier one of 2026-11-28, kept so the change is
visible. **The current text names `main`'s leak as well, states what the
request cannot do, and asks for the pull-request refs that still reach that
leak** — because the rewrite landed on 2026-12-01 and the pull refs are now
the only thing reaching it.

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
> after the redaction point, so the two commits named above have new ids.
> The ids in this request are the **old** ones — the commits that hold the
> name-bearing blobs. The new ids name the rewritten commits, which hold
> clean versions of the same documents, and there is nothing to remove
> there.

**The request of 2026-11-28, superseded.** It named one blob and one
commit, and said the object "is no longer reachable from any ref" — measured
on 2026-11-28, and still true for that object on 2026-11-30. It did not
name `main`'s leak, and it did not say what a request can achieve:

> Repository: https://github.com/gg320324492-lgtm/labcairn
>
> The blob `ecdfb94ce018e5c1fa2c7fc9b4348bd188b25cad`, in commit
> `a399bfb1331786bba5db4ecb9f49f064ee4a0a8e`, at the path
> `docs/acceptance/LC-P4-PILOT-replay-2026-11-26.md`, carries a person's
> name. The commit has been rewritten out of the branch that will become
> `main`, and the tree at the tip of every branch is clean. **The object is
> no longer reachable from any ref** — measured on 2026-11-28 — but the
> repository still serves it by its id, so it is in the object store and in
> whatever the host caches in front of it. Please remove it from the
> repository's object store.

**What the request cannot do**, in the words of the 2026-11-30
measurement's §6: it does not remove cached copies — a CDN in front of the
host, a fork, and any copy already cloned hold their own, and this
repository has **0** forks today, which removes one of those and no other;
the host's purge is **best-effort**, and it is the host's step, not ours; it
does not remove `main`'s leak, because **89 pull refs reach it** and a
rewrite of `main` does not move them; and it does not survive the rewrite
unchanged, because the ids in it will need re-measuring once the push
happens.

**A limit worth naming — and the limit has a witness now.** The hashes the
records cite are checked by the tree's own witness only for the status
board's evidence cells; the citations in the acceptance records were
verified by the rewrite's own script, not by a test. **`tests/test_record_citations.py`
is that witness** (batch 21), and its own record is
`docs/acceptance/record-citations-witness-2026-11-28.md`. It reads the
records' citations, judges the ones that name this repository, and it
**found the one citation the rewrite missed** — the record the status-reach
batch wrote cited the commit that batch started from under the name the
rewrite gave it.

## What this record does not decide

It does not decide which option, if any, the owner takes — **that is
decided: option 2, and the section above says what was done.** It does not
rewrite `main`'s own history, which is the batch the owner split out; it does
not file the host purge request, which needs the owner's own account; and it
does not say the exposure that remains in `main`'s history is tolerable or
intolerable.
