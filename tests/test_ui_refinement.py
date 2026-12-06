"""Verification tests for HidayahAI v1 UI, Religious Adab, and Codebase Review Fixes."""

import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from utils.config import THEMES, HADITH_TRUSTED_DOMAINS, COMMENTARY_TRUSTED_DOMAINS, get_logo_svg
from utils.evidence import (
    classify_hadith_grade,
    detect_fiqh_or_ruling_query,
    filter_and_partition_hadith,
    normalize_hadith,
)
from utils.quran_api import strip_leading_bismillah
from utils.qurancom_api import _strip_html
from rag.pdf_loader import chunk_text
from ui.audio_player import _build_playlist
from ui.sidebar import _parse_surah_ayah_jump
from ui.chat_panel import _parse_legacy_sources, _safe_markdown_url
from agents.scholar import _source_tier_for_citation


def test_themes_and_trusted_domains():
    required_keys = {
        "name",
        "color_scheme",
        "bg_app",
        "bg_elevated",
        "bg_mushaf",
        "text_primary",
        "text_muted",
        "border_ui",
        "tier_quran_accent",
        "tier_hadith_accent",
        "tier_tafsir_accent",
        "tier_ai_accent",
        "warn_accent",
    }
    for theme_name in ("midnight", "parchment"):
        assert required_keys.issubset(THEMES[theme_name].keys())
    assert THEMES["midnight"]["color_scheme"] == "dark"
    assert THEMES["parchment"]["color_scheme"] == "light"
    assert HADITH_TRUSTED_DOMAINS == ["sunnah.com"]
    assert "islamqa.info" in COMMENTARY_TRUSTED_DOMAINS


def test_dual_theme_svg_logo():
    import base64
    mid_full = get_logo_svg("midnight", compact=False)
    parch_compact = get_logo_svg("parchment", compact=True)
    assert "data:image/svg+xml;base64," in mid_full and "Hidayah" in mid_full and "هداية" in mid_full
    assert "data:image/svg+xml;base64," in parch_compact and "هداية" not in parch_compact
    b64_part = parch_compact.split("data:image/svg+xml;base64,", 1)[1].split('"', 1)[0]
    decoded = base64.b64decode(b64_part).decode("utf-8")
    assert "<svg" in decoded and THEMES["parchment"]["tier_quran_accent"] in decoded


def test_strip_leading_bismillah_and_html_spacing():
    alafasy_2_1 = "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ الٓمٓ"
    sukun_variant = "بِسۡمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ الٓمٓ"
    assert strip_leading_bismillah(alafasy_2_1, surah_number=2, ayah_number=1) == "الٓمٓ"
    assert strip_leading_bismillah(sukun_variant, surah_number=2, ayah_number=1) == "الٓمٓ"
    assert strip_leading_bismillah("بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ", 1, 1) == "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ"
    assert strip_leading_bismillah("بَرَاءَةٌ", 9, 1) == "بَرَاءَةٌ"
    assert strip_leading_bismillah("ذَٰلِكَ ٱلْكِتَٰبُ", 2, 2) == "ذَٰلِكَ ٱلْكِتَٰبُ"

    assert _strip_html("<p>First</p><p>Second<br/>Third</p>") == "First Second Third"


def test_hadith_grade_filtering_and_partitioning():
    sahih = normalize_hadith("Bukhari", "B1", "Sahih text", "https://sunnah.com/bukhari/1", metadata={"grade": "Sahih"})
    daif = normalize_hadith("Tirmidhi", "T1", "Weak text", "https://sunnah.com/tirmidhi/1", metadata={"grade": "Da'if"})
    mawdu = normalize_hadith("Unknown", "M1", "Fabricated text", "https://sunnah.com/x/1", metadata={"grade": "Mawdu (Fabricated)"})
    matruk = normalize_hadith("Unknown", "M2", "Rejected", "https://sunnah.com/x/2", metadata={"grade": "Matruk"})

    assert classify_hadith_grade("Sahih") == "sahih"
    assert classify_hadith_grade("Da'if") == "daif"
    assert classify_hadith_grade("Munkar") == "daif"
    assert classify_hadith_grade("Mawdu (Fabricated)") == "mawdu"
    assert classify_hadith_grade("Matruk") == "mawdu"

    primary, weak = filter_and_partition_hadith([sahih, daif, mawdu, matruk])
    assert len(primary) == 1 and primary[0]["reference"] == "B1"
    assert len(weak) == 1 and weak[0]["reference"] == "T1"


