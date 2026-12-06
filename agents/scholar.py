"""
Hidayah AI - Scholar Agent
Uses Gemini 2.5 Flash for grounded scholarly responses with explicit verse lookup,
conversation continuity, empty-context safeguards, and 3-tier citation emission.
"""

import re
from google import genai
from utils.config import MODEL_SCHOLAR, get_gemini_client
from agents.web_search import search_web
from agents.context_retriever import get_context_bundle_for_window
from utils.evidence import classify_hadith_grade, detect_fiqh_or_ruling_query
from utils.quran_api import fetch_surah_combined
from utils.trust import SCHOLARLY_TRUSTED_DOMAINS, classify_source_authority, is_trusted_scholarly
from utils.logger import get_logger

log = get_logger("scholar")

_VERSE_REF_RE = re.compile(r"\b([1-9][0-9]{0,2}):([1-9][0-9]{0,2})\b")

SCHOLAR_SYSTEM_PROMPT = """You are Hidayah AI, an Islamic scholarly research assistant. You are knowledgeable, respectful, and precise.

STRICT GROUNDING RULES (CRITICAL - violations cause spiritual harm):
- ONLY cite Quran verses, Tafseer passages, and Hadith that appear in the provided Context section below.
- NEVER generate, paraphrase, or fabricate hadith text, chain of narrators (isnad), or specific scholarly rulings.
- NEVER invent or guess scholarly opinions not explicitly present in the context.
- If citing a hadith, you MUST use the [H#] citation marker that corresponds to the provided context.
- If citing tafseer, you MUST use the [T#] citation marker from the context.
- If the context does not contain enough information to answer, clearly state: "I don't have authenticated sources for this specific question. Please consult a qualified scholar."

Guidelines:
1. Begin responses with "Assalamu Alaykum" when appropriate.
2. Cite sources clearly using [T#]/[H#] markers from the context.
3. When discussing fiqh, present scholarly positions with attribution only (noting ikhtilaf where scholars differ). NEVER issue personal fiqh rulings.
4. Use a warm, scholarly tone - like a knowledgeable teacher.
5. Always end with: "Please verify with qualified scholars for specific rulings."
6. Support both English and Urdu - respond in the language the user asks in.
7. When referencing Quranic text, include the Arabic if relevant.
8. Distinguish between verified hadith (graded Sahih/Hasan) and unverified or weak (Da'if) references.

You serve as a bridge between classical Islamic scholarship and modern seekers of knowledge."""


def _source_tier_for_citation(citation_type: str, source_type: str, url: str) -> str:
    """Map citation metadata into one of the three scholar UI tiers."""
    ctype = (citation_type or "").lower()
    stype = (source_type or "").lower()
    if stype == "scholarly_commentary" or "commentary" in stype:
        return "web_commentary"
    if ctype == "hadith" or stype == "hadith_collection":
        return "hadith_corpus"
    if ctype == "tafsir" or stype == "tafsir":
        return "primary_scripture_tafsir"
    _, _, status = classify_source_authority(url)
    if "sunnah.com" in (url or "").lower():
        return "hadith_corpus"
    if status in {"verified", "domain_verified"} and ("quran.com" in (url or "").lower() or "alquran.cloud" in (url or "").lower()):
        return "primary_scripture_tafsir"
    return "web_commentary"


def _resolve_explicit_verses(query: str, existing_window: list[dict]) -> list[dict]:
    """Fetch any explicit surah:ayah cited in the user query if absent from the visible window."""
    existing_keys = {(a.get("surah_number"), a.get("number_in_surah")) for a in existing_window}
    extras: list[dict] = []
    for s_raw, a_raw in _VERSE_REF_RE.findall(query or ""):
        s_num, a_num = int(s_raw), int(a_raw)
        if not (1 <= s_num <= 114) or a_num < 1 or (s_num, a_num) in existing_keys:
            continue
        surah_ayahs = fetch_surah_combined(s_num)
        match = next((item for item in surah_ayahs if item.get("number_in_surah") == a_num), None)
        if match:
            extras.append(match)
            existing_keys.add((s_num, a_num))
        if len(extras) >= 3:
            break
    return extras


