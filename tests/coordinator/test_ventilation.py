"""Test the issues about fans that a command has stopped, and about fans that stand with no command to explain it."""

from datetime import timedelta
from types import SimpleNamespace

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.airfi_home.api.client import AirfiApiClientConnectionError
from custom_components.airfi_home.const import (
    CONF_MODEL_NAME,
    DOMAIN,
    ISSUE_VENTILATION_FAULT,
    ISSUE_VENTILATION_STOPPED,
    STOPPED_ISSUE_SECONDS,
    UNEXPLAINED_STOP_ISSUE_SECONDS,
    UPDATE_INTERVAL,
    VENTILATION_FAULT_DOCS_URL,
)
from custom_components.airfi_home.coordinator.ventilation import (
    INPUT_REGISTER_EMERGENCY_STOP as EMERGENCY_STOP,
    INPUT_REGISTER_FAN_FAULT as FAN_FAULT,
    INPUT_REGISTER_FIRE_RISK_ALARM as FIRE_RISK_ALARM,
    INPUT_REGISTER_FREEZING_RISK as FREEZING_RISK,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

SPEED = 1
FORCED_CONTROL = 2


async def _poll(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, after: float = UPDATE_INTERVAL.total_seconds()
) -> None:
    freezer.tick(timedelta(seconds=after))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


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
@pytest.mark.parametrize(("address", "value"), [(SPEED, 0), (FORCED_CONTROL, 1)])
async def test_long_stop_raises_an_issue_until_it_is_released(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
    address: int,
    value: int,
) -> None:
    """Either way to stop the fans raises the issue after the time, and the first poll without the stop closes it."""
    before = holding_registers[address - 1]
    holding_registers[address - 1] = value
    await _poll(hass, freezer)
    await _poll(hass, freezer, STOPPED_ISSUE_SECONDS - 1)
    assert _issue(issue_registry, init_integration) is None

    await _poll(hass, freezer)
    issue = _issue(issue_registry, init_integration)
    assert issue is not None
    assert issue.is_fixable
    assert issue.translation_placeholders == {"name": init_integration.data[CONF_NAME]}

    holding_registers[address - 1] = before
    await _poll(hass, freezer)
    assert _issue(issue_registry, init_integration) is None


@pytest.mark.integration
async def test_outage_does_not_interrupt_the_stop(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
) -> None:
    """The stop is timed from when it was first seen, over the polls that fail in between."""
    holding_registers[SPEED - 1] = 0
    await _poll(hass, freezer)
    mock_api.get_data.side_effect = AirfiApiClientConnectionError("lost")
    await _poll(hass, freezer, STOPPED_ISSUE_SECONDS)
    assert _issue(issue_registry, init_integration) is None

    mock_api.get_data.side_effect = None
    await _poll(hass, freezer)
    assert _issue(issue_registry, init_integration) is not None


@pytest.mark.integration
async def test_other_stops_raise_no_issue(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
) -> None:
    """A fire alarm, the hardwired stop or a fan fault cannot be released from Home Assistant."""
    inputs = mock_api.get_data.return_value["input_registers"]
    inputs[17 - 1] = inputs[19 - 1] = 1
    await _poll(hass, freezer)
    await _poll(hass, freezer, 2 * STOPPED_ISSUE_SECONDS)

    assert _issue(issue_registry, init_integration) is None


@pytest.mark.integration
@pytest.mark.parametrize(("speed", "still_open"), [(0, True), (3, False)])
async def test_issue_from_before_a_reload_follows_the_unit(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
    speed: int,
    still_open: bool,
) -> None:
    """A reload keeps an issue the user ignored while the fans stay stopped, and closes it once they run."""
    holding_registers[SPEED - 1] = 0
    await _poll(hass, freezer)
    await _poll(hass, freezer, STOPPED_ISSUE_SECONDS)
    ir.async_ignore_issue(hass, DOMAIN, f"{ISSUE_VENTILATION_STOPPED}_{init_integration.entry_id}", True)

    holding_registers[SPEED - 1] = speed
    await hass.config_entries.async_reload(init_integration.entry_id)
    await hass.async_block_till_done()

    issue = _issue(issue_registry, init_integration)
    assert (issue is not None and issue.dismissed_version is not None) is still_open


@pytest.mark.integration
async def test_stop_by_the_unit_raises_an_issue_that_names_the_cause(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
) -> None:
    """The issue comes after the time, follows the cause the unit reports, and closes once nothing stops the fans."""
    inputs = mock_api.get_data.return_value["input_registers"]
    inputs[EMERGENCY_STOP - 1] = 1
    await _poll(hass, freezer)
    await _poll(hass, freezer, UNEXPLAINED_STOP_ISSUE_SECONDS - 1)
    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is None

    await _poll(hass, freezer)
    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert not issue.is_fixable
    assert issue.severity is ir.IssueSeverity.ERROR
    assert issue.learn_more_url == VENTILATION_FAULT_DOCS_URL
    assert issue.translation_key == f"{ISSUE_VENTILATION_FAULT}_stop_circuit"
    assert issue.translation_placeholders == {"name": init_integration.data[CONF_NAME]}

    inputs[FIRE_RISK_ALARM - 1] = 1
    await _poll(hass, freezer)
    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert issue.translation_key == f"{ISSUE_VENTILATION_FAULT}_fire_risk_alarm"

    inputs[EMERGENCY_STOP - 1] = inputs[FIRE_RISK_ALARM - 1] = 0
    await _poll(hass, freezer)
    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is None
    assert _issue(issue_registry, init_integration) is None


@pytest.mark.integration
async def test_stop_by_a_command_raises_no_fault_issue(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
) -> None:
    """The forced emergency stop sets the unit's stop flag too, and only the issue about a command stop follows."""
    holding_registers[FORCED_CONTROL - 1] = 1
    mock_api.get_data.return_value["input_registers"][EMERGENCY_STOP - 1] = 1
    await _poll(hass, freezer)
    await _poll(hass, freezer, STOPPED_ISSUE_SECONDS)

    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is None
    assert _issue(issue_registry, init_integration) is not None


@pytest.mark.integration
async def test_fault_issue_from_before_a_reload_closes_once_the_fans_turn(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
) -> None:
    """A coordinator that starts after a reload closes the issue the one before it raised."""
    inputs = mock_api.get_data.return_value["input_registers"]
    inputs[FAN_FAULT - 1] = 1
    await _poll(hass, freezer)
    await _poll(hass, freezer, UNEXPLAINED_STOP_ISSUE_SECONDS)
    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is not None

    inputs[FAN_FAULT - 1] = 0
    await hass.config_entries.async_reload(init_integration.entry_id)
    await hass.async_block_till_done()

    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is None


@pytest.mark.integration
async def test_alarm_the_unit_holds_keeps_its_name_over_a_reload(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
) -> None:
    """After a reload, a stop the unit holds after a fire risk alarm still names the alarm, not the stop circuit."""
    inputs = mock_api.get_data.return_value["input_registers"]
    inputs[EMERGENCY_STOP - 1] = inputs[FIRE_RISK_ALARM - 1] = 1
    await _poll(hass, freezer)
    await _poll(hass, freezer, UNEXPLAINED_STOP_ISSUE_SECONDS)
    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert issue.is_persistent

    inputs[FIRE_RISK_ALARM - 1] = 0
    await hass.config_entries.async_reload(init_integration.entry_id)
    await hass.async_block_till_done()
    await _poll(hass, freezer, UNEXPLAINED_STOP_ISSUE_SECONDS)

    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert issue.translation_key == f"{ISSUE_VENTILATION_FAULT}_fire_risk_alarm"

    inputs[EMERGENCY_STOP - 1] = 0
    await _poll(hass, freezer)

    assert _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT) is None


