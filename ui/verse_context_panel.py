"""
Hidayah AI - Verse Context Panel
Renders active-tab-only Tafseer, Authenticated Related Hadith (Mawdu filtered, Da'if collapsed),
and separated Web Commentary for the inspected ayah.
"""

from urllib.parse import urlparse
import streamlit as st
from utils.config import (
    TAFSEER_LANGUAGE_LABELS,
    TAFSEER_SOURCE_TARGET_COUNT,
    SHOW_TECHNICAL_SOURCE_DETAILS,
    THEMES,
)
from utils.tafsir_api import fetch_multisource_tafseer_for_ayah
from utils.hadith_api import fetch_related_hadith, fetch_web_commentary
from utils.sunnah_api import is_available as is_sunnah_api_available
from utils.sanitize import escape_html
from utils.evidence import (
    classify_hadith_grade,
    filter_and_partition_hadith,
    format_confidence,
)


def _safe_markdown_url(url: str) -> str:
    if not url:
        return ""
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    return url.strip().replace("(", "%28").replace(")", "%29").replace(" ", "%20")


def _looks_like_raw_api_link(url: str) -> bool:
    if not url:
        return False
    lowered = url.lower()
    return (
        lowered.endswith(".json")
        or "api." in lowered
        or "/v1/" in lowered
        or "/api/" in lowered
    )


def _grade_badge_parts(grade: str, tokens: dict) -> tuple[str, str, str]:
    """Return (icon, label, color) so grading never relies on color alone."""
    bucket = classify_hadith_grade(grade)
    if bucket == "sahih":
        return "✅", f"Sahih ({grade})", tokens["tier_hadith_accent"]
    if bucket == "hasan":
        return "ℹ️", f"Hasan ({grade})", tokens["tier_ai_accent"]
    if bucket == "daif":
        return "⚠️", f"Da'if · Weak ({grade})", tokens["warn_accent"]
    return "📜", grade or "Needs Verification", tokens["text_muted"]


def _render_hadith_card(item: dict, tokens: dict):
    source_type = item.get("metadata", {}).get("source_type", "hadith_collection") or "hadith_collection"
    hadith_grade = item.get("metadata", {}).get("grade", "")
    confidence = format_confidence(
        item.get("canonical_status", "unverified"),
        source_type,
        False,
        hadith_grade=hadith_grade,
    )
    icon, grade_text, grade_color = _grade_badge_parts(hadith_grade, tokens)
    badge_html = (
        f'<span style="font-size:0.72rem; color:{grade_color}; border:1px solid {grade_color}; '
        f'padding:0.12rem 0.45rem; border-radius:999px; font-weight:700; margin-inline-start:0.5rem;">'
        f'{icon} {escape_html(grade_text)}</span>'
    )

    st.html(
        f"""
        <div class="tier-card" style="
            border:1px solid {tokens['tier_hadith_border']};
            background: {tokens['tier_hadith_surface']};
            border-radius: 8px;
            padding: 0.85rem 1rem;
            margin-bottom: 0.45rem;
            font-family: Inter, sans-serif;
        ">
            <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:0.4rem;">
                <span style="font-size:0.75rem; color:{tokens['tier_hadith_accent']}; text-transform:uppercase; letter-spacing:0.06em; font-weight:700;">
                    📜 {escape_html(item['source_name'])}
                </span>
                {badge_html}
            </div>
            <p style="margin:0.5rem 0 0 0; color:{tokens['text_primary']}; line-height:1.65; font-size:0.9rem;">
                {escape_html(item['excerpt'])}
            </p>
        </div>
        """
    )
    st.caption(
        f"Source: {item['source_name']} • Ref {item['reference']} • "
        f"Confidence: {confidence}"
    )
    safe_url = _safe_markdown_url(item.get("url", ""))
    if safe_url:
        st.markdown(f"[Open Hadith reference]({safe_url})")


