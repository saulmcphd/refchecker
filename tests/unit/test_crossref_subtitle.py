"""A cited "Title: Subtitle" must match a CrossRef record that stores the
subtitle in its own field.

CrossRef has `title: ["The PHQ-9"]` and `subtitle: ["Validity of a brief
depression severity measure"]`. APA citations give the full title, so
comparing against `title` alone flagged correct references.
"""

from unittest.mock import patch

from refchecker.checkers.crossref import CrossRefReferenceChecker, _title_similarity_with_subtitle

PHQ9 = {
    'DOI': '10.1046/j.1525-1497.2001.016009606.x',
    'type': 'journal-article',
    'title': ['The PHQ-9'],
    'subtitle': ['Validity of a brief depression severity measure'],
    'container-title': ['Journal of General Internal Medicine'],
    'author': [
        {'given': 'Kurt', 'family': 'Kroenke'},
        {'given': 'Robert L.', 'family': 'Spitzer'},
        {'given': 'Janet B. W.', 'family': 'Williams'},
    ],
    'issued': {'date-parts': [[2001, 9]]},
}


def _verify(reference, work):
    checker = CrossRefReferenceChecker()
    checker.cache_dir = None
    with patch.object(checker, '_get_work_by_doi_uncached', return_value=dict(work)):
        return checker.verify_reference(reference)


def _ref(title):
    return {
        'title': title,
        'authors': ['Kroenke, K.', 'Spitzer, R. L.', 'Williams, J. B. W.'],
        'year': 2001,
        'journal': 'Journal of General Internal Medicine',
        'doi': '10.1046/j.1525-1497.2001.016009606.x',
    }


def _title_errors(errors):
    return [e for e in errors if e.get('error_type') == 'title']


def test_full_apa_title_matches_title_plus_subtitle():
    _verified, errors, _url = _verify(_ref('The PHQ-9: Validity of a brief depression severity measure'), PHQ9)
    assert _title_errors(errors) == []


def test_title_without_subtitle_still_matches():
    _verified, errors, _url = _verify(_ref('The PHQ-9'), PHQ9)
    assert _title_errors(errors) == []


def test_a_different_title_is_still_a_mismatch():
    _verified, errors, _url = _verify(_ref('The GAD-7: A brief anxiety screening measure'), PHQ9)
    assert len(_title_errors(errors)) == 1


def test_similarity_helper_uses_the_better_form():
    work = {'title': 'Mindblindness', 'subtitle': 'An Essay on Autism and Theory of Mind'}
    assert _title_similarity_with_subtitle('Mindblindness: An essay on autism and theory of mind', work) >= 0.95
    assert _title_similarity_with_subtitle('Mindblindness', work) >= 0.95
    assert _title_similarity_with_subtitle('Mindblindness', {'title': 'Mindblindness', 'subtitle': ''}) >= 0.95
