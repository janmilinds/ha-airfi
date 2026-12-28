"""Repairs platform for Airfi."""

import asyncio
from typing import TYPE_CHECKING

from homeassistant.components.repairs import RepairsFlow, RepairsFlowResult
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .api.registers import AWAY_MODE, FAN_SPEED, FORCED_CONTROL
from .config_flow_handler.schemas import get_address_schema, get_confirm_schema, get_modbus_id_schema, get_speed_schema
from .config_flow_handler.validators import AddressIdentity, check_address_identity, connection_error
from .const import (
    CONF_MODBUS_ID,
    CONF_SERIAL_NUMBER,
    CONF_SPEED,
    ISSUE_DEVICE_UNREACHABLE,
    ISSUE_VENTILATION_FAULT,
    ISSUE_VENTILATION_STOPPED,
)
from .coordinator.ventilation import ALARM_CAUSES
from .utils import unit_name
from .utils.error_mapping import ERROR_NO_RESPONSE
from .utils.fan import DEFAULT_SPEED, FORCED_CONTROL_OFF

if TYPE_CHECKING:
    from .coordinator import AirfiDataUpdateCoordinator
    from .data import AirfiConfigEntry

RELEASE_CHECK_DELAY_SECONDS = 2
"""The unit turns a released emergency stop on again within a second while its cause remains (software 4.3.3)."""


async def async_create_fix_flow(
    hass: HomeAssistant,
    issue_id: str,
    _data: dict[str, str | int | float | None] | None,
) -> RepairsFlow:
    """Create a repair flow based on the issue_id."""
    for prefix, flow in (
        (f"{ISSUE_DEVICE_UNREACHABLE}_", DeviceUnreachableRepairFlow),
        (f"{ISSUE_VENTILATION_STOPPED}_", VentilationStoppedRepairFlow),
        (f"{ISSUE_VENTILATION_FAULT}_", EmergencyStopRepairFlow),
    ):
        if issue_id.startswith(prefix):
            if entry := hass.config_entries.async_get_entry(issue_id.removeprefix(prefix)):
                return flow(entry)

            raise ValueError(f"Unknown config entry in issue ID: {issue_id}")

    raise ValueError(f"Unknown issue ID: {issue_id}")


class DeviceUnreachableRepairFlow(RepairsFlow):
    """Repair flow for the address, or the Modbus ID, of a unit that no longer responds."""

    def __init__(self, entry: AirfiConfigEntry) -> None:
        """Initialize the repair flow."""
        self._entry = entry
        self._host: str = entry.data.get(CONF_HOST, "")
        self._identity = AddressIdentity.UNHEARD
        self._modbus_id: int = entry.data[CONF_MODBUS_ID]

    async def async_step_init(self, user_input: dict[str, str] | None = None) -> RepairsFlowResult:
        """Ask for the address, and try it with the stored Modbus ID."""
        errors: dict[str, str] = {}

        # Home Assistant opens the flow with {"issue_id": ...} as input, so only a host means a submitted form.
        if user_input is not None and CONF_HOST in user_input:
            self._host = user_input[CONF_HOST]
            self._identity = check_address_identity(self.hass, self._host, self._entry.data[CONF_SERIAL_NUMBER])
            if self._identity is AddressIdentity.OTHER_UNIT:
                errors["base"] = "wrong_device"
            elif (error := await connection_error(self.hass, self._host, self._modbus_id)) is None:
                return await self._async_confirm_or_store()
            elif error == ERROR_NO_RESPONSE:
                return await self.async_step_modbus_id()
            else:
                errors["base"] = error

        return self.async_show_form(
            step_id="init",
            data_schema=get_address_schema(self._host),
            errors=errors,
            description_placeholders={
                "name": unit_name(self.hass, self._entry),
            },
        )

    async def async_step_modbus_id(self, user_input: dict[str, float] | None = None) -> RepairsFlowResult:
        """Ask for the Modbus ID of a unit that took the connection but did not respond."""
        errors: dict[str, str] = {}
        if user_input is not None:
            self._modbus_id = int(user_input[CONF_MODBUS_ID])
            if (error := await connection_error(self.hass, self._host, self._modbus_id)) is None:
                return await self._async_confirm_or_store()
            errors["base"] = error
        return self.async_show_form(
            step_id="modbus_id",
            data_schema=get_modbus_id_schema(self._modbus_id),
            errors=errors,
            description_placeholders={"host": self._host, "name": unit_name(self.hass, self._entry)},
        )

    async def async_step_unverified(self, user_input: dict[str, str] | None = None) -> RepairsFlowResult:
        """Ask the user to confirm an address no unit has announced itself from."""
        if user_input is not None:
            return self._async_store()
        return self.async_show_form(
            step_id="unverified",
            data_schema=get_confirm_schema(),
            description_placeholders={"host": self._host, "name": unit_name(self.hass, self._entry)},
        )

    async def _async_confirm_or_store(self) -> RepairsFlowResult:
        """Store a unit that responded, after asking the user when no unit has announced itself from the address."""
        if self._identity is AddressIdentity.UNHEARD:
            return await self.async_step_unverified()
        return self._async_store()

    def _async_store(self) -> RepairsFlowResult:
        """Store the address and Modbus ID, and set the entry up again."""
        changed = self.hass.config_entries.async_update_entry(
            self._entry,
            data={**self._entry.data, CONF_HOST: self._host, CONF_MODBUS_ID: self._modbus_id},
        )
        # A loaded entry with changed data already reloads through its update listener.
        if not changed or self._entry.state is not ConfigEntryState.LOADED:
            self.hass.config_entries.async_schedule_reload(self._entry.entry_id)
        return self.async_create_entry(data={})


