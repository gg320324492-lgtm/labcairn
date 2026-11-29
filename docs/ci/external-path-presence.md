# The external-path presence axis — 2026-11-29

**What this is.** The rule that says which of the paths under
`E:/labcairn-local` the **disk** may be used as evidence about, and which
are judged by the ledger instead. It is the axis the
[ledger](external-paths.json) carries on every entry, and it is what
stops the tree from turning red for doing what the tree's own
instructions say.

## 1. The trap this exists because of

**`MPLCONFIGDIR` is pinned under the temp directory.** `CLAUDE.md` says
so, and it says it in the section about parallel runs:

> **Parallel runs each need their own `TEMP`.** `MPLCONFIGDIR` is pinned
> under the temp directory, so two runs sharing one temp directory fight
> over it.

The temp directory is `E:\labcairn-local\tmp`, so the pinned value is
`E:/labcairn-local/tmp/mpl`. **Pointing `MPLCONFIGDIR` there creates
the directory** — matplotlib makes its configuration directory when it
is imported, and it does so before any test runs.

The ledger said that path was **absent**. So a session that followed
`CLAUDE.md` exactly, set `MPLCONFIGDIR` to the pinned value, and ran
the witness, got:

```
E:/labcairn-local/tmp/mpl is on disk, and the ledger says it is not there
1 problem(s)
```

That is the whole trap: **the tree's own instructions create a path the
tree's own ledger forbids.** The same trap had bitten a session before,
which is why the reading exists at all.

The trap is not only about `tmp/mpl`. The tree's conventions create
several other paths on every run — the shell supervisor's log
directory, the shell witness's scratch default, the product's own
matplotlib configuration directory, the outsider path, the browser
cache, the shell scripts' scratch root. Each of them was filed the same
way, and each of them was a red waiting for the next session that
followed the instructions.

## 2. The rule

**Two axes, and they answer different questions.**

`expectation` is the **record's** claim about the path: `present`,
`renamed` (with the path that replaced it), or `absent`. It says what
the path *is*.

`presence` says whether the **disk** may be used as the evidence that it
is. It says what may be *used to check* the claim.

| presence | the disk is the witness? | what it means |
|---|---|---|
| `by-disk` | **yes** | the path held something a reader was sent to, so the disk has to agree with the ledger or the reader has been sent nowhere |
| `by-construction` | **no** | the path's own creator makes it on every run — it is there or not depending on whether the run has happened yet, and **neither state is a defect** |
| `by-choice` | **no** | the path comes into being only if a session picks it; the ledger's expectation is the witness and the disk says nothing |
| `not-applicable` | **no** | the entry is a shape rather than an address — a wildcard or a placeholder — so there is no disk to ask about |

**The two axes are orthogonal, and they do not constrain each other.**
`kind` (what a record does with the path) drives the announcement rule;
`presence` (whether the disk is the witness) drives the existence check.
A path can be **material** — a record offers it to a reader, so when it
is gone the record has to say so — and **by-construction** — a run
makes it, so its presence on disk is not a defect. `shell-scratch` is
exactly that: a record offers it, and a rehearsal creates it.

**The existence check reads the axis, not the disk.** Only a `by-disk`
entry is compared with the disk. The other three are judged by the
ledger's expectation, and the check says so rather than staying silent
about them:

```
$ python scripts/check_external_paths.py --report
the presence axis, and what each entry is judged by:
  by-disk: 204 entries
  by-construction: 9 entries
  by-choice: 67 entries
  not-applicable: 10 entries
  the disk is not the witness for these, so their state is not a defect:
```

The tool then lists the nine paths under that last heading. **They are
in §4 below**, with the creator of each — which is also where the two
that a dated record says are gone carry the wording that record holds,
because a paragraph that names a path which is not there has to say so.

## 3. Why the expectation of a convention path stays `absent`

**A path that a documented command creates on every run is present by
construction, and the ledger should say so.** That is true, and the
presence axis is where it is said — but the `expectation` is *not*
flipped to `present`, and the reason is that two things would go false.

**The ledger's own vocabulary already covers it.** The checker's
docstring defines `absent` to include *"a path a script creates"*:

> `absent` — the path is not on disk and is not expected to be — a
> scratch directory a run cleaned up, **a path a script creates**, a
> path that was deleted and the record says so.

So `expectation: absent` is the truthful expectation for a path a run
creates — the ledger does not expect a fresh machine to have it, and
does not complain when it is there.

**The dated records would go false.** The announcement rule holds that
`expectation == "present"` and a record carrying announcements is a
contradiction: *if the path is there, there is nothing to announce.*
`tmp/mpl` carries a real announcement, dated 2026-11-21, in a record
this window does not own:

