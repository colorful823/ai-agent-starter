"""Agent tools definition."""

import logging
import subprocess
from pathlib import Path

from langchain_core.tools import tool

from devmate.mcp_client import DevMateMCPClient
from devmate.skills.store import SkillStore

logger = logging.getLogger(__name__)

_skills_store: SkillStore | None = None
_mcp_client: DevMateMCPClient | None = None


def set_skills_store(store: SkillStore) -> None:
    """Set the global skills store instance."""
    global _skills_store
    _skills_store = store


def set_mcp_client(client: DevMateMCPClient | None) -> None:
    """Set the global MCP client instance for search_web tool."""
    global _mcp_client
    _mcp_client = client


@tool
def execute_shell_command(command: str, working_dir: str = ".") -> str:
    """Execute a shell command and return the output.

    Args:
        command: The shell command to execute.
        working_dir: The working directory for the command.

    Returns:
        The command output (stdout and stderr).
    """
    logger.info("Executing command: %s in %s", command, working_dir)

    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=working_dir,
            capture_output=True,
            text=True,
            timeout=60,
        )

        output = result.stdout
        if result.stderr:
            output += f"\n[STDERR]\n{result.stderr}"

        if result.returncode != 0:
            output += f"\n[Exit code: {result.returncode}]"

        return output or "[No output]"

    except subprocess.TimeoutExpired:
        return "[Error: Command timed out after 60 seconds]"
    except Exception as e:
        return f"[Error: {e}]"


@tool
def read_file(file_path: str) -> str:
    """Read the contents of a file.

    Args:
        file_path: Path to the file to read.

    Returns:
        The file contents or an error message.
    """
    path = Path(file_path)

    if not path.exists():
        return f"[Error: File not found: {file_path}]"

    if not path.is_file():
        return f"[Error: Not a file: {file_path}]"

    try:
        content = path.read_text(encoding="utf-8")
        return content
    except Exception as e:
        return f"[Error reading file: {e}]"


@tool
def write_file(file_path: str, content: str) -> str:
    """Write content to a file.

    Args:
        file_path: Path to the file to write.
        content: Content to write to the file.

    Returns:
        Success message or error.
    """
    path = Path(file_path)

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return f"Successfully wrote {len(content)} characters to {file_path}"
    except Exception as e:
        return f"[Error writing file: {e}]"


@tool
def list_directory(dir_path: str = ".", pattern: str = "*") -> str:
    """List contents of a directory.

    Args:
        dir_path: Path to the directory.
        pattern: Glob pattern to filter files.

    Returns:
        Directory listing or error message.
    """
    path = Path(dir_path)

    if not path.exists():
        return f"[Error: Directory not found: {dir_path}]"

    if not path.is_dir():
        return f"[Error: Not a directory: {dir_path}]"

    try:
        items = sorted(path.glob(pattern))
        result = []
        for item in items[:100]:  # Limit to 100 items
            prefix = "[DIR]" if item.is_dir() else "[FILE]"
            result.append(f"{prefix} {item.name}")

        if len(items) > 100:
            result.append(f"... and {len(items) - 100} more items")

        return "\n".join(result) or "[Empty directory]"
    except Exception as e:
        return f"[Error listing directory: {e}]"


@tool
async def search_web(query: str, max_results: int = 5) -> str:
    """Search the web via MCP remote tool (streamable HTTP).

    Args:
        query: Search query text.
        max_results: Maximum result items.

    Returns:
        Search results text or a detailed error message.
    """
    if _mcp_client is None:
        logger.warning("search_web called while MCP client is not initialized")
        return "[Error: MCP client not initialized]"

    try:
        logger.info("Calling MCP search_web with query='%s'", query)
        result = await _mcp_client.search_web(query=query, max_results=max_results)
        logger.info("search_web returned %d characters", len(result))
        return result
    except Exception as exc:  # pragma: no cover - network dependent
        logger.exception("search_web tool call failed")
        return f"[Error: search_web failed: {exc}]"


@tool
def save_skill(
    name: str,
    description: str,
    instructions: str,
    example_input: str = "",
    example_output: str = "",
    tags: str = "",
) -> str:
    """Save a reusable task pattern as a SKILL.md entry.

    Args:
        name: Skill name.
        description: What this skill does.
        instructions: Reusable steps and constraints for this pattern.
        example_input: Optional example task input.
        example_output: Optional example expected output.
        tags: Optional comma-separated tags.

    Returns:
        Confirmation message.
    """
    if _skills_store is None:
        return "[Error: Skills store not initialized]"

    tag_items = [t.strip() for t in tags.split(",") if t.strip()]
    record = _skills_store.save_skill(
        name=name,
        description=description,
        instructions=instructions,
        example_input=example_input,
        example_output=example_output,
        tags=tag_items,
    )
    return (
        f"Skill '{record.name}' saved successfully at "
        f"{record.path.parent.as_posix()}"
    )


@tool
def list_skills(tag: str = "") -> str:
    """List available skills stored as SKILL.md entries.

    Args:
        tag: Optional tag filter.

    Returns:
        Skills list for agent selection.
    """
    if _skills_store is None:
        return "[Error: Skills store not initialized]"

    skills = _skills_store.list_skills()
    if tag:
        tag_lower = tag.lower()
        skills = [
            skill
            for skill in skills
            if any(current.lower() == tag_lower for current in skill.tags)
        ]

    if not skills:
        return "No skills found."

    lines = []
    for skill in skills:
        tags_str = f" [{', '.join(skill.tags)}]" if skill.tags else ""
        lines.append(f"- {skill.name}{tags_str}: {skill.description}")
    return "\n".join(lines)


@tool
def load_skill(name: str) -> str:
    """Load a specific skill's SKILL.md content for direct reuse.

    Args:
        name: Skill name or skill directory slug.

    Returns:
        Skill markdown content or error.
    """
    if _skills_store is None:
        return "[Error: Skills store not initialized]"

    skill = _skills_store.load_skill(name)
    if not skill:
        return f"[Error: Skill '{name}' not found]"

    logger.info("Loaded skill '%s' from %s", skill.name, skill.path)
    return skill.content