class VentilationStoppedRepairFlow(RepairsFlow):
    """Repair flow that starts the fans again after speed 0 stopped them."""

    def __init__(self, entry: AirfiConfigEntry) -> None:
        """Initialize the repair flow."""
        self._entry = entry

    async def async_step_init(self, user_input: dict[str, str | float] | None = None) -> RepairsFlowResult:
        """Ask for the speed, and start the fans at it."""
        errors: dict[str, str] = {}
        speed = DEFAULT_SPEED
        # Home Assistant opens the flow with {"issue_id": ...} as input, so only a speed means a submitted form.
        if user_input is not None and CONF_SPEED in user_input:
            speed = int(user_input[CONF_SPEED])
            if (error := await self._async_start(speed)) is None:
                return self.async_create_entry(data={})
            errors["base"] = error
        return self.async_show_form(
            step_id="init",
            data_schema=get_speed_schema(speed),
            errors=errors,
            description_placeholders={"name": unit_name(self.hass, self._entry)},
        )

    async def _async_start(self, speed: int) -> str | None:
        """Set the speed, which also ends away mode; return the error to show, or None once the unit took it all."""
        if self._entry.state is not ConfigEntryState.LOADED:
            return "start_failed"
        coordinator = self._entry.runtime_data.coordinator
        try:
            await self._async_write(coordinator, speed)
        except HomeAssistantError:
            return "start_failed"
        finally:
            await coordinator.async_refresh()
        return None

    async def _async_write(self, coordinator: AirfiDataUpdateCoordinator, speed: int) -> None:
        """Write what starts the fans at the speed."""
        await coordinator.async_write(AWAY_MODE, False)
        await coordinator.async_write(FAN_SPEED, speed)


class EmergencyStopRepairFlow(VentilationStoppedRepairFlow):
    """Repair flow that releases an emergency stop of unknown origin, and shows when something still holds it."""

    async def _async_start(self, speed: int) -> str | None:
        """Release the stop and set the speed; return an error also when no poll shows that the stop has ended.

        An alarm can take over the stop while the form is open, and its stop is not released, so a poll before the
        release and one after it look for an alarm.
        """
        if self._entry.state is not ConfigEntryState.LOADED:
            return "start_failed"
        coordinator = self._entry.runtime_data.coordinator
        await coordinator.async_refresh()
        if (error := self._poll_error(coordinator, alarm_error="alarm_active")) is not None:
            return error
        if (error := await super()._async_start(speed)) is not None:
            return error
        if (error := self._poll_error(coordinator, alarm_error="alarm_after_release")) is not None:
            return error
        return "stop_held" if coordinator.data.emergency_stop else None

    @staticmethod
    def _poll_error(coordinator: AirfiDataUpdateCoordinator, *, alarm_error: str) -> str | None:
        """Return the error to show when the last poll failed, or alarm_error when it shows an alarm, or None."""
        if not coordinator.last_update_success:
            return "start_failed"
        return alarm_error if coordinator.stop_cause in ALARM_CAUSES else None

    async def _async_write(self, coordinator: AirfiDataUpdateCoordinator, speed: int) -> None:
        """Release the stop first, and leave the unit the time to turn it on again."""
        await coordinator.async_write(FORCED_CONTROL, FORCED_CONTROL_OFF)
        await super()._async_write(coordinator, speed)
        await asyncio.sleep(RELEASE_CHECK_DELAY_SECONDS)
