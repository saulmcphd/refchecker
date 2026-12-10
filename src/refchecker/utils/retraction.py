"""Retraction and expression-of-concern signals for cited works.

Sources, all free and unauthenticated:

- Crossref ``updated-by``: editorial notices linked to a work. Since 2023
  Crossref carries the Retraction Watch database, so retractions recorded by
  Retraction Watch appear here with ``source: retraction-watch`` even when
  the publisher never deposited the notice.
- OpenAlex ``is_retracted``.

Only structured data counts. A retraction is reported only when one of
these sources says so; a work with no notice is not reported as "not
retracted", because coverage is incomplete.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

RETRACTION_TYPES = {'retraction', 'withdrawal', 'removal', 'partial_retraction'}
CONCERN_TYPES = {'expression_of_concern'}

_DOI_RE = re.compile(r'10\.\d{4,9}/\S+', re.IGNORECASE)


def _clean_doi(value: Any) -> str:
    text = str(value or '').strip()
    match = _DOI_RE.search(text)
    return match.group(0).rstrip('.,;)').lower() if match else ''


def _record_doi(verified_data: Dict[str, Any]) -> str:
    ext = verified_data.get('externalIds') or {}
    return _clean_doi(
        verified_data.get('doi') or verified_data.get('DOI')
        or ext.get('DOI') or ext.get('doi')
    )


def notices_from_crossref(work: Optional[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Editorial notices (retractions, expressions of concern, ...) that a
    Crossref work record lists in ``updated-by``."""
    out = []
    for update in (work or {}).get('updated-by') or []:
        if not isinstance(update, dict):
            continue
        kind = str(update.get('type') or '').lower().replace('-', '_')
        if kind in RETRACTION_TYPES or kind in CONCERN_TYPES:
            out.append({
                'type': kind,
                'notice_doi': _clean_doi(update.get('DOI')),
                'source': str(update.get('source') or 'publisher'),
            })
    return out


def _describe_source(source: str) -> str:
    return {
        'retraction-watch': 'Retraction Watch, via Crossref',
        'publisher': 'the publisher, via Crossref',
    }.get(source, f'{source}, via Crossref')


def build_retraction_issue(notices: List[Dict[str, str]], openalex_retracted: bool = False) -> Optional[Dict[str, Any]]:
    """A warning entry for the checker's error list, or None."""
    retractions = [n for n in notices if n['type'] in RETRACTION_TYPES]
    concerns = [n for n in notices if n['type'] in CONCERN_TYPES]
    if retractions:
        n = retractions[0]
        what = 'withdrawn' if n['type'] == 'withdrawal' else 'retracted'
        detail = f"This work has been {what}."
        if n['notice_doi']:
            detail += f" Notice: https://doi.org/{n['notice_doi']}"
        detail += f" (source: {_describe_source(n['source'])})."
        detail += " Check that citing it is intended, e.g. when discussing the retraction itself."
        return {'warning_type': 'retracted', 'warning_details': detail,
                'retraction_notice_doi': n['notice_doi'], 'retraction_source': n['source']}
    if openalex_retracted:
        return {'warning_type': 'retracted',
                'warning_details': "OpenAlex marks this work as retracted. Check that citing it is intended.",
                'retraction_source': 'openalex'}
    if concerns:
        n = concerns[0]
        detail = "An expression of concern has been published about this work."
        if n['notice_doi']:
            detail += f" Notice: https://doi.org/{n['notice_doi']}"
        detail += f" (source: {_describe_source(n['source'])})."
        return {'warning_type': 'expression_of_concern', 'warning_details': detail,
                'retraction_notice_doi': n['notice_doi'], 'retraction_source': n['source']}
    return None


def find_retraction_issue(
    verified_data: Optional[Dict[str, Any]],
    reference: Dict[str, Any],
    crossref_checker: Any = None,
) -> Optional[Dict[str, Any]]:
    """Look for a retraction or expression of concern on the matched work.

    Uses the matched record first (a Crossref record carries
    ``updated-by``; an OpenAlex record carries ``is_retracted``). Otherwise,
    when the work has a DOI and a Crossref checker is available, fetches
    the Crossref record for that DOI (cached by the checker)."""
    if not isinstance(verified_data, dict):
        return None
    notices = notices_from_crossref(verified_data)
    openalex_retracted = verified_data.get('is_retracted') is True
    if notices or openalex_retracted:
        return build_retraction_issue(notices, openalex_retracted)

    already_crossref = 'updated-by' in verified_data or verified_data.get('_matched_database') == 'CrossRef'
    doi = _record_doi(verified_data) or _clean_doi(reference.get('doi'))
    # arXiv DOIs (10.48550/...) are registered with DataCite, not Crossref.
    if not doi or doi.startswith('10.48550/') or already_crossref or crossref_checker is None:
        return None
    try:
        work = crossref_checker.get_work_by_doi(doi)
    except Exception as exc:  # network trouble must not fail the check
        logger.debug(f"Retraction lookup failed for {doi}: {exc}")
        return None
    return build_retraction_issue(notices_from_crossref(work))
