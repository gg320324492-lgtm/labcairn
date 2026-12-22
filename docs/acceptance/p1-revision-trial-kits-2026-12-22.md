# P1 revision-quality trial: blind rating kits and degraded-arm witness (2026-12-22)

**Date:** 2026-12-22.
**Type:** a kit-preparation record for the frozen P1 revision-quality trial
protocol, `docs/acceptance/p1-revision-trial-protocol-2026-12-18.md`.
**Status:** the blind kits, the unblinding map and the degraded-arm witness
sheet are built outside the repository from the 2026-12-22 apply round.
**No rating has been collected, no rater has been named, and no trial claim
is made here.** No manuscript or reviewer-comment text is in this record or
anywhere in the tree.

## 1. State the kits were built from

The apply round re-ran on 2026-12-22 against release `70d1a47a` for the
frozen trial paper of protocol §2.

| item | value |
|---|---|
| organization | `org_33b81fc37be7034a0d3478b3` |
| project | `proj-batch11-p1` |
| input version (frozen) | `ver-batch11-p1-d03` |
| output version | `pv-01a29b52-b725-7e` |
| version edge | `ve-01a29b52-b726-72` |
| baseline source | `src-801c3ccf626b2e1b`, sha256 `9154e56c5fe47da151fdb636b3cc4f8170965a8ccdbca94f292390254607652d` |
| product output source | `src-c152ac40c4c5b002`, sha256 `37a339b1d90ec5124e30d62ed0885c7aa12d6c6aaa2e72a8319d15ec905b4cb4` |
| marked receipt | `01a29b52-ae88-7b88-8577-2905aed784e5`, sha256 `37a339b1d90ec5124e30d62ed0885c7aa12d6c6aaa2e72a8319d15ec905b4cb4` |
| clean receipt | `01a29b52-b5d1-7e05-aea1-b553cdf0078c`, sha256 `f81e08c7b8ec3ad398e40e8a4c825da1b7893f42b6d5a0fe48bbc1a2478e8c20` |
| binding dossier artifact | `01a29b52-b740-7adc-924c-5f39e8c9ebb4`, file sha256 `bdf3c9ec2a5dd82dc9c71f802b1f6847a9ae3d651831edfd42d05f6a54ba8b7a` |

Both arms' accepted views have 202 paragraphs and identical heading levels;
the marked and clean output drafts have identical accepted views (202
paragraphs). The accepted-view text digests (sha256 over the paragraph
texts) are:

| view | text sha256 |
|---|---|
| baseline (`ver-batch11-p1-d03`) | `ada18df231df76634eb48e7315ff97a2f949749785c96d6dbcfab60eb79a4d79` |
| product (`pv-01a29b52-b725-7e`) | `9d1ff8f1680d38bbf368562745e9d0dc30c890d5ecddc85d964d805afb254b64` |
| degraded witness | `11875e507e992c59357d6cf1b1689fc19eacc8c00cbc0a890c2a16149e27d3f8` |

The frozen comment list is the 4 feedback events on `ver-batch11-p1-d03`:
`fb-01002413bb1ea678`, `fb-35231271fa4a4bfa`, `fb-abef8e73af5145bf`,
`fb-f7d83a7b4622a89d`.

## 2. The kits

| item | value |
|---|---|
| kit id | `p1-kit-2026-12-22` |
| rater slots | `rater-a`, `rater-b` (two sheets each: one per arm) |
| additional single-sheet slot | `rater-c` |
| sheet count | 5 (4 rater sheets + 1 witness sheet) |
| comments per sheet | 4 |
| paragraphs per sheet | 202 |
| ratings pre-filled | none (all five ratings are null) |

Each sheet carries exactly one draft (the manuscript's accepted view with
paragraph numbers and heading levels) and the fixed 4-comment list, the
five-dimension rubric of protocol §4, and a blank five-key ratings mapping:
four 1-5 ordinal dimensions and one non-negative integer count for
`absence_of_new_defects`. Sheet and item ids are opaque tokens; no arm name
is on a sheet, and the two rater sheets are assigned to arms independently
per rater slot.

