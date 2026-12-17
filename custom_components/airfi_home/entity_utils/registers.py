"""Describe an entity by the Modbus register behind it and how the register's value becomes the entity's value."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from custom_components.airfi_home.entity_utils.enabling import async_add_entities_enabled_when_ready
from homeassistant.core import callback
from homeassistant.helpers.entity import EntityDescription

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator import AirfiDataUpdateCoordinator
    from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
    from custom_components.airfi_home.entity import AirfiEntity
    from homeassistant.const import Platform
    from homeassistant.helpers.entity_platform import AddEntitiesCallback


class RegisterType(StrEnum):
    """The two Modbus register tables of the unit: read-only input registers and writable holding registers."""

    INPUT = "input"
    HOLDING = "holding"


@dataclass(frozen=True, kw_only=True)
class AirfiRegisterDescription[ValueT](EntityDescription):
    """Entity description backed by one register, 3x<address> or 4x<address>, mixed into a platform's description."""

    register_type: RegisterType
    address: int
    value_fn: Callable[[int], ValueT]
    needs_reading_of: int | None = None
    """Input register of a sensor the unit may not have, which the entity is no use without.

    The entity is created only where the unit reports that register, starts disabled while it reads 0, and is enabled
    once it reads more, as a fitted sensor does. A description disabled by default stays so.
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


@callback
def async_add_register_entities[DescriptionT: AirfiRegisterDescription[Any]](
    coordinator: AirfiDataUpdateCoordinator,
    async_add_entities: AddEntitiesCallback,
    platform: Platform,
    entity_class: Callable[[AirfiDataUpdateCoordinator, DescriptionT], AirfiEntity],
    descriptions: Iterable[DescriptionT],
) -> None:
    """Add an entity for each register the unit reports; one that needs a sensor is enabled once the sensor reads."""
    data = coordinator.data
    always: list[DescriptionT] = []
    with_reading: list[tuple[DescriptionT, Callable[[AirfiDeviceData], bool]]] = []
    for description in descriptions:
        if not description.is_read(data):
            continue
        if description.needs_reading_of is None or not description.entity_registry_enabled_default:
            always.append(description)
        else:
            with_reading.append((description, description.has_reading))
    async_add_entities(entity_class(coordinator, description) for description in always)
    async_add_entities_enabled_when_ready(coordinator, async_add_entities, platform, entity_class, with_reading)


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
