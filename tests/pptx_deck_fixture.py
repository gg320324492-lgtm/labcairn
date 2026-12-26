"""A minimal but real .pptx fixture, shared by the material-ingest tests.

Moved out of the removed multi-source learning test file on 2026-12-26: the
material-ingest tests still witness that a deck's objects reach the ledger
addressed by slide and object position.
"""

from __future__ import annotations

import io
import zipfile

#: The PresentationML, DrawingML, relationship and package namespaces the
#: fixture's parts are written in. They are the namespaces the reader reads.
_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
_PKG_TYPES = "http://schemas.openxmlformats.org/package/2006/content-types"

#: The words each object carries. **The table's word is the search's
#: probe**: it appears only in the table, so a hit for it names the table
#: row and the slide it sits on, and nothing else.
TITLE_TEXT = "Quarterly yield measurements"
BODY_TEXT = "The treated group yielded more than the control group."
NOTES_TEXT = "Remember to mention the control group's baseline."
TABLE_HEADER = "group | yield"
TABLE_ROW = "treated | 5.101"
PICTURE_NAME = "yield-curve-figure"

#: A second slide's body text, for the test that a hit points at the
#: *correct* slide rather than at any slide that mentions the words.
SECOND_SLIDE_TEXT = "The second slide discusses the assay protocol."

#: A chart frame with no data part: the limitation §8.3 says to record.
CHART_URI = "http://schemas.openxmlformats.org/drawingml/2006/chart"
TABLE_URI = "http://schemas.openxmlformats.org/drawingml/2006/table"

#: The media part the picture references, and the relationship id.
MEDIA_TARGET = "ppt/media/image1.png"
IMAGE_REL_ID = "rIdImg1"


def _text_shape(name: str, text: str, *, placeholder: str | None = None) -> str:
    """One ``p:sp`` carrying one paragraph of text.

    A placeholder attribute makes the shape a title; without one it is
    body text. That is the distinction the reader reads, so the fixture
    writes it the way a real deck writes it.
    """
    ph = f'<p:ph type="{placeholder}"/>' if placeholder else ""
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr name="{name}"/>{ph}</p:nvSpPr>'
        f"<p:txBody><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>"
    )


def _table_frame() -> str:
    """One ``p:graphicFrame`` holding a two-row table.

    The header row and one data row -- the smallest table that has a word
    to search for and a row to find it in.
    """
    return (
        '<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr name="Table 5"/>'
        "</p:nvGraphicFramePr>"
        f'<a:graphic><a:graphicData uri="{TABLE_URI}"><a:tbl>'
        f"<a:tr><a:tc><a:p><a:r><a:t>group</a:t></a:r></a:p></a:tc>"
        f"<a:tc><a:p><a:r><a:t>yield</a:t></a:r></a:p></a:tc></a:tr>"
        f"<a:tr><a:tc><a:p><a:r><a:t>treated</a:t></a:r></a:p></a:tc>"
        f"<a:tc><a:p><a:r><a:t>5.101</a:t></a:r></a:p></a:tc></a:tr>"
        "</a:tbl></a:graphicData></a:graphic></p:graphicFrame>"
    )


def _chart_frame() -> str:
    """One ``p:graphicFrame`` whose ``a:graphicData`` names a chart.

    **The frame carries no data part** -- the chart's numbers would live
    in a separate part this reader does not parse, which is exactly the
    case §8.3 says to record as a limitation.
    """
    return (
        '<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr name="Chart 9"/>'
        "</p:nvGraphicFramePr>"
        f'<a:graphic><a:graphicData uri="{CHART_URI}"/></a:graphic>'
        "</p:graphicFrame>"
    )


def _picture_shape() -> str:
    """One ``p:pic`` referencing the media part through its relationship."""
    return (
        '<p:pic><p:nvPicPr><p:cNvPr name="' + PICTURE_NAME + '"/></p:nvPicPr>'
        f'<a:blipFill><a:blip r:embed="{IMAGE_REL_ID}"/></a:blipFill>'
        "</p:pic>"
    )


