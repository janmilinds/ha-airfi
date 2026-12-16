"""Button platform for Airfi."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.entity_utils.filter_reminder import async_add_filter_reminder_entities
from homeassistant.const import Platform

from .filter import ENTITY_DESCRIPTIONS as FILTER_DESCRIPTIONS, AirfiResetFilterReminderButton
from .stop import ENTITY_DESCRIPTIONS as STOP_DESCRIPTIONS, AirfiStopVentilationButton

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
    """Set up the button platform; every supported register map has the filter and speed registers."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(AirfiStopVentilationButton(coordinator, description) for description in STOP_DESCRIPTIONS)
    async_add_filter_reminder_entities(
        coordinator,
        async_add_entities,
        Platform.BUTTON,
        AirfiResetFilterReminderButton,
        FILTER_DESCRIPTIONS,
    )
