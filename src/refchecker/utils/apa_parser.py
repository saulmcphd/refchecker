"""Deterministic parser for author-year (APA-style) reference lists.

Without an LLM, RefChecker could only parse BibTeX and numbered reference
lists, so an ordinary APA reference list (the norm in psychology, education
and much of the social sciences) produced no references at all. This module
parses the common APA 6/7 layouts with regular expressions, so reference
checking works without an LLM key.

Handled layouts (one reference per paragraph or per line):

  Journal article
    Milgram, S. (1963). Behavioral study of obedience. Journal of Abnormal
    and Social Psychology, 67(4), 371-378. https://doi.org/10.1037/h0040525
  Book
    Bowlby, J. (1969). Attachment and loss: Vol. 1. Attachment. Basic Books.
  Chapter in an edited book
    Tajfel, H., & Turner, J. C. (1979). An integrative theory of intergroup
    conflict. In W. G. Austin & S. Worchel (Eds.), The social psychology of
    intergroup relations (pp. 33-47). Brooks/Cole.
  Group authors, "n.d.", "1999a", "(2020, May 3)", up to 20 authors with
  "...", and DOIs given as https://doi.org/..., doi:... or bare 10.xxxx/...

Anything the parser cannot read with confidence is skipped, not guessed: a
reference is only returned when it has authors, a year and a title.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional

# "(1963)." "(1963a)." "(n.d.)." "(2020, May 3)." "(in press)."
_YEAR = r"\((?P<year>(?:1[5-9]|20)\d{2}[a-z]?|n\.\s?d\.|in press)(?:,[^)]{0,30})?\)\.?"
_ENTRY_HEAD = re.compile(r"^(?P<authors>[^()]{2,1200}?)\s*" + _YEAR + r"\s+(?P<rest>.+)$", re.DOTALL)
# A line that starts a new reference: "Surname, I." or a group author, then a
# parenthesised year within the first ~1200 characters.
_STARTS_ENTRY = re.compile(r"^\s*[A-ZÀ-ÖØ-Þ][^\n()]{0,1200}?\s" + _YEAR, re.DOTALL)

_DOI = re.compile(r"(?:https?://(?:dx\.)?doi\.org/|doi:\s*)?(10\.\d{4,9}/[^\s<>\"]+)", re.IGNORECASE)
_URL = re.compile(r"https?://[^\s<>\"]+")

# Journal tail: "Journal Name, 67(4), 371-378" / "Journal, 4, 863" / "Science, 349(6251), aac4716"
_JOURNAL_TAIL = re.compile(
    r"^(?P<journal>[^.?!]*?[A-Za-zÀ-ÿ)][^.?!]*?),\s*(?P<volume>\d+[A-Za-z]?)"
    r"(?:\s*\((?P<issue>[^)]{1,20})\))?"
    r"(?:,\s*(?P<pages>(?:[A-Za-z]{0,3}\d+[A-Za-z]?)(?:\s*[-–—]\s*[A-Za-z]{0,3}\d+)?))?"
    r"\.?\s*$"
)
_EDITION = re.compile(r"\s*\((?P<ed>\d+(?:st|nd|rd|th)\s+ed\.|rev\.\s+ed\.)\)", re.IGNORECASE)
_CHAPTER = re.compile(
    r"^(?P<title>.+?[.?!])\s+In\s+(?P<editors>.+?)\s+\((?:Eds?\.|Hrsg\.|Coords?\.|Dir\.)\),\s*"
    r"(?P<booktitle>.+?)\s*\((?:(?P<vol>Vol\.\s*[^,)]+),\s*)?pp?\.\s*(?P<pages>[^)]+)\)\.\s*(?P<publisher>.*)$",
    re.DOTALL,
)
_INITIALS = r"(?:[A-ZÀ-ÖØ-Þ][a-zà-ÿ]{0,2}\.(?:\s?-?\s?[A-ZÀ-ÖØ-Þ][a-zà-ÿ]{0,2}\.)*)"
_PERSON = re.compile(r"(?P<surname>[^,&]+?),\s*(?P<initials>" + _INITIALS + r")")


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def split_author_year_entries(text: str) -> List[str]:
    """Split a reference list into one string per reference.

    Blank lines separate references when present (one Word paragraph per
    reference). Otherwise a line that begins like a new reference starts a
    new entry and other lines are treated as wrapped continuations.
    """
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    blocks = [b for b in re.split(r"\n\s*\n", text) if b.strip()]
    if len(blocks) > 1:
        candidates = blocks
    else:
        candidates = []
        for line in text.split("\n"):
            if not line.strip():
                continue
            if not candidates or _STARTS_ENTRY.match(line):
                candidates.append(line)
            else:
                candidates[-1] += " " + line.strip()
    entries = []
    for c in candidates:
        c = _clean(c)
        # Drop list markers such as "1." or "[3]" in front of an APA entry.
        c = re.sub(r"^(?:\[\d+\]|\d+\.)\s+", "", c)
        if c:
            entries.append(c)
    return entries


def looks_like_author_year_list(text: str) -> bool:
    """True when at least two entries (or the only entry) parse as APA."""
    entries = split_author_year_entries(text)
    if not entries:
        return False
    hits = sum(1 for e in entries if _ENTRY_HEAD.match(e))
    return hits >= 2 or (len(entries) == 1 and hits == 1)


def parse_authors(author_text: str) -> List[str]:
    """Parse an APA author list into ["Surname, I. I.", ...]."""
    t = _clean(author_text).rstrip(",").strip()
    t = re.sub(r"\s*\((?:Eds?|Hrsg|Coord)\.\)\s*\.?$", "", t)
    t = t.replace("…", "...")
    # APA 7 lists the first 19 authors, "...", then the final author when a
    # work has 21 or more. Keep the elision as its own entry ("…"), which
    # compare_authors treats like "et al.", so a truncated list is not
    # reported as an author-count mismatch.
    if re.search(r",?\s*\.\.\.\s*", t):
        head, _, tail = re.split(r"(,?\s*\.\.\.\s*)", t, maxsplit=1)
        before, after = parse_authors(head), parse_authors(tail)
        if before:
            return before + ["…"] + after
    t = re.sub(r",?\s*&\s*", ", ", t)
    t = re.sub(r",?\s+(?:and|und|et|y|e)\s+(?=[A-ZÀ-ÖØ-Þ])", ", ", t)
    people = [_clean(m.group("surname")).lstrip(", ") + ", " + _clean(m.group("initials"))
              for m in _PERSON.finditer(t)]
    if people:
        return people
    # Group author ("American Psychological Association.") or a name without
    # initials: keep the whole string as one author.
    t = t.rstrip(".").strip()
    return [t] if t else []


_INITIALS_FIRST = re.compile(r"^(?P<initials>" + _INITIALS + r")\s+(?P<surname>.+)$")


def parse_editors(editor_text: str) -> List[str]:
    """Parse "W. G. Austin & S. Worchel" (initials first, as APA writes
    editors) into ["Austin, W. G.", "Worchel, S."]."""
    t = _clean(editor_text)
    parts = [p.strip() for p in re.split(r",\s*&\s*|\s*&\s*|,\s*(?:and|und)\s+|\s+(?:and|und)\s+|,\s+(?=[A-ZÀ-ÖØ-Þ][a-zà-ÿ]{0,2}\.)", t) if p.strip()]
    out = []
    for p in parts:
        m = _INITIALS_FIRST.match(p)
        out.append(f"{_clean(m.group('surname'))}, {_clean(m.group('initials'))}" if m else p)
    return out


def _split_title_and_source(rest: str):
    """Return (title, source) where source is whatever follows the title."""
    # The title ends at the first sentence break (". ", "? ", "! ") that is
    # followed by a capital letter, digit or "In " AND is not inside an
    # abbreviation like "Vol. 1." -- keep scanning past such breaks.
    for m in re.finditer(r"([.?!])\s+(?=[A-ZÀ-ÖØ-Þ0-9])", rest):
        before = rest[:m.start()]
        if re.search(r"\b(?:Vol|No|pp|ed|Ed|Eds|Rev|Pt|ca|St|Dr|Mr|Mrs|Ms|vs|cf|e\.g|i\.e|U\.S)$", before):
            continue
        if re.search(r"\b[A-Z]$", before):  # single initial, e.g. "Theory of G. H. Mead"
            continue
        if re.search(r":\s*[IVX]{1,5}$", before):  # part numbers: "processing: II. Perceptual ..."
            continue
        if re.match(r"[IVX]{1,5}\.(?:\s|$)", rest[m.end():]):  # "... der Gestalt. II. Journal"
            continue
        if re.search(r"\b(?:Vol|No|Part|Pt|Book|Bd)\.?\s*\d+[A-Za-z]?$", before):  # "Vol. 1. Attachment"
            continue
        title = before + (m.group(1) if m.group(1) in "?!" else "")
        return _clean(title), _clean(rest[m.end():])
    return _clean(rest.rstrip(".")), ""


def parse_author_year_reference(entry: str) -> Optional[Dict]:
    """Parse one APA reference. Returns None if it cannot be read with confidence."""
    raw = _clean(entry)
    m = _ENTRY_HEAD.match(raw)
    if not m:
        return None
    authors = parse_authors(m.group("authors"))
    year_txt = m.group("year")
    year = int(year_txt[:4]) if year_txt[:4].isdigit() else None
    rest = m.group("rest")

    doi = None
    url = ""
    dm = _DOI.search(rest)
    if dm:
        doi = dm.group(1).rstrip(".,;")
        rest = (rest[:dm.start()] + rest[dm.end():]).strip()
        url = f"https://doi.org/{doi}"
    um = _URL.search(rest)
    if um:
        if not url:
            url = um.group(0).rstrip(".,;")
        rest = (rest[:um.start()] + rest[um.end():]).strip()
    rest = re.sub(r"\s*(?:Retrieved from|Available at)\s*$", "", rest).strip()

    ref: Dict = dict(authors=authors, year=year, doi=doi, url=url, cited_url=url, arxiv_url="",
                     venue="", journal="", publisher="", editors=[], volume="", issue="", pages="",
                     raw_text=raw, type="non-arxiv" if (doi or url) else "other",
                     publication_type="", extraction_method="apa_deterministic")
    if "arxiv.org" in url.lower():
        ref.update(arxiv_url=url, type="arxiv")

    cm = _CHAPTER.match(rest)
    if cm:
        ref.update(
            title=_clean(cm.group("title")).rstrip("."),
            venue=_clean(cm.group("booktitle")),
            journal=_clean(cm.group("booktitle")),
            editors=parse_editors(cm.group("editors")),
            pages=_clean(cm.group("pages")),
            volume=_clean((cm.group("vol") or "").replace("Vol.", "")),
            publisher=_clean(cm.group("publisher")).rstrip("."),
            publication_type="chapter",
        )
    else:
        title, source = _split_title_and_source(rest)
        jm = _JOURNAL_TAIL.match(source) if source else None
        if jm:
            ref.update(title=title.rstrip("."), venue=_clean(jm.group("journal")), journal=_clean(jm.group("journal")),
                       volume=jm.group("volume") or "", issue=jm.group("issue") or "",
                       pages=(jm.group("pages") or "").replace(" ", ""), publication_type="article")
        else:
            em = _EDITION.search(title)
            if em:
                title = (title[:em.start()] + title[em.end():]).strip()
            source = source.rstrip(".").strip()
            # A trailing source with no volume number is a publisher (book),
            # a repository/preprint server, or an unnumbered periodical.
            if re.match(r"^(PsyArXiv|arXiv|bioRxiv|medRxiv|SocArXiv|OSF Preprints|SSRN)\b", source, re.IGNORECASE):
                ref.update(venue=source, journal=source, publication_type="preprint")
            else:
                ref.update(publisher=source, publication_type="book")
            ref["title"] = title.rstrip(".")
    if not authors or not ref.get("title") or (year is None and "n" not in year_txt and "press" not in year_txt):
        return None
    if len(ref["title"]) < 3:
        return None
    return ref


def parse_author_year_references(text: str) -> List[Dict]:
    """Parse an APA-style reference list. Unreadable entries are skipped."""
    out = []
    for entry in split_author_year_entries(text):
        ref = parse_author_year_reference(entry)
        if ref:
            out.append(ref)
    return out
