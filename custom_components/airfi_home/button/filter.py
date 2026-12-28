"""Button that resets the unit's filter change reminder."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.api.registers import FILTER_CHANGE_INTERVAL, FILTER_CHANGE_REMINDER
from custom_components.airfi_home.entity import AirfiEntity
from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData


def reminds(data: AirfiDeviceData) -> bool:
    """Return whether the unit reminds about its filters; without a filter change interval it does not."""
    interval = data.value(FILTER_CHANGE_INTERVAL)
    return bool(interval)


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
        await self._async_write(FILTER_CHANGE_REMINDER, False)
