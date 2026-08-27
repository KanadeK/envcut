# Contributing

Envcut is intentionally narrow. Discuss changes that add shell parsing,
automatic environment discovery, network behavior, or persisted command output
before implementing them.

## Development

```text
uv sync --locked
uv run pytest
uv run python scripts/check.py
```

Add a failing test before changing behavior. Keep process execution in
`runner.py`, reduction logic pure in `core.py`, and CLI translation in
`cli.py`.

The complete release gate checks formatting, lint, types, branch coverage,
dependency advisories, the real example, package builds, and a clean-wheel
installation.
