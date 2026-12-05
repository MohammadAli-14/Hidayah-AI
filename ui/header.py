"""
Hidayah AI - Header & Reading Controls Component
Renders the slim inline header (Surah/Juz + opt-in Khatam badge + Scholar AI toggle),
frequent inline reading toggles (Theme, Script, EN/UR, Audio Mode), and a popover for secondary preferences.
"""

import streamlit as st
from utils.config import ARABIC_SCRIPTS, AUDIO_MODES, FONT_SCALE_OPTIONS, THEMES
from utils.sanitize import escape_html


def render_header(ayahs: list[dict], current_index: int = 0):
    """Render the inline top header bar and reading controls without fixed z-index hacks."""
    theme_key = st.session_state.get("theme", "parchment")
    tokens = THEMES.get(theme_key, THEMES["parchment"])
    nav_scope = st.session_state.get("nav_scope", "juz")
    current_juz = st.session_state.get("current_juz", 1)
    khatam_mode = st.session_state.get("khatam_mode", False)

    if ayahs:
        safe_idx = min(current_index, len(ayahs) - 1)
        current_ayah = ayahs[safe_idx]
        surah_name = current_ayah.get("surah_name", "")
        surah_num = current_ayah.get("surah_number", 0)
        surah_arabic = current_ayah.get("surah_arabic_name", "")
        rev_type = current_ayah.get("revelation_type", "")

        focus_active = st.session_state.get("focus_active_ayah", True)
        if focus_active:
            verse_range = f"Ayah {current_ayah.get('number_in_surah', 0)}"
        else:
            page_start = (safe_idx // 5) * 5
            page_end = min(page_start + 4, len(ayahs) - 1)
            start_verse = ayahs[page_start].get("number_in_surah", 0)
            end_verse = ayahs[page_end].get("number_in_surah", 0)
            verse_range = f"Ayah {start_verse}-{end_verse}" if start_verse != end_verse else f"Ayah {start_verse}"
    else:
        surah_name = "Select a Juz or Surah"
        surah_num = 0
        surah_arabic = ""
        rev_type = ""
        verse_range = ""

    if nav_scope == "juz":
        scope_badge = (
            f"Khatam Day {current_juz} / 30"
            if khatam_mode and 1 <= current_juz <= 30
            else f"Juz {current_juz}"
        )
    else:
        rev_suffix = f" · {rev_type}" if rev_type else ""
        scope_badge = f"Surah {surah_num}{rev_suffix}" if surah_num else "Surah"

    # ── Row 1: Inline Header + Scholar Toggle ─────────────────────
    is_open = st.session_state.get("show_scholar_agent", False)
    col_title, col_scholar = st.columns(
        [0.72, 0.28] if is_open else [0.76, 0.24],
        vertical_alignment="center",
    )

    with col_title:
        st.html(
            f"""
            <div style="
                display: flex; flex-wrap: wrap; align-items: center; gap: 0.75rem;
                padding: 0.55rem 0.9rem;
                background: {tokens['bg_elevated']};
                border: 1px solid {tokens['border_ui']};
                border-radius: 10px;
                font-family: Inter, sans-serif;
            ">
                <span style="
                    font-size: 0.75rem; font-weight: 700; color: {tokens['tier_quran_accent']};
                    background: {tokens['tier_quran_badge_bg']};
                    border: 1px solid {tokens['tier_quran_border']};
                    padding: 0.18rem 0.55rem; border-radius: 999px;
                    letter-spacing: 0.04em; text-transform: uppercase;
                ">{escape_html(scope_badge)}</span>
                <span style="font-size: 1.05rem; color: {tokens['text_primary']}; font-family: 'Playfair Display', serif; font-weight: 600;">
                    {escape_html(surah_name)}
                </span>
                <span style="color: {tokens['text_muted']}; font-size: 0.85rem;">
                    {escape_html(verse_range)}
                </span>
                <span lang="ar" dir="rtl" style="font-family: 'Amiri', serif; font-size: 1.05rem; color: {tokens['text_secondary']}; margin-inline-start: auto;">
                    {escape_html(surah_arabic)}
                </span>
            </div>
            """
        )

    with col_scholar:
        btn_label = "✕ Scholar" if is_open else "Open Scholar AI"
        if st.button(btn_label, key="btn_toggle_scholar_header", use_container_width=True):
            st.session_state.show_scholar_agent = not is_open
            st.rerun()

    # ── Row 2: Inline Reading Controls + Secondary Popover ────────
    row2_weights = (
        [1.6, 1.25, 0.65, 0.65, 1.35, 1.15]
        if is_open
        else [1.7, 1.3, 0.7, 0.7, 1.4, 1.05]
    )
    c_theme, c_script, c_en, c_ur, c_audio, c_prefs = st.columns(
        row2_weights,
        vertical_alignment="center",
    )

    with c_theme:
        theme_options = ["🌙 Dark", "☀ Light"]
        current_label = theme_options[0] if theme_key == "midnight" else theme_options[1]
        chosen_theme_label = st.segmented_control(
            "Background Theme",
            theme_options,
            default=current_label,
            key="top_theme_segmented",
            label_visibility="collapsed",
        )
        if chosen_theme_label:
            next_theme = "midnight" if "Dark" in chosen_theme_label else "parchment"
            if next_theme != theme_key:
                st.session_state.theme = next_theme
                st.rerun()

    with c_script:
        script_key = st.session_state.get("arabic_script", "uthmani")
        next_script = "indopak" if script_key == "uthmani" else "uthmani"
        script_btn = f"Script: {ARABIC_SCRIPTS.get(script_key, 'Uthmani')}"
        if st.button(script_btn, key="btn_toggle_script", use_container_width=True, help="Switch between Uthmani and Indo-Pak Quranic script"):
            st.session_state.arabic_script = next_script
            st.session_state._loaded_script = None
            st.rerun()

    with c_en:
        show_en = st.toggle("EN", value=st.session_state.get("show_en", True), key="toggle_show_en")
        if show_en != st.session_state.get("show_en", True):
            st.session_state.show_en = show_en
            st.rerun()

    with c_ur:
        show_ur = st.toggle("UR", value=st.session_state.get("show_ur", True), key="toggle_show_ur")
        if show_ur != st.session_state.get("show_ur", True):
            st.session_state.show_ur = show_ur
            st.rerun()

    with c_audio:
        current_mode = st.session_state.get("audio_mode", AUDIO_MODES[0])
        mode_idx = AUDIO_MODES.index(current_mode) if current_mode in AUDIO_MODES else 0
        selected_mode = st.selectbox(
            "Audio Language",
            AUDIO_MODES,
            index=mode_idx,
            key="audio_mode_top_select",
            label_visibility="collapsed",
        )
        if selected_mode != current_mode:
            st.session_state.audio_mode = selected_mode
            st.rerun()

    with c_prefs:
        with st.popover("Display", use_container_width=True):
            scale_labels = list(FONT_SCALE_OPTIONS.keys())
            current_scale = st.session_state.get("font_scale", 1.0)
            current_scale_label = min(
                scale_labels,
                key=lambda k: abs(FONT_SCALE_OPTIONS[k] - current_scale),
            )
            chosen_scale_label = st.radio(
                "Reading Text Size",
                scale_labels,
                index=scale_labels.index(current_scale_label),
                key="popover_font_scale",
            )
            new_scale = FONT_SCALE_OPTIONS[chosen_scale_label]
            if new_scale != current_scale:
                st.session_state.font_scale = new_scale
                st.rerun()

            khatam = st.toggle(
                "30-Day Khatam Tracker",
                value=st.session_state.get("khatam_mode", False),
                key="popover_khatam_mode",
                help="Labels Juz 1-30 as Khatam Day 1-30 in the header.",
            )
            if khatam != st.session_state.get("khatam_mode", False):
                st.session_state.khatam_mode = khatam
                st.rerun()

            focus_active = st.toggle(
                "Focus Active Ayah (1-Verse View)",
                value=st.session_state.get("focus_active_ayah", True),
                key="popover_focus_active_ayah",
                help="Show only the currently recited ayah directly below the audio player, or switch off for 5-ayah pages.",
            )
            if focus_active != st.session_state.get("focus_active_ayah", True):
                st.session_state.focus_active_ayah = focus_active
                st.rerun()
