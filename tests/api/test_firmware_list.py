"""Test reading the newest firmware and its description from Airfi's server."""

import json
from typing import Any

import aiohttp
import pytest
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.airfi_home.api import AirfiFirmwareListError, AirfiFirmwareRelease, async_get_latest_firmware
from custom_components.airfi_home.api.firmware_list import parse_firmware_list
from custom_components.airfi_home.const import FIRMWARE_LIST_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession


def _entry(version: int, description: str = "", **fields: Any) -> dict[str, Any]:
    return {
        "checksum": "1bbc4b5a27adc666e6dfe4663b077974",
        "version": version,
        "description": description,
        "date": "2026-11-18 15:51",
        "compatible": list(range(47)),
        "type": "stable",
    } | fields


# Two entries as the server lists them, newest last.
LIST = [
    _entry(262400, "Version 4.1.0\n-Bugfixes"),
    _entry(262915, "Version 4.3.3\n-Bugfixes\n-Communication improvements"),
]


@pytest.mark.unit
def test_parse_firmware_list() -> None:
    """The newest entry gives the version, unpacked from its number, and Airfi's description as it is."""
    assert parse_firmware_list(json.dumps(LIST)) == AirfiFirmwareRelease(
        "4.3.3", "Version 4.3.3\n-Bugfixes\n-Communication improvements"
    )


@pytest.mark.unit
def test_parse_takes_the_highest_version_wherever_it_is() -> None:
    """The list's order is not relied on, and a two-digit part is not mistaken for a smaller version."""
    entries = [_entry(0x040A00, "ten"), *LIST, _entry(0x040309, "nine")]

    assert parse_firmware_list(json.dumps(entries)) == AirfiFirmwareRelease("4.10.0", "ten")


@pytest.mark.unit
@pytest.mark.parametrize(
    "entry",
    [
        _entry(0x050000, type="beta"),
        _entry(0x050000, type=None),
        {"version": 0x050000, "description": ""},
        _entry(0x050000) | {"version": "5.0.0"},
        _entry(0x050000) | {"version": 5.0},
        _entry(0x050000) | {"version": True},
        _entry(-1),
        "5.0.0",
    ],
    ids=["beta", "no type", "type missing", "version text", "version float", "version bool", "negative", "not object"],
)
def test_parse_skips_what_is_not_a_stable_release(entry: object) -> None:
    """Only a stable entry with a whole-number version counts; anything else leaves the newest stable one."""
    assert parse_firmware_list(json.dumps([*LIST, entry])).version == "4.3.3"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("compatible", "version"),
    [([1, 2], "5.0.0"), ([3, 4], "4.3.3"), ([], "5.0.0"), (None, "5.0.0")],
    ids=["lists the model", "lists other models", "empty list", "no list"],
)
def test_parse_takes_the_newest_firmware_for_the_model(compatible: list[int] | None, version: str) -> None:
    """A firmware whose list of models leaves the unit's out is not offered to it; an empty or missing list fits all."""
    entries = [*LIST, _entry(0x050000) | {"compatible": compatible}]

    assert parse_firmware_list(json.dumps(entries), model_id=2).version == version


@pytest.mark.unit
def test_parse_without_a_model_takes_the_newest_for_any() -> None:
    """A unit whose model is not known is offered the newest firmware, as the unit's own check does."""
    entries = [*LIST, _entry(0x050000, compatible=[3, 4])]

    assert parse_firmware_list(json.dumps(entries)).version == "5.0.0"


@pytest.mark.unit
def test_parse_rejects_a_list_with_nothing_for_the_model() -> None:
    """No firmware for the model is an error, not another model's version."""
    with pytest.raises(AirfiFirmwareListError):
        parse_firmware_list(json.dumps([_entry(262915, compatible=[3, 4])]), model_id=1)


@pytest.mark.unit
@pytest.mark.parametrize("description", [None, 5], ids=["null", "number"])
def test_parse_reads_a_missing_description_as_empty(description: object) -> None:
    """The version is still worth showing without Airfi's text."""
    entry = _entry(262915) | {"description": description}

    assert parse_firmware_list(json.dumps([entry])) == AirfiFirmwareRelease("4.3.3", "")


@pytest.mark.unit
@pytest.mark.parametrize(
    "body",
    ["", "[]", "{}", '"4.3.3"', json.dumps([_entry(262915, type="beta")]), "<html>Service unavailable</html>"],
    ids=["empty", "empty list", "object", "string", "no stable entry", "html"],
)
def test_parse_rejects_anything_else(body: str) -> None:
    """A response in another format is an error, never a guessed version."""
    with pytest.raises(AirfiFirmwareListError):
        parse_firmware_list(body)


@pytest.mark.unit
async def test_get_latest_firmware(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """The request is a plain GET that carries nothing about the unit."""
    aioclient_mock.get(FIRMWARE_LIST_URL, text=json.dumps(LIST))

    release = await async_get_latest_firmware(async_get_clientsession(hass), 1)

    assert release.version == "4.3.3"
    [(method, url, data, headers)] = aioclient_mock.mock_calls
    assert (method, str(url), data, headers) == ("GET", FIRMWARE_LIST_URL, None, None)


@pytest.mark.unit
@pytest.mark.parametrize("status", [404, 500])
async def test_get_latest_firmware_http_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, status: int
) -> None:
    """An error page is not read as a list."""
    aioclient_mock.get(FIRMWARE_LIST_URL, status=status)

    with pytest.raises(AirfiFirmwareListError):
        await async_get_latest_firmware(async_get_clientsession(hass), None)


@pytest.mark.unit
@pytest.mark.parametrize("error", [TimeoutError(), aiohttp.ClientConnectionError("refused")])
async def test_get_latest_firmware_unreachable(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, error: Exception
) -> None:
    """A server that cannot be reached raises the client's own error."""
    aioclient_mock.get(FIRMWARE_LIST_URL, exc=error)

    with pytest.raises(AirfiFirmwareListError):
        await async_get_latest_firmware(async_get_clientsession(hass), None)
