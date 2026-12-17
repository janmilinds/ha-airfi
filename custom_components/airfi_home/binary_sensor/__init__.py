"""Binary sensor platform for Airfi."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.const import CONF_MODEL_NAME
from custom_components.airfi_home.entity_utils.filter_reminder import async_add_filter_reminder_entities
from custom_components.airfi_home.entity_utils.registers import async_add_register_entities
from homeassistant.const import Platform

from .alarms import ENTITY_DESCRIPTIONS as ALARM_DESCRIPTIONS
from .filter import ENTITY_DESCRIPTIONS as FILTER_DESCRIPTIONS
from .register import AirfiRegisterBinarySensor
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
    water_model = "Water" in entry.data.get(CONF_MODEL_NAME, "")
    async_add_register_entities(
        coordinator,
        async_add_entities,
        Platform.BINARY_SENSOR,
        AirfiRegisterBinarySensor,
        (desc for desc in (*ALARM_DESCRIPTIONS, *STATUS_DESCRIPTIONS) if water_model or not desc.water_models_only),
    )
    async_add_entities(
        AirfiRunningBinarySensor(coordinator=coordinator, entity_description=desc) for desc in RUNNING_DESCRIPTIONS
    )
    async_add_filter_reminder_entities(
        coordinator, async_add_entities, Platform.BINARY_SENSOR, AirfiRegisterBinarySensor, FILTER_DESCRIPTIONS
    )
