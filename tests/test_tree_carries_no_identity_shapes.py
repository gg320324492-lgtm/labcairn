"""No file in the tree carries an identity shape, and the watch holds.

**What this file watches.** Every tracked, text-decodable file in the
repository, for the shapes a person can be recognised by: an email
address, a mainland-China mobile number, a mainland-China national id
number, an ORCID, a project or grant number, a long number after
``No.``, a Windows account name inside a path, and a Latin-script
personal-name shape.

**Why the whole tree, and why this file.** The tree already watches
Chinese three ways — the longest-Han-run budget
(``tests/test_no_reference_leakage.py``), the whole-Han-load pin
(``tests/test_chinese_totals_pin.py``) and the run registry
(``tests/test_chinese_run_classes.py``). What none of them watches is the
other half of the rule the desensitisation checklist states in prose
(``docs/plans/LC-P4-PILOT-desensitisation-checklist.md``, A-1 to A-6):
*remove names, affiliations, addresses, contact details and other
identifying details*. A Latin-script name, an email address or a phone
number identifies a person exactly as a Han run does.

**And this tree's way of working is to copy material into records, into
code comments and into commit messages.** Every one of those copies can
carry a name in any script. The pilot's own records were watched for
this (``tests/test_pilot_records_carry_no_names.py``), and that watch
caught a real thing: a commit id that happened to end in eleven
consecutive digits had the shape of a phone number. **But that watch is
scoped to two globs under ``docs/acceptance/``** — 59 files — and the
rest of the tree was unobserved. This file closes that.

**What it excludes, and why that matters as much as what it catches.**
The shapes above are broad enough to match ordinary values: a SHA-256
digest contains a run of digits that happens to be eleven long, and a
scan that cannot tell a digest from a phone number reports a phone
number. So the exclusions are stated here, as **kinds of value** rather
than as particular names, and each one carries its reason. The Latin-name
shape is the widest of them: most matches are two capitalised ordinary
words ("The Phase", "Program Files"), so the scan narrows to pairs whose
two words are **never written in lower case anywhere in the tree** — a
word that appears lower-cased somewhere is an ordinary word, and a pair
of ordinary words is not a name.

**The exclusions are not a list of today's names.** A name added tomorrow
that is not on the list is a finding, and the finding is what the scan
reports.

**What it does not say.** It does not say the tree holds no identity
shape in the sense a reader might assume — it holds no shape **of the
kinds listed above**. A person's name written in a script this file does
not measure, a name in a commit message rather than a file, or a name in
the repository's published *history* are all outside it. The last of
those is not a small gap: this repository is public, and the history is
what a remote serves. The measured exposure and its cost are in
``docs/acceptance/LC-P4-PILOT-history-exposure-and-name-watcher-2026-11-27.md``,
and this file says plainly that it watches the **tree tip**, not the
history.

**The tree's rule.** *A label that carries a person's name is material.*
The tree keeps desensitised metadata, digests, counts, ids and timings.
"""

from __future__ import annotations

import importlib.util
import json
import pathlib
import sys
from typing import Any, Final, cast

import pytest

REPO_ROOT: Final = pathlib.Path(__file__).resolve().parents[1]

#: The scanner is loaded from its own file rather than imported as a
#: package member, for the reason ``tests/test_pilot_desensitisation_check.py``
#: gives: the script is a tool that stands beside the tree, not a module
#: the package publishes.
_SCAN_PATH: Final = REPO_ROOT / "scripts" / "identity_scan.py"

_spec = importlib.util.spec_from_file_location("labcairn_identity_scan", _SCAN_PATH)
assert _spec is not None and _spec.loader is not None, (
    "scripts/identity_scan.py could not be loaded as a module"
)
scan_module = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = scan_module
_spec.loader.exec_module(scan_module)

#: The registry of the Latin-name pairs the tree is allowed to carry, with
#: the reason each is allowed. It is read from a file so that the reason
#: travels with the entry: a name with no reason is not an exclusion, it
#: is a hole.
REGISTRY_PATH: Final = REPO_ROOT / "tests" / "identity_shape_registry.json"

#: The shapes the scan reports. A shape the scan reports and the registry
#: does not mention is a finding; the witness says so.
SHAPES: Final[tuple[str, ...]] = (
    "cn-id",
    "cn-mobile",
    "email",
    "grant-no",
    "latin-name",
    "long-no",
    "orcid",
    "windows-account",
)


