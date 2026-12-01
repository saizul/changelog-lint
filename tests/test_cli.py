import json

from changelog_lint.cli import main

GOOD = "# Changelog\n\n## [1.0.0] - 2026-01-01\n\n### Added\n\n- One\n"


def write(tmp_path, text):
    p = tmp_path / "CHANGELOG.md"
    p.write_text(text)
    return str(p)


def test_check_ok(tmp_path, capsys):
    assert main(["check", write(tmp_path, GOOD)]) == 0
    assert "ok" in capsys.readouterr().out


def test_check_error_exit(tmp_path, capsys):
    assert main(["check", write(tmp_path, GOOD.replace("Added", "Adds"))]) == 1
    assert "section-name" in capsys.readouterr().out


def test_json(tmp_path, capsys):
    main(["check", write(tmp_path, GOOD.replace("2026-01-01", "x")), "--format", "json"])
    data = json.loads(capsys.readouterr().out)
    assert data[0]["code"] == "date"


def test_strict_warnings(tmp_path):
    path = write(tmp_path, GOOD.replace("# Changelog", "# Log"))
    assert main(["check", path]) == 0
    assert main(["check", path, "--strict"]) == 1


def test_expect_version_with_v(tmp_path):
    path = write(tmp_path, GOOD)
    assert main(["check", path, "--expect-version", "v1.0.0"]) == 0
    assert main(["check", path, "--expect-version", "v2.0.0"]) == 1


def test_notes(tmp_path, capsys):
    path = write(tmp_path, GOOD)
    assert main(["notes", "1.0.0", path]) == 0
    assert "- One" in capsys.readouterr().out
    assert main(["notes", "3.0.0", path]) == 1


def test_missing_file(tmp_path):
    assert main(["check", str(tmp_path / "nope.md")]) == 2


def test_stdin(monkeypatch, capsys):
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO(GOOD))
    assert main(["check", "-"]) == 0


def test_extra_section_flag(tmp_path):
    path = write(tmp_path, GOOD.replace("Added", "Dependencies"))
    assert main(["check", path]) == 1
    assert main(["check", path, "--extra-section", "Dependencies"]) == 0
