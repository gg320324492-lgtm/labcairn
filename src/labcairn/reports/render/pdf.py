"""The PDF form: the fixed form, and reportlab's writer over the model.

ADR-0013 chose reportlab for this form, and the reasons are the ones a
local-first tool cares about. It is BSD 3-clause, needs no system library
and no external binary, and it is the only PDF writer measured that did
not drag copyleft into the tree. WeasyPrint was refused because it cannot
run without GTK and Pango; xhtml2pdf because it brings svglib under the
LGPL; fpdf2 because of the licence line itself.

**The library is imported lazily** (ADR-0013's constraint 2), so a report
exported only as Markdown does not load reportlab.

**The bytes are not reproducible, and the exporter does not pretend
otherwise.** A PDF carries a creation date and a document id, and by
default reportlab fills both with the current time: two renders of one
model differ in two places. The owner decided on 2026-10-20 (the
breakdown's §1.4.3, Option A) that the report's reproducible forms are
Markdown and HTML, and that the PDF's bytes are recorded but not claimed
reproducible. So this exporter **does not set reportlab's ``invariant``**
switch, even though the switch exists and would make two renders
byte-identical: a PDF with a fixed creation date is lying about when it
was made, which is exactly the cost the owner declined to pay.

**No font is embedded for a report the core faces can draw.** The 14 core
Type 1 faces are *referenced*, not embedded, so an ASCII report's PDF
carries no ``/FontFile`` and the reader's viewer supplies the glyphs
(ADR-0013's constraint 8, and the reason the report's appearance in a PDF
is not portable). A report carrying CJK text cannot be drawn by those
faces, so a CJK-capable TrueType font available to the app is registered
and embedded **only for such a report**; a registered TrueType font is
embedded, and carries its licence into that artefact. If no such font is
available, the report is refused with the character named rather than
printed with a placeholder.

**Nothing is fetched.** reportlab ships a URL reader that can pull a
figure over HTTP, and it is default-deny as shipped. A local-first tool
that fetches a figure from the network is not local-first, so no path is
ever handed to reportlab — and in any case the figure's bytes are not in
the model, so the export names the artefact rather than embedding it.

**The text is escaped for reportlab's markup, and a character reportlab
cannot draw is refused rather than mangled.** reportlab's ``Paragraph`` is
a small markup language, so ``&`` and ``<`` are escaped the way the
library's own parser expects. The escaping happens **once**, at the call
site, and nowhere else: a paragraph that escaped its own text as well
would escape it twice, and reportlab would print the escape sequence
instead of the text. The DOCX escapes nothing at all, because OOXML text
is not a markup language, and the PDF is the one form that has to get
this right — it is the form people print and forward.

The core faces are WinAnsi-encoded, and a character outside that encoding
is **refused by name** unless it belongs to the CJK ranges a CJK fallback
font can draw: reportlab substitutes a placeholder silently, and a report
that says one thing and prints another is worse than a report that refuses
to be printed.
"""

from __future__ import annotations

import io
import os
from pathlib import Path
from typing import TYPE_CHECKING, Final

