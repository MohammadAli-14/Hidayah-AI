"""
Hidayah AI — Quran Data Integration (AlQuran.cloud + Quran.com v4)
Fetches Juz or Surah data concurrently without caching transient failures.
"""

from concurrent.futures import ThreadPoolExecutor
import re
import unicodedata
import requests
import streamlit as st
from utils.config import (
    QURAN_API_BASE,
    ARABIC_EDITION,
    ENGLISH_EDITION,
    URDU_EDITION,
    ENGLISH_AUDIO_EDITION,
    URDU_AUDIO_EDITION,
)
from utils.logger import get_logger
from utils.qurancom_api import fetch_qurancom_script_map
from utils.retry import get_with_retry

log = get_logger("quran_api")

_ARABIC_DIACRITICS_RE = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
_BISMILLAH_PLAIN = "بسم الله الرحمن الرحيم"


def _strip_diacritics(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text)
    stripped = _ARABIC_DIACRITICS_RE.sub("", normalized)
    return stripped.replace("ٱ", "ا").replace("ـ", "")


def strip_leading_bismillah(text: str, surah_number: int, ayah_number: int) -> str:
    """Strip AlQuran.cloud's prepended Bismillah on Ayah 1 for Surahs 2-114 (except 9)."""
    if not text or surah_number in (1, 9) or ayah_number != 1:
        return text
    words = text.split()
    if len(words) > 4 and _strip_diacritics(" ".join(words[:4])) == _BISMILLAH_PLAIN:
        remainder = " ".join(words[4:]).strip()
        return remainder or text
    return text


@st.cache_data(ttl=86400, show_spinner=False)
def _fetch_surah_list_cached() -> list[dict]:
    url = f"{QURAN_API_BASE}/surah"
    response = get_with_retry(url, timeout=15, label="quran:surah_list")
    response.raise_for_status()
    payload = response.json()
    if payload.get("code") == 200 and payload.get("data"):
        return payload["data"]
    raise ValueError("Invalid surah directory response")


def fetch_surah_list() -> list[dict]:
    """Fetch metadata for all 114 Surahs without caching transient errors."""
    try:
        return _fetch_surah_list_cached()
    except (requests.RequestException, ValueError) as e:
        log.warning(f"Failed to fetch surah list: {e}")
        return []


@st.cache_data(ttl=3600, show_spinner=False)
def _fetch_scope_edition_cached(scope: str, number: int, edition: str) -> dict:
    endpoint = "surah" if scope == "surah" else "juz"
    url = f"{QURAN_API_BASE}/{endpoint}/{number}/{edition}"
    response = get_with_retry(url, timeout=15, label=f"quran:{endpoint}:{number}:{edition}")
    response.raise_for_status()
    data = response.json()
    if data.get("code") == 200 and data.get("data"):
        return data["data"]
    raise ValueError(f"Empty {endpoint} {number} ({edition}) response")


def _fetch_scope_edition(scope: str, number: int, edition: str) -> dict | None:
    """Fetch a Juz or Surah edition without caching transient failures."""
    try:
        return _fetch_scope_edition_cached(scope, number, edition)
    except (requests.RequestException, ValueError) as e:
        log.warning(f"Failed to fetch {scope} {number} ({edition}): {e}")
        return None


def _fetch_juz_edition(juz_number: int, edition: str) -> dict | None:
    return _fetch_scope_edition("juz", juz_number, edition)


def fetch_juz_arabic(juz_number: int) -> dict | None:
    return _fetch_scope_edition("juz", juz_number, ARABIC_EDITION)


def fetch_juz_english(juz_number: int) -> dict | None:
    return _fetch_scope_edition("juz", juz_number, ENGLISH_EDITION)


def fetch_juz_urdu(juz_number: int) -> dict | None:
    return _fetch_scope_edition("juz", juz_number, URDU_EDITION)


def fetch_juz_english_audio(juz_number: int) -> dict | None:
    return _fetch_scope_edition("juz", juz_number, ENGLISH_AUDIO_EDITION)


def fetch_juz_urdu_audio(juz_number: int) -> dict | None:
    return _fetch_scope_edition("juz", juz_number, URDU_AUDIO_EDITION)


