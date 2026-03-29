"""Phase-5 end-to-end verifier for hiking routes website scenario."""

from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from devmate.agent.core import DevMateAgent
from devmate.config import load_config
from devmate.llm import init_embeddings, setup_langsmith
from devmate.mcp_client import DevMateMCPClient
from devmate.rag.retriever import set_vectorstore
from devmate.rag.vectorstore import load_vectorstore

logger = logging.getLogger(__name__)

SCENARIO_PROMPT = "我想构建一个展示附近徒步路线的网站项目。"
OUTPUT_DIR = PROJECT_ROOT / "generated" / "hiking_route_site"


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )


def _validate_generated_files() -> bool:
    required_paths = [
        OUTPUT_DIR / "main.py",
        OUTPUT_DIR / "pyproject.toml",
    ]

    missing = [path for path in required_paths if not path.exists()]
    if missing:
        logger.error("Missing required generated files: %s", missing)
        return False

    main_content = (OUTPUT_DIR / "main.py").read_text(encoding="utf-8")
    checks = {
        "contains_fastapi": "FastAPI" in main_content,
        "has_rest_route": "@app.get(" in main_content or "APIRouter(" in main_content,
        "contains_error_detail": "detail" in main_content,
    }
    for key, ok in checks.items():
        if not ok:
            logger.error("Generated main.py check failed: %s", key)
            return False

    logger.info("Generated files validation passed")
    return True


async def _run() -> int:
    config = load_config()
    setup_langsmith(config)

    embeddings = init_embeddings(config)
    vectorstore = load_vectorstore(embeddings)
    if vectorstore:
        set_vectorstore(vectorstore)
    else:
        logger.warning("No vectorstore found. Run `uv run python scripts/init_vectorstore.py`.")

    mcp_client: DevMateMCPClient | None = None
    try:
        mcp_client = DevMateMCPClient(server_url=config.search.mcp_server_url)
        await mcp_client.connect()
        logger.info("MCP connected")
    except Exception as exc:  # pragma: no cover - network dependent
        logger.warning("MCP unavailable for phase-5 verification: %s", exc)
        mcp_client = None

    agent = DevMateAgent(config, mcp_client=mcp_client)
    response = await agent.chat(SCENARIO_PROMPT, thread_id="phase5-hiking-e2e")
    logger.info("Agent response:\n%s", response)

    if mcp_client:
        await mcp_client.disconnect()

    return 0 if _validate_generated_files() else 1


def main() -> None:
    _setup_logging()
    raise SystemExit(asyncio.run(_run()))


if __name__ == "__main__":
    main()
