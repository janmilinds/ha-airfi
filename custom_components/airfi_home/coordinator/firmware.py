"""Coordinator for the newest firmware, separate from the one that polls the unit."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.api import AirfiFirmwareListError, AirfiFirmwareRelease, async_get_latest_firmware
from custom_components.airfi_home.const import (
    CONF_MODEL_NAME,
    DOMAIN,
    FIRMWARE_CHECK_INTERVAL,
    FIRMWARE_CHECK_RETRY_SECONDS,
    LOGGER,
)
from custom_components.airfi_home.utils.discovery import get_model_id
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

if TYPE_CHECKING:
    from aiohttp import ClientSession

    from custom_components.airfi_home.data import AirfiConfigEntry
    from homeassistant.core import HomeAssistant


class AirfiFirmwareCoordinator(DataUpdateCoordinator[AirfiFirmwareRelease | None]):
    """
    Check the newest firmware once a day, and hold None until the first check succeeds.

    Only the firmware update entity listens to it, so nothing is requested while that entity is disabled. A failed
    check keeps the release of the last successful one and affects no other entity.
    """

    config_entry: AirfiConfigEntry

    def __init__(self, hass: HomeAssistant, config_entry: AirfiConfigEntry, session: ClientSession) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name="Airfi firmware version",
            update_interval=FIRMWARE_CHECK_INTERVAL,
        )
        self._session = session

    async def _async_update_data(self) -> AirfiFirmwareRelease:
        """Fetch the newest firmware and Airfi's description of it."""
        try:
            return await async_get_latest_firmware(
                self._session, get_model_id(self.config_entry.data.get(CONF_MODEL_NAME))
            )
        except AirfiFirmwareListError as exception:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="firmware_check_failed",
                retry_after=FIRMWARE_CHECK_RETRY_SECONDS,
            ) from exception
