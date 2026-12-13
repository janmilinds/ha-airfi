"""Describe an entity by the Modbus register behind it and how the register's value becomes the entity's value."""

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from custom_components.airfi_home.api.register_map import MapVersion
    from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData


class RegisterType(StrEnum):
    """The two Modbus register tables the unit answers: read-only input registers and writable holding registers."""

    INPUT = "input"
    HOLDING = "holding"


@dataclass(frozen=True, kw_only=True)
class AirfiRegisterDescription[ValueT]:
    """Mixin for an entity description backed by one register, 3x<address> or 4x<address>.

    `min_map_version` is for a register the unit answers on older register maps but fills only from that map on;
    below it the register reads as if the poll did not reach it.
    """

    register_type: RegisterType
    address: int
    value_fn: Callable[[int], ValueT]
    min_map_version: MapVersion | None = None

    def raw_value(self, data: AirfiDeviceData) -> int | None:
        """Return the register as the unit reported it, or None when the poll did not reach it or the map is older."""
        if self.min_map_version is not None and data.map_version < self.min_map_version:
            return None
        if self.register_type is RegisterType.INPUT:
            return data.input_register(self.address)
        return data.holding_register(self.address)

    def value(self, data: AirfiDeviceData) -> ValueT | None:
        """Return the entity's value from the register, or None when the poll did not reach it."""
        raw = self.raw_value(data)
        return None if raw is None else self.value_fn(raw)

    def is_read(self, data: AirfiDeviceData) -> bool:
        """Return whether the unit reports the register, which decides whether the entity is created at all."""
        return self.raw_value(data) is not None


def is_on(raw: int) -> bool:
    """Return whether a 0/1 register is on."""
    return raw == 1


def signed_tenths(raw: int) -> float:
    """Return a signed 16-bit register in tenths, as the unit reports temperatures: 215 → 21.5, 65534 → -0.2."""
    signed = raw - 0x10000 if raw >= 0x8000 else raw
    return round(signed / 10, 1)
