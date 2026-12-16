"""Switch platform for Airfi."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.entity_utils.registers import async_add_register_entities
from homeassistant.const import Platform

from .functions import ENTITY_DESCRIPTIONS as FUNCTION_DESCRIPTIONS, AirfiFunctionSwitch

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
    """Set up the switch platform with the functions the unit's register map supports."""
    coordinator = entry.runtime_data.coordinator
    async_add_register_entities(
        coordinator, async_add_entities, Platform.SWITCH, AirfiFunctionSwitch, FUNCTION_DESCRIPTIONS
    )
