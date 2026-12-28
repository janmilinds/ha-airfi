"""Coordinator data processing for Modbus payloads."""

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any

from custom_components.airfi_home.api.register_map import MapVersion
from custom_components.airfi_home.api.registers import (
    EMERGENCY_STOP,
    FAN_SPEED,
    FORCED_CONTROL,
    MAP_VERSION,
    Register,
    RegisterTable,
)
from custom_components.airfi_home.api.version import version_tuple
from custom_components.airfi_home.utils.fan import FORCED_CONTROL_STOP
from homeassistant.util import dt as dt_util


@dataclass(frozen=True, slots=True)
class AirfiDeviceData:
    """Normalized device payload for coordinator consumers."""

    firmware_version: str
    modbus_register_version: str
    holding_registers: list[int]
    input_registers: list[int]
    ventilation_running: bool = True
    """Whether both fans turn, which takes more than one poll to tell; the coordinator fills it in."""
    polled_at: datetime = field(default_factory=dt_util.utcnow)
    """When the poll read the unit; a value written since then does not change it."""

    @property
    def emergency_stop(self) -> bool:
        """Return whether the unit's emergency stop is on, which a speed alone does not release.

        No register shows whether a command, the emergency stop circuit or an alarm turned it on.
        """
        return self.value(FORCED_CONTROL) == FORCED_CONTROL_STOP or self.is_on(EMERGENCY_STOP)

    @property
    def stopped_by_speed(self) -> bool:
        """Return whether the fans are stopped by speed 0, which any other speed releases.

        The speed also reads 0 during an emergency stop, whatever was written to it.
        """
        return self.value(FAN_SPEED) == 0 and not self.emergency_stop

    @property
    def stopped(self) -> bool:
        """Return whether speed 0 or the unit's emergency stop keeps the fans stopped."""
        return self.emergency_stop or self.stopped_by_speed

    @property
    def map_version(self) -> MapVersion:
        """Return the register map version from 3x00003, as a tuple that compares in version order."""
        return version_tuple(self.raw(MAP_VERSION) or 0)

    def raw(self, register: Register[Any]) -> int | None:
        """Return the register as reported, or None when the poll did not reach it or the map leaves it at 0."""
        if register.filled_from is not None and self.map_version < register.filled_from:
            return None
        registers = self.input_registers if register.table is RegisterTable.INPUT else self.holding_registers
        return _register(registers, register.address)

    def value[ValueT](self, register: Register[ValueT]) -> ValueT | None:
        """Return the value the register stands for, or None when the unit does not report it."""
        raw = self.raw(register)
        return None if raw is None else register.decode(raw)

    def with_written(self, written: Mapping[int, int]) -> AirfiDeviceData:
        """Return the data with the raw values in place of the reported ones, by holding register address."""
        holding_registers = [written.get(address, raw) for address, raw in enumerate(self.holding_registers, start=1)]
        return replace(self, holding_registers=holding_registers)

    def is_on(self, register: Register[bool]) -> bool:
        """Return whether a 0/1 register is on; False when the unit does not report it."""
        return self.value(register) is True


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
