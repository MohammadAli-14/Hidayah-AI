"""
Hidayah AI — Hadith & Commentary Retrieval Adapter
Primary Hadith: sunnah.com API (verified hadith with grades) or sunnah.com web fallback.
Separate Commentary: Tavily web search restricted to scholarly commentary domains.
"""

import streamlit as st
from utils.config import (
    HADITH_TRUSTED_DOMAINS,
    COMMENTARY_TRUSTED_DOMAINS,
    HADITH_MAX_RESULTS,
    HADITH_PROVIDER_PRIMARY,
)
from utils.evidence import classify_hadith_grade, normalize_hadith
from utils.trust import classify_source_authority, trusted_host
from utils.logger import get_logger

log = get_logger("hadith_api")


def _fetch_from_sunnah_api(
    ayah_text_english: str,
    surah_name: str,
    ayah_number: int,
    max_results: int,
) -> list[dict]:
    """Fetch hadith from sunnah.com API using keyword matching."""
    try:
        from utils.sunnah_api import search_hadith_by_keyword, is_available

        if not is_available():
            log.warning("sunnah.com API not configured, skipping")
            return []

        keyword_parts = []
        if surah_name:
            keyword_parts.append(surah_name)
        if ayah_text_english:
            keyword_parts.append(ayah_text_english[:120])

        keyword = " ".join(keyword_parts).strip() or f"Quran {surah_name} verse {ayah_number}"
        results = search_hadith_by_keyword(keyword=keyword, max_results=max_results)
        log.info(f"sunnah.com returned {len(results)} results for {surah_name}:{ayah_number}")
        return results

    except Exception as e:
        log.error(f"sunnah.com adapter error: {e}")
        return []


def _fetch_tavily_domain_results(
    ayah_text_english: str,
    surah_name: str,
    ayah_number: int,
    allowed_domains: list[str],
    query_suffix: str,
    max_results: int,
) -> list[dict]:
    """Run a domain-restricted Tavily search and normalize results."""
    try:
        from agents.web_search import search_web
    except ImportError:
        log.error("web_search module not available")
        return []

    query = f"{surah_name} {ayah_number} {query_suffix}"
    if ayah_text_english:
        query = f"{query} {ayah_text_english[:140]}"

    domain_filter = " OR ".join(f"site:{d}" for d in allowed_domains)
    results = search_web(f"{query} {domain_filter}", max_results=max_results)
    normalized = []

    for item in results:
        url = item.get("url", "")
        if not url or not url.startswith("http"):
            continue

        trusted = trusted_host(url, allowed_domains)
        if not trusted:
            continue

        title = item.get("title", "")
        content = item.get("content", "")
        source_name, authority, canonical_status = classify_source_authority(url)

        if trusted == "sunnah.com":
            source_name = "Sunnah.com (Web)"
            source_type = "hadith_collection"
            authority = "Hadith Reference (Web-sourced)"
        else:
            source_type = "scholarly_commentary"
            authority = "Scholarly Commentary"

        normalized.append(
            normalize_hadith(
                source_name=source_name,
                title=title or f"Related Reference — {surah_name} {ayah_number}",
                excerpt=content,
                url=url,
                language="en",
                citation_id=f"ref:{source_name.lower().replace(' ', '_')}:{url}",
                canonical_url=url,
                link_type="search_fallback",
                canonical_status=canonical_status,
                authority=authority,
                metadata={
                    "surah_name": surah_name,
                    "ayah_number": ayah_number,
                    "trusted_domain": trusted,
                    "source_type": source_type,
                    "provider": "tavily_web",
                },
            )
        )

    return normalized[:max_results]


@st.cache_data(ttl=900, show_spinner=False)
def fetch_related_hadith(
    ayah_text_english: str,
    surah_name: str,
    ayah_number: int,
    max_results: int = HADITH_MAX_RESULTS,
) -> list[dict]:
    """Fetch primary Hadith references only (sunnah.com API or sunnah.com web).

    Mawdu (fabricated) narrations are filtered out. Commentary sites are excluded.
    """
    results = []

    if HADITH_PROVIDER_PRIMARY == "sunnah_api":
        results = _fetch_from_sunnah_api(
            ayah_text_english=ayah_text_english,
            surah_name=surah_name,
            ayah_number=ayah_number,
            max_results=max_results,
        )

    if not results:
        log.info("Sunnah API returned 0 results; trying sunnah.com web lookup")
        results = _fetch_tavily_domain_results(
            ayah_text_english=ayah_text_english,
            surah_name=surah_name,
            ayah_number=ayah_number,
            allowed_domains=HADITH_TRUSTED_DOMAINS,
            query_suffix="hadith",
            max_results=max_results,
        )

    filtered = [
        item for item in results
        if classify_hadith_grade(item.get("metadata", {}).get("grade", "")) != "mawdu"
    ]
    return filtered[:max_results]


@st.cache_data(ttl=900, show_spinner=False)
def fetch_web_commentary(
    ayah_text_english: str,
    surah_name: str,
    ayah_number: int,
    max_results: int = 3,
) -> list[dict]:
    """Fetch contemporary scholarly commentary strictly separated from Hadith."""
    return _fetch_tavily_domain_results(
        ayah_text_english=ayah_text_english,
        surah_name=surah_name,
        ayah_number=ayah_number,
        allowed_domains=COMMENTARY_TRUSTED_DOMAINS,
        query_suffix="tafsir explanation commentary",
        max_results=max_results,
    )
