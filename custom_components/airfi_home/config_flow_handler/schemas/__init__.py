"""Schemas of the config flow's and the repair flows' forms."""

from custom_components.airfi_home.config_flow_handler.schemas.config import (
    get_address_schema,
    get_confirm_schema,
    get_discovery_confirm_schema,
    get_discovery_select_schema,
    get_modbus_id_schema,
    get_reconfigure_schema,
    get_speed_schema,
    get_user_schema,
)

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
