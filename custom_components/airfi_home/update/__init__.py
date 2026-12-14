"""Update platform for Airfi."""

from typing import TYPE_CHECKING

from .firmware import ENTITY_DESCRIPTIONS, AirfiFirmwareUpdateEntity

# Read-only platform — no limit on concurrent entity updates
PARALLEL_UPDATES = 0

if TYPE_CHECKING:
    from custom_components.airfi_home.data import AirfiConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AirfiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the update platform."""
    async_add_entities(
        AirfiFirmwareUpdateEntity(
            coordinator=entry.runtime_data.coordinator,
            firmware_coordinator=entry.runtime_data.firmware_coordinator,
            entity_description=desc,
        )
        for desc in ENTITY_DESCRIPTIONS
    )
