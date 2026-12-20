"""Describe an entity by the Modbus register behind it and how the register's value becomes the entity's value."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from custom_components.airfi_home.api.registers import Register
from custom_components.airfi_home.entity_utils.enabling import async_add_entities_enabled_when_ready
from homeassistant.core import callback
from homeassistant.helpers.entity import EntityDescription

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator import AirfiDataUpdateCoordinator
    from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
    from custom_components.airfi_home.entity import AirfiEntity
    from homeassistant.const import Platform
    from homeassistant.helpers.entity_platform import AddEntitiesCallback


def _as_decoded(decoded: Any) -> Any:
    """Return the register's value as the entity's."""
    return decoded


@dataclass(frozen=True, kw_only=True)
class AirfiRegisterDescription[ValueT](EntityDescription):
    """Entity description backed by one register, mixed into a platform's description."""

    register: Register[Any]
    value_fn: Callable[[Any], ValueT] = _as_decoded
    """Turn the register's value into the entity's, where the entity shows something else, such as one bit of it."""
    needs_reading_of: Register[Any] | None = None
    """Input register of a sensor the unit may not have, which the entity is no use without.

    The entity is created only where the unit reports that register, starts disabled while it reads 0, and is enabled
    once it reads more, as a fitted sensor does. A description disabled by default stays so.
    """

    def value(self, data: AirfiDeviceData) -> ValueT | None:
        """Return the entity's value from the register, or None when the unit does not report it."""
        decoded = data.value(self.register)
        return None if decoded is None else self.value_fn(decoded)

    def is_read(self, data: AirfiDeviceData) -> bool:
        """Return whether the unit reports the register, which decides whether the entity is created at all."""
        if self.needs_reading_of is not None and data.raw(self.needs_reading_of) is None:
            return False
        return data.raw(self.register) is not None

    def has_reading(self, data: AirfiDeviceData) -> bool:
        """Return whether the sensor the entity needs reads more than 0; always True for an entity that needs none."""
        return self.needs_reading_of is None or bool(data.raw(self.needs_reading_of))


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
