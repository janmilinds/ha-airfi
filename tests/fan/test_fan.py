"""Test fan entity for airfi."""

import asyncio
from collections.abc import Callable, Coroutine
import copy
from types import SimpleNamespace
from typing import Any
from unittest.mock import call

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.api.registers import (
    AWAY_MODE,
    FAN_SPEED,
    FORCED_CONTROL,
    FORCED_CONTROL_OFF,
    FORCED_CONTROL_STOP,
)
from custom_components.airfi_home.fan.fan import (
    ATTR_OPERATING_MODE,
    OPERATING_MODE_AWAY,
    OPERATING_MODE_HOME,
    OPERATING_MODE_STOPPED,
)
from custom_components.airfi_home.utils.fan import DEFAULT_SPEED
from homeassistant.components.fan import ATTR_PERCENTAGE, DOMAIN as FAN_DOMAIN, SERVICE_SET_PERCENTAGE
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_ICON,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
    STATE_UNKNOWN,
)
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers.event import async_track_state_change_event

type ReportHoldingRegister = Callable[[int, int], Coroutine[None, None, None]]


@pytest.fixture
def fan_entity_id(entity_id_of: Callable[[str, str], str], init_map_2_9_integration: MockConfigEntry) -> str:
    """Return the entity ID of the fan."""
    return entity_id_of(FAN_DOMAIN, "fan")


@pytest.mark.integration
@pytest.mark.parametrize(
    ("speed", "fan_active", "forced_control", "state", "percentage", "icon", "operating_mode"),
    [
        pytest.param(3, 0, FORCED_CONTROL_OFF, STATE_ON, 60, None, OPERATING_MODE_HOME, id="at home"),
        pytest.param(1, 1, FORCED_CONTROL_OFF, STATE_OFF, 0, None, OPERATING_MODE_AWAY, id="away"),
        pytest.param(0, 0, FORCED_CONTROL_OFF, STATE_OFF, 0, "mdi:fan-off", OPERATING_MODE_STOPPED, id="stopped"),
        pytest.param(
            0, 1, FORCED_CONTROL_OFF, STATE_OFF, 0, "mdi:fan-off", OPERATING_MODE_STOPPED, id="stopped while away"
        ),
        pytest.param(0, 0, FORCED_CONTROL_STOP, STATE_OFF, 0, "mdi:fan-off", OPERATING_MODE_STOPPED, id="forced stop"),
    ],
)
async def test_fan_tells_away_mode_from_a_stop(
    hass: HomeAssistant,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
    speed: int,
    fan_active: int,
    forced_control: int,
    state: str,
    percentage: int,
    icon: str | None,
    operating_mode: str,
) -> None:
    """Off is away mode or a stop, told apart by the icon and the operating mode; a stop wins over away mode.

    The unit's forced stop also sets the speed to 0 (seen on software 4.3.3).
    """
    await report_holding_register(AWAY_MODE.address, fan_active)
    await report_holding_register(FAN_SPEED.address, speed)
    await report_holding_register(FORCED_CONTROL.address, forced_control)

    fan = hass.states.get(fan_entity_id)

    assert fan is not None
    assert fan.state == state
    assert fan.attributes[ATTR_PERCENTAGE] == percentage
    assert fan.attributes.get(ATTR_ICON) == icon
    assert fan.attributes[ATTR_OPERATING_MODE] == operating_mode


@pytest.mark.integration
@pytest.mark.parametrize(
    ("holding_registers", "percentage"),
    [
        pytest.param([1, *[0] * 10], 20, id="away mode missing"),
        pytest.param([], None, id="speed missing too"),
    ],
)
async def test_fan_is_unknown_when_the_unit_leaves_its_registers_out(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    poll_unit: Callable[[], Coroutine[None, None, None]],
    fan_entity_id: str,
    holding_registers: list[int],
    percentage: int | None,
) -> None:
    """A poll that ends before register 12 leaves the fan and its operating mode unknown, not unavailable."""
    map_2_9_api.get_data.return_value["holding_registers"] = holding_registers
    await poll_unit()

    fan = _state(hass, fan_entity_id)
    assert fan.state == STATE_UNKNOWN
    assert fan.attributes[ATTR_OPERATING_MODE] is None
    assert fan.attributes[ATTR_PERCENTAGE] == percentage


