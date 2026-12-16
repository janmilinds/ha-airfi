"""Button that stops both fans until something sets a speed again."""

from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.utils.fan import HOLDING_REGISTER_FAN_SPEED
from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory

ENTITY_DESCRIPTIONS: tuple[ButtonEntityDescription, ...] = (
    ButtonEntityDescription(
        key="stop_ventilation",
        translation_key="stop_ventilation",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
)


class AirfiStopVentilationButton(ButtonEntity, AirfiEntity):
    """Stop the fans by speed 0, which any other speed releases: the fan entity's turn on, or the unit's own panel."""

    async def async_press(self) -> None:
        """Write speed 0, then read the unit at once, so the fan's turn on that follows sees the stop."""
        await self.coordinator.async_set_holding_register(HOLDING_REGISTER_FAN_SPEED, 0)
        await self.coordinator.async_refresh()
