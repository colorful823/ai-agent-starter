"""Document ingestion for RAG."""

import logging
from pathlib import Path

from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

logger = logging.getLogger(__name__)


def load_documents(docs_dir: Path | str = "docs") -> list[Document]:
    """Load documents from directory."""
    docs_path = Path(docs_dir)
    if not docs_path.exists():
        logger.warning("Documents directory not found: %s", docs_path)
        return []

    loader = DirectoryLoader(
        str(docs_path),
        glob="**/*.md",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"},
    )

    documents = loader.load()
    logger.info("Loaded %d documents from %s", len(documents), docs_path)
    return documents


def split_documents(
        documents: list[Document],
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
) -> list[Document]:
    """Split documents into chunks."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n## ", "\n### ", "\n\n", "\n", " ", ""],
    )

    chunks = splitter.split_documents(documents)
    logger.info("Split into %d chunks", len(chunks))
    return chunks
