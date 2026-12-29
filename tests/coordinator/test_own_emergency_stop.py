"""Test that the coordinator tells an emergency stop it made from any other, also over a restart."""

from collections.abc import Callable, Coroutine
from types import SimpleNamespace
from typing import Any

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.api.registers import FIRE_RISK_ALARM
from custom_components.airfi_home.const import (
    DOMAIN,
    ISSUE_VENTILATION_FAULT,
    STOPPED_ISSUE_SECONDS,
    UNEXPLAINED_STOP_ISSUE_SECONDS,
)
from custom_components.airfi_home.coordinator.ventilation import StopCause
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

pytestmark = pytest.mark.integration

OWN = f"{ISSUE_VENTILATION_FAULT}_own_emergency_stop"
OTHER = f"{ISSUE_VENTILATION_FAULT}_emergency_stop"


@pytest.fixture(autouse=True)
def storage(hass_storage: dict[str, Any]) -> dict[str, Any]:
    """Keep what the integration stores in memory, and return it."""
    return hass_storage


def _stored(storage: dict[str, Any]) -> bool:
    return any(key.startswith(f"{DOMAIN}.") for key in storage)


async def _stop(emergency_stop: Callable[..., None], entry: MockConfigEntry) -> None:
    coordinator = entry.runtime_data.coordinator
    await coordinator.async_set_emergency_stop(on=True)
    emergency_stop(on=True)
    await coordinator.async_refresh()


def _issue_key(hass: HomeAssistant, entry: MockConfigEntry) -> str | None:
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"{ISSUE_VENTILATION_FAULT}_{entry.entry_id}")
    return None if issue is None or not issue.active else issue.translation_key


async def test_own_stop_raises_its_fixable_issue_after_half_an_hour(
    hass: HomeAssistant,
    advance: Callable[..., Coroutine[None, None, None]],
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
) -> None:
    """Whoever made the stop knows about it; only one that is forgotten needs an issue."""
    await _stop(emergency_stop, init_integration)
    await advance(STOPPED_ISSUE_SECONDS - 1)
    assert _issue_key(hass, init_integration) is None

    await advance()
    assert _issue_key(hass, init_integration) == OWN
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"{ISSUE_VENTILATION_FAULT}_{init_integration.entry_id}")
    assert issue is not None
    assert issue.is_fixable
    assert issue.learn_more_url is None


async def test_own_stop_is_remembered_over_a_restart(
    hass: HomeAssistant,
    advance: Callable[..., Coroutine[None, None, None]],
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
    storage: dict[str, Any],
) -> None:
    """Without it, a restart would raise the issue about a stop of unknown origin at once."""
    await _stop(emergency_stop, init_integration)
    assert _stored(storage)

    await hass.config_entries.async_reload(init_integration.entry_id)
    await hass.async_block_till_done()
    await advance()
    await advance()

    assert init_integration.runtime_data.coordinator.data.ventilation.stop_cause is StopCause.OWN_EMERGENCY_STOP
    assert _issue_key(hass, init_integration) is None


async def test_own_stop_is_forgotten_once_a_poll_shows_that_it_has_ended(
    hass: HomeAssistant,
    advance: Callable[..., Coroutine[None, None, None]],
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
    storage: dict[str, Any],
) -> None:
    """A power cut or another system can end it, and the next stop is then someone else's."""
    await _stop(emergency_stop, init_integration)
    emergency_stop(on=False)
    await advance()
    assert not _stored(storage)

    emergency_stop(on=True)
    await advance()
    await advance()
    assert _issue_key(hass, init_integration) == OTHER


async def test_stop_that_outlasts_its_release_is_not_the_integrations_own(
    hass: HomeAssistant,
    advance: Callable[..., Coroutine[None, None, None]],
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
    storage: dict[str, Any],
) -> None:
    """The stop circuit then holds it, although no poll has shown the unit without a stop."""
    await _stop(emergency_stop, init_integration)
    await init_integration.runtime_data.coordinator.async_set_emergency_stop(on=False)
    assert not _stored(storage)

    await advance()
    await advance()
    assert _issue_key(hass, init_integration) == OTHER


async def test_stop_that_was_already_on_does_not_become_the_integrations_own(
    hass: HomeAssistant,
    advance: Callable[..., Coroutine[None, None, None]],
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
) -> None:
    """Pressing the button during a stop by the circuit must not delay the issue about it."""
    emergency_stop(on=True)
    await advance()
    await _stop(emergency_stop, init_integration)

    await advance()
    assert _issue_key(hass, init_integration) == OTHER


async def test_repeated_stop_stays_the_integrations_own(
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
) -> None:
    """An automation may press the button for every detector that goes off."""
    await _stop(emergency_stop, init_integration)
    await _stop(emergency_stop, init_integration)

    assert init_integration.runtime_data.coordinator.data.ventilation.stop_cause is StopCause.OWN_EMERGENCY_STOP


async def test_alarm_during_an_own_stop_is_shown_at_once(
    hass: HomeAssistant,
    advance: Callable[..., Coroutine[None, None, None]],
    mock_api: SimpleNamespace,
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
) -> None:
    """The alarm has its own issue, and the own stop is still known after it."""
    await _stop(emergency_stop, init_integration)
    inputs = mock_api.get_data.return_value["input_registers"]
    inputs[FIRE_RISK_ALARM.address - 1] = 1
    await advance()
    assert _issue_key(hass, init_integration) == f"{ISSUE_VENTILATION_FAULT}_fire_risk_alarm"

    inputs[FIRE_RISK_ALARM.address - 1] = 0
    await advance()
    await advance(UNEXPLAINED_STOP_ISSUE_SECONDS)
    assert _issue_key(hass, init_integration) is None
    assert init_integration.runtime_data.coordinator.data.ventilation.stop_cause is StopCause.OWN_EMERGENCY_STOP


async def test_removing_the_entry_deletes_what_is_stored(
    hass: HomeAssistant,
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
    storage: dict[str, Any],
) -> None:
    """A unit that is added again starts without an earlier stop."""
    await _stop(emergency_stop, init_integration)

    await hass.config_entries.async_remove(init_integration.entry_id)
    await hass.async_block_till_done()

    assert not _stored(storage)


async def test_stop_made_during_an_alarm_is_the_integrations_own_once_the_alarm_has_ended(
    advance: Callable[..., Coroutine[None, None, None]],
    mock_api: SimpleNamespace,
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
) -> None:
    """The unit would have started its fans after the alarm; only the button's stop keeps them stopped."""
    inputs = mock_api.get_data.return_value["input_registers"]
    inputs[FIRE_RISK_ALARM.address - 1] = 1
    emergency_stop(on=True)
    await advance()
    await _stop(emergency_stop, init_integration)

    inputs[FIRE_RISK_ALARM.address - 1] = 0
    await advance()
    await advance()

    assert init_integration.runtime_data.coordinator.data.ventilation.stop_cause is StopCause.OWN_EMERGENCY_STOP


async def test_poll_between_two_attempts_does_not_make_the_stop_someone_elses(
    mock_api: SimpleNamespace,
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
) -> None:
    """The client repeats a lost write after a second, and a poll in between can already show the stop."""
    coordinator = init_integration.runtime_data.coordinator

    async def poll_before_the_response(_address: int, _value: int) -> None:
        emergency_stop(on=True)
        await coordinator.async_refresh()

    mock_api.write_holding_register.side_effect = poll_before_the_response
    await coordinator.async_set_emergency_stop(on=True)
    await coordinator.async_refresh()

    assert coordinator.data.ventilation.stop_cause is StopCause.OWN_EMERGENCY_STOP
