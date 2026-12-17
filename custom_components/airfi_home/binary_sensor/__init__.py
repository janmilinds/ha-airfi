"""Binary sensor platform for Airfi."""

from dataclasses import replace
from typing import TYPE_CHECKING

from custom_components.airfi_home.entity_utils.filter_reminder import async_add_filter_reminder_entities
from custom_components.airfi_home.entity_utils.registers import async_add_register_entities
from custom_components.airfi_home.utils import has_water_coil
from homeassistant.const import Platform

from .alarms import ENTITY_DESCRIPTIONS as ALARM_DESCRIPTIONS
from .filter import ENTITY_DESCRIPTIONS as FILTER_DESCRIPTIONS
from .register import AirfiBinarySensorEntityDescription, AirfiRegisterBinarySensor
from .running import ENTITY_DESCRIPTIONS as RUNNING_DESCRIPTIONS, AirfiRunningBinarySensor
from .status import ENTITY_DESCRIPTIONS as STATUS_DESCRIPTIONS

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
    """Set up the binary sensors the unit's registers and model support."""
    coordinator = entry.runtime_data.coordinator
    water_coil = has_water_coil(entry)
    async_add_register_entities(
        coordinator,
        async_add_entities,
        Platform.BINARY_SENSOR,
        AirfiRegisterBinarySensor,
        (_for_model(desc, water_coil=water_coil) for desc in (*ALARM_DESCRIPTIONS, *STATUS_DESCRIPTIONS)),
    )
    async_add_entities(
        AirfiRunningBinarySensor(coordinator=coordinator, entity_description=desc) for desc in RUNNING_DESCRIPTIONS
    )
    async_add_filter_reminder_entities(
        coordinator, async_add_entities, Platform.BINARY_SENSOR, AirfiRegisterBinarySensor, FILTER_DESCRIPTIONS
    )


def _for_model(
    description: AirfiBinarySensorEntityDescription, *, water_coil: bool
) -> AirfiBinarySensorEntityDescription:
    """Return the description, disabled by default where it is enabled on water models only and the unit has no coil."""
    if water_coil or not description.enabled_on_water_models_only:
        return description
    return replace(description, entity_registry_enabled_default=False)