> re-read 2026-11-21: an MPLCONFIGDIR scratch directory; removed by the
> 2026-11-21 cleanup batch

Flipping the expectation to `present` would force that wording to be
deleted, and it would make
`docs/acceptance/LC-P4-PILOT-comment-less-and-a-rule-2026-11-27.md`
false — a record that says *"the ledger records it as absent"*.

So the convention paths keep `expectation: absent`, and the presence
axis says what is true: **the disk is not their witness.**

## 4. The paths the tree's own conventions create

Nine, and every one of them is there because something in the tree
makes it.

| path | the creator |
|---|---|
| `E:/labcairn-local/outsider` | `scripts/outsider_path.py` — the `--work-root` `CONTRIBUTING.md` and `docs/QUICKSTART.md` give the outsider path |
| `E:/labcairn-local/shell-logs` | `shell/src/service-supervisor.mjs` — the shell supervisor's default log directory on Windows |
| `E:/labcairn-local/shell-logs/service.log` | the same creator — the drained log it writes |
| `E:/labcairn-local/shell-scratch` | `shell/scripts/rehearse-loop.mjs` and `rehearse-dev-vite.mjs` — a workspace under it on every rehearsal. Read 2026-11-21: the two scratch directories are gone |
| `E:/labcairn-local/shell-test-tmp` | `shell/test/drain-witness.test.mjs` — the shell witness's scratch default on Windows; the CI workflow overrides it on a runner. Read 2026-11-21: the two scratch directories are gone |
| `E:/labcairn-local/tmp/labcairn-matplotlib` | `src/labcairn/analysis/chart/render.py` — the product's own `MPL_CONFIG_DIR`, derived from the temp directory |
| `E:/labcairn-local/tmp/labcairn-ms-playwright` | `tests/workbench_serve_support.py` — the browser cache the project owns and pins; a browser download makes it |
| `E:/labcairn-local/tmp/lc-p305-shell` | `shell/scripts/lib/shell-paths.mjs` — the shell scripts' scratch root under the temp directory |
| `E:/labcairn-local/tmp/mpl` | **matplotlib, on import** — the `MPLCONFIGDIR` that `CLAUDE.md` pins under the temp directory |

**The list is pinned in the witness**, not derived from the ledger:
`tests/test_external_path_references.py` holds it as
`_CONVENTION_PATHS`. A derived list would change with the ledger and
watch nothing; the point of the witness is that **these paths, and only
these, are the ones the tree's own instructions create**.

## 5. What is judged by the ledger rather than by the disk

**A path that a record *reports* rather than *offers*.** Five entries
under the volatile temp root were filed `by-disk`/`present` because the
builder found them on disk when it built the ledger — its own note said
so: *"named by a record and found on disk when the ledger was built"*.
That is a claim about the machine the ledger was built on, not a
judgement about the path.

Their sites say something narrower: *"the measurement script is outside
the repository, in `E:/labcairn-local/tmp/w-gate-measure/`"*, *"A probe
run in this window (`E:/labcairn-local/tmp/w-gate-probe/probe_attested_drift.py`)"*,
*"A synthetic workspace, made to exercise the collector"*. Each of them
is **reported** by a record — the record is quoting what a run did, not
sending anybody there. So the disk is not their witness, their kind is
`historical`, their expectation is `absent`, and their presence is
`by-choice`.

**The base temp directories.** The `bt-*` and `tmp-*` families are a
run's own `--basetemp`. A run creates it, and **only a run that uses
`tmp_path` leaves it behind** — measured on 2026-11-29: a run of
`tests/test_scaffolding.py` leaves its `--basetemp` directory on disk,
and a run of `tests/test_external_path_references.py` does not create
one at all. So the disk's answer depends on the test, and the ledger's
expectation is the witness.

## 6. The measurement

**Following `CLAUDE.md` exactly, on this machine, leaves the witness
green.** The pinned `MPLCONFIGDIR` is created on purpose — the trap is
replayed — and the witness is run against it:

```
$ mkdir -p "E:/labcairn-local/tmp/mpl"
$ ls -d "E:/labcairn-local/tmp/mpl"
E:/labcairn-local/tmp/mpl
created
$ TEMP="E:/labcairn-local/tmp" TMP="E:/labcairn-local/tmp" \
  PYTHONPATH="E:/LabCairn/.claude/worktrees/wonderful-meitner-27820a/src" \
  E:/LabCairn/.venv/Scripts/python.exe -m pytest \
  tests/test_external_path_references.py \
  --basetemp "E:/labcairn-local/bt-external-presence" -q
..........                                                              [100%]
10 passed in 11.91s
```

