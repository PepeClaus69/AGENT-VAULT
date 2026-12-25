# Development

Requires Python 3.10–3.13. Install editable development dependencies with `python -m pip install -e ".[dev]"`. Run `pytest`, `ruff check .`, and `python -m build`. CI uses Ubuntu and Windows only. Security-sensitive changes need regression and adversarial tests. Never add implicit execution, network access, telemetry, or secret handling.
