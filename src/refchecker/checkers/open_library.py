#!/usr/bin/env python3
"""
Open Library checker: a last-resort source for books.

Crossref, OpenAlex and Semantic Scholar index journal articles well but
books poorly, especially older books, books without a DOI and books
in languages other than English. In a labelled psychology benchmark (164
real references), about half of the correct book citations were reported
as errors or "unverified" because no article database held the book, or
because a database returned a journal's review of the book instead.

Open Library (https://openlibrary.org, Internet Archive) has a free,
unauthenticated search API over catalogue records that lists every
edition's publication year. This checker asks it for a cited *book* only
after every other source has failed, and confirms the book when:

- the title matches (counting Open Library's separate subtitle, or the
  cited title's main part before a colon);
- the cited first author's surname appears among the record's authors.

When the title and author match but the cited year matches none of the
recorded editions, it returns the record with a year *warning*.

Usage:
    from refchecker.checkers.open_library import OpenLibraryChecker

    checker = OpenLibraryChecker()
    verified_data, errors, url = checker.verify_reference(reference)
"""

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

import requests

from refchecker.utils.error_utils import format_year_mismatch
from refchecker.utils.text_utils import calculate_title_similarity, normalize_diacritics_simple

logger = logging.getLogger(__name__)

API_URL = "https://openlibrary.org/search.json"
FIELDS = "key,title,subtitle,author_name,first_publish_year,publish_year,publisher,language"
BASE_URL = "https://openlibrary.org"

# Book titles are short and generic ("Cognitive psychology"), so the title
# has to match closely AND the first author has to match.
TITLE_MATCH_THRESHOLD = 0.9


def _norm(text: str) -> str:
    text = normalize_diacritics_simple(str(text or "").lower())
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _surname(name: str) -> str:
    """Surname from "Bandura, A." or "Albert Bandura"."""
    name = str(name or "").strip()
    if not name:
        return ""
    if "," in name:
        return _norm(name.split(",", 1)[0])
    parts = _norm(name).split()
    return parts[-1] if parts else ""


def _title_score(cited: str, doc: Dict[str, Any], cited_year: int = 0) -> float:
    title = str(doc.get("title") or "")
    if not title:
        return 0.0
    subtitle = str(doc.get("subtitle") or "")
    candidates = [title]
    if subtitle:
        candidates.append(f"{title}: {subtitle}")
    cited_forms = [cited]
    head = cited.split(":", 1)[0].strip()
    # "Attachment and loss: Vol. 1. Attachment" is often catalogued as
    # "Attachment and loss", and "Flow: The psychology of optimal
    # experience" as "Flow". A one-word main title is too generic on its
    # own, so it only counts when the cited year is one of the record's
    # edition years.
    if head and head != cited:
        if len(_norm(head).split()) >= 2 or (cited_year and cited_year in _years(doc)):
            cited_forms.append(head)
    return max(calculate_title_similarity(c, t) for c in cited_forms for t in candidates if c and t)


def _years(doc: Dict[str, Any]) -> List[int]:
    years = set()
    for y in (doc.get("publish_year") or []):
        try:
            years.add(int(y))
        except (TypeError, ValueError):
            pass
    try:
        if doc.get("first_publish_year"):
            years.add(int(doc["first_publish_year"]))
    except (TypeError, ValueError):
        pass
    return sorted(years)


def _cited_year(reference: Dict[str, Any]) -> int:
    try:
        return int(reference.get("year") or 0)
    except (TypeError, ValueError):
        return 0


