# POSIX witnesses measured on WSL Ubuntu (2026-12-06)

**Type:** acceptance record. A read-only measurement of the seven
`@requires_posix` path-guard witnesses, run on a real POSIX filesystem, to
close the suspended `NOT MEASURED` status that
[`../audit/records-freshness-2026-12-05.md`](../audit/records-freshness-2026-12-05.md)
item **A-10** carries for claims **C-2** and **C-3**.

**Tree measured:** `151c0e1b9dfd179702457ba39f792c9df1587c54` (the worktree's
`main` tip, 2026-12-06). The tree was exported with `git archive HEAD`, so the
measured bytes are exactly that commit's tracked files — no `.git`,
`node_modules` or `.venv` came along.

**No business code was touched.** The only repository writes are this record
and the one-line pointer added to A-10.

---

## 1. The two claims, in their own words

### C-2 — the independent G1/G2 re-review's POSIX-only witnesses

From
[`LC-P2-28-phase2-open-items.md`](LC-P2-28-phase2-open-items.md) §3, the
bullet on the independent re-review (lines 35–38 as they stood at the audited
tree):

> The independent G1/G2 re-review ran on Windows only; its POSIX-only
> witnesses remain **NOT MEASURED**. Its clean whole-suite run was stopped
> because it was concurrent with the baseline harness, so no whole-suite
> count backs that review.

### C-3 — the path-guard tests' platform coverage

From [`G2-acceptance.md`](G2-acceptance.md), the open-items table row
(line 125 as it stood at the audited tree):

> Path-guard tests ran on Windows only | G3 | POSIX ADS and case semantics
> unverified. One test of this class was already fixed when CI found it on
> Ubuntu

Both claims are about the same thing: the path-admission guard in
`src/labcairn/security/paths.py` was exercised on Windows only, and the
behaviour that only a POSIX filesystem has — case-sensitive names, `:` as an
ordinary character rather than an NTFS alternate data stream, trailing dots
and spaces that are not aliases, backslash namespace spellings that are not
namespaces, and `..` resolved after a symlink is followed — was asserted by
tests that **skip on Windows** and had not been run where they do not skip.

---

## 2. The witnesses

`grep -rn "requires_posix" tests/` finds the marker defined once and applied
seven times, all in [`tests/test_security_paths.py`](../../tests/test_security_paths.py):

```
tests/test_security_paths.py:48:requires_posix = pytest.mark.skipif(IS_WINDOWS, reason="POSIX path semantics")
```

The marker is `skipif(IS_WINDOWS, ...)`, so on Windows the seven functions
skip and on POSIX they run. One of the seven is parametrized over three
values, so the seven functions are **nine test cases**.

| # | Function (line) | Cases | What it asserts on POSIX |
|---|---|---|---|
| 1 | `test_posix_case_variants_are_two_resources` (759) | 1 | `Case.txt` and `case.txt` are two files with distinct inodes; the guard keys them apart instead of folding case. |
| 2 | `test_posix_colon_is_not_alternate_data_stream` (788) | 1 | `notes:draft.txt` is an ordinary file; it is refused for `UNREPRESENTABLE_KEY_CHARACTER`, **not** for `ALTERNATE_DATA_STREAM` (the hazard does not exist here). |
| 3 | `test_posix_trailing_dot_and_space_are_ordinary_names` (816) | 1 | `report.txt`, `report.txt.` and `report.txt ` are three distinct files; Win32 would alias them, POSIX stores them. |
| 4 | `test_posix_windows_namespace_spellings_are_not_namespaces` (840) | 3 | `\\?\…`, `\\.\PhysicalDrive0` and `\\server\share\x` are refused for an illegal key character, not for a namespace/UNC/remote reason. |
| 5 | `test_posix_star_and_question_mark_are_ordinary_characters` (867) | 1 | `draft?.txt` and `draft*.txt` are real files; refused for the key character, not a Windows wildcard reason. |
| 6 | `test_posix_double_slash_is_an_absolute_path_not_a_remote_root` (888) | 1 | `//server/share/x` is `OUTSIDE_EVERY_ROOT`, not `REMOTE_ROOT` — POSIX has no UNC. |
| 7 | `test_posix_dotdot_is_resolved_after_the_symlink` (905) | 1 | `hop/..` resolves the symlink first and lands outside the root (`OUTSIDE_EVERY_ROOT`), not back at the root. |

The file's own header states why these are witnesses in their own right and
not "the Windows tests again": *"They are the half no Windows run can
witness."*

---

## 3. How it was run

The witnesses need a **case-sensitive** filesystem — witness #1 asserts two
distinct inodes for two spellings that differ only in case, and on a
case-insensitive filesystem that assertion fails for a reason that has nothing
to do with the guard. The Windows drive is NTFS (case-insensitive), so the
tree was copied into WSL's native ext4 home, where case-sensitivity was
verified first (`touch CASETEST caseTest` produced two distinct directory
entries).

Steps, each reproducible:

