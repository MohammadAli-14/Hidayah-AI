"""
Hidayah AI — FAISS Vector Store
Embeds text chunks in batches using Gemini embeddings and stores in a FAISS index.
"""

import numpy as np
from google import genai
from utils.config import MODEL_EMBEDDING, get_gemini_client
from utils.logger import get_logger

log = get_logger("vector_store")


def embed_texts(texts: list[str], task_type: str = "retrieval_document") -> np.ndarray | str | None:
    """Embed a list of text chunks in batches using Gemini embeddings."""
    client = get_gemini_client()
    if not client or not texts:
        return None

    try:
        embeddings = []
        batch_size = 100
        config = genai.types.EmbedContentConfig(task_type=task_type.upper())

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            result = client.models.embed_content(
                model=MODEL_EMBEDDING,
                contents=batch,
                config=config,
            )
            if result.embeddings:
                for emb in result.embeddings:
                    embeddings.append(emb.values)

        if not embeddings:
            return None

        return np.array(embeddings, dtype=np.float32)

    except genai.errors.APIError as e:
        if getattr(e, "code", None) == 429:
            return "⚠️ 429"
        log.error(f"Embedding API error: {e}")
        return None
    except Exception as e:
        log.error(f"Embedding error: {e}")
        return None


def build_index(chunks: list[str]):
    """Build a cosine-similarity FAISS index from text chunks."""
    if not chunks:
        return None, None

    embeddings = embed_texts(chunks, task_type="retrieval_document")
    if isinstance(embeddings, str) and "⚠️ 429" in embeddings:
        return "⚠️ 429", None
    if embeddings is None:
        return None, None

    try:
        import faiss

        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        norms[norms == 0] = 1
        normalized = embeddings / norms

        dimension = normalized.shape[1]
        index = faiss.IndexFlatIP(dimension)
        index.add(normalized)

        return index, embeddings

    except ImportError:
        log.error("FAISS not installed. Run: pip install faiss-cpu")
        return None, None
    except Exception as e:
        log.error(f"Index build error: {e}")
        return None, None


def search_index(query: str, index, chunks: list[str], top_k: int = 5) -> list[str] | str:
    """Search the FAISS index for chunks most similar to the query."""
    if index is None or not chunks:
        return []

    query_embedding = embed_texts([query], task_type="retrieval_query")
    if isinstance(query_embedding, str) and "⚠️ 429" in query_embedding:
        return "⚠️ 429"
    if query_embedding is None:
        return []

    try:
        norm = np.linalg.norm(query_embedding, axis=1, keepdims=True)
        if norm[0][0] == 0:
            return []
        query_normalized = query_embedding / norm

        _, indices = index.search(query_normalized, min(top_k, len(chunks)))
        return [chunks[idx] for idx in indices[0] if 0 <= idx < len(chunks)]

    except Exception as e:
        log.error(f"Search error: {e}")
        return []
