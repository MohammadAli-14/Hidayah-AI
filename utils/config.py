"""
Hidayah AI - Configuration & Constants
Loads environment variables, defines model names, color palette, and Juz metadata.
"""

import os
import base64
from pathlib import Path
from dotenv import load_dotenv
from google import genai

# ── Load Environment ──────────────────────────────────────────────
load_dotenv()

def get_secret(key: str, default: str = "") -> str:
    """Resolve secret from environment or Streamlit secrets."""
    # 1. Try OS Environment (Local .env)
    val = os.getenv(key)
    if val:
        return val
    
    # 2. Try Streamlit Secrets (Production)
    try:
        import streamlit as st
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
        
    return default

GEMINI_API_KEY = get_secret("GEMINI_API_KEY")
TAVILY_API_KEY = get_secret("TAVILY_API_KEY")

# Configure Gemini client globally
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# ── Model Tier Strategy ───────────────────────────────────────────
MODEL_ROUTER = "gemini-2.5-flash"            # Intent classification (fastest)
MODEL_SCHOLAR = "gemini-2.5-flash"           # Scholarly chat & RAG answers (generous free tier)
MODEL_EMBEDDING = "gemini-embedding-001"     # Vector embeddings for FAISS RAG

# ── Design Tokens & Dual-Theme System ────────────────────────────
MIDNIGHT_BLUE = "#1a2a40"
BG_DARK = "#0F172A"
GOLD = "#D4AF37"
EMERALD_DEEP = "#064E3B"
EMERALD_LIGHT = "#10B981"
BG_LIGHT = "#F8FAFC"

ARABIC_SCRIPTS = {
    "uthmani": "Uthmani",
    "indopak": "Indo-Pak",
}

FONT_SCALE_OPTIONS = {
    "Compact": 0.9,
    "Standard": 1.0,
    "Large": 1.15,
    "Extra Large": 1.3,
}

THEMES = {
    "midnight": {
        "name": "Midnight",
        "color_scheme": "dark",
        "bg_app": "#0B1320",
        "bg_elevated": "#132033",
        "bg_mushaf": "#101B2D",
        "bg_card_alt": "#17263C",
        "bg_sidebar": "#0A111D",
        "bg_input": "#0F1A2B",
        "text_primary": "#F1F5F9",
        "text_secondary": "#CBD5E1",
        "text_muted": "#94A3B8",
        "border_ui": "rgba(148, 163, 184, 0.42)",
        "border_subtle": "rgba(148, 163, 184, 0.24)",
        "tier_quran_accent": "#E2B94B",
        "tier_quran_surface": "#111E33",
        "tier_quran_border": "rgba(226, 185, 75, 0.55)",
        "tier_quran_badge_bg": "rgba(226, 185, 75, 0.14)",
        "tier_hadith_accent": "#34D399",
        "tier_hadith_surface": "#0F2420",
        "tier_hadith_border": "rgba(52, 211, 153, 0.45)",
        "tier_tafsir_accent": "#E2C275",
        "tier_tafsir_surface": "#162235",
        "tier_tafsir_border": "rgba(148, 163, 184, 0.35)",
        "tier_ai_accent": "#93C5FD",
        "tier_ai_surface": "#131C2E",
        "tier_ai_border": "rgba(147, 197, 253, 0.38)",
        "tier_ai_user_bg": "rgba(147, 197, 253, 0.12)",
        "warn_accent": "#FBBF24",
        "warn_surface": "#261E0F",
        "danger_accent": "#F87171",
    },
    "parchment": {
        "name": "Mushaf Parchment",
        "color_scheme": "light",
        "bg_app": "#F7F3EA",
        "bg_elevated": "#EFE9DC",
        "bg_mushaf": "#FCF9F2",
        "bg_card_alt": "#F2ECE0",
        "bg_sidebar": "#EFE9DC",
        "bg_input": "#FFFFFF",
        "text_primary": "#1C1917",
        "text_secondary": "#374151",
        "text_muted": "#57534E",
        "border_ui": "rgba(87, 83, 78, 0.42)",
        "border_subtle": "rgba(87, 83, 78, 0.24)",
        "tier_quran_accent": "#7C5808",
        "tier_quran_surface": "#FCF9F2",
        "tier_quran_border": "rgba(124, 88, 8, 0.48)",
        "tier_quran_badge_bg": "rgba(124, 88, 8, 0.10)",
        "tier_hadith_accent": "#047857",
        "tier_hadith_surface": "#ECFDF5",
        "tier_hadith_border": "rgba(4, 120, 87, 0.40)",
        "tier_tafsir_accent": "#475569",
        "tier_tafsir_surface": "#F4EFE6",
        "tier_tafsir_border": "rgba(71, 85, 105, 0.35)",
        "tier_ai_accent": "#1D4ED8",
        "tier_ai_surface": "#EFF4FB",
        "tier_ai_border": "rgba(29, 78, 216, 0.34)",
        "tier_ai_user_bg": "rgba(29, 78, 216, 0.08)",
        "warn_accent": "#92400E",
        "warn_surface": "#FEF3C7",
        "danger_accent": "#B91C1C",
    },
}