def render_verse_context_panel(current_ayah: dict):
    """Render contextual Tafseer, Authenticated Hadith, or Web Commentary lazily for active tab only."""
    if not current_ayah:
        return

    tokens = THEMES.get(st.session_state.get("theme", "parchment"), THEMES["parchment"])
    surah_name = current_ayah.get("surah_name", "")
    surah_number = current_ayah.get("surah_number", 0)
    ayah_number = current_ayah.get("number_in_surah", 0)
    ayah_english = current_ayah.get("english", "")

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

    st.html(
        f"""
        <div class="tier-card" style="
            border: 1px solid {tokens['border_ui']};
            border-radius: 8px;
            background: {tokens['bg_elevated']};
            padding: 0.65rem 0.9rem;
            font-family: Inter, sans-serif;
            margin-bottom: 0.45rem;
        ">
            <p style="margin:0; color:{tokens['text_muted']}; font-size:0.7rem; text-transform:uppercase; letter-spacing:0.08em; font-weight:700;">
                Verse Context (Tafsir &amp; Corpus)
            </p>
            <p style="margin:0.2rem 0 0 0; color:{tokens['text_primary']}; font-size:0.9rem; font-weight:600;">
                {escape_html(surah_name)} ({surah_number}:{ayah_number})
            </p>
        </div>
        """
    )

    tab_options = ["Tafseer", "Related Hadith", "Web Commentary"]
    if st.session_state.get("context_tab") not in tab_options:
        st.session_state.context_tab = "Tafseer"

    active_tab = st.radio(
        "Context Section",
        tab_options,
        horizontal=True,
        key="context_tab",
        label_visibility="collapsed",
    )

    if active_tab == "Tafseer":
        selected_language = st.selectbox(
            "Tafseer Language",
            list(TAFSEER_LANGUAGE_LABELS.keys()),
            index=list(TAFSEER_LANGUAGE_LABELS.keys()).index(st.session_state.get("tafsir_language", "en"))
            if st.session_state.get("tafsir_language", "en") in TAFSEER_LANGUAGE_LABELS
            else 0,
            key=f"tafsir_language_{surah_number}_{ayah_number}",
            format_func=lambda key: TAFSEER_LANGUAGE_LABELS.get(key, key.upper()),
        )
        st.session_state.tafsir_language = selected_language

        tafsir_sources = fetch_multisource_tafseer_for_ayah(
            surah_number=surah_number,
            ayah_number=ayah_number,
            language=selected_language,
            max_sources=TAFSEER_SOURCE_TARGET_COUNT,
        )

        if tafsir_sources:
            st.info("Classical Tafsir reflects scholarly exegesis; consult qualified scholars for personal rulings.")
            for tafsir in tafsir_sources:
                meta = tafsir.get("metadata", {})
                source_type = meta.get("source_type", "tafsir") or "tafsir"
                used_fallback = bool(meta.get("fallback_language_used"))
                authority = tafsir.get("authority", "Classical Tafseer")
                confidence = format_confidence(
                    tafsir.get("canonical_status", "unverified"),
                    source_type,
                    used_fallback,
                )
                provider = meta.get("provider", "")
                if provider == "quran.com":
                    badge_label = f"✓ {authority} ({provider})"
                    badge_color = tokens["tier_hadith_accent"]
                elif source_type == "translation" or used_fallback:
                    badge_label = f"ℹ️ {authority}"
                    badge_color = tokens["warn_accent"]
                else:
                    badge_label = f"📖 {authority}"
                    badge_color = tokens["text_muted"]

                verified_badge = f'<span style="font-size:0.7rem; color:{badge_color}; font-weight:700;">{escape_html(badge_label)}</span>'
                lang_code = tafsir.get("language", selected_language)
                text_dir = "rtl" if lang_code in {"ar", "ur"} else "ltr"
                text_font = (
                    "'Noto Nastaliq Urdu', 'Amiri', serif"
                    if lang_code == "ur"
                    else ("'Amiri', serif" if lang_code == "ar" else "Inter, sans-serif")
                )
                line_h = "2.5" if lang_code == "ur" else ("2.1" if lang_code == "ar" else "1.75")

                st.html(
                    f"""
                    <div class="tier-card" style="
                        border:1px solid {tokens['tier_tafsir_border']};
                        background: {tokens['tier_tafsir_surface']};
                        border-radius: 8px;
                        padding: 0.85rem 1rem;
                        margin-top: 0.4rem;
                        overflow: visible;
                    ">
                        <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:0.4rem;">
                            <span style="font-size:0.75rem; color:{tokens['tier_tafsir_accent']}; text-transform:uppercase; letter-spacing:0.06em; font-weight:700;">
                                {escape_html(tafsir['source_name'])}
                            </span>
                            {verified_badge}
                        </div>
                        <p lang="{escape_html(lang_code)}" dir="{text_dir}" style="
                            margin:0.5rem 0 0 0; color:{tokens['text_primary']};
                            line-height:{line_h}; font-size:0.95rem; font-family:{text_font};
                            text-align:start; overflow:visible;
                        ">{escape_html(tafsir['excerpt'])}</p>
                    </div>
                    """
                )
                st.caption(
                    f"Source: {tafsir['source_name']} • Ref {tafsir['reference']} • "
                    f"Type: {authority} • Lang {lang_code.upper()} • Confidence: {confidence}"
                )
                human_url = _safe_markdown_url(meta.get("canonical_url_human", ""))
                api_url = _safe_markdown_url(meta.get("api_url") or tafsir.get("canonical_url") or "")

                if human_url and not _looks_like_raw_api_link(human_url):
                    st.markdown(f"[Open Source Page]({human_url})")
                elif api_url:
                    st.markdown(f"[Open Source Record]({api_url})")

                if api_url and SHOW_TECHNICAL_SOURCE_DETAILS:
                    with st.expander("Source details"):
                        st.markdown(f"[View API response (JSON)]({api_url})")
        else:
            st.info("No explanatory Tafseer sources are available right now for this language.")

    elif active_tab == "Related Hadith":
        hadith_items = fetch_related_hadith(
            ayah_text_english=ayah_english,
            surah_name=surah_name,
            ayah_number=ayah_number,
        )
        primary_hadiths, weak_hadiths = filter_and_partition_hadith(hadith_items)

        if primary_hadiths or weak_hadiths:
            st.info("Primary Hadith corpus results (fabricated narrations filtered). Always verify grading and context with scholars.")
            for item in primary_hadiths:
                _render_hadith_card(item, tokens)

            if weak_hadiths:
                with st.expander(f"⚠️ Weak Narrations (Da'if: {len(weak_hadiths)}) · Not for establishing rulings", expanded=False):
                    st.warning("The following narration(s) are graded Da'if (weak). Do not rely on weak narrations to establish legal rulings or creed.")
                    for item in weak_hadiths:
                        _render_hadith_card(item, tokens)
        else:
            if not is_sunnah_api_available():
                st.info(
                    "Primary Hadith corpus lookup requires `SUNNAH_API_KEY` (or a matching `sunnah.com` record). "
                    "Switch to **Web Commentary** above for domain-filtered scholarly articles."
                )
            else:
                st.info("No matching primary Hadith references found for this verse. Switch to **Web Commentary** for broader scholarly discussions.")

    elif active_tab == "Web Commentary":
        commentary_items = fetch_web_commentary(
            ayah_text_english=ayah_english,
            surah_name=surah_name,
            ayah_number=ayah_number,
        )
        if commentary_items:
            st.warning(
                "Contemporary Web Commentary is distinct from primary Quran and Hadith corpora. "
                "Scholars hold valid differences (ikhtilaf); verify specific rulings with a qualified scholar."
            )
            for item in commentary_items:
                st.html(
                    f"""
                    <div class="tier-card" style="
                        border:1px solid {tokens['tier_tafsir_border']};
                        background:{tokens['tier_tafsir_surface']};
                        border-radius:8px;
                        padding:0.8rem 0.95rem;
                        margin-bottom:0.45rem;
                        font-family:Inter, sans-serif;
                    ">
                        <p style="margin:0; font-size:0.74rem; color:{tokens['tier_tafsir_accent']}; font-weight:700; text-transform:uppercase;">
                            🌐 {escape_html(item['source_name'])} · Scholarly Commentary
                        </p>
                        <p style="margin:0.4rem 0 0 0; color:{tokens['text_primary']}; line-height:1.6; font-size:0.88rem;">
                            {escape_html(item['excerpt'])}
                        </p>
                    </div>
                    """
                )
                safe_url = _safe_markdown_url(item.get("url", ""))
                if safe_url:
                    st.markdown(f"[Open Commentary Source]({safe_url})")
        else:
            st.info("No web commentary retrieved right now (check `TAVILY_API_KEY` if web research is disabled).")
