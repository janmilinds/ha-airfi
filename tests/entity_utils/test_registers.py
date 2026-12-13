"""Test the conversions register descriptions use."""

import pytest

from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
from custom_components.airfi_home.entity_utils.registers import (
    AirfiRegisterDescription,
    RegisterType,
    is_on,
    signed_tenths,
)

FAN_ROTATION_SPEED = AirfiRegisterDescription(
    register_type=RegisterType.INPUT, address=21, value_fn=int, min_map_version=(3, 0, 0)
)


def _data(map_version: str, input_registers: list[int]) -> AirfiDeviceData:
    return AirfiDeviceData(
        firmware_version="4.3.3",
        modbus_register_version=map_version,
        holding_registers=[],
        input_registers=input_registers,
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    ("map_version", "expected"),
    [
        pytest.param("2.8.0", None, id="older map reads as unreported"),
        pytest.param("3.0.0", 779, id="minimum map"),
        pytest.param("3.6.0", 779, id="newer map"),
    ],
)
def test_min_map_version(map_version: str, expected: int | None) -> None:
    """A register the unit fills only from a map on has no value, and no entity, on an older map."""
    data = _data(map_version, [0] * 20 + [779])

    assert FAN_ROTATION_SPEED.value(data) == expected
    assert FAN_ROTATION_SPEED.is_read(data) is (expected is not None)


@pytest.mark.unit
def test_min_map_version_still_needs_the_register() -> None:
    """A new enough map whose poll ends before the register has no value either."""
    assert FAN_ROTATION_SPEED.value(_data("3.6.0", [0] * 20)) is None


@pytest.mark.unit
def test_zero_is_a_value() -> None:
    """A stopped fan reads 0 rpm, which is a value and not an unreported register."""
    data = _data("3.6.0", [0] * 21)

    assert FAN_ROTATION_SPEED.value(data) == 0
    assert FAN_ROTATION_SPEED.is_read(data) is True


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
