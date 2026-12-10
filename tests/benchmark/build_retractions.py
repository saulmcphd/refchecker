"""Freeze a small retraction test set from Crossref.

Each DOI below was checked on 2026-12-10: "retracted" rows carry a Crossref
`updated-by` retraction notice (source: Retraction Watch) AND OpenAlex
`is_retracted: true`; control rows carry neither. The two sources are not
fully independent (OpenAlex also draws on Retraction Watch).

Writes retractions.csv (labels + evidence) and retractions.bib (the
citations as an author would write them, without the "RETRACTED:" prefix
that some publishers add to the title).
"""

import csv
import json
import re
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
UA = {"User-Agent": "RefChecker-benchmark/1.0 (https://github.com/markrussinovich/refchecker)"}

ROWS = [
    ("X01", "10.1126/science.1201068", "retracted"),        # Stapel & Lindenberg 2011
    ("X02", "10.1126/science.1256151", "retracted"),        # LaCour & Green 2014
    ("X03", "10.1016/S0140-6736(97)11096-0", "retracted"),  # Wakefield et al. 1998
    ("X04", "10.1016/j.jesp.2011.02.010", "retracted"),     # Smeesters & Liu 2011
    ("X05", "10.1001/archpediatrics.2012.999", "retracted"),  # Wansink et al. 2012
    ("X06", "10.1073/pnas.1209746109", "retracted"),        # Shu et al. 2012
    ("X07", "10.1037/a0021524", "not_retracted"),           # Bem 2011
    ("X08", "10.1177/0956797611417632", "not_retracted"),   # Simmons et al. 2011
    ("X09", "10.1037/0022-3514.94.4.579", "not_retracted"),  # Förster et al. 2008
]


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.load(r)


def main():
    csv_rows, bib = [], []
    for rid, doi, label in ROWS:
        m = _get(f"https://api.crossref.org/works/{doi}")["message"]
        oa = _get(f"https://api.openalex.org/works/doi:{doi}?select=is_retracted")
        notices = [u for u in m.get("updated-by", []) if u.get("type") in ("retraction", "withdrawal")]
        title = re.sub(r"^\s*RETRACTED:\s*", "", (m.get("title") or [""])[0])
        authors = [f"{a.get('family')}, {a.get('given', '')}".strip(", ") for a in m.get("author", []) if a.get("family")]
        year = (m.get("published-print") or m.get("issued"))["date-parts"][0][0]
        journal = (m.get("container-title") or [""])[0].replace("&amp;", "&")
        evidence = {"crossref_notice": notices[0]["DOI"] if notices else "", "crossref_source": notices[0].get("source", "") if notices else "",
                    "openalex_is_retracted": oa.get("is_retracted")}
        consistent = (label == "retracted") == bool(notices) == bool(oa.get("is_retracted"))
        csv_rows.append({"id": rid, "label": label, "doi": doi, "title": title, "year": year,
                         "first_author": authors[0] if authors else "", "evidence": json.dumps(evidence),
                         "label_status": "verified" if consistent else "unsure"})
        bib.append("@article{%s,\n  author = {%s},\n  title = {{%s}},\n  journal = {%s},\n  year = {%s},\n  doi = {%s}\n}\n"
                   % (rid, " and ".join(authors), title, journal, year, doi))
        print(rid, label, "consistent" if consistent else "INCONSISTENT", title[:60])
    with open(HERE / "retractions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0]))
        w.writeheader()
        w.writerows(csv_rows)
    (HERE / "retractions.bib").write_text("\n".join(bib), encoding="utf-8")


if __name__ == "__main__":
    main()
