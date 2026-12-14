"""Add the entities that are of use only while the unit reminds about changing its filters."""

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING

from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.utils.filter import HOLDING_REGISTER_FILTER_INTERVAL
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import EntityDescription

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator import AirfiDataUpdateCoordinator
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
    """
    Add entities registered as disabled while the unit has no filter change interval, and enabled once it has one.

    Home Assistant uses an entity's default only when it registers the entity, so without the second half a user who
    turns the reminder on later would get no reminder. An entity the user disabled stays disabled, and none is
    enabled while the user has turned off new entities for the config entry.
    """
    entry = coordinator.config_entry

    def _reminds() -> bool:
        return bool(coordinator.data.holding_register(HOLDING_REGISTER_FILTER_INTERVAL))

    entities = [
        entity_class(coordinator, replace(description, entity_registry_enabled_default=_reminds()))
        for description in descriptions
    ]
    unique_ids = [entity.unique_id for entity in entities]

    @callback
    def _async_enable() -> None:
        if entry.pref_disable_new_entities or not _reminds():
            return
        entity_registry = er.async_get(coordinator.hass)
        for unique_id in unique_ids:
            entity_id = entity_registry.async_get_entity_id(platform, DOMAIN, unique_id or "")
            registered = entity_registry.async_get(entity_id) if entity_id else None
            if registered is not None and registered.disabled_by is er.RegistryEntryDisabler.INTEGRATION:
                entity_registry.async_update_entity(registered.entity_id, disabled_by=None)

    # Before the entities are added, so that an interval set while Home Assistant was down takes effect at once.
    _async_enable()
    async_add_entities(entities)
    entry.async_on_unload(coordinator.async_add_listener(_async_enable))
