"""Read the newest released firmware version from Airfi's server."""

import asyncio
import re

import aiohttp

from custom_components.airfi_home.const import FIRMWARE_INDEX_URL

from .client import AirfiApiClientError

REQUEST_TIMEOUT_SECONDS = 10

# The image's MD5 checksum, then the major, minor and patch number, such as "1bbc…7974 4 3 3".
_INDEX_PATTERN = re.compile(r"[0-9a-f]{32} (\d+) (\d+) (\d+)", re.ASCII)


class AirfiFirmwareIndexError(AirfiApiClientError):
    """Exception raised when the newest firmware version cannot be read from Airfi's server."""


def parse_firmware_index(body: str) -> str:
    """Return the version the firmware index names, such as 4.3.3.

    Raises:
        AirfiFirmwareIndexError: If the text is not a firmware index.
    """
    if (match := _INDEX_PATTERN.fullmatch(body.strip())) is None:
        msg = "The response is not a firmware index"
        raise AirfiFirmwareIndexError(msg)
    return ".".join(str(int(part)) for part in match.groups())


async def async_get_latest_firmware(session: aiohttp.ClientSession) -> str:
    """Return the newest firmware version Airfi has released, the same for every model.

    The request contains nothing about the unit or its owner.

    Raises:
        AirfiFirmwareIndexError: If the server cannot be reached or does not return a firmware index.
    """
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT_SECONDS), session.get(FIRMWARE_INDEX_URL) as response:
            response.raise_for_status()
            body = await response.text(errors="replace")
    except (TimeoutError, aiohttp.ClientError) as exception:
        msg = f"Could not read the firmware index: {exception or type(exception).__name__}"
        raise AirfiFirmwareIndexError(msg) from exception
    return parse_firmware_index(body)
