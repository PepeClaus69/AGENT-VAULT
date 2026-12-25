import pytest
from agent_vault.errors import VaultError
from agent_vault.resolver import resolve

def package(ident, version="1.0.0", dependencies=None, conflicts=None):
    return {
        "id": ident,
        "version": version,
        "dependencies": dependencies or [],
        "conflicts": conflicts or [],
    }

def test_resolution_is_deterministic():
    a = package("alpha", dependencies=[{"id": "zulu", "version": "1.0.0"}])
    z = package("zulu")
    assert [x["id"] for x in resolve([a, z])] == ["zulu", "alpha"]
    assert [x["id"] for x in resolve([z, a])] == ["zulu", "alpha"]

def test_missing_dependency_rejected():
    with pytest.raises(VaultError, match="Missing local dependency"):
        resolve([package("alpha", dependencies=[{"id": "missing"}])])

def test_dependency_cycle_rejected():
    a = package("alpha", dependencies=[{"id": "bravo"}])
    b = package("bravo", dependencies=[{"id": "alpha"}])
    with pytest.raises(VaultError, match="cycle"):
        resolve([a, b])

def test_exact_dependency_version_enforced():
    a = package("alpha", dependencies=[{"id": "bravo", "version": "2.0.0"}])
    b = package("bravo", version="1.0.0")
    with pytest.raises(VaultError, match="version mismatch"):
        resolve([a, b])

def test_conflicts_rejected():
    a = package("alpha", conflicts=[{"id": "bravo"}])
    b = package("bravo")
    with pytest.raises(VaultError, match="conflict"):
        resolve([a, b])
