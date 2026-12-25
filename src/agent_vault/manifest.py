from __future__ import annotations
import json
import re
from pathlib import Path, PurePosixPath
from .errors import VaultError

ID_RE = re.compile(r"^[a-z0-9](?:[a-z0-9._-]{0,62}[a-z0-9])?$")
SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-((?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*))*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$")
CAPABILITIES = {"read_workspace", "write_workspace", "network_access", "shell_execution", "secret_access", "model_inference"}
MAX_PATH_DEPTH = 32
MAX_PATH_LENGTH = 240
REQUIRED = {"schema_version", "id", "version", "name", "description", "license", "authors", "provenance", "compatibility", "capabilities", "dependencies", "conflicts", "files"}

def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise VaultError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result

def safe_relpath(value: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value:
        raise VaultError("Invalid package path")
    raw_parts = value.split("/")
    path = PurePosixPath(value)
    if len(value) > MAX_PATH_LENGTH or len(raw_parts) > MAX_PATH_DEPTH or any(len(part) > 255 for part in raw_parts):
        raise VaultError(f"Package path exceeds portability limits: {value}")
    if path.is_absolute() or any(part in ("..", ".", "") for part in raw_parts):
        raise VaultError(f"Unsafe package path: {value}")
    reserved = {"CON", "PRN", "AUX", "NUL"}
    reserved |= {f"COM{i}" for i in range(1, 10)}
    reserved |= {f"LPT{i}" for i in range(1, 10)}
    for part in raw_parts:
        stem = part.split(".", 1)[0].upper()
        if (
            any(ord(ch) < 32 or ch in '<>:"|?*' for ch in part)
            or part.endswith((" ", "."))
            or stem in reserved
        ):
            raise VaultError(f"Path is not portable across supported platforms: {value}")
    return path.as_posix()

def load_manifest(path: Path) -> dict:
    try:
        if path.is_symlink() or not path.is_file():
            raise VaultError("Manifest must be a regular file")
        if path.stat().st_size > 1024 * 1024:
            raise VaultError("Manifest exceeds the 1 MiB size limit")
        raw = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_pairs)
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise VaultError(f"Cannot read manifest: {exc}") from exc
    if not isinstance(raw, dict):
        raise VaultError("Manifest must be a JSON object")
    missing = REQUIRED - raw.keys()
    unknown = raw.keys() - REQUIRED
    if missing:
        raise VaultError("Missing manifest keys: " + ", ".join(sorted(missing)))
    if unknown:
        raise VaultError("Unknown manifest keys: " + ", ".join(sorted(unknown)))
    if type(raw["schema_version"]) is not int or raw["schema_version"] != 1:
        raise VaultError("Unsupported schema_version; expected 1")
    if not isinstance(raw["id"], str) or not ID_RE.fullmatch(raw["id"]):
        raise VaultError("Invalid package id")
    if not isinstance(raw["version"], str) or not SEMVER_RE.fullmatch(raw["version"]):
        raise VaultError("Invalid semantic version")
    for key in ("name", "description", "license"):
        if not isinstance(raw[key], str) or not raw[key].strip():
            raise VaultError(f"{key} must be non-empty text")
    if not isinstance(raw["authors"], list) or not raw["authors"] or not all(isinstance(x, str) and x.strip() for x in raw["authors"]):
        raise VaultError("authors must be a non-empty list of names")
    for key in ("provenance", "compatibility"):
        if not isinstance(raw[key], dict):
            raise VaultError(f"{key} must be an object")
    if not isinstance(raw["capabilities"], list) or not all(isinstance(x, str) and x in CAPABILITIES for x in raw["capabilities"]):
        raise VaultError("capabilities contains an unsupported value")
    if len(set(raw["capabilities"])) != len(raw["capabilities"]):
        raise VaultError("capabilities must not contain duplicates")
    for key in ("dependencies", "conflicts"):
        if not isinstance(raw[key], list):
            raise VaultError(f"{key} must be a list")
        seen_ids = set()
        for item in raw[key]:
            if not isinstance(item, dict) or set(item) - {"id", "version"} or "id" not in item:
                raise VaultError(f"Each {key} entry must contain only id and optional version")
            ident = item["id"]
            version = item.get("version", "*")
            if not isinstance(ident, str) or not ID_RE.fullmatch(ident):
                raise VaultError(f"Invalid package id in {key}")
            if ident == raw["id"]:
                raise VaultError(f"Package cannot declare itself in {key}")
            if ident in seen_ids:
                raise VaultError(f"Duplicate package id in {key}: {ident}")
            seen_ids.add(ident)
            if not isinstance(version, str) or (version != "*" and not SEMVER_RE.fullmatch(version)):
                raise VaultError(f"Invalid version constraint in {key}: {ident}")
    if not isinstance(raw["provenance"].get("origin"), str) or not raw["provenance"]["origin"].strip():
        raise VaultError("provenance.origin must be non-empty text")
    if not isinstance(raw["files"], dict) or "SKILL.md" not in raw["files"]:
        raise VaultError("files must include SKILL.md")
    if len(raw["files"]) > 500:
        raise VaultError("Manifest declares too many payload files")
    clean = {}
    for name, digest in raw["files"].items():
        name = safe_relpath(name)
        if name == "agent-skill.json":
            raise VaultError("Manifest must not hash itself")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise VaultError(f"Invalid SHA-256 for {name}")
        if name in clean:
            raise VaultError(f"Duplicate normalized path: {name}")
        clean[name] = digest
    raw["files"] = clean
    return raw
