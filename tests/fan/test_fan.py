"""Test fan entity for airfi."""

from collections.abc import Callable, Coroutine
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, call

import pytest
from pytest_homeassistant.common import MockConfigEntry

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
from custom_components.airfi_home.utils.fan import (
    DEFAULT_SPEED,
    FORCED_CONTROL_OFF,
    FORCED_CONTROL_STOP,
    HOLDING_REGISTER_FAN_ACTIVE,
    HOLDING_REGISTER_FAN_SPEED,
    HOLDING_REGISTER_FORCED_CONTROL,
)
from homeassistant.components.fan import ATTR_PERCENTAGE, DOMAIN as FAN_DOMAIN, SERVICE_SET_PERCENTAGE
from homeassistant.const import ATTR_ENTITY_ID, ATTR_ICON, SERVICE_TURN_OFF, SERVICE_TURN_ON, STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er


def _build_coordinator(holding_registers: list[int]) -> MagicMock:
    """Build a coordinator mock with holding register data."""
    config_entry = MagicMock()
    config_entry.entry_id = "entry-1"
    config_entry.domain = DOMAIN
    config_entry.title = "Airfi Unit"
    config_entry.data = {"host": "192.168.1.10"}

    coordinator = MagicMock()
    coordinator.config_entry = config_entry
    coordinator.async_set_holding_register = AsyncMock()
    coordinator.async_request_refresh = AsyncMock()
    coordinator.data = AirfiDeviceData(
        holding_registers=holding_registers,
        input_registers=[],
        firmware_version="3.8.1",
        modbus_register_version="3.0.0",
    )
    return coordinator


def _build_fan(holding_registers: list[int]) -> AirfiFan:
    """Build a fan entity with mocked async_write_ha_state for optimistic updates."""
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

    entity.coordinator.async_set_holding_register.assert_awaited_once_with(12, 0)
    # Optimistic state was written to HA
    entity.async_write_ha_state.assert_called_once()
    entity.coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.unit
async def test_fan_turn_off_writes_1_to_register_12() -> None:
    """Test that turning off writes 1 to register 12 (away)."""
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])

    await entity.async_turn_off()

    entity.coordinator.async_set_holding_register.assert_awaited_once_with(12, 1)
    # Optimistic state was written to HA
    entity.async_write_ha_state.assert_called_once()
    entity.coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.unit
@pytest.mark.parametrize(
    ("percentage", "expected_device_speed"),
    [(20, 1), (40, 2), (60, 3), (80, 4), (100, 5)],
)
async def test_fan_set_percentage_writes_device_speed(
    percentage: int,
    expected_device_speed: int,
) -> None:
    """Test that set_percentage converts percentage to device speed and writes to register 1."""
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])

    await entity.async_set_percentage(percentage)

    calls = entity.coordinator.async_set_holding_register.call_args_list
    assert len(calls) == 2
    # First call: ensure on (register 12 = 0)
    assert calls[0][0] == (12, 0)
    # Second call: set speed (register 1 = expected_device_speed)
    assert calls[1][0] == (1, expected_device_speed)
    # Optimistic state written and coordinator refresh requested
    entity.async_write_ha_state.assert_called_once()


@pytest.mark.unit
async def test_fan_set_percentage_0_turns_off() -> None:
    """Test that set_percentage(0) calls turn_off."""
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])

    await entity.async_set_percentage(0)

    entity.coordinator.async_set_holding_register.assert_awaited_once_with(12, 1)

    entity.async_write_ha_state.assert_called_once()


@pytest.mark.unit
async def test_fan_turn_on_with_percentage() -> None:
    """Test that turn_on with percentage turns the fan on once and sets the speed."""
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1])

    await entity.async_turn_on(percentage=60)

    calls = entity.coordinator.async_set_holding_register.call_args_list
    assert [call.args for call in calls] == [(12, 0), (1, 3)]
    entity.async_write_ha_state.assert_called_once()
    entity.coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.unit
async def test_fan_set_percentage_turns_on_if_off() -> None:
    """Test that set_percentage turns on the fan if it's currently off."""
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1])

    await entity.async_set_percentage(60)

    calls = entity.coordinator.async_set_holding_register.call_args_list
    assert len(calls) == 2
    # First call: ensure on (register 12 = 0)
    assert calls[0][0] == (12, 0)
    # Second call: set speed (register 1 = 3)
    assert calls[1][0] == (1, 3)
    entity.async_write_ha_state.assert_called_once()


