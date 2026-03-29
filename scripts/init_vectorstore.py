"""Initialize the vector store with documents."""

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
from devmate.rag.ingestion import load_documents, split_documents
from devmate.rag.vectorstore import create_vectorstore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


def main() -> None:
    """Initialize vector store."""
    logger.info("Loading configuration...")
    config = load_config()
    _configure_no_proxy_for_local_embeddings(config.model.embedding_base_url)

    logger.info("Initializing embeddings...")
    embeddings = init_embeddings(config)

    logger.info("Loading documents...")
    documents = load_documents("docs")

    if not documents:
        logger.error("No documents found!")
        sys.exit(1)

    logger.info("Splitting documents...")
    chunks = split_documents(documents)
    logger.info("Prepared %d chunks for indexing.", len(chunks))

    logger.info("Creating vector store...")
    create_vectorstore(chunks, embeddings)

    logger.info("Vector store initialized successfully!")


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