"""Check the connection to a unit for a form."""

from custom_components.airfi_home.api import (
    AirfiApiClient,
    AirfiApiClientError,
    AirfiApiClientModbusError,
    AirfiApiClientNoResponseError,
)
from custom_components.airfi_home.const import DEFAULT_MODBUS_PORT, LOGGER
from custom_components.airfi_home.coordinator.feature_manager import (
    AirfiDeviceError,
    AirfiFeatureManager,
    UnsupportedFirmwareError,
)

ERROR_NO_RESPONSE = "no_response"


async def connection_error(host: str, unit_id: int) -> str | None:
    """
    Check that a unit this integration supports responds at the address, to this Modbus ID.

    The request is sent once, so a unit that does not respond is reported within the client's timeout, once no other
    connection to the address holds it up.

    Returns:
        The form error key for a unit that cannot be used, or None when it responds and is supported.

    """
    client = AirfiApiClient(host=host, port=DEFAULT_MODBUS_PORT, unit_id=unit_id, retries=0)
    try:
        AirfiFeatureManager.check_supported(await client.async_get_lookup_registers())
    except (AirfiApiClientError, AirfiDeviceError) as exception:
        LOGGER.debug("Unit at %s did not pass the check: %s", host, exception)
        return _form_error(exception)
    return None


def _form_error(exception: AirfiApiClientError | AirfiDeviceError) -> str:
    """Return the form error key for a failed check."""
    if isinstance(exception, UnsupportedFirmwareError):
        return "unsupported_device"
    if isinstance(exception, (AirfiApiClientModbusError, AirfiDeviceError)):
        return "cannot_retrieve_data"
    if isinstance(exception, AirfiApiClientNoResponseError):
        return ERROR_NO_RESPONSE
    return "cannot_connect"


__all__ = ["ERROR_NO_RESPONSE", "connection_error"]