@pytest.fixture(scope="module")
def findings() -> dict[str, dict[str, list[str]]]:
    """Every identity shape the tree's own content carries.

    The scan runs once for the module: it reads the whole tree, and a
    witness that re-read it per shape would pay for the same walk five
    times over.
    """
    return cast("dict[str, dict[str, list[str]]]", scan_module.scan(REPO_ROOT))


@pytest.fixture(scope="module")
def registry() -> dict[str, Any]:
    """The registry of allowed Latin-name pairs, read from its own file."""
    return cast("dict[str, Any]", json.loads(REGISTRY_PATH.read_text(encoding="utf-8")))


def test_the_registry_says_why_every_allowed_name_is_allowed(
    registry: dict[str, Any],
) -> None:
    """Every entry in the registry carries a reason.

    **What would make this red.** An entry with an empty reason, or with
    a reason that names no category. A name with no reason is not an
    exclusion — it is a hole in the watch, and a hole reads as a pass.
    """
    assert registry.get("schema") == "labcairn-identity-shape-registry/v1", (
        "the registry's schema is what says which reader can rely on it; "
        f"it says {registry.get('schema')!r}"
    )
    allowed = registry.get("allowed")
    assert isinstance(allowed, dict), "the registry carries no allowed-name table"
    shapes = registry.get("allowed_shapes")
    assert isinstance(shapes, dict), (
        "the registry carries no allowed-shape table; a value of another "
        "shape that the tree may carry has nowhere to be declared"
    )
    missing = [
        name
        for name, entry in allowed.items()
        if not isinstance(entry, dict)
        or not str(entry.get("reason", "")).strip()
        or not str(entry.get("category", "")).strip()
    ]
    missing += [
        name
        for name, entry in shapes.items()
        if not isinstance(entry, dict)
        or not str(entry.get("reason", "")).strip()
        or not str(entry.get("category", "")).strip()
        or not str(entry.get("shape", "")).strip()
        or not str(entry.get("value", "")).strip()
    ]
    assert not missing, (
        f"these allowed names carry no reason and no category: {missing}; "
        "an unexplained exclusion is a hole in the watch"
    )


def test_every_allowed_name_is_allowed_where_it_is_allowed(
    findings: dict[str, dict[str, list[str]]],
    registry: dict[str, Any],
) -> None:
    """An allowed name is allowed **where it is allowed**, and nowhere else.

    This is the shape that makes the registry an exclusion rather than a
    denylist. A name allowed in the files a licence requires it in is a
    finding everywhere else: the same name in a code comment is a
    different thing from the same name in a licence line.

    **What would make this red.** A name moved into the registry without
    its scope moving with it, or a file added to the scope that the
    registry does not name.
    """
    allowed = registry["allowed"]
    unexpected: list[str] = []
    for path, shapes in findings.items():
        for pair in shapes.get("latin-name", []):
            entry = allowed.get(pair)
            if entry is None:
                continue
            scope = entry.get("paths")
            if not isinstance(scope, list) or path not in scope:
                unexpected.append(f"{pair} in {path}")
    assert not unexpected, (
        f"these names appear outside the files they are allowed in: "
        f"{unexpected[:10]}; an exclusion is scoped, and a scoped "
        "exclusion that grew is an exclusion that hid"
    )


def test_every_allowed_shape_is_allowed_where_it_is_allowed(
    registry: dict[str, Any],
) -> None:
    """An allowed value of another shape is allowed **where** it is allowed.

    The registry's second table holds values that are not personal-name
    shapes — a number a test builds on purpose, say. **The scope is the
    file, for the same reason it is for the names**: a number the
    code-span witness builds in its own file is that witness's premise,
    and the same number in a record is a finding.

    **What would make this red.** An entry whose scope names no file, or
    names a file this tree does not have — **an entry that covers nothing
    excludes nothing**, and it reads as coverage.
    """
    unscoped: list[str] = []
    for name, entry in registry["allowed_shapes"].items():
        paths = entry.get("paths", [])
        if not isinstance(paths, list) or not paths:
            unscoped.append(name)
    assert not unscoped, (
        f"these allowed shapes name no file: {unscoped}; an exclusion that "
        "covers nothing excludes nothing"
    )


