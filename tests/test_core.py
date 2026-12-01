from datetime import date

import pytest

from changelog_lint import lint, parse_semver, release_notes

TODAY = date(2026, 12, 1)
GOOD = """# Changelog

## [Unreleased]

## [1.2.0] - 2026-11-20

### Added

- New flag

### Fixed

- Crash on empty input

## [1.1.0] - 2026-10-01

### Changed

- Faster parser

## [1.0.0-rc.1] - 2026-09-01

### Added

- First candidate

[unreleased]: https://github.com/o/r/compare/v1.2.0...HEAD
[1.2.0]: https://github.com/o/r/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/o/r/compare/v1.0.0-rc.1...v1.1.0
[1.0.0-rc.1]: https://github.com/o/r/releases/tag/v1.0.0-rc.1
"""


def codes(text, **kw):
    return [f.code for f in lint(text, today=TODAY, **kw)]


def test_good_file_is_clean():
    assert lint(GOOD, today=TODAY, require_links=True) == []


@pytest.mark.parametrize(
    "a,b",
    [
        ("1.0.0", "1.0.1"),
        ("1.0.0-rc.1", "1.0.0"),
        ("1.0.0-alpha", "1.0.0-alpha.1"),
        ("1.0.0-alpha.1", "1.0.0-beta"),
        ("1.0.0-2", "1.0.0-10"),
        ("1.9.0", "1.10.0"),
    ],
)
def test_semver_order(a, b):
    assert parse_semver(a) < parse_semver(b)


@pytest.mark.parametrize("bad", ["1.0", "01.0.0", "v1.0.0", "1.0.0-", "latest"])
def test_semver_rejects(bad):
    with pytest.raises(ValueError):
        parse_semver(bad)


def test_build_metadata_ok():
    parse_semver("1.0.0+build.5")


def test_order_error():
    text = GOOD.replace("## [1.1.0] - 2026-10-01", "## [1.3.0] - 2026-10-01")
    assert "order" in codes(text)


def test_duplicate_version():
    text = GOOD.replace("## [1.1.0] - 2026-10-01", "## [1.2.0] - 2026-10-01")
    assert "duplicate-version" in codes(text)


def test_future_date():
    assert "future-date" in codes(GOOD.replace("2026-11-20", "2027-01-01"))


def test_bad_date():
    assert "date" in codes(GOOD.replace("2026-11-20", "2026-13-40"))
    assert "date" in codes(GOOD.replace("2026-11-20", "20-11-2026"))


def test_missing_date():
    assert "date" in codes(GOOD.replace("[1.2.0] - 2026-11-20", "[1.2.0]"))


def test_date_order_warning():
    out = lint(GOOD.replace("2026-10-01", "2026-11-25"), today=TODAY)
    assert any(f.code == "date-order" and f.level == "warning" for f in out)


def test_unknown_section_with_hint():
    out = lint(GOOD.replace("### Fixed", "### Fixes"), today=TODAY)
    f = next(f for f in out if f.code == "section-name")
    assert "Fixed" in f.message


def test_duplicate_section():
    text = GOOD.replace("### Fixed", "### Added")
    assert "duplicate-section" in codes(text)


def test_empty_section():
    text = GOOD.replace("### Fixed\n\n- Crash on empty input\n", "### Fixed\n")
    assert "empty-section" in codes(text)


def test_unreleased_not_first():
    text = GOOD.replace("## [Unreleased]\n", "").replace(
        "## [1.1.0]", "## [Unreleased]\n\n## [1.1.0]"
    )
    assert "unreleased-position" in codes(text)


def test_unreleased_date():
    assert "unreleased-date" in codes(GOOD.replace("[Unreleased]", "[Unreleased] - 2026-11-30"))


def test_not_semver():
    assert "semver" in codes(GOOD.replace("[1.1.0]", "[1.1]"))


def test_missing_link():
    text = GOOD.replace("[1.1.0]: https://github.com/o/r/compare/v1.0.0-rc.1...v1.1.0\n", "")
    assert "missing-link" in codes(text, require_links=True)
    assert "missing-link" not in codes(text)


def test_title_warnings():
    assert "title" in codes(GOOD.replace("# Changelog", "# History"))
    assert "title" in codes(GOOD.replace("# Changelog\n", ""))


def test_expect_version():
    assert "expected-version" in codes(GOOD, expect_version="2.0.0")
    assert "expected-version" not in codes(GOOD, expect_version="1.2.0")


def test_orphan_item():
    text = GOOD.replace("## [1.1.0] - 2026-10-01\n", "## [1.1.0] - 2026-10-01\n\n- stray\n")
    assert "orphan-item" in codes(text)


def test_no_entries_warning():
    text = "# Changelog\n\n## [1.0.0] - 2026-01-01\n"
    assert codes(text) == ["no-entries"]


def test_bad_heading():
    assert "heading" in codes(GOOD.replace("## [1.1.0] - 2026-10-01", "## Version one point one"))


def test_code_block_ignored():
    text = GOOD.replace("- New flag", "- New flag\n\n```\n## not a heading\n### Nope\n```")
    assert lint(text, today=TODAY) == []


def test_yanked_ok():
    assert lint(GOOD.replace("2026-10-01", "2026-10-01 [YANKED]"), today=TODAY) == []


def test_release_notes():
    notes = release_notes(GOOD, "v1.2.0")
    assert notes.startswith("### Added")
    assert "Crash on empty input" in notes
    assert "Faster parser" not in notes


def test_release_notes_missing():
    with pytest.raises(KeyError):
        release_notes(GOOD, "9.9.9")


def test_findings_sorted():
    out = lint(GOOD.replace("### Fixed", "### Fixes").replace("[1.1.0]", "[1.1]"), today=TODAY)
    assert [f.line for f in out] == sorted(f.line for f in out)


def test_extra_sections():
    text = GOOD.replace("### Fixed", "### Dependencies")
    assert "section-name" in codes(text)
    assert "section-name" not in codes(text, extra_sections=("Dependencies",))
