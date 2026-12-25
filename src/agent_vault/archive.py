from __future__ import annotations
import shutil, stat, tempfile, zipfile
from pathlib import Path
from .errors import VaultError
from .manifest import safe_relpath

MAX_FILES=500
MAX_MEMBER=5*1024*1024
MAX_TOTAL=25*1024*1024

def package_directory(source: Path, staging_parent: Path) -> Path:
    source=source.resolve()
    if source.is_dir():
        return source
    if not zipfile.is_zipfile(source): raise VaultError("Package must be a directory or ZIP archive")
    target=Path(tempfile.mkdtemp(prefix="av-stage-",dir=staging_parent))
    total=0; seen=set()
    try:
        with zipfile.ZipFile(source) as archive:
            entries=archive.infolist()
            if len(entries)>MAX_FILES: raise VaultError("Archive contains too many entries")
            for item in entries:
                name=safe_relpath(item.filename.rstrip("/")) if item.filename.rstrip("/") else ""
                if not name: continue
                mode=(item.external_attr >> 16) & 0xFFFF
                if stat.S_ISLNK(mode) or (mode and not (stat.S_ISREG(mode) or stat.S_ISDIR(mode))):
                    raise VaultError(f"Unsupported archive entry type: {name}")
                if name in seen: raise VaultError(f"Duplicate archive path: {name}")
                seen.add(name)
                if item.file_size>MAX_MEMBER: raise VaultError(f"Archive member too large: {name}")
                total+=item.file_size
                if total>MAX_TOTAL: raise VaultError("Archive expands beyond size limit")
                dest=target.joinpath(*name.split("/"))
                if not dest.resolve().is_relative_to(target.resolve()): raise VaultError("Archive path escapes staging")
                if item.is_dir(): dest.mkdir(parents=True,exist_ok=True); continue
                dest.parent.mkdir(parents=True,exist_ok=True)
                with archive.open(item) as src, dest.open("xb") as out: shutil.copyfileobj(src,out)
        return target
    except Exception:
        shutil.rmtree(target,ignore_errors=True)
        raise
