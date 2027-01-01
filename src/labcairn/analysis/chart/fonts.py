"""CJK font fallback for chart rendering.

The chart renderer's declared font is ``DejaVu Sans``, which matplotlib
bundles and which covers Latin text. It does not carry CJK glyphs, so a
figure whose title, labels or caption contain Chinese would otherwise be
drawn with missing-glyph warnings and empty boxes. This module chooses a
CJK-capable font already installed on the machine -- the same candidate
locations and environment-override strategy the PDF report form uses -- and
refuses the figure when no available font covers every character it must
draw.

No font is shipped in the repository or the build: the selected font is a
property of the machine and is recorded in the manifest's ``font_families``.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

__all__ = [
    "CjkFont",
    "CjkFontRefusedError",
    "cjk_font_available",
    "cjk_font_paths",
    "select_cjk_font",
]

#: The environment variable naming a CJK-capable font file for charts.
#:
#: An override is exclusive: when set, only the named font (or the
#: os.pathsep-separated list of fonts) is tried, so a machine can pin its
#: font and a test can exercise the refusal path without touching the host's
#: font directories. The generic and PDF spellings are accepted too, so a
#: machine that already configured a CJK font for reports needs no second
#: setting.
_CJK_FONT_ENV: Final[str] = "LABCAIRN_CHART_CJK_FONT"
_CJK_FONT_ENV_ALIASES: Final[tuple[str, ...]] = (
    _CJK_FONT_ENV,
    "LABCAIRN_CJK_FONT",
    "LABCAIRN_PDF_CJK_FONT",
)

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

_PLATFORM_CJK_FONT_PATHS: Final[tuple[str, ...]] = (
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    "/usr/share/fonts/truetype/arphic/uming.ttc",
    "/usr/share/fonts/truetype/arphic/ukai.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Light.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
)

_CJK_RANGES: Final[tuple[tuple[int, int], ...]] = (
    (0x2E80, 0x2EFF),
    (0x2F00, 0x2FDF),
    (0x3000, 0x303F),
    (0x3040, 0x30FF),
    (0x3100, 0x312F),
    (0x31A0, 0x31BF),
    (0x31C0, 0x31EF),
    (0x31F0, 0x31FF),
    (0x3200, 0x32FF),
    (0x3300, 0x33FF),
    (0x3400, 0x4DBF),
    (0x4E00, 0x9FFF),
    (0xA960, 0xA97F),
    (0xAC00, 0xD7AF),
    (0xF900, 0xFAFF),
    (0xFE10, 0xFE1F),
    (0xFE30, 0xFE4F),
    (0xFF00, 0xFFEF),
    (0x20000, 0x2A6DF),
    (0x2A700, 0x2EE5F),
    (0x2F800, 0x2FA1F),
    (0x30000, 0x323AF),
)


class CjkFontRefusedError(RuntimeError):
    """The figure's text needs a CJK font, and none can draw it."""


@dataclass(frozen=True, slots=True)
class CjkFont:
    """A CJK font selected for one figure."""

    path: Path
    family: str


def _is_cjk(character: str) -> bool:
    code = ord(character)
    return any(start <= code <= end for start, end in _CJK_RANGES)


def has_cjk(texts: Sequence[str]) -> bool:
    """Whether any text carries a character in the CJK blocks."""
    return any(_is_cjk(character) for text in texts for character in text)


def cjk_font_paths() -> tuple[Path, ...]:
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
    """Whether any configured CJK font can be read on this machine."""
    try:
        from matplotlib import ft2font
    except ImportError:
        return False
    for path in cjk_font_paths():
        if not path.is_file():
            continue
        try:
            font = ft2font.FT2Font(str(path))
        except Exception:
            continue
        if ord("\u4e2d") in font.get_charmap():
            return True
    return False


def _refusal(detail: str) -> str:
    return (
        f"{detail}. The figure is refused rather than drawn with missing glyphs or "
        f"placeholders. Install a CJK-capable font or set {_CJK_FONT_ENV} (also "
        "accepted: LABCAIRN_CJK_FONT, LABCAIRN_PDF_CJK_FONT) to a CJK font file."
    )


def select_cjk_font(texts: Sequence[str]) -> CjkFont | None:
    """The CJK font that covers every character in *texts*, or ``None``.

    ``None`` means the texts carry no CJK character and the declared
    ``DejaVu Sans`` family stays in force. A text that needs CJK and cannot
    be covered by an available font raises :class:`CjkFontRefusedError` with
    the uncovered character and the font that was tried.
    """
    characters = {character for text in texts for character in text if character not in "\n\r\t"}
    if not any(_is_cjk(character) for character in characters):
        return None

    try:
        from matplotlib import font_manager, ft2font
    except ImportError as error:
        raise CjkFontRefusedError(_refusal(f"matplotlib is not available: {error}")) from error

    paths = cjk_font_paths()
    if not paths:
        first = sorted(character for character in characters if _is_cjk(character))[0]
        raise CjkFontRefusedError(
            _refusal(
                f"the chart cannot draw the CJK character {first!r} (U+{ord(first):04X}) and "
                "no CJK-capable font candidate is configured"
            )
        )

    first_missing: tuple[Path, str] | None = None
    for path in paths:
        if not path.is_file():
            continue
        try:
            font = ft2font.FT2Font(str(path))
            charmap = font.get_charmap()
        except Exception:
            continue
        missing = sorted(character for character in characters if ord(character) not in charmap)
        if missing:
            if first_missing is None:
                first_missing = (path, missing[0])
            continue
        try:
            family = font_manager.FontProperties(fname=str(path)).get_name()
            font_manager.fontManager.addfont(str(path))
        except Exception:
            continue
        return CjkFont(path=path, family=family)

    if first_missing is not None:
        path, missing_character = first_missing
        raise CjkFontRefusedError(
            _refusal(
                f"the chart cannot draw the character {missing_character!r} "
                f"(U+{ord(missing_character):04X}): the CJK font {str(path)!r} does not cover it"
            )
        )
    first = sorted(character for character in characters if _is_cjk(character))[0]
    raise CjkFontRefusedError(
        _refusal(
            f"the chart cannot draw the CJK character {first!r} (U+{ord(first):04X}) and "
            "no CJK-capable font could be read (candidates: "
            + ", ".join(str(path) for path in paths)
            + ")"
        )
    )
