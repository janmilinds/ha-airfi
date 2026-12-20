"""Airfi's description of a firmware, rewritten as Markdown for Home Assistant's update dialog."""

from dataclasses import dataclass
import re

RELEASE_NOTES_MAX_LENGTH = 4000

_HEADING_PATTERN = re.compile(r"version\s+(\d+)\.(\d+)\.(\d+)", re.ASCII | re.IGNORECASE)
_DASH_ITEM_PATTERN = re.compile(r"\s*-+\s*(.*)")
_MARKDOWN_PATTERN = re.compile(r"([\\`*_\[\]<>#|~])")
_LIST_MARKER_PATTERN = re.compile(r"^(\d*)([.)+])")

type _Version = tuple[int, int, int]


@dataclass(slots=True)
class _Section:
    version: _Version | None
    lines: list[tuple[bool, str]]


def _parse_version(version: str | None) -> _Version | None:
    parts = (version or "").split(".")
    if len(parts) != 3 or not all(part.isdecimal() for part in parts):
        return None
    return int(parts[0]), int(parts[1]), int(parts[2])


def _escape(text: str) -> str:
    """Return the text so that Markdown shows it as it is, with no formatting, link or list of its own."""
    return _LIST_MARKER_PATTERN.sub(r"\1\\\2", _MARKDOWN_PATTERN.sub(r"\\\1", text))


def _sections(description: str) -> list[_Section]:
    """Split the description at its "Version a.b.c" lines; text before the first one is a section without a version."""
    sections = [_Section(None, [])]
    for line in description.splitlines():
        if not line.strip():
            continue
        if heading := _HEADING_PATTERN.fullmatch(line.strip()):
            sections.append(_Section((int(heading[1]), int(heading[2]), int(heading[3])), []))
        elif dash_item := _DASH_ITEM_PATTERN.fullmatch(line):
            if text := dash_item[1].strip():
                sections[-1].lines.append((True, _escape(text)))
        else:
            # Airfi's older descriptions indent their items with a tab instead of starting them with a dash.
            sections[-1].lines.append((line[0].isspace(), _escape(line.strip())))
    return [section for section in sections if section.version or section.lines]


def _markdown(section: _Section) -> str:
    blocks = [f"**{'.'.join(str(part) for part in section.version)}**"] if section.version else []
    previous_is_item = False
    for is_item, text in section.lines:
        if is_item and previous_is_item:
            blocks[-1] += f"\n- {text}"
        else:
            blocks.append(f"- {text}" if is_item else text)
        previous_is_item = is_item
    return "\n\n".join(blocks)


def release_notes(description: str, installed_version: str | None) -> str | None:
    """Return Airfi's description of what changed since the installed firmware, as Markdown.

    A description in sections ("Version 4.3.3" followed by "-Bugfixes" lines) keeps the sections newer than the
    installed version; any other text, or an unknown installed version, keeps all of it. The result stops before the
    section that would take it past RELEASE_NOTES_MAX_LENGTH, and is None when what is kept lists no change.
    """
    sections = _sections(description)
    installed = _parse_version(installed_version)
    if installed and any(section.version for section in sections):
        sections = [section for section in sections if section.version and section.version > installed]
    if not any(is_item for section in sections for is_item, _ in section.lines):
        return None
    notes = ""
    for section in sections:
        text = _markdown(section)
        if notes and len(notes) + len(text) + 2 > RELEASE_NOTES_MAX_LENGTH:
            return f"{notes}\n\n…"
        if len(text) > RELEASE_NOTES_MAX_LENGTH:
            return f"{text[: text.rfind(chr(10), 0, RELEASE_NOTES_MAX_LENGTH)]}\n\n…"
        notes = f"{notes}\n\n{text}" if notes else text
    return notes
