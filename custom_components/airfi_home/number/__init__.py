"""Number platform for Airfi."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.entity_utils.registers import descriptions_for_unit

from .boost import ENTITY_DESCRIPTIONS as BOOST_DESCRIPTIONS
from .register import ENTITY_DESCRIPTIONS as REGISTER_DESCRIPTIONS, AirfiNumberEntityDescription, AirfiRegisterNumber
from .temperature import ENTITY_DESCRIPTIONS as TEMPERATURE_DESCRIPTIONS, AirfiTemperatureNumber

if TYPE_CHECKING:
    from custom_components.airfi_home.data import AirfiConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

PARALLEL_UPDATES = 1

ENTITY_DESCRIPTIONS: tuple[AirfiNumberEntityDescription, ...] = (
    *BOOST_DESCRIPTIONS,
    *REGISTER_DESCRIPTIONS,
    *TEMPERATURE_DESCRIPTIONS,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AirfiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the number platform; the boost increase needs register map 2.9 or newer."""
    coordinator = entry.runtime_data.coordinator
    boost_descriptions = BOOST_DESCRIPTIONS if coordinator.feature_manager.has_feature("boost") else ()
    async_add_entities(
        AirfiTemperatureNumber(coordinator=coordinator, entity_description=desc)
        for desc in descriptions_for_unit(TEMPERATURE_DESCRIPTIONS, coordinator.data)
    )
    async_add_entities(
        AirfiRegisterNumber(coordinator=coordinator, entity_description=desc)
        for desc in descriptions_for_unit((*boost_descriptions, *REGISTER_DESCRIPTIONS), coordinator.data)
    )