@pytest.mark.integration
@pytest.mark.parametrize(("speed", "percentage"), [(1, 20), (2, 40), (3, 60), (4, 80), (5, 100)])
async def test_fan_shows_the_units_speed_as_a_percentage(
    hass: HomeAssistant,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
    speed: int,
    percentage: int,
) -> None:
    """Speeds 1-5 show as 20-100 %."""
    await report_holding_register(FAN_SPEED.address, speed)

    assert _percentage(hass, fan_entity_id) == percentage


@pytest.mark.integration
@pytest.mark.parametrize(
    ("away", "service", "data", "writes", "state", "percentage"),
    [
        pytest.param(1, SERVICE_TURN_ON, {}, [(12, 0)], STATE_ON, 60, id="turned on"),
        pytest.param(0, SERVICE_TURN_OFF, {}, [(12, 1)], STATE_OFF, 0, id="turned off"),
        pytest.param(0, SERVICE_SET_PERCENTAGE, {ATTR_PERCENTAGE: 0}, [(12, 1)], STATE_OFF, 0, id="set to 0 %"),
        pytest.param(0, SERVICE_SET_PERCENTAGE, {ATTR_PERCENTAGE: 20}, [(1, 1)], STATE_ON, 20, id="set to 20 %"),
        pytest.param(0, SERVICE_SET_PERCENTAGE, {ATTR_PERCENTAGE: 40}, [(1, 2)], STATE_ON, 40, id="set to 40 %"),
        pytest.param(0, SERVICE_SET_PERCENTAGE, {ATTR_PERCENTAGE: 80}, [(1, 4)], STATE_ON, 80, id="set to 80 %"),
        pytest.param(0, SERVICE_SET_PERCENTAGE, {ATTR_PERCENTAGE: 100}, [(1, 5)], STATE_ON, 100, id="set to 100 %"),
        pytest.param(
            1, SERVICE_TURN_ON, {ATTR_PERCENTAGE: 100}, [(12, 0), (1, 5)], STATE_ON, 100, id="away, on with a speed"
        ),
        pytest.param(
            1, SERVICE_SET_PERCENTAGE, {ATTR_PERCENTAGE: 80}, [(12, 0), (1, 4)], STATE_ON, 80, id="away, speed set"
        ),
    ],
)
@pytest.mark.usefixtures("writes_reach_unit")
async def test_fan_command_writes_only_what_changes_and_reads_the_unit_once(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
    away: int,
    service: str,
    data: dict[str, int],
    writes: list[tuple[int, int]],
    state: str,
    percentage: int,
) -> None:
    """On and off write away mode, a speed its own register, and a speed set in away mode ends away mode first."""
    await report_holding_register(FAN_SPEED.address, 3)
    await report_holding_register(AWAY_MODE.address, away)
    reads = map_2_9_api.get_data.await_count

    await _call(hass, service, fan_entity_id, **data)

    assert map_2_9_api.write_holding_register.await_args_list == [call(*write) for write in writes]
    assert map_2_9_api.get_data.await_count == reads + 1
    fan = _state(hass, fan_entity_id)
    assert (fan.state, fan.attributes[ATTR_PERCENTAGE]) == (state, percentage)


@pytest.mark.integration
@pytest.mark.parametrize("percentage", [41, 47, 60])
async def test_fan_set_to_the_units_speed_writes_and_reads_nothing(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
    percentage: int,
) -> None:
    """41-60 % all mean speed 3, so at home at speed 3 there is nothing to do."""
    await report_holding_register(FAN_SPEED.address, 3)
    reads = map_2_9_api.get_data.await_count

    await _call(hass, SERVICE_SET_PERCENTAGE, fan_entity_id, percentage=percentage)

    assert map_2_9_api.write_holding_register.await_args_list == []
    assert map_2_9_api.get_data.await_count == reads
    assert _percentage(hass, fan_entity_id) == 60


@pytest.mark.integration
@pytest.mark.parametrize(
    ("service", "data", "shown_between", "shown_after"),
    [
        pytest.param(SERVICE_TURN_OFF, {}, (STATE_OFF, 0), (STATE_ON, 60), id="turned off"),
        pytest.param(SERVICE_SET_PERCENTAGE, {ATTR_PERCENTAGE: 100}, (STATE_ON, 100), (STATE_ON, 100), id="speed set"),
    ],
)
@pytest.mark.usefixtures("writes_reach_unit")
async def test_fan_turned_on_between_two_polls_shows_the_speed_last_written(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
    service: str,
    data: dict[str, int],
    shown_between: tuple[str, int],
    shown_after: tuple[str, int],
) -> None:
    """Turning on shows the unit's speed, neither 0 % after an off nor the speed of the last poll after a new one.

    The first command's read starts Home Assistant's refresh cooldown, so no poll comes between the next two.
    """
    await report_holding_register(FAN_SPEED.address, 2)
    await _call(hass, SERVICE_SET_PERCENTAGE, fan_entity_id, percentage=60)
    reads = map_2_9_api.get_data.await_count

    await _call(hass, service, fan_entity_id, **data)
    between = _state(hass, fan_entity_id)
    await _call(hass, SERVICE_TURN_ON, fan_entity_id)
    after = _state(hass, fan_entity_id)

    assert (between.state, between.attributes[ATTR_PERCENTAGE]) == shown_between
    assert (after.state, after.attributes[ATTR_PERCENTAGE]) == shown_after
    assert map_2_9_api.get_data.await_count == reads


