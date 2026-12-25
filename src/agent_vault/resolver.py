from __future__ import annotations

from .errors import VaultError
from .manifest import ID_RE, SEMVER_RE


def resolve(packages: list[dict]) -> list[dict]:
    by_id = {}
    for package in packages:
        if not isinstance(package, dict):
            raise VaultError("Each local package must be an object")
        ident = package.get("id")
        version = package.get("version")
        if not isinstance(ident, str) or not ID_RE.fullmatch(ident):
            raise VaultError("Invalid package id in local package set")
        if not isinstance(version, str) or not SEMVER_RE.fullmatch(version):
            raise VaultError(f"Invalid package version for {ident}")
        if ident in by_id:
            raise VaultError(f"Duplicate package id in local set: {ident}")
        by_id[ident] = package

    ordered = []
    visiting = set()
    visited = set()

    def visit(ident):
        if ident in visiting:
            raise VaultError(f"Dependency cycle detected at {ident}")
        if ident in visited:
            return
        if ident not in by_id:
            raise VaultError(f"Missing local dependency: {ident}")
        visiting.add(ident)
        dependencies = by_id[ident].get("dependencies", [])
        for dep in sorted(dependencies, key=lambda item: item["id"]):
            target = by_id.get(dep["id"])
            if target is None:
                raise VaultError(f"Missing local dependency: {dep['id']}")
            constraint = dep.get("version", "*")
            if constraint != "*" and target["version"] != constraint:
                raise VaultError(
                    f"Dependency version mismatch for {dep['id']}: "
                    f"need {constraint}, found {target['version']}"
                )
            visit(dep["id"])
        visiting.remove(ident)
        visited.add(ident)
        ordered.append(by_id[ident])

    for ident in sorted(by_id):
        visit(ident)

    for package in ordered:
        for conflict in package.get("conflicts", []):
            other = by_id.get(conflict["id"])
            constraint = conflict.get("version", "*")
            if other and constraint in ("*", other["version"]):
                raise VaultError(
                    f"Package conflict: {package['id']} conflicts with {other['id']}"
                )
    return ordered
