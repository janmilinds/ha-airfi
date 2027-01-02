"""Coordinator data processing for Modbus payloads."""

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any

from custom_components.airfi_home.api.register_map import MapVersion
from custom_components.airfi_home.api.registers import (
    AWAY_MODE,
    EMERGENCY_STOP,
    FAN_SPEED,
    FORCED_CONTROL,
    FORCED_CONTROL_STOP,
    MAP_VERSION,
    Register,
    RegisterTable,
)
from custom_components.airfi_home.api.version import version_tuple
from custom_components.airfi_home.coordinator.ventilation import VentilationState
from custom_components.airfi_home.utils.fan import AWAY_MODE_SPEED
from homeassistant.util import dt as dt_util


@dataclass(frozen=True, slots=True)
class AirfiDeviceData:
    """Normalized device payload for coordinator consumers."""

    firmware_version: str
    modbus_register_version: str
    holding_registers: list[int]
    input_registers: list[int]
    ventilation: VentilationState = field(default_factory=VentilationState)
    """Whether both fans turn, and why not, which takes more than one poll to tell; the coordinator fills it in."""
    polled_at: datetime = field(default_factory=dt_util.utcnow)
    """When the poll read the unit; a value written since then does not change it."""
    home_speed: int | None = None
    """The speed last reported or written at home, which the unit returns to from away mode; None until one is known."""
    polled_in_away_mode: bool = False
    """Whether FAN_SPEED still holds the speed of away mode although a write has ended away mode since the poll."""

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
    def fan_speed(self) -> int | None:
        """Return the speed the unit has, or returns to from away mode; None while it is not known."""
        return self.home_speed if self.speed_is_from_away_mode else self.value(FAN_SPEED)

    @property
    def speed_is_from_away_mode(self) -> bool:
        """Return whether FAN_SPEED holds the speed of away mode, which says nothing about the one at home."""
        in_away_mode = self.value(AWAY_MODE) is True and self.value(FAN_SPEED) == AWAY_MODE_SPEED
        return self.polled_in_away_mode or in_away_mode

    @property
    def last_home_speed(self) -> int | None:
        """Return the speed for the next data to keep as its home_speed: this one's, unless it is away or stopped."""
        at_home = self.value(AWAY_MODE) is False
        return (self.fan_speed if at_home else None) or self.home_speed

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
        """Return the data with the raw values in place of the reported ones, by holding register address.

        Ending away mode leaves its speed in FAN_SPEED until the next poll or a write of the speed.
        """
        holding_registers = [written.get(address, raw) for address, raw in enumerate(self.holding_registers, start=1)]
        return replace(
            self,
            holding_registers=holding_registers,
            home_speed=self.last_home_speed,
            polled_in_away_mode=self.speed_is_from_away_mode and FAN_SPEED.address not in written,
        )

    def is_on(self, register: Register[bool]) -> bool:
        """Return whether a 0/1 register is on; False when the unit does not report it."""
        return self.value(register) is True


def _register(registers: list[int], address: int) -> int | None:
    index = address - 1
    if not 0 <= index < len(registers):
        return None
    return registers[index]