# ── Logo ──────────────────────────────────────────────────────────
_APP_DIR = Path(__file__).resolve().parent.parent
LOGO_PATH = _APP_DIR / "Hadayah AI.png"


def get_logo_svg_raw(theme_key: str = "parchment", size: int = 64) -> str:
    """Return the raw inline SVG markup for the Hidayah AI Rub el Hizb brand mark."""
    tokens = THEMES.get(theme_key, THEMES["parchment"])
    gold = tokens["tier_quran_accent"]
    emerald = tokens["tier_hadith_accent"]
    surface = tokens["bg_mushaf"]
    ink = tokens["text_primary"]

    return f"""<svg width="{size}" height="{size}" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="14" y="14" width="36" height="36" rx="3" stroke="{gold}" stroke-width="2.2" fill="{surface}"/>
  <rect x="14" y="14" width="36" height="36" rx="3" transform="rotate(45 32 32)" stroke="{gold}" stroke-width="2.2" fill="{surface}" fill-opacity="0.88"/>
  <circle cx="32" cy="32" r="15" stroke="{emerald}" stroke-width="1.2" stroke-opacity="0.65"/>
  <path d="M21 36.5C24.5 34.5 28.5 34.5 32 36.8C35.5 34.5 39.5 34.5 43 36.5V26.5C39.5 24.5 35.5 24.8 32 27.2C28.5 24.8 24.5 24.5 21 26.5V36.5Z" stroke="{ink}" stroke-width="1.8" stroke-linejoin="round"/>
  <line x1="32" y1="27.2" x2="32" y2="36.8" stroke="{gold}" stroke-width="1.6"/>
  <line x1="32" y1="18.5" x2="32" y2="22" stroke="{gold}" stroke-width="1.6" stroke-linecap="round"/>
  <line x1="26.5" y1="20.5" x2="28.3" y2="23.2" stroke="{gold}" stroke-width="1.4" stroke-linecap="round"/>
  <line x1="37.5" y1="20.5" x2="35.7" y2="23.2" stroke="{gold}" stroke-width="1.4" stroke-linecap="round"/>
</svg>""".strip()


def get_logo_favicon_data_uri(theme_key: str = "parchment") -> str:
    """Return the brand mark as a base64 SVG data URI suitable for st.set_page_config(page_icon=...)."""
    svg_raw = get_logo_svg_raw(theme_key=theme_key, size=64)
    b64_svg = base64.b64encode(svg_raw.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64_svg}"


