"""Select platform for Airfi."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.entity_utils.registers import async_add_register_entities
from homeassistant.const import Platform

from .boost import ENTITY_DESCRIPTIONS as BOOST_DESCRIPTIONS
from .filter import ENTITY_DESCRIPTIONS as FILTER_DESCRIPTIONS
from .register import AirfiRegisterSelect, AirfiSelectEntityDescription

if TYPE_CHECKING:
    from custom_components.airfi_home.data import AirfiConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

PARALLEL_UPDATES = 1

ENTITY_DESCRIPTIONS: tuple[AirfiSelectEntityDescription, ...] = (*BOOST_DESCRIPTIONS, *FILTER_DESCRIPTIONS)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AirfiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the selects whose registers the unit reports."""
    coordinator = entry.runtime_data.coordinator
    boost_descriptions = BOOST_DESCRIPTIONS if coordinator.feature_manager.has_feature("boost") else ()
    async_add_register_entities(
        coordinator,
        async_add_entities,
        Platform.SELECT,
        AirfiRegisterSelect,
        (*FILTER_DESCRIPTIONS, *boost_descriptions),
    )
