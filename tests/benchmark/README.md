# Psychology reference benchmark

A labelled set of 224 references for measuring how RefChecker behaves on
psychology and social-science bibliographies: books, chapters, classic papers,
preprints and non-English sources, which tend to cause false alarms.

| File | What it is |
| --- | --- |
| `candidates_real.py`, `candidates_registry.json` | The 164 real references (R001–R164), entered by hand or frozen from Crossref |
| `verify_candidates.py` | Checks each real reference against an independent record and writes `verification_log.json` |
| `build_benchmark.py` | Adds 60 corrupted references and writes `psych_benchmark.csv`, `.bib` and `_apa.txt` |
| `run_benchmark.py` | Runs RefChecker on the benchmark and scores it |
| `results/` | Saved runs (`<label>.jsonl` per reference, `<label>_summary.json`) |

## Ground truth

**Real references (164).** Each one was checked against an independent record:

- for DOIs, the DOI's own metadata from doi.org;
- for books, the Library of Congress, DNB (German) or BnF (French) catalogue;
- for articles without a DOI, OpenAlex.

To pass, the title must be similar (at least 0.85), the year must match (either
the online or the print year), and the first author must match. The full record
is in `verification_log.json`.

- 163 references are `verified`.
- **R114** (Shadish, Cook & Campbell, 2002) is labelled `unsure`. Catalogues
  give 2001, while the book is usually cited as 2002. It is left out of scoring.
- R093, R097 and R140 could only be confirmed through Open Library or OpenAlex,
  which RefChecker may also use. They are marked `independent=False`.

| Category | n |
| --- | --- |
| classic_article (pre-1980) | 35 |
| article | 50 |
| book | 38 |
| chapter | 14 |
| preprint (PsyArXiv) | 8 |
| non_english (de, fr, es, pt) | 18 |

**Corrupted references (60).** Each takes a different real reference and
changes exactly one field:

| Error type | n | Change |
| --- | --- | --- |
| wrong_year | 12 | Year shifted by 1–5 years |
| swapped_authors | 12 | Authors taken from another work (8), or the first two authors swapped (4) |
| wrong_journal | 12 | Journal replaced with another real psychology journal |
| wrong_doi | 12 | DOI of another real paper |
| fabricated | 12 | Plausible but invented works |

Every fabricated reference was checked to have no close match in Crossref
(highest title similarity 0.73), and each of its DOIs fails to resolve
(`python verify_candidates.py --check-fabricated`).

"Not found" does not prove a reference was fabricated, and the scoring does not
treat it that way. A fabricated entry counts as *detected* when RefChecker does
not mark it verified.

## Running

```powershell
python tests/benchmark/run_benchmark.py --label baseline --cache tests/benchmark/.cache
python tests/benchmark/run_benchmark.py --label baseline_apa --input apa --cache tests/benchmark/.cache
$env:REFCHECKER_SRC = "..\other-worktree\src"; python tests/benchmark/run_benchmark.py --label feature_x --cache tests/benchmark/.cache
```

- `--input bib` (the default) feeds the BibTeX file.
- `--input apa` feeds the APA-formatted text through the same parser the CLI
  uses. Rows that come out of parsing unrecognised are marked `not_extracted`.
- The runs use no LLM. Every reference goes through the deterministic path
  (`llm_config={"disabled": True}`).
- The shared `--cache` makes runs comparable and keeps API traffic low. It is
  not committed.

## Scoring

The following apply to rows labelled `verified` only.

- **FP strict**: a real reference ends up as `error`, `unverified`,
  `hallucination` or `not_extracted`.
- **FP any**: FP strict, plus `warning`.
- **Detection (any)**: a corrupted reference is anything other than `verified`.
- **Detection (strict)**: a corrupted reference is `error`, `unverified` or
  `hallucination`.
- **Detection (specific)**: the flag names the field that was changed. For
  example, a wrong year produces a year message.

## Caveats

- The APA text was generated from clean metadata. Real manuscripts are messier,
  so APA-mode results here are optimistic.
- Some sources record a book under the year it was reprinted or published
  online, so an "error" can reflect the source's metadata rather than RefChecker.
- Results depend on live APIs (Semantic Scholar, Crossref, OpenAlex and others),
  so a re-run may differ slightly. Semantic Scholar may throttle you if you don't
  use an API key.