Before this record, the same command with the same directory in place
was:

```
E       AssertionError: ['E:/labcairn-local/tmp/mpl is on disk, and the ledger says it is not there']
FAILED tests/test_external_path_references.py::test_the_paths_are_where_the_ledger_says
1 failed, 5 passed in 8.10s
```

**The witness also measures it**, so the property is watched rather than
asserted: `test_a_path_the_conventions_create_does_not_turn_the_tree_red`
flips each convention path's expectation and insists the existence
check's verdict does not change — the disk cannot change a verdict about
a path the disk does not judge.

## 7. The fresh machine, and the second half of the trap

**The root's existence is not the answer to "does this machine have the
packs".** `CLAUDE.md` pins the runtime temp directory at
`E:/labcairn-local/tmp` and pins `MPLCONFIGDIR` under it, and
**matplotlib makes that directory on import**. So a machine that has
never held a pack still has the root, with the temp directory under it,
the moment it runs anything. Measured on 2026-11-29:

```
$ MPLCONFIGDIR="E:/labcairn-local/freshroot/tmp/mpl" python -c "import matplotlib; ..."
before: False
after import matplotlib: True
tmp: True  mpl: True
```

**So the trap has a second half, and it is the bigger one.** The packs
half used to be gated on the root's existence. On a fresh machine that
followed the tree's own instructions, the root existed — so the gate
opened, and the check ran against a tree that holds no packs at all:

```
--- the real existence check, on a simulated fresh machine ---
problems: 200
  E:/labcairn-local is not on disk, and the ledger says it is there
  E:/labcairn-local/CLOSEOUT-EVIDENCE-PACK-2026-11-16.md is not on disk, and the ledger says it is there
  ... and 195 more
```

**Two hundred problems, none of which is the tree's fault.** A session
on a fresh machine that did exactly what the tree's instructions say
would have been told the tree is broken — and the report would have
been true about the machine and false about the tree.

**The gate is now "one of the paths a record offers a reader to is on
disk"**, because a pack is that: material a reader is sent to. The
root and the temp root are excluded, because the tree's own
instructions create them and their presence says nothing about the
packs.

```
--- the real check(), on a simulated fresh machine ---
problems: 0
the packs half ran: False

GREEN: the repository half passed and the packs half was skipped
```

**The witness watches the gate**, so it cannot be re-armed by someone
who puts the root-existence test back:
`test_a_machine_with_the_root_but_no_packs_skips_the_packs_half` patches
the disk to hold only the four runtime paths and insists that the packs
half is **skipped** and that the tree is green.

## 8. The refresh, and what it must not lose

**The builder has to carry forward the entries the scan cannot see.**
The scan finds what a record *writes down*; the tree's conventions often
*derive* a path at run time instead — `tempfile.gettempdir() /
"labcairn-matplotlib"` — so no file holds the full path. A refresh that
rebuilt the ledger from the scan alone would **drop** those entries,
silently, and the trap would be back: the path would be created by a
run, the ledger would not know it, and the tree would turn red.

So `scripts/build_external_path_ledger.py` carries forward every entry
whose presence says the disk is not its witness, and keeps the entry
list sorted by path. Measured on 2026-11-29: a rebuild against the
ledger of that day kept all 289 entries, dropped none, and added none.

**The `read_at` date is not rewound.** The builder's default used to be
a frozen constant, so every `--write` put the ledger's reading date
back to 2026-11-18 while the ledger held a later reading. The default
is now **the date the existing ledger records**, so a refresh cannot
claim the reading is older than it is.

## 9. What a session should do

- **Do not "fix" a convention path by flipping its expectation to
  `present`.** That deletes the dated announcement and makes a record
  this window does not own false. The presence axis is where the
  judgement lives.
- **Do not delete a convention entry.** It is carried forward for a
  reason, and deleting it puts the trap back.
- **A path the tree creates that is not in the ledger** — a new
  `--basetemp` default, a new scratch root, a new product-owned cache
  directory — is `by-construction`, and its note names the creator.
  That is the evidence: a path is by construction because a run makes
  it, not because it happens to be there.
- **A path that only exists if a session picked it** — a dated run
  directory, a scratch root under the temp directory — is `by-choice`.
- **A path that was there when the ledger was built, and that no
  convention creates**, is a claim about the machine the ledger was
  built on. Say so in the note, or do not file it `by-disk`.

## 10. The rule, in one sentence

**A rename is not a defect, a bare pointer to the old name is — and a
path the tree's own instructions create is not a defect either way.**