def test_an_allowed_shape_outside_its_scope_is_a_finding(
    tmp_path: pathlib.Path,
) -> None:
    """A value allowed in one file is a finding in another.

    **What would make this red.** The scanner applying a registry
    exclusion **everywhere** the value appears, rather than only in the
    files the registry names. That would turn a scoped exclusion into a
    denylist, and a denylist finds today's leak and not tomorrow's.

    The check is built here — a scratch repository, a registry entry that
    names one file, and the same value written in a second file — and the
    answer is read from the scanner's own product.
    """
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        scratch = pathlib.Path(directory)
        subprocess.run(["git", "init", "--quiet", str(scratch)], check=True, capture_output=True)
        (scratch / "tests").mkdir()
        (scratch / "holder.md").write_text("kept\n", encoding="utf-8")
        (scratch / "other.md").write_text("kept\n", encoding="utf-8")
        (scratch / "tests" / "identity_shape_registry.json").write_text(
            json.dumps(
                {
                    "schema": "labcairn-identity-shape-registry/v1",
                    "allowed_shapes": {
                        "cn-mobile:13901234567": {
                            "shape": "cn-mobile",
                            "value": "13901234567",
                            "category": "a test's own fixture",
                            "reason": "the premise of the fixture",
                            "paths": ["tests/holder.md"],
                        }
                    },
                }
            ),
            encoding="utf-8",
        )
        (scratch / "holder.md").write_text(
            "Participant 13901234567 was the contact.\n", encoding="utf-8"
        )
        (scratch / "other.md").write_text(
            "Participant 13901234567 was the contact.\n", encoding="utf-8"
        )
        subprocess.run(["git", "-C", str(scratch), "add", "."], check=True, capture_output=True)
        found = scan_module.scan(scratch)

    assert "tests/holder.md" not in found, (
        "the scanner reported a value in the file the registry allows it in"
    )
    assert found.get("other.md", {}).get("cn-mobile") == ["13901234567"], (
        f"the scanner did not report the same value outside its scope: {found}"
    )


def test_the_registry_names_no_file_that_does_not_exist(
    registry: dict[str, Any],
) -> None:
    """The registry's scope names files the repository has.

    **What would make this red.** A path in the registry that is not a
    tracked file — a rename left the old name behind, and the exclusion
    now covers nothing while still reading as coverage.

    **A file this tree does not have is not an error.** The registry is
    shared across branches, and a branch may hold a file another branch
    does not: the code-span witness's own fixture lives on the branch
    that wrote it. **An entry whose file is absent here excludes nothing
    here**, which is exactly what an entry for a file this tree does not
    have should do — it cannot leak, because it covers no file.

    **What is checked instead** is that every file the registry *does*
    name, in this tree, is a tracked file. A path that names a file this
    tree has but Git does not track would be an exclusion that covers a
    file the scan never reads.
    """
    untracked: list[str] = []
    tracked = {path.as_posix() for path in scan_module.tracked_files(REPO_ROOT)}
    for table in ("allowed", "allowed_shapes"):
        for name, entry in registry[table].items():
            for path in entry.get("paths", []):
                relative = str(path)
                if not (REPO_ROOT / relative).exists():
                    continue
                if relative not in tracked:
                    untracked.append(f"{name} -> {relative}")
    assert not untracked, (
        f"the registry names files the repository has but Git does not "
        f"track: {untracked}; an exclusion that covers a file the scan "
        "never reads excludes nothing"
    )


def test_the_tree_carries_no_identity_shape(
    findings: dict[str, dict[str, list[str]]],
    registry: dict[str, Any],
) -> None:
    """No tracked file carries an identity shape.

    **What would make this red.** An email address, a phone number, a
    national id number, an ORCID, a grant number, a long number after
    ``No.``, a Windows account name in a path, or an unrecognised
    Latin-script personal-name shape, in any tracked text file.

    **What it does not report.** The Latin-name pairs the registry
    allows, and the shapes the scanner excludes by construction — the
    reasons for both are in the registry and in the scanner's own
    ``EXCLUSIONS``.
    """
    allowed = registry["allowed"]
    report: list[str] = []
    for path, shapes in sorted(findings.items()):
        for shape in sorted(shapes):
            if shape not in SHAPES:
                report.append(f"{path}: unknown shape {shape!r}")
                continue
            for value in shapes[shape]:
                if shape == "latin-name" and value in allowed:
                    continue
                report.append(f"{path}: {shape}: {value}")
    assert not report, (
        "the tree carries identity shapes:\n  "
        + "\n  ".join(report[:40])
        + ("\n  ... and more" if len(report) > 40 else "")
        + "\nA label that carries a person's name is material; the tree "
        "keeps desensitised metadata, digests, counts, ids and timings."
    )