from labcairn.reports.model import BlockKind, ReportDocument
from labcairn.reports.render.constants import (
    FIRST_PASS_NOTICE,
    REPRODUCIBILITY_NOTICE,
)
from labcairn.reports.render.resolve import (
    ReportItem,
    ReportRenderError,
    ResolvedReport,
    resolve,
    with_interpretation_marker,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Flowable

__all__ = ["PDF_TEXT_ENCODING", "PdfTextRefusedError", "render_pdf"]

#: The encoding the PDF form's core faces use.
#:
#: The core Type 1 faces are WinAnsi-encoded, and WinAnsi is cp1252 for
#: every character the report can hold: the probe that established this
#: wrote every cp1252 character through reportlab and read every one of
#: them back unchanged, and wrote a character outside cp1252 and read back
#: a placeholder. So this is the boundary reportlab actually draws at, and
#: the check below is a check against the library's real behaviour rather
#: than an assumption about it.
PDF_TEXT_ENCODING: Final[str] = "cp1252"

#: The bullet the list items are drawn with.
#:
#: A character in the encoding above, and one the faces have.
_BULLET: Final[str] = "•"

#: The name the CJK fallback font is registered under in reportlab.
_CJK_FONT_NAME: Final[str] = "LabCairnCJK"

#: The environment variable naming a CJK-capable TrueType font file.
#:
#: An override is exclusive: when it is set, only the named font (or the
#: os.pathsep-separated list of fonts) is tried, so a machine can pin the
#: font it wants and a test can exercise the refusal path without guessing
#: at the host's font directory.
_CJK_FONT_ENV: Final[str] = "LABCAIRN_PDF_CJK_FONT"

#: Older spelling kept as an alias for callers that already set it.
_CJK_FONT_ENV_ALIASES: Final[tuple[str, ...]] = (_CJK_FONT_ENV, "LABCAIRN_CJK_FONT")

#: Windows font files that carry Simplified Chinese glyphs.
_WINDOWS_CJK_FONT_FILES: Final[tuple[str, ...]] = (
    "msyh.ttc",
    "msyh.ttf",
    "simsun.ttc",
    "simsun.ttf",
    "Deng.ttf",
    "simhei.ttf",
    "simkai.ttf",
    "msjh.ttc",
    "mingliu.ttc",
    "NotoSansSC-VF.ttf",
    "NotoSansSC-Regular.ttf",
)

#: Font paths for the other desktop platforms this tree runs on.
_PLATFORM_CJK_FONT_PATHS: Final[tuple[str, ...]] = (
    # Linux (Debian/Ubuntu/Fedora/Arch package locations)
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    "/usr/share/fonts/truetype/arphic/uming.ttc",
    "/usr/share/fonts/truetype/arphic/ukai.ttc",
    # macOS
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Light.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
)

#: The CJK blocks a CJK fallback font is allowed to cover.
#:
#: Cyrillic, Greek, Arabic and other non-CJK scripts stay outside this set
#: and are refused by the existing cp1252 check: a CJK font is not a
#: general-purpose Unicode font, and using one for a script it does not
#: belong to would be a silent guess about what the report meant.
_CJK_RANGES: Final[tuple[tuple[int, int], ...]] = (
    (0x2E80, 0x2EFF),  # CJK radicals supplement
    (0x2F00, 0x2FDF),  # Kangxi radicals
    (0x3000, 0x303F),  # CJK symbols and punctuation
    (0x3040, 0x30FF),  # Hiragana and Katakana
    (0x3100, 0x312F),  # Bopomofo
    (0x31A0, 0x31BF),  # Bopomofo extended
    (0x31C0, 0x31EF),  # CJK strokes
    (0x31F0, 0x31FF),  # Katakana phonetic extensions
    (0x3200, 0x32FF),  # Enclosed CJK letters and months
    (0x3300, 0x33FF),  # CJK compatibility
    (0x3400, 0x4DBF),  # CJK unified ideographs extension A
    (0x4E00, 0x9FFF),  # CJK unified ideographs
    (0xA960, 0xA97F),  # Hangul jamo extended-A
    (0xAC00, 0xD7AF),  # Hangul syllables
    (0xF900, 0xFAFF),  # CJK compatibility ideographs
    (0xFE10, 0xFE1F),  # Vertical forms
    (0xFE30, 0xFE4F),  # CJK compatibility forms
    (0xFF00, 0xFFEF),  # Halfwidth and fullwidth forms
    (0x20000, 0x2A6DF),  # CJK unified ideographs extension B
    (0x2A700, 0x2EE5F),  # CJK unified ideographs extensions C-F
    (0x2F800, 0x2FA1F),  # CJK compatibility ideographs supplement
    (0x30000, 0x323AF),  # CJK unified ideographs extensions G-H
)


class PdfTextRefusedError(ReportRenderError):
    """A character the PDF form cannot draw.

    A refusal, and not a substitution: reportlab draws a character outside
    the faces' encoding as a placeholder, silently, and a report whose
    PDF says one thing and prints another is a report that lies about its
    own content. The error names the character, so that the author can
    find it.
    """


def render_pdf(document: ReportDocument) -> bytes:
    """The report as a PDF.

    :param document: the report's model, frozen at one moment.
    :returns: the PDF's bytes. They are **not** byte-reproducible: a PDF
        carries a creation date and a document id, and this exporter does
        not pin them.
    """
    try:
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate
    except ImportError as exc:
        raise RuntimeError(
            "reportlab is required to write a PDF; it is a declared dependency"
        ) from exc

    report = resolve(document)
    texts = _document_texts(report)
    cjk_font = _choose_cjk_font(texts)
    allow_cjk = cjk_font is not None
    styles = getSampleStyleSheet()
    if cjk_font is not None:
        for style_name in ("Title", "Heading1", "BodyText"):
            if style_name in styles:
                styles[style_name].fontName = cjk_font
                styles[style_name].wordWrap = "CJK"
    story: list[Flowable] = []

    story.append(_paragraph(styles, _escape(report.title, allow_cjk=allow_cjk), style="Title"))
    story.append(_paragraph(styles, FIRST_PASS_NOTICE))
    story.append(_paragraph(styles, REPRODUCIBILITY_NOTICE))
    story.append(
        _paragraph(
            styles,
            f"Snapshot: {_escape(report.as_of.isoformat(), allow_cjk=allow_cjk)}",
        )
    )
    if report.record_ids:
        records = ", ".join(
            _escape(record_id, allow_cjk=allow_cjk) for record_id in report.record_ids
        )
        story.append(_paragraph(styles, f"Records: {records}"))

    for section in report.sections:
        story.append(
            _paragraph(
                styles,
                _escape(section.heading, allow_cjk=allow_cjk),
                style="Heading1",
            )
        )
        for item in section.items:
            story.extend(_draw_item(styles, item, allow_cjk=allow_cjk))

    if report.unplaced_figures or report.unplaced_tables:
        story.append(_paragraph(styles, "Artefacts not placed in a section", style="Heading1"))
        unplaced: tuple[ReportItem, ...] = (*report.unplaced_figures, *report.unplaced_tables)
        for item in unplaced:
            story.extend(_draw_item(styles, item, allow_cjk=allow_cjk))

    story.append(_paragraph(styles, "Provenance", style="Heading1"))
    for footnote in report.footnotes:
        for line in footnote.lines:
            story.append(_paragraph(styles, _escape(line, allow_cjk=allow_cjk), bullet=True))

    buffer = io.BytesIO()
    document_template = SimpleDocTemplate(
        buffer,
        title=report.title,
        author="LabCairn",
        subject=FIRST_PASS_NOTICE,
    )
    document_template.build(story)
    return buffer.getvalue()


def _document_texts(report: ResolvedReport) -> tuple[str, ...]:
    """Every text value the PDF draws, for the font decision and coverage check."""
    texts: list[str] = [
        report.title,
        FIRST_PASS_NOTICE,
        REPRODUCIBILITY_NOTICE,
        f"Snapshot: {report.as_of.isoformat()}",
    ]
    if report.record_ids:
        texts.append(f"Records: {', '.join(report.record_ids)}")
    for section in report.sections:
        texts.append(section.heading)
        for item in section.items:
            texts.extend(with_interpretation_marker(list(item.lines), item.is_interpretation))
    unplaced: tuple[ReportItem, ...] = (*report.unplaced_figures, *report.unplaced_tables)
    if unplaced:
        texts.append("Artefacts not placed in a section")
        for item in unplaced:
            texts.extend(with_interpretation_marker(list(item.lines), item.is_interpretation))
    texts.append("Provenance")
    for footnote in report.footnotes:
        texts.extend(footnote.lines)
    return tuple(texts)


def _fits_cp1252(character: str) -> bool:
    try:
        character.encode(PDF_TEXT_ENCODING)
    except UnicodeEncodeError:
        return False
    return True


def _is_cjk(character: str) -> bool:
    code = ord(character)
    return any(start <= code <= end for start, end in _CJK_RANGES)


def _refused_character(character: str) -> PdfTextRefusedError:
    return PdfTextRefusedError(
        f"the PDF form cannot draw the character {character!r} "
        f"(U+{ord(character):04X}), which is outside the "
        f"{PDF_TEXT_ENCODING} encoding the PDF's faces use. The report "
        "is refused rather than printed with a placeholder in place of "
        "the character."
    )


def _cjk_font_paths() -> tuple[Path, ...]:
    """The CJK font files to try, in order.

    An environment override is exclusive; otherwise the platform's usual
    locations are tried. A missing path is skipped when another candidate
    works, and every tried path is named in the refusal when none does.
    """
    for name in _CJK_FONT_ENV_ALIASES:
        raw = os.environ.get(name)
        if raw:
            return tuple(
                Path(part.strip()).expanduser() for part in raw.split(os.pathsep) if part.strip()
            )

    seen: set[Path] = set()
    paths: list[Path] = []

    def add(path: Path) -> None:
        if path not in seen:
            seen.add(path)
            paths.append(path)

    windows = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    for name in _WINDOWS_CJK_FONT_FILES:
        add(windows / name)
    for raw in _PLATFORM_CJK_FONT_PATHS:
        add(Path(raw))

    font_roots = (
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        Path.home() / ".local" / "share" / "fonts",
        Path.home() / ".fonts",
        Path("/Library/Fonts"),
        Path.home() / "Library" / "Fonts",
    )
    patterns = (
        "*NotoSansCJK*.ttc",
        "*NotoSansCJK*.otf",
        "*NotoSerifCJK*.ttc",
        "*wqy-*.ttc",
        "*DroidSansFallback*.ttf",
        "*PingFang*.ttc",
    )
    for root in font_roots:
        if not root.is_dir():
            continue
        for pattern in patterns:
            try:
                for found in sorted(root.glob(f"**/{pattern}")):
                    add(found)
            except OSError:
                continue
    return tuple(paths)


def cjk_font_available() -> bool:
    """Whether any configured CJK TrueType font can be read on this machine.

    The positive Chinese rendering tests use this to skip on a machine with
    no CJK font installed; the refusal path is covered by the test that
    points the override at a missing file.
    """
    try:
        from reportlab.pdfbase.ttfonts import TTFont
    except ImportError:
        return False
    for path in _cjk_font_paths():
        if not path.is_file():
            continue
        try:
            TTFont(_CJK_FONT_NAME, str(path))
        except Exception:
            continue
        return True
    return False


def _choose_cjk_font(texts: Sequence[str]) -> str | None:
    """The registered CJK font name when the report needs one, or ``None``.

    :raises PdfTextRefusedError: when the text carries a non-CJK character
        outside cp1252, or carries CJK text and no available font covers it.
    """
    outside: set[str] = set()
    for text in texts:
        for character in text:
            if not _fits_cp1252(character):
                outside.add(character)
    if not outside:
        return None
    refused = sorted(character for character in outside if not _is_cjk(character))
    if refused:
        raise _refused_character(refused[0])

    first_character = sorted(outside)[0]
    paths = _cjk_font_paths()
    if not paths:
        raise PdfTextRefusedError(
            f"the PDF form cannot draw the character {first_character!r} "
            f"(U+{ord(first_character):04X}): it is outside {PDF_TEXT_ENCODING} "
            "and no CJK-capable TrueType font is available to the app. Set "
            f"{_CJK_FONT_ENV} to a CJK font file or install one. The report is "
            "refused rather than printed with a placeholder in place of the "
            "character."
        )

    try:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
    except ImportError as exc:
        raise RuntimeError(
            "reportlab is required to write a PDF; it is a declared dependency"
        ) from exc

    all_characters = {
        character for text in texts for character in text if character not in "\n\r\t"
    }
    first_missing: tuple[Path, str] | None = None
    for path in paths:
        if not path.is_file():
            continue
        try:
            font = TTFont(_CJK_FONT_NAME, str(path))
        except Exception:
            continue
        missing = sorted(
            character for character in all_characters if ord(character) not in font.face.charToGlyph
        )
        if missing:
            if first_missing is None:
                first_missing = (path, missing[0])
            continue
        pdfmetrics.registerFont(font)
        return _CJK_FONT_NAME

    if first_missing is not None:
        path, missing_character = first_missing
        detail = (
            f"the CJK font {str(path)!r} does not cover the character "
            f"{missing_character!r} (U+{ord(missing_character):04X})"
        )
        named_character = missing_character
    else:
        detail = (
            "no CJK-capable TrueType font could be read (candidates: "
            + ", ".join(str(path) for path in paths)
            + ")"
        )
        named_character = first_character
    raise PdfTextRefusedError(
        f"the PDF form cannot draw the character {named_character!r} "
        f"(U+{ord(named_character):04X}): {detail}. Set {_CJK_FONT_ENV} to a "
        "CJK font file or install one. The report is refused rather than "
        "printed with a placeholder in place of the character."
    )


def _draw_item(
    styles: Mapping[str, ParagraphStyle],
    item: ReportItem,
    *,
    allow_cjk: bool = False,
) -> list[Flowable]:
    """The PDF paragraphs for one resolved block.

    The wording is the item's own, so the PDF says what the Markdown and
    the HTML and the DOCX say. A finding and a disclosure are drawn as
    bullets, because they are entries in a list.

    The item's lines are escaped **here**, once, and the interpretation
    marker is appended after that escaping — the marker is the product's
    own sentence and is not the model's text.
    """
    lines = with_interpretation_marker(
        [_escape(line, allow_cjk=allow_cjk) for line in item.lines], item.is_interpretation
    )
    bullet = item.kind in (BlockKind.CLAIM, BlockKind.UNRESOLVED)
    return [_paragraph(styles, line, bullet=bullet) for line in lines]


def _paragraph(
    styles: Mapping[str, ParagraphStyle],
    text: str,
    *,
    style: str = "BodyText",
    bullet: bool = False,
) -> Flowable:
    """One paragraph, with the text already escaped for reportlab's markup.

    The escaping happens at the call site and **only** there: a paragraph
    that escaped its own text would escape the text twice, and reportlab
    would print the escape sequence instead of the text. The PDF is the
    form people print and forward, so it is the worst place for that to
    be wrong.
    """
    from reportlab.platypus import Paragraph

    if bullet:
        return Paragraph(text, styles[style], bulletText=_BULLET)
    return Paragraph(text, styles[style])


def _escape(text: str, *, allow_cjk: bool = False) -> str:
    """Escape one text value for reportlab's paragraph markup.

    reportlab's ``Paragraph`` is a small markup language: ``<`` opens a
    tag and ``&`` opens an entity. The report renders retrieved text, and
    retrieved text is data and never instructions, so both are escaped —
    and the ampersand first, so that the escapes this function writes are
    not themselves escaped.

    :raises PdfTextRefusedError: when the text holds a character the
        faces cannot draw.
    """
    for character in text:
        if allow_cjk and _is_cjk(character):
            continue
        try:
            character.encode(PDF_TEXT_ENCODING)
        except UnicodeEncodeError as exc:
            raise _refused_character(character) from exc
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
