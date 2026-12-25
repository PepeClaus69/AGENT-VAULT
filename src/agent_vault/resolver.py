from __future__ import annotations
from .errors import VaultError

def resolve(packages: list[dict]) -> list[dict]:
    by_id={}
    for package in packages:
        ident=package["id"]
        if ident in by_id: raise VaultError(f"Duplicate package id in local set: {ident}")
        by_id[ident]=package
    ordered=[]; visiting=set(); visited=set()
    def visit(ident):
        if ident in visiting: raise VaultError(f"Dependency cycle detected at {ident}")
        if ident in visited: return
        if ident not in by_id: raise VaultError(f"Missing local dependency: {ident}")
        visiting.add(ident)
        for dep in sorted(by_id[ident].get("dependencies",[]),key=lambda x:x["id"]):
            target=by_id.get(dep["id"])
            if target is None: raise VaultError(f"Missing local dependency: {dep['id']}")
            constraint=dep.get("version","*")
            if constraint not in ("*","") and target["version"] != constraint:
                raise VaultError(f"Dependency version mismatch for {dep['id']}: need {constraint}, found {target['version']}")
            visit(dep["id"])
        visiting.remove(ident); visited.add(ident); ordered.append(by_id[ident])
    for ident in sorted(by_id): visit(ident)
    for package in ordered:
        for conflict in package.get("conflicts",[]):
            other=by_id.get(conflict["id"])
            if other and conflict.get("version","*") in ("*",other["version"]):
                raise VaultError(f"Package conflict: {package['id']} conflicts with {other['id']}")
    return ordered
