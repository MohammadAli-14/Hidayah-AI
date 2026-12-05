"""
Hidayah AI - Scholar Agent Chat Panel Component
Renders the Scholar AI right panel on a cool-slate epistemic tier (distinct from Quranic gold),
with st.markdown prose rendering, inline fiqh/ikhtilaf notices, 3-tier grouped sources,
and bottom-anchored chat input.
"""

import streamlit as st
from datetime import datetime
from urllib.parse import urlparse
from utils.config import GEMINI_API_KEY, THEMES, get_logo_svg
from utils.evidence import detect_fiqh_or_ruling_query, format_confidence
from utils.sanitize import escape_html
from agents.router import classify_intent
from agents.scholar import get_scholar_response
from rag.pdf_loader import extract_and_chunk
from rag.vector_store import build_index
from rag.query import query_pdf

_TIER_META = [
    ("primary_scripture_tafsir", "📖 Primary Text & Classical Tafsir"),
    ("hadith_corpus", "📜 Hadith Corpus"),
    ("web_commentary", "🌐 Scholarly Web Commentary (Unverified)"),
    ("uploaded_pdf", "📄 Uploaded PDF Excerpts (User Document)"),
]


def _parse_legacy_sources(content: str) -> tuple[str, list[dict]]:
    """Fallback parser for legacy chat history strings containing '\\n\\nSources:\\n'."""
    marker = "\n\nSources:\n"
    if marker not in content:
        return content, []

    answer, raw_sources = content.split(marker, 1)
    sources: list[dict] = []
    for line in raw_sources.splitlines():
        source_line = line.strip()
        if not source_line.startswith("- "):
            continue
        body = source_line[2:].strip()
        parsed = {
            "id": "",
            "tier": "web_commentary",
            "source_name": body,
            "reference": "",
            "ayah_ref": "",
            "language": "",
            "grade": "",
            "source_type": "source",
            "canonical_status": "unverified",
            "url": "",
        }
        if "|" in body and ":" in body:
            for segment in [part.strip() for part in body.split("|")]:
                if ":" not in segment:
                    continue
                k, v = segment.split(":", 1)
                k = k.strip().lower()
                v = v.strip()
                if k == "source":
                    parsed["source_name"] = v
                elif k == "ref":
                    parsed["reference"] = v
                elif k == "ayah":
                    parsed["ayah_ref"] = v
                elif k == "lang":
                    parsed["language"] = v
                elif k == "canonical":
                    parsed["canonical_status"] = v
                elif k == "url":
                    parsed["url"] = v
                elif k == "type":
                    parsed["source_type"] = v
                    if v == "tafsir":
                        parsed["tier"] = "primary_scripture_tafsir"
                    elif v == "hadith":
                        parsed["tier"] = "hadith_corpus"
        sources.append(parsed)

    return answer, sources


def _safe_markdown_url(url: str) -> str:
    """Validate http/https URL and escape parentheses before Markdown link interpolation."""
    if not url:
        return ""
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    return url.strip().replace("(", "%28").replace(")", "%29").replace(" ", "%20")


def _render_chat_header(tokens: dict):
    """Render the Scholar AI panel header with inline close button."""
    theme_key = st.session_state.get("theme", "parchment")
    col_head, col_close = st.columns([0.82, 0.18], vertical_alignment="center")

    with col_head:
        status_text = "Online" if GEMINI_API_KEY else "API Key Required"
        status_color = tokens["tier_hadith_accent"] if GEMINI_API_KEY else tokens["warn_accent"]
        st.html(
            f"""
            <div style="
                display: flex; align-items: center; gap: 0.7rem;
                padding: 0.45rem 0.75rem;
                background: {tokens['tier_ai_surface']};
                border: 1px solid {tokens['tier_ai_border']};
                border-radius: 8px;
                font-family: Inter, sans-serif;
            ">
                <div style="flex-shrink: 0; display:flex; align-items:center;">
                    {get_logo_svg(theme_key=theme_key, size=30, compact=True)}
                </div>
                <div>
                    <p style="font-size: 0.85rem; font-weight: 700; color: {tokens['text_primary']}; margin: 0;">
                        Scholar AI (Research Assistant)
                    </p>
                    <span style="font-size: 0.7rem; color: {status_color}; font-weight: 600;">
                        ● {status_text}
                    </span>
                </div>
            </div>
            """
        )

    with col_close:
        if st.button("✕", key="btn_close_scholar_panel", help="Close Scholar AI Panel", use_container_width=True):
            st.session_state.show_scholar_agent = False
            st.rerun()


