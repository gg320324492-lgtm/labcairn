# Two design documents brought into line with the tree

**Date:** 2026-12-07. **Measured at:** `f59ec285` (worktree
`zen-mirzakhani-6bfff4`). **Type:** documentation correction. No product code,
no test, no script and no build configuration was changed.

`docs/design/ui-spec-2026-12-05.md` and
`docs/design/ui-gap-table-2026-12-05.md` still described gaps the tree has
closed. This record names each correction and the measurement that justifies
it. The measurement is the tree at the commit above; where a commit closed the
gap, it is named in the document itself.

## 1. ui-spec §7.5 — the theme is read; the menu stays the shell's

**What the document said:** *"What is left for the implementing session: read
`data-shell-theme` as the system's answer … and keep the shell's menu to
window commands."* The first half was stated as a task; the second was a
constraint stated as a task.

**Measured:**

- `web/src/app/themeState.ts:59` — `export const SHELL_THEME_ATTRIBUTE = 'data-shell-theme'`;
  the attribute is read at `:144` by `shellTheme()` and watched by a
  `MutationObserver` at `:232`.
- `web/src/main.tsx:12` — `startThemeSync()` runs before the first render.
- The commit that added all of it is `e5a4e3ec` (in `HEAD`'s history).
- **The constraint holds as measured.** The page's only bridge to the shell is
  `window.labcairnShell` (`shell/src/preload.cjs:413` —
  `contextBridge.exposeInMainWorld('labcairnShell', {`), which exposes `status`,
  `guard` and `importManuscript` and no menu channel. `shell/src/menu.mjs`
  builds a pure Electron template whose leaves are roles and the About dialog
  (`shell/src/menu.mjs:70` — `role: 'close', accelerator: 'Ctrl+W' },`). Nothing
  in `web/src` adds an application command to the shell's menus.

**Correction:** the heading gains `— **closed 2026-12-06**`; the "what is
left" paragraph becomes a dated closure naming `e5a4e3ec` and the lines above,
followed by the menu measurement stated as a constraint that holds, not a task.

## 2. ui-spec §7.11 — both halves of the ask/spend gap are fixed

**What the document said:** *"What would close it: the desk splitting the
external path into ask and spend, and the workbench handing the desk its
authorisation record … Until both are fixed the external model cannot be
reached from the shipped application."* A "Fixed 2026-12-06" paragraph above it
already said both halves were done, so the section contradicted itself.

**Measured:**

- `web/src/views/ReviewDeskView.tsx:1363` — `// **The grant comes between the
  ask and the run.**`; `askApprovals` posts the ask, then `api.post` to the
  grant path, before the run.
- `web/src/app/Workbench.tsx:288` —
  `authorisation={suggestionAuthorisation(reads.authorisation.data)}`.
- The decision is D-5, recorded at
  `docs/plans/PHASE_4-execution-plan.md:382` —
  `**D-5 — the ask/spend gap is fixed now.**`

**Correction:** the heading gains `— **closed 2026-12-06**`; the "what would
close it" paragraph becomes a dated closure naming D-5 and both lines. The one
sentence in it that is still true — an approval stands for ten minutes
(`web/src/api/paths.ts:526`), so the run must start inside that window — is
kept, restated as a constraint rather than pending work. The stale instruction
that the implementing session should not offer the option in the settings panel is removed
because the option now completes.

## 3. ui-spec §7.9 second bullet — the left column's structure is the outline

**What the document said:** *"the structure is the paragraph numbers (§7.1)"*,
which was true before §7.1 closed and is not true now.

**Measured:** `src/labcairn/material/ooxml.py` returns `heading_level` per
paragraph and `web/src/views/ReviewDeskView.tsx` draws an `OutlineBlock` above
the opinion list; a manuscript with no headings gets no outline, so the
paragraph numbers remain the fallback.

**Correction:** the bullet says the structure is the manuscript's headings when
the wire carries them, and the paragraph numbers when it does not.

## 4. The gap table's §7 — eleven rows, every verdict brought to the tree

**What the document said:** seven rows (7.1, 7.2, 7.3, 7.4, 7.8, 7.10, 7.11)
where the ui-spec numbers eleven.

**Measured against the tree, each row:**

| Gap | Verdict | What was measured |
|---|---|---|
| 7.1 | closed | `heading_level` on `ReviewParagraph` (`web/src/api/generated.ts:804`), read in `ooxml.py`, drawn as an outline; closed by `466b826f` |
| 7.2 | closed | already carried; `062468a8` |
| 7.3 | closed | `opinionParagraphInView` at `web/src/views/reviewContract.ts:238` |
| 7.4 | closed | already carried; `shell/src/manuscript-import.mjs`, `76a8f8f8` |
| 7.5 | closed (added) | §1 above; `e5a4e3ec` |
| 7.6 | closed (added) | `web/src/app/MultiSourceWorkspace.tsx` and `web/src/app/router.ts:55` (`LEARNING_VIEWS`); `2027653a` |
| 7.7 | measured (added) | `docs/acceptance/review-routes-live-answers-2026-12-06.md` records every status and what each screen drew |
| 7.8 | ~~open (measured)~~ **closed 2026-12-07** | Overtaken by `48180618`, merged after this record was written: the loop asks for a `GROUNDS:` line, stores the parsed reason and draws it; `ReviewOpinion`'s suggestion carries `grounds` (`web/src/api/generated.ts:883`) |
| 7.9 | decided (added) | the owner ruled the plan's §3.1 sentence a requirement; the inline verdict control is in `ReviewDeskView.tsx` (`11190055`) |
| 7.10 | **decided 2026-12-07** | **Corrected 2026-12-07:** the template is no longer English — `b955a9f6` writes it in the interface's language (`src/labcairn/application/model_suggestions.py:601`). **The owner decided on 2026-12-07 that the stand-in stays as it is**, labelled, and is revisited after the first trial (execution plan D-4). The row is closed with no change to the code |
| 7.11 | closed | §2 above; D-5 |

**Correction:** the four missing rows are added, and the seven existing rows
carry a dated closure or a measured note. Two further sentences that asserted a
closed gap were brought to the same state: §5's layer table said the
authorisation hand-off "needs what §7.11 names" (it is done), and §8 said the
multi-source line is not placed in the first release's navigation (it is placed
as its own workspace since `2027653a`).

**Two rows were overtaken while this record waited to merge.** This record was
written against `f59ec285`; the suggestion loop's own branch landed three
commits on the same base and was merged after it. Rows 7.8 and 7.10 above were
re-read against that merged tree: **7.8 is closed** (`48180618` — the grounds
contract, storage, wire and desk), and **7.10's English-template fact is no
longer true** (`b955a9f6` writes the placeholder in the interface's language).
Both documents were corrected in the merge that carried this record, and the
measurement is the merged tree rather than `f59ec285`. The record keeps its
original reading and states the later one beside it, because a record that
quietly rewrites its own measurement is a record nobody can date.

## 5. Witnesses

Run at `f59ec285` with the changes in the working tree:

```
pytest tests/test_status_consistency.py tests/test_chinese_totals_pin.py tests/test_no_reference_leakage.py
926 passed
```

`tests/test_status_consistency.py` holds every `**Anchors:** N` pointer to the
words it quotes. The ui-spec now carries **31** anchored pointers (it declared
30) because the closures added five, and the declaration was moved to match the
measurement. The Han totals are unchanged — `docs/design/ui-spec-2026-12-05.md`
1118 and `docs/design/ui-gap-table-2026-12-05.md` 121, re-measured with
`scripts/cjk_ceilings.py --totals` after the edits.
