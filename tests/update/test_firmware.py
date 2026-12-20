"""Test the firmware update entity and the daily check behind it."""

import asyncio
from datetime import timedelta
import logging
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.airfi_home.api import AirfiApiClientConnectionError, AirfiFirmwareListError, AirfiFirmwareRelease
from custom_components.airfi_home.api.version import version_string
from custom_components.airfi_home.const import (
    DOMAIN,
    FIRMWARE_CHECK_INTERVAL,
    FIRMWARE_CHECK_RETRY_SECONDS,
    UPDATE_INTERVAL,
)
from custom_components.airfi_home.update.firmware import SUPPORT_URLS
from homeassistant.components.homeassistant import DOMAIN as HOMEASSISTANT_DOMAIN, SERVICE_UPDATE_ENTITY
from homeassistant.components.update import (
    ATTR_INSTALLED_VERSION,
    ATTR_LATEST_VERSION,
    DOMAIN as UPDATE_DOMAIN,
    UpdateEntityFeature,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_SUPPORTED_FEATURES,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    EntityCategory,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

TRANSLATIONS = Path(__file__).parents[2] / "custom_components" / DOMAIN / "translations"

ENTITY_ID = "update.airfi_model_60_l_firmware"
FAN_ENTITY_ID = "fan.airfi_model_60_l_ventilation"


def _state(hass: HomeAssistant) -> State:
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    return state


async def _set_up(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


async def _advance(hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta: timedelta) -> None:
    freezer.tick(delta)
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


@pytest.mark.integration
@pytest.mark.parametrize(
    ("latest", "state"),
    [("3.1.0", STATE_OFF), ("4.3.3", STATE_ON), ("3.0.2", STATE_OFF)],
    ids=["up to date", "newer released", "unit is ahead"],
)
async def test_state_compares_the_unit_with_the_newest_firmware(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    latest_firmware: AsyncMock,
    config_entry: MockConfigEntry,
    latest: str,
    state: str,
) -> None:
    """The entity is on only when a newer firmware than the unit's has been released, and offers no install."""
    latest_firmware.return_value = AirfiFirmwareRelease(latest)

    await _set_up(hass, config_entry)

    current = _state(hass)
    assert current.state == state
    assert current.attributes[ATTR_INSTALLED_VERSION] == "3.1.0"
    assert current.attributes[ATTR_LATEST_VERSION] == latest
    assert current.attributes[ATTR_SUPPORTED_FEATURES] == UpdateEntityFeature.RELEASE_NOTES
    entry = entity_registry.async_get(ENTITY_ID)
    assert entry is not None
    assert entry.unique_id == "12345678_firmware"
    assert entry.entity_category is EntityCategory.DIAGNOSTIC


@pytest.mark.integration
@pytest.mark.parametrize(
    ("register_value", "latest", "state"),
    [(440, "4.3.10", STATE_OFF), (500, "4.10.0", STATE_OFF), (490, "4.10.0", STATE_ON)],
    ids=["two-digit patch installed", "two-digit minor installed", "two-digit minor released"],
)
async def test_two_digit_version_parts_do_not_leave_the_entity_on(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    latest_firmware: AsyncMock,
    config_entry: MockConfigEntry,
    register_value: int,
    latest: str,
    state: str,
) -> None:
    """A two-digit part carries over in the unit's number, which below 1000 reads as a higher version, not a lower."""
    mock_api.get_data.return_value["firmware_version"] = version_string(register_value)
    latest_firmware.return_value = AirfiFirmwareRelease(latest)

    await _set_up(hass, config_entry)

    assert _state(hass).state == state


@pytest.mark.integration
async def test_updating_the_unit_turns_the_entity_off(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_api: SimpleNamespace,
    latest_firmware: AsyncMock,
    config_entry: MockConfigEntry,
) -> None:
    """The unit's own report of its new firmware is enough; no new check is needed."""
    latest_firmware.return_value = AirfiFirmwareRelease("4.3.3")
    await _set_up(hass, config_entry)
    assert _state(hass).state == STATE_ON

    mock_api.get_data.return_value["firmware_version"] = "4.3.3"
    await _advance(hass, freezer, UPDATE_INTERVAL + timedelta(seconds=1))

    assert _state(hass).state == STATE_OFF
    latest_firmware.assert_awaited_once()


@pytest.mark.integration
@pytest.mark.parametrize(("model_name", "model_id"), [("Model 60 R", 2), (None, None)], ids=["known", "unknown"])
async def test_check_matches_the_unit_model(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    latest_firmware: AsyncMock,
    config_entry: MockConfigEntry,
    model_id: int | None,
) -> None:
    """The model is matched in the response, so the unit gets the newest firmware made for it."""
    await _set_up(hass, config_entry)

    assert latest_firmware.await_args is not None
    assert latest_firmware.await_args.args[1] == model_id


@pytest.mark.integration
async def test_checks_once_a_day(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_api: SimpleNamespace,
    latest_firmware: AsyncMock,
    config_entry: MockConfigEntry,
) -> None:
    """After the check at setup, the next one is a day later."""
    await _set_up(hass, config_entry)
    latest_firmware.return_value = AirfiFirmwareRelease("4.3.3")

    await _advance(hass, freezer, FIRMWARE_CHECK_INTERVAL - timedelta(minutes=1))
    latest_firmware.assert_awaited_once()

    await _advance(hass, freezer, timedelta(minutes=2))
    assert latest_firmware.await_count == 2
    assert _state(hass).state == STATE_ON


@pytest.mark.integration
async def test_failed_first_check_is_unknown_and_retried_within_the_hour(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_api: SimpleNamespace,
    latest_firmware: AsyncMock,
    config_entry: MockConfigEntry,
) -> None:
    """Without internet the unit's entities work, and the check does not wait a day to recover."""
    latest_firmware.side_effect = AirfiFirmwareListError("unreachable")
    await _set_up(hass, config_entry)

    assert config_entry.state is ConfigEntryState.LOADED
    assert _state(hass).state == STATE_UNKNOWN
    fan = hass.states.get(FAN_ENTITY_ID)
    assert fan is not None
    assert fan.state != STATE_UNAVAILABLE

    latest_firmware.side_effect = None
    await _advance(hass, freezer, timedelta(seconds=FIRMWARE_CHECK_RETRY_SECONDS + 2))

    assert _state(hass).state == STATE_OFF


@pytest.mark.integration
async def test_failed_later_check_keeps_the_known_version(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_api: SimpleNamespace,
    latest_firmware: AsyncMock,
    config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An available update stays available through a server outage, which is logged once."""
    latest_firmware.return_value = AirfiFirmwareRelease("4.3.3")
    await _set_up(hass, config_entry)

    latest_firmware.side_effect = AirfiFirmwareListError("unreachable")
    await _advance(hass, freezer, FIRMWARE_CHECK_INTERVAL + timedelta(seconds=2))
    await _advance(hass, freezer, timedelta(seconds=FIRMWARE_CHECK_RETRY_SECONDS + 2))

    assert latest_firmware.await_count == 3
    assert _state(hass).state == STATE_ON
    errors = [record.getMessage() for record in caplog.records if record.levelno >= logging.WARNING]
    assert len([message for message in errors if "Could not check for a new firmware version" in message]) == 1


@pytest.mark.integration
async def test_unreachable_unit_makes_the_entity_unavailable(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
) -> None:
    """The entity follows the unit like every other one."""
    await _set_up(hass, config_entry)

    mock_api.get_data.side_effect = AirfiApiClientConnectionError("gone")
    await _advance(hass, freezer, UPDATE_INTERVAL + timedelta(seconds=1))

    assert _state(hass).state == STATE_UNAVAILABLE


@pytest.mark.integration
async def test_slow_server_does_not_delay_setup(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    latest_firmware: AsyncMock,
    config_entry: MockConfigEntry,
) -> None:
    """The unit's entities are ready while the first check still waits, and unloading cancels it."""

    async def _never_answer(_: object) -> str:
        await asyncio.Event().wait()
        raise AssertionError

    latest_firmware.side_effect = _never_answer
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert config_entry.state is ConfigEntryState.LOADED
    assert _state(hass).state == STATE_UNKNOWN
    assert await hass.config_entries.async_unload(config_entry.entry_id)


@pytest.mark.integration
async def test_disabled_entity_makes_no_request(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    latest_firmware: AsyncMock,
    config_entry: MockConfigEntry,
) -> None:
    """Disabling the entity is the user's way to keep Home Assistant from contacting Airfi's server."""
    config_entry.add_to_hass(hass)
    entity_registry.async_get_or_create(
        UPDATE_DOMAIN,
        DOMAIN,
        "12345678_firmware",
        config_entry=config_entry,
        disabled_by=er.RegistryEntryDisabler.USER,
    )
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await _advance(hass, freezer, FIRMWARE_CHECK_INTERVAL + timedelta(minutes=1))

    latest_firmware.assert_not_awaited()


@pytest.mark.integration
async def test_unload_stops_the_checks(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_api: SimpleNamespace,
    latest_firmware: AsyncMock,
    config_entry: MockConfigEntry,
) -> None:
    """An unloaded unit is not checked any more."""
    await _set_up(hass, config_entry)

    assert await hass.config_entries.async_unload(config_entry.entry_id)
    await _advance(hass, freezer, FIRMWARE_CHECK_INTERVAL + timedelta(minutes=1))

    latest_firmware.assert_awaited_once()


@pytest.mark.integration
async def test_update_entity_action_checks_now(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    latest_firmware: AsyncMock,
    config_entry: MockConfigEntry,
) -> None:
    """Checking for updates in Home Assistant's settings sends a new request at once."""
    assert await async_setup_component(hass, HOMEASSISTANT_DOMAIN, {})
    await _set_up(hass, config_entry)
    latest_firmware.return_value = AirfiFirmwareRelease("4.3.3")

    await hass.services.async_call(
        HOMEASSISTANT_DOMAIN, SERVICE_UPDATE_ENTITY, {ATTR_ENTITY_ID: ENTITY_ID}, blocking=True
    )

    assert _state(hass).state == STATE_ON


async def _release_notes(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> str | None:
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "update/release_notes", "entity_id": ENTITY_ID})
    response = await client.receive_json()
    assert response["success"]
    result = response["result"]
    # Home Assistant 2026.12 wraps the text in a dictionary; earlier versions return it as it is.
    return result["release_notes"] if isinstance(result, dict) else result


@pytest.mark.integration
@pytest.mark.parametrize(
    ("language", "support_url", "wording"),
    [
        ("en", "https://airfi.fi/en/support/", "Install firmware 4.3.3"),
        ("fi", "https://airfi.fi/tuki/", "Asenna laiteohjelmisto 4.3.3"),
        ("pl", "https://airfi.fi/pl/wsparcie/", "Zainstaluj oprogramowanie 4.3.3"),
        ("sv", "https://airfi.fi/sv/stod/", "Installera firmware 4.3.3"),
        ("de", "https://airfi.fi/en/support/", "Install firmware 4.3.3"),
    ],
)
async def test_available_update_says_how_to_install_it(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    mock_api: SimpleNamespace,
    latest_firmware: AsyncMock,
    config_entry: MockConfigEntry,
    language: str,
    support_url: str,
    wording: str,
) -> None:
    """The instructions come in Home Assistant's language, or English, with Airfi's page in the same language."""
    latest_firmware.return_value = AirfiFirmwareRelease("4.3.3")
    await _set_up(hass, config_entry)
    # Set afterwards: the entity ID is made from the entity's name in the language of the moment it is created.
    hass.config.language = language

    notes = await _release_notes(hass, hass_ws_client)

    assert notes is not None
    assert notes.startswith(wording)
    assert f"({support_url})" in notes


@pytest.mark.integration
async def test_no_instructions_without_an_update(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
) -> None:
    """A unit that is up to date has nothing to install."""
    await _set_up(hass, config_entry)

    assert await _release_notes(hass, hass_ws_client) is None


@pytest.mark.unit
def test_every_translation_links_to_its_own_support_page() -> None:
    """A language added to the translations needs its page here, or its instructions link to the English one."""
    assert set(SUPPORT_URLS) == {path.stem for path in TRANSLATIONS.glob("*.json")}


@pytest.mark.integration
@pytest.mark.parametrize(
    ("language", "changes_heading", "install_heading", "wording"),
    [
        ("en", "Changes described by Airfi", "How to install", "Install firmware 4.3.3"),
        ("fi", "Airfin kuvaamat muutokset", "Näin asennat päivityksen", "Asenna laiteohjelmisto 4.3.3"),
    ],
)
async def test_airfi_description_comes_before_the_instructions(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    mock_api: SimpleNamespace,
    latest_firmware: AsyncMock,
    config_entry: MockConfigEntry,
    language: str,
    changes_heading: str,
    install_heading: str,
    wording: str,
) -> None:
    """Airfi's own text, limited to what is newer than the unit's 3.1.0, stays English under a translated heading."""
    latest_firmware.return_value = AirfiFirmwareRelease(
        "4.3.3", "Version 4.3.3\n-Bugfixes\n-Communication improvements\n\nVersion 3.1.0\n-Older change"
    )
    await _set_up(hass, config_entry)
    hass.config.language = language

    notes = await _release_notes(hass, hass_ws_client)

    assert notes is not None
    assert notes.startswith(
        f"### {changes_heading}\n\n**4.3.3**\n\n- Bugfixes\n- Communication improvements\n\n### {install_heading}\n\n{wording}"
    )
    assert "Older change" not in notes
