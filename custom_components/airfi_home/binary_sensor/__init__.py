"""Binary sensor platform for Airfi."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.const import CONF_MODEL_NAME

from .alarms import ENTITY_DESCRIPTIONS as ALARM_DESCRIPTIONS
from .register import AirfiBinarySensorEntityDescription, AirfiRegisterBinarySensor

PARALLEL_UPDATES = 0

if TYPE_CHECKING:
    from custom_components.airfi_home.data import AirfiConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

ENTITY_DESCRIPTIONS: tuple[AirfiBinarySensorEntityDescription, ...] = (*ALARM_DESCRIPTIONS,)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AirfiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the binary sensors the unit's registers and model support."""
    coordinator = entry.runtime_data.coordinator
    water_model = "Water" in entry.data.get(CONF_MODEL_NAME, "")
    async_add_entities(
        AirfiRegisterBinarySensor(coordinator=coordinator, entity_description=desc)
        for desc in ENTITY_DESCRIPTIONS
        if desc.is_read(coordinator.data) and (water_model or not desc.water_models_only)
    )
