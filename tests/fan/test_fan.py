"""Test fan entity for airfi."""

import asyncio
from collections.abc import Callable, Coroutine
import copy
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock, call

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.api.registers import AWAY_MODE, FAN_SPEED, FORCED_CONTROL
from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
from custom_components.airfi_home.fan.fan import (
    ATTR_OPERATING_MODE,
    ENTITY_DESCRIPTIONS,
    OPERATING_MODE_AWAY,
    OPERATING_MODE_HOME,
    OPERATING_MODE_STOPPED,
    AirfiFan,
)
from custom_components.airfi_home.utils.fan import DEFAULT_SPEED, FORCED_CONTROL_OFF, FORCED_CONTROL_STOP
from homeassistant.components.fan import ATTR_PERCENTAGE, DOMAIN as FAN_DOMAIN, SERVICE_SET_PERCENTAGE
from homeassistant.const import ATTR_ENTITY_ID, ATTR_ICON, SERVICE_TURN_OFF, SERVICE_TURN_ON, STATE_OFF, STATE_ON
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event


def _writes(coordinator: MagicMock) -> list[tuple[int, int]]:
    """Return each write as the address and the raw value the unit receives."""
    return [
        (call.args[0].address, call.args[0].to_raw(call.args[1])) for call in coordinator.async_write.call_args_list
    ]


def _build_coordinator(holding_registers: list[int]) -> MagicMock:
    """Build a coordinator mock with holding register data."""
    config_entry = MagicMock()
    config_entry.entry_id = "entry-1"
    config_entry.domain = DOMAIN
    config_entry.data = {"host": "192.168.1.10", "name": "Airfi Unit"}

    coordinator = MagicMock()
    coordinator.config_entry = config_entry
    coordinator.writes_completed = 0

    async def _write(*_: object) -> None:
        coordinator.writes_completed += 1

    coordinator.async_write = AsyncMock(side_effect=_write)
    coordinator.async_request_refresh = AsyncMock()
    coordinator.data = AirfiDeviceData(
        holding_registers=holding_registers,
        input_registers=[],
        firmware_version="3.8.1",
        modbus_register_version="3.0.0",
    )
    return coordinator


def _build_fan(holding_registers: list[int]) -> AirfiFan:
    """Build a fan entity whose state writes to Home Assistant are mocked."""
    coordinator = _build_coordinator(holding_registers)
    entity = AirfiFan(coordinator, ENTITY_DESCRIPTIONS[0])
    entity.async_write_ha_state = MagicMock()
    return entity


@pytest.mark.unit
def test_fan_is_on_when_device_value_0() -> None:
    """Test that fan is ON when register 12 is 0 (at-home)."""
    coordinator = _build_coordinator([1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    entity = AirfiFan(coordinator, ENTITY_DESCRIPTIONS[0])

    assert entity.is_on is True


@pytest.mark.unit
def test_fan_is_off_when_device_value_1() -> None:
    """Test that fan is OFF when register 12 is 1 (away)."""
    coordinator = _build_coordinator([1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1])
    entity = AirfiFan(coordinator, ENTITY_DESCRIPTIONS[0])

    assert entity.is_on is False


@pytest.mark.unit
def test_fan_is_none_when_register_missing() -> None:
    """Test that fan is_on and the operating mode are None when register 12 is missing."""
    coordinator = _build_coordinator([1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    entity = AirfiFan(coordinator, ENTITY_DESCRIPTIONS[0])

    assert entity.is_on is None
    assert entity.extra_state_attributes == {ATTR_OPERATING_MODE: None}


@pytest.mark.unit
@pytest.mark.parametrize(
    ("device_speed", "expected_percentage"),
    [(1, 20), (2, 40), (3, 60), (4, 80), (5, 100)],
)
def test_fan_percentage_maps_device_speed(device_speed: int, expected_percentage: int) -> None:
    """Test that fan percentage correctly maps device speed 1-5 to 20-100%."""
    coordinator = _build_coordinator([device_speed, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    entity = AirfiFan(coordinator, ENTITY_DESCRIPTIONS[0])

    assert entity.percentage == expected_percentage


@pytest.mark.unit
def test_fan_percentage_returns_0_when_off() -> None:
    """Test that fan percentage returns 0 when is_on is False."""
    coordinator = _build_coordinator([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1])
    entity = AirfiFan(coordinator, ENTITY_DESCRIPTIONS[0])

    assert entity.percentage == 0


@pytest.mark.unit
def test_fan_percentage_returns_none_when_register_missing() -> None:
    """Test that fan percentage returns None when speed register is missing."""
    coordinator = _build_coordinator([])
    entity = AirfiFan(coordinator, ENTITY_DESCRIPTIONS[0])

    assert entity.percentage is None


@pytest.mark.unit
async def test_fan_turn_on_writes_0_to_register_12() -> None:
    """Test that turning on writes 0 to register 12 (at-home)."""
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1])

    await entity.async_turn_on()

    assert _writes(entity.coordinator) == [(12, 0)]
    entity.coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.unit
async def test_fan_turn_off_writes_1_to_register_12() -> None:
    """Test that turning off writes 1 to register 12 (away)."""
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])

    await entity.async_turn_off()

    assert _writes(entity.coordinator) == [(12, 1)]
    entity.coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.unit
@pytest.mark.parametrize(
    ("percentage", "expected_device_speed"),
    [(20, 1), (40, 2), (80, 4), (100, 5)],
)
async def test_fan_set_percentage_writes_device_speed(
    percentage: int,
    expected_device_speed: int,
) -> None:
    """At home, set_percentage writes only the speed, as the percentage's device speed."""
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])

    await entity.async_set_percentage(percentage)

    assert _writes(entity.coordinator) == [(1, expected_device_speed)]
    entity.coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.unit
