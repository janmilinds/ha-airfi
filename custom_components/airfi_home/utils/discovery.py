"""Airfi device discovery via UDP multicast."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from itertools import product
import logging
import socket
import struct
from typing import override

from custom_components.airfi_home.const import (
    AIRFI_MODELS,
    DISCOVERY_DEVICE_PORT,
    DISCOVERY_LISTENER_RETRY_SECONDS,
    DISCOVERY_MULTICAST_GROUP,
    DISCOVERY_MULTICAST_PORT,
    DISCOVERY_QUIET_PERIOD_SECONDS,
    DOMAIN,
)
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later
from homeassistant.util.hass_dict import HassKey

LOGGER = logging.getLogger(__name__)


# A model has two IDs: the left-handed unit's, then the right-handed one's.
MODEL_NAMES = {
    model_id: f"Model {model.replace('{}', side)}"
    for model_id, (model, side) in enumerate(product(AIRFI_MODELS, "LR"), start=1)
}


def get_model_name(model_id: int) -> str | None:
    """Return the model name, such as 'Model 60 L' or 'Model 100 R', or None for a model ID not in the table."""
    return MODEL_NAMES.get(model_id)


def get_model_id(model_name: str | None) -> int | None:
    """Return the model ID a model name was made from, or None for a name not in the table."""
    return next((model_id for model_id, name in MODEL_NAMES.items() if name == model_name), None)


def unit_title(model_name: str | None) -> str:
    """Return the name a unit gets unless the user gives one: Airfi and its model, when known."""
    return f"Airfi {model_name}" if model_name else "Airfi"


def entry_title(model_name: str | None, serial: str) -> str:
    """Return the title that tells units apart in the list of entries: the model, or Airfi, and the serial number."""
    return f"{model_name or 'Airfi'} {serial}"


@dataclass
class AirfiDiscoveredDevice:
    """Represents a discovered Airfi device."""

    host: str
    serial: int
    model_id: int

    @property
    def model_name(self) -> str | None:
        """Return the model name, such as 'Model 60 L', or None for a model ID not in the table."""
        return get_model_name(self.model_id)

    @property
    def unique_key(self) -> str:
        """Return a unique identifier for deduplication.

        Uses serial only, since serial is the true device identifier.
        Host (IP) can change but serial remains constant.
        """
        return str(self.serial)


def parse_announcement(data: bytes, sender_ip: str) -> AirfiDiscoveredDevice | None:
    """Parse an Airfi announcement.

    Packet format (variable length, minimum 12 bytes):
    - Bytes 0-3: Device IPv4 address (little-endian octets)
    - Bytes 4-5: Device response port (little-endian uint16, must be 4000)
    - Bytes 6-9: Serial number (little-endian uint32)
    - Byte 10: Unknown/constant
    - Byte 11: Model ID

    Args:
        data: Raw packet bytes
        sender_ip: Source IP of sender

    Returns:
        Parsed device or None if invalid

    """
    if len(data) < 12:
        LOGGER.debug("Packet too short: %d bytes", len(data))
        return None

    device_port, serial, model_id = struct.unpack_from("<HIxB", data, 4)
    if device_port != DISCOVERY_DEVICE_PORT:
        LOGGER.debug("Ignoring non-Airfi packet (port %d)", device_port)
        return None
    if model_id == 0:
        LOGGER.debug("Invalid model_id: %d", model_id)
        return None

    packet_ip = socket.inet_ntoa(bytes(reversed(data[:4])))
    host = packet_ip if packet_ip != "0.0.0.0" else sender_ip
    return AirfiDiscoveredDevice(host=host, serial=serial, model_id=model_id)


def create_discovery_socket() -> socket.socket:
    """Open a non-blocking UDP socket that has joined the announcement multicast group."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((DISCOVERY_MULTICAST_GROUP, DISCOVERY_MULTICAST_PORT))
        mreq = socket.inet_aton(DISCOVERY_MULTICAST_GROUP) + socket.inet_aton("0.0.0.0")
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
        sock.setblocking(False)
    except OSError:
        sock.close()
        raise

    return sock