@pytest.mark.integration
async def test_dismissed_fault_issue_shows_again_for_a_new_cause(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    init_integration: MockConfigEntry,
) -> None:
    """A user who ignored one cause still sees the issue once the unit reports another."""
    inputs = mock_api.get_data.return_value["input_registers"]
    inputs[FAN_FAULT - 1] = 1
    await _poll(hass, freezer)
    await _poll(hass, freezer, UNEXPLAINED_STOP_ISSUE_SECONDS)
    issue_registry.async_ignore(DOMAIN, f"{ISSUE_VENTILATION_FAULT}_{init_integration.entry_id}", ignore=True)

    inputs[EMERGENCY_STOP - 1] = 1
    await _poll(hass, freezer)

    issue = _issue(issue_registry, init_integration, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert issue.translation_key == f"{ISSUE_VENTILATION_FAULT}_stop_circuit"
    assert issue.dismissed_version is None


@pytest.mark.integration
@pytest.mark.parametrize(
    ("model", "translation_key"),
    [
        pytest.param(
            {CONF_MODEL_NAME: "Model 250 L Water"}, f"{ISSUE_VENTILATION_FAULT}_freezing_risk", id="water coil"
        ),
        pytest.param(
            {CONF_MODEL_NAME: "Model 250 L Electric"},
            f"{ISSUE_VENTILATION_FAULT}_freezing_risk_no_water_coil",
            id="electric",
        ),
        pytest.param({}, f"{ISSUE_VENTILATION_FAULT}_freezing_risk_no_water_coil", id="model unknown"),
    ],
)
async def test_freeze_protection_issue_follows_the_model_over_a_reload(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    holding_registers: list[int],
    config_entry: MockConfigEntry,
    model: dict[str, str],
    translation_key: str,
) -> None:
    """Without a water coil the freeze protection's issue has its own text, and a stop the unit holds keeps it."""
    data = {key: value for key, value in config_entry.data.items() if key != CONF_MODEL_NAME}
    entry = MockConfigEntry(
        domain=DOMAIN,
        data=data | model,
        unique_id=config_entry.unique_id,
        title=config_entry.title,
        minor_version=config_entry.minor_version,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    inputs = mock_api.get_data.return_value["input_registers"]
    inputs[EMERGENCY_STOP - 1] = inputs[FREEZING_RISK - 1] = 1
    await _poll(hass, freezer)
    await _poll(hass, freezer, UNEXPLAINED_STOP_ISSUE_SECONDS)
    issue = _issue(issue_registry, entry, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert issue.translation_key == translation_key

    inputs[FREEZING_RISK - 1] = 0
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await _poll(hass, freezer, UNEXPLAINED_STOP_ISSUE_SECONDS)

    issue = _issue(issue_registry, entry, ISSUE_VENTILATION_FAULT)
    assert issue is not None
    assert issue.translation_key == translation_key
