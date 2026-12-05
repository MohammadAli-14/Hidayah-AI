"""
Hidayah AI - Quran Display Component
Renders the Mushaf-first trilingual display: Arabic (RTL, right pane in desktop),
English + Urdu Nastaliq translations (left pane), Surah/Bismillah banners,
Sajdah markers, pagination, and decoupled per-ayah context selection.
"""

import streamlit as st
from utils.config import THEMES
from utils.logger import get_logger
from utils.sanitize import escape_html
from ui.verse_context_panel import render_verse_context_panel

log = get_logger("quran_display")

AYAHS_PER_PAGE = 5

_BISMILLAH_UTHMANI = "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ"
_BISMILLAH_INDOPAK = "بِسۡمِ اللهِ الرَّحۡمٰنِ الرَّحِيۡمِ"


def _render_empty_state(tokens: dict):
    st.html(
        f"""
        <div style="
            display: flex; align-items: center; justify-content: center;
            min-height: 320px; color: {tokens['text_secondary']}; font-size: 1.05rem;
            font-family: Inter, sans-serif;
        ">
            <div style="text-align: center;">
                <p style="font-size: 2rem; margin-bottom: 0.5rem;">📖</p>
                <p>Select a Juz or Surah from the sidebar to begin reading</p>
            </div>
        </div>
        """
    )


