"""A cited book must not be "verified" against a journal's review of it.

Title search for classic books (Bandura 1977, Bowlby 1969, Allport 1954, ...)
often returns a book review: same title, the reviewer as author, the journal
as venue. Comparing the citation with that record reported author, venue and
year errors on correct references.
"""

from refchecker.checkers.enhanced_hybrid_checker import (
    EnhancedHybridReferenceChecker,
    _cited_as_book,
    _record_is_journal_item,
)


def _guard(reference, record):
    checker = EnhancedHybridReferenceChecker.__new__(EnhancedHybridReferenceChecker)
    return checker._is_wrong_paper_match(reference, record, [], "CrossRef")


BOOK = {
    "title": "Social learning theory",
    "authors": ["Bandura, A."],
    "year": 1977,
    "journal": "",
    "bibtex_type": "book",
    "publisher": "Prentice Hall",
}

CROSSREF_REVIEW = {
    "title": "Social Learning Theory",
    "authors": [{"name": "W. David Pierce"}, {"name": "Albert Bandura"}],
    "year": 1977,
    "type": "journal-article",
    "container-title": "Canadian Journal of Sociology / Cahiers canadiens de sociologie",
    "venue": "Canadian Journal of Sociology / Cahiers canadiens de sociologie",
    "doi": "10.2307/3340060",
}

S2_REVIEW = {
    "title": "Attachment and Loss. Vol. 1. Attachment",
    "authors": [{"name": "G. W. Rever"}],
    "year": 1972,
    "venue": "",
    "journal": {"name": "Psychosomatic Medicine", "volume": "34", "pages": "562-563"},
    "publicationTypes": None,
}

CROSSREF_MONOGRAPH = {
    "title": "Mindblindness",
    "authors": [{"name": "Simon Baron-Cohen"}],
    "year": 1995,
    "type": "monograph",
    "container-title": "",
    "venue": "",
    "publisher": "The MIT Press",
}


def test_book_matched_to_crossref_review_is_rejected():
    assert _guard(BOOK, CROSSREF_REVIEW) is True


def test_book_matched_to_semantic_scholar_review_is_rejected():
    book = dict(BOOK, title="Attachment and loss: Vol. 1. Attachment", authors=["Bowlby, J."], year=1969)
    assert _guard(book, S2_REVIEW) is True


def test_book_matched_to_book_record_is_kept():
    book = dict(BOOK, title="Mindblindness: An essay on autism and theory of mind",
                authors=["Baron-Cohen, S."], year=1995, publisher="MIT Press")
    assert _guard(book, CROSSREF_MONOGRAPH) is False


def test_book_with_matching_doi_is_never_rejected():
    book = dict(BOOK, doi="10.2307/3340060")
    assert _guard(book, CROSSREF_REVIEW) is False


def test_article_matched_to_journal_article_is_unaffected():
    article = {
        "title": "Behavioral study of obedience",
        "authors": ["Milgram, S."],
        "year": 1963,
        "journal": "Journal of Abnormal and Social Psychology",
        "bibtex_type": "article",
    }
    record = {
        "title": "Behavioral study of obedience",
        "authors": [{"name": "Stanley Milgram"}],
        "year": 1963,
        "type": "journal-article",
        "container-title": "The Journal of Abnormal and Social Psychology",
        "venue": "The Journal of Abnormal and Social Psychology",
    }
    assert _guard(article, record) is False


def test_cited_as_book_detection():
    assert _cited_as_book({"bibtex_type": "book"})
    assert _cited_as_book({"publication_type": "book"})  # APA / text parsers
    assert _cited_as_book({"publisher": "Wiley", "journal": ""})
    assert not _cited_as_book({"bibtex_type": "incollection", "publisher": "Academic Press"})
    assert not _cited_as_book({"bibtex_type": "article", "journal": "Psychological Review"})
    assert not _cited_as_book({"publisher": "APA", "journal": "American Psychologist"})


def test_record_is_journal_item_detection():
    assert _record_is_journal_item(CROSSREF_REVIEW)
    assert _record_is_journal_item(S2_REVIEW)
    assert not _record_is_journal_item(CROSSREF_MONOGRAPH)
    assert not _record_is_journal_item({"type": "book", "venue": "Lecture Notes in Psychology"})
    assert not _record_is_journal_item({"publicationTypes": ["Book"], "journal": {"name": "X"}})
    assert not _record_is_journal_item({"title": "No venue at all"})
