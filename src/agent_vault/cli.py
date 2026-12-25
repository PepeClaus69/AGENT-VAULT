from __future__ import annotations
import argparse, json, sys, zipfile
from pathlib import Path
from . import __version__
from .errors import VaultError
from .manifest import load_manifest
from .store import init_vault, inspect_package, install, list_installed, verify, uninstall, export_package, inventory

def parser():
    p=argparse.ArgumentParser(prog="agent-vault",description="Inspect and manage local, declarative agent skill packages.")
    p.add_argument("--version",action="version",version=f"%(prog)s {__version__}")
    sub=p.add_subparsers(dest="command",required=True)
    q=sub.add_parser("init"); q.add_argument("vault",type=Path)
    for name in ("validate","inspect","install"):
        q=sub.add_parser(name); q.add_argument("package",type=Path); q.add_argument("--vault",type=Path,default=Path.home()/".agent-vault")
    q=sub.add_parser("list"); q.add_argument("--vault",type=Path,default=Path.home()/".agent-vault")
    q=sub.add_parser("verify"); q.add_argument("package_id",nargs="?"); q.add_argument("--vault",type=Path,default=Path.home()/".agent-vault")
    q=sub.add_parser("uninstall"); q.add_argument("package_id"); q.add_argument("--vault",type=Path,default=Path.home()/".agent-vault")
    q=sub.add_parser("export"); q.add_argument("package_id"); q.add_argument("--out",required=True,type=Path); q.add_argument("--vault",type=Path,default=Path.home()/".agent-vault")
    q=sub.add_parser("lock"); q.add_argument("--vault",type=Path,default=Path.home()/".agent-vault")
    q=sub.add_parser("check-lock"); q.add_argument("--vault",type=Path,default=Path.home()/".agent-vault")
    return p

def main(argv=None):
    args=parser().parse_args(argv)
    try:
        if args.command=="init":
            root=init_vault(args.vault); print(f"Initialized vault: {root}")
        elif args.command in ("validate","inspect"):
            root=init_vault(args.vault)
            manifest,directory,temp=inspect_package(args.package,root)
            try:
                print(json.dumps(manifest,indent=2,sort_keys=True) if args.command=="inspect" else f"Valid package: {manifest['id']} {manifest['version']}")
                print("NOTE: capabilities are descriptive only; skill content is never executed.")
            finally:
                if temp:
                    import shutil; shutil.rmtree(directory,ignore_errors=True)
        elif args.command=="install":
            m=install(args.package,args.vault); print(f"Installed {m['id']} {m['version']} (content only; not activated).")
        elif args.command=="list":
            print(json.dumps(list_installed(args.vault),indent=2))
        elif args.command=="verify":
            print("Verified: "+", ".join(verify(args.vault,args.package_id)))
        elif args.command=="uninstall":
            uninstall(args.vault,args.package_id); print(f"Uninstalled {args.package_id}")
        elif args.command=="export":
            print(f"Exported to {export_package(args.vault,args.package_id,args.out)}")
        elif args.command=="lock":
            root=init_vault(args.vault); data=inventory(root)
            lock={"format_version":1,"packages":sorted(data["packages"],key=lambda x:(x["id"],x["version"]))}
            path=root/"locks"/"agent-vault.lock.json"; path.write_text(json.dumps(lock,indent=2,sort_keys=True)+"\\n",encoding="utf-8")
            print(f"Wrote {path}")
        elif args.command=="check-lock":
            path=args.vault/"locks"/"agent-vault.lock.json"
            expected={"format_version":1,"packages":sorted(list_installed(args.vault),key=lambda x:(x["id"],x["version"]))}
            actual=json.loads(path.read_text(encoding="utf-8"))
            if actual!=expected: raise VaultError("Lock file does not match installed inventory")
            print("Lock file matches installed inventory.")
        return 0
    except (VaultError,OSError,ValueError,KeyError,zipfile.BadZipFile) as exc:
        print(f"agent-vault: error: {exc}",file=sys.stderr); return 2

if __name__=="__main__": raise SystemExit(main())