@pytest.fixture
def unit_at_speed_4(map_2_9_api: SimpleNamespace) -> SimpleNamespace:
    """Return a unit that runs and reports speed 1 in away mode and goes back to its own speed, 4, at home."""
    registers = map_2_9_api.get_data.return_value["holding_registers"]
    registers[FAN_SPEED.address - 1] = 4
    home_speed = 4

    async def _write(address: int, value: int) -> None:
        nonlocal home_speed
        if address == AWAY_MODE.address:
            if value and not registers[address - 1]:
                home_speed = registers[FAN_SPEED.address - 1]
            registers[FAN_SPEED.address - 1] = 1 if value else home_speed
        registers[address - 1] = value

    map_2_9_api.write_holding_register.side_effect = _write
    return map_2_9_api


@pytest.mark.integration
@pytest.mark.parametrize("polled_at_home", [True, False], ids=["speed polled", "speed only written"])
async def test_fan_turned_on_shows_the_speed_the_unit_returns_to_from_away_mode(
    hass: HomeAssistant,
    unit_at_speed_4: SimpleNamespace,
    poll_unit: Callable[[], Coroutine[None, None, None]],
    fan_entity_id: str,
    polled_at_home: bool,
) -> None:
    """The speed 1 that the last poll read in away mode never shows at home."""
    await _call(hass, SERVICE_SET_PERCENTAGE, fan_entity_id, percentage=40)
    await _call(hass, SERVICE_SET_PERCENTAGE, fan_entity_id, percentage=100)
    if polled_at_home:
        await poll_unit()
    await _call(hass, SERVICE_TURN_OFF, fan_entity_id)
    if not polled_at_home:
        await poll_unit()
    shown: list[int | None] = []

    @callback
    def _record(event: Event[EventStateChangedData]) -> None:
        assert event.data["new_state"] is not None
        shown.append(event.data["new_state"].attributes.get(ATTR_PERCENTAGE))

    async_track_state_change_event(hass, fan_entity_id, _record)
    await _call(hass, SERVICE_TURN_ON, fan_entity_id)
    await poll_unit()

    assert shown == [100]


@pytest.mark.integration
async def test_fan_turned_on_shows_no_speed_when_it_has_only_seen_away_mode(
    hass: HomeAssistant,
    unit_at_speed_4: SimpleNamespace,
    poll_unit: Callable[[], Coroutine[None, None, None]],
    fan_entity_id: str,
    config_entry: MockConfigEntry,
) -> None:
    """After a restart in away mode, the speed the unit returns to is unknown until the next poll."""
    await _call(hass, SERVICE_TURN_OFF, fan_entity_id)
    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()
    # Starts the refresh cooldown, so that no read follows turning on.
    await config_entry.runtime_data.coordinator.async_request_refresh()

    await _call(hass, SERVICE_TURN_ON, fan_entity_id)
    fan = _state(hass, fan_entity_id)
    assert (fan.state, fan.attributes[ATTR_PERCENTAGE]) == (STATE_ON, None)

    await poll_unit()
    assert _percentage(hass, fan_entity_id) == 80


@pytest.mark.integration
@pytest.mark.parametrize("home_first", [False, True], ids=["in away mode", "just back from away mode"])
async def test_fan_set_to_speed_1_from_away_mode_writes_the_speed(
    hass: HomeAssistant,
    unit_at_speed_4: SimpleNamespace,
    poll_unit: Callable[[], Coroutine[None, None, None]],
    fan_entity_id: str,
    home_first: bool,
) -> None:
    """Speed 1, which the unit reports in away mode, is not the speed it returns to, so it has to be written."""
    await _call(hass, SERVICE_TURN_OFF, fan_entity_id)
    await poll_unit()
    if home_first:
        await _call(hass, SERVICE_TURN_ON, fan_entity_id)

    await _call(hass, SERVICE_SET_PERCENTAGE, fan_entity_id, percentage=20)

    assert unit_at_speed_4.write_holding_register.await_args_list == [
        call(AWAY_MODE.address, 1),
        call(AWAY_MODE.address, 0),
        call(FAN_SPEED.address, 1),
    ]
    assert _percentage(hass, fan_entity_id) == 20
    await poll_unit()
    assert _percentage(hass, fan_entity_id) == 20


