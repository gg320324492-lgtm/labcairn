# LC-P4-PILOT — the tree-wide identity-shape watch, and what the tree was carrying

**Ticket:** LC-P4-PILOT (the whole-tree watch for identifying shapes).
**Date:** 2026-12-01.
**Tree:** `1f7d8930ce8bcc4bdd484938c0ad647d454ece22` (the commit this work
sits on), worktree `.claude/worktrees/sweet-bhaskara-24a782`. Windows 11 Pro
(10.0.26300 x64, AMD64), Python 3.12.10 (this worktree's own
`uv sync --all-extras --group dev` environment).
**Status:** local evidence only. No push, no pull request, no CI run, no
merge. The material under `E:/trial-material/` was not read and the pilot's
workspace was not touched; this card is about **the tree**.

**What is claimed here.** Three things, and only these. First, **the
measurement**: what was scanned, what shapes were looked for, and — the
part that makes the measurement stand up — **what was excluded and why**.
Second, **the three piles** the findings fell into, each with its evidence.
Third, **the watch** that now holds the property, what it was checked
against, and **what it cannot see**.

---

## 1. What the tree already watched, and the gap that was left

The tree carries three watches on Chinese, and they are good:

| Watch | What it holds |
|---|---|
| `tests/test_no_reference_leakage.py` | the **longest** Han run per tracked file, pinned both ways |
| `tests/test_chinese_totals_pin.py` | the **whole** Han load per tracked file, pinned |
| `tests/test_chinese_run_classes.py` | every Han run's **class**, in a registry with a reason per file |

Two more watches sat next to them, and each holds a different thing:
`tests/test_pilot_records_carry_no_names.py` holds the pilot's own records
to no Han run, no fullwidth comma and no identifier shape — but **its
scope is two globs under `docs/acceptance/` (59 files)**.
`tests/test_no_reference_leakage.py` also holds the **external-reference**
exclusion, which is about *referring to* other projects, not about content.
`docs/ci/external-paths.json` holds the **named paths** on disk.

**The gap.** The desensitisation checklist
(`docs/plans/LC-P4-PILOT-desensitisation-checklist.md`, A-1 to A-6) states
the rule in prose: *remove names, affiliations, addresses, contact details
and other identifying details*. The three Chinese watches hold the rule for
**Han** runs. **Nothing held it for a Latin-script name, an email address, a
phone number, a national id number, a Windows account name in a path, or
any of the rest** — and **that is where a name in this corpus would be
written**, because the corpus is Chinese but the records are English.

The tree's way of working is what makes the gap a real one: it **copies
material into records, into code comments and into commit messages**, and
every one of those copies can carry a name in any script. The pilot's own
watch caught a real thing once — a commit id whose tail was eleven
consecutive digits, the shape of a phone number — but it caught it inside
the scope it already covered, and it does not cover a name in Latin script
at all.

## 2. What was scanned, and what was not

### The scope

**Every tracked, text-decodable file** — **1,133 of the repository's 1,136
tracked files**. The file set is read from `git ls-files`, **Git's own
index**, not from a glob over the working tree: a glob would read the
editor's scratch files and the build products the tree is careful not to
commit, and the index is what the repository *is*.

**The three files not read are the three real-paper PDFs**
(`tests/fixtures/papers/*.pdf`), which are binary. Every other tracked
file — including `uv.lock`, `shell/pnpm-lock.yaml` and the three PDFs'
own manifest — is read. The suffix list is in the scanner
(`TEXT_SUFFIXES`) and the test reads it from there rather than restating
it, so a suffix added to one and not the other fails rather than silently
narrowing.

### The shapes

| Shape | What it is | The pattern |
|---|---|---|
| `email` | an address a person can be reached at | `[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}` |
| `cn-mobile` | a mainland-China mobile number | `(?:\+?86[- ]?)?1[3-9]\d{9}` |
| `cn-id` | an 18- or 15-digit national id number | `\d{17}[\dXx]`, `\d{15}` |
| `orcid` | an ORCID — the researcher's own id | `\d{4}-\d{4}-\d{4}-\d{3}[\dX]` |
| `grant-no` | a project / grant / contract number | `(?:Project\|Grant\|Contract)\s*(?:No\.?\|Number\|#)…` |
| `long-no` | a long number after `No.` | `\bNo\.?\s*[:.]?\s*\d{6,}` |
| `windows-account` | a Windows user-account name in a path | `[A-Za-z]:\\Users\\([^\\…]+)` |
| `latin-name` | a Latin-script personal-name shape | two capitalised words side by side |

