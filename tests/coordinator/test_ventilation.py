"""Test the issues about fans that speed 0 has stopped, and about fans that stand for any other reason."""

from collections.abc import Callable, Coroutine
from types import SimpleNamespace

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.api import registers
from custom_components.airfi_home.api.client import AirfiApiClientConnectionError
from custom_components.airfi_home.const import (
    DOMAIN,
    EMERGENCY_STOP_ISSUE_SECONDS,
    ISSUE_VENTILATION_FAULT,
    ISSUE_VENTILATION_STOPPED,
    STOPPED_ISSUE_SECONDS,
    UNEXPLAINED_STOP_ISSUE_SECONDS,
    UPDATE_INTERVAL,
    VENTILATION_FAULT_DOCS_URL,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

SPEED = registers.FAN_SPEED.address
ALARM_ACKNOWLEDGEMENT = 27
FORCED_CONTROL = registers.FORCED_CONTROL.address
EMERGENCY_STOP = registers.EMERGENCY_STOP.address
FAN_FAULT = registers.FAN_FAULT.address
FIRE_RISK_ALARM = registers.FIRE_RISK_ALARM.address
FREEZING_RISK = registers.FREEZING_RISK_ALARM.address


def _issue(
    issue_registry: ir.IssueRegistry, entry: MockConfigEntry, kind: str = ISSUE_VENTILATION_STOPPED
) -> ir.IssueEntry | None:
    return issue_registry.async_get_issue(DOMAIN, f"{kind}_{entry.entry_id}")


@pytest.fixture
def holding_registers(mock_api: SimpleNamespace) -> list[int]:
    """Return the holding registers of a unit that runs at speed 3, for a test to change."""
    registers: list[int] = mock_api.get_data.return_value["holding_registers"]
    registers[SPEED - 1] = 3
    return registers


@pytest.mark.integration
async def test_long_stop_raises_an_issue_until_it_is_released(
    advance: Callable[..., Coroutine[None, None, None]],
    issue_registry: ir.IssueRegistry,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
) -> None:
    """Speed 0 raises the issue after the time, and the first poll without the stop closes it."""
    holding_registers[SPEED - 1] = 0
    await advance()
    await advance(STOPPED_ISSUE_SECONDS - 1)
    assert _issue(issue_registry, init_integration) is None

    await advance()
    issue = _issue(issue_registry, init_integration)
    assert issue is not None
    assert issue.is_fixable
    assert issue.translation_placeholders == {"name": init_integration.data[CONF_NAME]}

    holding_registers[SPEED - 1] = 3
    await advance()
    assert _issue(issue_registry, init_integration) is None


@pytest.mark.integration
async def test_outage_does_not_interrupt_the_stop(
    advance: Callable[..., Coroutine[None, None, None]],
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
) -> None:
    """The stop is timed from when it was first seen, over the polls that fail in between."""
    holding_registers[SPEED - 1] = 0
    await advance()
    mock_api.get_data.side_effect = AirfiApiClientConnectionError("lost")
    await advance(STOPPED_ISSUE_SECONDS)
    assert _issue(issue_registry, init_integration) is None

    mock_api.get_data.side_effect = None
    await advance()
    assert _issue(issue_registry, init_integration) is not None


@pytest.mark.integration
async def test_other_stops_raise_no_issue(
    advance: Callable[..., Coroutine[None, None, None]],
    issue_registry: ir.IssueRegistry,
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
) -> None:
    """During an emergency stop the speed reads 0 as well, which is not a stop by speed 0."""
    emergency_stop(on=True)
    await advance()
    await advance(2 * STOPPED_ISSUE_SECONDS)

    assert _issue(issue_registry, init_integration) is None


@pytest.mark.integration
@pytest.mark.parametrize(("speed", "still_open"), [(0, True), (3, False)])
async def test_issue_from_before_a_reload_follows_the_unit(
    hass: HomeAssistant,
    advance: Callable[..., Coroutine[None, None, None]],
    issue_registry: ir.IssueRegistry,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
    speed: int,
    still_open: bool,
) -> None:
    """A reload keeps an issue the user ignored while the fans stay stopped, and closes it once they run."""
    holding_registers[SPEED - 1] = 0
    await advance()
    await advance(STOPPED_ISSUE_SECONDS)
    ir.async_ignore_issue(hass, DOMAIN, f"{ISSUE_VENTILATION_STOPPED}_{init_integration.entry_id}", True)

    holding_registers[SPEED - 1] = speed
    await hass.config_entries.async_reload(init_integration.entry_id)
    await hass.async_block_till_done()

    issue = _issue(issue_registry, init_integration)
    assert (issue is not None and issue.dismissed_version is not None) is still_open


@pytest.mark.integration
async def test_emergency_stop_raises_an_issue_on_the_second_poll_that_names_the_cause(
    advance: Callable[..., Coroutine[None, None, None]],
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
) -> None:
    """One poll could be an odd reading. The issue offers a release only while no alarm explains the stop."""
    inputs = mock_api.get_data.return_value["input_registers"]
    emergency_stop(on=True)
    await advance()
    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is None

    await advance()
    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert issue.is_fixable
    assert issue.severity is ir.IssueSeverity.ERROR
    assert issue.learn_more_url == VENTILATION_FAULT_DOCS_URL
    assert issue.translation_key == f"{ISSUE_VENTILATION_FAULT}_emergency_stop"
    assert issue.translation_placeholders == {"name": init_integration.data[CONF_NAME]}

    inputs[FIRE_RISK_ALARM - 1] = 1
    await advance()
    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert not issue.is_fixable
    assert issue.translation_key == f"{ISSUE_VENTILATION_FAULT}_fire_risk_alarm"

    emergency_stop(on=False)
    inputs[FIRE_RISK_ALARM - 1] = 0
    await advance()
    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is None
    assert _issue(issue_registry, init_integration) is None


@pytest.mark.integration
@pytest.mark.parametrize(
    ("flag", "stop_stays"),
    [pytest.param(FREEZING_RISK, True, id="freeze protection"), pytest.param(FAN_FAULT, False, id="fan fault")],
)
async def test_emergency_stop_issue_closes_as_soon_as_another_cause_takes_over(
    advance: Callable[..., Coroutine[None, None, None]],
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
    flag: int,
    stop_stays: bool,
) -> None:
    """A cause with a longer delay must not leave the old issue, and its release, open until its own is due."""
    emergency_stop(on=True)
    await advance()
    await advance()
    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is not None

    emergency_stop(on=stop_stays)
    mock_api.get_data.return_value["input_registers"][flag - 1] = 1
    await advance()
    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is None

    await advance(UNEXPLAINED_STOP_ISSUE_SECONDS)
    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert not issue.is_fixable


@pytest.mark.unit
def test_one_poll_never_raises_the_emergency_stop_issue() -> None:
    """The delay is over by the second poll and not before it."""
    assert 0 < EMERGENCY_STOP_ISSUE_SECONDS < UPDATE_INTERVAL.total_seconds()


@pytest.mark.integration
async def test_fan_fault_raises_an_issue_after_the_time(
    advance: Callable[..., Coroutine[None, None, None]],
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
) -> None:
    """A fault that can come and go raises its issue only once it has lasted."""
    mock_api.get_data.return_value["input_registers"][FAN_FAULT - 1] = 1
    await advance()
    await advance(UNEXPLAINED_STOP_ISSUE_SECONDS - 1)
    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is None

    await advance()
    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert not issue.is_fixable
    assert issue.translation_key == f"{ISSUE_VENTILATION_FAULT}_fan_fault"


@pytest.mark.integration
async def test_stop_by_speed_0_and_a_fan_fault_close_each_others_issue(
    advance: Callable[..., Coroutine[None, None, None]],
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
) -> None:
    """The issue for one kind of stop closes as soon as the other takes over, which is timed from its own start."""
    inputs = mock_api.get_data.return_value["input_registers"]
    inputs[FAN_FAULT - 1] = 1
    await advance()
    await advance(UNEXPLAINED_STOP_ISSUE_SECONDS)
    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is not None

    holding_registers[SPEED - 1] = 0
    await advance()
    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is None
    assert _issue(issue_registry, init_integration) is None
    await advance(STOPPED_ISSUE_SECONDS)
    assert _issue(issue_registry, init_integration) is not None

    holding_registers[SPEED - 1] = 3
    await advance()
    assert _issue(issue_registry, init_integration) is None
    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is None
    await advance(UNEXPLAINED_STOP_ISSUE_SECONDS)
    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is not None


@pytest.mark.integration
async def test_fault_issue_from_before_a_reload_closes_once_the_fans_turn(
    hass: HomeAssistant,
    advance: Callable[..., Coroutine[None, None, None]],
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
) -> None:
    """A coordinator that starts after a reload closes the issue the one before it raised."""
    inputs = mock_api.get_data.return_value["input_registers"]
    inputs[FAN_FAULT - 1] = 1
    await advance()
    await advance(UNEXPLAINED_STOP_ISSUE_SECONDS)
    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is not None

    inputs[FAN_FAULT - 1] = 0
    await hass.config_entries.async_reload(init_integration.entry_id)
    await hass.async_block_till_done()

    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is None


@pytest.mark.integration
async def test_alarm_the_unit_holds_keeps_its_name_over_a_reload(
    hass: HomeAssistant,
    advance: Callable[..., Coroutine[None, None, None]],
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
) -> None:
    """After a reload, a stop the unit holds after a fire risk alarm still names the alarm, not a stop of unknown origin."""
    inputs = mock_api.get_data.return_value["input_registers"]
    holding_registers[ALARM_ACKNOWLEDGEMENT - 1] = 1
    emergency_stop(on=True)
    inputs[FIRE_RISK_ALARM - 1] = 1
    await advance()
    await advance(UNEXPLAINED_STOP_ISSUE_SECONDS)
    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert issue.is_persistent

    inputs[FIRE_RISK_ALARM - 1] = 0
    await hass.config_entries.async_reload(init_integration.entry_id)
    await hass.async_block_till_done()
    await advance(UNEXPLAINED_STOP_ISSUE_SECONDS)

    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert issue.translation_key == f"{ISSUE_VENTILATION_FAULT}_fire_risk_alarm"

    emergency_stop(on=False)
    await advance()

    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is None


@pytest.mark.integration
async def test_dismissed_fault_issue_shows_again_for_a_new_cause(
    advance: Callable[..., Coroutine[None, None, None]],
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
) -> None:
    """A user who ignored one cause still sees the issue once the unit reports another."""
    inputs = mock_api.get_data.return_value["input_registers"]
    inputs[FAN_FAULT - 1] = 1
    await advance()
    await advance(UNEXPLAINED_STOP_ISSUE_SECONDS)
    issue_registry.async_ignore(DOMAIN, f"{ISSUE_VENTILATION_FAULT}_{init_integration.entry_id}", ignore=True)

    emergency_stop(on=True)
    await advance()

    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert issue.translation_key == f"{ISSUE_VENTILATION_FAULT}_emergency_stop"
    assert issue.dismissed_version is None


@pytest.mark.integration
@pytest.mark.parametrize(
    ("model_name", "translation_key"),
    [
        pytest.param("Model 250 L Water", f"{ISSUE_VENTILATION_FAULT}_freezing_risk", id="water coil"),
        pytest.param("Model 250 L Electric", f"{ISSUE_VENTILATION_FAULT}_freezing_risk_no_water_coil", id="electric"),
        pytest.param(None, f"{ISSUE_VENTILATION_FAULT}_freezing_risk_no_water_coil", id="model unknown"),
    ],
)
async def test_freeze_protection_issue_follows_the_model_over_a_reload(
    hass: HomeAssistant,
    advance: Callable[..., Coroutine[None, None, None]],
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
    translation_key: str,
) -> None:
    """Without a water coil the freeze protection's issue has its own text, and a stop the unit holds keeps it."""
    inputs = mock_api.get_data.return_value["input_registers"]
    holding_registers[ALARM_ACKNOWLEDGEMENT - 1] = 1
    emergency_stop(on=True)
    inputs[FREEZING_RISK - 1] = 1
    await advance()
    await advance(UNEXPLAINED_STOP_ISSUE_SECONDS)
    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert issue.translation_key == translation_key

    inputs[FREEZING_RISK - 1] = 0
    await hass.config_entries.async_reload(init_integration.entry_id)
    await hass.async_block_till_done()
    await advance(UNEXPLAINED_STOP_ISSUE_SECONDS)

    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert issue.translation_key == translation_key
