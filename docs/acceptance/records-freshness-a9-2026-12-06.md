# A-9 resolved — the three "needs human judgment" references

**Type:** read-only verification. No file other than this one and the audit
row's pointer was written; the three cited records themselves are untouched.

**Tree audited:** `151c0e1b9dfd179702457ba39f792c9df1587c54` (2026-12-06),
worktree `mystifying-hofstadter-57cb6c`. History searched over **all 11 refs,
2171 commits** (first commit `cee774d73957477eab8dc8c3377a9749acb04f46`).

**The question A-9 asked:** for each of three references, was the named
test/script **renamed** (a rename leaves a record) or **never existed**?

**The answer, in one line each:** one reference names a file that never
existed in this repository and was never renamed; one names the *misrendered*
form of a file that does exist — the record is describing a bug, not citing a
target; one names a test file that never existed, was introduced by the
record's own creation commit, and has no rename anywhere in history.

---

## 1. `LC-P1-13-baseline.md:143` — PaperSpine's scripts

**The sentence, verbatim:**

> Its own scripts (`src/scripts/scientific_evidence_check.py`,
> `evidence_grounded_review.py`, `citation_verification_en.py` and the rest)
> are checkers an agent invokes, not a library with a function to call.

**What it claims:** that the PaperSpine tree has Python checkers under
`src/scripts/`, and that running PaperSpine means installing it as a second
agent platform rather than importing it.

**Searches run:**

```
git ls-files | grep -iE "scientific_evidence_check|evidence_grounded_review|citation_verification"
# → no output (nothing in this repository carries these names)

git log --all --diff-filter=R --name-status -- '*scientific_evidence_check*'
# → no output (no rename ever touched this name)

git log --all -S 'scientific_evidence_check' --name-only --format='COMMIT %h'
# → the name appears only in four DOCS files, never in a source file:
#   docs/UPSTREAM_REFERENCES.md
#   docs/acceptance/LC-P1-13-baseline.md
#   docs/adr/ADR-0004-scientific-provenance-and-evidence-model.md
#   docs/audit/records-freshness-2026-12-05.md
```

**Conclusion: never existed — in this repository.** The path is not a
LabCairn path at all. It is a path *inside the external clone*
(`E:\labcairn-upstreams\paperspine`, recorded at `42312b8` in the baseline's
own provenance table, line 257). The baseline says so itself three lines below
(line 148): *"the installers are untrusted data that this repository must
not run"* — the scripts were studied as text, never copied in. The clone no
longer exists on this machine (`E:\labcairn-upstreams` is absent), which is
why the reference now dangles; the claim it supported — that PaperSpine is an
agent platform, not an importable library — is unaffected, because that claim
rests on `docs/UPSTREAM_REFERENCES.md:83`, which names the same scripts and
survives.

**Recommended action: annotate, do not retire.** The reference is to external
material, not to a deleted in-repo file, so "retired" would misstate it. A
one-line note at the citation — *"paths inside the PaperSpine clone studied
at `42312b8`; the clone is not kept in this repository, see
`docs/UPSTREAM_REFERENCES.md`"* — keeps the provenance chain readable without
touching the record's argument.

---

## 2. `LC-P1-13-evaluation.md:525` — the misrendered class path

**The sentence, verbatim:**

> pytest writes the module and the test class in one dotted `classname`, and
> the JUnit reader assumed there was no class:
> `tests.test_skill_ledger.TestDigests` became
> `tests/test_skill_ledger/TestDigests.py`. Six files in this suite hold their
> cases in classes, so **their cases entered no denominator at all**

**What it claims:** that the JUnit reader misrendered a dotted module+class
name into a file path — and that this misrendering is the defect the record
documents.

**Searches run:**

```
git ls-files | grep -i skill_ledger
# → tests/test_skill_ledger.py  (a flat file, as the record says)

git log --all --diff-filter=R --name-status -- '*skill_ledger*'
# → no rename record (the file was created a8192eb7 and has one follow-up,
#   1cd8809c; neither is a rename)

git log --all -S 'TestDigests'
# → the class name appears in tests/test_skill_ledger.py:82 (class TestDigests:)
#   and in the two records of the defect itself
```

