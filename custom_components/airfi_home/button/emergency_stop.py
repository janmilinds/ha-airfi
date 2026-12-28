"""Button that turns on the unit's emergency stop, which holds until something releases it."""

from custom_components.airfi_home.entity import AirfiEntity
from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory

ENTITY_DESCRIPTIONS: tuple[ButtonEntityDescription, ...] = (
    ButtonEntityDescription(
        key="activate_emergency_stop",
        translation_key="activate_emergency_stop",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
)


class AirfiActivateEmergencyStopButton(ButtonEntity, AirfiEntity):
    """Stop the fans so that no speed or away mode starts them, unlike a stop by speed 0."""

    async def async_press(self) -> None:
        """Turn the emergency stop on, then read the unit at once, so whether the ventilation runs follows."""
        await self.coordinator.async_set_emergency_stop(on=True)
        await self.coordinator.async_refresh()
