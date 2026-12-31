# The interface no longer narrates where the service runs or what stays on the machine

**Ticket:** LC-P4-PILOT (the workbench's interface copy, after the owner's
decision that the product will support networking).
**Date:** 2026-12-10.
**Tree:** branch `claude/frosty-ishizaka-6499fb`, over `ff48ead0`, which was
the local `main` head when the worktree was cut. The workbench the
screenshots exercise is built from this tree's `web/dist`.
**Status:** measured, local evidence only. No push, no pull request, no CI
run.

## 1. What was decided, and by whom

The owner decided that the product will support networking: a hosted domain
and a server will come later. The interface's objective descriptions about
what stays local are therefore no longer wanted in the user-facing UI:
sentences about a session token being kept in the page's memory, about keys
never leaving the machine, about the page talking only to the local
service, about no remote fonts or scripts.

**Functional status stays.** Connected, the service not answering, the
service refusing an operation and the external model being unavailable are
states a reader acts on, and they are kept; the explanatory copy about
locality and key handling is what went.

This record carries no Han, so every Chinese string in it is given as an
English rendering.

## 2. The audit

**How it was read.** Every string in `TEXT`, `PANELS` and `PANELS_EN`
(`web/src/app/strings.ts`), the page title, and the non-test sources under
`web/src` were searched for the words such sentences are made of: local,
this machine, sends nothing out, redacted, session token, memory, key,
remote, and the English word `local`. The same search was then run over
the built bundle.

### 2.1 Descriptive copy: removed or trimmed

