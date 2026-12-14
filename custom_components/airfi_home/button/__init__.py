"""Button platform for Airfi."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.entity_utils.filter_reminder import async_add_filter_reminder_entities
from homeassistant.const import Platform

from .filter import ENTITY_DESCRIPTIONS, AirfiResetFilterReminderButton

if TYPE_CHECKING:
    from custom_components.airfi_home.data import AirfiConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AirfiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the button platform; every supported register map has the filter registers."""
    async_add_filter_reminder_entities(
        entry.runtime_data.coordinator,
        async_add_entities,
        Platform.BUTTON,
        AirfiResetFilterReminderButton,
        ENTITY_DESCRIPTIONS,
    )
