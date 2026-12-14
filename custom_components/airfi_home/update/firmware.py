"""Firmware update entity for Airfi."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.entity import AirfiEntity
from homeassistant.components.update import (
    UpdateDeviceClass,
    UpdateEntity,
    UpdateEntityDescription,
    UpdateEntityFeature,
)
from homeassistant.const import EntityCategory
from homeassistant.helpers.translation import async_get_translations

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator import AirfiDataUpdateCoordinator, AirfiFirmwareCoordinator

# Airfi's own translation of the page with the download and the installation instructions, by language.
SUPPORT_URLS = {
    "en": "https://airfi.fi/en/support/",
    "fi": "https://airfi.fi/tuki/",
    "pl": "https://airfi.fi/pl/wsparcie/",
    "sv": "https://airfi.fi/sv/stod/",
}

ENTITY_DESCRIPTIONS: tuple[UpdateEntityDescription, ...] = (
    UpdateEntityDescription(
        key="firmware",
        translation_key="firmware",
        device_class=UpdateDeviceClass.FIRMWARE,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


class AirfiFirmwareUpdateEntity(UpdateEntity, AirfiEntity):
    """Compare the firmware the unit reports with the newest one released; installing is not possible from here."""

    _attr_supported_features = UpdateEntityFeature.RELEASE_NOTES

    def __init__(
        self,
        coordinator: AirfiDataUpdateCoordinator,
        firmware_coordinator: AirfiFirmwareCoordinator,
        entity_description: UpdateEntityDescription,
    ) -> None:
        """Initialize the update entity."""
        super().__init__(coordinator, entity_description)
        self._firmware_coordinator = firmware_coordinator

    async def async_added_to_hass(self) -> None:
        """Start the firmware checks, the first one in the background so that a slow server holds up nothing."""
        await super().async_added_to_hass()
        self.async_on_remove(self._firmware_coordinator.async_add_listener(self._handle_coordinator_update))
        self.coordinator.config_entry.async_create_background_task(
            self.hass, self._firmware_coordinator.async_refresh(), "airfi firmware check"
        )

    async def async_update(self) -> None:
        """Check for a new firmware too when the user asks Home Assistant to update the entity."""
        await super().async_update()
        await self._firmware_coordinator.async_request_refresh()

    async def async_release_notes(self) -> str | None:
        """Return how to install the available update, in Home Assistant's language; Airfi publishes no release notes."""
        if not self.has_update:
            return None
        language = self.hass.config.language
        # Home Assistant has no translation category for release notes; a selector option is the closest free text.
        translations = await async_get_translations(self.hass, language, "selector", [DOMAIN])
        return translations[f"component.{DOMAIN}.selector.firmware_update.options.install_instructions"].format(
            version=self.latest_version,
            support_url=SUPPORT_URLS.get(language, SUPPORT_URLS["en"]),
        )

    @property
    def installed_version(self) -> str | None:
        """Return the firmware version the unit reports."""
        return self.coordinator.data.firmware_version or None

    @property
    def latest_version(self) -> str | None:
        """Return the newest released firmware version, or None until a check has succeeded."""
        return self._firmware_coordinator.data
