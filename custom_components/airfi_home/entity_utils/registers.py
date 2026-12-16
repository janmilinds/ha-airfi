"""Describe an entity by the Modbus register behind it and how the register's value becomes the entity's value."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData


class RegisterType(StrEnum):
    """The two Modbus register tables of the unit: read-only input registers and writable holding registers."""

    INPUT = "input"
    HOLDING = "holding"


@dataclass(frozen=True, kw_only=True)
class AirfiRegisterDescription[ValueT]:
    """Mixin for an entity description backed by one register, 3x<address> or 4x<address>."""

    register_type: RegisterType
    address: int
    value_fn: Callable[[int], ValueT]
    needs_reading_of: int | None = None
    """Input register of a sensor the unit may not have, which the entity is no use without.

    The entity is created only where the unit reports that register, and enabled by default only when it reads more
    than 0 at setup, as a fitted sensor does.
    """

    def raw_value(self, data: AirfiDeviceData) -> int | None:
        """Return the register as the unit reported it, or None when the unit does not report it."""
        if self.register_type is RegisterType.INPUT:
            return data.input_register(self.address)
        return data.holding_register(self.address)

    def value(self, data: AirfiDeviceData) -> ValueT | None:
        """Return the entity's value from the register, or None when the unit does not report it."""
        raw = self.raw_value(data)
        return None if raw is None else self.value_fn(raw)

    def is_read(self, data: AirfiDeviceData) -> bool:
        """Return whether the unit reports the register, which decides whether the entity is created at all."""
        if self.needs_reading_of is not None and data.input_register(self.needs_reading_of) is None:
            return False
        return self.raw_value(data) is not None

    def has_reading(self, data: AirfiDeviceData) -> bool:
        """Return whether the sensor the entity needs reads more than 0; always True for an entity that needs none."""
        return self.needs_reading_of is None or bool(data.input_register(self.needs_reading_of))


def descriptions_for_unit[DescriptionT: AirfiRegisterDescription[Any]](
    descriptions: Iterable[DescriptionT], data: AirfiDeviceData
) -> list[DescriptionT]:
    """Return the descriptions whose register the unit reports, disabled by default where a sensor they need reads 0."""

    def _for_unit(description: DescriptionT) -> DescriptionT:
        """Return the description, disabled by default when the sensor it needs reads 0."""
        if description.has_reading(data):
            return description
        return replace(description, entity_registry_enabled_default=False)  # type: ignore[call-arg]  # Each is also an EntityDescription.

    return [_for_unit(description) for description in descriptions if description.is_read(data)]


def is_on(raw: int) -> bool:
    """Return whether a 0/1 register is on."""
    return raw == 1


def unless_zero(raw: int) -> int | None:
    """Return the register, or None while it reads 0, as a reading does from a sensor the unit does not have."""
    return raw or None


def bit(n: int) -> Callable[[int], bool]:
    """Return a converter that reads bit n of a bitmask register, so bit 3 of 10 is on."""

    def _bit(raw: int) -> bool:
        return bool(raw >> n & 1)

    return _bit


def signed_tenths(raw: int) -> float:
    """Return a signed 16-bit register in tenths, as the unit reports temperatures: 215 → 21.5, 65534 → -0.2."""
    signed = raw - 0x10000 if raw >= 0x8000 else raw
    return round(signed / 10, 1)
