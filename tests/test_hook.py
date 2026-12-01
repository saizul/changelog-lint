from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_pre_commit_hook_definition():
    text = (ROOT / ".pre-commit-hooks.yaml").read_text()
    assert "id: changelog-lint" in text
    assert "entry: changelog-lint check" in text
    assert "language: python" in text
