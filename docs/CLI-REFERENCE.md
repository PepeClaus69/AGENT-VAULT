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

All operations are local. Install stores content only and never activates it.
