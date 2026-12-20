"""Test rewriting Airfi's description of a firmware for the update dialog."""

import pytest

from custom_components.airfi_home.entity_utils.firmware_notes import RELEASE_NOTES_MAX_LENGTH, release_notes

# Airfi's description of firmware 4.3.3, as the server sent it on 2026-12-19.
DESCRIPTION_4_3_3 = (
    "Version 4.3.3\n-Bugfixes\n-Communication improvements\n\n"
    "Version 4.3.2\n-Bugfixes\n\n"
    "Version 4.3.0\n-Bugfixes and various improvements\n\n"
    "Version 4.2.0\n-Communication updates\n-Bugfixes\n-Various improvements and updates\n\n"
    "Version 4.1.0\n-Bugfixes\n-Support for Airfi Modbus Register 3.6\n-Various improvements and updates\n\n"
    "Version 4.0.1\n-Bugfixes\n\n"
    "Version 4.0.0\n-Support for learning external RH-sensor\n-Support for Modbus sensors\n-Support for Multisensor\n"
    "-Various improvements and updates\n-Bugfixes\n-Added support for Airfi Modbus Register 3.4\n-Cloud updates"
)

# Airfi's description of firmware 2.9.3, the older shape: Finnish text, then items indented with a tab.
INTRO_2_9_3 = (
    "Versio 2.9.3 tuo ilmanvaihtokoneille parannuksia. "  # codespell:ignore versio
    "Suosittelemme päivittämään ilmanvaihtokoneesi ohjelman."
)
DESCRIPTION_2_9_3 = (
    f"{INTRO_2_9_3}\n\n \tBugfixes\n \tSupport for Airfi Modbus Register 2.4\n \ti1/Alarm A mode (Alarm/Home-Away)\n"
)


@pytest.mark.unit
def test_sections_newer_than_the_installed_firmware() -> None:
    """Each version Airfi describes becomes a bold line and a Markdown list; older ones are left out."""
    assert release_notes(DESCRIPTION_4_3_3, "4.1.0") == (
        "**4.3.3**\n\n- Bugfixes\n- Communication improvements\n\n"
        "**4.3.2**\n\n- Bugfixes\n\n"
        "**4.3.0**\n\n- Bugfixes and various improvements\n\n"
        "**4.2.0**\n\n- Communication updates\n- Bugfixes\n- Various improvements and updates"
    )


@pytest.mark.unit
def test_a_section_in_sentences_is_shown() -> None:
    """Under a version line, plain text describes a change as well as a list does."""
    assert release_notes("Version 4.4.0\nImproves boost mode.", "4.3.3") == "**4.4.0**\n\nImproves boost mode."


@pytest.mark.unit
def test_no_newer_section_gives_no_notes() -> None:
    """A description that stops at the installed version has nothing to say about the update."""
    assert release_notes("Version 4.3.3\n-Bugfixes", "4.3.3") is None


@pytest.mark.unit
def test_older_shape_keeps_its_text_and_items() -> None:
    """Without "Version" lines, the whole text is shown, its tab-indented lines as a list."""
    assert release_notes(DESCRIPTION_2_9_3, "2.9.2") == (
        f"{INTRO_2_9_3}\n\n- Bugfixes\n- Support for Airfi Modbus Register 2.4\n- i1/Alarm A mode (Alarm/Home-Away)"
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    "description",
    ["", "\n\n", "BB", f"{INTRO_2_9_3}\n\n", "Version 4.3.3\n-\n- \n"],
    ids=["empty", "blank lines", "no items", "text only", "empty items"],
)
def test_a_description_without_changes_gives_no_notes(description: str) -> None:
    """Airfi has published empty and placeholder descriptions; the dialog then shows only how to install."""
    assert release_notes(description, "4.0.0") is None


@pytest.mark.unit
def test_text_before_the_first_section_is_left_out_with_a_known_version() -> None:
    """Only the sections that are newer are certain to be about the update."""
    assert release_notes("Recommended for all units\n\nVersion 4.3.3\n-Bugfixes", "4.1.0") == "**4.3.3**\n\n- Bugfixes"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("item", "shown"),
    [
        ("-*Faster* [boost](https://example.com)", r"- \*Faster\* \[boost\](https://example.com)"),
        ("-<b>bold</b> # | ~ `code` _x_", r"- \<b\>bold\</b\> \# \| \~ \`code\` \_x\_"),
        ("-1. first", r"- 1\. first"),
        ("-+ plus", r"- \+ plus"),
        ("--double dash", "- double dash"),
        ("- -nested", r"- \-nested"),
        ("- ---", r"- \---"),
        ("  -   spaced  ", "- spaced"),
    ],
    ids=["emphasis and link", "html and symbols", "number", "plus", "double dash", "nested dash", "rule", "spaces"],
)
def test_airfi_text_is_shown_as_written(item: str, shown: str) -> None:
    """Characters Markdown would turn into formatting, links or a nested list are escaped."""
    assert release_notes(f"Version 4.3.3\n{item}", "4.1.0") == f"**4.3.3**\n\n{shown}"


@pytest.mark.unit
def test_long_text_stops_before_the_section_that_does_not_fit() -> None:
    """The dialog shows the newest sections whole and marks that more was left out."""
    item = "-" + "x" * 70
    section = "\n".join(["Version {}.0.0", *[item] * 20])
    description = "\n\n".join(section.format(major) for major in range(9, 4, -1))

    notes = release_notes(description, "4.0.0")

    assert notes is not None
    assert len(notes) <= RELEASE_NOTES_MAX_LENGTH + 3
    assert notes.endswith("\n\n…")
    assert "**8.0.0**" in notes
    assert "**5.0.0**" not in notes


@pytest.mark.unit
def test_a_section_longer_than_the_limit_is_cut_at_a_line() -> None:
    """One very long section is still shown, up to the last whole line that fits."""
    description = "Version 5.0.0\n" + "\n".join(f"-change {number:04d}" for number in range(1000))

    notes = release_notes(description, "4.0.0")

    assert notes is not None
    assert len(notes) <= RELEASE_NOTES_MAX_LENGTH + 3
    assert notes.startswith("**5.0.0**\n\n- change 0000\n")
    assert notes.endswith("\n\n…")
    assert notes.splitlines()[-3].startswith("- change ")
    assert len(notes.splitlines()[-3]) == len("- change 0000")


@pytest.mark.unit
def test_a_heading_may_end_in_a_colon() -> None:
    """A colon after the version still starts a section, so its changes are not dropped with the older ones."""
    assert release_notes("Version 5.0.0:\n-Fix\nVersion 4.9.0\n-Old", "4.9.0") == "**5.0.0**\n\n- Fix"


@pytest.mark.unit
def test_text_without_a_line_break_within_the_limit_is_cut_at_the_limit() -> None:
    """A long paragraph with no line break to stop at still stays within the limit."""
    notes = release_notes("Intro " + "word " * 1200 + "\n\tBugfix", "4.0.0")

    assert notes is not None
    assert len(notes) <= RELEASE_NOTES_MAX_LENGTH + 3
    assert notes.endswith("\n\n…")


@pytest.mark.unit
def test_a_first_item_longer_than_the_limit_is_shown_in_part() -> None:
    """The dialog never shows a version heading alone."""
    notes = release_notes("Version 5.0.0\n-" + "x" * 5000, "4.0.0")

    assert notes is not None
    assert notes.startswith("**5.0.0**\n\n- xxx")
    assert len(notes) <= RELEASE_NOTES_MAX_LENGTH + 3
