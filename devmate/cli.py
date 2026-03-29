"""DevMate CLI application."""

import asyncio
import logging

import typer
from rich.console import Console
from rich.prompt import Prompt

from devmate.config import load_config
from devmate.llm import init_embeddings, setup_langsmith

app = typer.Typer(
    name="devmate",
    help="DevMate - Your AI Development Assistant",
    add_completion=False,
)
console = Console()
logger = logging.getLogger(__name__)


def _setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )


# chat command


@app.command()
def chat(
    message: str = typer.Argument(None, help="Single message (omit for interactive)"),
    thread: str = typer.Option("default", "-t", "--thread", help="Thread ID"),
    verbose: bool = typer.Option(False, "-v", "--verbose"),
    no_mcp: bool = typer.Option(False, "--no-mcp", help="Disable MCP"),
) -> None:
    """Chat with DevMate (interactive or single-shot)."""
    _setup_logging(verbose)

    try:
        config = load_config()
        setup_langsmith(config)
    except FileNotFoundError:
        logger.error(
            "config.toml not found. Copy config.example.toml and fill in your keys."
        )
        raise typer.Exit(1)

    from devmate.agent.core import DevMateAgent
    from devmate.mcp_client import DevMateMCPClient
    from devmate.rag.retriever import set_vectorstore
    from devmate.rag.vectorstore import load_vectorstore

    logger.info("Initializing DevMate...")

    embeddings = init_embeddings(config)
    vectorstore = load_vectorstore(embeddings)
    if vectorstore:
        set_vectorstore(vectorstore)
        logger.info("[OK] Knowledge base loaded")
    else:
        logger.warning("[WARN] No knowledge base (run `devmate index` first)")

    async def _run() -> None:
        mcp_client: DevMateMCPClient | None = None

        if not no_mcp:
            try:
                mcp_client = DevMateMCPClient(
                    server_url=config.search.mcp_server_url
                )
                await mcp_client.connect()
                logger.info("[OK] MCP connected")
            except Exception as exc:
                logger.exception("MCP connection failed")
                logger.warning("[WARN] MCP unavailable: %s", exc)

        agent = DevMateAgent(config, mcp_client=mcp_client)
        logger.info("[OK] Agent ready")

        try:
            if message:
                with console.status("[bold green]Thinking..."):
                    response = await agent.chat(message, thread)
                logger.info("DevMate: %s", response)
            else:
                logger.info("Welcome to DevMate! Type your message, or 'exit' to quit.")
                while True:
                    try:
                        user_input = Prompt.ask("\n[bold blue]You[/bold blue]")
                        if user_input.lower() in ("exit", "quit", "q"):
                            logger.info("Goodbye!")
                            break
                        if not user_input.strip():
                            continue
                        with console.status("[bold green]Thinking..."):
                            response = await agent.chat(user_input, thread)
                        logger.info("DevMate: %s", response)
                    except KeyboardInterrupt:
                        logger.info("Goodbye!")
                        break
        finally:
            if mcp_client:
                await mcp_client.disconnect()

    asyncio.run(_run())

@app.command()
def version() -> None:
    """Show CLI version."""
    _setup_logging(False)
    logger.info("DevMate CLI version: 0.1.0")


def main() -> None:
    """CLI entrypoint."""
    app()


if __name__ == "__main__":
    main()
