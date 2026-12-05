"""
Hidayah AI — RAG Query Engine
Retrieves relevant PDF chunks and generates answers using Gemini 2.5 Flash.
Returns structured responses with explicit uploaded-PDF source attribution.
"""

from google import genai
from utils.config import MODEL_SCHOLAR, get_gemini_client
from utils.evidence import detect_fiqh_or_ruling_query
from rag.vector_store import search_index


RAG_SYSTEM_PROMPT = """You are Hidayah AI, analyzing a USER-UPLOADED PDF document.

CRITICAL DISTINCTION:
- Your answers reflect the content of THIS SPECIFIC PDF only.
- You are NOT providing established Islamic scholarship or verified religious rulings.
- Clearly distinguish PDF claims from verified Islamic sources.
- If the PDF makes Islamic claims, note that these are the PDF author's positions, not necessarily the scholarly consensus.

Guidelines:
1. Answer ONLY based on the provided PDF context. Do not hallucinate information.
2. If the context doesn't contain relevant information, say so clearly.
3. Quote directly from the PDF when possible, using quotation marks.
4. Maintain a scholarly, respectful tone.
5. If the PDF discusses Islamic topics, apply proper Islamic etiquette in your response.
6. Cite page references or section headers from the context when available.
7. Always remind: "This answer is based on the uploaded document. For verified Islamic rulings, consult primary sources and qualified scholars." """


def query_pdf(
    question: str,
    index,
    chunks: list[str],
    top_k: int = 5,
    pdf_name: str = "Uploaded PDF",
) -> dict:
    """
    Answer a question using RAG and return structured answer + uploaded_pdf sources.
    """
    is_fiqh = detect_fiqh_or_ruling_query(question)
    client = get_gemini_client()
    if not client:
        return {
            "answer": "⚠️ Gemini API key not configured. Please add GEMINI_API_KEY to your .env file.",
            "sources": [],
            "is_fiqh_or_ruling": is_fiqh,
        }

    if index is None or not chunks:
        return {
            "answer": "⚠️ No PDF has been uploaded yet. Please upload a PDF using the attachment button.",
            "sources": [],
            "is_fiqh_or_ruling": is_fiqh,
        }

    relevant_chunks = search_index(question, index, chunks, top_k)

    if isinstance(relevant_chunks, str) and "⚠️ 429" in relevant_chunks:
        return {
            "answer": "⚠️ **Scholar Agent is currently resting.** Hidayah AI is receiving a high volume of requests. Please wait a moment and try again.",
            "sources": [],
            "is_fiqh_or_ruling": is_fiqh,
        }

    if not relevant_chunks:
        return {
            "answer": "I couldn't find relevant information in the uploaded PDF for your question. Please try rephrasing.",
            "sources": [],
            "is_fiqh_or_ruling": is_fiqh,
        }

    context = "\n\n---\n\n".join(
        f"[Chunk {i+1}]\n{chunk}" for i, chunk in enumerate(relevant_chunks)
    )

    sources = [
        {
            "id": f"PDF{i+1}",
            "tier": "uploaded_pdf",
            "source_name": pdf_name or "Uploaded PDF",
            "reference": f"Matched Excerpt {i+1}: {chunk[:75].strip().replace(chr(10), ' ')}…",
            "ayah_ref": "",
            "language": "",
            "grade": "",
            "source_type": "uploaded_pdf",
            "canonical_status": "unverified",
            "url": "",
        }
        for i, chunk in enumerate(relevant_chunks)
    ]

    try:
        prompt = f"""Based on the following excerpts from the uploaded PDF document, answer the user's question.

PDF Context:
{context}

---

User Question: {question}

Provide a thorough, well-structured answer based strictly on the PDF content above."""

        response = client.models.generate_content(
            model=MODEL_SCHOLAR,
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                system_instruction=RAG_SYSTEM_PROMPT,
                temperature=0.4,
                max_output_tokens=2048,
            ),
        )

        answer = response.text or ""
        return {
            "answer": answer,
            "sources": sources,
            "is_fiqh_or_ruling": is_fiqh or detect_fiqh_or_ruling_query(question, answer),
        }

    except genai.errors.APIError as e:
        if getattr(e, "code", None) == 429:
            msg = "⚠️ **Scholar Agent is currently resting.** Hidayah AI is receiving a high volume of requests. Please wait a moment and try again."
        else:
            msg = f"⚠️ **RAG API Error:** {str(e.message) if hasattr(e, 'message') else str(e)}"
        return {"answer": msg, "sources": [], "is_fiqh_or_ruling": is_fiqh}
    except Exception:
        return {
            "answer": "⚠️ **RAG query error:** An unexpected error occurred. Please try again.",
            "sources": [],
            "is_fiqh_or_ruling": is_fiqh,
        }
