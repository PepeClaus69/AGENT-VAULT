import json
import pytest
from agent_vault.errors import VaultError
from agent_vault.manifest import load_manifest

def test_valid_manifest(package):
    assert load_manifest(package/"agent-skill.json")["id"]=="sample-skill"

def test_duplicate_json_keys_rejected(package):
    p=package/"agent-skill.json"
    p.write_text('{"schema_version":1,"schema_version":1}',encoding="utf-8")
    with pytest.raises(VaultError,match="Duplicate"): load_manifest(p)

def test_unknown_manifest_key_rejected(package):
    p=package/"agent-skill.json"; data=json.loads(p.read_text()); data["surprise"]=True
    p.write_text(json.dumps(data),encoding="utf-8")
    with pytest.raises(VaultError,match="Unknown"): load_manifest(p)

def test_invalid_semver_rejected(package):
    p=package/"agent-skill.json"; data=json.loads(p.read_text()); data["version"]="latest"
    p.write_text(json.dumps(data),encoding="utf-8")
    with pytest.raises(VaultError,match="semantic"): load_manifest(p)


@pytest.mark.parametrize("version", ["01.0.0", "1.00.0", "1.0.0-", "1.0.0+build.", "1.0.0-01"])
def test_non_semver_versions_rejected(package, version):
    p = package / "agent-skill.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    data["version"] = version
    p.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(VaultError, match="semantic"):
        load_manifest(p)

@pytest.mark.parametrize("path", ["../escape", "/absolute", "folder//file", "folder/./file", "C:/windows", "CON.txt", "bad?.txt", "trailing."])
def test_nonportable_or_unsafe_paths_rejected(package, path):
    from agent_vault.manifest import safe_relpath
    with pytest.raises(VaultError):
        safe_relpath(path)


def test_invalid_dependency_constraint_rejected(package):
    p = package / "agent-skill.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    data["dependencies"] = [{"id": "other-skill", "version": ">=1.0.0"}]
    p.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(VaultError, match="version constraint"):
        load_manifest(p)

def test_self_dependency_rejected(package):
    p = package / "agent-skill.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    data["dependencies"] = [{"id": "sample-skill"}]
    p.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(VaultError, match="cannot declare itself"):
        load_manifest(p)


@pytest.mark.parametrize("path", [
    "/".join(["nested"] * 32 + ["SKILL.md"]),
    "x" * 241,
])
def test_excessive_path_depth_or_length_rejected(path):
    from agent_vault.manifest import safe_relpath
    with pytest.raises(VaultError, match="portability limits"):
        safe_relpath(path)