def get_logo_svg(theme_key: str = "parchment", size: int = 52, compact: bool = False) -> str:
    """Return a theme-aware inline SVG brand mark (Rub el Hizb + Open Mushaf, no eye/raster)."""
    tokens = THEMES.get(theme_key, THEMES["parchment"])
    gold = tokens["tier_quran_accent"]
    ink = tokens["text_primary"]
    muted = tokens["text_muted"]

    svg_raw = get_logo_svg_raw(theme_key=theme_key, size=size)
    b64_svg = base64.b64encode(svg_raw.encode("utf-8")).decode("ascii")
    svg_emblem = (
        f'<img src="data:image/svg+xml;base64,{b64_svg}" width="{size}" height="{size}" '
        f'alt="Hidayah AI emblem" style="display:block; flex-shrink:0;" />'
    )

    if compact:
        return svg_emblem

    return f"""
    <div style="display:flex; flex-direction:column; align-items:center; gap:0.35rem; padding:0.25rem 0;">
      {svg_emblem}
      <div style="text-align:center; line-height:1.15;">
        <div style="font-family:'Playfair Display', serif; font-size:1.35rem; font-weight:700; color:{ink}; letter-spacing:0.02em;">
          Hidayah<span style="color:{gold};"> AI</span>
        </div>
        <div lang="ar" dir="rtl" style="font-family:'Amiri', serif; font-size:0.95rem; color:{muted}; margin-top:0.1rem;">
          هداية
        </div>
      </div>
    </div>
    """.strip()


def get_logo_base64() -> str:
    """Return the logo as a base64-encoded data URI for embedding in HTML."""
    try:
        with open(LOGO_PATH, "rb") as f:
            data = base64.b64encode(f.read()).decode()
        return f"data:image/png;base64,{data}"
    except FileNotFoundError:
        return ""

# ── AlQuran.cloud API ─────────────────────────────────────────────
QURAN_API_BASE = "https://api.alquran.cloud/v1"
ARABIC_EDITION = "ar.alafasy"       # Mishary Rashid Alafasy (with audio)
ENGLISH_EDITION = "en.asad"         # Muhammad Asad English translation
URDU_EDITION = "ur.jalandhry"       # Maulana Fateh Muhammad Jalandhry
ENGLISH_AUDIO_EDITION = "en.walk"   # Ibrahim Walk
URDU_AUDIO_EDITION = "ur.khan"      # Shamshad Ali Khan

# ── Tafseer & Hadith Sources ───────────────────────────────────
TAFSEER_EDITIONS = {
    "ar.muyassar": "Tafsir Al-Muyassar",
    "ar.jalalayn": "Tafsir Al-Jalalayn",
    "ar.qurtubi": "Tafsir Al-Qurtubi",
}
DEFAULT_TAFSEER_EDITION = "ar.muyassar"
TAFSEER_LANGUAGE_LABELS = {
    "ar": "Arabic",
    "en": "English",
    "ur": "Urdu",
}
TAFSEER_SOURCE_TARGET_COUNT = 3

# Tafseer provider strategy (phase-1 keeps current provider default for safety)
TAFSEER_PROVIDER_PRIMARY = "alquran_cloud"
TAFSEER_PROVIDER_PRIORITY = ["alquran_cloud", "quran_com", "spa5k"]
TAFSEER_ALLOW_TRANSLATION_AS_EXPLANATORY = True

# Preferred tafseer edition IDs (best-effort). Actual availability is resolved dynamically
# from AlQuran.cloud and these act as ranking hints only.
TAFSEER_PREFERRED_BY_LANGUAGE = {
    "ar": [
        "ar.muyassar",
        "ar.jalalayn",
        "ar.qurtubi",
        "ar.waseet",
        "ar.baghawi",
        "ar.miqbas",
    ],
    "en": [
        "en.jalalayn",
        "en.maududi",
        "en.ahmedali",
    ],
    "ur": [
        "ur.jalandhry",
        "ur.junagarhi",
        "ur.maududi",
    ],
}

# ── Hadith Source Strategy ─────────────────────────────────────
# Primary: sunnah.com API (verified hadith with grades).
# Fallback: Tavily web search filtered to trusted domains (commentary only).
SUNNAH_API_KEY = get_secret("SUNNAH_API_KEY")
SUNNAH_API_BASE = "https://api.sunnah.com/v1"
HADITH_PROVIDER_PRIMARY = "sunnah_api"      # "sunnah_api" | "web_search"
HADITH_TRUSTED_DOMAINS = [
    "sunnah.com",
]
COMMENTARY_TRUSTED_DOMAINS = [
    "islamqa.info",
    "islamqa.org",
    "seekersguidance.org",
]
HADITH_MAX_RESULTS = 4
CANONICAL_LINK_FALLBACK = "api_fallback"
HADITH_CANONICAL_STATUS_DEFAULT = "unverified"

