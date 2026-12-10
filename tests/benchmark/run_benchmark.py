#!/usr/bin/env python3
"""Run RefChecker on the psychology benchmark and score it.

Uses the same shared core as the CLI: the BibTeX file is parsed with
``ArxivReferenceChecker._parse_bibtex_references`` (the CLI's .bib path),
each reference is verified with ``ArxivReferenceChecker.verify_reference``,
and the deterministic hallucination screen (``run_hallucination_check`` with
no LLM) is applied exactly as the CLI does when no LLM key is configured.

Usage
  python tests/benchmark/run_benchmark.py --label baseline [--cache DIR] [--workers 4] [--only C001,R005]

Writes results/<label>.jsonl (one record per reference) and
results/<label>_summary.json, and prints the per-category tables.

No LLM is used, so a run costs nothing beyond free public API calls.
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
# REFCHECKER_SRC lets the same harness benchmark another checkout or
# worktree (e.g. a feature branch) against the same labelled data.
import os  # noqa: E402
SRC = Path(os.environ.get("REFCHECKER_SRC") or (REPO / "src")).resolve()
sys.path.insert(0, str(SRC))

from refchecker.core.hallucination_policy import (  # noqa: E402
    build_hallucination_error_entry,
    run_hallucination_check,
)
from refchecker.core.refchecker import ArxivReferenceChecker  # noqa: E402

FLAG_STRICT = {"error", "unverified", "hallucination", "not_extracted"}
FLAG_ANY = FLAG_STRICT | {"warning"}

# Which reported issue types count as catching each corruption.
SPECIFIC = {
    "wrong_year": ("year",),
    "swapped_authors": ("author",),
    "wrong_journal": ("venue", "journal"),
    "wrong_doi": ("doi", "title", "unverified", "author"),
    "fabricated": ("unverified", "hallucination"),
}


def load_rows():
    with open(HERE / "psych_benchmark.csv", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def classify(errors, hallucination):
    """Collapse the verifier's issue list into one status, using the
    project's icon precedence: hallucination > error > warning > verified."""
    types = []
    status = "verified"
    for e in errors or []:
        if e.get("error_type"):
            t = e["error_type"]
            types.append(t)
            if t == "unverified":
                status = "unverified" if status in ("verified", "warning") else status
            elif not t.startswith("suggestion"):
                status = "error" if status != "unverified" else status
        elif e.get("warning_type"):
            types.append(e["warning_type"])
            if status == "verified":
                status = "warning"
        elif e.get("info_type"):
            types.append("info:" + e["info_type"])
    if any(t == "unverified" for t in types):
        status = "unverified"
    if hallucination and hallucination.get("verdict") == "LIKELY":
        status = "hallucination"
    return status, types


def check_one(checker, ref):
    t0 = time.time()
    try:
        errors, url, verified = checker.verify_reference(None, ref)
    except Exception as exc:  # a crash is reported, not hidden
        return dict(status="crash", types=[], messages=[str(exc)], seconds=round(time.time() - t0, 1))
    errors = errors or []
    hall = None
    entry = build_hallucination_error_entry(errors, ref, verified_url=url or "")
    if entry is not None:
        hall = run_hallucination_check(entry, llm_client=None, web_searcher=None)
    status, types = classify(errors, hall)
    msgs = [e.get("error_details") or e.get("warning_details") or e.get("info_details") or "" for e in errors]
    v = verified or {}
    try:  # present only in source trees that have the plain-language module
        from refchecker.core.plain_language import explain_reference
        explained = explain_reference(ref, verified, errors, hall)
    except ImportError:
        explained = {}
    return dict(
        confidence=explained.get("confidence"),
        plain_summary=explained.get("summary"),
        status=status,
        types=types,
        messages=[m for m in msgs if m],
        matched_source=v.get("_matched_database") or v.get("_matched_checker") or ("" if not verified else "unknown"),
        matched_title=v.get("title") or "",
        matched_year=v.get("year"),
        verified_url=url or "",
        hallucination=(hall or {}).get("verdict"),
        hallucination_reason=(hall or {}).get("explanation"),
        seconds=round(time.time() - t0, 1),
    )


def map_apa_references(checker, rows):
    """Parse the APA text file with the CLI's text parser and map each parsed
    reference back to its benchmark row (by position when the counts match,
    otherwise by title similarity)."""
    from difflib import SequenceMatcher
    text = (HERE / "psych_benchmark_apa.txt").read_text(encoding="utf-8")
    parsed = checker.parse_references(text) or []
    all_rows = load_rows()
    print(f"APA text: {len(parsed)} references extracted from {len(all_rows)} entries", flush=True)
    wanted = {r["id"] for r in rows}
    if len(parsed) == len(all_rows):
        return {row["id"]: ref for row, ref in zip(all_rows, parsed) if row["id"] in wanted}
    out = {}
    for row in all_rows:
        best, best_s = None, 0.0
        for ref in parsed:
            sc = SequenceMatcher(None, row["title"].lower(), (ref.get("title") or "").lower()).ratio()
            if sc > best_s:
                best, best_s = ref, sc
        if best is not None and best_s >= 0.8 and row["id"] in wanted:
            out[row["id"]] = best
    return out