@pytest.mark.integration
async def test_fan_poll_that_read_away_mode_before_turning_on_does_not_show_its_speed(
    hass: HomeAssistant,
    unit_at_speed_4: SimpleNamespace,
    poll_unit: Callable[[], Coroutine[None, None, None]],
    fan_entity_id: str,
    config_entry: MockConfigEntry,
) -> None:
    """A poll that started in away mode and ends at home read the speed of away mode."""
    await poll_unit()
    await _call(hass, SERVICE_TURN_OFF, fan_entity_id)
    await poll_unit()
    read = copy.deepcopy(unit_at_speed_4.get_data.return_value)
    release = asyncio.Event()

    async def _finish_later() -> dict[str, Any]:
        unit_at_speed_4.get_data.side_effect = None
        await release.wait()
        return read

    unit_at_speed_4.get_data.side_effect = _finish_later
    stale_poll = hass.async_create_task(config_entry.runtime_data.coordinator.async_refresh())
    await asyncio.sleep(0)
    await _call(hass, SERVICE_TURN_ON, fan_entity_id)
    release.set()
    await stale_poll

    assert _percentage(hass, fan_entity_id) == 80


@pytest.mark.integration
@pytest.mark.parametrize(
    ("speed", "away", "forced_control", "service", "data", "operating_mode"),
    [
        pytest.param(3, 0, FORCED_CONTROL_OFF, SERVICE_TURN_OFF, {}, OPERATING_MODE_AWAY, id="turned off"),
        pytest.param(1, 1, FORCED_CONTROL_OFF, SERVICE_TURN_ON, {}, OPERATING_MODE_HOME, id="turned on"),
        pytest.param(
            1,
            1,
            FORCED_CONTROL_OFF,
            SERVICE_SET_PERCENTAGE,
            {ATTR_PERCENTAGE: 40},
            OPERATING_MODE_HOME,
            id="speed set in away mode",
        ),
        pytest.param(0, 0, FORCED_CONTROL_OFF, SERVICE_TURN_ON, {}, OPERATING_MODE_HOME, id="stop ended by turning on"),
        pytest.param(
            0, 0, FORCED_CONTROL_STOP, SERVICE_TURN_ON, {}, OPERATING_MODE_STOPPED, id="turned on during a forced stop"
        ),
    ],
)
@pytest.mark.usefixtures("writes_reach_unit")
async def test_fan_operating_mode_follows_a_command_from_its_first_state_on(
    hass: HomeAssistant,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
    speed: int,
    away: int,
    forced_control: int,
    service: str,
    data: dict[str, int],
    operating_mode: str,
) -> None:
    """The mode is the new one in every state a command shows, before the write as well as after the next poll."""
    await report_holding_register(FORCED_CONTROL.address, forced_control)
    await report_holding_register(FAN_SPEED.address, speed)
    await report_holding_register(AWAY_MODE.address, away)
    shown = _record_states(hass, fan_entity_id)

    await _call(hass, service, fan_entity_id, **data)
    await hass.async_block_till_done()

    assert shown
    assert {state.attributes[ATTR_OPERATING_MODE] for state in shown} == {operating_mode}


@pytest.mark.integration
@pytest.mark.parametrize("data", [pytest.param({}, id="no speed"), pytest.param({ATTR_PERCENTAGE: 0}, id="0 %")])
@pytest.mark.parametrize(
    ("fan_active", "writes"),
    [
        pytest.param(0, [call(FAN_SPEED.address, DEFAULT_SPEED)], id="at home"),
        pytest.param(1, [call(AWAY_MODE.address, 0), call(FAN_SPEED.address, DEFAULT_SPEED)], id="away"),
    ],
)
async def test_fan_turned_on_restarts_stopped_fans_at_the_default_speed(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
    data: dict[str, int],
    fan_active: int,
    writes: list[Any],
) -> None:
    """Turning on from anywhere, HomeKit and voice included, ends a stop by speed 0 at speed 3."""
    await report_holding_register(AWAY_MODE.address, fan_active)
    await report_holding_register(FAN_SPEED.address, 0)

    await hass.services.async_call(FAN_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: fan_entity_id, **data}, blocking=True)

    assert map_2_9_api.write_holding_register.await_args_list == writes


