"""Airfi's description of a firmware, rewritten as Markdown for Home Assistant's update dialog."""

from dataclasses import dataclass
from itertools import groupby
from operator import itemgetter
import re

from awesomeversion import AwesomeVersion

RELEASE_NOTES_MAX_LENGTH = 4000

_HEADING_PATTERN = re.compile(r"version\s+(\d+\.\d+\.\d+):?", re.ASCII | re.IGNORECASE)
_DASH_ITEM_PATTERN = re.compile(r"\s*-+(.*)")
_MARKDOWN_PATTERN = re.compile(r"([\\`*_\[\]<>#|~])")
_LIST_MARKER_PATTERN = re.compile(r"^(\d*)([.)+-])")


@dataclass(slots=True)
class _Section:
    version: str | None
    lines: list[tuple[bool, str]]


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
            sections.append(_Section(heading[1], []))
        elif dash_item := _DASH_ITEM_PATTERN.fullmatch(line):
            if text := dash_item[1].strip():
                sections[-1].lines.append((True, _escape(text)))
        else:
            # Airfi's older descriptions indent their items with a tab instead of starting them with a dash.
            sections[-1].lines.append((line[0].isspace(), _escape(line.strip())))
    return [section for section in sections if section.version or section.lines]


def _lists_changes(section: _Section) -> bool:
    """Return whether the section describes a change: any text under a version, a list item in text without one."""
    return bool(section.lines) if section.version else any(is_item for is_item, _ in section.lines)


def _markdown(section: _Section) -> str:
    blocks = [f"**{section.version}**"] if section.version else []
    for is_item, lines in groupby(section.lines, key=itemgetter(0)):
        texts = [text for _, text in lines]
        if is_item:
            blocks.append("\n".join(f"- {text}" for text in texts))
        else:
            blocks.extend(texts)
    return "\n\n".join(blocks)


def _shortened(text: str) -> str:
    """Return a section too long to show whole, up to its last line that fits, or cut at the limit when none does."""
    end = text.rfind("\n", 0, RELEASE_NOTES_MAX_LENGTH)
    kept = text[:end].rstrip() if end > 0 else ""
    if not kept or (kept.startswith("**") and "\n" not in kept):
        kept = text[:RELEASE_NOTES_MAX_LENGTH].rstrip()
    return kept


def release_notes(description: str, installed_version: str) -> str | None:
    """Return Airfi's description of what changed since the installed firmware, as Markdown.

    A description in sections ("Version 4.3.3" followed by "-Bugfixes" lines) keeps the sections newer than the
    installed version, compared as Home Assistant compares the update's versions; any other text is kept whole. The
    result stops before the section that would take it past RELEASE_NOTES_MAX_LENGTH, and is None when what is kept
    describes no change.
    """
    sections = _sections(description)
    if any(section.version for section in sections):
        sections = [
            section for section in sections if section.version and AwesomeVersion(section.version) > installed_version
        ]
    if not any(_lists_changes(section) for section in sections):
        return None
    notes = ""
    for section in sections:
        text = _markdown(section)
        candidate = f"{notes}\n\n{text}" if notes else text
        if len(candidate) > RELEASE_NOTES_MAX_LENGTH:
            return f"{notes or _shortened(text)}\n\n…"
        notes = candidate
    return notes
