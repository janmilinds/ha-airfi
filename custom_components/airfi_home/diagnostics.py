"""Diagnostics support for Airfi.

Learn more about diagnostics:
https://developers.home-assistant.io/docs/core/integration_diagnostics
"""

from dataclasses import fields
from typing import TYPE_CHECKING, Any

from homeassistant.const import CONF_HOST
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.redact import REDACTED, async_redact_data

from .api.registers import RegisterTable
from .const import CONF_MODBUS_ID, CONF_SERIAL_NUMBER, DEFAULT_MODBUS_PORT
from .utils import register_address

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import AirfiConfigEntry

# Fields to redact from diagnostics
TO_REDACT = {
    CONF_HOST,
    CONF_SERIAL_NUMBER,
}


def _registers_by_address(table: RegisterTable, registers: list[int]) -> dict[str, int]:
    """Key each raw register value by its Modbus address, such as 3x00004."""
    return {register_address(table.prefix, address): value for address, value in enumerate(registers, start=1)}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: AirfiConfigEntry,
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data.coordinator
    integration = entry.runtime_data.integration

    # Get device and entity information
    device_reg = dr.async_get(hass)
    entity_reg = er.async_get(hass)

    # Find all devices for this integration
    devices = dr.async_entries_for_config_entry(device_reg, entry.entry_id)
    device_info = []
    for device in devices:
        entities = sorted(
            (
                entity
                for entity in er.async_entries_for_device(entity_reg, device.id, include_disabled_entities=True)
                if entity.config_entry_id == entry.entry_id
            ),
            key=lambda entity: entity.entity_id,
        )
        device_info.append(
            {
                "id": device.id,
                "name": device.name,
                "manufacturer": device.manufacturer,
                "model": device.model,
                "sw_version": device.sw_version,
                "entity_count": len(entities),
                "entities": [
                    {
                        "entity_id": entity.entity_id,
                        "platform": entity.platform,
                        "original_name": entity.original_name,
                        "disabled": entity.disabled,
                        "disabled_by": entity.disabled_by.value if entity.disabled_by else None,
                    }
                    for entity in entities
                ],
            }
        )

    # Coordinator statistics
    coordinator_info = {
        "last_update_success": coordinator.last_update_success,
        "update_interval": str(coordinator.update_interval),
        "data_keys": [f.name for f in fields(coordinator.data)] if coordinator.data else None,
    }

    # Modbus client information (no sensitive data)
    modbus_info = {
        "transport": "modbus_tcp",
        "port": DEFAULT_MODBUS_PORT,
        "modbus_id": entry.data[CONF_MODBUS_ID],
    }

    # Integration information
    integration_info = {
        "name": integration.name,
        "version": integration.version,
        "domain": integration.domain,
        "documentation": integration.documentation,
        "issue_tracker": integration.issue_tracker,
    }

    # Config entry details (with redacted sensitive data)
    entry_info = {
        "entry_id": entry.entry_id,
        "version": entry.version,
        "minor_version": entry.minor_version,
        "domain": entry.domain,
        "title": REDACTED,
        "state": str(entry.state),
        "disabled_by": entry.disabled_by.value if entry.disabled_by else None,
        "data": async_redact_data(entry.data, TO_REDACT),
        "options": async_redact_data(entry.options, TO_REDACT),
    }

    # Error information
    error_info = {
        "last_exception": str(coordinator.last_exception) if coordinator.last_exception else None,
        "last_exception_type": (type(coordinator.last_exception).__name__ if coordinator.last_exception else None),
    }

    # Current data sample, with every raw register value
    data_sample = {}
    if coordinator.data:
        data_sample = {
            "firmware_version": coordinator.data.firmware_version,
            "modbus_register_version": coordinator.data.modbus_register_version,
            "ventilation_running": coordinator.data.ventilation_running,
            "input_registers": _registers_by_address(RegisterTable.INPUT, coordinator.data.input_registers),
            "holding_registers": _registers_by_address(RegisterTable.HOLDING, coordinator.data.holding_registers),
        }

    firmware_coordinator = entry.runtime_data.firmware_coordinator
    # The coordinator keeps its last exception after a later success.
    firmware_error = None if firmware_coordinator.last_update_success else firmware_coordinator.last_exception
    never_checked = firmware_coordinator.data is None and firmware_error is None
    firmware_check = {
        "latest_version": firmware_coordinator.data.version if firmware_coordinator.data else None,
        "last_check_success": None if never_checked else firmware_coordinator.last_update_success,
        "last_exception": str(firmware_error.__cause__ or firmware_error) if firmware_error else None,
    }

    return {
        "entry": entry_info,
        "integration": integration_info,
        "coordinator": coordinator_info,
        "modbus": modbus_info,
        "devices": device_info,
        "data_sample": data_sample,
        "firmware_check": firmware_check,
        "error": error_info,
    }
