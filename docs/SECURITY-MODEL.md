# Security Model

## Assets and trust assumptions

The vault protects local files from malformed package metadata and hostile archives. All package contents and skill instructions are untrusted. A valid manifest or matching hash is not evidence of benign behavior, identity, authorship, or license compliance.

## Controls in v0.1.0

- No `eval`, `exec`, subprocess, shell, dynamic package import, network client, plugin install, model-provider call, or secret lookup.
- Strict manifest fields and duplicate-key rejection.
- Explicit payload inventory and SHA-256 verification.
- ZIP traversal, link, special-file, duplicate-path, entry-count, and size checks.
- Local staging before promotion.
- Capability declarations are displayed as metadata only.
- No activation or runtime adapter exists.

## Limitations

Filesystem race conditions and platform-specific link semantics remain areas for continued hardening. Installation is designed for a user-controlled local vault; do not run it with elevated privileges on attacker-controlled shared directories. Hashes do not authenticate publishers. Prompt-injection detection is not claimed; instructions are inert content here.
