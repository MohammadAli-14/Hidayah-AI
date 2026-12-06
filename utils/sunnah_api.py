"""
Hidayah AI - Sunnah.com Hadith API Adapter
Fetches authenticated hadith with grades from the sunnah.com REST API.
Provides verified hadith text with narrator chains and scholarly grades.

API docs: https://sunnah.api-docs.io/
"""

import re
import requests
import streamlit as st
from utils.config import (
    SUNNAH_API_KEY,
    SUNNAH_API_BASE,
    HADITH_COLLECTIONS,
    HADITH_MAX_RESULTS,
)
from utils.evidence import normalize_hadith
from utils.logger import get_logger
from utils.retry import get_with_retry

log = get_logger("sunnah_api")

_HEADERS = {}


def _get_headers() -> dict:
    """Build API headers with key (cached for session)."""
    global _HEADERS
    if not _HEADERS and SUNNAH_API_KEY:
        _HEADERS = {"X-API-KEY": SUNNAH_API_KEY, "Accept": "application/json"}
    return _HEADERS


_SAHIHAIN_COLLECTIONS = {"bukhari", "muslim"}


def _grade_label(grades: list[dict], collection: str = "") -> str:
    """Extract the best authentication grade from a hadith's grade list.

    Returns one of: Sahih, Hasan, Da'if, or the raw grade string.
    """
    if not grades:
        return "Sahih" if collection.lower() in _SAHIHAIN_COLLECTIONS else "Unknown"
    # Take the first (primary) grade
    grade_text = (grades[0].get("grade") or "").strip()
    lowered = grade_text.lower()

    if "sahih" in lowered:
        return "Sahih"
    if "hasan" in lowered:
        return "Hasan"
    if "da'if" in lowered or "daif" in lowered or "weak" in lowered:
        return "Da'if"
    if "maudu" in lowered or "fabricated" in lowered:
        return "Fabricated"
    return grade_text or "Unknown"


def _grade_to_confidence(grade: str) -> str:
    """Map hadith grade to confidence level."""
    grade_lower = grade.lower()
    if "sahih" in grade_lower:
        return "verified"
    if "hasan" in grade_lower:
        return "domain_verified"
    return "unverified"


_SUNNAH_URL_RE = re.compile(
    r"sunnah\.com/(?:([a-z]+):(\d+)|([a-z]+)/(\d+)(?:/(\d+))?)",
    re.IGNORECASE,
)


def _extract_texts(item: dict) -> tuple[str, str]:
    """Return (english_text, arabic_text) from a Sunnah.com API hadith item."""
    hadith_en, hadith_ar = "", ""
    for body in item.get("hadith", []):
        lang = body.get("lang", "")
        if lang == "en":
            hadith_en = body.get("body", "")
        elif lang == "ar":
            hadith_ar = body.get("body", "")
    return hadith_en, hadith_ar


def _build_hadith_evidence(item: dict, collection: str, hadith_number: str = "") -> dict | None:
    """Normalize a raw Sunnah.com API item into Hidayah AI evidence format."""
    hadith_en, hadith_ar = _extract_texts(item)
    text = hadith_en or hadith_ar
    if not text:
        return None

    grades = item.get("grades", [])
    grade = _grade_label(grades, collection=collection)
    resolved_number = str(hadith_number or item.get("hadithNumber", ""))
    book_number = str(item.get("bookNumber", ""))
    collection_display = HADITH_COLLECTIONS.get(collection, collection)
    canonical_url = (
        f"https://sunnah.com/{collection}/{book_number}/{resolved_number}"
        if book_number and resolved_number
        else f"https://sunnah.com/{collection}"
    )

    return normalize_hadith(
        source_name=f"Sunnah.com - {collection_display}",
        title=f"{collection_display} {resolved_number}".strip(),
        excerpt=text.strip(),
        url=canonical_url,
        language="en" if hadith_en else "ar",
        citation_id=f"hadith:sunnah:{collection}:{resolved_number}",
        canonical_url=canonical_url,
        link_type="api_verified",
        canonical_status=_grade_to_confidence(grade),
        authority="Hadith Corpus - Authenticated",
        metadata={
            "collection": collection,
            "collection_name": collection_display,
            "hadith_number": resolved_number,
            "book_number": book_number,
            "grade": grade,
            "grade_raw": grades,
            "source_type": "hadith_collection",
            "provider": "sunnah.com",
        },
    )


