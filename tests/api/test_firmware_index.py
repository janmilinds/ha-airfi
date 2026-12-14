"""Test reading the newest firmware version from Airfi's server."""

import aiohttp
import pytest
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.airfi_home.api import AirfiFirmwareIndexError, async_get_latest_firmware
from custom_components.airfi_home.api.firmware_index import parse_firmware_index
from custom_components.airfi_home.const import FIRMWARE_INDEX_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

CHECKSUM = "1bbc4b5a27adc666e6dfe4663b077974"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("body", "version"),
    [(f"{CHECKSUM} 4 3 3", "4.3.3"), (f"{CHECKSUM} 4 10 0\r\n", "4.10.0")],
)
def test_parse_firmware_index(body: str, version: str) -> None:
    """The three numbers after the checksum are the version."""
    assert parse_firmware_index(body) == version


@pytest.mark.unit
@pytest.mark.parametrize(
    "body",
    ["", "4 3 3", f"{CHECKSUM} 4 3", f"{CHECKSUM[:-1]} 4 3 3", f"{CHECKSUM} 4 3 x", "<html>Service unavailable</html>"],
)
def test_parse_rejects_anything_else(body: str) -> None:
    """A response in another format is an error, never a guessed version."""
    with pytest.raises(AirfiFirmwareIndexError):
        parse_firmware_index(body)


@pytest.mark.unit
async def test_get_latest_firmware(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """The request is a plain GET that carries nothing about the unit."""
    aioclient_mock.get(FIRMWARE_INDEX_URL, text=f"{CHECKSUM} 4 3 3")

    assert await async_get_latest_firmware(async_get_clientsession(hass)) == "4.3.3"

    [(method, url, data, headers)] = aioclient_mock.mock_calls
    assert (method, str(url), data, headers) == ("GET", FIRMWARE_INDEX_URL, None, None)


@pytest.mark.unit
@pytest.mark.parametrize("status", [404, 500])
async def test_get_latest_firmware_http_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, status: int
) -> None:
    """An error page is not read as an index."""
    aioclient_mock.get(FIRMWARE_INDEX_URL, status=status)

    with pytest.raises(AirfiFirmwareIndexError):
        await async_get_latest_firmware(async_get_clientsession(hass))


@pytest.mark.unit
@pytest.mark.parametrize("error", [TimeoutError(), aiohttp.ClientConnectionError("refused")])
async def test_get_latest_firmware_unreachable(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, error: Exception
) -> None:
    """A server that cannot be reached raises the client's own error."""
    aioclient_mock.get(FIRMWARE_INDEX_URL, exc=error)

    with pytest.raises(AirfiFirmwareIndexError):
        await async_get_latest_firmware(async_get_clientsession(hass))
