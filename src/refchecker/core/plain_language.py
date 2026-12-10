"""Plain-language summary and confidence level for one checked reference.

Deterministic: built only from the checker's own result (matched record,
errors, warnings), so it works without an LLM and is identical in the CLI,
bulk and WebUI paths.

Confidence levels describe how well the citation is supported, not whether
it is "real":

- ``high``: found in a scholarly database and every checked detail matches.
- ``medium``: found, but with minor differences (warnings), or confirmed only
  by a library catalogue or web page, where fewer details can be compared.
- ``low``: a matching record was found, but key details (authors, title,
  DOI) differ.
- ``not_found``: no source checked had it. This is not evidence that the
  reference was invented: books, chapters, older and non-English works are
  often missing from these databases.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

CONFIDENCE_LABELS = {
    'high': 'Found - details match',
    'medium': 'Found - minor differences',
    'low': 'Found, but details differ - check this reference',
    'not_found': 'Not found in the sources searched - check by hand',
}

# Sources that confirm only a few fields (title, first author, year).
_SHALLOW_SOURCES = {'open library', 'web page', 'webpage', 'llm search', 'url'}

_INFO_TYPES = {'url', 'info'}
_NOTICE_TYPES = {'retracted', 'expression_of_concern'}

_FIELD_NAMES = {
    'year': 'year',
    'author': 'authors',
    'title': 'title',
    'venue': 'journal or venue',
    'doi': 'DOI',
    'arxiv_id': 'arXiv ID',
    'pages': 'pages',
    'volume': 'volume',
}


def _kind(issue: Dict[str, Any]) -> str:
    return str(issue.get('error_type') or issue.get('warning_type') or issue.get('info_type') or '').lower()


def _names(authors: Any, limit: int = 3) -> str:
    names = []
    for a in authors or []:
        if isinstance(a, dict):
            a = a.get('name') or ' '.join(p for p in (a.get('given'), a.get('family')) if p)
        a = str(a or '').strip()
        if a:
            names.append(a)
    if not names:
        return ''
    shown = ', '.join(names[:limit])
    return shown + (' et al.' if len(names) > limit else '')


def _record_title(verified_data: Optional[Dict[str, Any]]) -> str:
    title = (verified_data or {}).get('title') or (verified_data or {}).get('display_name') or ''
    if isinstance(title, list):
        title = title[0] if title else ''
    return str(title).strip()


def _record_year(verified_data: Optional[Dict[str, Any]]):
    vd = verified_data or {}
    return vd.get('year') or vd.get('publication_year')


def _source_name(verified_data: Optional[Dict[str, Any]]) -> str:
    vd = verified_data or {}
    return str(vd.get('_matched_database') or vd.get('_matched_checker') or '').strip()


def _correct_value(issue: Dict[str, Any], field: str) -> str:
    value = issue.get(f'ref_{field}_correct')
    if value in (None, ''):
        # Fall back to the "actual:" line of the three-line mismatch message.
        details = str(issue.get('error_details') or issue.get('warning_details') or '')
        match = re.search(r'actual:\s*(.+)', details)
        value = match.group(1).strip() if match else ''
    return str(value).strip()


def _describe_issue(issue: Dict[str, Any], reference: Dict[str, Any]) -> str:
    kind = _kind(issue)
    if kind == 'year':
        correct = _correct_value(issue, 'year')
        cited = reference.get('year')
        if cited and correct:
            return f'the year (you cited {cited}; the record says {correct})'
        return 'the year'
    if kind == 'author':
        correct = _correct_value(issue, 'authors')
        parts = [p for p in correct.split(', ') if p]
        if len(parts) > 6:  # long lists: first names only
            correct = ', '.join(parts[:3]) + ' and others'
        return f'the authors (the record lists {correct})' if correct else 'the authors'
    if kind == 'title':
        correct = _correct_value(issue, 'title')
        return f'the title (the record has "{correct}")' if correct else 'the title'
    if kind == 'venue':
        correct = _correct_value(issue, 'venue')
        return f'the journal or venue (the record has "{correct}")' if correct else 'the journal or venue'
    if kind == 'doi':
        correct = _correct_value(issue, 'doi')
        return f'the DOI (the record has {correct})' if correct else 'the DOI'
    return _FIELD_NAMES.get(kind, kind.replace('_', ' ') or 'some details')


def _join(parts: List[str]) -> str:
    if len(parts) <= 1:
        return ''.join(parts)
    return ', '.join(parts[:-1]) + ' and ' + parts[-1]


def _sources_searched(unverified_issue: Dict[str, Any]) -> str:
    details = str(unverified_issue.get('error_details') or '')
    match = re.search(r'no match in ([^;]+)', details)
    return match.group(1).strip() if match else ''


def explain_reference(
    reference: Dict[str, Any],
    verified_data: Optional[Dict[str, Any]],
    errors: Optional[List[Dict[str, Any]]],
    hallucination_assessment: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Summarise one checked reference for a non-specialist reader.

    Returns ``{'confidence', 'label', 'summary', 'closest_match'}``.
    ``closest_match`` is the record the reference was compared with (or
    None when nothing was found)."""
    errors = [e for e in (errors or []) if isinstance(e, dict)]
    unverified = [e for e in errors if _kind(e) == 'unverified']
    notices = [e for e in errors if _kind(e) in _NOTICE_TYPES]
    hard = [e for e in errors if 'error_type' in e and _kind(e) not in ({'unverified'} | _INFO_TYPES | _NOTICE_TYPES)]
    soft = [e for e in errors if 'error_type' not in e and 'warning_type' in e and _kind(e) not in _NOTICE_TYPES]

    source = _source_name(verified_data)
    closest = None
    if verified_data and not unverified:
        closest = {
            'source': source,
            'title': _record_title(verified_data),
            'authors': _names(verified_data.get('authors'), limit=5),
            'year': _record_year(verified_data),
            'url': verified_data.get('url') or '',
        }

    found_in = f' in {source}' if source else ''
    if unverified or not verified_data:
        confidence = 'not_found'
        searched = _sources_searched(unverified[0]) if unverified else ''
        summary = f"Not found in {searched}." if searched else "Not found in the sources searched."
        summary += (" That alone does not mean it was invented: books, chapters, older and"
                    " non-English works are often missing from these databases."
                    " Check it in a library catalogue or Google Scholar.")
        verdict = str((hallucination_assessment or {}).get('verdict') or '').upper()
        if verdict == 'LIKELY':
            summary += " Further automated checks found no matching work either, so treat it as doubtful until checked."
    elif hard:
        confidence = 'low'
        summary = (f"A matching record was found{found_in}, but these details differ: "
                   f"{_join([_describe_issue(e, reference) for e in hard + soft])}."
                   " Check the reference against the original source.")
    elif soft:
        confidence = 'medium'
        summary = (f"Found{found_in}. Minor differences: "
                   f"{_join([_describe_issue(e, reference) for e in soft])}.")
    elif source.lower() in _SHALLOW_SOURCES:
        confidence = 'medium'
        summary = (f"Found{found_in}. Only the title, first author and year could be compared"
                   " with that source.")
    else:
        confidence = 'high'
        summary = f"Found{found_in}; the details checked match."

    if notices:
        notice_text = str(notices[0].get('warning_details') or notices[0].get('error_details') or '').strip()
        summary = f"{notice_text} {summary}".strip()

    return {
        'confidence': confidence,
        'label': CONFIDENCE_LABELS[confidence],
        'summary': summary,
        'closest_match': closest,
    }