def render_quran_view(ayahs: list[dict], current_index: int = 0):
    """Render the Mushaf-first Quran display with pagination and per-ayah context sync."""
    theme_key = st.session_state.get("theme", "parchment")
    tokens = THEMES.get(theme_key, THEMES["parchment"])

    if not ayahs:
        _render_empty_state(tokens)
        return

    total = len(ayahs)
    safe_index = min(max(current_index, 0), total - 1)
    page_size = 1 if st.session_state.get("focus_active_ayah", True) else AYAHS_PER_PAGE
    start = (safe_index // page_size) * page_size
    end = min(start + page_size, total)
    page_ayahs = ayahs[start:end]
    st.session_state.visible_ayah_window = page_ayahs

    # Keep inspected_ayah_index clamped within the visible page
    inspected_idx = st.session_state.get("inspected_ayah_index", safe_index)
    if not (start <= inspected_idx < end):
        inspected_idx = safe_index
        st.session_state.inspected_ayah_index = inspected_idx

    show_en = st.session_state.get("show_en", True)
    show_ur = st.session_state.get("show_ur", True)
    has_translations = show_en or show_ur
    arabic_script = st.session_state.get("arabic_script", "uthmani")
    arabic_font = "'Scheherazade New', 'Amiri', serif" if arabic_script == "indopak" else "'Amiri', serif"
    bismillah_text = _BISMILLAH_INDOPAK if arabic_script == "indopak" else _BISMILLAH_UTHMANI

    rows_html = ""
    prev_surah_num = ayahs[start - 1].get("surah_number") if start > 0 else None

    for i, ayah in enumerate(page_ayahs):
        actual_idx = start + i
        is_current = actual_idx == safe_index
        is_playing = st.session_state.get("is_playing", False) and is_current
        is_inspected = actual_idx == inspected_idx

        surah_num = ayah.get("surah_number", 0)
        ayah_num = ayah.get("number_in_surah", 0)
        surah_name = ayah.get("surah_name", "")
        surah_arabic = ayah.get("surah_arabic_name", "")
        rev_type = ayah.get("revelation_type", "")

        # Surah transition banner & Bismillah header
        if surah_num != prev_surah_num or ayah_num == 1:
            rev_pill = f" · {escape_html(rev_type)}" if rev_type else ""
            show_bismillah = ayah_num == 1 and surah_num not in (1, 9)
            bismillah_html = (
                f'<p lang="ar" dir="rtl" style="font-family:{arabic_font}; font-size:calc(1.65rem * var(--font-scale, 1)); '
                f'color:{tokens["text_primary"]}; margin:0.55rem 0 0 0; line-height:2.1;">{bismillah_text}</p>'
                if show_bismillah
                else ""
            )
            rows_html += f"""
            <div style="
                padding: 0.9rem 1.4rem;
                background: {tokens['bg_elevated']};
                border-bottom: 1px solid {tokens['tier_quran_border']};
                border-top: 1px solid {tokens['tier_quran_border']};
                text-align: center;
            ">
                <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:center; gap:0.65rem;">
                    <span style="font-size:0.76rem; font-weight:700; color:{tokens['tier_quran_accent']}; text-transform:uppercase; letter-spacing:0.08em;">
                        Surah {surah_num} · {escape_html(surah_name)}{rev_pill}
                    </span>
                    <span lang="ar" dir="rtl" style="font-family:{arabic_font}; font-size:1.15rem; color:{tokens['text_primary']};">
                        {escape_html(surah_arabic)}
                    </span>
                </div>
                {bismillah_html}
            </div>
            """
        prev_surah_num = surah_num

        arabic_text = escape_html(ayah.get("arabic", ""))
        english_text = escape_html(ayah.get("english", ""))
        urdu_text = escape_html(ayah.get("urdu", ""))

        status_badges = []
        if is_playing:
            status_badges.append(
                f'<span style="font-size:0.7rem;font-weight:700;color:{tokens["tier_quran_accent"]};'
                f'background:{tokens["tier_quran_badge_bg"]};border:1px solid {tokens["tier_quran_border"]};'
                f'padding:0.12rem 0.5rem;border-radius:999px;">▶ Playing</span>'
            )
        elif is_current:
            status_badges.append(
                f'<span style="font-size:0.7rem;font-weight:700;color:{tokens["tier_quran_accent"]};'
                f'background:{tokens["tier_quran_badge_bg"]};border:1px solid {tokens["tier_quran_border"]};'
                f'padding:0.12rem 0.5rem;border-radius:999px;">Active Ayah</span>'
            )
        if is_inspected:
            status_badges.append(
                f'<span style="font-size:0.7rem;font-weight:700;color:{tokens["tier_hadith_accent"]};'
                f'background:{tokens["tier_hadith_surface"]};border:1px solid {tokens["tier_hadith_border"]};'
                f'padding:0.12rem 0.5rem;border-radius:999px;">Inspecting Context</span>'
            )
        if ayah.get("has_sajda"):
            sajda_label = (
                "۩ Sajdah Tilawah (Obligatory: Hanafi | Sunnah: Majority)"
                if ayah.get("sajda_obligatory")
                else "۩ Sajdah Tilawah"
            )
            status_badges.append(
                f'<span style="font-size:0.7rem;font-weight:700;color:{tokens["warn_accent"]};'
                f'background:{tokens["warn_surface"]};border:1px solid {tokens["warn_accent"]};'
                f'padding:0.12rem 0.5rem;border-radius:999px;">{sajda_label}</span>'
            )

        active_outline = (
            f"border-inline-end: 4px solid {tokens['tier_quran_accent']};"
            if is_current
            else (f"border-inline-end: 4px solid {tokens['tier_hadith_accent']};" if is_inspected else "")
        )

        # Translation Pane (Left on desktop when enabled)
        translation_pane_html = ""
        if has_translations:
            en_block = (
                f"""
                <div style="margin-bottom: {'1.25rem' if show_ur else '0'};">
                    <span style="
                        color: {tokens['tier_tafsir_accent']}; font-size: 0.7rem; font-weight: 700;
                        text-transform: uppercase; letter-spacing: 0.12em;
                    ">English (Muhammad Asad)</span>
                    <p lang="en" style="
                        font-family: 'Playfair Display', Georgia, serif;
                        font-size: var(--scale-en, 1.05rem); line-height: 1.75;
                        color: {tokens['text_secondary']}; margin: 0.3rem 0 0 0;
                        max-width: 60ch; overflow-wrap: break-word;
                    ">{english_text}</p>
                </div>
                """
                if show_en
                else ""
            )
            ur_block = (
                f"""
                <div style="overflow: visible;">
                    <span style="
                        color: {tokens['tier_tafsir_accent']}; font-size: 0.7rem; font-weight: 700;
                        text-transform: uppercase; letter-spacing: 0.12em; display: block;
                    ">Urdu (Fateh Muhammad Jalandhry)</span>
                    <p lang="ur" dir="rtl" style="
                        font-family: 'Noto Nastaliq Urdu', 'Amiri', serif;
                        font-size: var(--scale-ur, 1.12rem); line-height: 2.6;
                        color: {tokens['text_primary']}; text-align: start;
                        margin: 0.35rem 0 0 0; padding-block: 0.2rem; overflow: visible;
                    ">{urdu_text}</p>
                </div>
                """
                if show_ur
                else ""
            )
            translation_pane_html = f"""
            <div class="translation-pane" style="
                padding: 1.5rem 1.75rem;
                display: flex; flex-direction: column; justify-content: center;
                background: {tokens['bg_card_alt']};
                border-inline-end: 1px solid {tokens['border_subtle']};
                overflow: visible;
            ">
                {en_block}
                {ur_block}
            </div>
            """

        arabic_pane_html = f"""
        <div class="arabic-pane" style="
            padding: 1.6rem 1.75rem;
            display: flex; flex-direction: column; justify-content: center;
            background: {tokens['tier_quran_surface']};
            overflow: visible;
            {active_outline}
        ">
            <p lang="ar" dir="rtl" style="
                font-family: {arabic_font};
                font-size: var(--scale-ar, 1.9rem); line-height: 2.25;
                color: {tokens['text_primary']};
                text-align: start;
                margin: 0; overflow: visible;
            ">{arabic_text}</p>
            <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:0.5rem; margin-top:1rem;">
                <span style="
                    display:inline-flex; align-items:center; justify-content:center;
                    padding: 0.18rem 0.65rem;
                    border: 1px solid {tokens['tier_quran_border']}; color: {tokens['tier_quran_accent']};
                    font-size: 0.75rem; font-weight: 700;
                    border-radius: 999px;
                    background: {tokens['tier_quran_badge_bg']};
                ">{escape_html(surah_name)} {surah_num}:{ayah_num}</span>
                <div style="display:flex; flex-wrap:wrap; gap:0.4rem;">
                    {''.join(status_badges)}
                </div>
            </div>
        </div>
        """

        grid_cols = "1fr 1fr" if has_translations else "1fr"
        rows_html += f"""
        <div id="ayah-card-{actual_idx}" data-ayah-idx="{actual_idx}" class="verse-row" style="
            display: grid;
            grid-template-columns: {grid_cols};
            border-bottom: 1px solid {tokens['border_subtle']};
            overflow: visible;
        ">
            {translation_pane_html}
            {arabic_pane_html}
        </div>
        """

    st.html(
        f"""
        <style>
            .st-key-sticky_audio_bar {{
                position: sticky;
                top: 0;
                z-index: 40;
                background: {tokens['bg_app']};
                padding-top: 0.2rem;
                padding-bottom: 0.2rem;
            }}
            .verse-row {{
                scroll-margin-top: 165px;
            }}
            @media (max-width: 768px) {{
                .verse-row {{
                    grid-template-columns: 1fr !important;
                }}
                .arabic-pane {{
                    order: -1;
                    border-bottom: 1px solid {tokens['border_subtle']} !important;
                }}
                .translation-pane {{
                    border-inline-end: none !important;
                }}
            }}
        </style>
        <div class="mushaf-card" style="
            border-radius: 12px;
            background: {tokens['bg_mushaf']};
            border: 1px solid {tokens['tier_quran_border']};
            overflow: visible;
            font-family: Inter, sans-serif;
            margin-top: 0.5rem;
        ">
            {rows_html}
        </div>
        """
    )

    if st.session_state.get("_scroll_to_ayah") == safe_index:
        st.session_state._scroll_to_ayah = None
        if page_size > 1:
            st.html(
                f"""
                <script>
                    (function() {{
                        var attempts = 0;
                        function tryScroll() {{
                            var target = document.getElementById("ayah-card-{safe_index}") || document.querySelector('[data-ayah-idx="{safe_index}"]');
                            if (target) {{
                                target.scrollIntoView({{ behavior: "smooth", block: "start" }});
                                return;
                            }}
                            if (attempts++ < 15) {{
                                window.requestAnimationFrame(tryScroll);
                            }}
                        }}
                        window.requestAnimationFrame(tryScroll);
                    }})();
                </script>
                """,
                unsafe_allow_javascript=True,
            )

    # ── Pagination Controls ───────────────────────────────────
    st.markdown("<div style='height: 0.65rem;'></div>", unsafe_allow_html=True)
    col_prev, col_info, col_next = st.columns([1, 2, 1], vertical_alignment="center")

    with col_prev:
        if start > 0:
            if st.button("◀ Previous", key="prev_page", use_container_width=True):
                new_idx = max(0, start - page_size)
                st.session_state.current_ayah_index = new_idx
                st.session_state.inspected_ayah_index = new_idx
                st.session_state.last_ayah = new_idx
                st.rerun()

    with col_info:
        if page_size == 1:
            info_text = f"Ayah {safe_index + 1} of {total}"
        else:
            page_num = (start // page_size) + 1
            total_pages = (total + page_size - 1) // page_size
            info_text = f"Page {page_num} of {total_pages} · Ayahs {start+1}-{end} of {total}"
        st.html(
            f'<p style="text-align:center; color:{tokens["text_muted"]}; font-size:0.82rem; margin:0.35rem 0;">'
            f'{info_text}</p>'
        )

    with col_next:
        if end < total:
            if st.button("Next ▶", key="next_page", use_container_width=True):
                st.session_state.current_ayah_index = end
                st.session_state.inspected_ayah_index = end
                st.session_state.last_ayah = end
                st.rerun()

    # ── Per-Ayah Context Selector (Multi-Ayah Page Mode) ──────
    if len(page_ayahs) > 1:
        st.html(
            f'<p style="color:{tokens["text_muted"]}; font-size:0.74rem; font-weight:700; '
            f'text-transform:uppercase; letter-spacing:0.08em; margin:0.6rem 0 0.35rem 0;">'
            f'Inspect Tafseer &amp; Hadith For Verse:</p>'
        )
        selector_cols = st.columns(len(page_ayahs))
        for i, ayah in enumerate(page_ayahs):
            actual_idx = start + i
            s_num = ayah.get("surah_number", 0)
            a_num = ayah.get("number_in_surah", 0)
            is_sel = actual_idx == inspected_idx
            btn_label = f"● {s_num}:{a_num}" if is_sel else f"{s_num}:{a_num}"
            with selector_cols[i]:
                if st.button(btn_label, key=f"inspect_ayah_{actual_idx}", use_container_width=True):
                    st.session_state.inspected_ayah_index = actual_idx
                    st.rerun()

    # ── Tafseer + Hadith + Web Commentary Panel ───────────────
    try:
        render_verse_context_panel(ayahs[inspected_idx])
    except Exception as exc:
        log.warning(f"Verse context rendering failed: {exc}")
        st.caption("⚠️ Verse context temporarily unavailable. Please try another ayah.")