class OpenLibraryChecker:
    """Confirms cited books against Open Library catalogue records."""

    def __init__(self, timeout: float = 8.0):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "RefChecker/1.0 (https://github.com/markrussinovich/refchecker)",
            "Accept": "application/json",
        })

    def search(self, title: str, author_surname: str) -> List[Dict[str, Any]]:
        params = {"title": title, "fields": FIELDS, "limit": 10}
        if author_surname:
            params["author"] = author_surname
        try:
            resp = self.session.get(API_URL, params=params, timeout=self.timeout)
        except requests.RequestException as e:
            logger.debug(f"Open Library request failed: {e}")
            return []
        if resp.status_code != 200:
            logger.debug(f"Open Library search returned HTTP {resp.status_code}")
            return []
        try:
            docs = resp.json().get("docs") or []
        except ValueError:
            return []
        return [d for d in docs if isinstance(d, dict)]

    def find_book(self, reference: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Best catalogue record for a cited book, or None.

        Requires a close title match and the cited first author among the
        record's authors; prefers a record whose editions include the cited
        year."""
        cited_title = str(reference.get("title") or "").strip()
        cited_authors = reference.get("authors") or []
        if not cited_title or not cited_authors:
            return None
        first_surname = _surname(cited_authors[0])
        if not first_surname:
            return None

        query_title = cited_title.split(":", 1)[0].strip() or cited_title
        docs = self.search(query_title, first_surname)
        if not docs and query_title != cited_title:
            docs = self.search(cited_title, first_surname)

        cited_year = _cited_year(reference)

        def _author_ok(doc):
            return first_surname in [_surname(a) for a in (doc.get("author_name") or [])]

        best, best_score = None, 0.0
        for doc in docs:
            if not _author_ok(doc):
                continue
            score = _title_score(cited_title, doc, cited_year)
            if score > best_score:
                best, best_score = doc, score
        if best is None or best_score < TITLE_MATCH_THRESHOLD:
            logger.debug(f"Open Library: no confident match for '{cited_title}' (best {best_score:.2f})")
            return None

        if cited_year and cited_year not in _years(best):
            for doc in docs:
                if (doc is not best and cited_year in _years(doc) and _author_ok(doc)
                        and _title_score(cited_title, doc, cited_year) >= TITLE_MATCH_THRESHOLD):
                    return doc
        return best

    def edition_years(self, reference: Dict[str, Any]) -> List[int]:
        """Publication years of every recorded edition of the cited book
        (empty when Open Library has no confident match)."""
        doc = self.find_book(reference)
        return _years(doc) if doc else []

    def verify_reference(
        self, reference: Dict[str, Any]
    ) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]], Optional[str]]:
        best = self.find_book(reference)
        if best is None:
            return None, [], None
        cited_title = str(reference.get("title") or "").strip()
        cited_authors = reference.get("authors") or []
        first_surname = _surname(cited_authors[0])
        cited_year = _cited_year(reference)

        years = _years(best)
        authors = [str(a) for a in (best.get("author_name") or [])]
        errors: List[Dict[str, Any]] = []
        matched_year = cited_year if cited_year in years else (best.get("first_publish_year") or None)
        if cited_year and years and cited_year not in years:
            closest = min(years, key=lambda y: abs(y - cited_year))
            errors.append({
                "warning_type": "year",
                "warning_details": format_year_mismatch(cited_year, closest)
                + "\n       (no recorded edition of this book has the cited year)",
                "ref_year_correct": closest,
            })
            matched_year = closest

        # Author order: when the catalogue lists several authors, the cited
        # first author should be its first author.
        author_surnames = [_surname(a) for a in authors]
        if len(author_surnames) >= 2 and author_surnames[0] != first_surname:
            errors.append({
                "warning_type": "author",
                "warning_details": (
                    "Author order differs from the catalogue record:\n"
                    f"       cited:  {', '.join(str(a) for a in cited_authors)}\n"
                    f"       actual: {', '.join(authors)}"
                ),
                "ref_authors_correct": ", ".join(authors),
            })

        url = f"{BASE_URL}{best.get('key')}" if best.get("key") else BASE_URL
        title = str(best.get("title") or cited_title)
        if best.get("subtitle"):
            title = f"{title}: {best['subtitle']}"
        verified_data = {
            "title": title,
            "authors": authors or cited_authors,
            "year": matched_year,
            "venue": "",
            "publisher": ", ".join((best.get("publisher") or [])[:3]),
            "url": url,
            "type": "book",
            "_matched_database": "Open Library",
        }
        return verified_data, errors, url
