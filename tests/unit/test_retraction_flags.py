"""Retractions and expressions of concern are reported on matched works."""

from unittest.mock import Mock

from refchecker.utils.retraction import (
    build_retraction_issue,
    find_retraction_issue,
    notices_from_crossref,
)

# Crossref record of Stapel & Lindenberg (2011), Science, as returned by
# /works/10.1126/science.1201068 (trimmed).
STAPEL_CROSSREF = {
    "DOI": "10.1126/science.1201068",
    "title": "Coping with Chaos: How Disordered Contexts Promote Stereotyping and Discrimination",
    "updated-by": [{"type": "retraction", "DOI": "10.1126/science.334.6060.1202-a",
                    "source": "retraction-watch", "label": "Retraction"}],
    "_matched_database": "CrossRef",
}

REF = {"title": "Coping with chaos", "authors": ["Stapel, D. A.", "Lindenberg, S."], "year": 2011,
       "doi": "10.1126/science.1201068"}


def test_crossref_retraction_notice_becomes_a_warning():
    issue = find_retraction_issue(dict(STAPEL_CROSSREF), REF)
    assert issue["warning_type"] == "retracted"
    assert "https://doi.org/10.1126/science.334.6060.1202-a" in issue["warning_details"]
    assert "Retraction Watch" in issue["warning_details"]
    assert "error_type" not in issue  # a warning, not a citation error


def test_openalex_flag_is_used_when_present():
    issue = find_retraction_issue({"title": "X", "is_retracted": True, "_matched_database": "OpenAlex"}, REF)
    assert issue["warning_type"] == "retracted"


def test_record_without_notice_gets_a_cached_crossref_lookup_by_doi():
    crossref = Mock(get_work_by_doi=Mock(return_value=dict(STAPEL_CROSSREF)))
    s2_record = {"title": "Coping with chaos", "externalIds": {"DOI": "10.1126/SCIENCE.1201068"},
                 "_matched_database": "Semantic Scholar"}
    issue = find_retraction_issue(s2_record, REF, crossref)
    crossref.get_work_by_doi.assert_called_once_with("10.1126/science.1201068")
    assert issue["warning_type"] == "retracted"


def test_no_notice_means_no_flag_and_no_claim_of_clean():
    crossref = Mock(get_work_by_doi=Mock(return_value={"DOI": "10.1037/x", "updated-by": []}))
    assert find_retraction_issue({"title": "Y", "doi": "10.1037/x"}, {"title": "Y"}, crossref) is None


def test_crossref_match_is_not_looked_up_twice():
    crossref = Mock()
    find_retraction_issue({"title": "Y", "doi": "10.1037/x", "_matched_database": "CrossRef"}, {}, crossref)
    crossref.get_work_by_doi.assert_not_called()


def test_corrections_are_ignored_and_concerns_reported_separately():
    notices = notices_from_crossref({"updated-by": [
        {"type": "correction", "DOI": "10.1/c", "source": "publisher"},
        {"type": "expression_of_concern", "DOI": "10.1/e", "source": "publisher"},
    ]})
    assert [n["type"] for n in notices] == ["expression_of_concern"]
    assert build_retraction_issue(notices)["warning_type"] == "expression_of_concern"


def test_lookup_failure_does_not_break_the_check():
    crossref = Mock(get_work_by_doi=Mock(side_effect=RuntimeError("offline")))
    assert find_retraction_issue({"title": "Y", "doi": "10.1037/x"}, {}, crossref) is None


def test_hybrid_checker_appends_the_warning():
    from refchecker.checkers.enhanced_hybrid_checker import EnhancedHybridReferenceChecker
    hybrid = EnhancedHybridReferenceChecker.__new__(EnhancedHybridReferenceChecker)
    hybrid._verify_reference_core = Mock(return_value=(dict(STAPEL_CROSSREF), [], "https://doi.org/10.1126/science.1201068"))
    hybrid._postprocess_verification = lambda v, e, u, r: (v, e, u)
    hybrid._cross_verify_secondary = Mock()
    hybrid.crossref = None
    _data, errors, _url = hybrid.verify_reference(dict(REF))
    assert [e.get("warning_type") for e in errors] == ["retracted"]
