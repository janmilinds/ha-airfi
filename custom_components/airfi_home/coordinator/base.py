"""
Core DataUpdateCoordinator implementation for Airfi.

This module contains the main coordinator class that manages data fetching
and updates for all entities in the integration. It handles refresh cycles,
and error handling.

A unit that stays unreachable for RECOVERY_ISSUE_SECONDS raises a repairs issue,
which the first response resolves, also an error. Fans stopped by speed 0 for STOPPED_ISSUE_SECONDS
raise another, which the first poll without the stop resolves. A fan that stands for any other reason raises a third,
which names the cause and closes once the fans turn or speed 0 stops them, after the delay STOP_ISSUES gives.
An emergency stop this integration made is remembered over a restart, so that its issue waits as long as one by speed 0.

A written value takes the place of the polled one until a poll that started after the write has read the unit, because
an earlier poll can still hold the old value.

For more information on coordinators:
https://developers.home-assistant.io/docs/integration_fetching_data#coordinated-single-api-poll-for-data-for-all-entities
"""

import asyncio
from dataclasses import replace
from typing import TYPE_CHECKING

from custom_components.airfi_home.api import AirfiApiClientConnectionError, AirfiApiClientError
from custom_components.airfi_home.api.registers import FORCED_CONTROL, FORCED_CONTROL_OFF, FORCED_CONTROL_STOP, Register
from custom_components.airfi_home.api.version import version_string
from custom_components.airfi_home.const import (
    CONF_SERIAL_NUMBER,
    DOMAIN,
    ISSUE_DEVICE_UNREACHABLE,
    ISSUE_UNSUPPORTED_FIRMWARE,
    ISSUE_VENTILATION_FAULT,
    ISSUE_VENTILATION_STOPPED,
    LOGGER,
    POLL_RETRY_SECONDS,
    RECOVERY_ISSUE_SECONDS,
    STOPPED_ISSUE_SECONDS,
    UPDATE_INTERVAL,
)
from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
from custom_components.airfi_home.coordinator.feature_manager import (
    AirfiDeviceError,
    AirfiFeatureManager,
    UnsupportedFirmwareError,
)
from custom_components.airfi_home.coordinator.issues import STOP_ISSUES, UnitIssues, fault_issue_key
from custom_components.airfi_home.coordinator.ventilation import StopCause, VentilationMonitor
from custom_components.airfi_home.utils import has_water_coil, masked_serial, unit_device
from homeassistant.const import CONF_HOST
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady, HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr, issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

if TYPE_CHECKING:
    from custom_components.airfi_home.data import AirfiConfigEntry
    from homeassistant.core import HomeAssistant

ISSUE_DATA_CAUSE = "cause"
"""Key of the stop cause in the fault issue's data, which Home Assistant keeps for a persistent issue over a restart."""


def own_stop_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, bool]]:
    """Return the storage that exists while an emergency stop this integration made is on."""
    return Store(hass, 1, f"{DOMAIN}.{entry_id}.own_emergency_stop")


