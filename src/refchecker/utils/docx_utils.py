"""Read Word (.docx) manuscripts for reference checking.

Shared by the CLI, bulk and WebUI paths so a .docx yields the same reference
text everywhere. Uses only the standard library (a .docx is a ZIP of XML).

What is read
  * The visible text of ``word/document.xml``, one Word paragraph per line.
    Tabs and manual line breaks become whitespace so words do not run
    together.
  * Inserted tracked changes are kept (they are part of the current text);
    deleted and moved-from text is skipped.
  * Citation-manager field instructions (Zotero, EndNote, Mendeley store
    ``ADDIN ...`` JSON in ``w:instrText``) are skipped; the rendered field
    result, which is what the reader sees, is kept.

The reference list is located by its heading paragraph ("References",
"Bibliography", "Literaturverzeichnis", "Références", ...). If no heading is
found the whole document is returned, so a file that contains only a
reference list still works.
"""

from __future__ import annotations

import re
import zipfile
import xml.etree.ElementTree as ET
from typing import List, Optional

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_W = "{" + W_NS + "}"

# Elements whose text is not part of the current document.
_SKIP_CONTAINERS = {_W + "del", _W + "moveFrom"}

REFERENCE_HEADINGS = {
    # English
    "references", "reference list", "references cited", "bibliography", "works cited",
    "literature cited", "literature", "sources", "cited literature",
    # German, French, Spanish, Portuguese, Italian, Dutch
    "literatur", "literaturverzeichnis", "quellenverzeichnis", "quellen",
    "références", "references bibliographiques", "références bibliographiques", "bibliographie",
    "referencias", "referencias bibliográficas", "bibliografía", "bibliografia",
    "referências", "referências bibliográficas", "riferimenti bibliografici",
    "literatuur", "literatuurlijst", "referenties",
}
# Headings that end a reference list when they follow it.
_END_HEADINGS = re.compile(
    r"^(appendix|appendices|anhang|annexe|apéndice|apêndice|tables?|figures?|figure captions|"
    r"supplementary|supplemental|footnotes|endnotes|author note|acknowledg)",
    re.IGNORECASE,
)


class DocxReadError(ValueError):
    """Raised when a file is not a readable .docx document."""


def _paragraph_text(p: ET.Element) -> str:
    parts: List[str] = []

    def walk(el: ET.Element) -> None:
        if el.tag in _SKIP_CONTAINERS:
            return
        if el.tag == _W + "t" and el.text:
            parts.append(el.text)
        elif el.tag in (_W + "tab", _W + "ptab"):
            parts.append("\t")
        elif el.tag in (_W + "br", _W + "cr"):
            parts.append("\n")
        elif el.tag == _W + "noBreakHyphen":
            parts.append("-")
        # w:instrText (field codes) and w:delText are ignored implicitly.
        for child in el:
            walk(child)

    walk(p)
    return "".join(parts)


def extract_docx_paragraphs(path: str) -> List[str]:
    """Return the visible paragraphs of a .docx body, in order."""
    try:
        with zipfile.ZipFile(path) as zf:
            with zf.open("word/document.xml") as fh:
                root = ET.parse(fh).getroot()
    except KeyError as exc:
        raise DocxReadError("not a Word document (no word/document.xml)") from exc
    except zipfile.BadZipFile as exc:
        raise DocxReadError("not a .docx file (not a ZIP archive); old .doc files are not supported") from exc
    except ET.ParseError as exc:
        raise DocxReadError(f"Word document XML could not be parsed: {exc}") from exc

    body = root.find(_W + "body")
    if body is None:
        return []
    paragraphs: List[str] = []
    for p in body.iter(_W + "p"):
        paragraphs.append(_paragraph_text(p).strip())
    return paragraphs


def extract_docx_text(path: str) -> str:
    """Return the visible text of a .docx, one paragraph per line."""
    return "\n".join(extract_docx_paragraphs(path))


def _normalise_heading(text: str) -> str:
    t = re.sub(r"^\s*(\d+(\.\d+)*\.?|[ivxlc]+\.)\s+", "", text.strip(), flags=re.IGNORECASE)
    return t.strip().rstrip(":").strip().lower()


def find_reference_section(paragraphs: List[str]) -> Optional[List[str]]:
    """Return the paragraphs after the last reference-list heading, or None."""
    start = None
    for i, para in enumerate(paragraphs):
        if len(para) <= 60 and _normalise_heading(para) in REFERENCE_HEADINGS:
            start = i  # keep the last one: a "References" heading in the
            #           table of contents or body comes before the real list
    if start is None:
        return None
    section: List[str] = []
    for para in paragraphs[start + 1:]:
        if para and len(para) <= 60 and _END_HEADINGS.match(para.strip()):
            break
        section.append(para)
    return section


def extract_docx_references_text(path: str) -> str:
    """Return the reference-list text of a .docx manuscript.

    References are separated by blank lines (one Word paragraph each), which
    is how APA and most author-year styles lay out a reference list.
    Falls back to the whole document when no reference heading is found.
    """
    paragraphs = extract_docx_paragraphs(path)
    section = find_reference_section(paragraphs)
    chosen = section if section else paragraphs
    return "\n\n".join(p for p in chosen if p)
