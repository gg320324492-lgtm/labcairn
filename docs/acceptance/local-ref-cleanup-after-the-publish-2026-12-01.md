# Local refs that still held name-shaped objects — measured, compared, cleaned

**Measured on 2026-12-01, after the publish.** `tests/test_history_exposure.py`
measures the **published** refs only (HEAD, `refs/remotes/*`, tags), and its
docstring says why: a local branch that is not published is a session's work,
not the published history. That line is deliberate and stays. But it leaves
the storage refs unmeasured, and on the day of the publish two of them still
held name-shaped objects that no check looked at.

## What was measured

With the tree's own rule (`scripts/rewrite_history.py`'s `load_rule`, the
same loader the published witness uses):

| ref | strict | wide | exposure blobs |
|---|---|---|---|
| `refs/backup/decl-fixes-before-trailer-rewrite` | 11 | 15 | 11 |
| `refs/stash` | 13 | 17 | 13 |

Both figures are blob-surface runs; commit messages, identities, trees and
paths read zero on both refs.

## What was compared, and what landed

Content comparison, not ancestry — these refs sit on the pre-rewrite
lineage, so "not an ancestor" says nothing about whether the content is
gone. A blob id **is** its content, so "is an identical blob present in the
published refs" is the question, asked per file.

**`refs/stash@{1}` (11 files) — landed.** Four files are byte-identical in
the published refs (`refusal.py`, `addressing.py`, `ingest.py`, `source.py`,
`test_store_migrations.py`). The six that differ are the tree's later growth:
`contracts.py` and `routes.py` carry `IssueRecordBody` and more at HEAD,
`db/models.py` counts forty-four tables where the stash counted forty,
`locators.py` and `material/__init__.py` moved with the modules around them.
No stash-only content was found.

**`refs/stash@{0}` (3 files) — landed.** `manifest.py`'s stash version
predates HEAD's (`refusal-wording` clause is HEAD's addition);
`ci-shards.json`'s stash version is an earlier measurement
(`f0187a5f…` against HEAD's `803825c8…`). The third file,
`tests/test_application_refusal_words.py`, is **untracked** at stash time
(third parent of the stash commit), and its stash draft is superseded: same
15 test functions, same 15 asserts, HEAD's version is the evolved one.

**`refs/backup/decl-fixes-before-trailer-rewrite` — landed.** Its tip's tree
differs from HEAD's by 690 files (the tree grew after the backup), and the
one file absent from HEAD's tree, `shell/scripts/require-web-dist.mjs`, is
present in the published refs' history under its own path — the guard was
renamed to `require-package-inputs.mjs` in the published tree, and the backup
blob is an ancestor of HEAD's history.

**Both refs were deleted** (`git update-ref -d`), after every file above was
content-compared. Deletion is irreversible; every item was verified landed
first.

## What was not deleted — handed to the owner

`refs/codex/turn-diffs/checkpoints/0ae0b4d0adf8627c8544a1b1a7f63b6a/34cb6eeb9a29effa3743784aa503f958/1795373800642/c4c3efb9-0c41-4834-879a-ad71dd7492ba`
— **3 strict, 4 wide, 3 exposure blobs**, none of them byte-identical in the
published refs. Its three blobs are the pre-redaction drafts of files HEAD
carries redacted: `docx_corpus.py`, `ADR-0014` and `LC-P2-11` each held a
person's name where HEAD carries a neutral designation. **The names are not
written here**, because a label carrying a person's name is material and the
material stays outside the tree; the ids above are the ones that carry them,
and the count is what the owner decides on. The substance is in the
published tree; the names are not.

It was **not** deleted. What it is: the ref name reads
`refs/codex/turn-diffs/checkpoints/<session>/<turn>/<diff>`, and its tip is
a **tree, not a commit** — no author, no date, no submission. It holds
**925 files**, and its file list is **identical to HEAD's**: it is a whole
snapshot of this repository as it stood before one turn of another tool's
work, kept so that tool can compute what it changed. The three blobs are
this project's own three files, at the revisions before their names were
replaced.

**The owner decided on 2026-12-02: keep it.** It is not a branch and has no
push target, so no clone can reach it and the host is unaffected; deleting a
tool's state is that tool's or the owner's call; and the tree's own witness
now watches this surface, so a ref that *grows* here is reported rather
than discovered later.

## What now watches this surface

`tests/test_local_ref_exposure.py` — the storage refs' exposure, measured
with the tree's own rule, pinned one-directionally (growth fails, shrinkage
passes and is re-pinned deliberately), census complete, empty set honest.
Its pin names the three blobs the `refs/codex` checkpoint carries, so a
reader is told *which* ref grew rather than handed a bare number. Mutation-
checked on 2026-12-01: a temporary storage ref carrying one name-shaped
blob turned both arms red, and was deleted.

## What is still red, and the one command that clears it

**Two witnesses are red on purpose**, and they are red because a cost was
not measured rather than because one was wrong:

- `test_the_recorded_costs_cover_every_test_file` — this witness and
  `tests/test_next_batch_wholesale_overwrite.py` are new test files, and a
  file that has never been measured has **no cost** in the shard file. The
  shard file's own rule is that a cost comes from a runner, and the script
  that writes it refuses to guess one, so the two files are in both
  platforms' partitions with **no cost beside them**.
- `test_the_floor_the_narration_names_is_the_floor_the_table_measures` —
  the workflow's narration prints a balance ratio of **1.000**, and the
  partition measures **1.001** while a file's cost is missing. The two
  agree again the moment the cost is there.

**The one command that clears both:**

```
python .github/remeasure_shards.py <run-id>
```

with the run id of a CI run whose head is the commit carrying the two new
witnesses. **Both witnesses are in the shards that run measures** —
`test_local_ref_exposure.py` in ubuntu shard 5 and windows shard 0,
`test_next_batch_wholesale_overwrite.py` in ubuntu shard 5 and windows
shard 2 — so the run's log carries their per-file seconds. The tool reads
those seconds out of the log's `--durations=0` section, writes the costs
and the commit they were measured at, and rebuilds the partition; the
narration's figures follow from the table it rebuilds.

**The anchor is the run's head commit**, and a pull request's run's head
is the pull request's head, so the anchor is an ancestor of `main` once
the pull request lands.
