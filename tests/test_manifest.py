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
