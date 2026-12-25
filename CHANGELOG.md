# Changelog

## 0.1.0 — Initial implementation

### Package and manifest handling
- Strict version-1 JSON manifest schema with duplicate-key and unknown-field rejection.
- Strict SemVer validation and portable package IDs and paths.
- SHA-256 verification for every declared payload file.
- Exact payload-to-manifest reconciliation; unlisted files and missing files fail closed.
- Package size, file-count, manifest-size, path-length, and path-depth bounds.

### Archive and filesystem security
- ZIP staging with traversal, absolute-path, symlink, special-file, duplicate-path, case-collision, and file/directory-collision rejection.
- Compressed archive, per-member, entry-count, and total expanded-size limits.
- Directory-package rejection of symbolic links, hard-linked files, and special filesystem entries.
- No execution, activation, dynamic import, shell, subprocess, network, plugin installation, telemetry, or secret access.

### Vault operations
- Local initialization, inspection, installation, listing, integrity verification, export, and uninstall.
- Dependency closure, exact-version constraints, conflict detection, and cycle detection before installation.
- One installed version per package ID in v1.
- Atomic inventory and lockfile writes; lock verification; transactional uninstall with rollback.
- Export verifies installed content before copying.

### Verification
- 50-test suite covering manifests, archives, path safety, tampering, dependency resolution, lockfiles, CLI behavior, and non-execution.
- Ubuntu and Windows CI matrix across Python 3.10–3.13.
- Ruff lint checks, wheel and source builds, and clean virtual-environment installation/CLI smoke tests for both distributions.