def test_fiqh_detection_and_url_safety():
    assert detect_fiqh_or_ruling_query("What is the Hanafi ruling on fasting while traveling?") is True
    assert detect_fiqh_or_ruling_query("Translate Surah Al-Fatiha ayah 1") is False
    assert _safe_markdown_url("javascript:alert(1)") == ""
    assert _safe_markdown_url("https://quran.com/2:255_(test)") == "https://quran.com/2:255_%28test%29"


def test_chunk_text_overlap_guard():
    chunks = chunk_text("one two three four five", chunk_size=3, overlap=5)
    assert len(chunks) >= 2


def test_surah_ayah_jump_parser():
    assert _parse_surah_ayah_jump("2:255") == (2, 255)
    assert _parse_surah_ayah_jump("18") == (18, 1)
    assert _parse_surah_ayah_jump("2 183") == (2, 183)
    assert _parse_surah_ayah_jump("0:1") is None
    assert _parse_surah_ayah_jump("115:1") is None
    assert _parse_surah_ayah_jump("abc") is None


def test_audio_playlist_track_kinds():
    sample_ayahs = [{
        "surah_name": "Al-Faatiha",
        "number_in_surah": 1,
        "audio_url": "https://cdn.example/ar.mp3",
        "audio_en": "https://cdn.example/en.mp3",
        "audio_ur": "https://cdn.example/ur.mp3",
    }]

    ar_only = _build_playlist(sample_ayahs, "Arabic (Mishary Rashid)")
    assert [t["kind"] for t in ar_only[0]["tracks"]] == ["tilawah"]

    ar_ur = _build_playlist(sample_ayahs, "Arabic + Urdu Translation")
    assert [t["kind"] for t in ar_ur[0]["tracks"]] == ["tilawah", "translation"]

    ur_only = _build_playlist(sample_ayahs, "Urdu Translation Only")
    assert [t["kind"] for t in ur_only[0]["tracks"]] == ["translation"]


def test_source_tiers_and_legacy_parser():
    assert _source_tier_for_citation("tafsir", "tafsir", "https://quran.com/2:255/tafsirs/169") == "primary_scripture_tafsir"
    assert _source_tier_for_citation("hadith", "hadith_collection", "https://sunnah.com/bukhari/1") == "hadith_corpus"
    assert _source_tier_for_citation("hadith", "scholarly_commentary", "https://islamqa.info/en/1") == "web_commentary"

    legacy = "Answer text\n\nSources:\n- type:tafsir | source:Ibn Kathir | ref:2:255 | canonical:verified | url:https://quran.com/2:255"
    body, srcs = _parse_legacy_sources(legacy)
    assert body == "Answer text"
    assert len(srcs) == 1 and srcs[0]["tier"] == "primary_scripture_tafsir"


def test_streamlit_app_smoke():
    from streamlit.testing.v1 import AppTest

    sample_ayahs = [
        {
            "number": 1,
            "number_in_surah": 1,
            "surah_number": 1,
            "surah_name": "Al-Faatiha",
            "surah_english_name": "The Opening",
            "surah_arabic_name": "سُورَةُ ٱلْفَاتِحَةِ",
            "revelation_type": "Meccan",
            "arabic": "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ",
            "script": "uthmani",
            "english": "In the name of God.",
            "urdu": "شروع اللہ کے نام سے",
            "audio_url": "https://cdn.example/1.mp3",
            "audio_en": "https://cdn.example/en1.mp3",
            "audio_ur": "https://cdn.example/ur1.mp3",
            "audio_secondary": [],
            "page": 1,
            "juz": 1,
            "has_sajda": False,
            "sajda_obligatory": False,
        }
    ]

    sample_surahs = [
        {"number": 1, "name": "سُورَةُ ٱلْفَاتِحَةِ", "englishName": "Al-Faatiha", "englishNameTranslation": "The Opening", "numberOfAyahs": 7, "revelationType": "Meccan"},
        {"number": 13, "name": "سُورَةُ الرَّعْدِ", "englishName": "Ar-Ra'd", "englishNameTranslation": "The Thunder", "numberOfAyahs": 43, "revelationType": "Medinan"},
    ]

    with (
        patch("utils.quran_api.fetch_juz_combined", return_value=sample_ayahs),
        patch("utils.quran_api.fetch_surah_combined", return_value=sample_ayahs),
        patch("utils.quran_api.fetch_surah_list", return_value=sample_surahs),
        patch("ui.sidebar.fetch_surah_list", return_value=sample_surahs),
        patch("utils.tafsir_api.fetch_multisource_tafseer_for_ayah", return_value=[]),
        patch("utils.hadith_api.fetch_related_hadith", return_value=[]),
        patch("utils.hadith_api.fetch_web_commentary", return_value=[]),
    ):
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20)
        at.run()
        assert not at.exception
        assert at.session_state["nav_scope"] == "juz"
        assert "surah_ayah" not in at.query_params

        # Switch sidebar browse scope to Surah (114), click Surah 13 in the full sidebar list
        at.radio(key="sidebar_browse_scope").set_value("Surah (114)").run()
        assert not at.exception
        at.button(key="surah_btn_13").click().run()
        assert not at.exception
        assert at.session_state["nav_scope"] == "surah"
        assert at.session_state["current_surah"] == 13

        # Switch theme to Parchment via segmented control
        at.segmented_control(key="top_theme_segmented").set_value("☀ Light").run()
        assert not at.exception
        assert at.session_state["theme"] == "parchment"

        # Open Scholar AI panel and verify clean rerun
        at.button(key="btn_toggle_scholar_header").click().run()
        assert not at.exception
        assert at.session_state["show_scholar_agent"] is True


