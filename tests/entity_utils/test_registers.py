"""Test the conversions register descriptions use."""

import pytest

from custom_components.airfi_home.entity_utils.registers import is_on, signed_tenths


@pytest.mark.unit
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param(215, 21.5, id="positive"),
        pytest.param(0, 0.0, id="zero"),
        pytest.param(65534, -0.2, id="just below zero"),
        pytest.param(62804, -273.2, id="sensor missing"),
        pytest.param(32768, -3276.8, id="most negative"),
        pytest.param(32767, 3276.7, id="most positive"),
    ],
)
def test_signed_tenths(raw: int, expected: float) -> None:
    """A register in tenths is a signed 16-bit value, so the upper half of the range is negative."""
    assert signed_tenths(raw) == expected


@pytest.mark.unit
@pytest.mark.parametrize(("raw", "expected"), [(0, False), (1, True), (2, False)])
def test_is_on(raw: int, expected: bool) -> None:
    """Only 1 is on in a 0/1 register."""
    assert is_on(raw) is expected
