"""Read the newest released firmware, and Airfi's description of it, from Airfi's server."""

import asyncio
from dataclasses import dataclass
import json
from typing import Any

import aiohttp

from .client import AirfiApiClientError

# The certificate is for the name, not the IP address.
FIRMWARE_LIST_URL = "https://cloud.airfi.fi:16000/v1/firmwares"
REQUEST_TIMEOUT_SECONDS = 10


class AirfiFirmwareListError(AirfiApiClientError):
    """Exception raised when the newest firmware cannot be read from Airfi's server."""


@dataclass(frozen=True, slots=True)
class AirfiFirmwareRelease:
    """The newest firmware Airfi has released, and Airfi's own description of it."""

    version: str
    description: str = ""


def _unpack_version(packed: int) -> str:
    """Return the version the server packs into one number, such as 262915 for 4.3.3."""
    return f"{packed >> 16}.{(packed >> 8) & 0xFF}.{packed & 0xFF}"


def _fits(entry: dict[str, Any], model_id: int | None) -> bool:
    """Return whether the entry's list of compatible model IDs includes the unit's; an empty or missing list fits all."""
    compatible = entry.get("compatible")
    return model_id is None or not isinstance(compatible, list) or not compatible or model_id in compatible


def parse_firmware_list(body: str, model_id: int | None = None) -> AirfiFirmwareRelease:
    """Return the newest stable firmware for the model in the server's list of every released firmware.

    An entry without a whole-number version is skipped; one without a description has an empty one. With no model ID,
    every entry fits.

    Raises:
        AirfiFirmwareListError: If the text is not a list naming at least one stable firmware for the model.
    """
    try:
        entries = json.loads(body)
    except ValueError:
        entries = None
    if not isinstance(entries, list):
        msg = "The response is not a firmware list"
        raise AirfiFirmwareListError(msg)
    releases: list[tuple[int, str]] = []
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("type") != "stable" or not _fits(entry, model_id):
            continue
        version = entry.get("version")
        if not isinstance(version, int) or isinstance(version, bool) or version < 0:
            continue
        description = entry.get("description")
        releases.append((version, description if isinstance(description, str) else ""))
    if not releases:
        msg = "The firmware list names no stable firmware for this model"
        raise AirfiFirmwareListError(msg)
    packed, description = max(releases, key=lambda release: release[0])
    return AirfiFirmwareRelease(version=_unpack_version(packed), description=description)


async def async_get_latest_firmware(session: aiohttp.ClientSession, model_id: int | None) -> AirfiFirmwareRelease:
    """Return the newest firmware Airfi has released for the model, or for any model when it is not known.

    The request contains nothing about the unit or its owner: the model is matched in the response.

    Raises:
        AirfiFirmwareListError: If the server cannot be reached or does not return a firmware list.
    """
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT_SECONDS), session.get(FIRMWARE_LIST_URL) as response:
            response.raise_for_status()
            body = await response.text(errors="replace")
    except (TimeoutError, aiohttp.ClientError) as exception:
        msg = f"Could not read the firmware list: {exception or type(exception).__name__}"
        raise AirfiFirmwareListError(msg) from exception
    return parse_firmware_list(body, model_id)