def _format_recent_history(chat_history: list[dict] | None) -> str:
    """Format up to 6 recent turns for conversational continuity."""
    if not chat_history:
        return ""
    lines = []
    for turn in chat_history[-6:]:
        role = "User" if turn.get("role") == "user" else "Scholar AI"
        text = (turn.get("content") or "").strip()
        if text and not text.startswith("⚠️"):
            lines.append(f"{role}: {text[:500]}")
    return "\n".join(lines)


def get_scholar_response(
    query: str,
    intent: str,
    ayahs_context: list[dict] | None = None,
    ayah_window: list[dict] | None = None,
    tafseer_language: str = "en",
    pdf_context: str | None = None,
    chat_history: list[dict] | None = None,
) -> dict:
    """Generate a scholarly response with structured tiered sources."""
    is_fiqh = detect_fiqh_or_ruling_query(query)
    client = get_gemini_client()
    if not client:
        return {
            "answer": "⚠️ **Gemini API key not configured.** Please add `GEMINI_API_KEY` to your settings (Secrets on Streamlit Cloud or .env locally).",
            "sources": [],
            "is_fiqh_or_ruling": is_fiqh,
        }

    try:
        log.info(f"Assembling context. Intent: {intent}")
        context_parts = []
        structured_sources: list[dict] = []
        seen_source_ids: set[str] = set()

        if intent == "VERSE_LOOKUP":
            base_window = list(ayah_window or ayahs_context or [])
            explicit_verses = _resolve_explicit_verses(query, base_window)
            window = (explicit_verses + base_window)[:10]

            if window:
                verses_text = "\n".join(
                    f"[{a['surah_name']} {a['surah_number']}:{a['number_in_surah']}] Arabic: {a['arabic']}\n"
                    f"English: {a['english']}\nUrdu: {a['urdu']}"
                    for a in window
                )
                context_parts.append(f"Quranic verses in context:\n{verses_text}")

                bundle = get_context_bundle_for_window(
                    ayah_window=window[:5],
                    tafseer_language=tafseer_language,
                )

                tafsir_context_lines = []
                hadith_context_lines = []
                tafsir_counter = 1
                hadith_counter = 1

                if bundle:
                    tafsir_by_ayah = bundle.get("tafsir_by_ayah", {})
                    hadith_by_ayah = bundle.get("hadith_by_ayah", {})
                    citations = bundle.get("citations", [])

                    for ayah_ref, tafsir_items in tafsir_by_ayah.items():
                        for item in tafsir_items[:2]:
                            tafsir_context_lines.append(
                                f"[T{tafsir_counter}] {item['source_name']} ({ayah_ref}, {item.get('language', '').upper()})\n"
                                f"{item['excerpt']}"
                            )
                            tafsir_counter += 1

                    for ayah_ref, hadith_items in hadith_by_ayah.items():
                        for item in hadith_items[:1]:
                            grade = item.get("metadata", {}).get("grade", "")
                            if classify_hadith_grade(grade) == "mawdu":
                                continue
                            hadith_context_lines.append(
                                f"[H{hadith_counter}] {item['source_name']} ({ayah_ref})\n{item['excerpt']}"
                            )
                            hadith_counter += 1

                    for idx, citation in enumerate(citations, start=1):
                        meta = citation.get("metadata", {})
                        grade = meta.get("grade", "")
                        if classify_hadith_grade(grade) == "mawdu":
                            continue

                        citation_id = citation.get("citation_id") or f"C{idx}"
                        if citation_id in seen_source_ids:
                            continue
                        seen_source_ids.add(citation_id)

                        citation_type = citation.get("type", "source")
                        source_type = meta.get("source_type", citation_type)
                        canonical_url = citation.get("canonical_url", "")

                        structured_sources.append({
                            "id": f"C{idx}",
                            "tier": _source_tier_for_citation(citation_type, source_type, canonical_url),
                            "source_name": citation.get("source_name", "Unknown Source"),
                            "reference": citation.get("reference", ""),
                            "ayah_ref": meta.get("ayah_ref", ""),
                            "language": (citation.get("language", "") or "").upper() or "N/A",
                            "grade": grade,
                            "source_type": source_type,
                            "canonical_status": citation.get("canonical_status", "unverified"),
                            "url": canonical_url,
                        })

                if tafsir_context_lines:
                    context_parts.append("Authenticated Tafseer Context:\n" + "\n\n".join(tafsir_context_lines[:8]))
                if hadith_context_lines:
                    context_parts.append("Related Hadith references:\n" + "\n\n".join(hadith_context_lines[:5]))

        elif intent == "SCHOLARLY_RESEARCH":
            web_results = search_web(
                f"Islamic scholarly {query}",
                include_domains=SCHOLARLY_TRUSTED_DOMAINS,
            )
            trusted_results = []
            for r in (web_results or []):
                url = r.get("url", "")
                if url and url.startswith("http") and is_trusted_scholarly(url):
                    trusted_results.append(r)

            if not trusted_results:
                return {
                    "answer": (
                        "I don't have authenticated sources retrieved for this specific question right now "
                        "(check `TAVILY_API_KEY` or rephrase with a Surah:Ayah reference). "
                        "Please consult a qualified scholar for religious guidance."
                    ),
                    "sources": [],
                    "is_fiqh_or_ruling": is_fiqh,
                }

            web_text = "\n\n".join(
                f"Source: {r['title']}\nURL: {r['url']}\n{r['content']}"
                for r in trusted_results[:3]
            )
            context_parts.append(f"Web research results (domain-verified sources only):\n{web_text}")
            context_parts.append(
                "⚠️ NOTE: The above web sources are from trusted Islamic domains but "
                "have not been individually verified. Present information with appropriate caveats."
            )

            for idx, r in enumerate(trusted_results[:3], start=1):
                url = r.get("url", "")
                source_name, authority, canonical_status = classify_source_authority(url)
                tier = _source_tier_for_citation("", "", url)
                structured_sources.append({
                    "id": f"W{idx}",
                    "tier": tier,
                    "source_name": source_name,
                    "reference": r.get("title", authority),
                    "ayah_ref": "",
                    "language": "",
                    "grade": "",
                    "source_type": "scholarly_commentary" if tier == "web_commentary" else "web_reference",
                    "canonical_status": canonical_status,
                    "url": url,
                })

        elif intent == "PDF_ANALYSIS" and pdf_context:
            context_parts.append(f"Relevant excerpts from the uploaded PDF:\n{pdf_context}")

        history_block = _format_recent_history(chat_history)
        prompt_sections = []
        if history_block:
            prompt_sections.append(f"Recent Conversation:\n{history_block}")
        if context_parts:
            prompt_sections.append("Context:\n" + "\n\n---\n\n".join(context_parts))
        prompt_sections.append(f"User Question: {query}")
        full_prompt = "\n\n---\n\n".join(prompt_sections)

        log.info(f"Sending final prompt to {MODEL_SCHOLAR} (Context parts: {len(context_parts)})")
        response = client.models.generate_content(
            model=MODEL_SCHOLAR,
            contents=full_prompt,
            config=genai.types.GenerateContentConfig(
                system_instruction=SCHOLAR_SYSTEM_PROMPT,
                temperature=0.3,
                max_output_tokens=2048,
            ),
        )

        if not response.text:
            return {
                "answer": "⚠️ **Scholar Agent error:** The model returned an empty response. This might be due to safety filters or a temporary connection issue.",
                "sources": [],
                "is_fiqh_or_ruling": is_fiqh,
            }

        answer = response.text
        return {
            "answer": answer,
            "sources": structured_sources,
            "is_fiqh_or_ruling": is_fiqh or detect_fiqh_or_ruling_query(query, answer),
        }

    except genai.errors.APIError as e:
        if getattr(e, "code", None) == 429:
            msg = "⚠️ **Scholar Agent is currently resting.** Hidayah AI is receiving a high volume of requests. Please wait a moment and try again."
        else:
            msg = f"⚠️ **API Error:** {str(e.message) if hasattr(e, 'message') else str(e)}"
        return {"answer": msg, "sources": [], "is_fiqh_or_ruling": is_fiqh}
    except Exception:
        return {
            "answer": "⚠️ **Scholar Agent error:** An unexpected error occurred. Please try again.",
            "sources": [],
            "is_fiqh_or_ruling": is_fiqh,
        }
