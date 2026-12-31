# The delivery centre's four exports land on four distinct names

**Ticket:** LC-P4-PILOT (the delivery centre, after the 2026-12-09
re-test of the packaged export).
**Date:** 2026-12-09.
**Tree:** the branch head this record lands on, over `31e1ce8f`; the workbench
it exercises is built from that same tree.
**Status:** measured, local evidence only. No push, no pull request, no CI
run, no external model request.

## 1. The defect, as measured

The packaged app's 2026-12-09 export re-test
(`docs/acceptance/packaged-ui-2026-12-09.md`, section 5) captured the four
exports of the apply round at the page's Blob. Two of the four downloads
carried the name `published.bin`, the tail of the wire's `relative_path`:
the marked draft's receipt and the clean draft's receipt are both
`published.bin` files, bound under two different dossier directories. The
response table and the quality report carried `response-table.md` and
`quality-report.md` because the service renders them under those names. A
browser save kept the two drafts apart only by renaming the second; the
screen distinguished them only by their own labels.

The naming lived in one function: `deliverableFileName` in
`web/src/views/deliveryCenterClient.ts`, which returned the path's tail
alone.

## 2. Where the fix belongs

**In the web client's file-naming function, not in the wire.** The wire's
`relative_path` is the name the service bound the bytes under: the
drafts' receipts are genuinely `published.bin` files in their own
dossier directories, and renaming them in the wire would change what the
binding says rather than what the reader sees. The download name is the
presentation layer's own: it is the anchor's `download` attribute, and it
is the one place a reader actually meets the file. The witness can hold
the property there, against the wire's own four kinds, with no service
standing in the way.

The rule: **the name is the wire's kind, with only the tail's extension
kept.** The kind is one of the four the contract binds
(`marked`, `clean`, `response_table`, `quality_report`), so two of the
four can never land on one name; the extension comes from the tail alone
because it is the only thing the service knows about the bytes' own
shape. A tail with no extension keeps the kind and gives up the dot; a
path with no tail at all is the kind alone. The result for the measured
export:

| kind | old name | new name |
|---|---|---|
| `marked` | `published.bin` | `marked.bin` |
| `clean` | `published.bin` | `clean.bin` |
| `response_table` | `response-table.md` | `response_table.md` |
| `quality_report` | `quality-report.md` | `quality_report.md` |

Four, distinct, and each one says what its file is.

## 3. The witness, and its mutation check

`web/src/views/deliveryCenterClient.test.ts` (new) carries four tests,
built on the service's own shapes: two drafts sharing one tail, two
rendered documents with their own.

1. the service's four deliverables name four times, non-empty, distinct;
   the expected names are pinned above,
2. every kind of the contract, in order, on distinct tails,
3. a tail with no extension, a leading-dot tail and a missing tail all
   land on the kind alone,
4. the old rule re-spelled: the tail alone, shown to collide on the
   same export.

**Mutation check, measured 2026-12-09 on this tree.** `deliverableFileName`
was restored to the tail-only rule in place, and the witness ran under it:
**3 of the 4 tests failed** (tests 1, 2 and 3; test 4 re-spells the old
rule and so stays green by design, because it is a fact about the old
rule, not about the code). The view test
`web/src/views/DeliveryCenterView.test.tsx` pins the anchor's `download`
to `marked.docx` and so redds as well. The rule was then restored and
the witness went green again. The full web suite ran green around it:
54 files, 615 tests, local run on the dev machine.

## 4. The re-read of the export

The 2026-12-09 re-test's method, re-run against the fix. The walk
workspace was copied first, never the original:
`cp -a E:/labcairn-local/packaged-walk-20261209/ws
E:/labcairn-local/export-filenames-20261209-ws`. The workbench was the
tree's own build (`pnpm run build` in `web/`), served by the service's
`serve` command on port 59811 with that copy as its workspace. `#/apply`
was driven in a headless Edge over CDP: the apply button pressed, the
four export controls clicked, and the page's own Blob capture replaced
`URL.createObjectURL` and the anchor's append, so the bytes the page
would hand the browser were measured where the 2026-12-09 test measured
them.

| kind | download name | bytes | sha256 |
|---|---|---|---|
| `marked` | `marked.bin` | 12,433,956 | `13bf32eb0489470f4527cdc3387972f683be44440f3c047e8ca2dab661dfd3f5` |
| `clean` | `clean.bin` | 12,433,252 | `38eb1186986805773ed0c0c500966eb1e2438c7dbaf5d17ffdb30f9311d86e3e` |
| `response_table` | `response_table.md` | 2,671 | `8ca5426e6683443b047220411408332e8c0ccb00cc883b31e1645678a0609e7b` |
| `quality_report` | `quality_report.md` | 3,449 | `2eb572ead1c8ed09e6ba26d1b3212932c992bb192d6b625d5277e75aa436267e` |

**Four names, all distinct.** The two drafts' digests are
byte-identical to the digests the 2026-12-09 record measured for the
same round; the two markdown deliverables carry the 2026-12-09 record's
sizes with new digests, because this re-read applied the round again and
a fresh output version is what those documents are. The bytes did not
change under the fix: only the names the page gives them did.

## 5. The packaged app, rebuilt and re-read

The installer `E:/labcairn-local/dist/packaged-ui-20261209c` (354,706,957 B,
sha256 `a3bd36bc5fe9cb13f61fa8003d4c0f517a1bf6b39e11d07c3a94bfb724a3fba3`)
was installed silently into its own directory (3,082 files), launched on the
walk workspace copy, the round applied from the interface, and the four
export controls clicked with the same Blob-capturing probe the 2026-12-09
re-test used. The installer path was removed in the owner-approved 2026-12-31 cleanup.
The four download names:

| kind | download name | bytes | sha256 |
|---|---|---:|---|
| marked draft | `marked.bin` | 12,433,956 | `13bf32eb0489470f4527cdc3387972f683be44440f3c047e8ca2dab661dfd3f5` |
| clean draft | `clean.bin` | 12,433,252 | `38eb1186986805773ed0c0c500966eb1e2438c7dbaf5d17ffdb30f9311d86e3e` |
| response table | `response_table.md` | 2,671 | `cfa7f00628471ee028ed5f6add5ca6573de20df0258807e3f3a8c963b4c1062f` |
| quality report | `quality_report.md` | 3,449 | `ac7cb5cbcdb6dc7e1fd9ab55d348482eea0d62cd97693f603093b7a8f9bf18df` |

The two drafts' digests are the 2026-12-09 record's; the two Markdown
deliverables carry the record's sizes with new digests because the walk
applied the round again (a fresh output version). **The four names are
distinct, which is the property the fix is for.** The graceful quit left 0
processes and the service port closed.

## 6. What this does not claim

- **Not a wire change.** The service's export still names the drafts'
  receipts `published.bin` under their dossier directories; what changed
  is the name the browser save lands on.
- **Not an OS-save exercise.** The exports were captured at the page's
  Blob, as the 2026-12-09 re-test captured them; the save dialog was
  never opened.
- **The OS save was not exercised.** The fix was re-read twice — over the
  service's `serve` against the tree's `web/dist`, and in the rebuilt
  installer (section 5) — and both captured the page's Blob; the save
  dialog and the file written to disk were never opened.
- **Local measurement only.** The web suite's green is a dev-machine
  run; a runner has not said otherwise.
