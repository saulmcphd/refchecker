"""Open Library confirms cited books that article databases do not hold."""

from unittest.mock import Mock

import pytest

from refchecker.checkers.open_library import OpenLibraryChecker


def _checker(docs):
    checker = OpenLibraryChecker()
    response = Mock(status_code=200)
    response.json.return_value = {"docs": docs}
    checker.session.get = Mock(return_value=response)
    return checker


EBBINGHAUS = {
    "key": "/works/OL1533463W",
    "title": "Über das Gedächtnis",
    "author_name": ["Hermann Ebbinghaus"],
    "first_publish_year": 1885,
    "publish_year": [1987, 1964, 1998, 1913, 1885],
}

BANDURA = {
    "key": "/works/OL3356971W",
    "title": "Social learning theory",
    "author_name": ["Albert Bandura"],
    "first_publish_year": 1971,
    "publish_year": [1977, 1971],
    "publisher": ["Prentice Hall", "General Learning Press"],
}


def _book(title, authors, year):
    return {"title": title, "authors": authors, "year": year, "bibtex_type": "book"}


def test_non_english_book_is_verified():
    ref = _book("Über das Gedächtnis: Untersuchungen zur experimentellen Psychologie", ["Ebbinghaus, H."], 1885)
    data, errors, url = _checker([EBBINGHAUS]).verify_reference(ref)
    assert data is not None and errors == []
    assert data["_matched_database"] == "Open Library"
    assert url == "https://openlibrary.org/works/OL1533463W"


def test_any_recorded_edition_year_counts():
    data, errors, _ = _checker([BANDURA]).verify_reference(_book("Social learning theory", ["Bandura, A."], 1977))
    assert data is not None and errors == []
    assert data["year"] == 1977


def test_year_matching_no_edition_is_a_warning_not_a_rejection():
    data, errors, _ = _checker([BANDURA]).verify_reference(_book("Social learning theory", ["Bandura, A."], 1980))
    assert data is not None
    assert [e.get("warning_type") for e in errors] == ["year"]
    assert errors[0]["ref_year_correct"] == 1977


def test_different_first_author_is_not_verified():
    ref = _book("Social learning theory", ["Rotter, J. B."], 1977)
    data, errors, url = _checker([BANDURA]).verify_reference(ref)
    assert (data, errors, url) == (None, [], None)


def test_loosely_similar_title_is_not_verified():
    ref = _book("Social cognitive theory of learning", ["Bandura, A."], 1977)
    data, _, _ = _checker([BANDURA]).verify_reference(ref)
    assert data is None


def test_author_order_swap_is_reported():
    doc = {"key": "/works/X", "title": "Cognitive therapy of depression",
           "author_name": ["Aaron T. Beck", "A. John Rush", "Brian F. Shaw", "Gary Emery"],
           "publish_year": [1979]}
    ref = _book("Cognitive therapy of depression", ["Rush, A. J.", "Beck, A. T."], 1979)
    data, errors, _ = _checker([doc]).verify_reference(ref)
    assert data is not None
    assert [e.get("warning_type") for e in errors] == ["author"]


def test_network_failure_returns_no_match():
    import requests
    checker = OpenLibraryChecker()
    checker.session.get = Mock(side_effect=requests.ConnectionError("offline"))
    assert checker.verify_reference(_book("Social learning theory", ["Bandura, A."], 1977)) == (None, [], None)


@pytest.mark.parametrize("ref", [
    {"title": "", "authors": ["Bandura, A."], "year": 1977},
    {"title": "Social learning theory", "authors": [], "year": 1977},
])
def test_incomplete_reference_is_skipped_without_a_request(ref):
    checker = _checker([BANDURA])
    assert checker.verify_reference(ref) == (None, [], None)
    checker.session.get.assert_not_called()


def test_hybrid_checker_only_asks_open_library_for_books():
    from refchecker.checkers.enhanced_hybrid_checker import EnhancedHybridReferenceChecker

    hybrid = EnhancedHybridReferenceChecker(
        enable_openalex=False, enable_crossref=False, enable_arxiv_citation=False,
        enable_acl_anthology=False, enable_paperclip=False,
    )
    for name in ("semantic_scholar", "dblp", "openreview", "official_proceedings",
                 "institutional_reports", "datacite"):
        if getattr(hybrid, name, None) is not None:
            setattr(hybrid, name, Mock(verify_reference=Mock(return_value=(None, [], None))))
    hybrid.open_library = Mock(verify_reference=Mock(return_value=(
        {"title": "Social learning theory", "authors": ["Albert Bandura"], "year": 1977,
         "_matched_database": "Open Library"}, [], "https://openlibrary.org/works/OL3356971W")))

    article = {"title": "Behavioral study of obedience", "authors": ["Milgram, S."], "year": 1963,
               "journal": "Journal of Abnormal and Social Psychology", "bibtex_type": "article"}
    hybrid.verify_reference(article)
    hybrid.open_library.verify_reference.assert_not_called()

    data, _errors, url = hybrid.verify_reference(_book("Social learning theory", ["Bandura, A."], 1977))
    hybrid.open_library.verify_reference.assert_called_once()
    assert data["_matched_database"] == "Open Library"
    assert url == "https://openlibrary.org/works/OL3356971W"


FLOW = {"key": "/works/OL1", "title": "Flow", "author_name": ["Mihaly Csikszentmihalyi"],
        "publish_year": [1990, 1991, 1997]}


def test_one_word_main_title_needs_a_matching_edition_year():
    ref = _book("Flow: The psychology of optimal experience", ["Csikszentmihalyi, M."], 1990)
    data, errors, _ = _checker([FLOW]).verify_reference(ref)
    assert data is not None and errors == []
    ref_wrong_year = dict(ref, year=1985)
    data, _, _ = _checker([FLOW]).verify_reference(ref_wrong_year)
    assert data is None
