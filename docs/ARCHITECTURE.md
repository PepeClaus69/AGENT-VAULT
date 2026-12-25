# Architecture

AGENT-VAULT v0.1.0 is a local content manager, not an agent runtime.

1. The CLI parses local paths and dispatches commands.
2. The manifest parser rejects duplicate JSON keys, unknown fields, malformed identifiers, unsupported schema versions, and unsafe payload paths.
3. The archive layer stages ZIP entries and rejects traversal, links, special files, duplicates, and bounded-resource violations.
4. Integrity checks compare each declared SHA-256 before installation and after staging copy.
5. The store writes package content under a vault and maintains a JSON inventory.
6. The resolver provides deterministic dependency ordering for a supplied local set; it performs no registry lookups.

No component executes or activates skill content. The only filesystem writes are explicit vault, staging, and export operations requested by the user.
