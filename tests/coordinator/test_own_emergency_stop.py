"""Test that the coordinator tells an emergency stop it made from any other, also over a restart."""

from datetime import timedelta
from types import SimpleNamespace
from typing import Any

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.airfi_home.api.registers import EMERGENCY_STOP, FAN_SPEED, FIRE_RISK_ALARM, FORCED_CONTROL
from custom_components.airfi_home.const import (
    DOMAIN,
    ISSUE_VENTILATION_FAULT,
    STOPPED_ISSUE_SECONDS,
    UNEXPLAINED_STOP_ISSUE_SECONDS,
    UPDATE_INTERVAL,
)
from custom_components.airfi_home.coordinator.ventilation import StopCause
from custom_components.airfi_home.utils.fan import FORCED_CONTROL_OFF, FORCED_CONTROL_STOP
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


def _report_stop(mock_api: SimpleNamespace, *, on: bool) -> None:
    data = mock_api.get_data.return_value
    data["input_registers"][EMERGENCY_STOP.address - 1] = int(on)
    data["holding_registers"][FORCED_CONTROL.address - 1] = int(on)
    data["holding_registers"][FAN_SPEED.address - 1] = 0 if on else 3


async def _stop(mock_api: SimpleNamespace, entry: MockConfigEntry) -> None:
    coordinator = entry.runtime_data.coordinator
    await coordinator.async_write(FORCED_CONTROL, FORCED_CONTROL_STOP)
    _report_stop(mock_api, on=True)
    await coordinator.async_refresh()


async def _poll(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, after: float = UPDATE_INTERVAL.total_seconds()
) -> None:
    freezer.tick(timedelta(seconds=after))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


def _issue_key(hass: HomeAssistant, entry: MockConfigEntry) -> str | None:
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"{ISSUE_VENTILATION_FAULT}_{entry.entry_id}")
    return None if issue is None or not issue.active else issue.translation_key


async def test_own_stop_raises_its_fixable_issue_after_half_an_hour(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_api: SimpleNamespace, init_integration: MockConfigEntry
) -> None:
    """Whoever made the stop knows about it; only one that is forgotten needs an issue."""
    await _stop(mock_api, init_integration)
    await _poll(hass, freezer, STOPPED_ISSUE_SECONDS - 1)
    assert _issue_key(hass, init_integration) is None

    await _poll(hass, freezer)
    assert _issue_key(hass, init_integration) == OWN
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"{ISSUE_VENTILATION_FAULT}_{init_integration.entry_id}")
    assert issue is not None
    assert issue.is_fixable
    assert issue.learn_more_url is None


async def test_own_stop_is_remembered_over_a_restart(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
    storage: dict[str, Any],
) -> None:
    """Without it, a restart would raise the issue about a stop of unknown origin at once."""
    await _stop(mock_api, init_integration)
    assert _stored(storage)

    await hass.config_entries.async_reload(init_integration.entry_id)
    await hass.async_block_till_done()
    await _poll(hass, freezer)
    await _poll(hass, freezer)

    assert init_integration.runtime_data.coordinator.stop_cause is StopCause.OWN_EMERGENCY_STOP
    assert _issue_key(hass, init_integration) is None


async def test_own_stop_is_forgotten_once_a_poll_shows_that_it_has_ended(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
    storage: dict[str, Any],
) -> None:
    """A power cut or another system can end it, and the next stop is then someone else's."""
    await _stop(mock_api, init_integration)
    _report_stop(mock_api, on=False)
    await _poll(hass, freezer)
    assert not _stored(storage)

    _report_stop(mock_api, on=True)
    await _poll(hass, freezer)
    await _poll(hass, freezer)
    assert _issue_key(hass, init_integration) == OTHER


