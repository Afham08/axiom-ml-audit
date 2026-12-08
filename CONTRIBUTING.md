# Contributing

Start from a clean checkout with Python 3.12, uv and Node 24. Use the README installation commands. Keep source audits inert and default services bound to loopback.

For a detector change, describe the evaluation design, input assumptions and expected evidence. Include a positive example, a plausible negative control and an unsupported case where relevant. Preserve the original benchmark labels and snapshots. Freeze new evaluation sets before inspecting results, record licenses and keep private data out of fixtures.

Run `uv run --locked --extra dev pytest -q`, `uv run --locked --extra dev ruff check axiom_ml_audit tests`, `uv run --locked --extra dev mypy axiom_ml_audit` and `npm --prefix frontend run build`. Browser tests start local servers on ports 5173 and 8000; follow the README browser setup. Include the relevant commands, environment and actual outcomes in a change description.

Use synthetic inputs in public issues. Describe security concerns privately to a maintainer before disclosing sensitive details. Do not attach a real dataset, secret or saved personal report.
