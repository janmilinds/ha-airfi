"""Number platform for Airfi."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.entity_utils.registers import async_add_register_entities
from homeassistant.const import Platform

from .boost import ENTITY_DESCRIPTIONS as BOOST_DESCRIPTIONS
from .bypass import ENTITY_DESCRIPTIONS as BYPASS_DESCRIPTIONS
from .register import ENTITY_DESCRIPTIONS as REGISTER_DESCRIPTIONS, AirfiNumberEntityDescription, AirfiRegisterNumber
from .temperature import ENTITY_DESCRIPTIONS as TEMPERATURE_DESCRIPTIONS

if TYPE_CHECKING:
    from custom_components.airfi_home.data import AirfiConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

PARALLEL_UPDATES = 1

ENTITY_DESCRIPTIONS: tuple[AirfiNumberEntityDescription, ...] = (
    *BOOST_DESCRIPTIONS,
    *BYPASS_DESCRIPTIONS,
    *REGISTER_DESCRIPTIONS,
    *TEMPERATURE_DESCRIPTIONS,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AirfiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the settings whose registers the unit reports."""
    async_add_register_entities(
        entry.runtime_data.coordinator, async_add_entities, Platform.NUMBER, AirfiRegisterNumber, ENTITY_DESCRIPTIONS
    )
