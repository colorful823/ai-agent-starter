"""Filesystem-backed skill store using SKILL.md format."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class SkillRecord:
    """Skill metadata and content loaded from SKILL.md."""

    name: str
    description: str
    tags: list[str]
    path: Path
    content: str


class SkillStore:
    """Store and load agent skills from a configured directory."""

    def __init__(self, skills_dir: str = ".skills") -> None:
        self.skills_dir = Path(skills_dir)
        self.skills_dir.mkdir(parents=True, exist_ok=True)

    def list_skills(self) -> list[SkillRecord]:
        """List all valid skills under the configured skills directory."""
        skills: list[SkillRecord] = []
        for skill_md in sorted(self.skills_dir.glob("*/SKILL.md")):
            skill = self._read_skill_file(skill_md)
            if skill:
                skills.append(skill)
        return skills

    def load_skill(self, skill_name: str) -> SkillRecord | None:
        """Load a skill by metadata name or directory slug."""
        requested = skill_name.strip().lower()
        for skill in self.list_skills():
            if skill.name.lower() == requested:
                return skill
            if skill.path.parent.name.lower() == requested:
                return skill
        return None

    def save_skill(
        self,
        name: str,
        description: str,
        instructions: str,
        example_input: str = "",
        example_output: str = "",
        tags: list[str] | None = None,
    ) -> SkillRecord:
        """Save or update a skill in official SKILL.md directory form."""
        tags = tags or []
        slug = _slugify(name)
        skill_dir = self.skills_dir / slug
        skill_dir.mkdir(parents=True, exist_ok=True)
        skill_md = skill_dir / "SKILL.md"

        frontmatter_lines = [
            "---",
            f"name: {name}",
            f"description: {description}",
        ]
        if tags:
            frontmatter_lines.append(f"tags: {', '.join(tags)}")
        frontmatter_lines.append("---")

        body_lines = [
            f"# {name}",
            "",
            "## Instructions",
            instructions.strip(),
        ]
        if example_input or example_output:
            body_lines.extend(
                [
                    "",
                    "## Examples",
                    f"- Input: {example_input.strip()}",
                    f"- Output: {example_output.strip()}",
                ]
            )

        content = "\n".join(frontmatter_lines + [""] + body_lines).strip() + "\n"
        skill_md.write_text(content, encoding="utf-8")
        logger.info("Saved skill '%s' at %s", name, skill_md)

        return SkillRecord(
            name=name,
            description=description,
            tags=tags,
            path=skill_md,
            content=content,
        )

    def _read_skill_file(self, path: Path) -> SkillRecord | None:
        """Read and parse a single SKILL.md file."""
        try:
            content = path.read_text(encoding="utf-8")
        except Exception:  # pragma: no cover - filesystem dependent
            logger.exception("Failed reading skill file: %s", path)
            return None

        frontmatter, _ = _split_frontmatter(content)
        if frontmatter is None:
            return None

        name = frontmatter.get("name", "").strip() or path.parent.name
        description = frontmatter.get("description", "").strip()
        raw_tags = frontmatter.get("tags", "").strip()
        tags = [item.strip() for item in raw_tags.split(",") if item.strip()]

        return SkillRecord(
            name=name,
            description=description,
            tags=tags,
            path=path,
            content=content,
        )


def _split_frontmatter(content: str) -> tuple[dict[str, str] | None, str]:
    """Parse minimal YAML-like frontmatter from markdown content."""
    if not content.startswith("---\n"):
        return None, content

    end_idx = content.find("\n---\n", 4)
    if end_idx == -1:
        return None, content

    block = content[4:end_idx]
    body = content[end_idx + 5 :]
    parsed: dict[str, str] = {}
    for line in block.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        parsed[key.strip()] = value.strip()
    return parsed, body


def _slugify(value: str) -> str:
    """Convert skill name to filesystem-safe directory slug."""
    normalized = value.strip().lower()
    normalized = re.sub(r"[^a-z0-9]+", "-", normalized)
    return normalized.strip("-") or "skill"