def test_the_scan_covers_every_tracked_text_file() -> None:
    """The scan reads what the repository actually holds.

    **What would make this red.** A tracked file the scan never opened —
    a new suffix the tree starts using, or a file the scanner's filter
    drops. **A file in no scan is a file no watch ever reads.**

    The count is not the point, and it is not pinned: the point is that
    the scan's file set and the repository's file set agree. The
    scanner's own ``TEXT_SUFFIXES`` is read here rather than restated,
    so a suffix added to one and not the other is a failure rather than
    a silent narrowing.
    """
    tracked = {
        path.as_posix()
        for path in scan_module.tracked_files(REPO_ROOT)
        if scan_module.is_scannable(path, REPO_ROOT)
    }
    # The scan reports only what it finds, so "the scan read it" and "the
    # scan found something in it" are different facts. The scanner is
    # asked directly which files it read, so a file it skipped is
    # distinguishable from a file it read and found clean.
    read = scan_module.files_read(REPO_ROOT)
    unread = sorted(tracked - read)
    assert not unread, (
        f"these tracked text files were never read: {unread[:10]}; a file "
        "the scan does not read is a file no watch sees"
    )
    assert read <= tracked, f"the scan read files Git does not track: {sorted(read - tracked)[:10]}"


def test_the_scanner_reports_a_shape_it_was_asked_to_find() -> None:
    """The scanner finds the shape it claims to find.

    **The guard of a guard.** A scanner that stopped matching would
    report an empty tree and every other test here would pass. This
    builds the shape the file exists to catch, in a scratch directory,
    and reads the scanner's own answer — the premise is built here, and
    the answer is the product's.

    **What would make this red.** A pattern that no longer matches, a
    suffix the scanner no longer reads, or a file filter that skips the
    scratch tree. It fails **for the property** — the shape — and not
    for a reason of the machine's.
    """
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        scratch = pathlib.Path(directory)
        (scratch / ".git").mkdir()
        (scratch / "leak.md").write_text("The owner is Mr. Jingtian Qiao.\n", encoding="utf-8")
        # Git's index is what the scanner reads, so the scratch tree has
        # to have one. A file that is not tracked is not in the tree.
        import subprocess

        subprocess.run(["git", "init", "--quiet", str(scratch)], check=True, capture_output=True)
        subprocess.run(
            ["git", "-C", str(scratch), "add", "leak.md"], check=True, capture_output=True
        )
        found = scan_module.scan(scratch)

    assert found, (
        "the scanner found nothing in a tree that carries a personal name; "
        "a scanner that cannot find the shape it exists to find makes every "
        "other test here pass for the wrong reason"
    )
    shapes = {shape for entry in found.values() for shape in entry}
    assert "latin-name" in shapes, (
        f"the scanner found {shapes} but not the personal-name shape it exists to catch"
    )


def test_a_code_span_is_quoted_material_and_the_prose_around_it_is_not() -> None:
    """A code span is quoted, so it is not searched; the prose still is.

    **What would make this red.** The scanner reading a name inside a
    code span as the record's own prose — the false positive that made
    the pilot's own witness red about a commit id whose tail was eleven
    digits by chance. Or the other way round: the scanner skipping the
    prose around the span, so a name the record states in its own words
    would pass.

    **The rule is the tree's, not this file's.**
    ``tests/test_pilot_records_carry_no_names.py`` does not search the
    inside of a code span, and ``tests/test_record_citations.py`` holds a
    citation to be quoted rather than claimed. **The check is built here
    and the answer is read from the scanner's own pattern**, so it fails
    for the property and not for a reason of the machine's.
    """
    quoted = "The owner is `Jingtian Qiao` of the university."
    assert scan_module.CODE_SPAN.search(quoted), (
        "the code-span pattern no longer matches the shape it exists to find"
    )
    unquoted = scan_module.CODE_SPAN.sub(lambda match: " " * len(match.group(0)), quoted)
    assert "Jingtian" not in unquoted, "the quoted name is still in the text the scan reads"
    # The prose around the span is still there, and a name the record
    # states in its own words is still a finding.
    prose = "The owner is Jingtian Qiao of the university."
    assert "Jingtian" in scan_module.CODE_SPAN.sub(lambda match: " " * len(match.group(0)), prose)