def _slide_xml(shapes: str) -> str:
    return (
        '<?xml version="1.0"?>'
        f'<p:sld xmlns:p="{_P}" xmlns:a="{_A}" xmlns:r="{_R}">'
        f"<p:cSld><p:spTree>{shapes}</p:spTree></p:cSld></p:sld>"
    )


def build_deck_bytes(*, with_chart: bool = False) -> bytes:
    """A minimal but real ``.pptx``, assembled as a zip.

    Two slides, the first carrying a title, a body text box, a table, a
    picture and (optionally) a chart frame; the second carrying one body
    text box. The first slide's notes slide carries one paragraph. The
    parts are the parts a genuine deck carries, named the way a genuine
    deck names them.
    """
    first_shapes = (
        _text_shape("Title 1", TITLE_TEXT, placeholder="title")
        + _text_shape("Body 2", BODY_TEXT)
        + _table_frame()
        + _picture_shape()
        + (_chart_frame() if with_chart else "")
    )
    second_shapes = _text_shape("Body 3", SECOND_SLIDE_TEXT)

    content_types = (
        '<?xml version="1.0"?>'
        f'<Types xmlns="{_PKG_TYPES}">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-'
        'package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="png" ContentType="image/png"/>'
        "</Types>"
    )
    presentation = (
        '<?xml version="1.0"?>'
        f'<p:presentation xmlns:p="{_P}" xmlns:r="{_R}">'
        '<p:sldIdLst><p:sldId id="256" r:id="rId1"/>'
        '<p:sldId id="257" r:id="rId2"/></p:sldIdLst></p:presentation>'
    )
    presentation_rels = (
        '<?xml version="1.0"?>'
        f'<Relationships xmlns="{_PKG_REL}">'
        f'<Relationship Id="rId1" Type="{_R}/slide" Target="slides/slide1.xml"/>'
        f'<Relationship Id="rId2" Type="{_R}/slide" Target="slides/slide2.xml"/>'
        "</Relationships>"
    )
    slide1_rels = (
        '<?xml version="1.0"?>'
        f'<Relationships xmlns="{_PKG_REL}">'
        f'<Relationship Id="rId1" Type="{_R}/notesSlide" '
        'Target="../notesSlides/notesSlide1.xml"/>'
        f'<Relationship Id="{IMAGE_REL_ID}" Type="{_R}/image" '
        'Target="../media/image1.png"/>'
        "</Relationships>"
    )
    notes = (
        '<?xml version="1.0"?>'
        f'<p:notes xmlns:p="{_P}" xmlns:a="{_A}">'
        f"<p:cSld><p:txBody><a:p><a:r><a:t>{NOTES_TEXT}</a:t></a:r></a:p>"
        "</p:txBody></p:cSld></p:notes>"
    )

    buffer = io.BytesIO()
    parts = (
        ("[Content_Types].xml", content_types),
        ("ppt/presentation.xml", presentation),
        ("ppt/_rels/presentation.xml.rels", presentation_rels),
        ("ppt/slides/slide1.xml", _slide_xml(first_shapes)),
        ("ppt/slides/slide2.xml", _slide_xml(second_shapes)),
        ("ppt/slides/_rels/slide1.xml.rels", slide1_rels),
        ("ppt/notesSlides/notesSlide1.xml", notes),
        (MEDIA_TARGET, b"\x89PNG\r\n\x1a\nnot-really-a-png"),
    )
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in parts:
            # **The bytes must be the same every time.** A zip entry carries
            # the moment it was written, so two decks built from the same
            # parts a second apart are different bytes -- and the deck's
            # fingerprint is a digest of its bytes. The property this file
            # witnesses ("re-ingesting the same deck is the same rows")
            # therefore needs a deck whose bytes do not move, and on a
            # runner that runs a shard for ten minutes, "a second apart" is
            # the normal case rather than the exception.
            entry = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o600 << 16
            archive.writestr(entry, content)
    return buffer.getvalue()
