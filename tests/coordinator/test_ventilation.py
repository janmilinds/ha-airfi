"""Test the issue about fans that a command has stopped."""

from datetime import timedelta
from types import SimpleNamespace

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.airfi_home.api.client import AirfiApiClientConnectionError
from custom_components.airfi_home.const import DOMAIN, ISSUE_VENTILATION_STOPPED, STOPPED_ISSUE_SECONDS, UPDATE_INTERVAL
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


def _issue(issue_registry: ir.IssueRegistry, entry: MockConfigEntry) -> ir.IssueEntry | None:
    return issue_registry.async_get_issue(DOMAIN, f"{ISSUE_VENTILATION_STOPPED}_{entry.entry_id}")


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
    assert issue.translation_placeholders == {"name": init_integration.title}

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