# Hadith collections available via sunnah.com API (name → display label)
HADITH_COLLECTIONS = {
    "bukhari": "Sahih al-Bukhari",
    "muslim": "Sahih Muslim",
    "abudawud": "Sunan Abu Dawud",
    "tirmidhi": "Jami` at-Tirmidhi",
    "nasai": "Sunan an-Nasa'i",
    "ibnmajah": "Sunan Ibn Majah",
    "malik": "Muwatta Malik",
    "riyadussalihin": "Riyad as-Salihin",
}

# ── Quran.com v4 API ──────────────────────────────────────────
QURANCOM_API_BASE = "https://api.quran.com/api/v4"
# Quran.com tafsir resource IDs - real English/Urdu tafseer (not just translations)
QURANCOM_TAFSIRS = {
    "en": [
        {"id": 169, "name": "Tafsir Ibn Kathir", "language": "en"},
        {"id": 168, "name": "Ma'arif al-Qur'an", "language": "en"},
        {"id": 817, "name": "Tazkirul Quran", "language": "en"},
    ],
    "ur": [
        {"id": 159, "name": "Bayan ul Quran", "language": "ur"},
        {"id": 160, "name": "Tafsir Ibn Kathir (Urdu)", "language": "ur"},
        {"id": 818, "name": "Tazkir ul Quran (Urdu)", "language": "ur"},
    ],
    "ar": [
        {"id": 93, "name": "Tafsir al-Tabari", "language": "ar"},
        {"id": 90, "name": "Tafsir al-Baghawi", "language": "ar"},
    ],
}

# UI visibility controls for source transparency details.
# Keep False for production-facing UX; enable for internal QA/debugging.
SHOW_TECHNICAL_SOURCE_DETAILS = False

# ── Audio Modes ───────────────────────────────────────────────────
AUDIO_MODES = [
    "Arabic (Mishary Rashid)",
    "Arabic + Urdu Translation",
    "Arabic + English Translation",
    "Urdu Translation Only",
    "English Translation Only",
]

