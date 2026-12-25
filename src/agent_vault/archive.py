from __future__ import annotations

import shutil
import stat
import tempfile
import zipfile
from pathlib import Path

from .errors import VaultError
from .manifest import safe_relpath

MAX_FILES = 500
MAX_MEMBER = 5 * 1024 * 1024
MAX_TOTAL = 25 * 1024 * 1024
MAX_ARCHIVE_SIZE = MAX_TOTAL + 4 * 1024 * 1024
CHUNK_SIZE = 64 * 1024


def package_directory(source: Path, staging_parent: Path) -> Path:
    source = source.resolve()
    if source.is_dir():
        return source
    if not source.is_file():
        raise VaultError("Package must be a directory or ZIP archive")
    if source.stat().st_size > MAX_ARCHIVE_SIZE:
        raise VaultError("Compressed archive exceeds the size limit")
    if not zipfile.is_zipfile(source):
        raise VaultError("Package must be a directory or ZIP archive")

    target = Path(tempfile.mkdtemp(prefix="av-stage-", dir=staging_parent))
    seen = set()
    files_seen = set()
    case_paths = {}
    declared_total = 0
    actual_total = 0
    try:
        with zipfile.ZipFile(source) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_FILES:
                raise VaultError("Archive contains too many entries")

            for item in entries:
                raw_name = item.filename
                if raw_name.startswith(("/", "\\")):
                    raise VaultError(f"Absolute archive path is not allowed: {raw_name}")
                is_directory = item.is_dir()
                trimmed_name = raw_name[:-1] if is_directory else raw_name
                if not trimmed_name:
                    raise VaultError("Archive root entries are not allowed")
                name = safe_relpath(trimmed_name)
                folded = name.casefold()

                mode = (item.external_attr >> 16) & 0xFFFF
                file_type = stat.S_IFMT(mode)
                if file_type not in (0, stat.S_IFREG, stat.S_IFDIR):
                    raise VaultError(f"Unsupported archive entry type: {name}")
                if is_directory and file_type == stat.S_IFREG:
                    raise VaultError(f"Archive entry type mismatch: {name}")
                if not is_directory and file_type == stat.S_IFDIR:
                    raise VaultError(f"Archive entry type mismatch: {name}")

                parts = name.split("/")
                for index in range(1, len(parts) + 1):
                    prefix = "/".join(parts[:index])
                    folded_prefix = prefix.casefold()
                    prior = case_paths.get(folded_prefix)
                    if prior is not None and prior != prefix:
                        raise VaultError(f"Case-colliding archive paths: {prefix}")
                    case_paths[folded_prefix] = prefix

                if folded in seen:
                    raise VaultError(f"Duplicate archive path: {name}")
                ancestors = {"/".join(folded.split("/")[:i]) for i in range(1, len(parts))}
                if ancestors & files_seen:
                    raise VaultError(f"Archive file/directory path collision: {name}")
                if not is_directory and any(
                    existing.startswith(folded + "/") for existing in seen
                ):
                    raise VaultError(f"Archive file/directory path collision: {name}")
                seen.add(folded)
                if not is_directory:
                    files_seen.add(folded)

                if item.file_size < 0 or item.file_size > MAX_MEMBER:
                    raise VaultError(f"Archive member exceeds size limit: {name}")
                declared_total += item.file_size
                if declared_total > MAX_TOTAL:
                    raise VaultError("Archive expands beyond size limit")

                destination = target.joinpath(*name.split("/"))
                if not destination.resolve().is_relative_to(target.resolve()):
                    raise VaultError("Archive path escapes staging")
                if is_directory:
                    destination.mkdir(parents=True, exist_ok=True)
                    continue

                destination.parent.mkdir(parents=True, exist_ok=True)
                copied = 0
                with archive.open(item) as source_stream, destination.open("xb") as output:
                    while True:
                        chunk = source_stream.read(CHUNK_SIZE)
                        if not chunk:
                            break
                        copied += len(chunk)
                        actual_total += len(chunk)
                        if copied > MAX_MEMBER or actual_total > MAX_TOTAL:
                            raise VaultError("Archive actual extracted size exceeds limit")
                        output.write(chunk)
                if copied != item.file_size:
                    raise VaultError(f"Archive member size mismatch: {name}")

        return target
    except Exception as exc:
        shutil.rmtree(target, ignore_errors=True)
        if isinstance(exc, (OSError, RuntimeError, EOFError, zipfile.BadZipFile, NotImplementedError)):
            raise VaultError(f"Archive extraction failed safely: {exc}") from exc
        raise
