"""
API package for Airfi.

Architecture:
    Three-layer data flow: Entities → Coordinator → API Client.
    Only the coordinator should call the API client. Entities must never
    import or call the API client directly.

Exception hierarchy:
    AirfiApiClientError (base)
    ├── AirfiApiClientConnectionError (TCP unreachable / timeout)
    │   └── AirfiApiClientNoResponseError (connected, no response: e.g. a wrong Modbus ID)
    ├── AirfiApiClientModbusError (Modbus protocol failure)
    └── AirfiFirmwareListError (the newest firmware cannot be read from Airfi's server)

Coordinator exception mapping:
    AirfiApiClientConnectionError → UpdateFailed; counts towards the unreachable repair issue
    AirfiApiClientModbusError     → UpdateFailed
    AirfiApiClientError           → UpdateFailed
    AirfiFirmwareListError        → UpdateFailed of the firmware coordinator only; tried again in an hour
"""

from .client import (
    AirfiApiClient,
    AirfiApiClientConnectionError,
    AirfiApiClientError,
    AirfiApiClientModbusError,
    AirfiApiClientNoResponseError,
)
from .firmware_list import AirfiFirmwareListError, AirfiFirmwareRelease, async_get_latest_firmware

__all__ = [
    "AirfiApiClient",
    "AirfiApiClientConnectionError",
    "AirfiApiClientError",
    "AirfiApiClientModbusError",
    "AirfiApiClientNoResponseError",
    "AirfiFirmwareListError",
    "AirfiFirmwareRelease",
    "async_get_latest_firmware",
]
