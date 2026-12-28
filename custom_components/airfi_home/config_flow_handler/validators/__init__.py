"""Checks of what the user enters in a config or repair flow."""

from custom_components.airfi_home.config_flow_handler.validators.connection import ERROR_NO_RESPONSE, connection_error
from custom_components.airfi_home.config_flow_handler.validators.identity import AddressIdentity, check_address_identity

__all__ = [
    "ERROR_NO_RESPONSE",
    "AddressIdentity",
    "check_address_identity",
    "connection_error",
]
