# Tree-wide size and binary census — 2026-12-01

**What this record is.** A census of the tree's own files for the
size-and-binary half of the rule *material never enters the repository*,
the watcher that now holds that half, and what the watcher cannot see.
The identity half of the rule was watched from 2026-12-01
(`docs/acceptance/LC-P4-PILOT-tree-wide-identity-shapes-2026-12-01.md`);
this is the other half, measured the same day.

**What was measured, and how.** Every file Git's index holds — 1173
files, 26,700,647 bytes — read through `git ls-files` (the index, not a
glob over the working tree, because the working tree holds the editor's
scratch and the build products the tree is careful not to commit). A
file counts as **binary** when its extension is one of the shapes
`.gitattributes` declares binary, when its first bytes carry one of the
scanner's magic numbers (PNG, JPEG, GIF, PDF, ZIP-family, gzip, 7z, xz,
RAR, SQLite, TTF, WOFF, ICO, BMP, WASM, ELF, PE, MP3), or when it
carries a text-looking extension and does not decode as UTF-8 — the last
because a screenshot named `notes.txt` is still a screenshot. A file
counts as **oversized** when it is above the ceiling the registry states
and is not itself declared there.

**What was excluded, and why.** Nothing was excluded from the measurement
itself: the census read every tracked file. What the *watcher* excludes
is declared in `tests/size_binary_registry.json`, and the exclusions are
kinds of value, not today's file list:

* `.venv/`, `node_modules/`, `dist/`, `build/`, `shell/build/`,
  `web/dist/`, `.claude/`, `*.db`, `*.sqlite`, `__pycache__/` and the
  rest of `.gitignore` are not in the census at all — they are not
  tracked, and the index is what the repository *is*. `.claude/` is
  excluded for the same reason build products are: it holds full
  worktree clones of this repository, and `git add -A` must never be
  able to stage one.
* Build products are reproducible from source at any time, and shipping
  them would defeat the clean-venv install check — that is the reasoning
  `.gitignore` already carries, and the census adds nothing to it.

## The three piles

**Take out.** Nothing in the tree tip. The census found no oversized
undeclared file and no undeclared binary: the only binaries the tree
carries are the three declared fixtures, and the largest undeclared
file is `docs/handoff/CURRENT.md` at 313,825 bytes — text, and below the
ceiling.

One thing is in the tree's **history** and not in its tip: `ctl.pdf`,
1,269 bytes, swept in by `git add -A` four separate times (commits
`d1a37929`, `d1a37929`, `ab20f1b7` and their merge twins on other
branches) and removed in `cd39da93`, *"Remove a stray PDF I committed, and
guard against the next one"*. The removal commit is in `main`, so the
blob is still reachable from `main` today. **Finding:** a sweep-in did
happen, four times, before any guard existed. **Recommendation:** purge
the blob from the history, on the owner's decision, the way the
name-watcher's exposure was purged — this record does not do it, and the
history-exposure record from 2026-11-27 (`LC-P4-PILOT-history-exposure-and-name-watcher-2026-11-27.md`)
is the precedent for what such a purge costs.

**Stay, with the reason.** The three real-paper fixtures
(`tests/fixtures/papers/arx-2610.{09396,10596,12393}.pdf`, 267,479 /
720,429 / 1,685,086 bytes) are CC BY 4.0, verified per paper from the
arXiv abstract page on 2026-10-17, and that licence requires the file
itself to be carried: the attribution is the file's presence, its
manifest (`tests/fixtures/papers/MANIFEST.md`) and its hash, and the
segmenter's negative fixtures cannot be built from a description of a
column. They are declared in the registry with that reason, each with
the size it was measured at. `uv.lock` (305,436 bytes) is declared as a
machine-generated lockfile: its bytes are a function of the manifests
it locks, and its size is bounded by the dependency graph it records.
The remaining large files are text — `docs/handoff/CURRENT.md`,
`tests/test_ci_shard_coverage.py`, `src/labcairn/db/models.py` and the
rest of the 24 files at or above 100,000 bytes — and text is the
identity watcher's business, not this one's.

**For a human to judge.** The ceiling itself: 1,048,576 bytes (1 MiB),
chosen because it sits above every file the tree carries today
(the largest undeclared file is 313,825) while still being a size a
reviewer would notice. It is a policy number, not a measurement, and it
is the one number in this record that a different owner could reasonably
set differently.

## What was added

* `scripts/size_binary_scan.py` — the scanner. Reads the index, reports
  oversized and undeclared-binary files as JSON, exits non-zero on a
  finding, `--explain` prints the exclusion list and the ceiling.
* `tests/size_binary_registry.json` — the exclusion list: the ceiling,
  the categories that allow a binary, and each declared file with its
  category, its measured size and its reason.
* `tests/test_tree_carries_no_oversized_or_undeclared_binaries.py` —
  nine tests: the property itself; the registry's entries carry a
  category, a reason and a size; the declarations match the tree; the
  ceiling sits above every undeclared file; the scan covers every
  tracked file; the scanner finds the shapes it claims to find (in a
  scratch tree, so the premise is built here and the answer is the
  product's); a binary wearing a text extension is still binary; the
  scanner reads the index rather than the working tree; the registry
  and the scanner agree on the schema.
* Registered: `tests/evaluation/manifest.py` (repository class,
  repository-gate clause) and `.github/ci-shards.json` (the lightest
  shard of each platform — ubuntu shard 1, windows shard 0 — with the
  cost recorded at 0.0 until a runner measures it; the integration
  window rebuilds the partition).

**The mutation checks.** Five, each verified to turn the watcher red
*for the property*: a staged 1,100,000-byte binary file (red on
`oversized_bytes` and `binary_shape`); the ceiling lowered to 100,000
(red on both the property and the ceiling's own witness); a declared
PDF's declaration removed (red, naming the file and its shape); the
scanner's magic-number route disabled (both self-checks red, naming the
PNG shape); and the scanner pointed at the working tree rather than the
index (the index witness red, naming the untracked file). A scanner that
cannot find the shape it exists to catch makes every other test pass for
the wrong reason, so the self-checks are part of the file, not an extra.

## What this watcher cannot see

* **The history.** `ctl.pdf` is reachable from `main` and this watcher
  reads the tip. The same gap the identity watcher states about names.
* **The working tree.** An untracked scratch file is not in the
  repository, and a file that is on the disk and not in the index is a
  file the repository does not hold.
* **Material that is text and below the ceiling.** A CSV of real
  measurements, a sample's metadata in prose, a description of a
  participant — this watcher's rule is size and shape, and text is the
  identity watcher's rule, which holds identity *shapes* and not the
  question of whether a text file is material at all.
* **Inside an archive.** A ZIP under the ceiling can hold a large
  sample; the watcher measures the file it is named, not the files a
  file contains.
* **Licence compliance.** It watches that a binary is declared and why;
  it does not check that the attribution a licence requires is actually
  present. The fixtures' attribution rests on the manifest, and the
  manifest rests on the reader.
