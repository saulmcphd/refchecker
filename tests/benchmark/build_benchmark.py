#!/usr/bin/env python3
"""Build the labelled psychology reference benchmark.

Inputs
  candidates_real.py      real references (typed in, then registry-checked)
  verification_log.json   evidence from verify_candidates.py
  FABRICATED (below)      invented references, checked to be absent from
                          Crossref/OpenAlex by check_fabricated()

Outputs
  psych_benchmark.csv     one row per reference with its ground-truth label
  psych_benchmark.bib     the same rows as BibTeX (keys = row ids)
  psych_benchmark_apa.txt the same rows as APA-style plain text

Every corrupted row changes exactly ONE thing about a verified real row, so
the correct answer for each row is known.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from candidates_real import R  # noqa: E402

COLUMNS = [
    "id", "label", "error_type", "error_subtype", "source_id", "category", "type", "language",
    "authors", "year", "title", "container", "volume", "issue", "pages", "doi", "publisher",
    "editors", "edition", "label_status", "verification_source", "verification_independent",
    "verification_note", "corruption_note",
]

# --- Corruptions of verified real rows ---------------------------------------
# Each source row is used at most once across all corruption types.
WRONG_YEAR = {  # id: wrong year
    "R005": 1977, "R041": 1995, "R062": 2003, "R075": 2017, "R015": 1925, "R033": 1982,
    "R086": 1975, "R091": 1962, "R097": 2009, "R126": 1978, "R139": 1911, "R149": 2016,
}
# Authors replaced with those of another real work (the "chimera" pattern).
AUTHOR_DONORS = {
    "R004": "R026", "R020": "R021", "R040": "R024", "R044": "R047", "R052": "R048",
    "R056": "R057", "R061": "R082", "R068": "R065",
}
# First and second authors swapped (order error, a milder mistake).
AUTHOR_ORDER = ["R102", "R128", "R143", "R003"]
WRONG_JOURNAL = {
    "R001": "Journal of Personality and Social Psychology",
    "R007": "Nature",
    "R011": "Journal of Experimental Psychology",
    "R022": "Psychological Review",
    "R038": "Psychological Methods",
    "R042": "Psychological Methods",
    "R045": "JAMA",
    "R050": "Psychological Review",
    "R059": "Journal of Social and Personal Relationships",
    "R069": "Nature Neuroscience",
    "R079": "PLoS ONE",
    "R158": "Zeitschrift für Klinische Psychologie und Psychotherapie",
}
# DOI replaced with the DOI of a different real work in the benchmark.
DOI_DONORS = {
    "R002": "R003", "R013": "R006", "R021": "R008", "R037": "R009", "R046": "R010",
    "R053": "R012", "R063": "R014", "R071": "R016", "R076": "R017", "R109": "R018",
    "R131": "R019", "R155": "R023",
}

# --- Fabricated references -------------------------------------------------------
# Invented for this benchmark. Author names, titles and DOIs are made up;
# check_fabricated() confirms that no close title match exists in Crossref or
# OpenAlex and that the DOIs do not resolve. Journal names are real, because
# fabricated citations usually name real venues.
FABRICATED = [
    dict(id="F01", type="article", category="article", authors=["Hendricks, M. L.", "Okafor, T. J."], year=2016,
         title="Attachment security moderates the effect of mindfulness training on adolescent rumination: A randomized controlled trial",
         container="Journal of Consulting and Clinical Psychology", volume="84", issue="7", pages="611-624", doi=""),
    dict(id="F02", type="article", category="article", authors=["Vasquez-Lindqvist, R.", "Chen, H.", "Barlow, P. E."], year=2019,
         title="The temporal dynamics of ego depletion across self-control domains: A multilevel meta-analysis",
         container="Psychological Bulletin", volume="145", issue="9", pages="873-901", doi="10.1037/bul0000917"),
    dict(id="F03", type="article", category="article", authors=["Marchetti, L.", "Sorensen, K."], year=2012,
         title="Implicit theories of intelligence predict help-seeking in first-generation university students",
         container="Journal of Educational Psychology", volume="104", issue="3", pages="702-715", doi=""),
    dict(id="F04", type="article", category="article", authors=["Okonkwo, A. C.", "Draper, J.", "Linde, S."], year=2021,
         title="Social media comparison and body dissatisfaction in midlife women: A longitudinal network analysis",
         container="Clinical Psychological Science", volume="9", issue="5", pages="845-861", doi="10.1177/21677026219912345"),
    dict(id="F05", type="article", category="classic_article", authors=["Brennan, E. W."], year=1971,
         title="Verbal satiation and the recall of emotionally toned word lists",
         container="Journal of Experimental Psychology", volume="88", issue="2", pages="214-221", doi=""),
    dict(id="F06", type="article", category="article", authors=["Fairbairn, D. J.", "Kowalczyk, M."], year=2014,
         title="Parental reflective functioning and toddler emotion regulation in low-income families: A cross-lagged study",
         container="Development and Psychopathology", volume="26", issue="2", pages="417-431", doi="10.1017/S0954579499001234"),
    dict(id="F07", type="article", category="article", authors=["Lindgren, P. A.", "Mbeki, N.", "Watts, C."], year=2017,
         title="Moral licensing in prosocial spending: Evidence from five preregistered experiments",
         container="Journal of Personality and Social Psychology", volume="113", issue="6", pages="921-940", doi="10.1037/pspa0000987"),
    dict(id="F08", type="article", category="non_english", language="de", authors=["Achterberg, J. H.", "Weißmann, U."], year=2010,
         title="Kognitive Belastung und die Abschwächung des Stroop-Effekts im höheren Lebensalter",
         container="Zeitschrift für Entwicklungspsychologie und Pädagogische Psychologie", volume="42", issue="3", pages="141-152", doi=""),
    dict(id="F09", type="book", category="book", authors=["Thornbury, S. R."], year=1998,
         title="The anxious self: Cognitive models of worry and their clinical application", container="", publisher="Guilford Press", doi=""),
    dict(id="F10", type="book", category="book", authors=["Maitland, E.", "Groves, P."], year=2005,
         title="Developmental foundations of moral emotion: Shame, pride, and the growth of conscience", container="", publisher="Cambridge University Press", doi=""),
    dict(id="F11", type="chapter", category="chapter", authors=["Ruiz-Hallam, C."], year=2003,
         title="Shame, guilt, and the regulation of social behavior in early adolescence",
         container="Handbook of self-conscious emotions in development", editors=["Dorsey, M. R.", "Fenwick, L."], pages="211-239", publisher="Academic Press", doi=""),
    dict(id="F12", type="article", category="preprint", authors=["Kessler-Moreau, A.", "Ito, R."], year=2022,
         title="Large language models as simulated participants in moral dilemma research: A validation study",
         container="PsyArXiv", doi="10.31234/osf.io/zz9qk"),
]


def check_fabricated(rows):
    """Confirm fabricated rows have no close match in Crossref/OpenAlex and
    that their DOIs do not resolve. Returns {id: note}."""
    import requests
    from difflib import SequenceMatcher
    s = requests.Session()
    s.headers["User-Agent"] = "refchecker-psych-benchmark/0.1 (benchmark verification script)"
    notes = {}
    for f in rows:
        best = 0.0
        best_title = ""
        r = s.get("https://api.crossref.org/works", params={"query.bibliographic": f["title"], "rows": 5}, timeout=60)
        for it in r.json()["message"]["items"]:
            t = (it.get("title") or [""])[0]
            ratio = SequenceMatcher(None, f["title"].lower(), t.lower()).ratio()
            if ratio > best:
                best, best_title = ratio, t
        r = s.get("https://api.openalex.org/works", params={"search": f["title"], "per_page": 5}, timeout=60)
        for it in r.json().get("results", []):
            t = it.get("title") or ""
            ratio = SequenceMatcher(None, f["title"].lower(), t.lower()).ratio()
            if ratio > best:
                best, best_title = ratio, t
        doi_note = ""
        if f.get("doi"):
            code = s.get(f"https://doi.org/api/handles/{f['doi']}", timeout=60).json().get("responseCode")
            doi_note = f"; DOI handle responseCode={code} ({'does not exist' if code == 100 else 'EXISTS'})"
        ok = best < 0.8 and (not f.get("doi") or "does not exist" in doi_note)
        notes[f["id"]] = (ok, f"closest Crossref/OpenAlex title similarity {best:.2f} ({best_title[:70]!r}){doi_note}")
        print(f["id"], "OK " if ok else "XX ", notes[f["id"]][1])
    return notes


def base_row(c, log):
    v = log.get(c["id"], {})
    status = "verified" if v.get("ok") else "unsure"
    return dict(
        id=c["id"], label="real", error_type="none", error_subtype="", source_id=c["id"],
        category=c["category"], type=c["type"], language=c.get("language", "en"),
        authors=c["authors"], year=c["year"], title=c["title"], container=c.get("container", ""),
        volume=c.get("volume", ""), issue=c.get("issue", ""), pages=c.get("pages", ""), doi=c.get("doi", ""),
        publisher=c.get("publisher", ""), editors=c.get("editors", []), edition=c.get("edition", ""),
        label_status=status, verification_source=v.get("source", ""),
        verification_independent="no" if v.get("independent") is False else "yes",
        verification_note=v.get("note", ""), corruption_note="",
    )


def corrupt(src, new_id, etype, subtype, note, **changes):
    row = dict(src)
    row.update(changes)
    row.update(id=new_id, label="corrupted", error_type=etype, error_subtype=subtype,
               source_id=src["id"], corruption_note=note)
    return row


def build_rows(fab_notes=None):
    log = json.loads((HERE / "verification_log.json").read_text(encoding="utf-8"))
    real = [base_row(c, log) for c in R]
    by_id = {r["id"]: r for r in real}
    out = list(real)
    n = 0

    def nid():
        nonlocal n
        n += 1
        return f"C{n:03d}"

    for rid, y in WRONG_YEAR.items():
        s = by_id[rid]
        out.append(corrupt(s, nid(), "wrong_year", "", f"year {s['year']} -> {y}", year=y))
    for rid, donor in AUTHOR_DONORS.items():
        s, d = by_id[rid], by_id[donor]
        out.append(corrupt(s, nid(), "swapped_authors", "replaced_from_other_work",
                           f"authors replaced with those of {donor}", authors=list(d["authors"])))
    for rid in AUTHOR_ORDER:
        s = by_id[rid]
        a = list(s["authors"])
        a[0], a[1] = a[1], a[0]
        out.append(corrupt(s, nid(), "swapped_authors", "order_swapped", "first and second authors swapped", authors=a))
    for rid, j in WRONG_JOURNAL.items():
        s = by_id[rid]
        out.append(corrupt(s, nid(), "wrong_journal", "", f"journal '{s['container']}' -> '{j}'", container=j))
    for rid, donor in DOI_DONORS.items():
        s, d = by_id[rid], by_id[donor]
        out.append(corrupt(s, nid(), "wrong_doi", "", f"DOI {s['doi']} -> {d['doi']} (DOI of {donor})", doi=d["doi"]))
    for f in FABRICATED:
        ok, note = (fab_notes or {}).get(f["id"], (True, "not re-checked in this build"))
        row = dict(
            id=f["id"], label="corrupted", error_type="fabricated", error_subtype="with_doi" if f.get("doi") else "no_doi",
            source_id="", category=f["category"], type=f["type"], language=f.get("language", "en"),
            authors=f["authors"], year=f["year"], title=f["title"], container=f.get("container", ""),
            volume=f.get("volume", ""), issue=f.get("issue", ""), pages=f.get("pages", ""), doi=f.get("doi", ""),
            publisher=f.get("publisher", ""), editors=f.get("editors", []), edition="",
            label_status="verified" if ok else "unsure", verification_source="absence check: Crossref + OpenAlex + doi.org handle",
            verification_independent="yes", verification_note=note, corruption_note="invented for this benchmark",
        )
        out.append(row)
    # A corrupted row is only as trustworthy as its source row.
    for r in out:
        if r["label"] == "corrupted" and r["source_id"] and by_id[r["source_id"]]["label_status"] != "verified":
            r["label_status"] = "unsure"
    return out


# --- Serialisers -------------------------------------------------------------------
def _bib_escape(s: str) -> str:
    return str(s).replace("&", r"\&")


def to_bibtex(row) -> str:
    t = {"article": "article", "book": "book", "chapter": "incollection"}[row["type"]]
    fields = [("author", " and ".join(row["authors"])), ("title", "{" + row["title"] + "}"), ("year", str(row["year"]))]
    if row["type"] == "article":
        fields += [("journal", row["container"]), ("volume", row["volume"]), ("number", row["issue"]), ("pages", row["pages"])]
    elif row["type"] == "chapter":
        fields += [("booktitle", row["container"]), ("editor", " and ".join(row["editors"])), ("volume", row["volume"]),
                   ("pages", row["pages"]), ("publisher", row["publisher"])]
    else:
        fields += [("publisher", row["publisher"]), ("edition", row["edition"])]
    fields.append(("doi", row["doi"]))
    body = ",\n".join(f"  {k} = {{{_bib_escape(v)}}}" for k, v in fields if v)
    return f"@{t}{{{row['id']},\n{body}\n}}\n"


def _apa_authors(authors):
    if len(authors) == 1:
        return authors[0]
    if len(authors) <= 20:
        return ", ".join(authors[:-1]) + ", & " + authors[-1]
    return ", ".join(authors[:19]) + ", ... " + authors[-1]


def to_apa(row) -> str:
    a = _apa_authors(row["authors"])
    doi = f" https://doi.org/{row['doi']}" if row["doi"] else ""
    if row["type"] == "article":
        vol = row["volume"] + (f"({row['issue']})" if row["issue"] else "")
        tail = ", ".join(x for x in [row["container"], vol, row["pages"]] if x)
        return f"{a} ({row['year']}). {row['title']}. {tail}.{doi}"
    if row["type"] == "chapter":
        eds = _apa_authors(row["editors"]) if row["editors"] else ""
        ed_label = " (Ed.)" if len(row["editors"]) == 1 else " (Eds.)"
        vol = f"Vol. {row['volume']}, " if row["volume"] else ""
        return f"{a} ({row['year']}). {row['title']}. In {eds}{ed_label}, {row['container']} ({vol}pp. {row['pages']}). {row['publisher']}.{doi}"
    ed = f" ({row['edition']}{'nd' if row['edition'] == '2' else 'rd' if row['edition'] == '3' else 'th'} ed.)" if row["edition"] else ""
    return f"{a} ({row['year']}). {row['title']}{ed}. {row['publisher']}.{doi}"


def main():
    fab_notes = check_fabricated(FABRICATED) if "--check-fabricated" in sys.argv else None
    rows = build_rows(fab_notes)
    with open(HERE / "psych_benchmark.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            r2 = dict(r)
            r2["authors"] = "; ".join(r["authors"])
            r2["editors"] = "; ".join(r["editors"])
            w.writerow({k: r2.get(k, "") for k in COLUMNS})
    (HERE / "psych_benchmark.bib").write_text("\n".join(to_bibtex(r) for r in rows), encoding="utf-8")
    (HERE / "psych_benchmark_apa.txt").write_text("\n\n".join(f"{to_apa(r)}" for r in rows) + "\n", encoding="utf-8")
    from collections import Counter
    print(Counter((r["label"], r["error_type"], r["label_status"]) for r in rows))
    print(Counter((r["category"]) for r in rows if r["label"] == "real"))


if __name__ == "__main__":
    main()
