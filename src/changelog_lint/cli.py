"""Command line interface."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import lint, release_notes


def _read(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="changelog-lint", description="Lint Keep a Changelog files.")
    p.add_argument("--version", action="version", version=f"changelog-lint {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check a changelog")
    c.add_argument("file", nargs="?", default="CHANGELOG.md")
    c.add_argument("--format", choices=["text", "json"], default="text")
    c.add_argument("--require-links", action="store_true")
    c.add_argument("--expect-version", help="fail if this version has no entry (v prefix ok)")
    c.add_argument("--strict", action="store_true", help="warnings also fail")
    c.add_argument(
        "--extra-section",
        action="append",
        default=[],
        help="allow an extra ### section name (repeatable), e.g. Dependencies",
    )
    n = sub.add_parser("notes", help="print one version's release notes")
    n.add_argument("version")
    n.add_argument("file", nargs="?", default="CHANGELOG.md")
    args = p.parse_args(argv)
    try:
        text = _read(args.file)
    except OSError as exc:
        print(f"changelog-lint: {exc}", file=sys.stderr)
        return 2
    if args.cmd == "notes":
        try:
            sys.stdout.write(release_notes(text, args.version))
        except KeyError:
            print(f"changelog-lint: version {args.version} not found", file=sys.stderr)
            return 1
        return 0
    expect = args.expect_version.lstrip("v") if args.expect_version else None
    findings = lint(
        text,
        require_links=args.require_links,
        expect_version=expect,
        extra_sections=tuple(args.extra_section),
    )
    if args.format == "json":
        print(json.dumps([f.as_dict() for f in findings], indent=2))
    else:
        for f in findings:
            print(f"{args.file}:{f.line}: {f.level}: {f.message} [{f.code}]")
        if not findings:
            print(f"{args.file}: ok")
    failing = [f for f in findings if f.level == "error" or args.strict]
    return 1 if failing else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