def _merge_combined(scope: str, number: int, script: str = "uthmani") -> list[dict]:
    """Fetch and merge Arabic (Uthmani/Indo-Pak), English, Urdu, audio, and Sajdah concurrently."""
    with ThreadPoolExecutor(max_workers=6) as pool:
        f_ar = pool.submit(_fetch_scope_edition, scope, number, ARABIC_EDITION)
        f_en = pool.submit(_fetch_scope_edition, scope, number, ENGLISH_EDITION)
        f_ur = pool.submit(_fetch_scope_edition, scope, number, URDU_EDITION)
        f_en_aud = pool.submit(_fetch_scope_edition, scope, number, ENGLISH_AUDIO_EDITION)
        f_ur_aud = pool.submit(_fetch_scope_edition, scope, number, URDU_AUDIO_EDITION)
        f_script = pool.submit(fetch_qurancom_script_map, scope, number, script)

        arabic_data = f_ar.result()
        if not arabic_data:
            return []
        english_data = f_en.result()
        urdu_data = f_ur.result()
        english_audio_data = f_en_aud.result()
        urdu_audio_data = f_ur_aud.result()
        script_map = f_script.result()

    arabic_ayahs = arabic_data.get("ayahs", [])
    english_ayahs = english_data.get("ayahs", []) if english_data else []
    urdu_ayahs = urdu_data.get("ayahs", []) if urdu_data else []
    english_audio_ayahs = english_audio_data.get("ayahs", []) if english_audio_data else []
    urdu_audio_ayahs = urdu_audio_data.get("ayahs", []) if urdu_audio_data else []

    english_map = {a["number"]: a.get("text", "") for a in english_ayahs}
    urdu_map = {a["number"]: a.get("text", "") for a in urdu_ayahs}
    english_audio_map = {a["number"]: a.get("audio", "") for a in english_audio_ayahs}
    urdu_audio_map = {a["number"]: a.get("audio", "") for a in urdu_audio_ayahs}

    top_surah = arabic_data if scope == "surah" else {}

    combined = []
    for ayah in arabic_ayahs:
        num = ayah["number"]
        surah = ayah.get("surah") or top_surah
        surah_num = surah.get("number", number if scope == "surah" else 0)
        ayah_num = ayah.get("numberInSurah", 0)
        verse_key = f"{surah_num}:{ayah_num}"

        fallback_arabic = strip_leading_bismillah(ayah.get("text", ""), surah_num, ayah_num)
        arabic_text = script_map.get(verse_key) or fallback_arabic
        sajda_raw = ayah.get("sajda", False)

        combined.append({
            "number": num,
            "number_in_surah": ayah_num,
            "surah_number": surah_num,
            "surah_name": surah.get("englishName", ""),
            "surah_english_name": surah.get("englishNameTranslation", ""),
            "surah_arabic_name": surah.get("name", ""),
            "revelation_type": surah.get("revelationType", ""),
            "arabic": arabic_text,
            "script": script if verse_key in script_map else "uthmani",
            "english": english_map.get(num, ""),
            "urdu": urdu_map.get(num, ""),
            "audio_url": ayah.get("audio", ""),
            "audio_en": english_audio_map.get(num, ""),
            "audio_ur": urdu_audio_map.get(num, ""),
            "audio_secondary": ayah.get("audioSecondary", []),
            "page": ayah.get("page", 0),
            "juz": ayah.get("juz", number if scope == "juz" else 0),
            "has_sajda": bool(sajda_raw),
            "sajda_obligatory": bool(isinstance(sajda_raw, dict) and sajda_raw.get("obligatory")),
        })

    return combined


def fetch_juz_combined(juz_number: int, script: str = "uthmani") -> list[dict]:
    """Fetch and merge Arabic, English, and Urdu data for a Juz."""
    return _merge_combined("juz", juz_number, script=script)


def fetch_surah_combined(surah_number: int, script: str = "uthmani") -> list[dict]:
    """Fetch and merge Arabic, English, and Urdu data for a Surah."""
    return _merge_combined("surah", surah_number, script=script)


def get_surah_info_for_juz(ayahs: list[dict]) -> list[dict]:
    """Extract unique surah info from a list of ayahs."""
    seen = set()
    surahs = []
    for ayah in ayahs:
        snum = ayah["surah_number"]
        if snum not in seen:
            seen.add(snum)
            surahs.append({
                "number": snum,
                "name": ayah["surah_name"],
                "english_name": ayah["surah_english_name"],
                "arabic_name": ayah.get("surah_arabic_name", ""),
            })
    return surahs