async def async_scan(timeout_seconds: float) -> list[AirfiDiscoveredDevice]:
    """
    Listen for unit announcements and return the units heard.

    Ends early once a unit has been heard and nothing more has for DISCOVERY_QUIET_PERIOD_SECONDS.

    Raises:
        OSError: If the socket cannot be opened, for example because of network issues or permissions.

    """
    devices: dict[str, AirfiDiscoveredDevice] = {}
    sock = create_discovery_socket()
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout_seconds
    try:
        async with asyncio.timeout_at(end) as deadline:
            # Waiting packets are received without a pause in which the timeout could take effect.
            while loop.time() < end:
                data, addr = await loop.sock_recvfrom(sock, 1024)
                if device := parse_announcement(data, addr[0]):
                    devices[device.unique_key] = device
                    deadline.reschedule(min(end, loop.time() + DISCOVERY_QUIET_PERIOD_SECONDS))
                    LOGGER.debug("Discovered device: %s (model %s)", device.host, device.model_name)
    except TimeoutError:
        LOGGER.debug("Discovery found %d device(s)", len(devices))
    except OSError as err:
        LOGGER.error("Discovery scan error: %s", err)
    finally:
        sock.close()
    return list(devices.values())


class AirfiDiscoveryListener(asyncio.DatagramProtocol):
    """
    Listen for unit announcements for as long as Home Assistant runs.

    Reports a unit only when it is new or announces itself from another address than before, since each unit
    announces itself every few seconds.
    """

    def __init__(self, hass: HomeAssistant, on_announcement: Callable[[AirfiDiscoveredDevice], None]) -> None:
        """Initialize the listener; nothing is opened before `async_start`."""
        self._hass = hass
        self._on_announcement = on_announcement
        self._transport: asyncio.DatagramTransport | None = None
        self._cancel_retry: CALLBACK_TYPE | None = None
        self._devices: dict[str, AirfiDiscoveredDevice] = {}

    async def async_start(self) -> None:
        """Join the multicast group, or try again later when the network is not ready."""
        try:
            sock = create_discovery_socket()
        except OSError as err:
            LOGGER.debug(
                "Discovery listener could not open its socket: %s; trying again in %s seconds",
                err,
                DISCOVERY_LISTENER_RETRY_SECONDS,
            )
            self._cancel_retry = async_call_later(self._hass, DISCOVERY_LISTENER_RETRY_SECONDS, self._async_retry)
            return
        self._transport, _ = await self._hass.loop.create_datagram_endpoint(lambda: self, sock=sock)

    async def _async_retry(self, _now: datetime) -> None:
        """Try to open the socket again."""
        self._cancel_retry = None
        await self.async_start()

    @callback
    def async_stop(self, _event: Event | None = None) -> None:
        """Leave the multicast group and cancel a pending retry."""
        if self._cancel_retry is not None:
            self._cancel_retry()
            self._cancel_retry = None
        if self._transport is not None:
            self._transport.close()
            self._transport = None

    @override
    def datagram_received(self, data: bytes, addr: tuple[str | int, ...]) -> None:
        """Record an announcement and report the unit when it is new or has moved."""
        if (device := parse_announcement(data, str(addr[0]))) is None:
            return
        previous = self._devices.pop(device.unique_key, None)
        self._devices[device.unique_key] = device
        if previous is None or previous.host != device.host:
            self._on_announcement(device)

    @callback
    def async_forget(self, serial: str) -> None:
        """Forget a unit, so its next announcement reports it again."""
        self._devices.pop(serial, None)

    def device_with_serial(self, serial: str) -> AirfiDiscoveredDevice | None:
        """Return the unit with this serial number as it last announced itself."""
        return self._devices.get(serial)

    def device_at(self, host: str) -> AirfiDiscoveredDevice | None:
        """Return the unit that last announced itself from this address."""
        return next((device for device in reversed(self._devices.values()) if device.host == host), None)


DATA_DISCOVERY_LISTENER: HassKey[AirfiDiscoveryListener] = HassKey(f"{DOMAIN}_discovery_listener")


def announced_device(hass: HomeAssistant, serial: str) -> AirfiDiscoveredDevice | None:
    """Return the unit with this serial number as it last announced itself to the running listener, if it has."""
    listener = hass.data.get(DATA_DISCOVERY_LISTENER)
    return listener.device_with_serial(serial) if listener else None


def announced_device_at(hass: HomeAssistant, host: str) -> AirfiDiscoveredDevice | None:
    """Return the unit that last announced itself from this address to the running listener, if any."""
    listener = hass.data.get(DATA_DISCOVERY_LISTENER)
    return listener.device_at(host) if listener else None


__all__ = [
    "DATA_DISCOVERY_LISTENER",
    "MODEL_NAMES",
    "AirfiDiscoveredDevice",
    "AirfiDiscoveryListener",
    "announced_device",
    "announced_device_at",
    "async_scan",
    "create_discovery_socket",
    "get_model_name",
    "parse_announcement",
]
