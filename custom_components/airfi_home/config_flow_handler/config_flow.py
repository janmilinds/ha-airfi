"""
Config flow for Airfi.

This module implements the main configuration flow including:
- Initial user setup, searching the network first
- Units found by the discovery listener or by Home Assistant's DHCP watcher
- The Modbus ID of a unit that takes the connection but does not respond to the default one
- Reconfiguration of existing entries

For more information:
https://developers.home-assistant.io/docs/config_entries_config_flow_handler
"""

import asyncio
from typing import TYPE_CHECKING, Any, NamedTuple

from custom_components.airfi_home.api.client import DEFAULT_MODBUS_ID
from custom_components.airfi_home.config_flow_handler.schemas import (
    get_confirm_schema,
    get_discovery_confirm_schema,
    get_discovery_select_schema,
    get_modbus_id_schema,
    get_reconfigure_schema,
    get_user_schema,
)
from custom_components.airfi_home.config_flow_handler.validators import (
    AddressIdentity,
    check_address_identity,
    connection_error,
)
from custom_components.airfi_home.const import (
    AIRFI_MAC_PREFIX,
    CONF_MODBUS_ID,
    CONF_MODEL_NAME,
    CONF_SERIAL_NUMBER,
    DISCOVERY_INITIAL_SCAN_TIMEOUT_SECONDS,
    DISCOVERY_OPTION_MANUAL,
    DISCOVERY_OPTION_SCAN_MORE,
    DISCOVERY_SCAN_TIMEOUT_SECONDS,
    DOMAIN,
    LOGGER,
    SECTION_ADVANCED,
)
from custom_components.airfi_home.utils import normalized_serial, unit_name
from custom_components.airfi_home.utils.discovery import (
    AirfiDiscoveredDevice,
    AirfiDiscoveryService,
    announced_device,
    announced_device_at,
    entry_title,
    unit_title,
)
from custom_components.airfi_home.utils.error_mapping import ERROR_NO_RESPONSE
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo
from homeassistant.helpers.typing import DiscoveryInfoType


class _NewUnit(NamedTuple):
    """A unit being added, kept while the flow asks for its Modbus ID."""

    host: str
    serial: str
    model_name: str | None
    name: str | None


class AirfiConfigFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """
    Handle a config flow for Airfi.

    This class manages the configuration flow for the integration, including
    initial setup and reconfiguration.

    Supported flows:
    - user: Initial setup via UI, searching the network first
    - integration_discovery: A unit the discovery listener found
    - dhcp: A unit Home Assistant saw on the network by its MAC address
    - reconfigure: Update existing configuration

    For more details:
    https://developers.home-assistant.io/docs/config_entries_config_flow_handler
    """

    VERSION = 1
    MINOR_VERSION = 2

    def __init__(self) -> None:
        """Initialize the config flow handler."""
        super().__init__()
        self.discovered_devices: list[AirfiDiscoveredDevice] = []
        self.selected_device: AirfiDiscoveredDevice | None = None
        self.discovery_task: asyncio.Task[list[AirfiDiscoveredDevice]] | None = None
        self._discovery_accumulate: bool = False
        self._unverified_host: str | None = None
        self._new_unit: _NewUnit | None = None
        self._modbus_id: int = DEFAULT_MODBUS_ID

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """
        Handle a flow initialized by the user.

        This entry point starts automatic discovery immediately and only shows
        manual setup options if discovery does not find any devices.

        Args:
            user_input: Unused; the step shows scan progress and has no form.

        Returns:
            The config flow result showing discovery progress or the next step.

        """
        if self.discovery_task is None:
            self.discovery_task = self.hass.async_create_task(self._async_run_discovery())

        if self.discovery_task.done():
            if (exception := self.discovery_task.exception()) is not None:
                if isinstance(exception, OSError):
                    LOGGER.debug(
                        "Discovery scan failed due to a local socket or bind issue: %s; showing fallback error step",
                        exception,
                    )
                else:
                    LOGGER.error("Discovery scan failed", exc_info=exception)
                next_step = "fallback_error" if isinstance(exception, OSError) else "fallback"
                return self.async_show_progress_done(next_step_id=next_step)

            if self.discovered_devices:
                return self.async_show_progress_done(next_step_id="discovery_select")

            return self.async_show_progress_done(next_step_id="fallback")

        return self.async_show_progress(
            step_id="user",
            progress_action="discovering_devices",
            progress_task=self.discovery_task,
        )

    async def _async_run_discovery(self) -> list[AirfiDiscoveredDevice]:
        """Run discovery scan and cache discovered devices for later flow steps."""
        existing_by_key = {d.unique_key: d for d in self.discovered_devices} if self._discovery_accumulate else {}
        self._discovery_accumulate = False
        configured_serials = self._get_configured_serial_numbers()

        discovery_service = AirfiDiscoveryService()

        # Two-stage startup scan:
        # 1) quick 5s scan for fast discovery UX
        # 2) if still empty, run one longer 10s fallback scan automatically
        new_devices = await discovery_service.async_scan(timeout_seconds=DISCOVERY_INITIAL_SCAN_TIMEOUT_SECONDS)
        if not existing_by_key and not new_devices:
            new_devices = await discovery_service.async_scan(timeout_seconds=DISCOVERY_SCAN_TIMEOUT_SECONDS)

        for device in new_devices:
            if str(device.serial) in configured_serials:
                continue
            existing_by_key[device.unique_key] = device

        self.discovered_devices = list(existing_by_key.values())
        return self.discovered_devices

    def _get_configured_serial_numbers(self) -> set[str]:
        """Return serial numbers that are already configured in this integration."""
        serials: set[str] = set()
        for entry in self._async_current_entries():
            serial = entry.data.get(CONF_SERIAL_NUMBER)
            if serial is not None:
                serials.add(str(serial))
        return serials

    async def async_step_fallback(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Show fallback options after automatic discovery finds no devices."""
        self.discovery_task = None
        return self.async_show_menu(
            step_id="fallback",
            menu_options=["scan", "manual"],
        )

    async def async_step_fallback_error(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Show fallback options when discovery failed due to a socket error."""
        self.discovery_task = None
        return self.async_show_menu(
            step_id="fallback_error",
            menu_options=["scan", "manual"],
        )

    async def async_step_manual(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """
        Handle manual host and serial number entry.

        Args:
            user_input: The user input from the manual config form, or None for initial display.

        Returns:
            The config flow result, either showing a form or creating an entry.

        """
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            if (serial := normalized_serial(user_input[CONF_SERIAL_NUMBER])) is None:
                errors[CONF_SERIAL_NUMBER] = "invalid_serial"
            elif self._is_address_of_another_unit(host, serial):
                errors["base"] = "serial_mismatch"
            elif result := await self._async_add_unit(
                _NewUnit(host, serial, user_input[CONF_MODEL_NAME], user_input.get(CONF_NAME)), errors
            ):
                return result

        return self._show_manual_form(user_input, errors)

    def _is_address_of_another_unit(self, host: str, serial: str) -> bool:
        """
        Return whether another unit than the one with this serial number has announced itself from the address.

        The first unit is set up before the listener runs, so what this flow's own search found counts too.
        """
        identity = check_address_identity(self.hass, host, serial)
        if identity is not AddressIdentity.UNHEARD:
            return identity is AddressIdentity.OTHER_UNIT
        return any(device.host == host and device.unique_key != serial for device in self.discovered_devices)

    def _show_manual_form(
        self, values: dict[str, Any] | None, errors: dict[str, str], occupant: str = ""
    ) -> config_entries.ConfigFlowResult:
        """Show the manual setup form; `occupant` is the title of the entry that already has the entered address."""
        return self.async_show_form(
            step_id="manual",
            data_schema=get_user_schema(values),
            errors=errors,
            description_placeholders={
                "documentation_url": "https://github.com/janmilinds/ha-airfi",
                "unit": occupant,
            },
        )

    def _entry_reaching(self, unit: _NewUnit, modbus_id: int) -> config_entries.ConfigEntry | None:
        """
        Return another unit's entry that reaches a unit at this address and Modbus ID, so adding this one doubles it.

        None once this unit has announced itself from there: the entry's own unit has then left the address.
        """
        if check_address_identity(self.hass, unit.host, unit.serial) is AddressIdentity.SAME_UNIT:
            return None
        return next(
            (
                entry
                for entry in self.hass.config_entries.async_loaded_entries(DOMAIN)
                if entry.unique_id != unit.serial
                and entry.data[CONF_HOST] == unit.host
                and entry.data[CONF_MODBUS_ID] == modbus_id
                and entry.runtime_data.coordinator.last_update_success
            ),
            None,
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """
        Handle reconfiguration of the integration.

        Allows users to update the connection settings without removing and re-adding the integration.

        Args:
            user_input: The user input from the reconfigure form, or None for initial display.

        Returns:
            The config flow result, either showing a form or updating the entry.

        """
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        host: str = entry.data.get(CONF_HOST, "")
        modbus_id: int = entry.data[CONF_MODBUS_ID]

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            modbus_id = int(user_input[SECTION_ADVANCED][CONF_MODBUS_ID])
            identity = check_address_identity(self.hass, host, entry.data[CONF_SERIAL_NUMBER])
            if identity is AddressIdentity.OTHER_UNIT:
                errors["base"] = "wrong_device"
            elif error := await connection_error(self.hass, host, modbus_id):
                errors["base"] = error
            elif identity is AddressIdentity.UNHEARD:
                self._unverified_host = host
                self._modbus_id = modbus_id
                return await self.async_step_reconfigure_unverified()
            else:
                return self._async_store_reconfigured(host, modbus_id)

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=get_reconfigure_schema(host, modbus_id, show_advanced=errors.get("base") == ERROR_NO_RESPONSE),
            errors=errors,
            description_placeholders={"name": unit_name(self.hass, entry)},
        )

    async def async_step_reconfigure_unverified(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Ask the user to confirm an address no unit has announced itself from."""
        if TYPE_CHECKING:
            assert self._unverified_host is not None
        if user_input is not None:
            return self._async_store_reconfigured(self._unverified_host, self._modbus_id)
        return self.async_show_form(
            step_id="reconfigure_unverified",
            data_schema=get_confirm_schema(),
            description_placeholders={
                "host": self._unverified_host,
                "name": unit_name(self.hass, self._get_reconfigure_entry()),
            },
        )

    def _async_store_reconfigured(self, host: str, modbus_id: int) -> config_entries.ConfigFlowResult:
        """Store the new address and Modbus ID; a loaded entry reloads through its update listener."""
        entry = self._get_reconfigure_entry()
        data = {**entry.data, CONF_HOST: host, CONF_MODBUS_ID: modbus_id}
        # A named reason shows this integration's translated text; without one, Home Assistant shows its own.
        if entry.state is config_entries.ConfigEntryState.LOADED:
            return self.async_update_and_abort(entry, data=data, reason="reconfigure_successful")
        return self.async_update_reload_and_abort(entry, data=data, reason="reconfigure_successful")

    async def async_step_integration_discovery(
        self,
        discovery_info: DiscoveryInfoType,
    ) -> config_entries.ConfigFlowResult:
        """Offer a unit the discovery listener found, given as the fields of an `AirfiDiscoveredDevice`."""
        return await self._async_offer_unit(AirfiDiscoveredDevice(**discovery_info))

    async def _async_offer_unit(self, device: AirfiDiscoveredDevice) -> config_entries.ConfigFlowResult:
        """Store the new address of a unit already set up, or ask the user to add the unit."""
        await self.async_set_unique_id(device.unique_key)
        self._abort_if_unique_id_configured(updates={CONF_HOST: device.host}, reload_on_update=False)
        self.selected_device = device
        self.context["title_placeholders"] = {"name": unit_title(device.model_name)}
        return await self.async_step_discovery_confirm()

    async def async_step_dhcp(
        self,
        discovery_info: DhcpServiceInfo,
    ) -> config_entries.ConfigFlowResult:
        """
        Offer a unit Home Assistant saw on the network by its MAC address.

        The manifest's matcher can only compare the first six hex digits, which other vendors share, so the seventh is
        checked here, and the unit must announce itself from that address to give its serial number and model.
        """
        if not discovery_info.macaddress.lower().startswith(AIRFI_MAC_PREFIX):
            return self.async_abort(reason="not_airfi_device")
        self._async_abort_entries_match({CONF_HOST: discovery_info.ip})
        if (device := await self._async_find_announcement(discovery_info.ip)) is None:
            return self.async_abort(reason="not_airfi_device")
        return await self._async_offer_unit(device)

    async def _async_find_announcement(self, host: str) -> AirfiDiscoveredDevice | None:
        """Return the unit announcing itself from this address, from the listener or a short scan."""
        if device := announced_device_at(self.hass, host):
            return device
        try:
            devices = await AirfiDiscoveryService().async_scan(timeout_seconds=DISCOVERY_INITIAL_SCAN_TIMEOUT_SECONDS)
        except OSError as err:
            LOGGER.debug("Could not scan for the unit at %s: %s", host, err)
            return None
        return next((device for device in devices if device.host == host), None)

    async def async_step_scan(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """
        Search the network again after a search that found nothing or failed.

        Args:
            user_input: Unused; the step is a menu choice.

        Returns:
            The config flow result showing discovered devices or error.

        """
        self.discovery_task = None
        self.discovered_devices = []
        self.selected_device = None
        return await self.async_step_user()

    async def async_step_discovery_select(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """
        Handle selection of discovered device.

        Shows a list of discovered devices and allows the user to select one
        to configure.

        Args:
            user_input: User selection from the device list, or None for initial form.

        Returns:
            The config flow result showing the confirmation step or error.

        """
        if user_input is not None:
            # Find selected device by unique_key
            selected_key = user_input.get("device")

            if selected_key == DISCOVERY_OPTION_SCAN_MORE:
                self._discovery_accumulate = True
                self.discovery_task = None
                return await self.async_step_user()

            if selected_key == DISCOVERY_OPTION_MANUAL:
                return await self.async_step_manual()

            for device in self.discovered_devices:
                if device.unique_key == selected_key:
                    self.selected_device = device
                    return await self.async_step_discovery_confirm()

            return self.async_abort(reason="invalid_selection")

        return self.async_show_form(
            step_id="discovery_select",
            data_schema=get_discovery_select_schema(self.discovered_devices),
            description_placeholders={
                "count": str(len(self.discovered_devices)),
            },
        )

    async def async_step_discovery_confirm(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """
        Handle confirmation and naming of discovered device.

        Shows device details (host, serial) and allows user to set a custom name
        before creating the config entry.

        Args:
            user_input: Confirmed data with optional custom name.

        Returns:
            The config flow result (entry creation or abort).

        """
        if self.selected_device is None:
            return self.async_abort(reason="invalid_selection")

        errors: dict[str, str] = {}
        suggested_name: str | None = None
        # The offer can have been open for days, and the unit can have moved since.
        self.selected_device = device = (
            announced_device(self.hass, self.selected_device.unique_key) or self.selected_device
        )
        if user_input is not None:
            unit = _NewUnit(device.host, device.unique_key, device.model_name, user_input.get(CONF_NAME))
            if result := await self._async_add_unit(unit, errors):
                return result
            suggested_name = user_input.get(CONF_NAME, "")

        return self._show_confirm_form(device, suggested_name, errors)

    def _show_confirm_form(
        self, device: AirfiDiscoveredDevice, name: str | None, errors: dict[str, str], occupant: str = ""
    ) -> config_entries.ConfigFlowResult:
        """Show the found unit; `occupant` is the title of the entry that already has its address."""
        return self.async_show_form(
            step_id="discovery_confirm",
            data_schema=get_discovery_confirm_schema(device, suggested_name=name),
            errors=errors,
            description_placeholders={
                "host": device.host,
                "serial": str(device.serial),
                "model": device.model_name or "Airfi",
                "unit": occupant,
            },
        )

    async def async_step_modbus_id(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Ask for the Modbus ID of a unit being added that took the connection but did not respond."""
        if TYPE_CHECKING:
            assert self._new_unit is not None
        errors: dict[str, str] = {}
        if user_input is not None:
            self._modbus_id = int(user_input[CONF_MODBUS_ID])
            if (error := await connection_error(self.hass, self._new_unit.host, self._modbus_id)) is None:
                return await self._async_create_unit_entry(self._new_unit, self._modbus_id)
            errors["base"] = error
        return self.async_show_form(
            step_id="modbus_id",
            data_schema=get_modbus_id_schema(self._modbus_id),
            errors=errors,
            description_placeholders={"host": self._new_unit.host},
        )

    async def _async_add_unit(self, unit: _NewUnit, errors: dict[str, str]) -> config_entries.ConfigFlowResult | None:
        """
        Add a unit that responds to the default Modbus ID, or ask for its ID when it does not respond at all.

        Returns:
            The next flow result, or None after putting the form error for any other failure into errors.

        """
        # The unique ID is set only once the unit is added: an open form that holds it would drop the unit's offer
        # under Discovered, which the listener makes once.
        if unit.serial in self._async_current_ids(include_ignore=False):
            return self.async_abort(reason="already_configured")
        error = await connection_error(self.hass, unit.host, DEFAULT_MODBUS_ID)
        if error is None:
            return await self._async_create_unit_entry(unit, DEFAULT_MODBUS_ID)
        if error == ERROR_NO_RESPONSE:
            self._new_unit = unit
            return await self.async_step_modbus_id()
        errors["base"] = error
        return None

    async def _async_create_unit_entry(self, unit: _NewUnit, modbus_id: int) -> config_entries.ConfigFlowResult:
        """Add the unit under its model and serial number; the device takes the user's name or Airfi and its model."""
        if entry := self._entry_reaching(unit, modbus_id):
            errors = {"base": "address_in_use"}
            if self.selected_device is not None:
                return self._show_confirm_form(self.selected_device, unit.name, errors, entry.title)
            values = {
                CONF_HOST: unit.host,
                CONF_SERIAL_NUMBER: unit.serial,
                CONF_MODEL_NAME: unit.model_name,
                CONF_NAME: unit.name,
            }
            return self._show_manual_form(values, errors, entry.title)
        await self.async_set_unique_id(unit.serial, raise_on_progress=False)
        self._abort_if_unique_id_configured()
        data = {
            CONF_HOST: unit.host,
            CONF_SERIAL_NUMBER: unit.serial,
            CONF_MODBUS_ID: modbus_id,
            CONF_NAME: unit.name or unit_title(unit.model_name),
        }
        if unit.model_name:
            data[CONF_MODEL_NAME] = unit.model_name
        return self.async_create_entry(title=entry_title(unit.model_name, unit.serial), data=data)


__all__ = ["AirfiConfigFlowHandler"]
