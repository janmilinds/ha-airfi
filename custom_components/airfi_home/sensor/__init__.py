"""Sensor platform for Airfi."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.entity_utils.registers import descriptions_for_unit
from homeassistant.components.sensor import SensorEntityDescription

from .boost import ENTITY_DESCRIPTIONS as BOOST_DESCRIPTIONS, AirfiBoostEndSensor
from .diagnostics import ENTITY_DESCRIPTIONS as DIAGNOSTIC_DESCRIPTIONS, AirfiDiagnosticSensor
from .register import ENTITY_DESCRIPTIONS as REGISTER_DESCRIPTIONS, AirfiRegisterSensor

# Read-only platform — no limit on concurrent entity updates
PARALLEL_UPDATES = 0

if TYPE_CHECKING:
    from custom_components.airfi_home.data import AirfiConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

ENTITY_DESCRIPTIONS: tuple[SensorEntityDescription, ...] = (
    *BOOST_DESCRIPTIONS,
    *DIAGNOSTIC_DESCRIPTIONS,
    *REGISTER_DESCRIPTIONS,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AirfiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sensor platform."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        AirfiDiagnosticSensor(coordinator=coordinator, entity_description=desc) for desc in DIAGNOSTIC_DESCRIPTIONS
    )
    async_add_entities(
        AirfiRegisterSensor(coordinator=coordinator, entity_description=desc)
        for desc in descriptions_for_unit(REGISTER_DESCRIPTIONS, coordinator.data)
    )
    if coordinator.feature_manager.has_feature("boost"):
        async_add_entities(
            AirfiBoostEndSensor(coordinator=coordinator, entity_description=desc) for desc in BOOST_DESCRIPTIONS
        )
