"""Tests for the deterministic author-year (APA) reference parser."""

import pytest

from refchecker.utils.apa_parser import (
    looks_like_author_year_list,
    parse_author_year_reference,
    parse_author_year_references,
    parse_authors,
    split_author_year_entries,
)

ARTICLE = ("Milgram, S. (1963). Behavioral study of obedience. Journal of Abnormal and Social "
           "Psychology, 67(4), 371–378. https://doi.org/10.1037/h0040525")
BOOK = "Bowlby, J. (1969). Attachment and loss: Vol. 1. Attachment. Basic Books."
CHAPTER = ("Tajfel, H., & Turner, J. C. (1979). An integrative theory of intergroup conflict. "
           "In W. G. Austin & S. Worchel (Eds.), The social psychology of intergroup relations "
           "(pp. 33–47). Brooks/Cole.")


def test_journal_article():
    r = parse_author_year_reference(ARTICLE)
    assert r["authors"] == ["Milgram, S."]
    assert r["year"] == 1963
    assert r["title"] == "Behavioral study of obedience"
    assert r["venue"] == "Journal of Abnormal and Social Psychology"
    assert (r["volume"], r["issue"], r["pages"]) == ("67", "4", "371–378")
    assert r["doi"] == "10.1037/h0040525"
    assert r["publication_type"] == "article"


def test_book_with_volume_in_title():
    r = parse_author_year_reference(BOOK)
    assert r["title"] == "Attachment and loss: Vol. 1. Attachment"
    assert r["publisher"] == "Basic Books"
    assert r["venue"] == ""
    assert r["publication_type"] == "book"


def test_book_edition_is_removed_from_title():
    r = parse_author_year_reference(
        "Cohen, J. (1988). Statistical power analysis for the behavioral sciences (2nd ed.). "
        "Lawrence Erlbaum Associates.")
    assert r["title"] == "Statistical power analysis for the behavioral sciences"
    assert r["publisher"] == "Lawrence Erlbaum Associates"


def test_chapter_in_edited_book():
    r = parse_author_year_reference(CHAPTER)
    assert r["authors"] == ["Tajfel, H.", "Turner, J. C."]
    assert r["title"] == "An integrative theory of intergroup conflict"
    assert r["venue"] == "The social psychology of intergroup relations"
    assert r["editors"] == ["Austin, W. G.", "Worchel, S."]
    assert r["pages"] == "33–47"
    assert r["publisher"] == "Brooks/Cole"
    assert r["publication_type"] == "chapter"


def test_chapter_with_series_volume():
    r = parse_author_year_reference(
        "Baddeley, A. D., & Hitch, G. (1974). Working memory. In G. H. Bower (Ed.), Psychology of "
        "learning and motivation (Vol. 8, pp. 47–89). Academic Press. "
        "https://doi.org/10.1016/S0079-7421(08)60452-1")
    assert r["title"] == "Working memory"
    assert r["volume"] == "8"
    assert r["doi"] == "10.1016/S0079-7421(08)60452-1"


def test_group_author_and_many_authors():
    assert parse_authors("American Psychological Association.") == ["American Psychological Association"]
    names = parse_authors("Hagger, M. S., Chatzisarantis, N. L. D., Alberts, H., ... Zwienenberg, M.")
    assert names == ["Hagger, M. S.", "Chatzisarantis, N. L. D.", "Alberts, H.", "…", "Zwienenberg, M."]


def test_truncated_apa7_author_list_is_not_a_count_mismatch():
    """APA 7 elides authors 20..n-1; the checker must read that as 'et al.'."""
    from refchecker.utils.text_utils import compare_authors
    full = [f"Author{i} Person" for i in range(1, 43)]
    cited = ", ".join(f"Author{i}, P." for i in range(1, 20)) + ", ... Author42, P."
    names = parse_authors(cited)
    assert names[19] == "…" and len(names) == 21
    ok, msg = compare_authors(names, full)
    assert ok, msg


def test_hyphenated_and_accented_names():
    assert parse_authors("Lee, J.-Y., Muñiz, J., & van Doorn, J.") == ["Lee, J.-Y.", "Muñiz, J.", "van Doorn, J."]


