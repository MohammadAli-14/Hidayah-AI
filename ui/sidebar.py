"""
Hidayah AI - Sidebar Component
Renders dual-theme SVG branding, direct Surah:Ayah navigation (Enter + button),
Juz (1-30) and Surah (1-114) selectors, and Smart Resume.
"""

import streamlit as st
from utils.config import JUZ_DATA, THEMES, get_logo_svg
from utils.quran_api import fetch_surah_list
from utils.sanitize import escape_html


def _parse_surah_ayah_jump(raw: str) -> tuple[int, int] | None:
    """Parse '2:255', '2 255', or '18' into (surah_num, ayah_num)."""
    cleaned = (raw or "").strip().replace("-", ":").replace(" ", ":")
    parts = [p for p in cleaned.split(":") if p]
    if not parts or not all(p.isdigit() for p in parts):
        return None
    surah_num = int(parts[0])
    ayah_num = int(parts[1]) if len(parts) > 1 else 1
    if not (1 <= surah_num <= 114) or ayah_num < 1:
        return None
    return surah_num, ayah_num


def _set_juz_state(juz_num: int):
    st.session_state.nav_scope = "juz"
    st.session_state._sync_browse_scope = "Juz (30)"
    st.session_state.current_juz = juz_num
    st.session_state.current_ayah_index = 0
    st.session_state.inspected_ayah_index = 0
    st.session_state.last_ayah = 0
    st.session_state.pending_jump_ayah = None
    st.session_state._loaded_scope = None
    st.session_state.ayahs = []
    st.session_state.is_playing = False


def _set_surah_state(surah_num: int, ayah_num: int = 1):
    st.session_state.nav_scope = "surah"
    st.session_state._sync_browse_scope = "Surah (114)"
    st.session_state.current_surah = surah_num
    st.session_state.current_ayah_index = 0
    st.session_state.inspected_ayah_index = 0
    st.session_state.last_ayah = 0
    st.session_state.pending_jump_ayah = ayah_num if ayah_num > 1 else None
    st.session_state._loaded_scope = None
    st.session_state.ayahs = []
    st.session_state.is_playing = False


def _activate_juz(juz_num: int):
    _set_juz_state(juz_num)
    st.rerun()


def _activate_surah(surah_num: int, ayah_num: int = 1):
    _set_surah_state(surah_num, ayah_num)
    st.rerun()


def _on_jump_enter():
    """Handle Enter key submission on Navigate to Surah : Ayah without st.form."""
    raw = st.session_state.get("jump_surah_ayah_input", "")
    if not raw or not raw.strip():
        st.session_state._jump_validation_error = ""
        return
    parsed = _parse_surah_ayah_jump(raw)
    if parsed:
        st.session_state._jump_validation_error = ""
        _set_surah_state(parsed[0], parsed[1])
    else:
        st.session_state._jump_validation_error = "Please enter a valid Surah (1–114) or Surah:Ayah (e.g. 2:255)."


