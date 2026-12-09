# LC-P4-PILOT - the desensitisation checklist, re-run against the annotated derivative

**Ticket:** LC-P4-PILOT (G2-3, the material the run sent).
**Date:** 2026-12-09.
**Tree:** `63c9f3b0` (`main`).
**Status:** measured, local evidence only. No request was sent and no CI run
was started.

**What this closes.** The G2-3 record's §11 item 4 (§5 of that record): the
checklist had been run against the registered copy, and the run sent the
annotated derivative. This record holds the checklist's readings against
the derivative. It carries counts, booleans and digests only - no sentence
of the manuscript and no comment body, which is what the tool itself
guarantees.

## What was measured

| | value |
|---|---|
| copy | `E:/labcairn-local/g2-3-2026-12-08/pilot-paper-002-annotated.docx` |
| copy sha256, re-measured before this run | `73f9311b710a79d66ce4235e3173a79762d512e558c246335e0da86561c9d18a` |
| original | the advisor's copy, located by its recorded digest `a7a38132…` under `advisor-sample/`; this record names no file name for it |
| registration read | `docs/pilot/registrations/pilot-paper-002.json` |
| tool | `scripts/pilot_desensitisation_check.py`, `TOOL_VERSION` 1 |

The command, with the advisor's path held as a placeholder:

```
python scripts/pilot_desensitisation_check.py \
    --copy E:/labcairn-local/g2-3-2026-12-08/pilot-paper-002-annotated.docx \
    --original <the advisor's copy, located by digest a7a38132…> \
    --material-id pilot-paper-002 \
    --registration docs/pilot/registrations/pilot-paper-002.json
```

The copy's digest was re-measured before the run and equals the digest the
G2-3 record names as the file the real request sent; the tool read that file
and the original, not a copy of either.

## The verdicts

**11 pass, 3 fail, 7 undecided.**

### The three fails

| item | verdict | the fact it read |
|---|---|---|
| A-7 Embedded identifiers | **fail** | `file_name_carries_the_material_id = False` - the copy is `…-annotated.docx`, and the registered material's file name is `pilot-paper-002.docx` |
| B-1 Advisor annotations | **fail** | `comment_count_copy = 5`, `comment_count_original = 0` - the annotation layer does not exist in the original |
| D-4 Fingerprint | **fail** | `copy_sha256_matches_the_record = False`; the registration records `04cc31be…`, the copy is `73f9311b…` |

### The seven undecided

A-1 author names, A-2 affiliations and addresses, A-3 project and funding
identifiers, A-4 table and figure numbering, A-6 contact and identity
metadata - each is decided by a person reading the document, and the tool
says so on the item. D-6 is the owner's signature: the signed result
applies to `04cc31be…`, and `result_applies_to_this_copy = False`.

### The eleven passes

| item | the fact it read |
|---|---|
| A-5 Headers and footers | `header_footer_parts = 0`; no original identity value in header or footer |
| B-2 Revision marks | 96 insertions and 17 deletions in the copy, as in the original |
| B-3 Heading outline | equal |
| C-1 Comment text is readable | `comment_count_copy = 5`, `comment_text_characters_copy = 146` |
| C-2 Markup authors are role labels | 2 revision author names and 1 comment author name; all are role labels; both fields replaced |
| C-3 Revision text is readable | `revision_text_characters_copy = 1144` |
| C-4 Comment anchors are intact | 5 of 5 comments anchored |
| D-1 Material id | matches |
| D-2 The authorisation | the grant's scope covers the copy's path |
| D-3 Metadata | 6 of 6 expected fields present |
| D-5 Storage | relative path under the named root |

## What it says

**The authorisation covers the pointer, not these bytes.** That sentence
was the G2-3 record's reading of §5; the checklist now measures it: the
annotation layer is foreign to the original (B-1), the file name is not the
registered material's (A-7), and the digest is not the registered digest
(D-4). D-6 adds that the owner's signed checklist result, which is what
authorises the registered copy, does not apply to this one.

**What closing item 4 now means.** The derivative cannot inherit the
registered copy's result; a copy that carries the five comments has a
different digest by construction, so "import the comments into a copy whose
digest the registration records" and "register the derivative" are the same
act: a new registration, with its own digest, its own checklist readings
(this record's, if its copy is unchanged), and the owner's signature on the
person items. That signature is the owner's act; this record does not
substitute for it.

**One more measured fact, not interpreted.** The authorised root also holds
a `pilot-paper-002-annotated.docx` at sha256 `839e8141…` - neither the
registered digest nor the digest the run sent. This record does not say
what produced it.

## What was registered and signed (2026-12-09, after the readings above)

The owner directed that the derivative be registered and the result signed.
The acts, and what they mean:

- **The bytes were placed in the authorised root** as
  `pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx`;
  its sha256 was re-measured after the copy and is
  `73f9311b710a79d66ce4235e3173a79762d512e558c246335e0da86561c9d18a`, the
  digest the real run sent. Nothing existing was overwritten.
- **The registration record is**
  `docs/pilot/registrations/pilot-paper-002-annotated-20261208.json`,
  material id `pilot-paper-002-annotated-20261208` — the file name carries
  the id, which is what A-7 reads. Created with
  `scripts/pilot_material_registration.py create`; every digest in it was
  measured at the moment it was written.
- **The heading outline is the registered copy's** `pilot-paper-002.outline.txt`
  (9 non-empty lines). That reuse is a measurement, not a carry: the
  derivative's visible text is **byte-identical** to the registered copy's
  (sha256 `b9cacece…`, 22,443 characters, 155 paragraphs each) and
  `word/styles.xml` is identical, so the outline describes the same
  headings. The outline file's digest is recorded in the registration.
- **The owner signed the checklist result on 2026-12-09** (operator
  `owner`), bound to the copy's digest. Of the twenty signed items,
  **nineteen are recorded `pass` and B-1 is recorded `fail`** — the count
  mismatch is signed over as measured, not asserted away. A-1, A-2, A-3,
  A-4, A-6 and B-4 are the person items; the signature is the owner's
  reading of them.
- **What the signature means.** The registration names the bytes the run
  sent, its digest, and the authorisation whose scope covers its path. It
  is **not an all-pass signature**: the checklist's own description of a
  valid signature is every item `pass`, so this registration does not by
  itself clear the import gate. Closing B-1 needs an instrument decision
  (a checklist for annotated derivatives, or a copy whose comment layer
  the checklist admits) — the owner's, not this record's.

The check tool's final read of the signed registration:
**14 pass, 1 fail (B-1), 6 undecided** (the person items its reader still
leaves to a person, and D-6 now reads `pass`).

## What this does not claim

- **No request was sent.** This is a checklist reading, not a run; it does
  not measure the provider, the ceiling, or the route.
- **The person items were not judged by the tool.** A-1, A-2, A-3, A-4,
  A-6 and B-4 are the owner's signature; the tool still reports them as
  undecided, which is what it is for.
- **B-1 is not resolved.** The signature records it as `fail`; whether the
  comment layer is admissible is a checklist question, not a signing one.
- **No material prose is recorded here.** The tool prints counts, booleans
  and digests; this record repeats those and nothing else.