@pytest.mark.unit
async def test_fan_optimistic_state_set_and_cleared() -> None:
    """Test optimistic state is applied after write and cleared on coordinator update."""
    # Start with fan off (register 12 == 1)
    entity = _build_fan([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1])

    # Turn on without percentage: optimistic flag should be set
    await entity.async_turn_on()
    assert entity._optimistic_is_on is True  # noqa: SLF001
    assert entity.is_on is True
    entity.async_write_ha_state.assert_called()

    # Clear optimistic state via coordinator update
    entity._handle_coordinator_update()  # noqa: SLF001
    assert entity._optimistic_is_on is None  # noqa: SLF001


@pytest.mark.unit
async def test_fan_percentage_returns_optimistic_and_cleared() -> None:
    """Percentage returns the optimistic value immediately after set and clears on update."""
    # Start with device speed 2 (maps to 40%) so we can observe a change
    entity = _build_fan([2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1])

    # Set to 100% (device speed 5) — async_set_percentage sets optimistic_percentage
    await entity.async_set_percentage(100)

    # Optimistic value should be returned by the property (covers line 73)
    assert entity._optimistic_percentage == 100  # noqa: SLF001
    assert entity.percentage == 100

    # Simulate coordinator delivering the new live register values (speed=5, active=0)
    entity.coordinator.data = AirfiDeviceData(
        holding_registers=[5] + [0] * 10 + [0],
        input_registers=[],
        firmware_version="3.8.1",
        modbus_register_version="3.0.0",
    )
    # Now clear optimistic state as coordinator would do on update
    entity._handle_coordinator_update()  # noqa: SLF001
    assert entity._optimistic_percentage is None  # noqa: SLF001
    # Device speed 5 maps to 100%
    assert entity.percentage == 100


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
    await report_holding_register(HOLDING_REGISTER_FAN_ACTIVE, fan_active)
    await report_holding_register(HOLDING_REGISTER_FAN_SPEED, speed)
    await report_holding_register(HOLDING_REGISTER_FORCED_CONTROL, forced_control)

    fan = hass.states.get(fan_entity_id)

    assert fan is not None
    assert fan.state == state
    assert fan.attributes[ATTR_PERCENTAGE] == percentage
    assert fan.attributes.get(ATTR_ICON) == icon
    assert fan.attributes[ATTR_OPERATING_MODE] == operating_mode


@pytest.mark.integration
@pytest.mark.parametrize("data", [pytest.param({}, id="no speed"), pytest.param({ATTR_PERCENTAGE: 0}, id="0 %")])
async def test_fan_turned_on_restarts_stopped_fans_at_the_default_speed(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
    data: dict[str, int],
) -> None:
    """Turning on from anywhere, HomeKit and voice included, ends a stop by speed 0 at speed 3."""
    await report_holding_register(HOLDING_REGISTER_FAN_SPEED, 0)

    await hass.services.async_call(FAN_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: fan_entity_id, **data}, blocking=True)

    assert map_2_9_api.write_holding_register.await_args_list == [
        call(HOLDING_REGISTER_FAN_ACTIVE, 0),
        call(HOLDING_REGISTER_FAN_SPEED, DEFAULT_SPEED),
    ]


@pytest.mark.integration
async def test_fan_turned_off_writes_away_mode_and_never_a_stop(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    report_holding_register: ReportHoldingRegister,
    fan_entity_id: str,
) -> None:
    """The fan's off is away mode; the never-off decision forbids anything else."""
    await report_holding_register(HOLDING_REGISTER_FAN_SPEED, 3)

    await hass.services.async_call(FAN_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: fan_entity_id}, blocking=True)

    assert map_2_9_api.write_holding_register.await_args_list == [call(HOLDING_REGISTER_FAN_ACTIVE, 1)]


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
    await report_holding_register(HOLDING_REGISTER_FAN_SPEED, speed)
    await report_holding_register(HOLDING_REGISTER_FORCED_CONTROL, forced_control)

    await hass.services.async_call(FAN_DOMAIN, service, {ATTR_ENTITY_ID: fan_entity_id, **data}, blocking=True)

    assert map_2_9_api.write_holding_register.await_args_list == []
    fan = hass.states.get(fan_entity_id)
    assert fan is not None
    assert fan.attributes[ATTR_OPERATING_MODE] == OPERATING_MODE_STOPPED
