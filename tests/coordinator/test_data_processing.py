"""Test the coordinator's device data."""

import pytest

from custom_components.airfi_home.api.registers import SUPPLY_FAN_ROTATION_SPEED
from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData


def _data(map_register: int, register_count: int) -> AirfiDeviceData:
    input_registers = [0] * register_count
    input_registers[2] = map_register
    if register_count >= 21:
        input_registers[20] = 779
    return AirfiDeviceData(
        firmware_version="4.3.3",
        modbus_register_version="",
        holding_registers=[],
        input_registers=input_registers,
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    ("map_register", "register_count", "expected"),
    [
        pytest.param(280, 40, None, id="older map leaves it at 0"),
        pytest.param(300, 40, 779, id="first map that fills it"),
        pytest.param(360, 40, 779, id="newer map"),
        pytest.param(360, 20, None, id="poll ends before it"),
    ],
)
def test_register_filled_from_a_later_map(map_register: int, register_count: int, expected: int | None) -> None:
    """A register an older map answers but leaves at 0 reads as unreported there."""
    assert _data(map_register, register_count).value(SUPPLY_FAN_ROTATION_SPEED) == expected


@pytest.mark.unit
def test_zero_is_a_value_on_a_map_that_fills_the_register() -> None:
    """A stopped fan reads 0 rpm, which is a value and not an unreported register."""
    data = _data(360, 40)
    data.input_registers[20] = 0

    assert data.value(SUPPLY_FAN_ROTATION_SPEED) == 0
