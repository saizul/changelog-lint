# Contributing to changelog-lint

Thanks for helping out.

## Development setup

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
ruff check . && ruff format --check . && mypy && pytest
```

All four must pass; CI runs them on Python 3.11, 3.12 and 3.13. Tests never touch the network.

## Pull requests

- One change per PR, with a test.
- Update `CHANGELOG.md` under *Unreleased*.
- Keep the library dependency-free.

## Good first issues

- `--fix` mode that renames common typos (`Fixes` to `Fixed`)
- Support `## 1.2.0 (2026-01-01)` heading style behind a flag
- pre-commit hook definition
- Warn when `[Unreleased]` has entries but the latest tag is newer
- Configurable section names via pyproject.toml
- SARIF output for code scanning
- Check that compare links point at the right tags
- Detect bullet lines outside any section
