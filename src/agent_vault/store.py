from __future__ import annotations
import json
import os
import shutil
import tempfile
from pathlib import Path
from .archive import MAX_FILES, MAX_MEMBER, MAX_TOTAL, package_directory
from .errors import VaultError
from .integrity import sha256_file
from .manifest import ID_RE, SEMVER_RE, load_manifest, safe_relpath
from .resolver import resolve

def _atomic_json(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".av-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, sort_keys=True)
            stream.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def init_vault(root: Path):
    root = root.expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    for name in ("packages", "staging", "locks"):
        directory = root / name
        if directory.is_symlink():
            raise VaultError(f"Vault {name} directory must not be a symbolic link")
        directory.mkdir(exist_ok=True)
        if not directory.is_dir():
            raise VaultError(f"Vault {name} path is not a directory")
    inventory_path = root / "vault.json"
    if not inventory_path.exists():
        _atomic_json(inventory_path, {"format_version": 1, "packages": []})
    return root

def inspect_package(source: Path, vault: Path):
    temporary = None
    if source.is_file():
        temporary = package_directory(source, vault / "staging")
        directory = temporary
    else:
        directory = source.resolve()
    try:
        manifest_path = directory / "agent-skill.json"
        if manifest_path.is_symlink() or not manifest_path.is_file():
            raise VaultError("Manifest must be a regular file, not a link")
        entries = list(directory.rglob("*"))
        if len(entries) > MAX_FILES:
            raise VaultError("Package contains too many filesystem entries")
        total_size = 0
        for entry in entries:
            if entry.is_symlink():
                raise VaultError("Symbolic links are not allowed in packages")
            if not entry.is_file() and not entry.is_dir():
                raise VaultError("Special filesystem entries are not allowed in packages")
            if entry.is_file():
                metadata = entry.stat()
                if getattr(metadata, "st_nlink", 1) > 1:
                    raise VaultError("Hard-linked package files are not allowed")
                if metadata.st_size > MAX_MEMBER:
                    raise VaultError("Package member exceeds the size limit")
                total_size += entry.stat().st_size
                if total_size > MAX_TOTAL:
                    raise VaultError("Package exceeds the total size limit")
        manifest = load_manifest(manifest_path)
        if not (directory / "SKILL.md").is_file():
            raise VaultError("SKILL.md is missing")
        actual = {
            p.relative_to(directory).as_posix()
            for p in directory.rglob("*")
            if p.is_file() and p.name != "agent-skill.json"
        }
        if actual != set(manifest["files"]):
            raise VaultError("Manifest file list does not exactly match package payload")
        for name, expected in manifest["files"].items():
            path = directory.joinpath(*safe_relpath(name).split("/"))
            if not path.is_file() or path.is_symlink():
                raise VaultError(f"Missing or unsafe payload file: {name}")
            if sha256_file(path) != expected:
                raise VaultError(f"SHA-256 mismatch: {name}")
        return manifest, directory, temporary is not None
    except Exception:
        if temporary:
            shutil.rmtree(temporary, ignore_errors=True)
        raise

def inventory(root: Path) -> dict:
    path = root / "vault.json"
    if path.is_symlink():
        raise VaultError("Vault inventory must not be a symbolic link")
    if not path.exists():
        return {"format_version": 1, "packages": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise VaultError(f"Invalid vault inventory: {exc}") from exc
    if not isinstance(data, dict) or set(data) != {"format_version", "packages"}:
        raise VaultError("Unsupported vault inventory structure")
    if type(data["format_version"]) is not int or data["format_version"] != 1:
        raise VaultError("Unsupported vault inventory version")
    if not isinstance(data["packages"], list):
        raise VaultError("Vault packages must be a list")
    seen = set()
    for item in data["packages"]:
        if not isinstance(item, dict) or set(item) != {"id", "version", "manifest_sha256"}:
            raise VaultError("Invalid vault package record")
        ident, version, digest = item["id"], item["version"], item["manifest_sha256"]
        if not isinstance(ident, str) or not ID_RE.fullmatch(ident):
            raise VaultError("Invalid package id in vault inventory")
        if not isinstance(version, str) or not SEMVER_RE.fullmatch(version):
            raise VaultError("Invalid package version in vault inventory")
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise VaultError("Invalid manifest digest in vault inventory")
        key = (ident, version)
        if key in seen:
            raise VaultError("Duplicate package record in vault inventory")
        seen.add(key)
    return data

def install(source: Path, root: Path):
    root = init_vault(root)
    manifest, directory, temporary = inspect_package(source, root)
    try:
        source_manifest_digest = sha256_file(directory / "agent-skill.json")
        verify(root)
        installed = list_installed(root)
        if any(item["id"] == manifest["id"] for item in installed):
            raise VaultError("Package already installed; Only one installed version per package id is supported")
        package_set = [
            load_manifest(root / "packages" / item["id"] / item["version"] / "agent-skill.json")
            for item in installed
        ]
        package_set.append(manifest)
        resolve(package_set)
        dest = root / "packages" / manifest["id"] / manifest["version"]
        if dest.exists():
            raise VaultError("This package version is already installed")
        dest.parent.mkdir(parents=True, exist_ok=True)
        stage_parent = Path(tempfile.mkdtemp(prefix="install-", dir=root / "staging"))
        stage = stage_parent / "payload"
        try:
            shutil.copytree(directory, stage)
            staged_manifest = load_manifest(stage / "agent-skill.json")
            if staged_manifest != manifest or sha256_file(stage / "agent-skill.json") != source_manifest_digest:
                raise VaultError("Package manifest changed while being staged")
            for name, digest in manifest["files"].items():
                if sha256_file(stage.joinpath(*name.split("/"))) != digest:
                    raise VaultError(f"Copy verification failed: {name}")
            os.replace(stage, dest)
            data = inventory(root)
            data["packages"] = [
                x for x in data["packages"]
                if not (x["id"] == manifest["id"] and x["version"] == manifest["version"])
            ]
            data["packages"].append({
                "id": manifest["id"],
                "version": manifest["version"],
                "manifest_sha256": sha256_file(dest / "agent-skill.json"),
            })
            data["packages"].sort(key=lambda x: (x["id"], x["version"]))
            _atomic_json(root / "vault.json", data)
        except Exception:
            if dest.exists():
                shutil.rmtree(dest, ignore_errors=True)
            raise
        finally:
            shutil.rmtree(stage_parent, ignore_errors=True)
        return manifest
    finally:
        if temporary:
            shutil.rmtree(directory, ignore_errors=True)

def list_installed(root: Path):
    return inventory(root)["packages"]

def verify(root: Path, package_id: str | None = None):
    records = list_installed(root)
    packages_root = root / "packages"
    if packages_root.is_symlink():
        raise VaultError("Packages directory must not be a symbolic link")
    actual_records = set()
    if packages_root.exists():
        for package_dir in packages_root.iterdir():
            if package_dir.is_symlink() or not package_dir.is_dir():
                raise VaultError("Unsafe entry in packages directory")
            for version_dir in package_dir.iterdir():
                if version_dir.is_symlink() or not version_dir.is_dir():
                    raise VaultError("Unsafe entry in installed package directory")
                actual_records.add((package_dir.name, version_dir.name))
    expected_records = {(item["id"], item["version"]) for item in records}
    if actual_records != expected_records:
        raise VaultError("Installed package directories do not match vault inventory")

    checked = []
    for item in records:
        if package_id and item["id"] != package_id:
            continue
        folder = packages_root / item["id"] / item["version"]
        manifest_path = folder / "agent-skill.json"
        if manifest_path.is_symlink() or not manifest_path.is_file():
            raise VaultError("Installed manifest is missing or unsafe")
        manifest = load_manifest(manifest_path)
        if manifest["id"] != item["id"] or manifest["version"] != item["version"]:
            raise VaultError("Installed manifest identity differs from inventory")
        actual = {
            p.relative_to(folder).as_posix()
            for p in folder.rglob("*")
            if p.is_file() and p.name != "agent-skill.json"
        }
        if actual != set(manifest["files"]):
            raise VaultError("Installed package payload differs from its manifest: " + item["id"])
        for entry in folder.rglob("*"):
            if entry.is_symlink() or (not entry.is_file() and not entry.is_dir()):
                raise VaultError("Unsafe filesystem entry in installed package: " + item["id"])
            if entry.is_file() and getattr(entry.stat(), "st_nlink", 1) > 1:
                raise VaultError("Hard-linked installed package file: " + item["id"])
        for name, digest in manifest["files"].items():
            payload_path = folder.joinpath(*safe_relpath(name).split("/"))
            if payload_path.is_symlink() or not payload_path.is_file():
                raise VaultError("Unsafe installed payload: " + item["id"] + ":" + name)
            if sha256_file(payload_path) != digest:
                raise VaultError(f"Integrity failure: {item['id']}:{name}")
        if sha256_file(manifest_path) != item["manifest_sha256"]:
            raise VaultError(f"Manifest changed: {item['id']}")
        checked.append(item["id"])
    if package_id and not checked:
        raise VaultError(f"Package not installed: {package_id}")
    return checked

def uninstall(root: Path, package_id: str):
    data = inventory(root)
    matches = [x for x in data["packages"] if x["id"] == package_id]
    if not matches:
        raise VaultError(f"Package not installed: {package_id}")
    verify(root)
    for item in data["packages"]:
        if item["id"] == package_id:
            continue
        manifest_path = root / "packages" / item["id"] / item["version"] / "agent-skill.json"
        manifest = load_manifest(manifest_path)
        if any(dep["id"] == package_id for dep in manifest["dependencies"]):
            raise VaultError(f"Cannot uninstall; required by {item['id']}")

    package_root = root / "packages" / package_id
    quarantine = Path(tempfile.mkdtemp(prefix="uninstall-", dir=root / "staging")) / package_id
    quarantine.parent.mkdir(parents=True, exist_ok=True)
    os.replace(package_root, quarantine)
    updated = {
        "format_version": 1,
        "packages": [x for x in data["packages"] if x["id"] != package_id],
    }
    try:
        _atomic_json(root / "vault.json", updated)
    except Exception:
        os.replace(quarantine, package_root)
        shutil.rmtree(quarantine.parent, ignore_errors=True)
        raise
    shutil.rmtree(quarantine.parent, ignore_errors=True)

def export_package(root: Path, package_id: str, output: Path):
    matches = [x for x in list_installed(root) if x["id"] == package_id]
    if len(matches) != 1:
        raise VaultError("Export requires exactly one installed version of the package")
    verify(root, package_id)
    source = root / "packages" / package_id / matches[0]["version"]
    if output.exists():
        raise VaultError("Export destination already exists")
    shutil.copytree(source, output)
    return output


def write_lock(root: Path):
    root = init_vault(root)
    verify(root)
    packages = sorted(inventory(root)["packages"], key=lambda x: (x["id"], x["version"]))
    locks_dir = root / "locks"
    if locks_dir.is_symlink() or not locks_dir.is_dir():
        raise VaultError("Lock directory is missing or unsafe")
    path = locks_dir / "agent-vault.lock.json"
    _atomic_json(path, {"format_version": 1, "packages": packages})
    return path

def check_lock(root: Path):
    verify(root)
    locks_dir = root / "locks"
    if locks_dir.is_symlink() or not locks_dir.is_dir():
        raise VaultError("Lock directory is missing or unsafe")
    path = locks_dir / "agent-vault.lock.json"
    if path.is_symlink() or not path.is_file():
        raise VaultError("Lock file is missing or is not a regular file")
    try:
        actual = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise VaultError(f"Invalid lock file: {exc}") from exc
    expected = {
        "format_version": 1,
        "packages": sorted(inventory(root)["packages"], key=lambda x: (x["id"], x["version"])),
    }
    if actual != expected:
        raise VaultError("Lock file does not match installed inventory")
    return True
