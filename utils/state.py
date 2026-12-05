"""
Hidayah AI - Session State Management
Initializes and manages all Streamlit session state variables.
"""

import streamlit as st
from utils.config import AUDIO_MODES, ARABIC_SCRIPTS, THEMES


def _parse_positive_int(raw: str | None, minimum: int, maximum: int, default: int) -> int:
    if raw and raw.isdigit():
        val = int(raw)
        if minimum <= val <= maximum:
            return val
    return default


def init_session_state():
    """Initialize all session state defaults. Reads from URL parameters if available."""
    qp = st.query_params
    q_scope = qp.get("scope")
    q_juz = qp.get("juz")
    q_surah = qp.get("surah")
    q_ayah = qp.get("ayah")
    q_surah_ayah = qp.get("surah_ayah")
    q_mode = qp.get("mode")
    q_theme = qp.get("theme")
    q_script = qp.get("script")

    initial_scope = q_scope if q_scope in {"juz", "surah"} else "juz"
    initial_juz = _parse_positive_int(q_juz, 1, 30, 1)
    initial_surah = _parse_positive_int(q_surah, 1, 114, 1)
    initial_ayah = int(q_ayah) if q_ayah and q_ayah.isdigit() else 0

    pending_jump_ayah = None
    if q_scope != "juz" and q_surah_ayah and ":" in q_surah_ayah:
        s_part, a_part = q_surah_ayah.split(":", 1)
        if s_part.isdigit() and a_part.isdigit():
            s_num = int(s_part)
            a_num = int(a_part)
            if 1 <= s_num <= 114 and a_num >= 1:
                initial_scope = "surah"
                initial_surah = s_num
                pending_jump_ayah = a_num

    initial_mode = q_mode if q_mode in AUDIO_MODES else AUDIO_MODES[0]
    initial_theme = q_theme if q_theme in THEMES else "parchment"
    initial_script = q_script if q_script in ARABIC_SCRIPTS else "uthmani"

    defaults = {
        # Navigation
        "nav_scope": initial_scope,
        "current_juz": initial_juz,
        "current_surah": initial_surah,
        "current_ayah_index": initial_ayah,
        "inspected_ayah_index": initial_ayah,
        "last_ayah": initial_ayah,
        "pending_jump_ayah": pending_jump_ayah,
        "_loaded_scope": None,
        "_loaded_juz": None,
        "_loaded_surah": None,
        "_loaded_script": None,

        # Quran data cache
        "ayahs": [],

        # Reading & Theme preferences
        "theme": initial_theme,
        "arabic_script": initial_script,
        "show_en": True,
        "show_ur": True,
        "font_scale": 1.0,
        "khatam_mode": False,
        "focus_active_ayah": True,

        # Audio
        "audio_mode": initial_mode,
        "is_playing": False,

        # Chat
        "chat_history": [],
        "chat_input": "",

        # RAG
        "faiss_index": None,
        "pdf_chunks": [],
        "pdf_embeddings": None,
        "uploaded_pdf_name": None,

        # UI
        "show_settings": False,
        "show_scholar_agent": False,
        "context_open": True,
        "context_tab": "Tafseer",
        "selected_tafseer_source": None,
        "tafsir_language": "en",
        "visible_ayah_window": [],
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value
