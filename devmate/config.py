"""Configuration management for DevMate."""

import tomllib
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class ModelConfig(BaseModel):
    """Model configuration."""

    ai_base_url: str
    api_key: str
    model_name: str
    embedding_model_name: str
    embedding_base_url: str
    embedding_api_key: str


class SearchConfig(BaseModel):
    """Search configuration."""

    tavily_api_key: str
    mcp_server_url: str = "http://localhost:3000/mcp"


class LangSmithConfig(BaseModel):
    """LangSmith configuration."""

    langchain_tracing_v2: bool = True
    langchain_api_key: str
    langchain_project: str = "devmate"
    workspace_id: str | None = None


class SkillsConfig(BaseModel):
    """Skills configuration."""

    skills_dir: str = ".skills"


class AgentConfig(BaseModel):
    """Agent execution configuration."""

    recursion_limit: int = 30
    model_retry_attempts: int = 2
    model_retry_backoff_seconds: float = 1.0


class AppConfig(BaseModel):
    """Application configuration."""

    model: ModelConfig
    search: SearchConfig
    langsmith: LangSmithConfig
    skills: SkillsConfig
    agent: AgentConfig = Field(default_factory=AgentConfig)


def load_config(config_path: Path | str = "config.toml") -> AppConfig:
    """Load configuration from TOML file."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")

    with open(path, "rb") as f:
        data = tomllib.load(f)

    return AppConfig(**data)
