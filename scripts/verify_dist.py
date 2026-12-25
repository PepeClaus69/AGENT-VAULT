from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import venv
from pathlib import Path


def run(command: list[str]) -> None:
    subprocess.run(command, check=True)


def verify_install(artifact: Path, root: Path, label: str) -> None:
    environment = root / label
    venv.EnvBuilder(with_pip=True).create(environment)
    if os.name == "nt":
        python = environment / "Scripts" / "python.exe"
        executable = environment / "Scripts" / "agent-vault.exe"
    else:
        python = environment / "bin" / "python"
        executable = environment / "bin" / "agent-vault"

    run([str(python), "-m", "pip", "install", "--no-deps", str(artifact.resolve())])
    run([str(executable), "--version"])
    vault = root / f"{label}-vault"
    run([str(executable), "init", str(vault)])
    run([str(executable), "list", "--vault", str(vault)])


def main() -> int:
    dist = Path("dist")
    wheels = sorted(dist.glob("*.whl"))
    sdists = sorted(dist.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        raise SystemExit("Expected exactly one wheel and one source distribution in dist/")

    with tempfile.TemporaryDirectory(prefix="agent-vault-dist-") as temporary:
        root = Path(temporary)
        verify_install(wheels[0], root, "wheel")
        verify_install(sdists[0], root, "sdist")

    print("Wheel and source distribution installed and CLI smoke tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