| String key | Drawn by | What it said | Decision |
| --- | --- | --- | --- |
| `TEXT.frame.sessionToken` | `Workbench.tsx`, the record sheet's footer | The session token is kept only in this page's memory and is sent as a request header. It is not in the URL, not in the DOM and not in any log. | Descriptive. Removed, with the paragraph that drew it. |
| `TEXT.frame.sessionTokenPath` | the same footer | The service wrote it to {path} (the token file's path on disk). | Descriptive. Removed. |
| `TEXT.frame.localOnly` | the same footer | This page talks only to the local service, and loads no remote fonts, remote scripts or analytics. | Descriptive. Removed. |
| `TEXT.settings.source.note` | `SettingsPopover.tsx`, under the suggestion-source row | External model: after per-item approval, the redacted fragment of each locatable opinion is sent to the authorised model; this-machine stand-in: calls no model, sends nothing out, only appends an opinion after the source text. | Descriptive. Removed. Nothing replaced it. |
| `TEXT.review.loopNote`, sentences 2 and 3 | `ReviewDeskView.tsx`, the suggestion loop panel | The stand-in answers on this machine and sends nothing out; the external model receives the redacted fragment of each opinion and needs the workspace's authorisation record. | Descriptive. Trimmed to the first sentence, which says what the control does. |
| `TEXT.review.loopModePlaceholder` | the same panel, radio label | The stand-in's name, followed by "calls no model, sends nothing out". | Descriptive parenthetical. Trimmed to the mode's name. |
| `TEXT.review.loopNoProvider` | the same panel | The external model is unavailable for now: the workspace's authorisation record (the provider and model the external model would use) was not handed to this page. An approval request with no provider asks about something that does not exist. | Functional state with a descriptive reason. Reworded to the state alone: the external model is unavailable for now. |
| `TEXT.settings.source.unavailable` | `SettingsPopover.tsx` | This workspace has authorised no external model. | Functional state with a descriptive reason. Reworded to the same state alone. |
| `<title>` in `web/index.html` | the window title | LabCairn - the local research workbench. | Descriptive. "local" dropped: LabCairn - the research workbench. |

### 2.2 Functional copy that carried the word "local": kept, neutralised

| String key | Drawn by | What it said | Decision |
| --- | --- | --- | --- |
| `TEXT.frame.serviceUnanswered` | `TopBar.tsx` (the switcher, when the task list fails) and `Workbench.tsx` (the frame notice) | The local service did not answer: | Functional. Kept; "local service" became "service". |
| `TEXT.import.steps.parse.does`, `TEXT.import.steps.locate.does`, `TEXT.import.state.service`, `TEXT.import.serviceSteps`, `TEXT.import.fileReasons['too-large']` | `ImportView.tsx` | The local service reads the paragraphs and comments; places each comment; does these two steps; cannot read a larger file. | Functional. Kept; "local service" became "service". |
| `TEXT.manuscripts.sampleNote.reading`, `.roundNamed`, `.noRound`, `.roundUnread` | `ManuscriptListView.tsx` | The data-source note: reading the local service; the local service named a round; the local service answered with no round; no round was read from the local service. | Functional. Kept; "local service" became "service". |
| `TEXT.review.dataSource.live`, `.namedButSample`, `.sample` | `ReviewDeskView.tsx` | The data-source note: live data read from the local service's `/review` route; the local service named a round but its route did not answer; the local service's `/review` route did not answer. | Functional. Kept; "local service" became "service". |
| `TEXT.apply.dataSource.live`, `.namedButSample`, `.sample` | `DeliveryCenterView.tsx` | The same note on the apply screen. | Functional. Kept; "local service" became "service". |
| `PANELS.artefacts.note` and `PANELS_EN.artefacts.note` | `ArtefactsView.tsx` (record sheet; English second layer) | The preview is the artefact's own bytes, served by the local service. | Functional. Kept; "local service" became "service" in both tables. |

### 2.3 Kept as it was

| String key | Drawn by | What it says | Why it stays |
| --- | --- | --- | --- |
| `TEXT.frame.serviceRefused` | `Workbench.tsx`, the frame notice | The service refused this operation: | Functional state. |
| `TEXT.frame.readAgain` | `Workbench.tsx`, the record sheet's footer | The events panel reads the service's event stream and says what state the connection is in; the rest of the page shows the task state the service answered with, and reads again when it changes. | Functional: how the sheet's panels are live. It is now the footer's only paragraph. |
| `TEXT.review.loopNote`, sentence 1 | the suggestion loop panel | Generate rewrite suggestions for this round's pending opinions. | Functional: what the control does. |
| `TEXT.review.loopModeExternal` | the loop panel's radio label | The external model (authorised, approved item by item). | A label about the approval flow, not about locality. |
| The stand-in's name: `TEXT.settings.source.placeholder`, `TEXT.review.sourcePlaceholder`, `TEXT.review.loopUsePlaceholder`, `TEXT.review.citesPlaceholder`, and the glossary entry that pairs it with "Local placeholder" | the settings row, the loop panel, the suggestion tag, the glossary | The mode named "this-machine stand-in". | The name of a mode, not a description. Kept and flagged (section 7). |
| `TEXT.settings.english.note`, `TEXT.settings.notRemembered`, the motion sentences | `SettingsPopover.tsx` | What the English layer covers; the browser refused to remember the choice; which path decided the motion. | Functional. |
| `TEXT.import.bridgeAbsent` | `ImportView.tsx` | This page is not connected to the application shell and cannot open the file chooser. | Functional. |
| `PANELS.events.note`, `PANELS.versionSelect.note` | the record sheet | What the event stream carries; choosing a version changes what the page shows and writes nothing. | Functional. |
| `PANELS.proposals.selfReported` | `ProposalsView.tsx` | Self-reported: the product keeps no accounts and verifies no identity. | Not locality copy. Kept and flagged (section 7). |

## 3. What was not changed

- **The service's Python code.** Nothing under `src/` was touched.
- **How the session token is handled.** The client still holds it in memory
  and sends it as a header. Only the sentences about it are gone.
  `useWorkbench` still reads the token's path; nothing draws the answer now
  (section 7).
- **What the page loads.** No remote assets; the build is unchanged in that
  respect.
- **The Chinese-primary rule.** Every string a reader sees is still Chinese,
  and the English second layer still carries no Han.

## 4. The witnesses

| Witness | What it holds | Mutation applied | Measured |
| --- | --- | --- | --- |
| `strings.test.ts`, "say nothing about where the service runs or what leaves the machine" | No string in `TEXT`, `PANELS` or `PANELS_EN` carries any of: local, session token, key, memory, sends-nothing-out, remote, redacted, or the English word `local`. | `frame.localOnly` put back in the table; then the word "local" restored to the unanswered notice. | killed; killed |
| `strings.test.ts`, "name the product in the page title without saying where it runs" | The page title starts with LabCairn and does not say local. | "local" put back in the title. | killed |
| `App.test.tsx`, "does not say where its session token lives" | The record sheet's footer draws the live-read note, and nothing about the token, locality or remote assets. | A paragraph about the token added to the footer. | killed |
| `SettingsPopover.test.tsx`, "names the source and does not say what leaves the machine" | No note in the popover says what is sent out, what is redacted, or that anything is local. | The sentence added back under the source row. | killed |
| `SettingsPopover.test.tsx`, "says the external model is unavailable, and not why" | The unavailable note names the state and not the authorisation. | (an assertion on the string; no mutation run) | green |

The mutation run: 5 of 5 killed, each file restored byte for byte
afterwards. The script is outside the repository at
`E:/labcairn-local/tmp/copy-cleanup-mutation/mutate.py`.
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

**The existing witnesses.** The whole web suite: 54 files, 618 tests, all
passing on the development machine (not a runner). `pnpm typecheck`,
`pnpm lint` and `pnpm format:check` are green.

## 5. The Han numbers, re-measured

Measured at the branch head with `scripts/cjk_ceilings.py --json`,
`--totals --json` and `--classify --json`, and re-pinned in the three
registries: `tests/cjk_run_classes.json`,
`tests/test_chinese_totals_pin.py` and `tests/test_no_reference_leakage.py`.
The class judgements are unchanged: every run keeps the class it had, and
the runs the new tests added are `product-vocabulary`, the class the other
runs in those files carry.

| File | Han total, before | after | Longest run, before | after | Runs, before | after |
| --- | --- | --- | --- | --- | --- | --- |
| `web/src/app/strings.ts` | 6109 | 5852 | 22 | 22 | 1039 | 1010 |
| `web/src/app/SettingsPopover.tsx` | 60 | 56 | 4 | 4 | 19 | 18 |
| `web/src/app/SettingsPopover.test.tsx` | 58 | 71 | 4 | 4 | 18 | 23 |
| `web/src/app/strings.test.ts` | 27 | 50 | 4 | 4 | 11 | 20 |
| `web/index.html` | 7 | 5 | 7 | 5 | 1 | 1 |
| `web/src/App.test.tsx` | not listed | 8 | not listed | 4 | 0 | 3 |

`web/src/App.test.tsx` carried no Han before this change, so it had no
entry in the ceilings table; it has one now, because the test that replaced
the old one names the words it refuses.

The three files' witnesses: `tests/test_chinese_run_classes.py`,
`tests/test_chinese_totals_pin.py` and `tests/test_no_reference_leakage.py`,
128 tests, all passing.

## 6. The screenshots

**How they were taken.** `web/dist` was built before the change and again
after it. Each build was served by this worktree's own service over a copy
of the walk workspace (`E:/labcairn-local/copy-cleanup-20261210-ws`, copied
from `E:/labcairn-local/packaged-walk-20261209/ws`; the original was not
written), and driven in headless Edge over the DevTools protocol at
1191x742 CSS px, 2x device pixels, in both themes.

**Where they are.** Outside the repository:
`E:/labcairn-local/design-review-20261209/copy-cleanup/shots/before/` and
`.../shots/after/`, 20 PNG files and a `manifest.json` in each. The driver
is `E:/labcairn-local/design-review-20261209/copy-cleanup/capture.mjs`.

**Han characters drawn on the page**, read from the DOM at capture:

| Screen | before | after |
| --- | --- | --- |
| manuscript list | 95 | 95 |
| record sheet | 322 | 243 |
| settings popover | 272 | 210 |
| review desk | 11877 | 11765 |
| import | 309 | 299 |

**The built bundle after the change** carries zero occurrences of the
locality words (local, session token, sends-nothing-out, redacted, remote,
memory) in `web/dist/assets/*.js` and `web/dist/index.html`.

## 7. What the owner should judge

1. **The stand-in's name still says "this machine".** It is the name of a
   mode (the vocabulary in `docs/design/ui-spec-2026-12-05.md` section 8),
   not a description, so it was kept. Renaming it would touch the spec's
   vocabulary, the glossary and several tests, and it is the only locality
   word left in the interface.
2. **The page title lost "local".** It now reads "LabCairn - the research
   workbench". A one-line revert if the title is meant to stay as it was.
3. **`PANELS.proposals.selfReported` says the product keeps no accounts and
   verifies no identity.** That is not locality copy, so it was kept; a
   hosted product with accounts would make it false.
4. **The reason the external model is unavailable is no longer shown.** The
   state is. A neutral reason would be a new sentence, and this cleanup was
   told not to add any.
5. **The session path read in `useWorkbench` now has no reader.** It was
   left in place: removing it would change the requests the page makes,
   which is beyond copy.
