from __future__ import annotations
import argparse
import json
import sys
import tempfile
import zipfile
from pathlib import Path
from . import __version__
from .errors import VaultError
from .manifest import load_manifest
from .resolver import resolve
from .store import (
    check_lock, export_package, init_vault, install, inspect_package,
    list_installed, uninstall, verify, write_lock,
)

def parser():
    p = argparse.ArgumentParser(
        prog="agent-vault",
        description="Inspect and manage local, declarative agent skill packages.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", required=True)
    q = sub.add_parser("init")
    q.add_argument("vault", type=Path)
    for name in ("validate", "inspect", "install"):
        q = sub.add_parser(name)
        q.add_argument("package", type=Path)
        q.add_argument("--vault", type=Path, default=Path.home() / ".agent-vault")
    q = sub.add_parser("list")
    q.add_argument("--vault", type=Path, default=Path.home() / ".agent-vault")
    q = sub.add_parser("verify")
    q.add_argument("package_id", nargs="?")
    q.add_argument("--vault", type=Path, default=Path.home() / ".agent-vault")
    q = sub.add_parser("uninstall")
    q.add_argument("package_id")
    q.add_argument("--vault", type=Path, default=Path.home() / ".agent-vault")
    q = sub.add_parser("export")
    q.add_argument("package_id")
    q.add_argument("--out", required=True, type=Path)
    q.add_argument("--vault", type=Path, default=Path.home() / ".agent-vault")
    q = sub.add_parser("resolve", help="Resolve dependencies from supplied local package directories only")
    q.add_argument("packages", nargs="+", type=Path)
    for name in ("lock", "check-lock"):
        q = sub.add_parser(name)
        q.add_argument("--vault", type=Path, default=Path.home() / ".agent-vault")
    return p

def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "init":
            root = init_vault(args.vault)
            print(f"Initialized vault: {root}")
        elif args.command in ("validate", "inspect"):
            with tempfile.TemporaryDirectory(prefix="agent-vault-inspect-") as temporary_root:
                root = init_vault(Path(temporary_root))
                manifest, directory, temporary = inspect_package(args.package, root)
                try:
                    if args.command == "inspect":
                        print(json.dumps(manifest, indent=2, sort_keys=True))
                    else:
                        print(f"Valid package: {manifest['id']} {manifest['version']}")
                    print("NOTE: capabilities are descriptive only; skill content is never executed.")
                finally:
                    if temporary:
                        import shutil
                        shutil.rmtree(directory, ignore_errors=True)
        elif args.command == "install":
            manifest = install(args.package, args.vault)
            print(f"Installed {manifest['id']} {manifest['version']} (content only; not activated).")
        elif args.command == "list":
            print(json.dumps(list_installed(args.vault), indent=2))
        elif args.command == "verify":
            print("Verified: " + ", ".join(verify(args.vault, args.package_id)))
        elif args.command == "uninstall":
            uninstall(args.vault, args.package_id)
            print(f"Uninstalled {args.package_id}")
        elif args.command == "export":
            print(f"Exported to {export_package(args.vault, args.package_id, args.out)}")
        elif args.command == "resolve":
            manifests = [load_manifest(path / "agent-skill.json") for path in args.packages]
            ordered = resolve(manifests)
            print(" -> ".join(item["id"] + "@" + item["version"] for item in ordered))
        elif args.command == "lock":
            print(f"Wrote {write_lock(args.vault)}")
        elif args.command == "check-lock":
            check_lock(args.vault)
            print("Lock file matches installed inventory.")
        return 0
    except (VaultError, OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print(f"agent-vault: error: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