### The exclusions — and why they matter as much as the shapes

**The tree's own warning, taken seriously:** a scan that catches too wide
reports a SHA-256 digest as a phone number. **That is not hypothetical
here**: the tree already lost a measurement to it, and the pilot's own
watcher had to be narrowed afterwards. Every exclusion below is therefore
a **decision about a class of value**, never about a particular person,
and each carries its reason in the scanner's `EXCLUSIONS` and in
`tests/identity_shape_registry.json`.

**Excluded by shape:**

- **A digest's interior.** A SHA-256 is 64 hexadecimal characters and
  routinely holds eleven consecutive digits (the shape of a mobile number)
  or fifteen (the shape of a national id number). The interior is masked
  before the number shapes are read, with the **offsets preserved**, so a
  finding's position still refers to the original text.
- **A floating-point literal.** The tree's own analysis fixtures carry
  standard deviations like `4.6097722286464435` — fifteen digits, exactly
  a national id number's length. A computed quantity is not an identifier,
  and the mask covers the whole literal, digits and point together.
- **A code span, in Markdown.** A backquoted string in a record is quoted
  material rather than the record's own assertion — the discipline
  `tests/test_record_citations.py` holds a citation to, and the rule
  `tests/test_pilot_records_carry_no_names.py` already follows. **The prose
  around the span is still searched**, so a number a record states in its
  own words is still a finding. The rule is scoped to `.md`: **in a source
  file a backquote is a string literal, which is code the tree runs**, and
  a name in it is a name the tree carries.

**Excluded by kind of value:**

- **The watch's own apparatus** — the scanner, the registry it reads, the
  witness that holds the tree to it, and this record. **These files are
  the list, not a claim.** The registry names every name the tree is
  allowed to carry; the witness builds the shapes it looks for, so it has
  to hold one; the record discusses the names the scan found, because a
  record that does not say what it found says nothing. **The exclusion is
  by path, not by name** — the names stay in the registry, and the
  registry stays scoped, so an allowed name is still a finding everywhere
  except the files that are *about* it.
- **Third-party attribution** — the upstream author in `NOTICE`, in a
  bundled licence file, in an upstream project's own terms, and in an
  ADR's dependency table. Removing it breaks the licence the grant depends
  on, and the name is public in the upstream repository. It identifies the
  author of a dependency, **not a participant in this project**.
- **Published-paper attribution** — the three real-paper fixtures are CC
  BY 4.0, and that licence requires the title, the authors and the source
  to be named.
- **A synthetic address** — the RFC 2606 reserved domains
  (`example.invalid`, `example.com`), the `.internal` and `.example`
  suffixes, and the one documentation-domain address.
- **A robot address** — the no-reply address the tooling writes into a
  commit trailer. It reaches nobody.
- **A machine account name** — the public GitHub Actions runner accounts
  (`runneradmin`, `RUNNER~1`), the placeholder this tree writes itself, and
  the one-letter and one-word stand-ins a test uses for the shape.
- **A font, package or organisation name** — "Bitstream Vera", "Cascadia
  Mono", "Creative Commons", "American Mathematical": two capitalised words
  that name a thing, not a person.