**Conclusion: still exists — the reference is to the bug, not to a target.**
`tests/test_skill_ledger.py` exists, and `class TestDigests:` sits at its
line 82. The string on line 525 is the *wrong* path the buggy reader
produced, quoted inside a sentence that explains the bug. The record even
states the correct shape in the same breath: pytest writes the module and
the class in one dotted name. There was never a file at
`tests/test_skill_ledger/TestDigests.py` to rename or to lose.

**Recommended action: no action.** The audit's §4.2 row is right that the path
is missing, but the sentence is self-aware about exactly that: it names the
misrendered string to show what the reader did wrong. Rewriting it would
destroy the illustration. (If a reader ever trips over it, the fix is a
half-sentence — *"the dotted name the reader mangled"* — not a re-pointing.)

---

## 3. `LC-P4-PILOT-analysis-pipeline-coupling-2026-11-28.md:372` — the registry witness

**The sentence, verbatim:**

> The registry is closed, the digest is taken over the arguments, and
> `tests/test_capability_registry.py`-class witnesses read it.

**What it claims:** that the capability registry's closure and its digest are
watched by test classes in a file named `tests/test_capability_registry.py`.

**Searches run:**

```
git ls-files | grep -i capability_registry
# → no output

git log --all --diff-filter=R --name-status -- '*capability_registry*'
# → no rename record, in any ref

git log --all --diff-filter=AD --name-status -- 'tests/*capab*'
# → only two adds, neither this name:
#   7f90d314 A tests/test_capability_namespaces.py
#   3314db3b A tests/test_provider_capabilities.py

git log --all --diff-filter=D --name-status -- 'tests/'
# → exactly one test file was ever deleted in this repository's history:
#   f599db3d D tests/domain_probe.py  (not this name)

git log --all -S 'test_capability_registry'
# → exactly two commits, both DOCS-only:
#   810aae79 (2026-11-28) — the record's own creation commit, which
#     introduced the sentence verbatim (git show 810aae79 | grep capability_registry)
#   118b7234 (2026-12-05) — the audit that flagged it
```

**Conclusion: never existed, and never renamed.** The name was written into
the record at the record's birth and appears nowhere else in 2171 commits —
no add, no delete, no rename. The registry's real witnesses are:

- `tests/test_security_policy.py` — the registry lookups themselves
  (lines 185, 253–256: "fails closed", "enforced by the registry, not by a
  rule", "the registry's `root_kinds` is a floor");
- `tests/test_provider_capabilities.py` — the closed-vocabulary rows
  (lines 822–833: "The row holds a fingerprint, a closed vocabulary and a
  time").

**Recommended action: re-point.** The claim is true and worth keeping; only
the file name is fiction. Replace `tests/test_capability_registry.py` with
`tests/test_security_policy.py`-class / `tests/test_provider_capabilities.py`-class
— or, if the record's sentence is kept as a summary, mark the file name as
unnamed-in-tree and point at the two real files. This is the only one of the
three where a wrong name is standing in for a property the tree actually
holds, so it is the only one where silence leaves a reader chasing a file
that no commit ever made.

---

## Summary

| # | Reference | Verdict | Evidence | Action |
|---|---|---|---|---|
| 1 | `LC-P1-13-baseline.md:143` | **Never existed** (in this repo) — external clone path | `-S` hits only in docs; clone at `42312b8` not kept | Annotate the provenance |
| 2 | `LC-P1-13-evaluation.md:525` | **Still exists** — the reference names the bug's output | `tests/test_skill_ledger.py:82` holds `class TestDigests:` | No action |
| 3 | `LC-P4-PILOT-analysis-pipeline-coupling:372` | **Never existed, never renamed** — invented at the record's own creation | no add/delete/rename in 2171 commits; real witnesses are `test_security_policy.py` / `test_provider_capabilities.py` | Re-point |

**Coverage of the searches.** `--all` spans 11 refs and 2171 commits from
`cee774d73957477eab8dc8c3377a9749acb04f46` to `151c0e1b`. Rename detection
used `--diff-filter=R` per-name; existence used `-S` (pickaxe, any file) plus
`--diff-filter=AD` filtered to `tests/`; current state used `git ls-files`.
A full `git rev-list --all | git ls-tree` sweep over every commit was
attempted and abandoned as too slow — the pickaxe plus filter evidence above
is stronger than the sweep would have been, because it shows *where* each
name appears rather than merely that no commit's tree held it.