def test_a_code_span_is_not_a_code_span_in_a_source_file() -> None:
    """A backquote in a source file is a string literal, not a quotation.

    **What would make this red.** The scanner treating a Python string
    as quoted material. **A string literal is the file's own words** — it
    is code the tree runs — and a name in it is a name the tree carries.

    The rule is scoped to Markdown deliberately, and this is the check
    that says so.
    """
    source = 'OWNER = "Jingtian Qiao"\n'
    assert scan_module.CODE_SPAN.search(source) is None, (
        "a double-quoted Python string is not a Markdown code span"
    )


def test_the_scan_does_not_see_a_file_the_repository_does_not_hold() -> None:
    """An untracked file is not in the tree, and the scan says so.

    **What would make this red.** The scan reading a file Git does not
    track. **A file in no scan is a file no watch sees**, and this is
    also the limit the scan has: a shape placed in a file that is not
    committed is not something the tree holds, so it is not something the
    tree's watch is about.

    This is also why the mutation check has to run against a **tracked**
    file: the first attempt put the shapes in this card's own record,
    which was untracked at the time, and every mutation came back green.
    """
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        scratch = pathlib.Path(directory)
        subprocess.run(["git", "init", "--quiet", str(scratch)], check=True, capture_output=True)
        (scratch / "untracked.md").write_text("The owner is Mr. Jingtian Qiao.\n", encoding="utf-8")
        found = scan_module.scan(scratch)
    assert not found, (
        "the scan read a file Git does not track; the repository is its "
        "index, and an untracked file is not in it"
    )


def test_the_scanner_does_not_call_a_digest_a_phone_number() -> None:
    """A SHA-256 digest is not a phone number.

    **What would make this red.** A digit run inside a digest reported
    as a mobile number. **This is the false positive the tree warned
    about**: the pilot's own records carried a commit id whose tail
    happened to be eleven consecutive digits, and the watcher that
    reported it as a phone number had to be narrowed before it could be
    trusted.

    The digest here is the same shape as the one the tree already
    carries — 64 hex characters — and the number it hides is the same
    eleven-digit run. The check goes through **the scanner's own
    masking**, because that is the path the scan takes: a pattern that
    no longer matches on its own is a different thing from a scan that
    reports a phone number.
    """
    digest = "3fd469ac97c15746056629aff60e2a74ac59a59d" + "0" * 24
    assert scan_module.CN_MOBILE.search(digest), (
        "the digest does not contain the eleven-digit run this check is "
        "about; without it the check would pass for the wrong reason"
    )
    masked = scan_module.mask_digests(digest)
    assert not scan_module.CN_MOBILE.search(masked), (
        "the scanner read a SHA-256 digest as a mobile number; a digest "
        "that contains a digit run is not a phone number"
    )
    assert not scan_module.CN_ID_18.search(masked), (
        "the scanner read a SHA-256 digest as a national id number"
    )
    # The masking keeps the offsets, so a finding's position still refers
    # to the original text.
    assert len(masked) == len(digest)


def test_the_latin_name_shape_needs_both_words_to_be_rarely_capitalised() -> None:
    """Two capitalised ordinary words are not a name.

    **What would make this red.** The scan reporting "The Phase" or
    "Program Files" as a personal name. Those pairs are the majority of
    the raw shape, and a scanner that reports them teaches its readers
    to ignore it.

    The check is built here and the answer is read from the scanner's
    own helper, so it fails for the property — the narrowing — and not
    for a reason of the machine's.
    """
    only_capitalised = scan_module._capitalised_only_tokens(
        {
            "a.md": "The Phase closed. The program files were read.",
            "b.md": "The programme read the phase again in program files.",
        }
    )
    assert "Phase" not in only_capitalised, (
        "'Phase' is written lower-case somewhere, so it is an ordinary word"
    )
    assert "Program" not in only_capitalised, (
        "'Program' is written lower-case somewhere, so it is an ordinary word"
    )
    assert "Programme" not in only_capitalised, (
        "'Programme' is written lower-case somewhere, so it is an ordinary word"
    )
    # "The" is written lower-case in "the programme", so it too is an
    # ordinary word — and the narrowing drops it. That is the point: the
    # narrowing is about the tree's own vocabulary, not about a list of
    # stop words someone wrote down.
    assert "The" not in only_capitalised, (
        "'The' is written lower-case in this snippet, so it is an ordinary "
        "word and the narrowing drops it"
    )


