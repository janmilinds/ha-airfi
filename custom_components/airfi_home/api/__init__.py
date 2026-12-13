"""
API package for Airfi.

Architecture:
    Three-layer data flow: Entities → Coordinator → API Client.
    Only the coordinator should call the API client. Entities must never
    import or call the API client directly.

Exception hierarchy:
    AirfiApiClientError (base)
    ├── AirfiApiClientConnectionError (TCP unreachable / timeout)
    │   └── AirfiApiClientNoResponseError (connected, no answer: e.g. a wrong Modbus ID)
    └── AirfiApiClientModbusError (Modbus protocol failure)

Coordinator exception mapping:
    AirfiApiClientConnectionError → UpdateFailed; counts towards the unreachable repair issue
    AirfiApiClientModbusError     → UpdateFailed
    AirfiApiClientError           → UpdateFailed
"""

from .client import (
    AirfiApiClient,
    AirfiApiClientConnectionError,
    AirfiApiClientError,
    AirfiApiClientModbusError,
    AirfiApiClientNoResponseError,
)

__all__ = [
    "AirfiApiClient",
    "AirfiApiClientConnectionError",
    "AirfiApiClientError",
    "AirfiApiClientModbusError",
    "AirfiApiClientNoResponseError",
]