@pytest.mark.parametrize("percentage", [41, 47, 60])
async def test_fan_set_percentage_to_the_units_speed_writes_nothing(percentage: int) -> None:
    """41-60 % all mean speed 3, so at home at speed 3 nothing is written and no refresh is requested."""
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])

    await entity.async_set_percentage(percentage)

    assert _writes(entity.coordinator) == []
    entity.coordinator.async_request_refresh.assert_not_awaited()
    assert entity.percentage == 60


@pytest.mark.unit
async def test_fan_set_percentage_0_turns_off() -> None:
    """Test that set_percentage(0) calls turn_off."""
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])

    await entity.async_set_percentage(0)

    assert _writes(entity.coordinator) == [(12, 1)]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("action", "writes"),
    [
        pytest.param(lambda fan: fan.async_turn_on(percentage=100), [(12, 0), (1, 5)], id="turned on with a speed"),
        pytest.param(lambda fan: fan.async_set_percentage(80), [(12, 0), (1, 4)], id="speed set"),
    ],
)
async def test_fan_speed_in_away_mode_turns_on_and_sets_the_speed(
    action: Callable[[AirfiFan], Coroutine[None, None, None]],
    writes: list[tuple[int, int]],
) -> None:
    """A speed requested in away mode ends away mode once, then writes the speed."""
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1])

    await action(entity)

    assert _writes(entity.coordinator) == writes
    entity.coordinator.async_request_refresh.assert_awaited_once()
    assert entity.is_on is True


@pytest.mark.unit
async def test_fan_turned_back_on_before_a_refresh_shows_its_speed() -> None:
    """Away mode switched on and off again between two polls leaves the fan at the unit's speed, not at 0 %."""
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])

    await entity.async_turn_off()
    assert (entity.is_on, entity.percentage) == (False, 0)
    await entity.async_turn_on()

    assert (entity.is_on, entity.percentage) == (True, 60)


@pytest.mark.unit
async def test_fan_turned_on_keeps_a_speed_set_before_a_refresh() -> None:
    """Turning on a running fan does not put back the speed of the last poll."""
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])

    await entity.async_set_percentage(100)
    await entity.async_turn_on()

    assert (entity.is_on, entity.percentage) == (True, 100)


def _registers(speed: int, fan_active: int, forced_control: int = FORCED_CONTROL_OFF) -> list[int]:
    """Return holding registers 4x01-4x12 with the speed, the forced control and at-home or away mode."""
    return [speed, forced_control, 0, 0, 0, 0, 0, 0, 0, 0, 0, fan_active]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("registers", "action", "operating_mode"),
    [
        pytest.param(_registers(3, 0), AirfiFan.async_turn_off, OPERATING_MODE_AWAY, id="turned off"),
        pytest.param(_registers(1, 1), AirfiFan.async_turn_on, OPERATING_MODE_HOME, id="turned on"),
        pytest.param(
            _registers(1, 1),
            lambda fan: fan.async_set_percentage(40),
            OPERATING_MODE_HOME,
            id="speed set in away mode",
        ),
        pytest.param(_registers(0, 0), AirfiFan.async_turn_on, OPERATING_MODE_HOME, id="stop ended by turning on"),
        pytest.param(_registers(0, 0), AirfiFan.async_turn_off, OPERATING_MODE_STOPPED, id="turned off while stopped"),
        pytest.param(
            _registers(0, 0, FORCED_CONTROL_STOP),
            AirfiFan.async_turn_on,
            OPERATING_MODE_STOPPED,
            id="turned on during the forced stop",
        ),
    ],
)
async def test_fan_operating_mode_follows_the_optimistic_state(
    registers: list[int],
    action: Callable[[AirfiFan], Coroutine[None, None, None]],
    operating_mode: str,
) -> None:
    """Before a refresh, the mode follows the write, and the registers it did not write keep their last values."""
    entity = _build_fan(registers)

    await action(entity)

    assert entity.extra_state_attributes == {ATTR_OPERATING_MODE: operating_mode}


type ReportHoldingRegister = Callable[[int, int], Coroutine[None, None, None]]


@pytest.fixture
def fan_entity_id(entity_registry: er.EntityRegistry, init_map_2_9_integration: MockConfigEntry) -> str:
    """Return the entity ID of the fan."""
    entity_id = entity_registry.async_get_entity_id(FAN_DOMAIN, DOMAIN, f"{init_map_2_9_integration.unique_id}_fan")
    assert entity_id is not None
    return entity_id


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
    shown: list[int] = []

    @callback
    def _record(event: Event[EventStateChangedData]) -> None:
        new_state = event.data["new_state"]
        assert new_state is not None
        shown.append(new_state.attributes[ATTR_PERCENTAGE])

    async_track_state_change_event(hass, fan_entity_id, _record)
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
    assert shown == [100]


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