async def test_stop_that_outlasts_its_release_is_not_the_integrations_own(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
    storage: dict[str, Any],
) -> None:
    """The stop circuit then holds it, although no poll has shown the unit without a stop."""
    await _stop(mock_api, init_integration)
    await init_integration.runtime_data.coordinator.async_write(FORCED_CONTROL, FORCED_CONTROL_OFF)
    assert not _stored(storage)

    await _poll(hass, freezer)
    await _poll(hass, freezer)
    assert _issue_key(hass, init_integration) == OTHER


async def test_stop_that_was_already_on_does_not_become_the_integrations_own(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_api: SimpleNamespace, init_integration: MockConfigEntry
) -> None:
    """Pressing the button during a stop by the circuit must not delay the issue about it."""
    _report_stop(mock_api, on=True)
    await _poll(hass, freezer)
    await _stop(mock_api, init_integration)

    await _poll(hass, freezer)
    assert _issue_key(hass, init_integration) == OTHER


async def test_repeated_stop_stays_the_integrations_own(
    mock_api: SimpleNamespace, init_integration: MockConfigEntry
) -> None:
    """An automation may press the button for every detector that goes off."""
    await _stop(mock_api, init_integration)
    await _stop(mock_api, init_integration)

    assert init_integration.runtime_data.coordinator.stop_cause is StopCause.OWN_EMERGENCY_STOP


async def test_alarm_during_an_own_stop_is_shown_at_once(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_api: SimpleNamespace, init_integration: MockConfigEntry
) -> None:
    """The alarm has its own issue, and the own stop is still known after it."""
    await _stop(mock_api, init_integration)
    inputs = mock_api.get_data.return_value["input_registers"]
    inputs[FIRE_RISK_ALARM.address - 1] = 1
    await _poll(hass, freezer)
    assert _issue_key(hass, init_integration) == f"{ISSUE_VENTILATION_FAULT}_fire_risk_alarm"

    inputs[FIRE_RISK_ALARM.address - 1] = 0
    await _poll(hass, freezer)
    await _poll(hass, freezer, UNEXPLAINED_STOP_ISSUE_SECONDS)
    assert _issue_key(hass, init_integration) is None
    assert init_integration.runtime_data.coordinator.stop_cause is StopCause.OWN_EMERGENCY_STOP


async def test_removing_the_entry_deletes_what_is_stored(
    hass: HomeAssistant, mock_api: SimpleNamespace, init_integration: MockConfigEntry, storage: dict[str, Any]
) -> None:
    """A unit that is added again starts without an earlier stop."""
    await _stop(mock_api, init_integration)

    await hass.config_entries.async_remove(init_integration.entry_id)
    await hass.async_block_till_done()

    assert not _stored(storage)


async def test_stop_made_during_an_alarm_is_the_integrations_own_once_the_alarm_has_ended(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_api: SimpleNamespace, init_integration: MockConfigEntry
) -> None:
    """The unit would have started its fans after the alarm; only the button's stop keeps them stopped."""
    inputs = mock_api.get_data.return_value["input_registers"]
    inputs[FIRE_RISK_ALARM.address - 1] = 1
    _report_stop(mock_api, on=True)
    await _poll(hass, freezer)
    await _stop(mock_api, init_integration)

    inputs[FIRE_RISK_ALARM.address - 1] = 0
    await _poll(hass, freezer)
    await _poll(hass, freezer)

    assert init_integration.runtime_data.coordinator.stop_cause is StopCause.OWN_EMERGENCY_STOP


async def test_poll_between_two_attempts_does_not_make_the_stop_someone_elses(
    mock_api: SimpleNamespace, init_integration: MockConfigEntry
) -> None:
    """The client repeats a lost write after a second, and a poll in between can already show the stop."""
    coordinator = init_integration.runtime_data.coordinator

    async def poll_before_the_response(_address: int, _value: int) -> None:
        _report_stop(mock_api, on=True)
        await coordinator.async_refresh()

    mock_api.write_holding_register.side_effect = poll_before_the_response
    await coordinator.async_write(FORCED_CONTROL, FORCED_CONTROL_STOP)
    await coordinator.async_refresh()

    assert coordinator.stop_cause is StopCause.OWN_EMERGENCY_STOP