def test_audio_advance_syncs_inspected_ayah_and_scroll_flag():
    import streamlit as st
    from ui.audio_player import render_audio_player

    sample_ayahs = [
        {
            "surah_number": 3,
            "surah_name": "Aal-i-Imraan",
            "number_in_surah": idx + 1,
            "audio": f"https://example.com/{idx + 1}.mp3",
            "arabic": "آية",
            "english": "Verse",
            "urdu": "آیت",
        }
        for idx in range(10)
    ]

    st.session_state.clear()
    st.session_state["current_ayah_index"] = 5
    st.session_state["inspected_ayah_index"] = 5
    st.session_state["is_playing"] = False

    with (
        patch("ui.audio_player.audio_player", return_value={"ayahIndex": 6, "isPlaying": False}),
        patch("ui.audio_player.st.rerun") as mock_rerun,
    ):
        render_audio_player(sample_ayahs, current_index=5)

    assert st.session_state["current_ayah_index"] == 6
    assert st.session_state["inspected_ayah_index"] == 6
    assert st.session_state["_scroll_to_ayah"] == 6
    mock_rerun.assert_called_once()


def test_fiqh_disclaimer_does_not_trigger_false_positive():
    assert (
        detect_fiqh_or_ruling_query(
            "What does 1:1 mean?",
            "In the name of Allah.\nPlease verify with qualified scholars for specific rulings.",
        )
        is False
    )


def test_router_deterministic_verse_lookup():
    from agents.router import classify_intent

    assert classify_intent("Explain Surah Al-Fatiha 1:1") == "VERSE_LOOKUP"


def test_sunnah_reference_endpoint_and_scholar_domain_filter():
    from unittest.mock import MagicMock
    from utils.sunnah_api import fetch_hadith_by_reference
    from utils.trust import SCHOLARLY_TRUSTED_DOMAINS
    from agents.scholar import get_scholar_response

    fetch_hadith_by_reference.clear()
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "bookNumber": "1",
        "hadithNumber": "1",
        "hadith": [{"lang": "en", "body": "Actions are judged by intentions."}],
        "grades": [],
    }

    with (
        patch("utils.sunnah_api.SUNNAH_API_KEY", "test-key"),
        patch("utils.sunnah_api.get_with_retry", return_value=mock_resp) as mock_get,
    ):
        item = fetch_hadith_by_reference("bukhari", "1")
        assert item is not None
        assert item["metadata"]["grade"] == "Sahih"
        assert "/collections/bukhari/hadiths/1" in mock_get.call_args.args[0]

    from utils.hadith_api import fetch_web_commentary
    from utils.config import COMMENTARY_TRUSTED_DOMAINS

    fetch_web_commentary.clear()
    with patch(
        "agents.web_search.search_web",
        return_value=[{"title": "IslamQA", "url": "https://islamqa.info/en/1", "content": "Commentary"}],
    ) as mock_comm_search:
        comm = fetch_web_commentary("In the name of God", "Al-Faatiha", 1)
        assert mock_comm_search.call_args.kwargs["include_domains"] == COMMENTARY_TRUSTED_DOMAINS
        assert len(comm) == 1

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = MagicMock(text="Scholarly summary.")
    with (
        patch("agents.scholar.get_gemini_client", return_value=mock_client),
        patch(
            "agents.scholar.search_web",
            return_value=[{"title": "IslamQA", "url": "https://islamqa.info/en/1", "content": "Fasting rule"}],
        ) as mock_search,
    ):
        res = get_scholar_response("fasting rules", "SCHOLARLY_RESEARCH")
        assert mock_search.call_args.kwargs["include_domains"] == SCHOLARLY_TRUSTED_DOMAINS
        assert len(res["sources"]) == 1
