"""Add entities that are enabled only once the unit reports what they need."""

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING

from custom_components.airfi_home.const import DOMAIN
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import EntityDescription

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator import AirfiDataUpdateCoordinator
    from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
    from custom_components.airfi_home.entity import AirfiEntity
    from homeassistant.const import Platform
    from homeassistant.helpers.entity_platform import AddEntitiesCallback


@callback
def async_add_entities_enabled_when_ready[DescriptionT: EntityDescription](
    coordinator: AirfiDataUpdateCoordinator,
    async_add_entities: AddEntitiesCallback,
    platform: Platform,
    entity_class: Callable[[AirfiDataUpdateCoordinator, DescriptionT], AirfiEntity],
    descriptions: Sequence[tuple[DescriptionT, Callable[[AirfiDeviceData], bool]]],
    *,
    also_when_new_entities_are_off: bool = False,
) -> None:
    """
    Add entities enabled by default only while their check passes, and enable them once it passes later.

    The check alone decides, so an entity that is disabled by default for another reason does not belong here. Home
    Assistant uses an entity's default only when it registers the entity, so without the second half an entity
    registered disabled stays disabled after the unit starts to report what it needs. An entity the user disabled
    stays disabled. While the user has turned off new entities for the config entry, none is enabled either, unless
    `also_when_new_entities_are_off` is set.
    """
    if not descriptions:
        return
    entry = coordinator.config_entry
    entities = [
        (
            entity_class(coordinator, replace(description, entity_registry_enabled_default=ready(coordinator.data))),
            ready,
        )
        for description, ready in descriptions
    ]
    checks = [(entity.unique_id or "", ready) for entity, ready in entities]

    @callback
    def _async_enable() -> None:
        if entry.pref_disable_new_entities and not also_when_new_entities_are_off:
            return
        entity_registry = er.async_get(coordinator.hass)
        for unique_id, ready in checks:
            if not ready(coordinator.data):
                continue
            entity_id = entity_registry.async_get_entity_id(platform, DOMAIN, unique_id)
            registered = entity_registry.async_get(entity_id) if entity_id else None
            if registered is not None and registered.disabled_by is er.RegistryEntryDisabler.INTEGRATION:
                entity_registry.async_update_entity(registered.entity_id, disabled_by=None)

    # Before the entities are added, so that a change made while Home Assistant was down takes effect at once.
    _async_enable()
    async_add_entities(entity for entity, _ in entities)
    entry.async_on_unload(coordinator.async_add_listener(_async_enable))
