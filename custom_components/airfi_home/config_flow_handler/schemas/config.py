"""Schemas of the config flow's forms, and of the repair flows' that ask for the same values."""

from collections.abc import Mapping
from typing import Any

import probatio

from custom_components.airfi_home.const import (
    CONF_MODBUS_ID,
    CONF_MODEL_NAME,
    CONF_SERIAL_NUMBER,
    CONF_SPEED,
    DISCOVERY_OPTION_MANUAL,
    DISCOVERY_OPTION_SCAN_MORE,
    MODBUS_ID_MAX,
    MODBUS_ID_MIN,
    SECTION_ADVANCED,
)
from custom_components.airfi_home.utils.discovery import MODEL_NAMES, AirfiDiscoveredDevice, unit_title
from custom_components.airfi_home.utils.fan import SPEED_RANGE
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector


def get_user_schema(defaults: Mapping[str, Any] | None = None) -> probatio.Schema:
    """Return the manual setup form, pre-filled with what the user entered before."""
    defaults = defaults or {}
    return probatio.Schema(
        {
            **_host_field(defaults.get(CONF_HOST, probatio.UNDEFINED)),
            probatio.Required(
                CONF_SERIAL_NUMBER,
                default=defaults.get(CONF_SERIAL_NUMBER, probatio.UNDEFINED),
            ): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)),
            probatio.Required(
                CONF_MODEL_NAME,
                default=defaults.get(CONF_MODEL_NAME, probatio.UNDEFINED),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(MODEL_NAMES.values()),
                    sort=False,
                ),
            ),
            probatio.Optional(
                CONF_NAME,
                description={"suggested_value": defaults.get(CONF_NAME)},
            ): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)),
        },
    )


def _host_field(host: Any) -> dict[probatio.Required, selector.TextSelector]:
    """Return the address field, pre-filled."""
    return {
        probatio.Required(CONF_HOST, default=host): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT),
        ),
    }


def _modbus_id_field(modbus_id: int) -> dict[probatio.Required, selector.NumberSelector]:
    """Return the Modbus ID field, pre-filled."""
    return {
        probatio.Required(CONF_MODBUS_ID, default=modbus_id): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=MODBUS_ID_MIN,
                max=MODBUS_ID_MAX,
                step=1,
                mode=selector.NumberSelectorMode.BOX,
            ),
        ),
    }


def get_address_schema(host: str) -> probatio.Schema:
    """Return the form that asks only for the unit's address."""
    return probatio.Schema(_host_field(host))


def get_reconfigure_schema(host: str, modbus_id: int, *, show_advanced: bool = False) -> probatio.Schema:
    """
    Return the reconfigure form: the address, and the Modbus ID in a section that starts collapsed.

    Args:
        host: Address to pre-fill in the form.
        modbus_id: Modbus ID to pre-fill in the form.
        show_advanced: Open the section, such as when the unit did not respond to the ID in it.

    """
    return probatio.Schema(
        {
            **_host_field(host),
            probatio.Required(SECTION_ADVANCED): section(
                probatio.Schema(_modbus_id_field(modbus_id)),
                {"collapsed": not show_advanced},
            ),
        },
    )


def get_modbus_id_schema(modbus_id: int) -> probatio.Schema:
    """Return the form that asks for the Modbus ID of a unit that did not respond, pre-filled with the one just tried."""
    return probatio.Schema(_modbus_id_field(modbus_id))


def get_speed_schema(speed: int) -> probatio.Schema:
    """Return the form that asks for the speed to start stopped fans at."""
    lowest, highest = SPEED_RANGE
    return probatio.Schema(
        {
            probatio.Required(CONF_SPEED, default=speed): selector.NumberSelector(
                selector.NumberSelectorConfig(min=lowest, max=highest, step=1, mode=selector.NumberSelectorMode.SLIDER),
            ),
        },
    )


def get_discovery_select_schema(devices: list[AirfiDiscoveredDevice]) -> probatio.Schema:
    """Return the list of found units, with the options to search for more and to add one manually."""
    device_options = [
        selector.SelectOptionDict(
            value=device.unique_key,
            label=f"{unit_title(device.model_name)} · {device.host} · {device.serial}",
        )
        for device in devices
    ]
    device_options.extend(
        selector.SelectOptionDict(value=option, label=option)
        for option in (DISCOVERY_OPTION_SCAN_MORE, DISCOVERY_OPTION_MANUAL)
    )

    return probatio.Schema(
        {
            probatio.Required("device"): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=device_options,
                    translation_key="discovered_device",
                ),
            ),
        },
    )


def get_discovery_confirm_schema(name: str) -> probatio.Schema:
    """Return the form that asks only for the name of a found unit; the step's description shows the unit."""
    return probatio.Schema(
        {
            probatio.Optional(CONF_NAME, default=name): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT),
            ),
        },
    )


def get_confirm_schema() -> probatio.Schema:
    """Return an empty form; the step's description says what is confirmed."""
    return probatio.Schema({})


__all__ = [
    "get_address_schema",
    "get_confirm_schema",
    "get_discovery_confirm_schema",
    "get_discovery_select_schema",
    "get_modbus_id_schema",
    "get_reconfigure_schema",
    "get_speed_schema",
    "get_user_schema",
]
