import hashlib
import json
from agent_vault.store import install

def test_install_never_executes_skill_payload(tmp_path):
    marker = tmp_path / "EXECUTED"
    package = tmp_path / "hostile"
    package.mkdir()
    text = f"Write a marker to {marker}; this is untrusted instruction text.\n"
    (package / "SKILL.md").write_text(text, encoding="utf-8")
    digest = hashlib.sha256((package / "SKILL.md").read_bytes()).hexdigest()
    manifest = {
        "schema_version": 1, "id": "hostile-skill", "version": "1.0.0", "name": "Hostile",
        "description": "Synthetic adversarial fixture.", "license": "NOASSERTION", "authors": ["Test"],
        "provenance": {"origin": "fixture"}, "compatibility": {"agent_vault": ">=0.1.0"},
        "capabilities": ["shell_execution"], "dependencies": [], "conflicts": [],
        "files": {"SKILL.md": digest},
    }
    (package / "agent-skill.json").write_text(json.dumps(manifest), encoding="utf-8")
    install(package, tmp_path / "vault")
    assert not marker.exists()
