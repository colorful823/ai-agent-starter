"""LLM client initialization."""

import os
from urllib.parse import urlparse

from langchain_core.embeddings import Embeddings
from langchain_ollama import OllamaEmbeddings
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from devmate.config import AppConfig


def init_llm(config: AppConfig) -> ChatOpenAI:
    """Initialize LLM client from configuration."""
    return ChatOpenAI(
        base_url=config.model.ai_base_url,
        api_key=config.model.api_key,
        model=config.model.model_name,
    )


def init_embeddings(config: AppConfig) -> Embeddings:
    """Initialize embeddings client from configuration.

    Uses Ollama embeddings when config points to local Ollama,
    otherwise defaults to OpenAI-compatible embeddings client.
    """
    base_url = config.model.embedding_base_url
    host = (urlparse(base_url).hostname or "").lower()

    if host in {"localhost", "127.0.0.1"} and "11434" in base_url:
        ollama_base_url = _normalize_ollama_base_url(base_url)
        return OllamaEmbeddings(
            base_url=ollama_base_url,
            model=config.model.embedding_model_name,
        )

    return OpenAIEmbeddings(
        base_url=base_url,
        api_key=config.model.embedding_api_key,
        model=config.model.embedding_model_name,
    )


def setup_langsmith(config: AppConfig) -> None:
    """Configure LangSmith tracing."""
    tracing_value = str(config.langsmith.langchain_tracing_v2).lower()
    api_key = config.langsmith.langchain_api_key
    project = config.langsmith.langchain_project

    os.environ["LANGCHAIN_TRACING_V2"] = tracing_value
    os.environ["LANGCHAIN_API_KEY"] = api_key
    os.environ["LANGCHAIN_PROJECT"] = project

    # New namespace supported by modern LangSmith tooling.
    os.environ["LANGSMITH_TRACING"] = tracing_value
    os.environ["LANGSMITH_API_KEY"] = api_key
    os.environ["LANGSMITH_PROJECT"] = project

    if config.langsmith.workspace_id:
        os.environ["LANGCHAIN_WORKSPACE_ID"] = config.langsmith.workspace_id
        os.environ["LANGSMITH_WORKSPACE_ID"] = config.langsmith.workspace_id


def _normalize_ollama_base_url(base_url: str) -> str:
    """Normalize OpenAI-style Ollama URL to Ollama base URL."""
    return base_url[:-3] if base_url.endswith("/v1") else base_url