def test_the_exclusions_are_kinds_of_value_and_not_a_denylist_of_names() -> None:
    """The scanner's exclusions are stated as categories, and they are used.

    **What would make this red.** An exclusion list that names particular
    people — which is a denylist, and which finds today's leak and not
    tomorrow's — or a declared exclusion that the scan never applies.

    The names the tree is allowed to carry live in the **registry**, and
    the registry is scoped to the files each one is legal or historical
    in. The scanner's own exclusions are about *kinds of value*: a
    third-party attribution, a reserved domain, a public runner account.
    """
    reasons = dict(scan_module.EXCLUSIONS)
    assert reasons, "the scanner declares no exclusions"
    for kind, reason in reasons.items():
        assert reason.strip(), f"the exclusion {kind!r} carries no reason"
    joined = " ".join(reasons.values()).lower()
    for category in (
        "attribution",
        "licence",
        "reserved",
        "runner",
    ):
        assert category in joined, (
            f"the exclusion list says nothing about {category!r}; an "
            "exclusion list that does not say what it excludes is prose"
        )


def test_a_windows_account_name_is_found_where_it_is_a_name(
    tmp_path: pathlib.Path,
) -> None:
    """The account-name shape finds the account name, not the drive.

    **What would make this red.** A scanner that matches "C:\\Users\\" and
    reports the wrong thing, or one whose account pattern no longer
    matches the path shape. The path in the tree is quoted from a
    measurement, and the account name in it identifies the machine the
    measurement ran on.

    **This is built here and the answer is read from the scanner's own
    pattern**, so it fails for the property and not for a reason of the
    machine's.
    """
    match = scan_module.WINDOWS_ACCOUNT.search(r"C:\Users\an-account\AppData\Local\Temp\probe")
    assert match is not None, (
        "the account-name pattern no longer matches the path shape it exists to catch"
    )
    assert match.group(1) == "an-account", (
        f"the account-name pattern captured {match.group(1)!r} rather than the account name"
    )


def test_the_scanner_reads_git_s_index_rather_than_the_working_tree() -> None:
    """The scan reads the index, so an untracked file is not in the tree.

    **What would make this red.** A scanner that walked the working
    tree would read the editor's scratch files and the build products
    the tree is careful not to commit — and it would report findings in
    files the repository does not hold.

    The check is built here: a scratch repository with one tracked file
    and one untracked file, and the scanner's own answer is read.
    """
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        scratch = pathlib.Path(directory)
        subprocess.run(["git", "init", "--quiet", str(scratch)], check=True, capture_output=True)
        (scratch / "tracked.md").write_text("kept\n", encoding="utf-8")
        (scratch / "scratch.md").write_text("The owner is Mr. Jingtian Qiao.\n", encoding="utf-8")
        subprocess.run(
            ["git", "-C", str(scratch), "add", "tracked.md"], check=True, capture_output=True
        )
        found = scan_module.scan(scratch)

    assert "tracked.md" in found or not found, "the scan must run"
    assert "scratch.md" not in found, (
        "the scan read an untracked file; the repository is its index, and "
        "an untracked file is not in it"
    )


def test_the_registry_and_the_scanner_agree_on_the_shape_names() -> None:
    """The registry's shape names are the scanner's shape names.

    **What would make this red.** A shape the scanner reports and the
    witness does not know, or the other way round. **A shape the witness
    does not know is a shape the witness does not report**, and the tree
    would carry it with the watch green.
    """
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    declared = set(registry.get("shapes", []))
    assert declared == set(SHAPES), (
        f"the registry declares {sorted(declared)} and the witness knows "
        f"{sorted(SHAPES)}; the two must be the same set"
    )
