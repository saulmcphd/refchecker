# RefChecker for psychology references: baseline vs improved

*10 December 2026. All numbers come from runs saved in `results/`. No LLM or API key was used, and no paid API calls were made.*

## How this was measured

**The benchmark.** It has 224 labelled references; see `README.md` for full details.

- **163 real references.** Each was checked against an independent record (doi.org, the Library of Congress, DNB, BnF, or OpenAlex).
  - Classic articles: 35
  - Recent articles: 50
  - Books: 38
  - Chapters: 14
  - PsyArXiv preprints: 8
  - Non-English sources (German, French, Spanish, Portuguese): 18
  - One further reference (R114) is labelled "unsure" and is left out of scoring.
- **60 corrupted references.** Each has exactly one field changed (year, authors, journal or DOI), or is wholly fabricated.
- **A separate retraction set.** Six retracted papers, plus three controversial papers that have not been retracted, as controls.

**How the runs were done.**

- RefChecker ran in deterministic mode (no LLM).
- Every run used the same local cache of API answers, so differences between runs come from the code, not the data.
- Semantic Scholar answers vary from run to run. Every changed row was traced to its cause, and rows that changed because of API noise were re-run on the original code to confirm.
- The baseline is a re-run of the original code on the same cache. My first baseline run was hit by Semantic Scholar failures, which made the original code look slightly worse than it is.

**What "flagged" means.**

- *Strict* = error, "unverified" or "hallucination".
- *Any* = strict, plus warnings.

## Headline result

| | Original code | All changes combined |
|---|---|---|
| Real references flagged (strict) | 24/163 (14.7%) | **1/163 (0.6%)** |
| Real references flagged (incl. warnings) | 32/163 (19.6%) | **2/163 (1.2%)** |
| Books flagged (strict) | 17/38 (44.7%) | **0/38** |
| Non-English sources flagged | 4/18 (22.2%) | **0/18** |
| APA reference list read without an LLM | 0/224 | **224/224** |
| Retracted papers flagged | 0/6 | **6/6** (0/3 controls) |
| Plain-language reason and confidence level per reference | none | **all references** |

Detection of corrupted references, counting any flag:

| Corruption | Original | Combined |
|---|---|---|
| Fabricated | 12/12 | 12/12 |
| Wrong DOI | 12/12 | 12/12 |
| Wrong year | 12/12 | 11/12 |
| Wrong journal | 11/12 | 11/12 |
| Swapped authors | 9/12 | 9/12 |

The one wrong-year reference now missed is Festinger dated 1962 instead of 1957. A real 1962 Stanford UP reissue exists (OCLC 921356), so this is arguably a flaw in my benchmark label rather than a checker failure. I have still counted it as a miss.

## Changes

Each change is on its own branch, has tests, and passes the full test suite. The only failures in the suite are 24 tests that also fail on the original code. They are caused by symlinked test fixtures that Windows checks out as text files.

**1. `fix/reject-book-review-matches`**

- A cited book is no longer "verified" against a journal's review of it (reviewer listed as author, journal as venue), against a chapter of another book with the same title, or against a record that shares none of the cited authors.
- Previously, books such as Bowlby (1969), Allport (1954) and Beck et al. (1979) received invented author, year and venue errors.

**2. `feature/open-library-book-fallback`** (built on branch 1)

- When nothing else finds a cited book, the tool looks it up in Open Library (free, no key).
- A match needs a close title and the first author on the record.
- A cited year counts as correct if any recorded edition has that year.
- For a book that *was* matched elsewhere but shows a year mismatch, the mismatch is dropped only if the cited year is a recorded edition year.

**3. `fix/crossref-subtitle`**

- Crossref stores "The PHQ-9" and "Validity of a brief…" as separate title and subtitle fields.
- Comparing only the main title flagged full APA titles as mismatches.

**4. `feature/apa-deterministic-parser`**

- Without an LLM key, the original code could not read APA author–year lists at all.
- A cautious parser now handles articles, books, edited-book chapters and preprints, including APA 7's "…" for long author lists.
- It skips any entry it cannot read confidently rather than guessing.

**5. `feature/docx-input`**

- The command-line tool now accepts Word files.
- The WebUI already did; both now share one reader that finds the reference section.

**6. `feature/retraction-flags`**

- Every matched work is checked for a retraction or expression of concern.
- Sources: Crossref's `updated-by` field (which includes Retraction Watch data) and OpenAlex's `is_retracted` field.
- This is shown as a warning, with the notice's DOI and its source.
- A work without a notice is never called "not retracted".

