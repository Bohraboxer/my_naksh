"""ReAct agent tools: vector_search with metadata-first filter, then content similarity."""
from langchain_core.tools import tool
from langchain_core.documents import Document

from app.config import DEFAULT_COLLECTION_NAME, SIMILARITY_SCORE_THRESHOLD
from app.vectorstore import get_vectorstore
from app.search_filter import build_metadata_filter, infer_sources_from_query
from app.logger import logger


def _apply_score_threshold(scored: list[tuple[Document, float]], threshold: float | None) -> list[tuple[Document, float]]:
    """Keep only (doc, score) where score <= threshold (Chroma L2: lower = more similar)."""
    if threshold is None:
        return scored
    filtered = [(doc, s) for doc, s in scored if s <= threshold]
    if len(filtered) < len(scored):
        logger.info("vector_search: similarity threshold %.4f applied, kept %s of %s chunks", threshold, len(filtered), len(scored))
    return filtered


def _similarity_search_single_with_threshold(vs, query: str, top_k: int, filter: dict | None) -> list[Document]:
    """Single-source or no-filter search; apply score threshold if set."""
    pairs = vs.similarity_search_with_score(query, k=top_k * 2, filter=filter)  # fetch extra in case threshold drops some
    scored = _apply_score_threshold(pairs, SIMILARITY_SCORE_THRESHOLD)
    scored.sort(key=lambda x: x[1])
    return [doc for doc, _ in scored[:top_k]]


def _similarity_search_multi_source(vs, query: str, top_k: int, sources: list[str]) -> list[Document]:
    """Retrieve from each source separately, then merge by score so each source is represented (e.g. career + zodiac)."""
    per_source_k = max(1, (top_k + len(sources) - 1) // len(sources))
    seen_content: set[str] = set()
    scored: list[tuple[Document, float]] = []
    for source in sources:
        try:
            pairs = vs.similarity_search_with_score(query, k=per_source_k, filter={"source": source})
            for doc, score in pairs:
                content = (doc.page_content or "").strip()
                if content and content not in seen_content:
                    seen_content.add(content)
                    scored.append((doc, score))
        except Exception as e:
            logger.warning("vector_search: per-source search failed for source=%s: %s", source, e)
    scored = _apply_score_threshold(scored, SIMILARITY_SCORE_THRESHOLD)
    # Chroma L2: lower score = more similar; sort ascending and take top_k
    scored.sort(key=lambda x: x[1])
    return [doc for doc, _ in scored[:top_k]]


@tool
def vector_search(query: str, top_k: int = 5) -> str:
    """Search the astrology knowledge base. Use for: zodiac signs (Aries, Taurus, etc.), planetary impacts (Sun, Moon, Venus, etc.), career guidance, love guidance, spiritual guidance, nakshatras. E.g. 'career + Aries', 'Venus love', 'spiritual path Taurus'.
    Args:
        query: Search query (e.g. zodiac name, planet name, life area).
        top_k: Max results (default 5).
    """
    if not (query or "").strip():
        return "Please provide a non-empty search query."
    try:
        q = query.strip()
        logger.info("vector_search: query=%r, top_k=%s", q[:80] + "..." if len(q) > 80 else q, top_k)
        # 1) Metadata filter first: restrict to relevant sources (e.g. career + Aries -> career_guidance.txt + zodiac_traits.json)
        metadata_filter = build_metadata_filter(q)
        vs = get_vectorstore(DEFAULT_COLLECTION_NAME)
        if metadata_filter:
            sources = infer_sources_from_query(q)
            logger.info("vector_search: metadata filter applied → sources=%s", sorted(sources))
            # When multiple sources, retrieve per source then merge by score so we get chunks from each (e.g. career + zodiac)
            if len(sources) > 1:
                docs = _similarity_search_multi_source(vs, q, top_k, sorted(sources))
            else:
                docs = _similarity_search_single_with_threshold(vs, q, top_k, metadata_filter)
        else:
            logger.info("vector_search: no metadata filter (no matching keywords); searching all chunks")
            docs = _similarity_search_single_with_threshold(vs, q, top_k, None)
        if not docs:
            logger.info("vector_search: no docs found for query")
            return "No relevant documents found."
        logger.info("vector_search: found %s doc(s)", len(docs))
        for i, d in enumerate(docs, 1):
            meta = getattr(d, "metadata", None) or {}
            source = meta.get("source", "—")
            type_ = meta.get("type", "—")
            key = meta.get("key", "—")
            preview = (d.page_content or "")[:100]
            if len(d.page_content or "") > 100:
                preview += "..."
            logger.info(
                "vector_search: selected chunk %s/%s | source=%s type=%s key=%s | content_preview=%r",
                i, len(docs), source, type_, key, preview,
            )
        return "\n\n".join(d.page_content for d in docs)
    except Exception as e:
        logger.warning("vector_search failed: %s", e)
        return "The knowledge base search is temporarily unavailable. Answer from your general knowledge if possible."


TOOLS = [vector_search]