def _render_tiered_sources(sources: list[dict], tokens: dict):
    """Render structured sources grouped by epistemic tier."""
    if not sources:
        return

    grouped: dict[str, list[dict]] = {tier_key: [] for tier_key, _ in _TIER_META}
    for src in sources:
        tier = src.get("tier", "web_commentary")
        if tier not in grouped:
            tier = "web_commentary"
        grouped[tier].append(src)

    with st.expander(f"📚 Sources & Evidence ({len(sources)})", expanded=True):
        for tier_key, tier_title in _TIER_META:
            items = grouped.get(tier_key, [])
            if not items:
                continue
            st.markdown(f"**{tier_title}**")
            for src in items:
                name = src.get("source_name", "Source")
                ref = src.get("reference", "")
                ayah_ref = src.get("ayah_ref", "")
                lang = src.get("language", "")
                grade = src.get("grade", "")
                status = src.get("canonical_status", "unverified")
                conf = format_confidence(status, src.get("source_type", ""), hadith_grade=grade)

                label_parts = [name]
                if ref:
                    label_parts.append(f"Ref: {ref}")
                if ayah_ref:
                    label_parts.append(f"Ayah {ayah_ref}")
                label_text = " · ".join(label_parts)
                meta_text = f"{lang + ' · ' if lang else ''}Confidence: {conf}"

                url = _safe_markdown_url(src.get("url", ""))
                if url:
                    st.markdown(f"- [{label_text}]({url}) · *{meta_text}*")
                else:
                    st.markdown(f"- {label_text} · *{meta_text}*")


def _render_message(msg: dict, tokens: dict):
    """Render a single chat message safely using st.markdown for assistant prose."""
    role = msg.get("role", "assistant")
    content = msg.get("content", "")
    timestamp = msg.get("timestamp", "")
    intent_badge = msg.get("intent_badge", "")
    sources = msg.get("sources")
    is_fiqh = bool(msg.get("is_fiqh_or_ruling"))

    if content.startswith("⚠️"):
        display_content = content.replace("⚠️", "").strip()
        st.html(
            f"""
            <div style="
                background: {tokens['warn_surface']};
                border: 1px solid {tokens['warn_accent']};
                padding: 0.75rem 0.95rem;
                border-radius: 8px;
                margin-bottom: 0.75rem;
                font-family: Inter, sans-serif;
            ">
                <p style="margin:0; font-size:0.85rem; color:{tokens['text_primary']}; line-height:1.55;">
                    ⚠️ {escape_html(display_content)}
                </p>
                <p style="margin:0.35rem 0 0 0; font-size:0.7rem; color:{tokens['text_muted']};">
                    System Notice · {escape_html(timestamp)}
                </p>
            </div>
            """
        )
        return

    if role == "assistant":
        if sources is None:
            answer_body, parsed_sources = _parse_legacy_sources(content)
        else:
            answer_body, parsed_sources = content, sources

        is_pdf = "PDF" in (intent_badge or "")
        badge_html = (
            f'<span style="font-size:0.68rem; color:{tokens["tier_ai_accent"]}; '
            f'border:1px solid {tokens["tier_ai_border"]}; padding:0.1rem 0.45rem; '
            f'border-radius:999px; font-weight:700;">{escape_html(intent_badge)}</span>'
            if intent_badge
            else ""
        )

        st.html(
            f"""
            <div style="
                display:flex; flex-wrap:wrap; align-items:center; gap:0.45rem;
                margin-top:0.35rem; margin-bottom:0.25rem; font-family:Inter, sans-serif;
            ">
                <span style="font-size:0.72rem; font-weight:700; color:{tokens['tier_ai_accent']}; text-transform:uppercase; letter-spacing:0.06em;">
                    ✦ AI Research Draft
                </span>
                <span style="font-size:0.7rem; color:{tokens['text_muted']};">{escape_html(timestamp)}</span>
                {badge_html}
            </div>
            """
        )

        with st.container(border=False):
            if is_pdf:
                st.info("📄 Based on user-uploaded PDF · not verified Islamic scholarship.")
            st.markdown(answer_body)
            if is_fiqh:
                st.warning(
                    "⚖️ **Scholarly Caution (Ikhtilaf):** Fiqh positions vary across recognized madhhabs and scholars. "
                    "Treat this as research orientation only and verify with a qualified scholar."
                )

        _render_tiered_sources(parsed_sources, tokens)
    else:
        st.html(
            f"""
            <div style="margin: 0.5rem 0 0.75rem 0; display: flex; flex-direction: column; align-items: flex-end; font-family: Inter, sans-serif;">
                <div style="display: flex; align-items: center; gap: 0.45rem; margin-bottom: 0.25rem;">
                    <span style="font-size: 0.7rem; color: {tokens['text_muted']}; font-weight: 600;">YOU</span>
                    <span style="font-size: 0.68rem; color: {tokens['text_muted']};">{escape_html(timestamp)}</span>
                </div>
                <div style="
                    background: {tokens['tier_ai_user_bg']};
                    border: 1px solid {tokens['tier_ai_border']};
                    padding: 0.75rem 0.95rem;
                    border-radius: 10px;
                    font-size: 0.88rem; line-height: 1.6; color: {tokens['text_primary']};
                    max-width: 92%;
                ">
                    {escape_html(content)}
                </div>
            </div>
            """
        )


