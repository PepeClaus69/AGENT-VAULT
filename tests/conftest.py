import hashlib
import json
import pytest

@pytest.fixture
def package(tmp_path):
    root = tmp_path / "sample"
    root.mkdir()
    (root / "SKILL.md").write_text("# Sample\nThis is inert instructional text.\n", encoding="utf-8")
    digest = hashlib.sha256((root / "SKILL.md").read_bytes()).hexdigest()
    manifest = {
        "schema_version": 1, "id": "sample-skill", "version": "1.0.0", "name": "Sample Skill",
        "description": "A test package.", "license": "MIT", "authors": ["Test Author"],
        "provenance": {"origin": "test", "source_url": None, "retrieved_at": None, "revision": None},
        "compatibility": {"agent_vault": ">=0.1.0"}, "capabilities": ["read_workspace"],
        "dependencies": [], "conflicts": [], "files": {"SKILL.md": digest},
    }
    (root / "agent-skill.json").write_text(json.dumps(manifest), encoding="utf-8")
    return root
