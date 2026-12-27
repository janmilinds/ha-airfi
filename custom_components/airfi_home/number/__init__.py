"""Number platform for Airfi."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.entity_utils.registers import async_add_register_entities
from homeassistant.const import Platform

from .boost import ENTITY_DESCRIPTIONS as BOOST_DESCRIPTIONS
from .bypass import (
    ENTITY_DESCRIPTIONS as BYPASS_DESCRIPTIONS,
    OUTDOOR_AIR_THRESHOLD_DESCRIPTIONS as BYPASS_OUTDOOR_AIR_THRESHOLD_DESCRIPTIONS,
    AirfiBypassOutdoorAirThresholdNumber,
)
from .register import ENTITY_DESCRIPTIONS as REGISTER_DESCRIPTIONS, AirfiNumberEntityDescription, AirfiRegisterNumber
from .temperature import (
    ENTITY_DESCRIPTIONS as TEMPERATURE_DESCRIPTIONS,
    SETTING_DESCRIPTIONS as TEMPERATURE_SETTING_DESCRIPTIONS,
    AirfiTemperatureNumber,
)

if TYPE_CHECKING:
    from custom_components.airfi_home.data import AirfiConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

PARALLEL_UPDATES = 1

ENTITY_DESCRIPTIONS: tuple[AirfiNumberEntityDescription, ...] = (
    *BOOST_DESCRIPTIONS,
    *BYPASS_DESCRIPTIONS,
    *BYPASS_OUTDOOR_AIR_THRESHOLD_DESCRIPTIONS,
    *REGISTER_DESCRIPTIONS,
    *TEMPERATURE_DESCRIPTIONS,
    *TEMPERATURE_SETTING_DESCRIPTIONS,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AirfiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the number platform; the boost increase needs register map 2.9 or newer."""
    coordinator = entry.runtime_data.coordinator
    boost_descriptions = BOOST_DESCRIPTIONS if coordinator.feature_manager.has_feature("boost") else ()
    async_add_register_entities(
        coordinator, async_add_entities, Platform.NUMBER, AirfiTemperatureNumber, TEMPERATURE_DESCRIPTIONS
    )
    async_add_register_entities(
        coordinator,
        async_add_entities,
        Platform.NUMBER,
        AirfiBypassOutdoorAirThresholdNumber,
        BYPASS_OUTDOOR_AIR_THRESHOLD_DESCRIPTIONS,
    )
    async_add_register_entities(
        coordinator,
        async_add_entities,
        Platform.NUMBER,
        AirfiRegisterNumber,
        (*boost_descriptions, *BYPASS_DESCRIPTIONS, *REGISTER_DESCRIPTIONS, *TEMPERATURE_SETTING_DESCRIPTIONS),
    )
