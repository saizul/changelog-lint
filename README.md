# changelog-lint

[![CI](https://github.com/saizul/changelog-lint/actions/workflows/ci.yml/badge.svg)](https://github.com/saizul/changelog-lint/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/saizul/changelog-lint?sort=semver)](https://github.com/saizul/changelog-lint/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/saizul/changelog-lint?style=social)](https://github.com/saizul/changelog-lint/stargazers)

**A zero-dependency linter for CHANGELOG.md that catches broken Keep a Changelog structure before a release, and extracts the notes for your release job.**

## Why

Changelogs rot quietly: a version lands out of order, a date is in the future, `### Fixes` sneaks in instead of `### Fixed`, a compare link is missing. `changelog-lint` checks the structure that release tooling and readers rely on, with CI-friendly exit codes.

## Features

- Title, `[Unreleased]` and `## [x.y.z] - YYYY-MM-DD` headings
- Versions must be valid SemVer, unique and in descending order; dates valid, not in the future and not increasing
- Only the six Keep a Changelog section types (Added, Changed, Deprecated, Removed, Fixed, Security), no duplicates, no empty sections
- Link references for every version (optional `--require-links`)
- `--expect-version 1.4.0` fails CI when you tag a version that has no entry
- `notes 1.4.0` prints that version's notes for `gh release create --notes-file -`
- `--extra-section Dependencies` for teams that use additional section names
- Text or JSON output

## Quick start

```bash
changelog-lint check CHANGELOG.md
changelog-lint check CHANGELOG.md --expect-version "${GITHUB_REF_NAME#v}" --format json
changelog-lint notes 1.4.0 CHANGELOG.md | gh release create v1.4.0 --notes-file -
```

Exit codes: `0` clean, `1` findings at error level, `2` usage or file error.

## GitHub Actions

```yaml
- run: pip install git+https://github.com/saizul/changelog-lint@v0.1.0
- run: changelog-lint check CHANGELOG.md
```

## pre-commit

```yaml
repos:
  - repo: https://github.com/saizul/changelog-lint
    rev: v0.1.0
    hooks:
      - id: changelog-lint
```

## Python API

```python
from changelog_lint import lint, release_notes

findings = lint(open("CHANGELOG.md").read())
```

## FAQ

**Does it rewrite my file?** No, it only reads.

**Pre-release versions?** Yes: `1.0.0-rc.1` sorts below `1.0.0` as SemVer says.

## Install

```bash
pip install git+https://github.com/saizul/changelog-lint@v0.1.0
```

Python 3.11+, no runtime dependencies. Wheels and an sdist are attached to each [GitHub release](https://github.com/saizul/changelog-lint/releases).

## Roadmap and good first issues

- `--fix` mode that renames common typos (`Fixes` to `Fixed`)
- Support `## 1.2.0 (2026-01-01)` heading style behind a flag
- Warn when `[Unreleased]` has entries but the latest tag is newer
- Read `--extra-section` values from pyproject.toml
- SARIF output for code scanning
- Check that compare links point at the right tags
- Detect bullet lines outside any section

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports: [SECURITY.md](SECURITY.md).

## License

MIT, Saizul Amin.
