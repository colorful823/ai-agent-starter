"""Skills system tests for SKILL.md save and reuse flows."""

import tempfile
import unittest
from pathlib import Path

from devmate.skills.store import SkillStore


def _fixture_skill_md() -> str:
    fixture_path = (
        Path(__file__).parent
        / "skills"
        / "anthropic_fastapi_endpoint_skill"
        / "SKILL.md"
    )
    return fixture_path.read_text(encoding="utf-8")


class SkillsSystemTests(unittest.TestCase):
    """Skills save/reuse behavior tests using SKILL.md structure."""

    def test_save_skill_creates_skill_md_layout(self) -> None:
        """Validate save_skill writes official directory + SKILL.md."""
        with tempfile.TemporaryDirectory() as temp_dir:
            store = SkillStore(skills_dir=temp_dir)
            record = store.save_skill(
                name="anthropic_fastapi_endpoint_skill",
                description="Build FastAPI endpoint with internal patterns.",
                instructions="Use APIRouter and strict request/response models.",
                example_input="Create POST /users endpoint.",
                example_output="Endpoint with validation and error handling.",
                tags=["fastapi", "api"],
            )

            self.assertTrue(record.path.exists())
            self.assertEqual(record.path.name, "SKILL.md")
            self.assertEqual(record.path.parent.name, "anthropic-fastapi-endpoint-skill")

    def test_load_skill_returns_fixture_content(self) -> None:
        """Validate skill loading from anthropics/skills-style fixture."""
        with tempfile.TemporaryDirectory() as temp_dir:
            store = SkillStore(skills_dir=temp_dir)
            skill_dir = Path(temp_dir) / "anthropic_fastapi_endpoint_skill"
            skill_dir.mkdir(parents=True, exist_ok=True)
            skill_path = skill_dir / "SKILL.md"
            skill_path.write_text(_fixture_skill_md(), encoding="utf-8")

            loaded = store.load_skill("anthropic_fastapi_endpoint_skill")
            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertIn("Build a FastAPI endpoint", loaded.content)
            self.assertEqual(loaded.name, "anthropic_fastapi_endpoint_skill")


if __name__ == "__main__":
    unittest.main()