**7. `feature/plain-language-results`**

- Every result now carries a confidence level (high / medium / low / not found), one plain sentence, and the closest record found.
  - For example: "Found in CrossRef. Minor differences: the year (you cited 1977; the record says 1974)."
- A "not found" result says explicitly that this alone does not mean the reference was invented.
- A match confirmed only by a library catalogue counts as "medium", because fewer details can be compared there.
- The sentence is shown in the CLI, stored in the CLI report records, and included in the WebUI result payload and reference card.
- The deterministic author-mismatch message no longer says "likely … fabricated paper".

Confidence level against the ground truth (combined run, `results/combined_plain.jsonl`):

| | High | Medium | Low | Not found |
|---|---|---|---|---|
| Real (163) | 143 | 19 | 1 | 0 |
| Fabricated (12) | 0 | 0 | 0 | 12 |
| Wrong DOI (12) | 0 | 0 | 12 | 0 |
| Swapped authors (12) | 3 | 0 | 8 | 1 |
| Wrong journal (12) | 1 | 11 | 0 | 0 |
| Wrong year (12) | 0 | 12 | 0 | 0 |

Most of the 19 "medium" real references are books confirmed through Open Library. The one "low" real reference is R054, my own data-entry error.

How much each change helped on its own:

| Change (each measured on the same cache) | Real refs flagged, strict |
|---|---|
| Original code | 14.7% |
| + reject book-review matches (first version) | 12.9% |
| + Open Library fallback | 7.4% |
| + broader review rejection and chapter rule | 2.5% |
| + edition-year check | 2.5% strict / 3.1% incl. warnings |
| + Crossref subtitle (combined run) | 0.6% / 1.2% |

The broader review rule made things slightly *worse* on its own (12.9% → 13.5%), because it turns wrong matches into "not found". It was kept only because, together with Open Library, it cut the rate from 7.4% to 3.7%.

## Remaining weaknesses

- **Swapped author order goes undetected.** Swapping the first two authors (3 of the 4 cases) passes, in both the original and the new code. One wrong journal (C034) also passes in both.
- **Wrong journals produce only a warning.** The flag names the right field, but it is not an error.
- **Generated test text is optimistic.** The APA text in this benchmark was produced from clean metadata. Real manuscripts have line breaks, typos and odd formats, so expect lower extraction rates in practice.
- **Two real references are still flagged.**
  - R054 is my own data-entry error: I listed 10 of its 64 authors and ended with "&", so the flag is correct.
  - R112 (Gilligan, 1982) gets a year warning because Semantic Scholar holds the 2009 edition, and Open Library's records did not settle it.
- **The web reference card change is untested.** It adds one small line, but I did not run the frontend test suite, which needs `npm install`. LLM-generated explanations (used only when an LLM key is set) were not reviewed for "fabricated" wording.
- **The WebUI does not yet show retraction warnings with special styling.** They appear as ordinary warnings.
- **Some ground truth overlaps with the tool's sources.** Three references were confirmed only through Open Library or OpenAlex, which the tool also uses. Retraction labels rely on Crossref and OpenAlex, which both draw on Retraction Watch.
- **The benchmark is small and narrow.** It covers 224 references, all in psychology. Live APIs change, so a re-run can differ by a row or two.

## Upstream or fork?

**Recommendation: contribute upstream in small PRs; don't maintain a fork.**

**Why upstream:**

- The maintainer actively merges fixes; the repo has 593 stars and few open issues.
- Every change here is small, lives in the shared core, keeps CLI, bulk and WebUI behaving the same (as AGENTS.md requires), and comes with tests and benchmark evidence.
- A fork would have to track a fast-moving 8,000-line core.

**Suggested PR order:**

1. Crossref subtitle, and the plain-language wording fix
2. Book-review guard
3. Open Library fallback
4. Retraction flags
5. DOCX input
6. APA parser
7. The benchmark itself, as a test resource

**Before opening PRs**, coordinate with the two forks that already cover this ground:

- katalyst-education/refChecker_sourceVer, which has Open Library, Google Books, DNB and book editions;
- ArioMoniri/refchecker, which has PubMed and deterministic parsers.

Offer them the benchmark as shared evidence, so the three efforts converge instead of competing.

**Housekeeping:** the commits use the author name and email set in this repository's local git config. Check them before pushing.
