#!/usr/bin/env python3
"""Verify benchmark candidates against independent registries.

For each candidate in ``candidates_real.py``:

* DOI present  -> resolve via doi.org content negotiation (CSL-JSON). This is
  registry-agnostic (Crossref, DataCite, mEDRA, ...). Title, year and first
  author surname are compared with the candidate.
* No DOI       -> Library of Congress catalogue search (loc.gov JSON API); if
  that is unavailable, Open Library search. For chapters without a DOI only
  the containing book can be checked, and the row says so.

Writes ``verification_log.json`` with the evidence for every row. Rows that
do not verify are kept but marked ``unsure`` so they are never scored.

No API keys are used and TLS verification is left on (requests default).
"""
from __future__ import annotations

import json
import re
import sys
import time
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from candidates_real import R  # noqa: E402

UA = {"User-Agent": "refchecker-psych-benchmark/0.1 (benchmark verification script)"}
S = requests.Session()
S.headers.update(UA)


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"<[^>]+>", " ", s)  # strip JATS/HTML tags
    s = re.sub(r"[^a-z0-9 ]+", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def sim(a: str, b: str) -> float:
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    if a == b or a in b or b in a:
        return 1.0
    return SequenceMatcher(None, a, b).ratio()


def surname(author: str) -> str:
    return norm(author.split(",")[0])


def get(url, **kw):
    for attempt in range(4):
        try:
            r = S.get(url, timeout=40, **kw)
        except requests.RequestException as exc:
            last = str(exc)
            time.sleep(2 * (attempt + 1))
            continue
        if r.status_code == 429 or r.status_code >= 500:
            last = f"HTTP {r.status_code}"
            time.sleep(3 * (attempt + 1))
            continue
        return r
    raise RuntimeError(last)


def verify_doi(c):
    r = get(f"https://doi.org/{c['doi']}", headers={"Accept": "application/vnd.citationstyles.csl+json"})
    if r.status_code != 200:
        return dict(ok=False, source="doi.org", note=f"DOI did not resolve (HTTP {r.status_code})")
    try:
        m = r.json()
    except ValueError:
        return dict(ok=False, source="doi.org", note="DOI resolved but no CSL-JSON metadata")
    title = m.get("title") or ""
    if isinstance(title, list):
        title = title[0] if title else ""
    years = {}
    for k in ("issued", "published-print", "published-online", "created"):
        parts = (m.get(k) or {}).get("date-parts") or []
        if parts and parts[0] and parts[0][0]:
            years[k] = int(parts[0][0])
    year = years.get("issued") or years.get("published-print") or years.get("created")
    authors = m.get("author") or []
    first = ""
    if authors:
        a0 = authors[0]
        first = a0.get("family") or a0.get("literal") or a0.get("name") or ""
    container = m.get("container-title") or ""
    if isinstance(container, list):
        container = container[0] if container else ""
    reg = dict(title=title, year=year, first_author=first, container=container,
               volume=m.get("volume", ""), page=m.get("page", ""), type=m.get("type", ""),
               publisher=m.get("publisher", ""))
    t_sim = sim(c["title"], title)
    # Subtitles are often split differently; compare on the main title too.
    t_sim = max(t_sim, sim(c["title"].split(":")[0], title.split(":")[0]))
    # Online-first articles carry two legitimate years; APA cites the print
    # year. Accept either, and record which one matched.
    y_ok = c["year"] in {years.get("issued"), years.get("published-print")}
    if y_ok and c["year"] != years.get("issued"):
        reg["year_note"] = f"cited year is the print year; registry 'issued' (online) year is {years.get('issued')}"
    cited_first = surname(c["authors"][0])
    a_ok = (not first) or norm(first) in cited_first or cited_first in norm(first) \
        or sim(first, cited_first) > 0.8
    ok = t_sim >= 0.85 and y_ok and a_ok
    note = f"title_sim={t_sim:.2f} years_registry={years} first_author_registry={first!r}"
    return dict(ok=ok, source="doi.org (CSL-JSON)", registry=reg, title_sim=round(t_sim, 2),
                year_match=y_ok, author_match=a_ok, note=note)


def _sru_dc_records(xml_text):
    """Return [(title, creators, date, publisher)] from an SRU Dublin Core response."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml_text)
    out = []
    for rec in root.iter():
        if not rec.tag.endswith("recordData"):
            continue
        fields = {}
        for el in rec.iter():
            tag = el.tag.split("}")[-1]
            if tag in ("title", "creator", "date", "publisher", "contributor") and el.text:
                fields.setdefault(tag, []).append(el.text.strip())
        out.append(fields)
    return out


def _year_in(text):
    m = re.search(r"(1[5-9]\d\d|20\d\d)", text or "")
    return int(m.group(1)) if m else None


def _catalogue_match(source, records, title, sname, year):
    best = None
    for f in records:
        t = (f.get("title") or [""])[0]
        t_main = re.split(r"[:;/]", t)[0]
        s_ = max(sim(title, t), sim(title.split(":")[0], t_main))
        people = " ".join(f.get("creator", []) + f.get("contributor", [])) + " " + t
        key = norm(sname).split()[0] if sname else ""
        a_ok = (key in norm(people)) if key else True
        y = _year_in(" ".join(f.get("date", [])))
        cand = dict(title=t, year=y, creators=f.get("creator"), publisher=f.get("publisher"), title_sim=round(s_, 2))
        if s_ >= 0.85 and a_ok:
            if y == year:
                return dict(ok=True, source=source, registry=cand, note=f"{source}: record with matching title/author/year")
            best = best or cand
    if best:
        return dict(ok=False, source=source, registry=best, note=f"{source}: title/author found but no record dated {year}")
    return dict(ok=False, source=source, note=f"{source}: no matching record")


def verify_book_loc(title, authors, year):
    sname = surname(authors[0]) if authors else ""
    # Library of Congress SRU endpoint (the loc.gov JSON API returns 403 to
    # scripts). The SRU service is only offered over plain HTTP; it is a
    # read-only public catalogue query and sends no user data.
    words = " ".join(norm(title.split(":")[0]).split()[:8])
    # LCDB supports "=" (word adjacency) but not "all".
    words = norm(title.split(":")[0])
    q = f'dc.title="{words}"'
    if sname and not sname.startswith("american"):
        q += f' and dc.creator="{sname.split()[0]}"'
    r = get("http://lx2.loc.gov:210/LCDB", params={"operation": "searchRetrieve", "version": "1.1", "query": q,
                                                   "maximumRecords": 25, "recordSchema": "dc"})
    return _catalogue_match("Library of Congress catalogue (SRU)", _sru_dc_records(r.text), title, sname, year)


def verify_book_dnb(title, authors, year):
    sname = surname(authors[0]) if authors else ""
    words = " ".join(title.split(":")[0].split()[:6])
    q = f"tit={words}" + (f" and per={sname.split()[0]}" if sname else "")
    r = get("https://services.dnb.de/sru/dnb", params={"version": "1.1", "operation": "searchRetrieve", "query": q,
                                                       "recordSchema": "oai_dc", "maximumRecords": 25})
    return _catalogue_match("Deutsche Nationalbibliothek (SRU)", _sru_dc_records(r.text), title, sname, year)


def verify_book_bnf(title, authors, year):
    sname = surname(authors[0]) if authors else ""
    words = " ".join(norm(title.split(":")[0]).split()[:8])
    q = f'bib.title all "{words}"' + (f' and bib.author all "{sname.split()[0]}"' if sname else "")
    r = get("https://catalogue.bnf.fr/api/SRU", params={"version": "1.2", "operation": "searchRetrieve", "query": q,
                                                         "recordSchema": "dublincore", "maximumRecords": 25})
    return _catalogue_match("Bibliotheque nationale de France (SRU)", _sru_dc_records(r.text), title, sname, year)


def verify_book_openlibrary(title, authors, year):
    sname = surname(authors[0]) if authors else ""
    r = get("https://openlibrary.org/search.json", params={"title": title.split(":")[0], "author": sname, "limit": 10,
                                                         "fields": "title,author_name,first_publish_year,publish_year,key"})
    docs = r.json().get("docs", []) if r.status_code == 200 else []
    for d in docs:
        if sim(title.split(":")[0], d.get("title", "")) >= 0.85:
            years = set(d.get("publish_year") or [])
            if d.get("first_publish_year"):
                years.add(d["first_publish_year"])
            cand = dict(title=d.get("title"), authors=d.get("author_name"), first_publish_year=d.get("first_publish_year"),
                        url=f"https://openlibrary.org{d.get('key')}")
            if year in years:
                return dict(ok=True, source="Open Library", registry=cand, note="Open Library work lists the cited year")
            return dict(ok=False, source="Open Library", registry=cand, note=f"work found but {year} not among publish years")
    return dict(ok=False, source="Open Library", note="no matching Open Library work")


def verify_book(title, authors, year, lang="en"):
    order = {"de": [verify_book_dnb, verify_book_loc], "fr": [verify_book_bnf, verify_book_loc]}.get(lang, [verify_book_loc])
    notes = []
    for fn in order:
        try:
            res = fn(title, authors, year)
        except Exception as exc:
            res = dict(ok=False, source=fn.__name__, note=f"{fn.__name__} error: {exc}")
        if res["ok"]:
            if notes:
                res["note"] += "; earlier: " + "; ".join(notes)
            return res
        notes.append(res["note"])
    # Open Library is a last resort and is flagged: it is also a candidate
    # fallback source for the tool, so it is not independent ground truth.
    ol = verify_book_openlibrary(title, authors, year)
    ol["note"] += "; earlier: " + "; ".join(notes)
    ol["independent"] = False
    return ol


def verify_openalex_article(c):
    """Last resort for articles without a DOI. OpenAlex is also a RefChecker
    source, so a pass here is flagged as not independent."""
    r = get("https://api.openalex.org/works", params={"search": c["title"], "per_page": 5})
    for w in r.json().get("results", []):
        names = " ".join(a["author"]["display_name"] for a in w.get("authorships", []))
        if sim(c["title"], w.get("title") or "") >= 0.9 and surname(c["authors"][0]).split()[0] in norm(names) \
                and w.get("publication_year") == c["year"]:
            return dict(ok=True, independent=False, source="OpenAlex (not independent of the tool)",
                        registry=dict(id=w["id"], title=w.get("title"), year=w.get("publication_year")),
                        note="OpenAlex record matches title/author/year; no DOI exists for this article")
    return dict(ok=False, source="OpenAlex", note="no matching OpenAlex record")


def verify(c):
    if c.get("doi"):
        return verify_doi(c)
    if c["type"] == "book":
        return verify_book(c["title"], c["authors"], c["year"], c.get("language", "en"))
    if c["type"] == "chapter":
        res = verify_book(c["container"], c["editors"], c["year"], c.get("language", "en"))
        res["note"] = "container book only (chapter has no DOI): " + res["note"]
        res["scope"] = "container"
        return res
    return verify_openalex_article(c)


def main():
    only = set(sys.argv[1:])
    out_path = HERE / "verification_log.json"
    log = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}
    for c in R:
        if only and c["id"] not in only:
            continue
        try:
            res = verify(c)
        except Exception as exc:
            res = dict(ok=False, source="error", note=str(exc))
        res["checked"] = time.strftime("%Y-%m-%d")
        log[c["id"]] = res
        print(f"{c['id']} {'OK ' if res['ok'] else 'XX '} {c['title'][:60]!r} :: {res.get('source')} :: {res.get('note')}")
        time.sleep(0.3)
    out_path.write_text(json.dumps(log, indent=1, ensure_ascii=False), encoding="utf-8")
    n_ok = sum(1 for v in log.values() if v.get("ok"))
    print(f"\nverified {n_ok}/{len(log)}")


if __name__ == "__main__":
    main()
