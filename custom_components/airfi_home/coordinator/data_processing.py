"""Coordinator data processing for Modbus payloads."""

from dataclasses import dataclass
from typing import Any

from custom_components.airfi_home.api.register_map import INPUT_REGISTERS_FILLED_FROM_MAP, MapVersion
from custom_components.airfi_home.utils import version_tuple
from custom_components.airfi_home.utils.fan import (
    FORCED_CONTROL_STOP,
    HOLDING_REGISTER_FAN_SPEED,
    HOLDING_REGISTER_FORCED_CONTROL,
)


@dataclass(frozen=True, slots=True)
class AirfiDeviceData:
    """Normalized device payload for coordinator consumers."""

    firmware_version: str
    modbus_register_version: str
    holding_registers: list[int]
    input_registers: list[int]
    ventilation_running: bool = True
    """Whether both fans turn, which takes more than one poll to tell; the coordinator fills it in."""

    @property
    def forced_stop(self) -> bool:
        """Return whether the unit's forced emergency stop is on, which a speed alone does not release."""
        return self.holding_register(HOLDING_REGISTER_FORCED_CONTROL) == FORCED_CONTROL_STOP

    @property
    def stopped_by_speed(self) -> bool:
        """Return whether the fans are stopped by speed 0, which any other speed releases."""
        return self.holding_register(HOLDING_REGISTER_FAN_SPEED) == 0

    @property
    def stopped_by_command(self) -> bool:
        """Return whether a Modbus write stopped the fans: speed 0 or the forced emergency stop."""
        return self.forced_stop or self.stopped_by_speed

    @property
    def map_version(self) -> MapVersion:
        """Return the register map version from 3x00003, as a tuple that compares in version order."""
        return version_tuple(_register(self.input_registers, 3) or 0)

    def input_register(self, address: int) -> int | None:
        """Return input register 3x<address>, or None when the poll did not reach it or the map leaves it at 0."""
        filled_from = INPUT_REGISTERS_FILLED_FROM_MAP.get(address)
        if filled_from is not None and self.map_version < filled_from:
            return None
        return _register(self.input_registers, address)

    def holding_register(self, address: int) -> int | None:
        """Return holding register 4x<address>, or None when the poll did not reach it."""
        return _register(self.holding_registers, address)


def _register(registers: list[int], address: int) -> int | None:
    index = address - 1
    if not 0 <= index < len(registers):
        return None
    return registers[index]


def parse_device_data(raw_data: dict[str, Any]) -> AirfiDeviceData:
    """Parse raw Modbus payload from API client into typed structure."""
    input_registers = [int(value) for value in raw_data.get("input_registers", [])]
    holding_registers = [int(value) for value in raw_data.get("holding_registers", [])]

    return AirfiDeviceData(
        firmware_version=str(raw_data.get("firmware_version", "0.0.0")),
        modbus_register_version=str(raw_data.get("modbus_register_version", "0.0.0")),
        holding_registers=holding_registers,
        input_registers=input_registers,
    )