def test_title_with_part_number_and_question_mark():
    r = parse_author_year_reference(
        "Shiffrin, R. M., & Schneider, W. (1977). Controlled and automatic human information processing: "
        "II. Perceptual learning, automatic attending and a general theory. Psychological Review, 84(2), 127–190.")
    assert r["title"].startswith("Controlled and automatic human information processing: II. Perceptual")
    assert r["venue"] == "Psychological Review"
    r = parse_author_year_reference(
        "Henrich, J., Heine, S. J., & Norenzayan, A. (2010). The weirdest people in the world? "
        "Behavioral and Brain Sciences, 33(2–3), 61–83.")
    assert r["title"] == "The weirdest people in the world?"
    assert r["venue"] == "Behavioral and Brain Sciences"


def test_article_number_instead_of_pages_and_bare_doi():
    r = parse_author_year_reference(
        "Lakens, D. (2013). Calculating and reporting effect sizes. Frontiers in Psychology, 4, 863. "
        "doi:10.3389/fpsyg.2013.00863")
    assert (r["venue"], r["volume"], r["pages"]) == ("Frontiers in Psychology", "4", "863")
    assert r["doi"] == "10.3389/fpsyg.2013.00863"


def test_preprint():
    r = parse_author_year_reference(
        "Yarkoni, T. (2019). The generalizability crisis. PsyArXiv. https://doi.org/10.31234/osf.io/jqw35")
    assert r["publication_type"] == "preprint"
    assert r["venue"] == "PsyArXiv"


def test_year_variants():
    assert parse_author_year_reference("Smith, A. (2020a). A title here. Some Publisher.")["year"] == 2020
    assert parse_author_year_reference("Smith, A. (2020, May 3). A title here. Some Publisher.")["year"] == 2020
    nd = parse_author_year_reference("World Health Organization. (n.d.). Depression fact sheet. WHO.")
    assert nd is not None and nd["year"] is None
    assert parse_author_year_reference("Ebbinghaus, H. (1885). Über das Gedächtnis. Duncker & Humblot.")["year"] == 1885


def test_wrapped_lines_without_blank_lines():
    text = (
        "Milgram, S. (1963). Behavioral study of obedience. Journal of Abnormal and\n"
        "    Social Psychology, 67(4), 371–378.\n"
        "Bowlby, J. (1969). Attachment and loss: Vol. 1. Attachment. Basic\n"
        "    Books.\n"
    )
    entries = split_author_year_entries(text)
    assert len(entries) == 2
    refs = parse_author_year_references(text)
    assert [r["title"] for r in refs] == ["Behavioral study of obedience", "Attachment and loss: Vol. 1. Attachment"]
    assert refs[0]["venue"] == "Journal of Abnormal and Social Psychology"


def test_blank_line_separated_paragraphs():
    refs = parse_author_year_references("\n\n".join([ARTICLE, BOOK, CHAPTER]))
    assert [r["publication_type"] for r in refs] == ["article", "book", "chapter"]


def test_detection():
    assert looks_like_author_year_list("\n\n".join([ARTICLE, BOOK]))
    assert not looks_like_author_year_list("[1] A. Vaswani et al. Attention is all you need. NeurIPS, 2017.\n"
                                           "[2] K. He et al. Deep residual learning. CVPR, 2016.")
    assert not looks_like_author_year_list("This is a paragraph of body text with no references in it.")


@pytest.mark.parametrize("text", [
    "Not a reference at all.",
    "(1963). Missing authors. Journal, 1(1), 1-2.",
    "Milgram, S. 1963. Harvard style without parentheses. Journal, 67, 371.",
])
def test_unreadable_entries_are_skipped_not_guessed(text):
    assert parse_author_year_reference(text) is None


def test_cli_parse_references_uses_apa_parser_without_llm():
    from refchecker.core.refchecker import ArxivReferenceChecker
    checker = ArxivReferenceChecker(llm_config={"disabled": True}, enable_parallel=False)
    refs = checker.parse_references("\n\n".join([ARTICLE, BOOK, CHAPTER]))
    assert len(refs) == 3
    assert refs[0]["title"] == "Behavioral study of obedience"
    assert refs[0]["doi"] == "10.1037/h0040525"
    assert not checker.fatal_error