def score(records):
    """Per-category metrics. Only rows with label_status == verified count."""
    out = {}
    scored = [r for r in records if r["label_status"] == "verified"]
    real = [r for r in scored if r["label"] == "real"]
    corr = [r for r in scored if r["label"] == "corrupted"]

    def fp_block(rows):
        n = len(rows)
        strict = sum(r["status"] in FLAG_STRICT for r in rows)
        anyf = sum(r["status"] in FLAG_ANY for r in rows)
        return dict(n=n, flagged_strict=strict, fp_rate_strict=round(strict / n, 3) if n else None,
                    flagged_any=anyf, fp_rate_any=round(anyf / n, 3) if n else None,
                    statuses=dict(Counter(r["status"] for r in rows)))

    out["real_all"] = fp_block(real)
    out["real_by_category"] = {c: fp_block([r for r in real if r["category"] == c])
                               for c in sorted({r["category"] for r in real})}

    # A corrupted reference that was never extracted was not detected.
    det_any = FLAG_ANY - {"not_extracted"}
    det_strict = FLAG_STRICT - {"not_extracted"}

    def det_block(rows, etype):
        n = len(rows)
        anyf = sum(r["status"] in det_any for r in rows)
        strict = sum(r["status"] in det_strict for r in rows)
        keys = SPECIFIC[etype]
        spec = sum(1 for r in rows if r["status"] in det_any and any(k in " ".join(r["types"]).lower() for k in keys))
        return dict(n=n, detected_any=anyf, detection_rate_any=round(anyf / n, 3) if n else None,
                    detected_strict=strict, detection_rate_strict=round(strict / n, 3) if n else None,
                    detected_specific=spec, detection_rate_specific=round(spec / n, 3) if n else None,
                    statuses=dict(Counter(r["status"] for r in rows)))

    out["corrupted_by_type"] = {t: det_block([r for r in corr if r["error_type"] == t], t)
                                for t in sorted({r["error_type"] for r in corr})}
    n = len(corr)
    out["corrupted_all"] = dict(n=n, detected_any=sum(r["status"] in det_any for r in corr),
                                detection_rate_any=round(sum(r["status"] in det_any for r in corr) / n, 3) if n else None)
    out["crashes"] = sum(r["status"] == "crash" for r in records)
    out["not_extracted"] = sum(r["status"] == "not_extracted" for r in records)
    out["matched_sources_real"] = dict(Counter(r.get("matched_source") or "(none)" for r in real))
    return out


def print_tables(summary, label):
    print(f"\n=== {label}: real references (false positives) ===")
    print(f"{'category':<16}{'n':>4}{'FP strict':>11}{'FP any':>9}   statuses")
    rows = list(summary["real_by_category"].items()) + [("ALL", summary["real_all"])]
    for c, b in rows:
        print(f"{c:<16}{b['n']:>4}{b['fp_rate_strict']*100:>10.1f}%{b['fp_rate_any']*100:>8.1f}%   {b['statuses']}")
    print(f"\n=== {label}: corrupted references (detection) ===")
    print(f"{'error type':<17}{'n':>4}{'any':>8}{'strict':>8}{'specific':>10}   statuses")
    for t, b in summary["corrupted_by_type"].items():
        print(f"{t:<17}{b['n']:>4}{b['detection_rate_any']*100:>7.1f}%{b['detection_rate_strict']*100:>7.1f}%"
              f"{b['detection_rate_specific']*100:>9.1f}%   {b['statuses']}")
    print(f"crashes: {summary['crashes']}   not extracted from input: {summary.get('not_extracted', 0)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--cache", default=None, help="API response cache dir (shared across runs for comparability)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--only", default="")
    ap.add_argument("--input", choices=["bib", "apa"], default="bib",
                    help="bib: structured BibTeX (isolates verification). apa: plain APA text "
                         "through the CLI's text parser (tests extraction + verification).")
    args = ap.parse_args()
    logging.basicConfig(level=logging.WARNING)

    rows = load_rows()
    if args.only:
        keep = set(args.only.split(","))
        rows = [r for r in rows if r["id"] in keep]
    checker = ArxivReferenceChecker(llm_config={"disabled": True}, cache_dir=args.cache, enable_parallel=False)
    if args.input == "bib":
        refs = {r["bibtex_key"]: r for r in checker._parse_bibtex_references((HERE / "psych_benchmark.bib").read_text(encoding="utf-8"))}
    else:
        refs = map_apa_references(checker, rows)

    out_dir = HERE / "results"
    out_dir.mkdir(exist_ok=True)
    records = []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        not_extracted = [r for r in rows if r["id"] not in refs]
        for r in not_extracted:
            rec = {k: r[k] for k in ("id", "label", "error_type", "error_subtype", "category", "type", "language", "label_status", "title", "year")}
            rec.update(status="not_extracted", types=[], messages=["reference was not extracted from the input text"])
            records.append(rec)
        futs = {pool.submit(check_one, checker, refs[r["id"]]): r for r in rows if r["id"] in refs}
        for i, f in enumerate(as_completed(futs), 1):
            row = futs[f]
            res = f.result()
            rec = {k: row[k] for k in ("id", "label", "error_type", "error_subtype", "category", "type", "language", "label_status", "title", "year")}
            rec.update(res)
            records.append(rec)
            print(f"[{i}/{len(rows)}] {row['id']:<5} {row['label']:<9} {row['error_type']:<15} -> {res['status']:<13} "
                  f"{res.get('matched_source',''):<18} {row['title'][:50]}", flush=True)
    records.sort(key=lambda r: r["id"])
    with open(out_dir / f"{args.label}.jsonl", "w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary = score(records)
    summary["source_tree"] = str(SRC)
    summary["input"] = args.input
    summary["label"] = args.label
    summary["seconds"] = round(time.time() - t0)
    (out_dir / f"{args.label}_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print_tables(summary, args.label)
    print(f"elapsed {summary['seconds']}s")


if __name__ == "__main__":
    main()
