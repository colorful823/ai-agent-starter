"""Verify RAG retrieval with a sample query."""

import logging
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from devmate.config import load_config
from devmate.llm import init_embeddings
from devmate.rag.retriever import search_knowledge_base, set_vectorstore
from devmate.rag.vectorstore import load_vectorstore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    """Verify that knowledge base retrieval returns expected content."""
    logger.info("Loading configuration...")
    config = load_config()
    _configure_no_proxy_for_local_embeddings(config.model.embedding_base_url)

    logger.info("Initializing embeddings from config...")
    embeddings = init_embeddings(config)

    logger.info("Loading vector store...")
    vectorstore = load_vectorstore(embeddings)
    if vectorstore is None:
        logger.error("Vector store is missing. Run scripts/init_vectorstore.py first.")
        sys.exit(1)

    set_vectorstore(vectorstore)

    query = "project guidelines"
    logger.info("Running retrieval query: %s", query)
    result = search_knowledge_base.invoke({"query": query})
    logger.info("Retrieval result:\n%s", result)

    if "guidelines" not in result.lower():
        logger.error("Validation failed: query result does not include expected guideline content.")
        sys.exit(1)

    logger.info("Validation passed.")


def _configure_no_proxy_for_local_embeddings(embedding_base_url: str) -> None:
    """Avoid routing localhost embedding traffic through a global proxy."""
    host = (urlparse(embedding_base_url).hostname or "").lower()
    if host not in {"localhost", "127.0.0.1"}:
        return

    no_proxy_items = {"localhost", "127.0.0.1"}
    existing = os.environ.get("NO_PROXY") or os.environ.get("no_proxy") or ""
    for item in existing.split(","):
        item = item.strip()
        if item:
            no_proxy_items.add(item)

    value = ",".join(sorted(no_proxy_items))
    os.environ["NO_PROXY"] = value
    os.environ["no_proxy"] = value


if __name__ == "__main__":
    main()
