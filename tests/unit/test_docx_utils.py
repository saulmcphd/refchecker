"""Tests for Word (.docx) manuscript input.

Covers the shared reader (refchecker.utils.docx_utils), the CLI path
(resolve_input_spec + extract_bibliography) and the WebUI conversion
(backend.main._maybe_convert_to_text), which must all yield the same
reference text for the same file.
"""

import zipfile
from pathlib import Path

import pytest

from refchecker.utils.docx_utils import (
    DocxReadError,
    extract_docx_paragraphs,
    extract_docx_references_text,
    find_reference_section,
)

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _p(inner: str) -> str:
    return f"<w:p>{inner}</w:p>"


def _r(text: str) -> str:
    return f'<w:r><w:t xml:space="preserve">{text}</w:t></w:r>'


def make_docx(path: Path, body_xml: str) -> Path:
    document = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W}"><w:body>{body_xml}</w:body></w:document>'
    )
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr("word/document.xml", document)
    return path


REF1 = ("Milgram, S. (1963). Behavioral study of obedience. Journal of Abnormal and "
        "Social Psychology, 67(4), 371-378. https://doi.org/10.1037/h0040525")
REF2 = ("Bowlby, J. (1969). Attachment and loss: Vol. 1. Attachment. Basic Books.")
REF3 = ("Miller, G. A. (1956). The magical number seven, plus or minus two: Some limits on our "
        "capacity for processing information. Psychological Review, 63(2), 81-97. "
        "https://doi.org/10.1037/h0043158")


@pytest.fixture
def manuscript(tmp_path):
    body = "".join([
        _p(_r("Obedience and attachment")),
        _p(_r("Contents")),
        _p(_r("References")),  # table-of-contents entry: not the real list
        _p(_r("Introduction")),
        _p(_r("Milgram (1963) showed") + "<w:r><w:tab/></w:r>" + _r("that people obey.")),
        _p(_r("References")),
        _p(_r(REF1)),
        _p(_r(REF2)),
        _p(_r(REF3)),
        _p(_r("Appendix A")),
        _p(_r("Questionnaire items, not references.")),
    ])
    return make_docx(tmp_path / "paper.docx", body)


def test_paragraphs_keep_tabs_and_breaks(tmp_path):
    body = _p(_r("one") + "<w:r><w:tab/></w:r>" + _r("two") + "<w:r><w:br/></w:r>" + _r("three"))
    paras = extract_docx_paragraphs(str(make_docx(tmp_path / "a.docx", body)))
    assert paras == ["one\ttwo\nthree"]


def test_deleted_text_and_field_codes_are_skipped(tmp_path):
    body = _p(
        _r("Kept ")
        + '<w:del w:id="1" w:author="x"><w:r><w:delText>deleted </w:delText></w:r></w:del>'
        + '<w:moveFrom w:id="2" w:author="x"><w:r><w:t>moved-away </w:t></w:r></w:moveFrom>'
        + '<w:ins w:id="3" w:author="x"><w:r><w:t>inserted </w:t></w:r></w:ins>'
        + '<w:r><w:instrText> ADDIN ZOTERO_ITEM CSL_CITATION {"json": true} </w:instrText></w:r>'
        + _r("(Milgram, 1963)")
    )
    paras = extract_docx_paragraphs(str(make_docx(tmp_path / "b.docx", body)))
    assert paras == ["Kept inserted (Milgram, 1963)"]


def test_reference_section_uses_last_heading_and_stops_at_appendix(manuscript):
    text = extract_docx_references_text(str(manuscript))
    assert text.split("\n\n") == [REF1, REF2, REF3]


def test_non_english_heading(tmp_path):
    body = _p(_r("Einleitung")) + _p(_r("Literaturverzeichnis")) + _p(_r(REF2))
    assert extract_docx_references_text(str(make_docx(tmp_path / "c.docx", body))) == REF2


def test_numbered_heading():
    assert find_reference_section(["Body", "7. References", REF1]) == [REF1]


def test_reference_only_document_falls_back_to_whole_text(tmp_path):
    body = _p(_r(REF1)) + _p("") + _p(_r(REF2))
    assert extract_docx_references_text(str(make_docx(tmp_path / "d.docx", body))) == f"{REF1}\n\n{REF2}"


def test_not_a_docx_raises_clear_error(tmp_path):
    bad = tmp_path / "old.docx"
    bad.write_bytes(b"\xd0\xcf\x11\xe0 legacy .doc bytes")
    with pytest.raises(DocxReadError, match="old .doc"):
        extract_docx_paragraphs(str(bad))


# --- CLI path ----------------------------------------------------------------

def test_cli_accepts_docx(manuscript):
    from refchecker.core.refchecker import resolve_input_spec
    paper_id, local = resolve_input_spec(str(manuscript))
    assert paper_id is None and local == str(manuscript)


def test_cli_extracts_references_from_docx(manuscript, monkeypatch):
    """The CLI hands the shared parser exactly the reference-list text.

    The parser itself is exercised elsewhere; without an LLM it currently
    handles BibTeX and numbered lists only, so it is stubbed here to test
    the .docx wiring in isolation.
    """
    from refchecker.core.refchecker import ArxivReferenceChecker
    checker = ArxivReferenceChecker(llm_config={"disabled": True}, enable_parallel=False)
    seen = {}

    def fake_parse(text, *args, **kwargs):
        seen["text"] = text
        return [{"title": t} for t in text.split("\n\n")]

    monkeypatch.setattr(checker, "parse_references", fake_parse)
    paper = checker._create_local_file_paper(str(manuscript))
    assert paper.is_docx and not paper.is_text_refs
    refs = checker.extract_bibliography(paper)
    assert checker.last_bibliography_extraction_method == "docx"
    assert seen["text"] == extract_docx_references_text(str(manuscript))
    assert len(refs) == 3


def test_cli_reports_unreadable_docx(tmp_path):
    from refchecker.core.refchecker import ArxivReferenceChecker
    bad = tmp_path / "broken.docx"
    bad.write_bytes(b"not a zip")
    checker = ArxivReferenceChecker(llm_config={"disabled": True}, enable_parallel=False)
    paper = checker._create_local_file_paper(str(bad))
    assert checker.extract_bibliography(paper) == []
    assert checker.fatal_error


# --- WebUI path parity ---------------------------------------------------------

def test_webui_conversion_matches_cli_text(manuscript):
    main = pytest.importorskip("backend.main")
    converted = main._maybe_convert_to_text(Path(manuscript))
    assert converted is not None
    assert converted.read_text(encoding="utf-8") == extract_docx_references_text(str(manuscript))
