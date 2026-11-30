#!/usr/bin/env python3
"""Find identity-shaped values in the tree's own content, and say what was excluded.

**Why this exists.** The tree already watches Chinese three ways: the
longest-Han-run budget (``tests/test_no_reference_leakage.py``), the
whole-Han-load pin (``tests/test_chinese_totals_pin.py``) and the run
registry (``tests/test_chinese_run_classes.py``). What no mechanism in the
tree watches is the **other** half of the rule the desensitisation checklist
states in prose — *"remove names, affiliations, addresses, contact details
and other identifying details"* (``docs/plans/LC-P4-PILOT-desensitisation-checklist.md``
§"Desensitisation requirements", A-1 to A-6). A Latin-script name, an email
address, a phone number, a national id number or a Windows account name in a
path is just as identifying as a Han run, and **the tree's own way of working
is to copy material into records, into code comments and into commit
messages** — every one of those copies can carry a name in any script.

**What it measures.** Every tracked, text-decodable file, for these shapes:

============================  ==========================================
Shape                         What it is
============================  ==========================================
``email``                    an address a person can be reached at
``cn-mobile``                a mainland-China mobile number
``cn-id``                    an 18- or 15-digit national id number
``orcid``                    an ORCID, the researcher's own id
``grant-no``                 a project / grant / contract number
``long-no``                  a long number after ``No.``
``windows-account``          a Windows user-account name in a path
``latin-name``               a Latin-script personal-name shape
============================  ==========================================

**What it excludes, and why.** Every exclusion here is a *decision about a
class of value*, not about a particular person, and each one carries its
reason. They are listed in ``EXCLUSIONS`` below with the reason attached, and
``tests/test_tree_carries_no_identity_shapes.py`` holds the file to them.

The exclusions are not there to make the scan green. They are there because
the shapes above are **not identity shapes**: a SHA-256 digest contains a run
of digits that happens to be eleven long, and a scanner that cannot tell a
digest from a phone number reports a phone number. **The tree already lost a
measurement to that**: the pilot's own records carried a commit id whose tail
was eleven consecutive digits, and the watcher that reported it as a phone
number had to be narrowed before it could be trusted.

Run: ``python scripts/identity_scan.py`` prints the findings as JSON and
exits non-zero when it finds one. ``--explain`` prints the exclusion list.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Final

#: The repository's shared test helpers, for the deadline this
#: script's waits carry.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tests"))

from deadline_support import bounded_git

REPO_ROOT: Final = pathlib.Path(__file__).resolve().parent.parent

#: The tree's own registry of the identity shapes it is allowed to carry.
#: The name is used so the path is said once, and so the tool beside the
#: tree and the witness that reads it name the same file.
REGISTRY_NAME: Final = "identity_shape_registry.json"

#: The suffixes whose contents are read. A file that is not text is not
#: scanned, and saying which suffixes are scanned is part of the claim.
TEXT_SUFFIXES: Final[frozenset[str]] = frozenset(
    {
        "",
        ".cjs",
        ".cmd",
        ".css",
        ".csv",
        ".example",
        ".html",
        ".ini",
        ".js",
        ".json",
        ".lock",
        ".mako",
        ".md",
        ".mjs",
        ".nsh",
        ".py",
        ".toml",
        ".ts",
        ".tsx",
        ".txt",
        ".typed",
        ".yaml",
        ".yml",
    }
)

# ---------------------------------------------------------------------------
# The shapes.
# ---------------------------------------------------------------------------

#: An email address.
EMAIL: Final = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

#: A mainland-China mobile number, with or without the country code.
CN_MOBILE: Final = re.compile(r"(?<!\d)(?:\+?86[- ]?)?1[3-9]\d{9}(?!\d)")

#: A mainland-China national id number: 18 digits with a checksum character,
#: or the older 15-digit form. **The lookaround matters.** The digits are
#: excluded when they sit inside a longer run of letters or digits, because
#: that is a digest: a SHA-256 is 64 hex characters, and its middle
#: routinely holds fifteen consecutive digits, which is exactly the shape of
#: a national id number.
CN_ID_18: Final = re.compile(r"(?<![0-9A-Za-z])\d{17}[\dXx](?![0-9A-Za-z])")
CN_ID_15: Final = re.compile(r"(?<![0-9A-Za-z])\d{15}(?![0-9A-Za-z])")

#: An ORCID — the researcher's own identifier, and a name in a different
#: costume.
ORCID: Final = re.compile(r"\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b")

#: A project, grant or contract number. The identifier token must carry a
#: digit: a digitless match would be the scan failing on the documents'
#: vocabulary rather than on a leak, and a real project number numbers
#: things.
GRANT_NO: Final = re.compile(
    r"(?:Project|Grant|Contract)\s*(?:No\.?|Number|#)\s*[:.]?\s*"
    r"(?=[A-Za-z0-9/-]*\d)[A-Za-z0-9][-A-Za-z0-9/]{3,}",
    re.IGNORECASE,
)

#: A long number after ``No.`` — the same shape the pilot's records are held
#: to.
LONG_NO: Final = re.compile(r"\bNo\.?\s*[:.]?\s*\d{6,}", re.IGNORECASE)

#: A Windows user-account name inside a path. ``C:\Users\<name>\`` is the
#: shape; the account name is the identifying part.
WINDOWS_ACCOUNT: Final = re.compile(r"[A-Za-z]:\\Users\\([^\\\s\"'`,\)\]]+)")

#: A Latin-script personal-name shape: two capitalised words side by side.
#: **This is the widest shape in the file and it is the reason the
#: narrowing below is load-bearing.** Most matches are two capitalised
#: ordinary words ("The Phase", "Program Files"), so the scan narrows to
#: pairs whose two words are **never written in lower case anywhere in the
#: tree** — a word that appears lower-cased somewhere is an ordinary word,
#: and a pair of ordinary words is not a name.
LATIN_NAME: Final = re.compile(r"\b([A-Z][a-z]{1,20})\s+([A-Z][a-z]{1,20})\b")

#: A token that appears in the tree **only** in capitalised form.
CAPITALISED_ONLY_TOKEN: Final = re.compile(r"[A-Za-z][A-Za-z'-]{1,20}")

#: A run of at least this many alphanumeric characters is a **digest** — a
#: SHA-1, a SHA-256, an MD5, a UUID, a package hash — and its interior is
#: not read as a number. The tree's own digests are 40 and 64 characters
#: long, and a 36-character UUID is the shortest thing that reaches this.
DIGEST_RUN_MINIMUM: Final = 32

#: A run of at least this many alphanumeric characters.
DIGEST_RUN: Final = re.compile(rf"[0-9A-Za-z]{{{DIGEST_RUN_MINIMUM},}}")

#: A **floating-point literal** — a decimal number written with a point or
#: an exponent. Its digits are a computed quantity, not an identifier: the
#: tree's own analysis fixtures carry standard deviations like
#: ``4.6097722286464435``, whose fifteen digits are exactly the shape of a
#: national id number. **The number is masked as a whole, digits and
#: point together**, because the point is what says the value is a
#: measurement rather than an identifier.
FLOAT_LITERAL: Final = re.compile(r"(?<![0-9A-Za-z.])\d+\.\d+(?:[eE][+-]?\d+)?(?![0-9A-Za-z.])")

#: A **code span** — the quoted material of a record.
#:
#: **A code span is quoted, not asserted.** The tree already holds this
#: discipline: ``tests/test_pilot_records_carry_no_names.py`` does not
#: search the inside of a code span, and ``tests/test_record_citations.py``
#: holds a citation to be quoted rather than claimed. A record that cites
#: the commit it sits on cites it in a code span, and **a digest is forty
#: hexadecimal characters and carries eleven digits in a row by chance** —
#: the shape of a mobile number. The prose around the span is still
#: searched, so a number the record states in its own words is still a
#: finding.
#:
#: **What this costs.** A name written inside a code span is not
#: searched. That is the tree's own trade, not this scanner's, and it is
#: named in the record that holds this work.
CODE_SPAN: Final = re.compile(r"`[^`]*`")

# ---------------------------------------------------------------------------
# The exclusions.
# ---------------------------------------------------------------------------

#: Each exclusion is a **kind of value**, never a particular person, and
#: each carries the reason it is not an identity shape. The registry of
#: excluded Latin names lives in ``tests/identity_shape_registry.json``.
EXCLUSIONS: Final[tuple[tuple[str, str], ...]] = (
    (
        "third-party attribution",
        "A copyright line in NOTICE, in a bundled licence file or in an "
        "ADR's dependency table names the upstream author of the code. "
        "Removing it breaks the licence the grant depends on, and the name "
        "is public in the upstream project's own repository. It identifies "
        "the author of a dependency, not a participant in this project.",
    ),
    (
        "published-paper attribution",
        "The three real-paper fixtures are CC BY 4.0, and that licence "
        "requires the title, the authors and the source to be named. The "
        "authors of a published paper are named in the paper itself.",
    ),
    (
        "the copyright holder",
        "The root LICENSE carries the copyright line the owner confirmed on "
        "2026-11-06, and tests/test_readme_accuracy.py asserts that exact "
        "line. It is a legal attribution the grant depends on, and it names "
        "the person who owns the work rather than a participant in the "
        "trial.",
    ),
    (
        "the owner's own review designation",
        "The trial records name a reviewer. The owner's ruling of "
        "2026-11-21 replaced that personal designation with the project's "
        "own name, and the personal name is kept only as the historical "
        "record of what it replaced. Removing it would falsify the history "
        "the records exist to preserve.",
    ),
    (
        "a fixture person's name",
        "A test that watches the desensitisation check needs a name in the "
        "copy it builds; 'Ada Lovelace' is a historical figure used as a "
        "marker, and the marker proves the check would catch a real one.",
    ),
    (
        "a synthetic address",
        "Addresses the tree's own tests use as stand-ins: RFC 2606 reserved "
        "domains (example.invalid, example.com), the .internal and "
        ".example reserved suffixes, and a documentation-domain address.",
    ),
    (
        "a robot address",
        "A no-reply address the tooling writes into a commit trailer. It "
        "reaches nobody and names no person.",
    ),
    (
        "a machine account name",
        "The Windows accounts the tree's own records quote are the public "
        "GitHub Actions runner accounts (runneradmin, RUNNER~1), a "
        "placeholder this tree writes itself, and the synthetic names a "
        "test uses for the shape. They identify a machine or a fixture, "
        "not a person.",
    ),
    (
        "a digest's interior",
        "A SHA-256 is 64 hexadecimal characters and routinely holds eleven "
        "consecutive digits, which is the shape of a mobile number, and "
        "fifteen, which is the shape of a national id number. The digest's "
        "interior is not read as a number, or every commit id in the tree "
        "would be a phone number.",
    ),
    (
        "a third-party domain",
        "A package author's address inside a lock file or an upstream "
        "project's own contact details.",
    ),
)

#: The reserved domains and suffixes RFC 2606 and RFC 6761 set aside, plus
#: the project's own one. A test that needs an address uses one of these.
RESERVED_EMAIL_DOMAINS: Final[frozenset[str]] = frozenset(
    {
        "example.com",
        "example.invalid",
        "example.net",
        "example.org",
        "example",
        "gateway.example",
        "gateway.internal",
        "localhost",
    }
)

#: No-reply addresses the tooling writes into commit trailers. They reach
#: nobody, so they identify no person.
ROBOT_EMAIL_ADDRESSES: Final[frozenset[str]] = frozenset({"noreply@anthropic.com"})

#: The files whose content is **third-party attribution**: the upstream
#: projects' published licence text, the lock file, the bundled terms
#: NOTICE, and the one record that quotes the bundled font licences
#: byte-for-byte. The authors' names in them are the attribution the
#: licences require.
THIRD_PARTY_ATTRIBUTION_PATHS: Final[tuple[str, ...]] = (
    "NOTICE",
    "shell/licenses/",
    "shell/pnpm-lock.yaml",
    "docs/acceptance/LC-P1-14-release-contents.md",
    "shell/test/",
)

#: The Windows account names that are not a person's: the public GitHub
#: Actions runner accounts, the placeholder this tree writes itself when
#: it redacts a machine account name, and the single-letter and
#: single-word stand-ins a test uses for the shape.
NON_PERSON_WINDOWS_ACCOUNTS: Final[frozenset[str]] = frozenset(
    {
        "RUNNER~1",
        "RUNNERADMIN",
        "<account>",
        "x",
        "someone",
    }
)

#: **The watch's own apparatus** — the scanner, the registry it reads, the
#: witness that holds the tree to it, and the record that says what it
#: measures.
#:
#: **These files are the list, not a claim.** The registry names every
#: name the tree is allowed to carry, and a list that named its entries in
#: prose would be unreadable; the witness builds the shapes it looks for,
#: so it has to hold one; the record discusses the names the scan found,
#: because a record that does not say what it found says nothing. **A
#: finding in one of these four files is the watch seeing its own
#: apparatus**, and a watch that cannot tell its own list from the tree's
#: content is a watch that would have to be taught to ignore itself.
#:
#: **The exclusion is by path, not by name.** The names stay in the
#: registry, and the registry stays scoped: an allowed name is still a
#: finding everywhere except the files that are *about* it.
WATCH_APPARATUS_PATHS: Final[tuple[str, ...]] = (
    "scripts/identity_scan.py",
    "tests/identity_shape_registry.json",
    "tests/test_tree_carries_no_identity_shapes.py",
    "docs/acceptance/LC-P4-PILOT-tree-wide-identity-shapes-2026-12-01.md",
)


def tracked_files(root: pathlib.Path = REPO_ROOT) -> list[pathlib.Path]:
    """The tracked files, read from Git's own index rather than a glob.

    A glob would read the working tree, and the working tree holds the
    editor's scratch files and the build products the tree is careful not
    to commit. The index is what the repository *is*.
    """
    completed = bounded_git(
        ["git", "ls-files", "-z"],
        cwd=root,
        capture_output=True,
        check=True,
    )
    names = [n for n in completed.stdout.decode("utf-8").split("\0") if n]
    return [pathlib.Path(name) for name in names]


def is_scannable(path: pathlib.Path, root: pathlib.Path = REPO_ROOT) -> bool:
    """Whether the file's bytes are read as text.

    A file that does not decode as UTF-8 is binary — the three real-paper
    PDFs — and a scan that read it would be reading noise.

    The file is read **under the root it belongs to**, not under the
    process's working directory: the paths Git reports are relative to the
    repository, and a scan of another tree would otherwise read nothing at
    all and report it clean.
    """
    if path.suffix.lower() not in TEXT_SUFFIXES:
        return False
    try:
        (root / path).read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return False
    return True


def files_read(root: pathlib.Path = REPO_ROOT) -> frozenset[str]:
    """The tracked files the scan reads, as repository-relative paths.

    The scan reports only what it finds, so "the scan read it" and "the
    scan found something in it" are different facts. This is the first
    one, so a reader can tell a file that was read and found clean from a
    file the scan never opened at all.
    """
    return frozenset(path.as_posix() for path in tracked_files(root) if is_scannable(path, root))


def _is_third_party_attribution(path: str) -> bool:
    """Whether the file's content is an upstream project's own text."""
    return any(path.startswith(prefix) for prefix in THIRD_PARTY_ATTRIBUTION_PATHS)


def mask_digests(text: str) -> str:
    """Blank out the interior of every digest, keeping the offsets.

    A digest is a run of at least 32 alphanumeric characters — a SHA-1, a
    SHA-256, an MD5, a UUID, a package hash. Its interior is hexadecimal
    and may hold a run of digits that has the shape of a phone number or a
    national id number. **Replacing the run with spaces of the same length
    keeps every offset intact**, so a finding's position still refers to
    the original text, and the digest's own bytes are not read as an
    identity shape.
    """
    return DIGEST_RUN.sub(lambda match: " " * len(match.group(0)), text)


def mask_floats(text: str) -> str:
    """Blank out every floating-point literal, keeping the offsets.

    A computed quantity is not an identifier. The tree's own analysis
    fixtures carry standard deviations whose digit runs have the length of
    a national id number, and a scan that reads those as id numbers would
    report the tree's own arithmetic as an exposure.
    """
    return FLOAT_LITERAL.sub(lambda match: " " * len(match.group(0)), text)


def _capitalised_only_tokens(texts: dict[str, str]) -> frozenset[str]:
    """The tokens the tree never writes in lower case.

    A word that appears lower-cased **somewhere** in the tree is an
    ordinary word — "the", "phase", "program" — and two ordinary words side
    by side are not a name. A word that is never lower-cased is a candidate
    proper noun, and a pair of those is a candidate name.
    """
    lowered: set[str] = set()
    capitalised: set[str] = set()
    for text in texts.values():
        for token in CAPITALISED_ONLY_TOKEN.findall(text):
            if token[0].isupper():
                capitalised.add(token)
            else:
                lowered.add(token.lower())
    return frozenset(word for word in capitalised if word.lower() not in lowered)


def _record(found: dict[str, list[str]], shape: str, value: str) -> None:
    """Add a value to a shape's list, once.

    The findings are built per file, and this is the one place a shape
    gains a value — a module-level function rather than a closure over
    the loop variable, so the binding is not a question.
    """
    found.setdefault(shape, [])
    if value not in found[shape]:
        found[shape].append(value)


def load_allowed_shapes(root: pathlib.Path = REPO_ROOT) -> dict[tuple[str, str], frozenset[str]]:
    """The non-name identity shapes the registry allows, and where.

    The registry has two tables: ``allowed`` holds the Latin-name pairs,
    and ``allowed_shapes`` holds a value of another shape — a number a
    test builds on purpose, say. **This function reads the second one**,
    and maps ``(shape, value)`` to the files the value is allowed in.

    A registry that is absent or unreadable yields no exclusions, and the
    scan then reports the value as a finding. **A watch that silently
    stopped applying its own exclusions would be worse than one that
    found too much**, so the failure is visible rather than quiet.
    """
    path = root / "tests" / REGISTRY_NAME
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    allowed: dict[tuple[str, str], frozenset[str]] = {}
    for entry in document.get("allowed_shapes", {}).values():
        shape = entry.get("shape")
        value = entry.get("value")
        paths = entry.get("paths", [])
        if not isinstance(shape, str) or not isinstance(value, str):
            continue
        allowed[(shape, value)] = frozenset(str(item) for item in paths)
    return allowed


def scan(root: pathlib.Path = REPO_ROOT) -> dict[str, dict[str, list[str]]]:
    """Every identity shape the tree's own content carries.

    The return value maps a tracked path to the shapes found in it. The
    Latin-name shape is reported only for pairs whose two words are both
    *only ever capitalised* in the tree; the raw pair is listed so a reader
    can see what was considered.
    """
    scannable: dict[str, str] = {}
    for path in tracked_files(root):
        if not is_scannable(path, root):
            continue
        name = path.as_posix()
        try:
            scannable[name] = (root / path).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

    capitalised_only = _capitalised_only_tokens(scannable)
    allowed_shapes = load_allowed_shapes(root)

    def permitted(shape: str, value: str, path: str) -> bool:
        """Whether the registry allows this value in this file.

        A value the registry allows **in the files that build it** is
        allowed there and nowhere else: the scope is the file, so the
        same value in another file is a finding.
        """
        scope = allowed_shapes.get((shape, value))
        return scope is not None and path in scope

    findings: dict[str, dict[str, list[str]]] = {}
    for name, text in scannable.items():
        found: dict[str, list[str]] = {}

        # The watch's own apparatus is not a claim about the tree.
        if name in WATCH_APPARATUS_PATHS:
            continue

        third_party = _is_third_party_attribution(name)
        # A code span is quoted material, so it is not searched; the prose
        # around it is. **This is a rule about Markdown**: in a record, a
        # backquoted string is quoted rather than asserted, and the tree
        # already holds that discipline for its citations and for the
        # pilot's records. In a source file a backquote is a string
        # literal, which is the file's own words, so the rule does not
        # apply there.
        #
        # The span's content is replaced with spaces of the same length, so
        # every offset still refers to the original text.
        if name.endswith(".md"):
            unquoted = CODE_SPAN.sub(lambda match: " " * len(match.group(0)), text)
        else:
            unquoted = text
        # The digest's interior is not read as a number, and a computed
        # quantity is not an identifier.
        masked = mask_floats(mask_digests(unquoted))

        for match in EMAIL.finditer(unquoted):
            address = match.group(0)
            domain = address.rsplit("@", 1)[1].lower()
            if domain in RESERVED_EMAIL_DOMAINS:
                continue
            if address.lower() in ROBOT_EMAIL_ADDRESSES:
                continue
            if third_party:
                continue
            if permitted("email", address, name):
                continue
            _record(found, "email", address)

        for match in CN_MOBILE.finditer(masked):
            value = match.group(0)
            if permitted("cn-mobile", value, name):
                continue
            _record(found, "cn-mobile", value)

        for pattern in (CN_ID_18, CN_ID_15):
            for match in pattern.finditer(masked):
                value = match.group(0)
                if permitted("cn-id", value, name):
                    continue
                _record(found, "cn-id", value)

        for match in ORCID.finditer(unquoted):
            value = match.group(0)
            if permitted("orcid", value, name):
                continue
            _record(found, "orcid", value)

        for match in GRANT_NO.finditer(unquoted):
            value = match.group(0)
            if permitted("grant-no", value, name):
                continue
            _record(found, "grant-no", value)

        for match in LONG_NO.finditer(unquoted):
            value = match.group(0)
            if permitted("long-no", value, name):
                continue
            _record(found, "long-no", value)

        for match in WINDOWS_ACCOUNT.finditer(unquoted):
            account = match.group(1)
            if account.upper() in {a.upper() for a in NON_PERSON_WINDOWS_ACCOUNTS}:
                continue
            if third_party:
                continue
            if permitted("windows-account", account, name):
                continue
            _record(found, "windows-account", account)

        for match in LATIN_NAME.finditer(unquoted):
            first, second = match.group(1), match.group(2)
            if first not in capitalised_only or second not in capitalised_only:
                continue
            _record(found, "latin-name", f"{first} {second}")

        if found:
            findings[name] = {shape: sorted(values) for shape, values in found.items()}
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--explain", action="store_true", help="print the exclusion list and exit")
    arguments = parser.parse_args(argv)

    if arguments.explain:
        for kind, reason in EXCLUSIONS:
            print(f"* {kind}\n    {reason}\n")
        return 0

    findings = scan()
    print(json.dumps(findings, indent=2, ensure_ascii=False, sort_keys=True))
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
