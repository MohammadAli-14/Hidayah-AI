"""
Hidayah AI - Main Application Entry Point
Quranic Study & Research Companion

Assembles theme tokens, navigation, Quran display, accessible audio player,
verse context (Tafsir/Hadith/Commentary), and Scholar AI panel.
Run with: streamlit run app.py
"""

import streamlit as st
from utils.config import JUZ_DATA, THEMES, get_logo_favicon_data_uri

st.set_page_config(
    page_title="Hidayah AI | Quranic Study & Research Companion",
    page_icon=get_logo_favicon_data_uri("parchment"),
    layout="wide",
    initial_sidebar_state="expanded",
)

from utils.state import init_session_state
from utils.quran_api import fetch_juz_combined, fetch_surah_combined
from ui.sidebar import render_sidebar
from ui.header import render_header
from ui.quran_display import render_quran_view
from ui.audio_player import render_audio_player
from ui.chat_panel import render_chat_panel


# ── Initialize Session State ─────────────────────────────────
init_session_state()

active_theme_key = st.session_state.get("theme", "parchment")
tokens = THEMES.get(active_theme_key, THEMES["parchment"])
font_scale = float(st.session_state.get("font_scale", 1.0))

# ── Inject Google Fonts (Uthmani, Indo-Pak, Nastaliq Urdu, UI) ─
st.markdown(
    """
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Amiri:ital,wght@0,400;0,700;1,400&family=Inter:wght@400;500;600;700&family=Noto+Nastaliq+Urdu:wght@400;600;700&family=Playfair+Display:wght@600;700&family=Scheherazade+New:wght@400;700&display=swap" rel="stylesheet">
    """,
    unsafe_allow_html=True,
)

