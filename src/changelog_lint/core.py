"""Parsing and checks for Keep a Changelog files."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import date

SECTIONS = ("Added", "Changed", "Deprecated", "Removed", "Fixed", "Security")
SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
H2_RE = re.compile(r"^##\s+(.*?)\s*$")
H3_RE = re.compile(r"^###\s+(.*?)\s*$")
VERSION_RE = re.compile(r"^\[?([^\]\s]+)\]?(?:\s+-\s+(\S+))?(?:\s+\[YANKED\])?$")
LINK_RE = re.compile(r"^\[([^\]]+)\]:\s+(\S+)")


@dataclass(frozen=True)
class Finding:
    line: int
    level: str  # "error" or "warning"
    code: str
    message: str

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


SemverKey = tuple[int, int, int, tuple[tuple[int, int | str], ...]]


def parse_semver(text: str) -> SemverKey:
    """Return a sortable key for a SemVer 2.0.0 string, or raise ValueError."""
    m = SEMVER_RE.match(text)
    if not m:
        raise ValueError(f"not a SemVer version: {text!r}")
    major, minor, patch, pre = int(m[1]), int(m[2]), int(m[3]), m[4]
    if pre is None:
        # A release sorts above every pre-release of the same version.
        return (major, minor, patch, ((2, 0),))
    parts: list[tuple[int, int | str]] = []
    for p in pre.split("."):
        parts.append((0, int(p)) if p.isdigit() else (1, p))
    return (major, minor, patch, ((1, 0), *parts))


@dataclass
class _Release:
    line: int
    name: str
    date: str | None
    sections: dict[str, int]
    items: int
    body: list[str]


def _parse(
    text: str, sections: tuple[str, ...] = SECTIONS
) -> tuple[list[_Release], dict[str, str], list[Finding], bool]:
    findings: list[Finding] = []
    releases: list[_Release] = []
    links: dict[str, str] = {}
    has_title = False
    current: _Release | None = None
    section: str | None = None
    section_items = 0
    in_code = False

    def close_section(line: int) -> None:
        if current is not None and section is not None and section_items == 0:
            findings.append(
                Finding(line, "error", "empty-section", f"section '{section}' is empty")
            )

    for no, raw in enumerate(text.splitlines(), start=1):
        line = raw.rstrip()
        if line.startswith("```"):
            in_code = not in_code
        if in_code:
            if current is not None:
                current.body.append(raw)
            continue
        if line.startswith("# ") and not has_title and current is None:
            has_title = True
            if line[2:].strip().lower() != "changelog":
                findings.append(Finding(no, "warning", "title", "title should be '# Changelog'"))
            continue
        m_link = LINK_RE.match(line)
        if m_link:
            links[m_link[1].lower()] = m_link[2]
            continue
        m2 = H2_RE.match(line)
        if m2:
            close_section(no)
            section, section_items = None, 0
            vm = VERSION_RE.match(m2[1])
            if not vm:
                findings.append(Finding(no, "error", "heading", f"cannot parse heading '{m2[1]}'"))
                current = None
                continue
            current = _Release(no, vm[1], vm[2], {}, 0, [])
            releases.append(current)
            continue
        m3 = H3_RE.match(line)
        if m3 and current is not None:
            close_section(no)
            section, section_items = m3[1], 0
            current.body.append(raw)
            if section not in SECTIONS:
                hint = next(
                    (s for s in SECTIONS if s.lower().startswith(section.lower()[:3])), None
                )
                extra = f" (did you mean '{hint}'?)" if hint else ""
                findings.append(
                    Finding(no, "error", "section-name", f"unknown section '{section}'{extra}")
                )
            if section in current.sections:
                findings.append(
                    Finding(no, "error", "duplicate-section", f"section '{section}' repeated")
                )
            current.sections[section] = no
            continue
        if current is not None:
            current.body.append(raw)
            if re.match(r"^\s*[-*+]\s+\S", line):
                current.items += 1
                if section is None:
                    findings.append(
                        Finding(no, "warning", "orphan-item", "list item outside a ### section")
                    )
                else:
                    section_items += 1
    close_section(len(text.splitlines()) + 1)
    return releases, links, findings, has_title


def lint(
    text: str,
    *,
    today: date | None = None,
    require_links: bool = False,
    expect_version: str | None = None,
    extra_sections: tuple[str, ...] = (),
) -> list[Finding]:
    """Check a changelog and return findings sorted by line."""
    today = today or date.today()
    releases, links, findings, has_title = _parse(text, SECTIONS + tuple(extra_sections))
    if not has_title:
        findings.append(Finding(1, "warning", "title", "missing '# Changelog' title"))
    seen: dict[str, int] = {}
    prev_key: SemverKey | None = None
    prev_date: date | None = None
    prev_name = ""
    for i, rel in enumerate(releases):
        key_name = rel.name.lower()
        if key_name == "unreleased":
            if i != 0:
                findings.append(
                    Finding(rel.line, "error", "unreleased-position", "[Unreleased] must be first")
                )
            if rel.date:
                findings.append(
                    Finding(rel.line, "error", "unreleased-date", "[Unreleased] has a date")
                )
            continue
        if key_name in seen:
            findings.append(
                Finding(
                    rel.line, "error", "duplicate-version", f"{rel.name} also on {seen[key_name]}"
                )
            )
        seen[key_name] = rel.line
        try:
            key = parse_semver(rel.name)
        except ValueError:
            findings.append(Finding(rel.line, "error", "semver", f"'{rel.name}' is not SemVer"))
            key = None
        if key is not None and prev_key is not None and key >= prev_key:
            findings.append(
                Finding(rel.line, "error", "order", f"{rel.name} should come after {prev_name}")
            )
        if key is not None:
            prev_key, prev_name = key, rel.name
        if not rel.date:
            findings.append(Finding(rel.line, "error", "date", f"{rel.name} has no date"))
        else:
            try:
                d = date.fromisoformat(rel.date)
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", rel.date):
                    raise ValueError
            except ValueError:
                findings.append(
                    Finding(rel.line, "error", "date", f"'{rel.date}' is not YYYY-MM-DD")
                )
            else:
                if d > today:
                    findings.append(
                        Finding(rel.line, "error", "future-date", f"{rel.name} is dated {d}")
                    )
                if prev_date is not None and d > prev_date:
                    findings.append(
                        Finding(rel.line, "warning", "date-order", f"{rel.name} newer than above")
                    )
                prev_date = d
        if rel.items == 0:
            findings.append(
                Finding(rel.line, "warning", "no-entries", f"{rel.name} has no entries")
            )
        if require_links and key_name not in links:
            findings.append(
                Finding(rel.line, "error", "missing-link", f"no link reference for [{rel.name}]")
            )
    if expect_version and expect_version.lower() not in seen:
        findings.append(
            Finding(1, "error", "expected-version", f"no entry for version {expect_version}")
        )
    return sorted(findings, key=lambda f: (f.line, f.code))


def release_notes(text: str, version: str) -> str:
    """Return the body of one version's entry, without its heading."""
    releases, _, _, _ = _parse(text)
    for rel in releases:
        if rel.name.lower() == version.lower().lstrip("v") or rel.name.lower() == version.lower():
            return "\n".join(rel.body).strip() + "\n"
    raise KeyError(version)
