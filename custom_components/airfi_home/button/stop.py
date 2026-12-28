"""Button that stops both fans until something sets a speed again."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.api.registers import FAN_SPEED
from custom_components.airfi_home.const import CONF_MODEL_NAME
from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.utils.discovery import get_model_id
from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator import AirfiDataUpdateCoordinator

STOP_BY_SPEED_MAP_VERSION = (3, 0, 0)
"""The register map from which every model accepts speed 0; firmware 3.8.0 brings it."""
MODEL_IDS_STOPPED_ON_ANY_FIRMWARE = range(9, 17)
"""Models 250 and 350, electric and water, left and right; their ENT models have other IDs."""

ENTITY_DESCRIPTIONS: tuple[ButtonEntityDescription, ...] = (
    ButtonEntityDescription(
        key="stop_ventilation",
        translation_key="stop_ventilation",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
)


def accepts_stop(coordinator: AirfiDataUpdateCoordinator) -> bool:
    """Return whether to offer the stop: on every model from firmware 3.8.0, before it only on models 250 and 350."""
    return (
        coordinator.feature_manager.map_version >= STOP_BY_SPEED_MAP_VERSION
        or get_model_id(coordinator.config_entry.data.get(CONF_MODEL_NAME)) in MODEL_IDS_STOPPED_ON_ANY_FIRMWARE
    )


class AirfiStopVentilationButton(ButtonEntity, AirfiEntity):
    """Stop the fans by speed 0, which any other speed releases: the fan entity's turn on, or the unit's own panel."""

    async def async_press(self) -> None:
        """Write speed 0, then read the unit at once, so whether the ventilation runs follows without a delay."""
        await self.coordinator.async_write(FAN_SPEED, 0)
        await self.coordinator.async_refresh()
