# Security Model

## Assets and trust assumptions

The vault protects local files from malformed package metadata and hostile archives. All package contents and skill instructions are untrusted. A valid manifest or matching hash is not evidence of benign behavior, identity, authorship, or license compliance.

## Controls in v0.1.0

- No `eval`, `exec`, subprocess, shell, dynamic package import, network client, plugin install, model-provider call, or secret lookup.
- Strict manifest fields and duplicate-key rejection.
- Explicit payload inventory and SHA-256 verification.
- ZIP traversal, absolute-path, symlink/special-type, duplicate/case-collision, file/directory-collision, entry-count, compressed-size, and expanded-size checks.
- Directory-package rejection of symbolic links, hard-linked files, and special filesystem entries.
- Installed-vault inventory validation, full payload reconciliation, manifest identity checks, and integrity verification before export or uninstall.
- Transactional uninstall with quarantine/rollback and atomic inventory/lockfile writes.
- Dependency closure and conflict checks before installation.
- Clean wheel and source-distribution installation checks in CI on Ubuntu and Windows.
- Local staging before promotion.
- Capability declarations are displayed as metadata only.
- No activation or runtime adapter exists.

## Limitations

Filesystem race conditions and concurrent writers to the same vault remain outside the v0.1.0 guarantee. Use a user-controlled, non-shared vault and do not run with elevated privileges on attacker-controlled directories. Installation is designed for a user-controlled local vault; do not run it with elevated privileges on attacker-controlled shared directories. Hashes do not authenticate publishers. Prompt-injection detection is not claimed; instructions are inert content here.
