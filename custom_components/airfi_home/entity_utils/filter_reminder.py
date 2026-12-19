"""Add the entities that are of use only while the unit reminds about changing its filters."""

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING

from custom_components.airfi_home.api.registers import FILTER_CHANGE_INTERVAL
from custom_components.airfi_home.entity_utils.enabling import async_add_entities_enabled_when_ready
from homeassistant.core import callback
from homeassistant.helpers.entity import EntityDescription

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator import AirfiDataUpdateCoordinator
    from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
    from custom_components.airfi_home.entity import AirfiEntity
    from homeassistant.const import Platform
    from homeassistant.helpers.entity_platform import AddEntitiesCallback


@callback
def async_add_filter_reminder_entities[DescriptionT: EntityDescription](
    coordinator: AirfiDataUpdateCoordinator,
    async_add_entities: AddEntitiesCallback,
    platform: Platform,
    entity_class: Callable[[AirfiDataUpdateCoordinator, DescriptionT], AirfiEntity],
    descriptions: Sequence[DescriptionT],
) -> None:
    """Add entities registered as disabled while the unit has no filter change interval, and enabled once it has one."""

    def _reminds(data: AirfiDeviceData) -> bool:
        return bool(data.raw(FILTER_CHANGE_INTERVAL))

    async_add_entities_enabled_when_ready(
        coordinator,
        async_add_entities,
        platform,
        entity_class,
        [(description, _reminds) for description in descriptions],
    )
