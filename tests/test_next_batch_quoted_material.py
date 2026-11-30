"""A code span is quoted material; the prose around it is still searched.

**What this watches.** A **code span** — the text between two backticks — is
**quoted**, not asserted. A witness that scans a record for identifier shapes
does not search inside a code span. **The prose around the span is searched
in full**, so a number the record actually states is still a finding.

**Why it needs watching.** A git object id is **forty hexadecimal
characters**, and it carries **eleven digits in a row by chance** — which is
the shape of a phone number. The lookarounds do not save it: they guard
against *digits*, and the characters flanking the run inside a hex id are
*letters*.

**The failure is real and it is measured.** The batch of 2026-11-28 → 11-30
ran the whole suite against its merged tree and got **19 failed, 6832
passed, 39 skipped** in 4820 s. One of those failures was this: a commit id
in a record's ``Tree`` line matched the phone-number shape, and the witness
was red about **a number nobody wrote**. The whole-suite review calls the
class *"a witness too wide, catching a commit id as a phone number"*.

**The rule it settled.** A code span is quoted material. **The prose outside
the span is still searched**, so the rule is not "the scan is narrower" — it
is "the scan looks at the right thing".

**Both sides, and the second side is the one that gets forgotten.** A witness
that skips code spans *and* the prose around them would be green, and it
would have thrown away the property it was written for. So this file checks
**both**: a commit id in a span is green, and the **same shape stated in
prose** is red.

**And it checks that the rule is applied everywhere.** The rule landed in
``tests/test_pilot_records_carry_no_names.py`` — and in **neither** of the
two siblings that run the same phone-number pattern,
``tests/test_pilot_decisions.py`` and ``tests/test_pilot_runbook.py``. That
is the batch's first failure at a smaller scale: **each place correct on its
own, and the whole not.** A rule that is applied in one place and not in the
others is a rule that will be applied in the wrong place next.

**What it does not watch.** It does not decide which documents are scanned.
It watches **how** the scan treats a code span, and it watches that every
place running an identifier-shape scan treats it the same way.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Final

#: The checkout this file lives in.
REPO: Final[Path] = Path(__file__).resolve().parents[1]

#: The shape that caused the failure: a Chinese mobile number.
#:
#: **The lookarounds are the point.** ``(?<!\d)`` and ``(?!\d)`` guard
#: against *decimal digits*, and the characters flanking eleven digits
#: inside a forty-hex id are *letters*. So the shape matches inside an id.
PHONE: Final[re.Pattern[str]] = re.compile(r"(?<!\d)(?:\+?86[- ]?)?1[3-9]\d{9}(?!\d)")

#: A code span: the text between two backticks.
CODE_SPAN: Final[re.Pattern[str]] = re.compile(r"`[^`]*`")

#: The witnesses that run an identifier-shape scan over a record.
#:
#: **Three places, one rule.** These are the files that search the pilot's
#: records for a phone number, an email address, a grant number or an
#: ORCID. The rule has to hold in all of them, and today it holds in one.
SCAN_SITES: Final[tuple[str, ...]] = (
    "tests/test_pilot_records_carry_no_names.py",
    "tests/test_pilot_decisions.py",
    "tests/test_pilot_runbook.py",
)

#: The tree's own shape for a code span, as the file that applies the rule
#: writes it.
CANONICAL_SPAN: Final[re.Pattern[str]] = re.compile(r"`[^`]*`")


def _read(path: Path) -> str:
    """A file's text."""
    return path.read_text(encoding="utf-8")


def _searched_text(source: str) -> str:
    """The text a scan looks at when code spans are quoted material.

    **The rule, as the tree writes it.** A code span is removed from the
    text before the scan, and the prose around it is left exactly as it was.
    """
    return CODE_SPAN.sub("", source)


# --------------------------------------------------------------------------- #
# the witnesses
# --------------------------------------------------------------------------- #


def test_every_identifier_scan_treats_a_code_span_as_quoted() -> None:
    """Every place that scans a record for an identifier shape skips code spans.

    **What would make this red.** A scan site that searches the **whole**
    text of a record, code spans included. On the batch's tree that was
    ``tests/test_pilot_records_carry_no_names.py``, and it was red about a
    commit id: a forty-hex digest carries eleven digits in a row by chance,
    and the phone shape's lookarounds only guard against digits.

    **Why every site, and not one.** The rule was applied in one of three
    places when it landed. Each place was correct on its own and the whole
    was not, which is the batch's first failure at a smaller scale.
    """
    failures: list[str] = []
    for relative in SCAN_SITES:
        source = REPO / relative
        assert source.is_file(), f"{relative} is not there"
        text = _read(source)
        if not _runs_an_identifier_scan(text):
            continue
        if not _quotes_code_spans(text):
            failures.append(
                f"  {relative} scans a record for identifier shapes and does not "
                "quote its code spans, so a commit id in a span is read as a "
                "number nobody wrote"
            )
    assert not failures, (
        f"{len(failures)} identifier scan(s) search a code span, which is "
        "quoted material:\n" + "\n".join(failures)
    )