# ── 30 Juz Metadata ──────────────────────────────────────────────
JUZ_DATA = {
    1:  {"name": "Alif Lam Mim", "arabic": "الم", "english": "Alif Lam Mim", "surahs": "Al-Fatiha 1 – Al-Baqarah 141"},
    2:  {"name": "Sayaqulu", "arabic": "سيقول", "english": "They will say", "surahs": "Al-Baqarah 142 – Al-Baqarah 252"},
    3:  {"name": "Tilka ar-Rusul", "arabic": "تلك الرسل", "english": "Those Messengers", "surahs": "Al-Baqarah 253 – Al-Imran 92"},
    4:  {"name": "Lan Tanalu", "arabic": "لن تنالوا", "english": "Never will you attain", "surahs": "Al-Imran 93 – An-Nisa 23"},
    5:  {"name": "Wal-Muhsanat", "arabic": "والمحصنات", "english": "And forbidden to you are", "surahs": "An-Nisa 24 – An-Nisa 147"},
    6:  {"name": "La Yuhibbu-llah", "arabic": "لا يحب الله", "english": "Allah does not like", "surahs": "An-Nisa 148 – Al-Ma'idah 81"},
    7:  {"name": "Wa Idha Sami'u", "arabic": "وإذا سمعوا", "english": "And when they hear", "surahs": "Al-Ma'idah 82 – Al-An'am 110"},
    8:  {"name": "Wa Lau Annana", "arabic": "ولو أننا", "english": "And even if We had", "surahs": "Al-An'am 111 – Al-A'raf 87"},
    9:  {"name": "Qal al-Mala'", "arabic": "قال الملأ", "english": "Said the eminent ones", "surahs": "Al-A'raf 88 – Al-Anfal 40"},
    10: {"name": "Wa A'lamu", "arabic": "واعلموا", "english": "And know that", "surahs": "Al-Anfal 41 – At-Tawbah 92"},
    11: {"name": "Ya'tadhiruna", "arabic": "يعتذرون", "english": "They will make excuses", "surahs": "At-Tawbah 93 – Hud 5"},
    12: {"name": "Wa Ma Min Dabbah", "arabic": "وما من دابة", "english": "And there is no creature", "surahs": "Hud 6 – Yusuf 52"},
    13: {"name": "Wa Ma Ubarri'u", "arabic": "وما أبرئ", "english": "And I do not acquit", "surahs": "Yusuf 53 – Ibrahim 52"},
    14: {"name": "Rubama", "arabic": "ربما", "english": "Perhaps", "surahs": "Al-Hijr 1 – An-Nahl 128"},
    15: {"name": "Subhan-alladhi", "arabic": "سبحان الذي", "english": "Exalted is He who", "surahs": "Al-Isra 1 – Al-Kahf 74"},
    16: {"name": "Qal Alam", "arabic": "قال ألم", "english": "Said: Did I not", "surahs": "Al-Kahf 75 – Ta-Ha 135"},
    17: {"name": "Iqtaraba", "arabic": "اقترب", "english": "Has drawn near", "surahs": "Al-Anbiya 1 – Al-Hajj 78"},
    18: {"name": "Qad Aflaha", "arabic": "قد أفلح", "english": "Certainly have succeeded", "surahs": "Al-Mu'minun 1 – Al-Furqan 20"},
    19: {"name": "Wa Qal-alladhina", "arabic": "وقال الذين", "english": "And said those who", "surahs": "Al-Furqan 21 – An-Naml 55"},
    20: {"name": "A'man Khalaqa", "arabic": "أمن خلق", "english": "Or, who created", "surahs": "An-Naml 56 – Al-Ankabut 45"},
    21: {"name": "Utlu Ma Uhiya", "arabic": "اتل ما أوحي", "english": "Recite what has been", "surahs": "Al-Ankabut 46 – Al-Ahzab 30"},
    22: {"name": "Wa Man Yaqnut", "arabic": "ومن يقنت", "english": "And whoever is obedient", "surahs": "Al-Ahzab 31 – Ya-Sin 27"},
    23: {"name": "Wa Mali", "arabic": "ومالي", "english": "And what is it for me", "surahs": "Ya-Sin 28 – Az-Zumar 31"},
    24: {"name": "Fa Man Azlamu", "arabic": "فمن أظلم", "english": "So who is more unjust", "surahs": "Az-Zumar 32 – Fussilat 46"},
    25: {"name": "Ilayhi Yuraddu", "arabic": "إليه يرد", "english": "To Him is referred", "surahs": "Fussilat 47 – Al-Jathiyah 37"},
    26: {"name": "Ha Mim", "arabic": "حم", "english": "Ha Mim", "surahs": "Al-Ahqaf 1 – Adh-Dhariyat 30"},
    27: {"name": "Qala Fa-ma Khatbukum", "arabic": "قال فما خطبكم", "english": "Said: Then what is your", "surahs": "Adh-Dhariyat 31 – Al-Hadid 29"},
    28: {"name": "Qad Sami Allahu", "arabic": "قد سمع الله", "english": "Certainly has Allah heard", "surahs": "Al-Mujadila 1 – At-Tahrim 12"},
    29: {"name": "Tabaraka-lladhi", "arabic": "تبارك الذي", "english": "Blessed is He who", "surahs": "Al-Mulk 1 – Al-Mursalat 50"},
    30: {"name": "Amma Yatasa'alun", "arabic": "عم يتساءلون", "english": "About what are they asking", "surahs": "An-Naba 1 – An-Nas 6"},
}


def get_gemini_client() -> genai.Client | None:
    """Return the global Gemini client instance."""
    return client


def get_juz_display_name(juz_num: int) -> str:
    """Return a formatted display string for a Juz number."""
    data = JUZ_DATA.get(juz_num, {})
    return data.get("name", f"Juz {juz_num}")
