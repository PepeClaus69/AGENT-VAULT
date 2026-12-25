# Contributing

1. Open an issue describing the problem or proposal.
2. Keep changes local-first and offline by default.
3. Never add implicit execution, network access, telemetry, secret access, or automatic activation.
4. Add regression and adversarial tests for security-sensitive changes.
5. Run `pytest`, `ruff check .`, and `python -m build`.
6. Update documentation and CHANGELOG.md.

CI targets Ubuntu and Windows. Do not add macOS runners.
