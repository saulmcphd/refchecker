"""Plain-language summaries and confidence levels for checked references."""

from refchecker.core.plain_language import explain_reference

REF = {"title": "Obedience to authority: An experimental view", "authors": ["Milgram, S."], "year": 1974}
RECORD = {"title": "Obedience to Authority", "authors": [{"name": "Stanley Milgram"}], "year": 1974,
          "url": "https://doi.org/10.1/x", "_matched_database": "CrossRef"}


def test_clean_match_is_high_confidence():
    out = explain_reference(REF, RECORD, [])
    assert out["confidence"] == "high"
    assert out["closest_match"]["source"] == "CrossRef"
    assert "match" in out["summary"]


def test_year_warning_is_medium_and_names_both_years():
    errors = [{"warning_type": "year", "warning_details": "Year mismatch:\n  cited: 1974\n  actual: 1977",
               "ref_year_correct": 1977}]
    out = explain_reference(REF, dict(RECORD, year=1977), errors)
    assert out["confidence"] == "medium"
    assert "you cited 1974; the record says 1977" in out["summary"]


def test_author_error_is_low_and_lists_record_authors():
    errors = [{"error_type": "author", "error_details": "Author mismatch", "ref_authors_correct": "Stanley Milgram"}]
    out = explain_reference(dict(REF, authors=["Zimbardo, P."]), RECORD, errors)
    assert out["confidence"] == "low"
    assert "the record lists Stanley Milgram" in out["summary"]
    assert "Check the reference" in out["summary"]


def test_not_found_never_claims_fabrication():
    errors = [{"error_type": "unverified",
               "error_details": "Paper not found by any checker; no match in Semantic Scholar, CrossRef, OpenAlex"}]
    out = explain_reference(REF, None, errors)
    assert out["confidence"] == "not_found"
    assert out["closest_match"] is None
    assert "Semantic Scholar, CrossRef, OpenAlex" in out["summary"]
    assert "does not mean it was invented" in out["summary"]
    assert "fabricat" not in out["summary"].lower()


def test_catalogue_only_match_is_medium():
    record = dict(RECORD, _matched_database="Open Library")
    out = explain_reference(REF, record, [])
    assert out["confidence"] == "medium"
    assert "Only the title, first author and year" in out["summary"]


def test_retraction_notice_leads_the_summary():
    notice = {"warning_type": "retracted", "warning_details": "This work has been retracted. Notice: https://doi.org/10.1/r"}
    out = explain_reference(REF, RECORD, [notice])
    assert out["summary"].startswith("This work has been retracted.")
    assert out["confidence"] == "high"  # the citation itself matches


def test_cli_prints_a_line_for_flagged_references_only(capsys):
    from refchecker.core.refchecker import ArxivReferenceChecker
    checker = ArxivReferenceChecker.__new__(ArxivReferenceChecker)
    checker._display_plain_summary(REF, RECORD, [], None)
    assert capsys.readouterr().out == ""
    errors = [{"error_type": "unverified", "error_details": "Paper not found by any checker; no match in CrossRef"}]
    checker._display_plain_summary(REF, None, errors, None)
    out = capsys.readouterr().out
    assert "In plain words (Not found in the sources searched - check by hand)" in out


def test_webui_result_carries_the_same_summary():
    from backend.refchecker_wrapper import ProgressRefChecker
    wrapper = ProgressRefChecker.__new__(ProgressRefChecker)
    errors = [{"error_type": "unverified", "error_details": "Paper not found by any checker; no match in CrossRef"}]
    result = wrapper._format_verification_result(dict(REF), 0, None, errors, None)
    assert result["plain_language"] == explain_reference(REF, None, errors, None)


def test_long_author_lists_are_shortened():
    many = ", ".join(f"A. Author{i}" for i in range(64))
    errors = [{"error_type": "author", "error_details": "Author count mismatch", "ref_authors_correct": many}]
    out = explain_reference(REF, RECORD, errors)
    assert "A. Author0, A. Author1, A. Author2 and others" in out["summary"]
    assert "Author63" not in out["summary"]
