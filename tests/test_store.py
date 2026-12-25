import json
import pytest
from agent_vault.errors import VaultError
from agent_vault.store import init_vault, install, list_installed, verify, export_package, uninstall

def test_install_verify_export_uninstall(package,tmp_path):
    vault=init_vault(tmp_path/"vault")
    m=install(package,vault)
    assert m["id"]=="sample-skill"
    assert list_installed(vault)[0]["id"]=="sample-skill"
    assert verify(vault)==["sample-skill"]
    out=tmp_path/"exported"
    export_package(vault,"sample-skill",out)
    assert (out/"SKILL.md").exists()
    uninstall(vault,"sample-skill")
    assert list_installed(vault)==[]

def test_hash_mismatch_blocks_install(package,tmp_path):
    (package/"SKILL.md").write_text("tampered",encoding="utf-8")
    with pytest.raises(VaultError,match="mismatch"):
        install(package,tmp_path/"vault")
    assert not (tmp_path/"vault"/"vault.json").exists() or list_installed(tmp_path/"vault")==[]

def test_existing_version_not_overwritten(package,tmp_path):
    vault=tmp_path/"vault"; install(package,vault)
    with pytest.raises(VaultError,match="already installed"): install(package,vault)

def test_uninstall_refuses_required_package(package,tmp_path):
    vault=tmp_path/"vault"; install(package,vault)
    dependent=tmp_path/"dependent"; dependent.mkdir()
    import hashlib
    skill=b"# dependent\\n"
    (dependent/"SKILL.md").write_bytes(skill)
    data=json.loads((package/"agent-skill.json").read_text())
    data.update({"id":"dependent-skill","dependencies":[{"id":"sample-skill","version":"1.0.0"}],"files":{"SKILL.md":hashlib.sha256(skill).hexdigest()}})
    (dependent/"agent-skill.json").write_text(json.dumps(data))
    install(dependent,vault)
    with pytest.raises(VaultError,match="required by"): uninstall(vault,"sample-skill")
