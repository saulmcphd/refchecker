"""Score retraction flagging on retractions.csv / retractions.bib.

    python tests/benchmark/run_retractions.py --label <name> [--cache DIR]

Uses the same source-tree selection (REFCHECKER_SRC) and deterministic,
no-LLM checker setup as run_benchmark.py.
"""

import argparse
import csv
import json
import logging
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_benchmark as rb  # noqa: E402  (sets up sys.path for the chosen source tree)

RETRACTION_TYPES = {"retracted"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--cache", default=None)
    args = ap.parse_args()
    logging.getLogger().setLevel(logging.WARNING)

    rows = {r["id"]: r for r in csv.DictReader(open(HERE / "retractions.csv", encoding="utf-8"))}
    checker = rb.ArxivReferenceChecker(llm_config={"disabled": True}, cache_dir=args.cache, enable_parallel=False)
    refs = checker._parse_bibtex_references((HERE / "retractions.bib").read_text(encoding="utf-8"))
    out, tp, fp, fn, tn = [], 0, 0, 0, 0
    for ref in refs:
        row = rows[ref["bibtex_key"]]
        result = checker.verify_reference(None, ref)
        errors = next((x for x in result if isinstance(x, list)), []) or []
        kinds = [e.get("warning_type") or e.get("error_type") for e in errors]
        flagged = any(k in RETRACTION_TYPES for k in kinds)
        truth = row["label"] == "retracted"
        tp += flagged and truth
        fp += flagged and not truth
        fn += (not flagged) and truth
        tn += (not flagged) and not truth
        out.append({"id": row["id"], "label": row["label"], "flagged": flagged, "issue_types": kinds,
                    "details": [e.get("warning_details") or e.get("error_details") for e in errors]})
        print(f"{row['id']} {row['label']:14s} flagged={flagged!s:5s} {kinds}")
    summary = {"label": args.label, "source_tree": str(rb.SRC), "retracted_flagged": tp, "retracted_missed": fn,
               "controls_flagged": fp, "controls_clean": tn}
    (HERE / "results" / f"retractions_{args.label}.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n", encoding="utf-8")
    (HERE / "results" / f"retractions_{args.label}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"retracted flagged {tp}/{tp + fn}; controls flagged {fp}/{fp + tn}")


if __name__ == "__main__":
    main()
