# CLI Reference

- `agent-vault --help`, `--version`
- `agent-vault init PATH`
- `agent-vault validate PACKAGE [--vault PATH]`
- `agent-vault inspect PACKAGE [--vault PATH]`
- `agent-vault install PACKAGE [--vault PATH]`
- `agent-vault list [--vault PATH]`
- `agent-vault verify [PACKAGE_ID] [--vault PATH]`
- `agent-vault export PACKAGE_ID --out PATH [--vault PATH]`
- `agent-vault uninstall PACKAGE_ID [--vault PATH]`
- `agent-vault resolve PACKAGE_DIR...` — deterministic local-only dependency ordering; all packages must be supplied.
- `agent-vault lock [--vault PATH]`
- `agent-vault check-lock [--vault PATH]`

All operations are local. `validate` and `inspect` do not initialize or modify the user's vault. `install` verifies dependencies and conflicts, stores content only, and never activates it. Only one version per package ID may be installed. `resolve` accepts the complete local package set and supports exact versions or `*`; it does not fetch or install dependencies.