def render_sidebar():
    """Render the left navigation sidebar."""
    theme_key = st.session_state.get("theme", "parchment")
    tokens = THEMES.get(theme_key, THEMES["parchment"])

    with st.sidebar:
        st.html(get_logo_svg(theme_key=theme_key, size=54, compact=False))

        st.html(
            f"""
            <div style="text-align:center; padding-bottom: 0.65rem; border-bottom: 1px solid {tokens['border_subtle']}; margin-bottom: 0.65rem;">
                <p style="color: {tokens['text_muted']}; font-size: 0.75rem; margin: 0;">Quranic Study &amp; Research Companion</p>
            </div>
            """
        )

        # ── Direct Surah:Ayah Navigation (Enter + Button, no st.form hint) ──
        jump_input = st.text_input(
            "Navigate to Surah : Ayah",
            placeholder="e.g. 2:255 or 18",
            key="jump_surah_ayah_input",
            on_change=_on_jump_enter,
        )
        if st.button("Open Verse", key="btn_open_verse", use_container_width=True):
            parsed = _parse_surah_ayah_jump(jump_input)
            if parsed:
                st.session_state._jump_validation_error = ""
                _activate_surah(parsed[0], parsed[1])
            else:
                st.session_state._jump_validation_error = "Please enter a valid Surah (1–114) or Surah:Ayah (e.g. 2:255)."

        if st.session_state.get("_jump_validation_error"):
            st.warning(st.session_state["_jump_validation_error"])

        # ── Smart Resume ──────────────────────────────────────────
        last = st.session_state.get("last_ayah", 0)
        if last > 0 and st.session_state.get("ayahs"):
            if st.button("▶ Smart Resume", key="smart_resume", use_container_width=True):
                st.session_state.current_ayah_index = last
                st.session_state.inspected_ayah_index = last
                st.session_state.is_playing = True
                st.rerun()

        st.markdown("---")

        # ── Browse Scope Switcher (Juz vs Surah) ──────────────────
        current_scope = st.session_state.get("nav_scope", "juz")
        pending_scope = st.session_state.pop("_sync_browse_scope", None)
        if pending_scope in {"Juz (30)", "Surah (114)"}:
            st.session_state["sidebar_browse_scope"] = pending_scope
        elif "sidebar_browse_scope" not in st.session_state:
            st.session_state["sidebar_browse_scope"] = "Juz (30)" if current_scope == "juz" else "Surah (114)"

        scope_choice = st.radio(
            "Browse Quran By",
            ["Juz (30)", "Surah (114)"],
            horizontal=True,
            key="sidebar_browse_scope",
        )

        if scope_choice == "Juz (30)":
            active_juz = st.session_state.get("current_juz", 1)
            for juz_num, juz_info in JUZ_DATA.items():
                is_active = current_scope == "juz" and juz_num == active_juz
                if is_active:
                    st.html(
                        f"""
                        <div style="
                            display: flex; align-items: center; justify-content: space-between;
                            padding: 0.6rem 0.7rem; border-radius: 8px; margin-bottom: 0.3rem;
                            background: {tokens['tier_quran_badge_bg']};
                            border: 1px solid {tokens['tier_quran_border']};
                            font-family: Inter, sans-serif;
                        ">
                            <div style="display:flex; align-items:center; gap:0.55rem; min-width:0;">
                                <span style="
                                    width: 1.65rem; height: 1.65rem; border-radius: 50%;
                                    background: {tokens['tier_quran_accent']}; color: {tokens['bg_app']};
                                    font-weight: 800; display: inline-flex; align-items: center;
                                    justify-content: center; font-size: 0.75rem; flex-shrink: 0;
                                ">{juz_num}</span>
                                <span style="color: {tokens['text_primary']}; font-size: 0.78rem; font-weight: 600;">
                                    {escape_html(juz_info['english'])}
                                </span>
                            </div>
                            <span lang="ar" dir="rtl" style="
                                font-family: 'Amiri', serif; color: {tokens['text_primary']};
                                font-size: 1.05rem; line-height: 1.4;
                            ">{escape_html(juz_info['arabic'])}</span>
                        </div>
                        """
                    )
                else:
                    label = f"{juz_num}. {juz_info['english']} | {juz_info['arabic']}"
                    if st.button(label, key=f"juz_btn_{juz_num}", use_container_width=True):
                        _activate_juz(juz_num)
        else:
            surahs = fetch_surah_list()
            active_surah = st.session_state.get("current_surah", 1)
            if surahs:
                filter_text = st.text_input(
                    "Filter Surah",
                    placeholder="Name or number (e.g. Kahf, 36)",
                    key="surah_filter_input",
                ).strip().lower()

                with st.container(height=420):
                    for s in surahs:
                        s_num = s.get("number", 0)
                        s_en = s.get("englishName", "")
                        s_tr = s.get("englishNameTranslation", "")
                        s_ar = s.get("name", "")
                        s_count = s.get("numberOfAyahs", 0)
                        if filter_text and (
                            filter_text not in str(s_num)
                            and filter_text not in s_en.lower()
                            and filter_text not in s_tr.lower()
                            and filter_text not in s_ar
                        ):
                            continue

                        is_active = current_scope == "surah" and s_num == active_surah
                        if is_active:
                            st.html(
                                f"""
                                <div style="
                                    display: flex; align-items: center; justify-content: space-between;
                                    padding: 0.55rem 0.7rem; border-radius: 8px; margin-bottom: 0.3rem;
                                    background: {tokens['tier_quran_badge_bg']};
                                    border: 1px solid {tokens['tier_quran_border']};
                                    font-family: Inter, sans-serif;
                                ">
                                    <div style="min-width:0;">
                                        <div style="color: {tokens['text_primary']}; font-size: 0.8rem; font-weight: 700;">
                                            {s_num}. {escape_html(s_en)}
                                        </div>
                                        <div style="color: {tokens['text_muted']}; font-size: 0.68rem;">
                                            {escape_html(s.get('revelationType', ''))} · {s_count} ayahs
                                        </div>
                                    </div>
                                    <span lang="ar" dir="rtl" style="
                                        font-family: 'Amiri', serif; color: {tokens['text_primary']};
                                        font-size: 1rem;
                                    ">{escape_html(s_ar)}</span>
                                </div>
                                """
                            )
                        else:
                            label = f"{s_num}. {s_en} ({s_count}) | {s_ar}"
                            if st.button(label, key=f"surah_btn_{s_num}", use_container_width=True):
                                _activate_surah(s_num, 1)
            else:
                st.caption("Surah directory unavailable offline. Use numeric selector:")
                picked = st.number_input("Surah (1-114)", min_value=1, max_value=114, value=active_surah)
                if st.button("Load Surah", key="fallback_load_surah", use_container_width=True):
                    _activate_surah(int(picked), 1)