# ── Explicit Theme Tokens & Portal Parity CSS ────────────────
st.markdown(
    f"""
    <style>
        :root {{
            color-scheme: {tokens['color_scheme']};
            --bg-app: {tokens['bg_app']};
            --bg-elevated: {tokens['bg_elevated']};
            --bg-mushaf: {tokens['bg_mushaf']};
            --bg-card-alt: {tokens['bg_card_alt']};
            --bg-sidebar: {tokens['bg_sidebar']};
            --bg-input: {tokens['bg_input']};
            --text-primary: {tokens['text_primary']};
            --text-secondary: {tokens['text_secondary']};
            --text-muted: {tokens['text_muted']};
            --border-ui: {tokens['border_ui']};
            --border-subtle: {tokens['border_subtle']};
            --tier-quran-accent: {tokens['tier_quran_accent']};
            --tier-quran-surface: {tokens['tier_quran_surface']};
            --tier-quran-border: {tokens['tier_quran_border']};
            --tier-quran-badge-bg: {tokens['tier_quran_badge_bg']};
            --tier-hadith-accent: {tokens['tier_hadith_accent']};
            --tier-hadith-surface: {tokens['tier_hadith_surface']};
            --tier-hadith-border: {tokens['tier_hadith_border']};
            --tier-tafsir-accent: {tokens['tier_tafsir_accent']};
            --tier-tafsir-surface: {tokens['tier_tafsir_surface']};
            --tier-tafsir-border: {tokens['tier_tafsir_border']};
            --tier-ai-accent: {tokens['tier_ai_accent']};
            --tier-ai-surface: {tokens['tier_ai_surface']};
            --tier-ai-border: {tokens['tier_ai_border']};
            --tier-ai-user-bg: {tokens['tier_ai_user_bg']};
            --warn-accent: {tokens['warn_accent']};
            --warn-surface: {tokens['warn_surface']};
            --danger-accent: {tokens['danger_accent']};
            --font-scale: {font_scale};
            --scale-ar: calc(1.9rem * var(--font-scale));
            --scale-ur: calc(1.12rem * var(--font-scale));
            --scale-en: calc(1.05rem * var(--font-scale));
        }}

        [data-testid="stAppViewContainer"],
        .stApp {{
            background: var(--bg-app) !important;
            color: var(--text-primary) !important;
            font-family: 'Inter', sans-serif !important;
        }}

        [data-testid="stHeader"] {{
            background: transparent !important;
        }}

        #MainMenu,
        footer,
        .stDeployButton,
        [data-testid="stAppDeployButton"],
        [data-testid="stToolbarActions"],
        [data-testid="stDecoration"] {{
            display: none !important;
        }}

        .block-container {{
            padding-top: 1rem !important;
            padding-bottom: 2rem !important;
            max-width: 96rem !important;
        }}

        /* ── Sidebar & Native Portals Theme Parity ────────── */
        [data-testid="stSidebar"] {{
            background: var(--bg-sidebar) !important;
            border-right: 1px solid var(--border-ui) !important;
            color: var(--text-primary) !important;
        }}

        [data-testid="stAppViewContainer"] label,
        [data-testid="stSidebar"] label,
        [data-testid="stAppViewContainer"] .stMarkdown :is(p, h1, h2, h3, h4, h5, h6, li, span, strong, em, blockquote, td, th),
        [data-testid="stSidebar"] .stMarkdown :is(p, h1, h2, h3, h4, h5, h6, li, span, strong, em),
        [data-testid="stCaptionContainer"],
        [data-testid="stCaptionContainer"] * {{
            color: var(--text-primary) !important;
        }}
        [data-testid="stCaptionContainer"] {{
            opacity: 0.85 !important;
        }}

        /* Popovers, BaseWeb Menus & Select Dropdown Portals */
        [data-testid="stPopoverBody"],
        [data-testid="stPopoverBody"] > div,
        [data-baseweb="popover"] > div,
        [data-baseweb="menu"],
        [data-baseweb="menu"] ul,
        [role="listbox"] {{
            background-color: var(--bg-elevated) !important;
            background: var(--bg-elevated) !important;
            color: var(--text-primary) !important;
            border-color: var(--border-ui) !important;
        }}
        [data-testid="stPopoverBody"] :is(p, span, label, div),
        [data-testid="stRadio"] :is(p, span, label, div),
        [role="radiogroup"] :is(p, span, label, div),
        [role="radio"] :is(p, span, label, div),
        [data-baseweb="radio"] :is(p, span, label, div),
        [data-testid="stCheckbox"] :is(p, span, label, div),
        [data-testid="stWidgetLabel"] :is(p, span, label),
        [role="listbox"] li,
        [role="option"],
        [role="option"] * {{
            color: var(--text-primary) !important;
        }}
        [role="option"]:hover,
        [role="option"][aria-selected="true"] {{
            background-color: var(--bg-card-alt) !important;
            background: var(--bg-card-alt) !important;
        }}

        /* Selectbox control (covers Streamlit 1.62 React-Aria & BaseWeb) */
        [data-testid="stSelectbox"] [role="combobox"],
        [data-testid="stSelectbox"] [data-baseweb="select"] > div,
        [data-testid="stSelectbox"] [data-baseweb="select"] > div > div,
        [data-testid="stSelectbox"] [data-baseweb="select"] > div > div:last-child,
        [data-testid="stSelectbox"] [data-baseweb="select"] span,
        [data-testid="stSelectbox"] button,
        [data-testid="stSelectbox"] input {{
            background-color: var(--bg-input) !important;
            background: var(--bg-input) !important;
            color: var(--text-primary) !important;
            border-color: var(--border-ui) !important;
        }}
        [data-testid="stSelectbox"] svg {{
            color: var(--text-primary) !important;
            fill: var(--text-primary) !important;
        }}

        /* Inputs, Chat Input & Placeholders */
        [data-baseweb="base-input"],
        [data-testid="stTextInput"] input,
        [data-testid="stNumberInput"] input,
        [data-testid="stChatInput"] > div,
        [data-testid="stChatInput"] textarea {{
            background-color: var(--bg-input) !important;
            background: var(--bg-input) !important;
            color: var(--text-primary) !important;
            border-color: var(--border-ui) !important;
        }}
        [data-testid="stTextInput"] input::placeholder,
        [data-testid="stNumberInput"] input::placeholder,
        [data-testid="stChatInput"] textarea::placeholder {{
            color: var(--text-muted) !important;
            opacity: 1 !important;
        }}
        [data-testid="stChatInputSubmitButton"] {{
            color: var(--tier-ai-accent) !important;
        }}

        /* Expanders, Alerts & File Uploader */
        [data-testid="stExpander"] {{
            background-color: var(--bg-elevated) !important;
            border: 1px solid var(--border-ui) !important;
            border-radius: 8px !important;
        }}
        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary *,
        [data-testid="stAlert"] * {{
            color: var(--text-primary) !important;
        }}
        [data-testid="stFileUploaderDropzone"] {{
            background-color: var(--bg-input) !important;
            border: 1px dashed var(--border-ui) !important;
            color: var(--text-primary) !important;
        }}
        [data-testid="stFileUploaderDropzone"] * {{
            color: var(--text-primary) !important;
        }}

        /* ── Buttons & Popover Triggers ───────────────────── */
        .stButton > button,
        [data-testid="stBaseButton-secondary"],
        [data-testid="stBaseButton-primary"],
        [data-testid="stPopover"] > div > button {{
            background-color: var(--bg-elevated) !important;
            background: var(--bg-elevated) !important;
            border: 1px solid var(--border-ui) !important;
            color: var(--text-primary) !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            padding: 0.45rem 0.8rem !important;
            min-height: 2.35rem !important;
            height: auto !important;
            transition: border-color 0.2s ease, background-color 0.2s ease !important;
        }}
        .stButton > button:hover,
        .stButton > button:focus-visible,
        [data-testid="stBaseButton-secondary"]:hover,
        [data-testid="stPopover"] > div > button:hover {{
            border-color: var(--tier-quran-accent) !important;
            background-color: var(--bg-card-alt) !important;
            background: var(--bg-card-alt) !important;
            color: var(--text-primary) !important;
        }}

        /* ── Tabs & Segmented Controls ────────────────────── */
        [data-testid="stTabs"] [role="tab"] {{
            color: var(--text-muted) !important;
            font-weight: 600 !important;
        }}
        [data-testid="stTabs"] [role="tab"][aria-selected="true"] {{
            color: var(--text-primary) !important;
            border-bottom: 3px solid var(--tier-quran-accent) !important;
        }}
        [data-testid="stAppViewContainer"] [data-testid="stButtonGroup"],
        [data-testid="stAppViewContainer"] [data-testid="stSegmentedControl"] > div {{
            background-color: var(--bg-elevated) !important;
            border: 1px solid var(--border-ui) !important;
            border-radius: 8px !important;
            flex-wrap: nowrap !important;
        }}
        [data-testid="stAppViewContainer"] [data-testid="stButtonGroup"] button,
        [data-testid="stAppViewContainer"] button[data-variant="segmented_control"],
        [data-testid="stAppViewContainer"] [data-testid="stBaseButton-segmented_control"],
        [data-testid="stAppViewContainer"] [data-testid="stSegmentedControl"] button {{
            color: var(--text-primary) !important;
            background-color: var(--bg-elevated) !important;
            background: var(--bg-elevated) !important;
            white-space: nowrap !important;
        }}
        [data-testid="stAppViewContainer"] [data-testid="stButtonGroup"] button *,
        [data-testid="stAppViewContainer"] [data-testid="stSegmentedControl"] button * {{
            color: inherit !important;
        }}
        [data-testid="stAppViewContainer"] [data-testid="stButtonGroup"] button[aria-checked="true"],
        [data-testid="stAppViewContainer"] [data-testid="stButtonGroup"] button[aria-pressed="true"],
        [data-testid="stAppViewContainer"] [data-testid="stBaseButton-segmented_controlActive"],
        [data-testid="stAppViewContainer"] [data-testid="stSegmentedControl"] button[aria-checked="true"] {{
            background-color: var(--tier-quran-badge-bg) !important;
            background: var(--tier-quran-badge-bg) !important;
            color: var(--tier-quran-accent) !important;
            border: 1px solid var(--tier-quran-border) !important;
            font-weight: 700 !important;
        }}
        [data-testid="stCheckbox"] label {{
            white-space: nowrap !important;
        }}

        /* ── Responsive Column Stacking (Mobile <= 768px) ─── */
        @media (max-width: 768px) {{
            [data-testid="stHorizontalBlock"] {{
                flex-direction: column !important;
                gap: 0.75rem !important;
            }}
            [data-testid="stColumn"] {{
                width: 100% !important;
            }}
        }}

        /* ── Forced Colors Mode Fallback ──────────────────── */
        @media (forced-colors: active) {{
            .mushaf-card, .tier-card, .stButton > button {{
                border: 1px solid CanvasText !important;
                box-shadow: none !important;
            }}
        }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Sidebar ───────────────────────────────────────────────────
render_sidebar()


# ── Fetch Quran Data (Juz or Surah + Selected Script) ─────────
nav_scope = st.session_state.get("nav_scope", "juz")
current_juz = st.session_state.get("current_juz", 1)
current_surah = st.session_state.get("current_surah", 1)
arabic_script = st.session_state.get("arabic_script", "uthmani")

needs_reload = (
    not st.session_state.ayahs
    or st.session_state.get("_loaded_scope") != nav_scope
    or st.session_state.get("_loaded_script") != arabic_script
    or (nav_scope == "juz" and st.session_state.get("_loaded_juz") != current_juz)
    or (nav_scope == "surah" and st.session_state.get("_loaded_surah") != current_surah)
)

if needs_reload:
    if nav_scope == "surah":
        with st.spinner(f"Loading Surah {current_surah}..."):
            ayahs = fetch_surah_combined(current_surah, script=arabic_script)
            st.session_state.ayahs = ayahs
            st.session_state._loaded_scope = "surah"
            st.session_state._loaded_surah = current_surah
            st.session_state._loaded_script = arabic_script
    else:
        with st.spinner(f"Loading Juz {current_juz} · {JUZ_DATA.get(current_juz, {}).get('name', '')}..."):
            ayahs = fetch_juz_combined(current_juz, script=arabic_script)
            st.session_state.ayahs = ayahs
            st.session_state._loaded_scope = "juz"
            st.session_state._loaded_juz = current_juz
            st.session_state._loaded_script = arabic_script

ayahs = st.session_state.ayahs

# Resolve pending surah:ayah jump into the loaded list
pending_ayah = st.session_state.get("pending_jump_ayah")
if pending_ayah and ayahs:
    matched_idx = next(
        (idx for idx, item in enumerate(ayahs) if item.get("number_in_surah") == pending_ayah),
        None,
    )
    if matched_idx is None:
        max_ayah = ayahs[-1].get("number_in_surah", len(ayahs))
        st.warning(f"Surah {current_surah} has {max_ayah} verses; showing Ayah 1.")
        matched_idx = 0
    st.session_state.current_ayah_index = matched_idx
    st.session_state.inspected_ayah_index = matched_idx
    st.session_state.last_ayah = matched_idx
    st.session_state.pending_jump_ayah = None

current_ayah_index = st.session_state.get("current_ayah_index", 0)


# ── Main Layout: Mushaf View + Optional Scholar AI Panel ──────
show_chat = st.session_state.get("show_scholar_agent", False)

if show_chat:
    col_main, col_chat = st.columns([3, 2])
else:
    col_main = st.container()
    col_chat = None

with col_main:
    render_header(ayahs, current_ayah_index)
    with st.container(key="sticky_audio_bar"):
        render_audio_player(ayahs, current_ayah_index)
    render_quran_view(ayahs, current_ayah_index)

if col_chat is not None:
    with col_chat:
        render_chat_panel(ayahs)


# ── Sync URL Parameters ───────────────────────────────────────
st.query_params["scope"] = nav_scope
if nav_scope == "surah":
    st.query_params["surah"] = str(current_surah)
    st.query_params.pop("juz", None)
    if ayahs:
        active_item = ayahs[min(st.session_state.get("current_ayah_index", 0), len(ayahs) - 1)]
        st.query_params["surah_ayah"] = f"{active_item.get('surah_number', current_surah)}:{active_item.get('number_in_surah', 1)}"
else:
    st.query_params["juz"] = str(current_juz)
    st.query_params.pop("surah", None)
    st.query_params.pop("surah_ayah", None)
st.query_params["ayah"] = str(st.session_state.get("current_ayah_index", 0))
st.query_params["mode"] = st.session_state.get("audio_mode", "Arabic (Mishary Rashid)")
st.query_params["theme"] = active_theme_key
st.query_params["script"] = arabic_script


# ── Global Footer ─────────────────────────────────────────────
st.html(
    f"""
    <div style="text-align:center; padding:1rem 0 0.5rem 0; border-top:1px solid {tokens['border_subtle']}; margin-top:2rem;">
        <p style="font-size:0.75rem; color:{tokens['text_muted']}; font-family:Inter,sans-serif; margin:0;">
            Hidayah AI provides research assistance only. For fiqh rulings and religious guidance, consult qualified scholars.
            Primary Tafsir and Hadith sources are displayed separately from AI summaries.
        </p>
    </div>
    """
)
