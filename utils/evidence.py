"""
Hidayah AI - Evidence Normalization & Epistemic Guardrails
Normalizes Tafseer/Hadith payloads, classifies Hadith authentication grades,
filters fabricated narrations, and detects fiqh/ruling queries.
"""

import re

_FIQH_QUERY_RE = re.compile(
    r"\b("
    r"fiqh|fatwa|fatawa|ruling|rulings|halal|haram|haraam|makruh|mustahab|wajib|fard|"
    r"permissible|forbidden|prohibited|allowed|valid|invalid|invalidate|exemption|"
    r"madhhab|madhab|hanafi|shafi|maliki|hanbali|ikhtilaf|scholarly\s+opinion|"
    r"fasting\s+rules|prayer\s+rules|zakat|nikah|talaq|inheritance|qada|fidyah|kaffarah|"
    r"jaiz|najaiz|gunah|roza|namaz|wudu|ghusl"
    r")\b",
    re.IGNORECASE,
)


def classify_hadith_grade(grade: str) -> str:
    """Classify a Hadith authentication grade string into a canonical bucket."""
    grade_lower = (grade or "").lower()
    if not grade_lower:
        return "unknown"
    if any(tok in grade_lower for tok in ("fabricated", "maudu", "mawdu", "matruk", "batil")):
        return "mawdu"
    if any(tok in grade_lower for tok in ("da'if", "daif", "weak", "munkar")):
        return "daif"
    if "sahih" in grade_lower:
        return "sahih"
    if "hasan" in grade_lower:
        return "hasan"
    return "unknown"


def filter_and_partition_hadith(items: list[dict]) -> tuple[list[dict], list[dict]]:
    """Drop Mawdu (fabricated) narrations and split Da'if (weak) from primary items."""
    primary: list[dict] = []
    weak: list[dict] = []

    for item in items or []:
        grade = item.get("metadata", {}).get("grade", "")
        bucket = classify_hadith_grade(grade)
        if bucket == "mawdu":
            continue
        if bucket == "daif":
            weak.append(item)
        else:
            primary.append(item)

    return primary, weak


_STANDARD_DISCLAIMERS = (
    "Please verify with qualified scholars for specific rulings.",
    "For verified Islamic rulings, consult primary sources and qualified scholars.",
)


_FIQH_ANSWER_RE = re.compile(
    r"\b("
    r"fiqh|fatwa|fatawa|halal|haram|haraam|makruh|mustahab|wajib|fard|"
    r"permissible|forbidden|prohibited|madhhab|madhab|hanafi|shafi|maliki|hanbali|"
    r"ikhtilaf|kaffarah|fidyah|qada|zakat|talaq|nikah|jaiz|najaiz"
    r")\b",
    re.IGNORECASE,
)


def detect_fiqh_or_ruling_query(query: str, answer: str = "") -> bool:
    """Detect whether a user query or answer touches fiqh rulings or ikhtilaf."""
    if _FIQH_QUERY_RE.search(query or ""):
        return True
    cleaned_answer = answer or ""
    for disclaimer in _STANDARD_DISCLAIMERS:
        cleaned_answer = cleaned_answer.replace(disclaimer, "")
    return bool(_FIQH_ANSWER_RE.search(cleaned_answer))


def format_confidence(
    status: str,
    source_type: str = "",
    used_fallback: bool = False,
    hadith_grade: str = "",
) -> str:
    """Return a user-friendly confidence label for source display."""
    normalized_status = (status or "unverified").lower()
    normalized_type = (source_type or "").lower()

    if hadith_grade:
        bucket = classify_hadith_grade(hadith_grade)
        if bucket == "sahih":
            base = "High - Sahih"
        elif bucket == "hasan":
            base = "Moderate - Hasan"
        elif bucket == "daif":
            base = "Low - Da'if (Weak)"
        elif bucket == "mawdu":
            base = "Rejected - Fabricated"
        else:
            base = f"Graded: {hadith_grade}"
    elif normalized_status in {"verified", "domain_verified"} and normalized_type == "tafsir":
        base = "High"
    elif normalized_status in {"verified", "domain_verified"}:
        base = "Moderate"
    else:
        base = "Needs Verification"

    if used_fallback:
        return f"{base} (Fallback Source)"
    return base


def normalize_tafseer(
    source_id: str,
    source_name: str,
    surah_number: int,
    ayah_number: int,
    text: str,
    url: str = "",
    language: str = "",
    citation_id: str = "",
    canonical_url: str = "",
    link_type: str = "api_fallback",
    canonical_status: str = "unverified",
    source_rank: int = 0,
    authority: str = "Classical Tafseer",
    metadata: dict | None = None,
) -> dict:
    """Normalize a Tafseer entry to a standard schema."""
    reference = f"{surah_number}:{ayah_number}"
    resolved_canonical = canonical_url or url or ""
    resolved_citation_id = citation_id or f"tafsir:{source_id}:{reference}"

    return {
        "id": resolved_citation_id,
        "type": "tafsir",
        "citation_id": resolved_citation_id,
        "source_id": source_id,
        "source_name": source_name,
        "reference": reference,
        "excerpt": (text or "").strip(),
        "url": resolved_canonical,
        "canonical_url": resolved_canonical,
        "link_type": link_type,
        "canonical_status": canonical_status,
        "language": language,
        "source_rank": source_rank,
        "metadata": metadata or {},
        "authority": authority,
    }


def normalize_hadith(
    source_name: str,
    title: str,
    excerpt: str,
    url: str,
    language: str = "en",
    citation_id: str = "",
    canonical_url: str = "",
    link_type: str = "search_fallback",
    canonical_status: str = "unverified",
    source_rank: int = 0,
    authority: str = "Hadith Reference",
    metadata: dict | None = None,
) -> dict:
    """Normalize a Hadith/search-derived entry to a standard schema."""
    source_id = source_name.lower().replace(" ", "_")
    reference = title
    resolved_canonical = canonical_url or url or ""
    resolved_citation_id = citation_id or f"hadith:{source_id}:{reference}:{resolved_canonical}".lower()

    return {
        "id": resolved_citation_id,
        "type": "hadith",
        "citation_id": resolved_citation_id,
        "source_id": source_id,
        "source_name": source_name,
        "reference": reference,
        "excerpt": (excerpt or "").strip(),
        "url": resolved_canonical,
        "canonical_url": resolved_canonical,
        "link_type": link_type,
        "canonical_status": canonical_status,
        "language": language,
        "source_rank": source_rank,
        "metadata": metadata or {},
        "authority": authority,
    }