| slot | sheet id | item id |
|---|---|---|
| `rater-a` | `p1s-7ee1c822a285` | `p1i-f4ca5889bc55` |
| `rater-a` | `p1s-f4cf3523aeca` | `p1i-509e909d2de0` |
| `rater-b` | `p1s-365889b50ba5` | `p1i-066d5e2a3e53` |
| `rater-b` | `p1s-a10c4d5bf583` | `p1i-ab676512bbd3` |

The fifth sheet is the additional single-sheet slot. The arm assignment of
all five sheets, including which sheet is the degraded-arm witness, is
recorded only in the withheld unblinding map.

## 3. The unblinding map, kept apart

The unblinding map is `E:/labcairn-local/p1-revision-trial/kits/p1-kit-2026-12-22/withheld/unblinding.json`
(sha256 `77780dafc11a207ed8f241998cedfaadd6cbae34ddbc196e9b2ae59f1f61fe74`),
beside the sheets but in the `withheld` subdirectory. It maps each item id
and each sheet id to one arm (`baseline`, `product`, `degraded`) and records
the provenance digests above. The sheet files themselves hash to:

| sheet file (under the kit directory) | sha256 |
|---|---|
| `sheets/rater-a/p1s-7ee1c822a285.sheet.json` | `fe58e1f649b8ab74e6c2e794904c5d6c9322f02a044a55d0c23a2a2df0a5fe8e` |
| `sheets/rater-a/p1s-f4cf3523aeca.sheet.json` | `0bcb870ad0949a8491d9a5c1862028c954611b9f7ea23f3e22a11db132d86fe6` |
| `sheets/rater-b/p1s-365889b50ba5.sheet.json` | `769a7b67959e5594564f477b8ad7a5ee7c0546e21c37417d7e7efabaa0097fe5` |
| `sheets/rater-b/p1s-a10c4d5bf583.sheet.json` | `094f3d3f2ec93d0e772ae49764979a8a29a269be5bef7ea38b275705adca9289` |
| `sheets/rater-c/p1s-ad69679a8f78.sheet.json` | `949ebf525e3e25933d68312c720543ee3014c5567b9cf4e3c39e96f5d1ffd1fe` |

## 4. The degraded-arm witness

One sheet of the kit is the degraded-arm witness sheet: it is built from the
baseline accepted view with exactly one deliberately planted defect — **one
citation replaced by an invented citation (author and year altered,
future-dated)**. Exactly one paragraph differs from the baseline (paragraph
170, 1-based; 0-based index 169), and exactly one citation occurrence is
changed. That sheet carries the same blank ratings as the other sheets — its
new-defect count is **not** pre-filled — and the rater's count must come out
non-zero or the trial is void under protocol §5.

## 5. Reused machinery and the misfit

The kit keeps the `tests/evaluation/blind_sheet.py` shape and reuses
`BlindSheet`, `BlindSheetItem`, `unblind` and `ARM_KEY_VARIANTS` from that
module: opaque item ids, exactly one arm key only after prescription, firm
refusal of an arm key and of unknown arms. `load_blind_sheet` itself does
**not** fit this trial: its `DIMENSIONS` are fixed to the LC-P2-14 binary
dimensions and its `RATING_LABELS` to `yes`/`no`/`unknown`, while protocol
§4 rates four 1-5 ordinal dimensions and one integer count. The P1 loader
(`load_p1_sheet`) lives beside the builder outside the tree, with 9
self-tests that passed before the real sheets were built; it calls the
repository's `unblind` for the map check and refuses an unfilled sheet.

## 6. Where the files live

Everything material lives outside the repository:

- kit directory: `E:/labcairn-local/p1-revision-trial/kits/p1-kit-2026-12-22`
- rater sheets: `E:/labcairn-local/p1-revision-trial/kits/p1-kit-2026-12-22/sheets`
- withheld map and manifest: `E:/labcairn-local/p1-revision-trial/kits/p1-kit-2026-12-22/withheld`
- builder and its self-tests: `E:/labcairn-local/p1-revision-trial/build_p1_kit.py`
  and `E:/labcairn-local/p1-revision-trial/test_build_p1_kit.py`
- source bytes and metadata: `E:/labcairn-local/p1-revision-trial/sources`
  and `E:/labcairn-local/p1-revision-trial/metadata`

The hosted store was read read-only and nothing was written to
`/srv/labcairn/hosted`.
