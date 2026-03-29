"""Run one prompt to force Phase-4 full-chain LangSmith trace."""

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


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )


async def _run() -> None:
    config = load_config()
    setup_langsmith(config)

    embeddings = init_embeddings(config)
    vectorstore = load_vectorstore(embeddings)
    if vectorstore:
        set_vectorstore(vectorstore)
    else:
        logger.warning("No vectorstore detected. Run `devmate index` first.")

    mcp_client: DevMateMCPClient | None = None
    try:
        mcp_client = DevMateMCPClient(server_url=config.search.mcp_server_url)
        await mcp_client.connect()
        logger.info("MCP connected for trace verification")
    except Exception as exc:  # pragma: no cover - network dependent
        logger.warning("MCP unavailable for verification run: %s", exc)
        mcp_client = None

    agent = DevMateAgent(config, mcp_client=mcp_client)
    thread_id = "phase4-trace-check"
    prompt = (
        "Please execute this exact workflow:\n"
        "1) call search_web with query 'fastapi latest best practices' ;\n"
        "2) call search_knowledge_base with query 'fastapi service guidelines' ;\n"
        "3) call list_skills, then if any relevant skill exists call load_skill ;\n"
        "4) provide a concise implementation plan and save one reusable pattern "
        "using save_skill."
    )

    response = await agent.chat(prompt, thread_id=thread_id)
    logger.info("Agent response for verification:\n%s", response)

    if mcp_client:
        await mcp_client.disconnect()


def main() -> None:
    _setup_logging()
    asyncio.run(_run())


if __name__ == "__main__":
    main()
