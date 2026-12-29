"""Test the sensor that shows whether both fans turn."""

from collections.abc import Callable, Coroutine
from datetime import timedelta
from types import SimpleNamespace

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.airfi_home.api.client import AirfiApiClientConnectionError
from custom_components.airfi_home.api.version import version_string
from custom_components.airfi_home.const import DOMAIN, ISSUE_VENTILATION_FAULT, UPDATE_INTERVAL
from custom_components.airfi_home.coordinator.ventilation import FAN_STANDS_SECONDS
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir

RUNNING_INPUT = {11: 50, 12: 50, 21: 1500, 22: 1400}

type Poll = Callable[..., Coroutine[None, None, str]]


@pytest.fixture
def map_version() -> int:
    """Return the register map version the unit reports, 3.0 unless a test says otherwise."""
    return 300


@pytest.fixture
async def poll(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    entity_registry: er.EntityRegistry,
    map_2_9_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    map_version: int,
) -> Poll:
    """
    Set up a unit whose fans turn, and poll it on request.

    Returns:
        A coroutine function that takes the changed registers and the time since the last poll, and returns the state.

    """
    data = map_2_9_api.get_data.return_value

    def _set(inputs: dict[int, int], holdings: dict[int, int]) -> None:
        for address, value in inputs.items():
            data["input_registers"][address - 1] = value
        for address, value in holdings.items():
            data["holding_registers"][address - 1] = value

    map_2_9_api.get_lookup_registers.return_value = [100, 381, map_version]
    data["modbus_register_version"] = version_string(map_version)
    _set({3: map_version, **RUNNING_INPUT}, {1: 3})
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    async def _poll(
        inputs: dict[int, int] | None = None,
        holdings: dict[int, int] | None = None,
        after: float = UPDATE_INTERVAL.total_seconds(),
    ) -> str:
        _set(inputs or {}, holdings or {})
        freezer.tick(timedelta(seconds=after))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)
        entity_id = entity_registry.async_get_entity_id(
            "binary_sensor", DOMAIN, f"{config_entry.unique_id}_ventilation_running"
        )
        assert entity_id is not None
        state = hass.states.get(entity_id)
        assert state is not None
        return state.state

    return _poll


@pytest.mark.integration
async def test_running_sensor_is_a_primary_entity(
    entity_registry: er.EntityRegistry, poll: Poll, config_entry: MockConfigEntry
) -> None:
    """The sensor is on while the fans turn, enabled and without a category, so HomeKit Bridge offers it."""
    assert await poll() == STATE_ON

    entity_id = entity_registry.async_get_entity_id(
        "binary_sensor", DOMAIN, f"{config_entry.unique_id}_ventilation_running"
    )
    entry = entity_registry.async_get(entity_id or "")
    assert entry is not None
    assert entry.disabled_by is None
    assert entry.entity_category is None


@pytest.mark.integration
@pytest.mark.parametrize("map_version", [290, 300])
@pytest.mark.parametrize(
    ("inputs", "holdings", "expected", "cause"),
    [
        pytest.param({}, {1: 0}, STATE_OFF, "speed_0", id="speed 0"),
        pytest.param({}, {2: 1}, STATE_OFF, "emergency_stop", id="forced emergency stop"),
        pytest.param({17: 1}, {}, STATE_OFF, "emergency_stop", id="emergency stop flag"),
        pytest.param({18: 1}, {}, STATE_OFF, "freezing_risk", id="freezing risk flag"),
        pytest.param({19: 1}, {}, STATE_OFF, "fan_fault", id="fan fault flag"),
        pytest.param({}, {1: 1, 2: 2, 12: 1}, STATE_ON, None, id="away mode"),
    ],
)
async def test_reported_stop_shows_at_once_on_every_map(
    hass: HomeAssistant,
    poll: Poll,
    entity_id_of: Callable[[str, str], str],
    inputs: dict[int, int],
    holdings: dict[int, int],
    expected: str,
    cause: str | None,
) -> None:
    """A stop the unit itself reports needs no time to confirm and names its cause, and away mode is not a stop."""
    assert await poll(inputs, holdings) == expected

    state = hass.states.get(entity_id_of("binary_sensor", "ventilation_running"))
    assert state is not None
    assert state.attributes["stop_cause"] == cause


@pytest.mark.integration
@pytest.mark.parametrize("rotation_speed_register", [21, 22])
async def test_fan_that_stands_shows_after_two_minutes(poll: Poll, rotation_speed_register: int) -> None:
    """Either fan standing counts, but only once it has stood for two minutes."""
    polls = int(FAN_STANDS_SECONDS / UPDATE_INTERVAL.total_seconds()) + 1
    states = [await poll({rotation_speed_register: 99}) for _ in range(polls)]

    assert set(states[:-1]) == {STATE_ON}
    assert states[-1] == STATE_OFF


@pytest.mark.integration
async def test_missed_poll_does_not_start_the_two_minutes_again(poll: Poll, map_2_9_api: SimpleNamespace) -> None:
    """Another Modbus client can interrupt a poll, which says nothing about the fans."""
    assert await poll({21: 0}) == STATE_ON
    map_2_9_api.get_data.side_effect = AirfiApiClientConnectionError("lost")
    assert await poll(after=60) == STATE_UNAVAILABLE
    map_2_9_api.get_data.side_effect = None
    assert await poll(after=60) == STATE_OFF


@pytest.mark.integration
async def test_fan_the_unit_does_not_drive_still_stands(poll: Poll) -> None:
    """A fan stands however it was stopped, also when another system sets its output to 0 %."""
    assert await poll({12: 0, 21: 0}) == STATE_ON

    assert await poll(after=FAN_STANDS_SECONDS) == STATE_OFF


@pytest.mark.integration
@pytest.mark.parametrize("map_version", [290])
async def test_rotation_speed_is_not_judged_before_map_3_0(poll: Poll) -> None:
    """An older map leaves the rotation speeds at 0 while the fans turn."""
    await poll({21: 0, 22: 0})

    assert await poll(after=2 * FAN_STANDS_SECONDS) == STATE_ON


@pytest.mark.integration
async def test_fans_have_two_minutes_to_start_after_a_stop(poll: Poll) -> None:
    """The time a fan stood because of the stop does not count once the stop is released."""
    assert await poll({21: 0, 22: 0}, {1: 0}) == STATE_OFF
    assert await poll(after=2 * FAN_STANDS_SECONDS) == STATE_OFF
    assert await poll({}, {1: 3}) == STATE_ON
    assert await poll(after=FAN_STANDS_SECONDS) == STATE_OFF


@pytest.mark.integration
@pytest.mark.parametrize(("alarm", "cause"), [(39, "fire_risk_alarm"), (18, "freezing_risk")])
async def test_stop_cause_is_the_one_the_repair_issue_names(
    hass: HomeAssistant,
    poll: Poll,
    config_entry: MockConfigEntry,
    emergency_stop: Callable[..., None],
    entity_id_of: Callable[[str, str], str],
    alarm: int,
    cause: str,
) -> None:
    """The unit can hold the stop after the alarm has ended, and the card then shows what the repair issue says."""
    emergency_stop(on=True)
    await poll({alarm: 1}, {27: 1})
    for _ in range(3):
        assert await poll({alarm: 0}, after=300) == STATE_OFF

    state = hass.states.get(entity_id_of("binary_sensor", "ventilation_running"))
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"{ISSUE_VENTILATION_FAULT}_{config_entry.entry_id}")
    assert state is not None
    assert issue is not None
    assert issue.data is not None
    assert state.attributes["stop_cause"] == issue.data["cause"] == cause