```sh
# On Windows (git bash), from the worktree at 151c0e1b:
git archive --format=tar.gz -o /e/labcairn-local/labcairn-posix-src.tar.gz HEAD

# In WSL Ubuntu-24.04:
tar -xzf /mnt/e/labcairn-local/labcairn-posix-src.tar.gz -C ~/labcairn-posix
cd ~/labcairn-posix
uv sync                                   # project's own locked environment
uv run pytest \
  "tests/test_security_paths.py::test_posix_case_variants_are_two_resources" \
  "tests/test_security_paths.py::test_posix_colon_is_not_alternate_data_stream" \
  "tests/test_security_paths.py::test_posix_trailing_dot_and_space_are_ordinary_names" \
  "tests/test_security_paths.py::test_posix_windows_namespace_spellings_are_not_namespaces" \
  "tests/test_security_paths.py::test_posix_star_and_question_mark_are_ordinary_characters" \
  "tests/test_security_paths.py::test_posix_double_slash_is_an_absolute_path_not_a_remote_root" \
  "tests/test_security_paths.py::test_posix_dotdot_is_resolved_after_the_symlink" \
  -p no:cacheprovider --basetemp=/tmp/lc-posix-bt2 -v -rs
```

`--basetemp` is outside the repository, per the repository's suite rule.

### Environment

| Item | Value |
|---|---|
| WSL distribution | Ubuntu 24.04.4 LTS (WSL2) |
| Kernel | `6.18.33.1-microsoft-standard-WSL2` |
| Filesystem | ext4 (case-sensitive, verified) |
| Python | 3.12.3 |
| pytest | 8.4.2 (pluggy 1.6.0; plugins: xdist 3.8.0, platformdirs 4.13.0, anyio 4.15.1) |
| pydantic | 2.14.1 |
| uv | 0.11.21 |
| Commit measured | `151c0e1b9dfd179702457ba39f792c9df1587c54` |

---

## 4. Result — per witness

Command's own summary line: **`9 passed in 0.12s`**. No failures, no skips,
no errors.

| # | Witness (case) | Result |
|---|---|---|
| 1 | `test_posix_case_variants_are_two_resources` | **PASSED** |
| 2 | `test_posix_colon_is_not_alternate_data_stream` | **PASSED** |
| 3 | `test_posix_trailing_dot_and_space_are_ordinary_names` | **PASSED** |
| 4a | `…windows_namespace_spellings…[\\?\E:\temp\x]` | **PASSED** |
| 4b | `…windows_namespace_spellings…[\\.\PhysicalDrive0]` | **PASSED** |
| 4c | `…windows_namespace_spellings…[\\server\share\x]` | **PASSED** |
| 5 | `test_posix_star_and_question_mark_are_ordinary_characters` | **PASSED** |
| 6 | `test_posix_double_slash_is_an_absolute_path_not_a_remote_root` | **PASSED** |
| 7 | `test_posix_dotdot_is_resolved_after_the_symlink` | **PASSED** |

A wider selection, `pytest tests/test_security_paths.py -k posix`, collected
**11** and passed all 11: the nine above plus two further tests whose names
contain "posix" but which are **not** `@requires_posix`-marked and so run on
every platform — `test_windows_drive_path_is_refused_on_posix` and
`test_posix_absolute_path_is_refused`. They are noted here for completeness;
the seven marked functions are the witnesses C-2 and C-3 are about.

---

## 5. Can C-2 and C-3 be closed?

**Yes — the `NOT MEASURED` / `unverified` status is closed, with two scope
notes.**

- **C-2 (POSIX-only witnesses).** The seven `@requires_posix` witnesses are
  the "POSIX-only witnesses" the claim names. They are now **measured** — on
  Ubuntu 24.04 at `151c0e1b`, 9/9 passed — so the line that they "remain NOT
  MEASURED" no longer describes the tree. What this record does **not** do is
  retroactively re-run the specific 2026-11-05 independent G1/G2 re-review
  event; it measures the same witnesses at the current commit. The claims the
  witnesses hold (POSIX path semantics) are measured and hold.
- **C-2 (whole-suite count) — out of scope, still open.** The same C-2 bullet
  also says the re-review's clean whole-suite run was stopped, "so no
  whole-suite count backs that review." This task ran only the seven POSIX
  witnesses, not a whole-suite count, and does not close that separate clause.
- **C-3 (POSIX ADS and case semantics).** The two named gaps are now verified
  on Ubuntu: alternate-data-stream semantics by witness #2 (the colon is an
  ordinary character and the refusal does not name ADS) and case semantics by
  witness #1 (two case-variant spellings are two files). The row's
  "unverified" is closed for the current tree.

**Relationship to the ROADMAP note.** `docs/ROADMAP.md` (Current position)
already records a *2026-11-06* operator-side WSL measurement of these same
seven tests at that date's local commit, and calls the original `NOT MEASURED`
line "a dated snapshot." This record is the acceptance-side counterpart at a
current, named commit (`151c0e1b`, 2026-12-06): it is the measurement that
closes A-10's suspended claim, where the ROADMAP paragraph is the narrative
note. The two agree.