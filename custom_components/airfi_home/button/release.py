"""Button that releases the unit's emergency stop."""

import asyncio

from custom_components.airfi_home.api.registers import AWAY_MODE
from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.utils.fan import RELEASE_CHECK_DELAY_SECONDS
from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import CONF_HOST, EntityCategory
from homeassistant.exceptions import HomeAssistantError

ENTITY_DESCRIPTIONS: tuple[ButtonEntityDescription, ...] = (
    ButtonEntityDescription(
        key="release_emergency_stop",
        translation_key="release_emergency_stop",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
)


class AirfiReleaseEmergencyStopButton(ButtonEntity, AirfiEntity):
    """Return the unit to the speed, and to the away mode, it had before the emergency stop."""

    async def async_press(self) -> None:
        """Release the stop, and raise an error when the unit does not show that the fans can start.

        Without a stop nothing is written, because the release would end away mode. A stop by the unit's own alarm is
        left to the unit.
        """
        coordinator = self.coordinator
        await coordinator.async_refresh()
        if not coordinator.last_update_success:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_failed_unreachable",
                translation_placeholders={"host": coordinator.config_entry.data[CONF_HOST]},
            )
        if not coordinator.data.emergency_stop:
            return
        if coordinator.data.ventilation.held_by_alarm:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="emergency_stop_alarm")

        away = coordinator.data.is_on(AWAY_MODE)
        try:
            await coordinator.async_set_emergency_stop(on=False)
            await asyncio.sleep(RELEASE_CHECK_DELAY_SECONDS)
            if away:
                await coordinator.async_write(AWAY_MODE, True)
        finally:
            await coordinator.async_refresh()
        if not coordinator.last_update_success:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="emergency_stop_unconfirmed")
        if coordinator.data.ventilation.held_by_alarm:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="emergency_stop_alarm_after_release")
        if coordinator.data.emergency_stop:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="emergency_stop_held")
