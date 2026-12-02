# Hidayah AI

Multilingual Islamic research assistant built with Streamlit, Google Gemini, FAISS vector search over uploaded PDFs, Tavily web search, and AlQuran.cloud trilingual audio.

![Hidayah AI Interface](Hadayah%20AI.png)

## Architecture

```mermaid
flowchart LR
    User["User Query or PDF"] --> UI["app.py / ui/chat_panel.py"]
    UI --> Router["agents/router.py (classify_intent)"]
    Router -->|VERSE_LOOKUP| Quran["utils/quran_api.py & qurancom_api.py"]
    Router -->|PDF_ANALYSIS| RAG["rag/pdf_loader.py -> rag/vector_store.py -> rag/query.py (FAISS)"]
    Router -->|SCHOLARLY_RESEARCH| Search["agents/context_retriever.py & agents/web_search.py (Tavily)"]
    Search --> APIs["utils/hadith_api.py, sunnah_api.py, tafsir_api.py"]
    Quran --> Scholar["agents/scholar.py"]
    RAG --> Scholar
    APIs --> Scholar
    Scholar --> UI
```

## Project Structure

| Path | Responsibility |
| --- | --- |
| `app.py` | Streamlit entry point, layout assembly, and custom CSS styling |
| `agents/router.py` | Intent classification via `MODEL_ROUTER` into `VERSE_LOOKUP`, `SCHOLARLY_RESEARCH`, or `PDF_ANALYSIS` |
| `agents/scholar.py` | Response generation grounded in retrieved verses, PDF chunks, and search results |
| `agents/context_retriever.py` | Context assembly across Quran, Hadith, Tafsir, and web sources |
| `agents/web_search.py` | Tavily web search wrapper for scholarly and fatwa queries |
| `rag/` | PDF text extraction (`pdf_loader.py`), FAISS indexing (`vector_store.py`), and similarity search (`query.py`) |
| `utils/` | Clients for AlQuran.cloud, Quran.com, Hadith, Sunnah.com, Tafsir APIs, retry/sanitization, and config |
| `ui/` | Sidebar, header, trilingual Quran view, verse context panel, audio player, and chat panel |
| `components/audio_player/` | Custom frontend component for synchronized Arabic, English, and Urdu audio playback |

## Local Quickstart

Requires Python 3.10 or newer.

1. Clone the repository, create a virtual environment, and install dependencies:

   ```bash
   git clone https://github.com/MohammadAli-14/Hidayah-AI.git
   cd Hidayah-AI
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and add your API keys:

   ```bash
   cp .env.example .env
   ```

   Set `GEMINI_API_KEY` (required for the router, scholar agent, and embeddings), `TAVILY_API_KEY` (required for web research), and optionally `SUNNAH_API_KEY` (for authenticated Hadith retrieval).

3. Start the Streamlit app:

   ```bash
   streamlit run app.py
   ```

   To verify the pipeline, ask `"Show me verse 255 of Al-Baqarah"` to test `VERSE_LOOKUP`, or upload a Tafsir/Fiqh PDF in the sidebar and ask `"Summarize the document"` to test `PDF_ANALYSIS` with FAISS.

## Version Status

This repository contains Hidayah AI v1.0 (the Streamlit and FAISS prototype). A v2.0 implementation using LanceDB hybrid retrieval, deterministic pre-gates, a QLoRA-tuned HidayahLM-3B model, FastAPI, and Next.js is currently in a private repository while the accompanying manuscript is prepared. Advisors or reviewers can contact `mohammedali5072008@gmail.com` for access.