class AirfiDataUpdateCoordinator(DataUpdateCoordinator[AirfiDeviceData]):
    """
    Class to manage fetching data from the Airfi device.

    This coordinator handles all data fetching for the integration and distributes
    updates to all entities. It manages:
    - Periodic Modbus polling based on update_interval
    - Communication error handling
    - Repairs issue lifecycle when the device is unreachable for an extended period
    - Data distribution to all entities

    For more information:
    https://developers.home-assistant.io/docs/integration_fetching_data#coordinated-single-api-poll-for-data-for-all-entities

    Attributes:
        config_entry: The config entry for this integration instance.
    """

    config_entry: AirfiConfigEntry

    def __init__(self, hass: HomeAssistant, config_entry: AirfiConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(hass, LOGGER, config_entry=config_entry, name=DOMAIN, update_interval=UPDATE_INTERVAL)
        self.feature_manager = AirfiFeatureManager()
        self._connection_lost_at: float | None = None
        self._next_poll_moved: bool = False
        self._reload_scheduled: bool = False
        self._issues = UnitIssues(hass, config_entry)
        self._ventilation = VentilationMonitor()
        self._own_stop_store = own_stop_store(hass, config_entry.entry_id)
        self._writes_completed = 0
        self._written: dict[int, tuple[int, int]] = {}
        """The raw value last written to each holding register no later poll has read, after the number of its write."""
        fault_issue = self._issues.find(ISSUE_VENTILATION_FAULT)
        cause = fault_issue.data.get(ISSUE_DATA_CAUSE) if fault_issue is not None and fault_issue.data else None
        if isinstance(cause, str):
            self._ventilation.restore_alarm(cause)

    @property
    def stop_cause(self) -> StopCause | None:
        """Return why the fans stand although the speed is not 0, as of the last poll, or None while they do not."""
        return self._ventilation.unexplained_stop

    @property
    def held_by_alarm(self) -> bool:
        """Return whether an alarm of the unit keeps the fans stopped, as of the last poll."""
        return self._ventilation.held_by_alarm

    async def async_initial_setup(self) -> None:
        """
        Perform the initial one-time device handshake.

        Called directly from async_setup_entry BEFORE async_config_entry_first_refresh
        so that any ConfigEntryNotReady exceptions propagate straight to
        config_entries.py without being swallowed by
        DataUpdateCoordinator.__wrap_async_setup (which re-wraps them as a
        plain, translation-less ConfigEntryNotReady, destroying the
        translation_key).
        """
        self._ventilation.own_stop = await self._own_stop_store.async_load() is not None
        serial = self.config_entry.data.get(CONF_SERIAL_NUMBER)
        device_name = f"Airfi {'Unknown' if serial is None else masked_serial(serial)}"
        try:
            lookup_registers = await self.config_entry.runtime_data.client.async_get_lookup_registers()
        except AirfiApiClientError as exception:
            raise ConfigEntryNotReady(
                translation_domain=DOMAIN,
                translation_key="device_unreachable",
                translation_placeholders={"host": self.config_entry.data.get(CONF_HOST, "unknown")},
            ) from exception
        # A reload starts a coordinator with no record of an open unreachable issue, and the unit has just responded.
        self._issues.resolve(ISSUE_DEVICE_UNREACHABLE)
        try:
            # Initialize feature manager and validate firmware
            self.feature_manager.initialize(device_name, lookup_registers)

            input_length, holding_length = self.feature_manager.get_register_lengths()
            self.config_entry.runtime_data.client.set_register_profile(
                input_register_length=input_length, holding_register_length=holding_length
            )

            LOGGER.debug("Coordinator setup complete for %s", self.config_entry.entry_id)
        except UnsupportedFirmwareError as exception:
            firmware_version = self.feature_manager.firmware_version
            map_version = self.feature_manager.modbus_register_version
            self._raise_unsupported_firmware_issue(firmware_version, map_version)
            raise ConfigEntryError(
                translation_domain=DOMAIN,
                translation_key="setup_firmware_error",
                translation_placeholders={"firmware_version": firmware_version, "map_version": map_version},
            ) from exception
        except AirfiDeviceError as exception:
            raise ConfigEntryNotReady(
                translation_domain=DOMAIN,
                translation_key="setup_invalid_device_data",
            ) from exception

    async def _async_update_data(self) -> AirfiDeviceData:
        """
        Fetch data from Airfi device via Modbus.

        This is the only method that should be implemented in a DataUpdateCoordinator.
        It is called automatically based on the update_interval.

        Returns:
            Coordinator payload dict with parsed register data.

        Raises:
            UpdateFailed: If Modbus communication fails. Every other lost connection in a row, from the first, brings
                the next poll forward.
        """
        retry_after: int | None = None
        writes_before = self._writes_completed
        try:
            raw_data = await self.config_entry.runtime_data.client.async_get_data()
            self._async_on_connection_restored()
            payload = self._follow_ventilation(AirfiDeviceData(**raw_data))
            self._check_runtime_firmware(payload.firmware_version, payload.modbus_register_version)
        except AirfiApiClientError as exception:
            if isinstance(exception, AirfiApiClientConnectionError):
                self._next_poll_moved = not self._next_poll_moved
                if self._next_poll_moved:
                    retry_after = POLL_RETRY_SECONDS
                self._async_on_connection_lost()
                LOGGER.debug("Connection failure during data fetch: %s", exception)
            else:
                self._async_on_connection_restored()
                # Modbus read failed. Try a lightweight lookup (addr 1-3) to detect
                # firmware changes that may explain the failure — e.g. fw 3.2.0 has
                # a hidden register at addr 10 that makes full reads fail, but the
                # 3-register lookup always succeeds and still reports the fw version.
                await self._async_check_firmware_via_lookup()
                LOGGER.debug("Modbus failure during data fetch: %s", exception)
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                retry_after=retry_after,
            ) from exception
        else:
            data = self._with_later_writes(payload, writes_before)
            if not data.emergency_stop:
                self._async_set_own_stop(on=False)
            return data

    @callback
    def _async_set_own_stop(self, *, on: bool) -> None:
        """Remember whether this integration made the emergency stop that is on, also over a restart.

        Neither a press nor a poll waits for the disk.
        """
        if on is self._ventilation.own_stop:
            return
        self._ventilation.own_stop = on
        store = self._own_stop_store
        self.config_entry.async_create_task(self.hass, store.async_save({"on": True}) if on else store.async_remove())

    def _with_later_writes(self, data: AirfiDeviceData, writes_before: int) -> AirfiDeviceData:
        """Forget the writes completed before the poll started, and keep the values of the later ones in its data."""
        self._written = {
            address: (number, raw) for address, (number, raw) in self._written.items() if number > writes_before
        }
        return data.with_written({address: raw for address, (_, raw) in self._written.items()})

    def _async_on_connection_lost(self) -> None:
        """Start the outage timer, and raise the repairs issue once the outage has lasted long enough."""
        loop = asyncio.get_running_loop()
        now = loop.time()

        if self._connection_lost_at is None:
            self._connection_lost_at = now
            LOGGER.debug("Device connection lost, starting outage timer")

        outage_duration = now - self._connection_lost_at
        issue = self._issues.find(ISSUE_DEVICE_UNREACHABLE)
        if outage_duration >= RECOVERY_ISSUE_SECONDS and (issue is None or not issue.active):
            LOGGER.warning(
                "Device unreachable for %.0f minutes, raising repair issue",
                outage_duration / 60,
            )
            self._issues.raise_issue(ISSUE_DEVICE_UNREACHABLE, is_fixable=True, severity=ir.IssueSeverity.WARNING)

    def _async_on_connection_restored(self) -> None:
        """Handle a unit that responds, with values or an error: stop the outage timer and resolve its issue."""
        if self._connection_lost_at is None:
            return

        LOGGER.debug("Device connection restored")
        self._connection_lost_at = None
        self._next_poll_moved = False

        self._issues.resolve(ISSUE_DEVICE_UNREACHABLE)

    def _follow_ventilation(self, data: AirfiDeviceData) -> AirfiDeviceData:
        """Add whether the fans run to the poll's data, and raise or resolve the issues about a stop."""
        now = asyncio.get_running_loop().time()
        running = self._ventilation.update(data, now)
        stopped_since = self._ventilation.stopped_since
        if stopped_since is None:
            self._issues.resolve(ISSUE_VENTILATION_STOPPED)
        elif now - stopped_since >= STOPPED_ISSUE_SECONDS:
            self._issues.raise_issue(ISSUE_VENTILATION_STOPPED, is_fixable=True)
        self._follow_fault_issue(now)
        return replace(data, ventilation_running=running)

    def _follow_fault_issue(self, now: float) -> None:
        """Raise the issue that names why the fans stand without speed 0, or resolve it while they do not."""
        cause, since = self._ventilation.unexplained_stop, self._ventilation.unexplained_since
        if cause is None or since is None:
            self._issues.resolve(ISSUE_VENTILATION_FAULT)
            return
        translation_key = fault_issue_key(cause, water_coil=has_water_coil(self.config_entry))
        issue = self._issues.find(ISSUE_VENTILATION_FAULT)
        if issue is not None and issue.active and issue.translation_key != translation_key:
            # Updating an issue keeps its dismissal, which would hide a new cause the user has not seen. The issue also
            # closes when the new cause's delay is not over.
            self._issues.resolve(ISSUE_VENTILATION_FAULT)
        stop_issue = STOP_ISSUES[cause]
        if now - since >= stop_issue.delay:
            self._issues.raise_issue(
                ISSUE_VENTILATION_FAULT,
                translation_key=translation_key,
                is_fixable=stop_issue.is_fixable,
                is_persistent=True,
                learn_more_url=stop_issue.learn_more_url,
                data={ISSUE_DATA_CAUSE: cause},
            )

    def _raise_unsupported_firmware_issue(self, firmware_version: str, modbus_register_version: str) -> None:
        """Raise the issue about the unit's software, which only the user can update, on the unit itself."""
        if self._issues.find(ISSUE_UNSUPPORTED_FIRMWARE) is None:
            LOGGER.warning(
                "Raising unsupported firmware repairs issue (firmware=%s, map=%s)",
                firmware_version,
                modbus_register_version,
            )
        self._issues.raise_issue(
            ISSUE_UNSUPPORTED_FIRMWARE,
            is_fixable=False,
            placeholders={
                "firmware_version": firmware_version,
                "map_version": modbus_register_version,
                "airfi_url": "https://airfi.fi",
            },
        )

    async def _async_check_firmware_via_lookup(self) -> None:
        """Check firmware via a minimal lookup read (addr 1-3) when a full poll failed.

        addr 1-3 is always readable regardless of per-firmware register restrictions.
        Silently ignored if the lookup itself fails or holds no version.
        """
        try:
            lookup = await self.config_entry.runtime_data.client.async_get_lookup_registers()
        except AirfiApiClientError:
            return
        if 0 not in lookup[1:]:
            self._check_runtime_firmware(version_string(lookup[1]), version_string(lookup[2]))

    def _check_runtime_firmware(self, firmware_version: str, modbus_register_version: str) -> None:
        """Check firmware version from coordinator data at runtime.

        The version is recorded on the device first, so the device page
        follows a firmware update. If the device reports an unsupported
        firmware version during normal polling, a non-fixable repairs issue
        is raised. If a previously unsupported firmware is now acceptable
        (e.g. user upgraded), the issue is cleared.

        A supported register map other than the one the entry was set up with reloads the entry once, so that polls
        read the registers the new map has and its entities are added.
        """
        self._update_device_sw_version(firmware_version)
        if self.feature_manager.is_configuration_unsupported(firmware_version, modbus_register_version):
            self._raise_unsupported_firmware_issue(firmware_version, modbus_register_version)
            return
        if self._issues.find(ISSUE_UNSUPPORTED_FIRMWARE) is not None:
            self._issues.resolve(ISSUE_UNSUPPORTED_FIRMWARE)
            LOGGER.info("Firmware %s is now supported, cleared repairs issue", firmware_version)
        set_up_with = self.feature_manager.modbus_register_version
        if set_up_with and modbus_register_version != set_up_with and not self._reload_scheduled:
            self._reload_scheduled = True
            LOGGER.info("Register map changed from %s to %s, reloading", set_up_with, modbus_register_version)
            self.hass.config_entries.async_schedule_reload(self.config_entry.entry_id)

    def _update_device_sw_version(self, firmware_version: str) -> None:
        """Record the firmware the unit reports on its device, which Home Assistant reads only when it is created."""
        device = unit_device(self.hass, self.config_entry)
        if device is not None and device.sw_version != firmware_version:
            dr.async_get(self.hass).async_update_device(device.id, sw_version=firmware_version)

    async def async_write[ValueT](self, register: Register[ValueT], value: ValueT) -> None:
        """Write a value to a holding register through the API client, as the register's definition encodes it.

        Entities write through this method rather than the API client, which keeps the three-layer architecture. Every
        entity shows the value once the unit has accepted it; the caller requests the poll that confirms it.

        Raises:
            ServiceValidationError: Translated, if the unit does not accept the value, before anything is sent.
            HomeAssistantError: Translated, if the unit is unreachable or rejects the write.
        """
        try:
            raw = register.to_raw(value)
        except ValueError as exception:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="value_not_accepted",
                translation_placeholders={"value": str(value)},
            ) from exception
        try:
            await self.config_entry.runtime_data.client.async_write_holding_register(register.address, raw)
        except AirfiApiClientConnectionError as exception:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_failed_unreachable",
                translation_placeholders={"host": self.config_entry.data[CONF_HOST]},
            ) from exception
        except AirfiApiClientError as exception:
            LOGGER.debug("Modbus failure during write of %d to register %s: %s", raw, register, exception)
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_failed",
            ) from exception
        self._writes_completed += 1
        self._written[register.address] = (self._writes_completed, raw)
        self.data = self.data.with_written({register.address: raw})
        # Unlike async_set_updated_data(), this keeps the poll timer and the unit's availability as they are.
        self.async_update_listeners()

    async def async_set_emergency_stop(self, *, on: bool) -> None:
        """Turn the unit's emergency stop on or off, and remember whether it is the integration's own.

        One of unknown origin stays that. One made during an alarm is the integration's own, because it keeps the fans
        stopped after the alarm.

        Raises:
            HomeAssistantError: Translated, if the unit is unreachable or rejects the write.
        """
        # Decided before the write: a poll between the client's two attempts can already show the stop being made.
        own = on and (self._ventilation.own_stop or self.stop_cause is not StopCause.EMERGENCY_STOP)
        await self.async_write(FORCED_CONTROL, FORCED_CONTROL_STOP if on else FORCED_CONTROL_OFF)
        self._async_set_own_stop(on=own)
