# AGENT-VAULT

**Local-first, inspectable package manager for reusable AI-agent skills and workflows.**

AGENT-VAULT stores declarative skill packages on your machine. It validates manifests, checks payload hashes, inspects declared capabilities, and manages local installation. It is offline by default.

> **Security boundary:** skill content is untrusted instructional text. AGENT-VAULT v0.1.0 never executes, activates, evaluates, imports, or interprets package instructions. Capabilities are descriptive metadata only. SHA-256 detects content changes; it does not authenticate a publisher or prove a package safe.

## Install

Python 3.10–3.13:

```bash
python -m pip install agent-vault
agent-vault --help
```

## Quick start

Create a vault:

```bash
agent-vault init ~/.agent-vault
```

A package directory contains an `agent-skill.json`, a `SKILL.md`, and every payload file named and hashed in the manifest:

```text
example-skill/
├── agent-skill.json
├── SKILL.md
└── references/
    └── guide.md
```

Validate and inspect before installing:

```bash
agent-vault validate ./example-skill
agent-vault inspect ./example-skill
agent-vault install ./example-skill
agent-vault list
agent-vault verify
agent-vault export example-skill --out ./example-skill-export
agent-vault uninstall example-skill
```

ZIP packages are accepted. Archives are staged locally and checked for unsafe paths, symlinks, special files, duplicate and case-colliding paths, file/directory collisions, excessive file counts, compressed size, expanded size, path length and nesting depth. Directory packages also reject symbolic links, hard-linked files, and special filesystem entries.

## Manifest example

The `files` map contains SHA-256 hashes for every payload file except the manifest itself. Generate hashes after writing the payload. See [PACKAGE-FORMAT](docs/PACKAGE-FORMAT.md) for the full schema and examples.

```json
{
  "schema_version": 1,
  "id": "example-skill",
  "version": "1.0.0",
  "name": "Example Skill",
  "description": "A sample declarative skill.",
  "license": "MIT",
  "authors": ["Example Author"],
  "provenance": {"origin": "local", "source_url": null, "retrieved_at": null, "revision": null},
  "compatibility": {"agent_vault": ">=0.1.0"},
  "capabilities": ["read_workspace"],
  "dependencies": [],
  "conflicts": [],
  "files": {"SKILL.md": "REPLACE_WITH_64_CHARACTER_SHA256"}
}
```

## What v0.1.0 does not do

- No shell, subprocess, eval, exec, dynamic import, plugin installation, or runtime activation.
- No network registry, URL fetching, provider contact, telemetry, or secret access.
- No automatic permission grants. Capability declarations are informational.
- No claim that hashes establish identity, authorship, trust, or safety.
- Dependency resolution is local-only and requires the complete package set to be supplied; v1 supports exact dependency versions or `*`, not ranges. Installation refuses missing dependencies and conflicts. Only one installed version per package ID is supported. No remote package discovery.

## Commands

| Command | Purpose |
|---|---|
| `init <vault>` | Create local vault structure |
| `validate <package>` | Validate manifest and all declared hashes |
| `inspect <package>` | Display manifest and capability declarations |
| `install <package>` | Transactionally copy validated content |
| `list` | List installed packages |
| `verify [package-id]` | Recheck installed payload and manifest integrity |
| `export <package-id> --out <path>` | Export one installed version |
| `uninstall <package-id>` | Remove a package unless another installed package depends on it |
| `resolve DIR...` | Resolve dependencies from an explicit local package set only |
| `lock` / `check-lock` | Write/check deterministic inventory lock |

## Security

Read [SECURITY.md](SECURITY.md), [Security Model](docs/SECURITY-MODEL.md), and [Architecture](docs/ARCHITECTURE.md) before handling untrusted packages. Report vulnerabilities privately as described in SECURITY.md.

## Development

```bash
python -m pip install -e ".[dev]"
pytest
ruff check .
python -m build
```

CI runs on Ubuntu and Windows with Python 3.10–3.13. Each matrix job runs the test suite, Ruff, wheel/sdist builds, and clean virtual-environment installation/CLI smoke tests for both distributions. macOS is intentionally not part of the matrix.

## License

MIT. See [LICENSE](LICENSE).