def _process_query(query: str, ayahs: list[dict]):
    """Process a user query: classify intent -> route -> store structured response."""
    timestamp = datetime.now().strftime("%I:%M %p")

    st.session_state.chat_history.append({
        "role": "user",
        "content": query,
        "timestamp": timestamp,
        "intent_badge": "",
        "sources": [],
        "is_fiqh_or_ruling": False,
    })

    active_pdf_name = st.session_state.get("uploaded_pdf_name")
    intent = classify_intent(query, active_pdf_name=active_pdf_name)

    badge_map = {
        "VERSE_LOOKUP": "📖 Verse Lookup",
        "SCHOLARLY_RESEARCH": "🔍 Web Research",
        "PDF_ANALYSIS": "📄 PDF Analysis",
    }
    badge = badge_map.get(intent, "")

    if intent == "PDF_ANALYSIS":
        index = st.session_state.get("faiss_index")
        chunks = st.session_state.get("pdf_chunks", [])
        if index is not None and chunks:
            result = query_pdf(query, index, chunks, pdf_name=active_pdf_name or "Uploaded PDF")
        else:
            result = {
                "answer": "⚠️ No PDF uploaded yet. Please attach a PDF using the paperclip icon in the chat box below.",
                "sources": [],
                "is_fiqh_or_ruling": False,
            }
    else:
        visible_window = st.session_state.get("visible_ayah_window", ayahs[:10] if ayahs else [])
        tafsir_language = st.session_state.get("tafsir_language", "en")
        if tafsir_language not in {"ar", "en", "ur"}:
            audio_mode = st.session_state.get("audio_mode", "")
            tafsir_language = "ur" if "Urdu" in audio_mode else "en"

        result = get_scholar_response(
            query=query,
            intent=intent,
            ayahs_context=ayahs[:10] if ayahs else None,
            ayah_window=visible_window,
            tafseer_language=tafsir_language,
            chat_history=st.session_state.get("chat_history", [])[:-1],
        )

    if isinstance(result, str):
        answer_text = result
        sources = []
        is_fiqh = detect_fiqh_or_ruling_query(query, answer_text)
    else:
        answer_text = result.get("answer", "")
        sources = result.get("sources", [])
        is_fiqh = bool(result.get("is_fiqh_or_ruling"))

    st.session_state.chat_history.append({
        "role": "assistant",
        "content": answer_text,
        "timestamp": datetime.now().strftime("%I:%M %p"),
        "intent_badge": badge,
        "sources": sources,
        "is_fiqh_or_ruling": is_fiqh,
    })


