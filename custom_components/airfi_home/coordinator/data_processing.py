"""Coordinator data processing for Modbus payloads."""

from dataclasses import dataclass
from typing import Any

from custom_components.airfi_home.api.register_map import MapVersion


@dataclass(frozen=True, slots=True)
class AirfiDeviceData:
    """Normalized device payload for coordinator consumers."""

    firmware_version: str
    modbus_register_version: str
    holding_registers: list[int]
    input_registers: list[int]

    @property
    def map_version(self) -> MapVersion:
        """Return the register map version as a tuple that compares in version order."""
        major, minor, patch = (int(part) for part in self.modbus_register_version.split("."))
        return major, minor, patch

    def input_register(self, address: int) -> int | None:
        """Return input register 3x<address>, or None when the poll did not reach it."""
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