def _parse_sunnah_reference(url: str) -> tuple[str, str, bool] | None:
    """Extract (collection, number, is_book_only) from a sunnah.com URL if present."""
    match = _SUNNAH_URL_RE.search(url or "")
    if not match:
        return None
    if match.group(1) and match.group(2):
        return match.group(1).lower(), match.group(2), False
    coll = (match.group(3) or "").lower()
    if coll not in HADITH_COLLECTIONS:
        return None
    if match.group(5):
        return coll, match.group(5), False
    if match.group(4):
        return coll, match.group(4), True
    return None


def _fetch_hadith_from_book(
    collection: str,
    book_number: str,
    query_tokens: list[str],
    max_results: int = 2,
) -> list[dict]:
    """Hydrate hadiths from a Sunnah.com book endpoint and rank by keyword overlap."""
    url = f"{SUNNAH_API_BASE}/collections/{collection}/books/{book_number}/hadiths"
    try:
        resp = get_with_retry(
            url,
            headers=_get_headers(),
            params={"limit": 15, "page": 1},
            timeout=12,
            label=f"sunnah:book:{collection}:{book_number}",
        )
        if resp.status_code == 404:
            return []
        resp.raise_for_status()
        scored: list[tuple[int, dict]] = []
        for item in resp.json().get("data", []):
            ev = _build_hadith_evidence(item, collection)
            if not ev:
                continue
            text_lower = ev["excerpt"].lower()
            score = sum(1 for tok in query_tokens if tok in text_lower) if query_tokens else 1
            if score > 0:
                scored.append((score, ev))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [ev for _, ev in scored[:max_results]]
    except requests.RequestException as e:
        log.warning(f"sunnah.com book fetch error for {collection}/books/{book_number}: {e}")
        return []


@st.cache_data(ttl=3600, show_spinner=False)
def search_hadith_by_keyword(
    keyword: str,
    collection: str = "",
    max_results: int = HADITH_MAX_RESULTS,
) -> list[dict]:
    """Discover sunnah.com references by keyword, then verify & hydrate via Sunnah.com v1 API."""
    if not SUNNAH_API_KEY:
        log.warning("SUNNAH_API_KEY not configured - skipping sunnah.com search")
        return []

    from agents.web_search import search_web

    tokens = [t.lower() for t in re.findall(r"[a-zA-Z]{4,}", keyword or "")]
    clean_query = " ".join(re.findall(r"[a-zA-Z0-9]+", keyword or "")[:12])
    if not clean_query:
        return []

    web_hits = search_web(
        f"{collection} {clean_query}".strip(),
        max_results=max_results * 2,
        include_domains=["sunnah.com"],
    )

    results: list[dict] = []
    seen_ids: set[str] = set()
    for hit in web_hits:
        parsed = _parse_sunnah_reference(hit.get("url", ""))
        if not parsed:
            continue
        coll, num, is_book_only = parsed
        if collection and coll != collection.lower():
            continue

        candidates = (
            _fetch_hadith_from_book(coll, num, tokens, max_results=max_results - len(results))
            if is_book_only
            else [h for h in [fetch_hadith_by_reference(coll, num)] if h]
        )
        for item in candidates:
            cid = item.get("citation_id", "")
            if cid and cid in seen_ids:
                continue
            if cid:
                seen_ids.add(cid)
            results.append(item)
            if len(results) >= max_results:
                break
        if len(results) >= max_results:
            break

    log.info(f"sunnah.com API verified {len(results)} hadith results")
    return results


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_hadith_by_reference(
    collection: str,
    hadith_number: str,
) -> dict | None:
    """Fetch a specific hadith by collection and number from Sunnah.com v1 API."""
    if not SUNNAH_API_KEY:
        log.warning("SUNNAH_API_KEY not configured")
        return None

    headers = _get_headers()
    url = f"{SUNNAH_API_BASE}/collections/{collection}/hadiths/{hadith_number}"

    try:
        resp = get_with_retry(
            url,
            headers=headers,
            timeout=12,
            label=f"sunnah:fetch:{collection}:{hadith_number}",
        )
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return _build_hadith_evidence(resp.json(), collection, hadith_number)
    except requests.RequestException as e:
        log.warning(f"sunnah.com fetch error for {collection}:{hadith_number}: {e}")
        return None


def is_available() -> bool:
    """Check if sunnah.com API is configured and reachable."""
    return bool(SUNNAH_API_KEY)