def _index_uploaded_pdf(uploaded_file) -> bool:
    """Extract, chunk, and index an uploaded PDF into session state."""
    with st.spinner("Processing PDF..."):
        chunks = extract_and_chunk(uploaded_file)
        if not chunks:
            st.error("Failed to extract text from PDF.")
            return False
        index, embeddings = build_index(chunks)
        if isinstance(index, str) and "429" in index:
            st.error("Scholar Agent is currently resting. Please wait a moment and try again.")
            return False
        if index is None:
            st.error("Embedding failed. Please check your connection and try again.")
            return False
        st.session_state.faiss_index = index
        st.session_state.pdf_chunks = chunks
        st.session_state.pdf_embeddings = embeddings
        st.session_state.uploaded_pdf_name = uploaded_file.name
        return True


def render_chat_panel(ayahs: list[dict]):
    """Render the Scholar AI panel with bottom-anchored input and inline PDF attachment."""
    tokens = THEMES.get(st.session_state.get("theme", "parchment"), THEMES["parchment"])
    _render_chat_header(tokens)

    # ── Chat History (Above Bottom Input) ─────────────────────
    chat_container = st.container(height=420)
    with chat_container:
        if not st.session_state.chat_history:
            _render_message(
                {
                    "role": "assistant",
                    "content": (
                        "Assalamu Alaykum. I am your AI research assistant. Ask about the visible verses, "
                        "cross-reference Tafsir and Hadith, or attach a scholarly PDF in the chat box below. "
                        "Primary texts and AI synthesis are kept visibly separate for verification."
                    ),
                    "timestamp": datetime.now().strftime("%I:%M %p"),
                    "intent_badge": "",
                    "sources": [],
                    "is_fiqh_or_ruling": False,
                },
                tokens,
            )
        else:
            for msg in st.session_state.chat_history:
                _render_message(msg, tokens)

    # ── Bottom-Anchored Chat Input with Built-In PDF Attach ──
    st.markdown(
        """
        <style>
        [data-testid="stChatInput"] {
            border: 1px solid var(--tier-ai-border) !important;
            border-radius: 10px !important;
            background: var(--bg-input) !important;
            margin-top: 0.5rem !important;
            margin-bottom: 0.5rem !important;
        }
        [data-testid="stChatInput"] textarea {
            font-family: 'Inter', sans-serif !important;
            font-size: 0.9rem !important;
            color: var(--text-primary) !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.get("uploaded_pdf_name"):
        col_pdf_name, col_pdf_clear = st.columns([0.78, 0.22], vertical_alignment="center")
        with col_pdf_name:
            st.caption(f"📄 Active PDF: {st.session_state.uploaded_pdf_name}")
        with col_pdf_clear:
            if st.button("Clear", key="btn_clear_active_pdf", use_container_width=True):
                st.session_state.faiss_index = None
                st.session_state.pdf_chunks = []
                st.session_state.pdf_embeddings = None
                st.session_state.uploaded_pdf_name = None
                st.rerun()

    submission = st.chat_input(
        placeholder="Ask about this verse, scholarly research, or attach a PDF...",
        key="scholar_chat_input",
        accept_file=True,
        file_type=["pdf"],
    )
    if submission:
        query_text = (
            submission.strip()
            if isinstance(submission, str)
            else (getattr(submission, "text", "") or "").strip()
        )
        attached_files = [] if isinstance(submission, str) else (getattr(submission, "files", None) or [])

        pdf_ok = True
        if attached_files:
            uploaded_file = attached_files[0]
            if uploaded_file.name != st.session_state.get("uploaded_pdf_name"):
                pdf_ok = _index_uploaded_pdf(uploaded_file)
            if pdf_ok and not query_text:
                query_text = f"Summarize {uploaded_file.name}"

        if pdf_ok and query_text:
            _process_query(query_text, ayahs)
            st.rerun()

    st.html(
        f'<p style="text-align:center; font-size:0.72rem; color:{tokens["text_muted"]}; margin-top:0.25rem; font-family:Inter,sans-serif;">'
        'AI output is a research draft and can make mistakes. Verify rulings with qualified scholars.</p>'
    )
