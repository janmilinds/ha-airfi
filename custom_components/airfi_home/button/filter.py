"""Button that resets the unit's filter change reminder."""

from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.utils.filter import HOLDING_REGISTER_FILTER_REMINDER
from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory

ENTITY_DESCRIPTIONS: tuple[ButtonEntityDescription, ...] = (
    ButtonEntityDescription(
        key="reset_filter_reminder",
        translation_key="reset_filter_reminder",
        entity_category=EntityCategory.CONFIG,
    ),
)


class AirfiResetFilterReminderButton(ButtonEntity, AirfiEntity):
    """Restart the unit's count to the next filter change, whether or not the filters are due."""

    async def async_press(self) -> None:
        """Write 0 to the reminder, the only value the unit accepts."""
        await self.coordinator.async_set_holding_register(HOLDING_REGISTER_FILTER_REMINDER, 0)
        await self.coordinator.async_request_refresh()