@pytest.mark.integration
async def test_fan_turned_off_writes_away_mode_and_never_a_stop(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
) -> None:
    """The fan's off is away mode; the never-off decision forbids anything else."""
    await report_holding_register(FAN_SPEED.address, 3)

    await hass.services.async_call(FAN_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: fan_entity_id}, blocking=True)

    assert map_2_9_api.write_holding_register.await_args_list == [call(AWAY_MODE.address, 1)]


@pytest.mark.integration
@pytest.mark.parametrize(
    ("service", "data"),
    [
        pytest.param(SERVICE_TURN_OFF, {}, id="turned off"),
        pytest.param(SERVICE_SET_PERCENTAGE, {ATTR_PERCENTAGE: 0}, id="set to 0 %"),
    ],
)
@pytest.mark.parametrize(
    ("speed", "forced_control"),
    [pytest.param(0, FORCED_CONTROL_OFF, id="speed 0"), pytest.param(0, FORCED_CONTROL_STOP, id="forced stop")],
)
async def test_fan_turned_off_keeps_a_stop(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
    service: str,
    data: dict[str, int],
    speed: int,
    forced_control: int,
) -> None:
    """Away mode would start stopped fans at speed 1, so turning off during a stop writes nothing."""
    await report_holding_register(FAN_SPEED.address, speed)
    await report_holding_register(FORCED_CONTROL.address, forced_control)

    await hass.services.async_call(FAN_DOMAIN, service, {ATTR_ENTITY_ID: fan_entity_id, **data}, blocking=True)

    assert map_2_9_api.write_holding_register.await_args_list == []
    fan = hass.states.get(fan_entity_id)
    assert fan is not None
    assert fan.attributes[ATTR_OPERATING_MODE] == OPERATING_MODE_STOPPED


def _keep_writes(api: SimpleNamespace, release: asyncio.Event) -> asyncio.Event:
    """Let each write wait until released, then reach the unit's registers for the next poll.

    Returns:
        An event set when the first write starts.

    """
    started = asyncio.Event()
    registers = api.get_data.return_value["holding_registers"]

    async def _write(address: int, value: int) -> None:
        started.set()
        await release.wait()
        registers[address - 1] = value

    api.write_holding_register.side_effect = _write
    return started


async def _burst(
    hass: HomeAssistant, api: SimpleNamespace, calls: list[tuple[str, dict[str, int]]], entity_id: str
) -> int:
    """Start the calls while the unit holds the first write, then let every write through.

    Returns:
        The percentage the fan showed while the first write was held.

    """
    release = asyncio.Event()
    write_started = _keep_writes(api, release)
    tasks = [_call(hass, service, entity_id, **data) for service, data in calls]
    await write_started.wait()
    shown = _percentage(hass, entity_id)
    release.set()
    await asyncio.gather(*tasks)
    return shown


def _call(hass: HomeAssistant, service: str, entity_id: str, **data: int) -> asyncio.Task[Any]:
    """Start a fan service call, as HomeKit Bridge does for each value of a dragged slider."""
    return hass.async_create_task(
        hass.services.async_call(FAN_DOMAIN, service, {ATTR_ENTITY_ID: entity_id, **data}, blocking=True)
    )


def _state(hass: HomeAssistant, entity_id: str) -> State:
    """Return the fan's state."""
    fan = hass.states.get(entity_id)
    assert fan is not None
    return fan


def _record_states(hass: HomeAssistant, entity_id: str) -> list[State]:
    """Return a list that collects every state the fan shows from now on."""
    shown: list[State] = []

    @callback
    def _record(event: Event[EventStateChangedData]) -> None:
        new_state = event.data["new_state"]
        assert new_state is not None
        shown.append(new_state)

    async_track_state_change_event(hass, entity_id, _record)
    return shown


def _percentage(hass: HomeAssistant, entity_id: str) -> int:
    """Return the percentage the fan's state shows."""
    return _state(hass, entity_id).attributes[ATTR_PERCENTAGE]


