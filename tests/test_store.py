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


def test_inventory_rejects_path_traversal(tmp_path):
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "vault.json").write_text(json.dumps({
        "format_version": 1,
        "packages": [{
            "id": "../outside",
            "version": "1.0.0",
            "manifest_sha256": "0" * 64,
        }],
    }))
    with pytest.raises(VaultError, match="Invalid package id"):
        list_installed(vault)

def test_inventory_rejects_duplicate_records(tmp_path):
    vault = tmp_path / "vault"
    vault.mkdir()
    record = {"id": "sample-skill", "version": "1.0.0", "manifest_sha256": "0" * 64}
    (vault / "vault.json").write_text(json.dumps({
        "format_version": 1,
        "packages": [record, record],
    }))
    with pytest.raises(VaultError, match="Duplicate package"):
        list_installed(vault)

def test_verify_detects_unlisted_payload_file(package, tmp_path):
    vault = tmp_path / "vault"
    install(package, vault)
    (vault / "packages" / "sample-skill" / "1.0.0" / "extra.txt").write_text("unexpected")
    with pytest.raises(VaultError, match="differs from its manifest"):
        verify(vault)

def test_export_refuses_tampered_install(package, tmp_path):
    vault = tmp_path / "vault"
    install(package, vault)
    (vault / "packages" / "sample-skill" / "1.0.0" / "SKILL.md").write_text("tampered")
    with pytest.raises(VaultError, match="differs from its manifest|Integrity failure"):
        export_package(vault, "sample-skill", tmp_path / "exported")
    assert not (tmp_path / "exported").exists()


def test_lock_round_trip(package, tmp_path):
    from agent_vault.store import check_lock, write_lock
    vault = tmp_path / "vault"
    install(package, vault)
    lock_path = write_lock(vault)
    assert lock_path.is_file()
    assert check_lock(vault) is True

def test_lock_detects_inventory_change(package, tmp_path):
    from agent_vault.store import check_lock, write_lock
    vault = tmp_path / "vault"
    install(package, vault)
    write_lock(vault)
    lock_path = vault / "locks" / "agent-vault.lock.json"
    data = json.loads(lock_path.read_text(encoding="utf-8"))
    data["packages"][0]["version"] = "2.0.0"
    lock_path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(VaultError, match="Lock file does not match"):
        check_lock(vault)


def test_install_refuses_missing_dependency(package, tmp_path):
    data = json.loads((package / "agent-skill.json").read_text(encoding="utf-8"))
    data["dependencies"] = [{"id": "missing-dependency", "version": "1.0.0"}]
    (package / "agent-skill.json").write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(VaultError, match="Missing local dependency"):
        install(package, tmp_path / "vault")
    assert list_installed(tmp_path / "vault") == []

def test_install_refuses_second_version_of_same_id(package, tmp_path):
    vault = tmp_path / "vault"
    install(package, vault)
    data = json.loads((package / "agent-skill.json").read_text(encoding="utf-8"))
    data["version"] = "2.0.0"
    (package / "agent-skill.json").write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(VaultError, match="Only one installed version"):
        install(package, vault)


def test_init_refuses_symlinked_vault_directory(tmp_path):
    import os
    import pytest
    if os.name == "nt":
        pytest.skip("Symlink creation may require elevated Windows privileges")
    outside = tmp_path / "outside"
    outside.mkdir()
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "packages").symlink_to(outside, target_is_directory=True)
    with pytest.raises(VaultError, match="symbolic link"):
        init_vault(vault)


def test_inspect_rejects_hardlinked_payload_files(package, tmp_path):
    import os
    try:
        os.link(package / "SKILL.md", package / "hardlink.md")
    except (OSError, NotImplementedError):
        pytest.skip("Hard links are unavailable on this filesystem")
    with pytest.raises(VaultError, match="Hard-linked"):
        from agent_vault.store import inspect_package
        inspect_package(package, tmp_path)
