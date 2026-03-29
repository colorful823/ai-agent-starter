"""Retrieval tools for RAG."""

import logging
from pathlib import Path

from langchain_core.tools import tool
from langchain_chroma import Chroma

logger = logging.getLogger(__name__)

_vectorstore: Chroma | None = None


def set_vectorstore(vs: Chroma) -> None:
    """Set the global vectorstore instance."""
    global _vectorstore
    _vectorstore = vs


@tool
def search_knowledge_base(query: str) -> str:
    """Search the internal knowledge base for relevant documentation.

    Args:
        query: The search query to find relevant documents.

    Returns:
        Relevant document excerpts from the knowledge base.
    """
    if _vectorstore is None:
        logger.warning("search_knowledge_base called before vectorstore setup")
        return "Knowledge base not initialized."

    logger.info("Searching knowledge base for: %s", query)

    try:
        results = _vectorstore.similarity_search(query, k=3)
    except Exception as exc:  # pragma: no cover - storage/network dependent
        logger.exception("Knowledge base search failed")
        fallback = _fallback_docs_result(query)
        if fallback:
            logger.warning(
                "Using docs-directory fallback for knowledge base query after error: %s",
                exc,
            )
            return fallback
        return f"[Error: knowledge base search failed: {exc}]"

    if not results:
        return "No relevant documents found."

    logger.info("Knowledge base returned %d chunks", len(results))
    formatted = []
    for doc in results:
        source = doc.metadata.get("source", "Unknown")
        formatted.append(f"**Source: {source}**\n{doc.page_content}")

    return "\n\n---\n\n".join(formatted)


def _fallback_docs_result(query: str) -> str:
    """Fallback retrieval using local markdown docs when vector search fails."""
    docs_dir = Path("docs")
    if not docs_dir.exists():
        return ""

    query_tokens = [token.strip().lower() for token in query.split() if token.strip()]
    markdown_files = sorted(docs_dir.glob("*.md"))
    matches: list[str] = []

    for path in markdown_files:
        try:
            content = path.read_text(encoding="utf-8")
        except Exception:  # pragma: no cover - filesystem dependent
            logger.exception("Failed reading fallback doc: %s", path)
            continue

        content_lower = content.lower()
        if query_tokens and not any(token in content_lower for token in query_tokens):
            continue
        snippet = content[:1200].strip()
        matches.append(f"**Source: {path.as_posix()}**\n{snippet}")

    if not matches:
        for path in markdown_files[:3]:
            try:
                content = path.read_text(encoding="utf-8")
            except Exception:  # pragma: no cover - filesystem dependent
                logger.exception("Failed reading fallback doc: %s", path)
                continue
            snippet = content[:1200].strip()
            matches.append(f"**Source: {path.as_posix()}**\n{snippet}")

    if not matches:
        return ""

    return "\n\n---\n\n".join(matches[:3])
