"""Vector store management for RAG."""

import logging
from pathlib import Path
import shutil

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

logger = logging.getLogger(__name__)

VECTORSTORE_DIR = ".vectorstore"


def create_vectorstore(
        documents: list[Document],
        embeddings: Embeddings,
        persist_directory: str | None = None,
) -> Chroma:
    """Create and populate vector store."""
    persist_dir = persist_directory or VECTORSTORE_DIR

    logger.info("Creating vector store with %d documents", len(documents))
    persist_path = Path(persist_dir)
    if persist_path.exists():
        logger.info("Removing existing vector store at %s", persist_dir)
        shutil.rmtree(persist_path)

    vectorstore = Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        persist_directory=persist_dir,
    )

    logger.info("Vector store created at %s", persist_dir)
    return vectorstore


def load_vectorstore(
        embeddings: Embeddings,
        persist_directory: str | None = None,
) -> Chroma | None:
    """Load existing vector store."""
    persist_dir = persist_directory or VECTORSTORE_DIR

    if not Path(persist_dir).exists():
        logger.warning("Vector store not found at %s", persist_dir)
        return None

    logger.info("Loading vector store from %s", persist_dir)
    return Chroma(
        persist_directory=persist_dir,
        embedding_function=embeddings,
    )