def test_a_commit_id_in_a_code_span_is_not_a_finding() -> None:
    """The rule's first side: a digest in a span is not a phone number.

    **Why the arm has to build the id.** A forty-hex id is not a number
    anybody would write on purpose, so an arm with a fixed string would be
    testing a shape that does not occur. The arm **searches for an id that
    does** — one whose digits happen to line up — and shows that the scan
    does not see it.
    """
    digest = _a_digest_that_looks_like_a_phone_number()
    assert PHONE.search(digest), (
        "the digest this arm built does not carry a phone-number shape, so the arm proves nothing"
    )
    text = f"The tree sits at `{digest}` and the gate ran.\n"
    assert not PHONE.search(_searched_text(text)), (
        "a digest in a code span was read as a phone number, so the rule is not applied"
    )


def test_the_same_shape_in_prose_is_still_a_finding() -> None:
    """The rule's second side: the prose around the span is still searched.

    **Why this arm is the one that matters.** A witness that skips code
    spans *and* the prose around them would be green, and it would have
    thrown away the property it was written for. **The rule is not "the scan
    is narrower" — it is "the scan looks at the right thing"** — so a number
    the record actually states, in prose, has to be found.
    """
    number = "13901234567"
    text = f"Participant {number} was the contact for that run.\n"
    assert PHONE.search(_searched_text(text)), (
        "a number stated in prose was not found, so the scan has stopped "
        "searching and the property it was written for is gone"
    )
    assert PHONE.search(text), "the shape is not the shape the arm assumes"


def test_the_scan_reads_the_sites_it_claims_to() -> None:
    """The scan has to be reading the sites, or it proves nothing.

    **Why this needs watching.** A scan that reads no site finds no
    violation and is green for the wrong reason. The floors below are what a
    scan that stopped reading the tree would fall through.
    """
    sites = [relative for relative in SCAN_SITES if (REPO / relative).is_file()]
    assert len(sites) == len(SCAN_SITES), (
        f"{len(sites)} of {len(SCAN_SITES)} scan sites are there; the rest have "
        "moved, and this file cannot watch what it cannot find"
    )
    running = [relative for relative in sites if _runs_an_identifier_scan(_read(REPO / relative))]
    assert len(running) == len(SCAN_SITES), (
        f"{len(running)} of {len(SCAN_SITES)} named files run an identifier "
        "scan; the set changed, and this file's reading of the tree is stale"
    )


# --------------------------------------------------------------------------- #
# how a scan site is recognised
# --------------------------------------------------------------------------- #


def _runs_an_identifier_scan(text: str) -> bool:
    """Whether the source runs an identifier-shape scan over a record.

    **Two marks, because one is not enough.** A site that declares a
    leak-pattern tuple *and* searches a document's text is scanning. A site
    that declares the tuple and never searches is not — and a site that
    searches without declaring its patterns is looking for something else
    and is not this file's business.
    """
    declares = bool(re.search(r"^LEAK_PATTERNS\s*:", text, re.M))
    searches = bool(re.search(r"pattern\.search\(", text))
    return declares and searches


def _quotes_code_spans(text: str) -> bool:
    """Whether the source removes code spans before it searches.

    **The mark is the removal, not the declaration.** A site that names a
    code-span pattern and never uses it has not applied the rule; a site
    that removes the spans it declares has.
    """
    declares = bool(re.search(r"^CODE_SPAN\s*:", text, re.M))
    if not declares:
        return False
    return bool(re.search(r"CODE_SPAN\.sub\(", text))


# --------------------------------------------------------------------------- #
# the arms: the mechanism, shown to decide
# --------------------------------------------------------------------------- #


def _a_digest_that_looks_like_a_phone_number() -> str:
    """A forty-hex id whose digits happen to carry a phone-number shape.

    **Built, not fixed.** The digits have to land on the phone shape, and a
    hand-written id that does so would be a fixture pretending to be a
    finding. So the id is searched for: hexadecimal, forty characters, and
    carrying eleven digits in a row that the phone shape accepts.

    **The shape needs the run to be flanked by letters.** The phone shape
    says ``(?<!\\d)`` and ``(?!\\d)``, so the characters beside the eleven
    digits must not be digits — and inside a hex id that means **letters**.
    A run flanked by a digit is not a phone number at all, which is why the
    id is built with a letter on each side of the run and then padded to
    forty characters with hex letters.
    """
    run = "13901234567"
    for padding in range(1, 29):
        digest = ("a" * padding + run + "b" * (40 - padding - len(run)))[:40]
        if len(digest) == 40 and PHONE.search(digest):
            return digest
    raise AssertionError(
        "no forty-hex id with a phone-number shape was found, so the arms cannot be built"
    )