@pytest.mark.integration
async def test_fan_burst_of_speeds_writes_each_change_once_and_ends_at_the_last(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
) -> None:
    """Values that arrive during a write wait their turn; those the unit already has are not written."""
    await report_holding_register(FAN_SPEED.address, 3)

    shown_during_the_write = await _burst(
        hass,
        map_2_9_api,
        [(SERVICE_SET_PERCENTAGE, {ATTR_PERCENTAGE: percentage}) for percentage in (70, 75, 30, 35, 100)],
        fan_entity_id,
    )

    assert shown_during_the_write == 80
    assert map_2_9_api.write_holding_register.await_args_list == [
        call(FAN_SPEED.address, 4),
        call(FAN_SPEED.address, 2),
        call(FAN_SPEED.address, 5),
    ]
    assert _percentage(hass, fan_entity_id) == 100


@pytest.mark.integration
async def test_fan_turned_off_after_a_burst_of_speeds_ends_in_away_mode(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
) -> None:
    """The latest command wins: no speed write that came before follows the away mode write."""
    await report_holding_register(FAN_SPEED.address, 3)

    await _burst(
        hass,
        map_2_9_api,
        [
            (SERVICE_SET_PERCENTAGE, {ATTR_PERCENTAGE: 100}),
            (SERVICE_SET_PERCENTAGE, {ATTR_PERCENTAGE: 40}),
            (SERVICE_TURN_OFF, {}),
        ],
        fan_entity_id,
    )

    assert map_2_9_api.write_holding_register.await_args_list == [
        call(FAN_SPEED.address, 5),
        call(FAN_SPEED.address, 2),
        call(AWAY_MODE.address, 1),
    ]
    fan = _state(hass, fan_entity_id)
    assert fan.state == STATE_OFF
    assert fan.attributes[ATTR_OPERATING_MODE] == OPERATING_MODE_AWAY


@pytest.mark.integration
async def test_fan_poll_that_read_the_unit_before_a_write_does_not_undo_it(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    init_map_2_9_integration: MockConfigEntry,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
) -> None:
    """The speed shown never falls back to the one an earlier poll read; the next poll confirms the write."""
    await report_holding_register(FAN_SPEED.address, 2)
    unit = map_2_9_api.get_data.return_value
    poll_started = asyncio.Event()
    release_poll = asyncio.Event()

    async def _poll_read_before_the_write() -> dict[str, Any]:
        read = copy.deepcopy(unit)
        poll_started.set()
        await release_poll.wait()
        return read

    written = asyncio.Event()

    async def _write(address: int, value: int) -> None:
        unit["holding_registers"][address - 1] = value
        written.set()

    map_2_9_api.get_data.side_effect = _poll_read_before_the_write
    map_2_9_api.write_holding_register.side_effect = _write
    shown = _record_states(hass, fan_entity_id)
    coordinator = init_map_2_9_integration.runtime_data.coordinator
    stale_poll = hass.async_create_task(coordinator.async_refresh())
    await poll_started.wait()
    map_2_9_api.get_data.side_effect = None
    set_speed = _call(hass, SERVICE_SET_PERCENTAGE, fan_entity_id, percentage=100)
    await written.wait()
    release_poll.set()
    await asyncio.gather(stale_poll, set_speed)
    await coordinator.async_refresh()
    await hass.async_block_till_done()

    assert map_2_9_api.write_holding_register.await_args_list == [call(FAN_SPEED.address, 5)]
    assert [state.attributes[ATTR_PERCENTAGE] for state in shown] == [100]


@pytest.mark.integration
async def test_fan_shows_the_speed_the_unit_reports_after_a_write(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
) -> None:
    """A unit that did not take the speed shows its own again with the first poll after the write."""
    await report_holding_register(FAN_SPEED.address, 2)

    await _call(hass, SERVICE_SET_PERCENTAGE, fan_entity_id, percentage=100)
    await report_holding_register(FAN_SPEED.address, 2)

    assert map_2_9_api.write_holding_register.await_args_list == [call(FAN_SPEED.address, 5)]
    assert _percentage(hass, fan_entity_id) == 40


@pytest.mark.integration
async def test_fan_shows_the_mode_the_unit_reports_after_a_write(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
) -> None:
    """A unit that did not take away mode shows as on again with the first poll after the write."""
    await report_holding_register(FAN_SPEED.address, 3)

    await _call(hass, SERVICE_TURN_OFF, fan_entity_id)
    await report_holding_register(AWAY_MODE.address, 0)

    assert map_2_9_api.write_holding_register.await_args_list == [call(AWAY_MODE.address, 1)]
    fan = _state(hass, fan_entity_id)
    assert (fan.state, fan.attributes[ATTR_OPERATING_MODE]) == (STATE_ON, OPERATING_MODE_HOME)