**The Latin-name shape is the widest one, and its narrowing is the part
that had to be right.** The raw shape — two capitalised words side by
side — matches **365 distinct pairs** in this tree, and the overwhelming
majority are ordinary words ("The Phase", "Program Files", "Public
License"). The narrowing is:

> **a word that is written in lower case *anywhere* in the tree is an
> ordinary word, and a pair of ordinary words is not a name.**

That reduces 365 raw pairs to **30 candidates**, and every one of the 30
is classified in the registry with its reason. **The narrowing is a
property of the tree's own vocabulary, not a stop-word list** — it was
measured, not written down.
**What the narrowing costs — stated plainly.** It is not free, and the
record says so: **"Du" appears in lower case in four places in this tree
— as the Unix `du` command — so the pair "Tonghe Du" is not among the 30
candidates, and the copyright holder's name is not something the watch
sees.** The name is still named in the registry's categories, but the
watch would not report it if it moved. **A narrowing that hides a real
name is a narrowing that has to be re-measured**, and this one was.

**A second cost, and it is the same trade the tree already made.** A
name inside a Markdown code span is not searched (§2), so a name that
reached the tree inside a quoted string would pass. That is the tree's
own rule — the pilot's witness already works this way — and it is named
here rather than left to be discovered.

## 3. The three piles

### Pile 1 — should be removed, and was

**The developer machine's Windows account name, `pc`, in 25 path
occurrences across 9 files.**

| File | Sites |
|---|---|
| `docs/acceptance/G4-acceptance.md` | 2 |
| `docs/acceptance/LC-P1-14-outsider-path.md` | 5 |
| `docs/acceptance/LC-P3-05-clean-windows-drill-2026-11-20.md` | 1 |
| `docs/acceptance/LC-P3-05-install-drill-2026-11-14.md` | 6 |
| `docs/acceptance/LC-P3-08-review-2026-11-22-1.md` | 2 |
| `docs/acceptance/LC-P3-08-trial-record-2026-11-22.md` | 1 |
| `docs/acceptance/g5-review-product.md` | 6 |
| `docs/acceptance/g5-review-records.md` | 1 |
| `docs/changelog/phase-3.md` | 1 |

**Why it should not be there.** The repository is public. A Windows
account name in a path is the account of the person who ran the
measurement, and the tree has already ruled that **a label carrying a
person's name is material** — the rule that put three Chinese names out
of the pilot's records in November. The account name identifies the
author's work machine as surely as a name identifies a person.

**Why it is not a behaviour change.** Every one of the 25 sites is a
**quoted path in a record of what a measurement produced**, and the
evidence does not depend on the account name: the paths are quoted for
their *shape* (the long spelling against the 8.3 short spelling, the
install directory, the location of a reviewer's probes **outside** the
repository). `C:\Users\<account>\…` says the same thing and identifies
nobody. **No code, no test and no assertion mentions any of the 25
sites** — verified by search, not assumed — so the change moves prose
only. The diff is 25 lines, one line each, and every line is a
substitution of the account segment.

### Pile 2 — the shape is there, and it is not an identity

| Finding | What it really is | Why it stays |
|---|---|---|
| 12 Latin names in `NOTICE` | upstream package authors | the bundled node_modules terms require the attribution |
| 6 Latin names in `docs/acceptance/LC-P1-14-release-contents.md` | the same, quoted byte-for-byte | the release record quotes the bundled font licences |
| 4 upstream authors in `shell/licenses/` | 7-Zip, NSIS, LGPL, STDOUTILS | the licence files the tree bundles |
| 4 upstream authors in `docs/adr/` | python-docx, mistune, mdformat, pdfminer.six | the ADRs quote each dependency's own LICENSE |
| `Ada Lovelace` in `tests/test_pilot_desensitisation_check.py` | a **fixture person's name** | the desensitisation watcher needs a name in the copy it builds; the marker proves the check would catch a real one |
| `Liangjian Duan`, `Yanlin Otani` in `tests/fixtures/papers/MANIFEST.md` | the authors of a published CC BY paper | the licence requires the attribution |
| `Cascadia Mono`, `Bitstream Vera`, `Nimbus Roman`, `Mersenne Twister`, `Kolmogorov Complexity`, `Creative Commons` | a font, a family, a concept, an organisation | they name a thing, not a person |
| `noreply@anthropic.com` in `docs/changelog/phase-3.md` | the harness's own commit trailer | it reaches nobody |
| `vvv@vsu.ru`, `MuldeR2@GMX.de`, `mkosmul@users.sourceforge.net`, `sindresorhus@gmail.com`, `tj@vision-media.ca`, `i@izs.me` | upstream and third-party authors | the licences and the lock file require them |
| `C:\Users\x\…`, `C:\Users\someone\…` | a test's own stand-in | the tests need the shape, not the name |
| `15746056629` inside a commit id | a **digest's interior** | see §2 |
| `292390254607652`, `475747973915871` inside sha256s | a **digest's interior** | see §2 |
| `4.6097722286464435` and its siblings | a **standard deviation** | a computed quantity |
| `13686237863` inside a PyPI URL | a **package hash** | see §2 |

**Every one of these is in the registry with a reason, and the registry is
scoped: a name allowed in the files a licence requires it in is a finding
everywhere else.**

### Pile 3 — needs a person, and this card does not decide it

**One name, in 11 occurrences across 6 files** — it was there when this
record was written, and the owner's ruling of **2026-12-01** removed it in
favour of a neutral designation, so it is **not in the tree now** —
`docs/README.md` (3), `docs/acceptance/LC-P3-08-review-2026-11-22-1.md`
(1), `docs/acceptance/LC-P3-08-reviewer-form-2026-11-14.md` (1),
`docs/acceptance/LC-P3-08-trial-protocol-2026-11-14.md` (1),
`docs/changelog/phase-3.md` (2), `docs/handoff/CURRENT.md` (3).

**Why this is not pile 1.** Every occurrence is the same sentence: the
reviewer designation, as it was *before* the owner's ruling of
**2026-11-21**:

> the owner designated `LabCairn` (originally designated by name;
> superseded **Read 2026-11-21 (owner's ruling): the reviewer designation
> is now `LabCairn`** …)

**The owner's ruling says the personal name is kept as the historical
record of what it replaced.** Removing it would falsify the history those
records exist to preserve — and **this is not a card's call to make.**

**Why it is nevertheless an exposure, and why the record says so.** Two
things pull against each other, and both are real:

1. **The tree's own rule**: *a label that carries a person's name is
   material.* The tree put three Chinese names out of the pilot's records
   in November on exactly this rule, and it rewrote published history to
   reach them — a rewrite the tree says was still owed a host-side purge.
2. **The repository is public.** A name in the tip is served over plain
   HTTPS without a credential. The tree's own batch-17 review says so of
   a Chinese name in a commit: *"the leak never left this machine"* was
   false, because the remote serves the history.

**The name was outside every watch in the tree.** It is not in the pilot
watcher's scope (those 59 files do not contain it), and the Chinese
watches do not see Latin script. **So it sat in the open**, and the new
watch finds it and reports it — and the registry lists it as allowed,
**with the contention written into the entry** so that a reader sees the
watch is honest about what it lets through.

**What this card asks of the owner.** One ruling:

- **Keep it** as the historical record — the ruling of 2026-11-21 stands,
  the registry entry stays, and the exposure is accepted and recorded.
- **Or replace the personal name** with a neutral descriptor (the
  records' own phrase "the reviewer's original designation" says what it
  was), in all 11 places, which preserves the history's *shape* — that
  there was a personal designation and that it was superseded — without
  carrying the name.

**Until that ruling, this card changes nothing about the name.**

## 4. The watch that was added

**`scripts/identity_scan.py`** — the measurement, as a tool. It reads
Git's index, masks digests, floats and Markdown code spans, applies the
eight shapes, and prints its findings as JSON. It exits non-zero when it
finds one.

**`tests/test_tree_carries_no_identity_shapes.py`** — the witness. Seventeen
tests:

| Test | What it holds |
|---|---|
| `test_the_tree_carries_no_identity_shape` | **the property** — no tracked file carries any of the eight shapes |
| `test_every_allowed_name_is_allowed_where_it_is_allowed` | an allowed name is allowed **only** in the files the registry names |
| `test_the_registry_says_why_every_allowed_name_is_allowed` | every entry carries a reason and a category |
| `test_the_registry_names_no_file_that_does_not_exist` | the registry's scope names files the repository has |
| `test_the_registry_and_the_scanner_agree_on_the_shape_names` | the two agree on the shape set — a shape the witness does not know is a shape it does not report |
| `test_the_scan_covers_every_tracked_text_file` | the scan reads what the repository holds |
| `test_the_scanner_reports_a_shape_it_was_asked_to_find` | **the guard of a guard** — a scanner that stopped matching would report an empty tree |
| `test_the_scanner_does_not_call_a_digest_a_phone_number` | the false positive the tree warned about |
| `test_the_latin_name_shape_needs_both_words_to_be_rarely_capitalised` | the narrowing |
| `test_the_exclusions_are_kinds_of_value_and_not_a_denylist_of_names` | the exclusions are categories, not names |
| `test_a_windows_account_name_is_found_where_it_is_a_name` | the account pattern matches the path shape |
| `test_the_scanner_reads_git_s_index_rather_than_the_working_tree` | the scan reads the repository, not the desk |
| `test_a_code_span_is_quoted_material_and_the_prose_around_it_is_not` | a quoted span is not searched; the prose around it is |
| `test_a_code_span_is_not_a_code_span_in_a_source_file` | the quoting rule is scoped to Markdown |
| `test_the_scan_does_not_see_a_file_the_repository_does_not_hold` | an untracked file is not in the tree |
| `test_every_allowed_shape_is_allowed_where_it_is_allowed` | an allowed value of another shape names the file it is allowed in |
| `test_an_allowed_shape_outside_its_scope_is_a_finding` | the scope is a scope: the same value in another file is a finding |

**`tests/identity_shape_registry.json`** — two tables. `allowed` holds the
30 Latin-name pairs the scan reports, each with a category, a reason, and
the exact files it is allowed in — **and two more that the scan no longer
reports** (`Liangjian Duan`, `Yanlin Otani`, the published paper's
authors, whose names appear only inside a quoted author string). The
registry is also the tree's list of what it is allowed to carry, so a name
allowed only because of *where* it is written is still a name, and it
stays on the list.

**`allowed_shapes` holds a value of another shape** — a number a test
builds on purpose, say — with the same reason, the same category, and the
same **file-scoped** exclusion. One entry today: the code-span witness's
own premise (§4b).

### The mutation check

**The rule the tree works by: the witness must fail for the property.**
Seven mutations were applied to a file the scan reads — one per shape — and
the witness was run against each:

| Mutation | Caught |
|---|---|
| a personal name in an ordinary file | ✔ |
| an email address | ✔ |
| a mobile number | ✔ |
| a national id number | ✔ |
| an ORCID | ✔ |
| a grant number | ✔ |
| a Windows account name | ✔ |

**Each failed for the shape, not for a reason of the machine's.** The
scanner's own false-positive case is checked from the other side: the
digest test asserts that the pattern *does* match the raw digest (so the
check cannot pass vacuously) and that the masking stops it.

**A note on where the mutations were applied.** The scan reads Git's
index, so a mutation in an **untracked** file is invisible to it — and the
first attempt at this check put the shapes in this record, which was
untracked at the time, and every mutation came back green. **The check is
only meaningful against a tracked file**, and the seven mutations were
re-run against `docs/acceptance/LC-P1-01-evidence.md`, which Git tracks.

## 4b. The watch could not see its own list — and it took a merge to find out

**This is the sharpest thing in this card, and it was found by someone
else.** The commit went into the tree, and on the branch that merged it
**two of the watch's own tests went red** — the watch reporting its own
apparatus as a leak.

**Why it happened.** The scan reads **Git's index**. Before this card's
files were committed, they were not in the index, so **the scan never read
them** — and every check run before the commit was measuring a tree that
did not yet contain the watch. The registry lists every name the tree is
allowed to carry; the witness builds the shapes it looks for; the record
discusses the names the scan found. **The moment those three files became
tracked, the watch saw them and called them leaks.**

**This is a hole in how the work was checked, and the fix was in the
check.** The mutation check had the same shape of blind spot: it applied
its mutations to a file the scan reads, and it was right to — but the
whole pre-commit verification was measuring a tree without the watch in
it. **A witness that has not yet been committed has not yet been tested
against the tree it will live in.**

**The fix is an exclusion by path**, and the reason it is stated in the
scanner rather than in the registry: **these files are the list, not a
claim.** The exclusion is by path, so the names stay in the registry and
the registry stays scoped — an allowed name is still a finding everywhere
except the files that are *about* it. Listing the thirty names as
"allowed in the registry file" would have said the opposite: that each of
them may appear anywhere in the tree.

**Two mechanisms, and both are watched.** A mutation that empties the
apparatus exclusion turns the witness red on
`test_the_tree_carries_no_identity_shape`; a mutation that makes the
registry's scope apply everywhere turns it red on
`test_an_allowed_shape_outside_its_scope_is_a_finding`. Both were run.

**And the second red was a file this tree does not have.**
`tests/test_next_batch_quoted_material.py` — the code-span witness's own
file, on the branch that wrote it — carries `13901234567` as **the
premise of its own check**: the shape inside a quoted span is not a
finding, and the same shape stated in prose is. It is a premise, not a
person, and it has to be written down for the check to be about it.

**So the registry grew a second table.** `allowed` holds the
personal-name shapes; **`allowed_shapes` holds a value of another shape**,
with the same reason, the same category, and the same **file-scoped**
exclusion — a number the code-span witness builds in its own file is that
witness's premise, and the same number in a record is a finding. That was
measured, not assumed: the same number written in a second file is
reported.

## 4c. What the suite said, before and after

**The rule the tree works by: judge a red by asking what made it red.** The
honest way to answer that here is to run the same suite on the same tree
with the change backed out, and compare. The suite was the eleven
repository-gate files (the shard list, the status board, the citations,
the scaffolding, the Chinese watches, the pilot records, the evaluation
harness) plus this card's own witness.

| | failures |
|---|---:|
| **without** this change (HEAD) | 13 |
| **with** this change | 7 |
| **new failures introduced** | **0** |
| **failures this change fixes** | **6** |

The six fixed are: the three that say the new test file is in no shard
(`test_every_test_file_is_in_exactly_one_shard`,
`test_the_partition_files_every_test_file_exactly_once`,
`test_the_recorded_costs_cover_every_test_file`), the two that were red
about the pilot records (`test_the_pilot_records_carry_no_identifying_pattern`
for the email and the phone number — see §4c), and this card's own witness
(`test_the_tree_carries_no_identity_shape`, which was red because the
registry and the shard file did not exist yet).

**The seven that remain were red before this change and are red because of
the branch's history, not because of this work.** They are:

- `test_the_costs_were_measured_on_an_ancestor_of_this_tree`,
  `test_the_job_count_reader_fails_for_a_record_left_behind_by_the_matrix`,
  `test_the_live_pointers_job_counts_are_watched_too` — the shard file's
  cost anchor `f0187a5f` is on `claude/batch-22-cards` and is **not** an
  ancestor of this worktree's `HEAD` (`1f7d8930`), which grew out of a
  different history. The fix is the runner's
  `python .github/remeasure_shards.py <run-id>`, which the tree's own rule
  requires after any change under `src/` or `tests/`.
- `test_the_release_notes_agree_with_the_repositorys_own_state`,
  `test_the_release_state_check_fails_when_the_marker_is_removed_or_a_commit_is_invented`,
  `test_every_declared_anchor_carries_the_line_and_the_words_it_cites`,
  `test_the_anchor_check_fails_when_a_pointer_or_its_words_are_wrong` —
  the release notes cite `pyproject.toml:401` and the line is on 417. **The
  same four were measured red with this card's nine edited records backed
  out**, so they are not this card's doing.

## 4d. A rule this card brought back, and why it was missing here

**The pilot-records witness was red on this tree before this card started** —
about a phone number nobody wrote. A commit id in a record's `Tree` line is
forty hexadecimal characters, and `3fd469ac97c15746056629aff60e2a74ac59a59d`
carries eleven digits in a row by chance: the shape of a mobile number.

**The rule that answers it already existed and was already merged — on
another branch.** Commit `1f9a8901` ("Bound the wait in the exemptions
witness, and hold the quoted spans out of the name witness") adds
**"a code span is quoted material, so it is not searched"** to
`tests/test_pilot_records_carry_no_names.py`: the same discipline
`tests/test_record_citations.py` holds a citation to. The prose around the
span is still searched, so a number a record states in its own words is
still a finding.

**That commit is on `claude/batch-22-cards` and is not an ancestor of this
worktree's `HEAD`**, so the rule was missing here and the witness was red
for a false reason. **This card carries the rule over** — the same
pattern, the same reason, in the same file. It is not this card's rule; it
is the tree's rule, arriving late.

**And it is what lets this card's own record sit in the tree.** The record
quotes the third-party addresses and the digest-shaped numbers it
discusses **in code spans**, because they are quoted material — the
question "which addresses did the scan find?" cannot be answered without
naming them, and naming them in a code span says they are quoted rather
than asserted. The prose around each span is still searched.


## 5. What this watch cannot see

**This is the honest limit, and it is a large one.**

- **The history.** The watch reads the **tree tip**. This repository is
  public, and **a remote serves the history**. A name that was removed
  from the tip is still in the commit that carried it. The tree already
  measured this exposure and its cost —
  `docs/acceptance/LC-P4-PILOT-history-exposure-and-name-watcher-2026-11-27.md`
  — and **the purge is still the owner's to start**. **This watch does not
  close that.** It stops the next copy; it does not recall the last one.
- **Commit messages.** The scan reads files, not `git log`. The tree's own
  convention is to put a `Co-Authored-By` line in every commit message,
  and the history of a name in a commit body is unmeasured here.
- **A script in a language the scan does not read.** The scan reads text
  files by suffix; a binary, a PDF's metadata, or a file type the tree
  starts using without a suffix in `TEXT_SUFFIXES` is not read. The
  `test_the_scan_covers_every_tracked_text_file` test makes a **new
  suffix** a failure rather than a silent narrowing, but a file that is
  text and *unsuffixed* and *not* in the list would still be missed.
- **A name in a script this file does not measure.** The watch measures
  Han runs (through the three existing watches) and Latin script (here).
  **A name in another script — a Cyrillic patronymic, a name in a
  variant form — is outside it.** The corpus is Chinese and the records
  are English, so the two scripts are the ones that matter today; that is
  a statement about today, not a bound.
- **A Latin name the narrowing drops.** §2 gives the worked example: "Du"
  is lower-case in this tree because of the `du` command, so "Tonghe Du" is
  not a candidate. **A name whose second word is an ordinary English word
  is invisible to this watch.** This is the sharpest limit of the
  narrowing, and it is why the narrowing is re-measured rather than
  trusted.
- **A name inside a Markdown code span.** A backquoted string in a record
  is quoted material, so it is not searched — the tree's own rule, and the
  same one the pilot's witness already follows. **A name that reached the
  tree inside a quoted string would pass.** In a source file the rule does
  not apply: a backquote there is a string literal, which is code the tree
  runs.
- **A file the repository does not hold.** The scan reads Git's index, so
  a shape in an **untracked** file is invisible to it. That is the right
  boundary — an uncommitted file is not in the tree — but it is also how
  the first mutation check came back green: the shapes were put in this
  card's own record, which was untracked at the time, and the check was
  re-run against a tracked file.
- **An identity in a document's *meaning*.** A record that says "the
  owner's university" or "the lab where the work was done" identifies
  someone without any shape this file measures. The tree's rule is about
  names, affiliations and addresses as well as numbers; **the watch
  measures the shapes, not the affiliations.** The affiliation half is
  still prose.
- **The material.** `E:/trial-material/` was not read and the pilot's
  workspace was not touched. This card is about the tree.

## 6. What was changed, and what was not

**Changed:**

- 9 records — the machine account name removed from 25 quoted paths
  (§3, pile 1).
- `scripts/identity_scan.py` — **new**.
- `tests/test_tree_carries_no_identity_shapes.py` — **new**.
- `tests/identity_shape_registry.json` — **new**.
- `tests/evaluation/manifest.py` — the new witness registered under the
  repository's own gate class.
- `.github/ci-shards.json` — the new witness added to a shard, with its
  cost recorded as **0.0** pending a runner's measurement.
- `tests/test_pilot_records_carry_no_names.py` — **the code-span rule,
  carried over from `1f9a8901`** (§4d). The witness was red on this tree
  before this card started, about a phone number nobody wrote; the rule
  that answers it existed and was merged on another branch, and this card
  brought it here.
- `scripts/identity_scan.py`, `tests/identity_shape_registry.json` and
  this witness — **the watch's own apparatus, excluded by path** (§4b).
  The registry grew a second table, `allowed_shapes`, so that a value of
  another shape — the code-span witness's own premise — has a place to be
  declared with its reason and its scope.

**Not changed, deliberately:**

- **The reviewer's personal name** — pile 3; the owner's ruling of
  2026-11-21 kept it as the historical record, and the ruling of
  **2026-12-01** replaced it with a neutral designation. **The name is no
  longer in the tree**, and the registry no longer lists it.
- **The copyright holder's name** — the licence and the README agree with
  it, and `tests/test_readme_accuracy.py` asserts that exact line.
- **The upstream authors' names** — the licences require them.
- **`Ada Lovelace`** — a test's fixture marker, and the marker's job is to
  prove the desensitisation check would catch a real name.
- **The material and the pilot's workspace** — untouched, by the card's
  own boundary.
