"""Test the temperature settings of an Airfi unit."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
from custom_components.airfi_home.number.register import AirfiNumberEntityDescription, AirfiRegisterNumber
from custom_components.airfi_home.number.temperature import (
    ENTITY_DESCRIPTIONS,
    SETTING_DESCRIPTIONS,
    AirfiTemperatureNumber,
)
from homeassistant.const import EntityCategory, UnitOfTemperature


def _writes(coordinator: MagicMock) -> list[tuple[int, int]]:
    """Return each write as the address and the raw value the unit receives."""
    return [
        (call.args[0].address, call.args[0].to_raw(call.args[1])) for call in coordinator.async_write.call_args_list
    ]


def _make_data(holding_registers: list[int]) -> AirfiDeviceData:
    """Build an AirfiDeviceData with the given registers."""
    return AirfiDeviceData(
        holding_registers=holding_registers,
        input_registers=[],
        firmware_version="3.8.1",
        modbus_register_version="3.0.0",
    )


def _build_coordinator(
    holding_registers: list[int],
    *,
    model_name: str = "60 L",
) -> MagicMock:
    """Build a coordinator mock with holding register data."""
    config_entry = MagicMock()
    config_entry.entry_id = "entry-1"
    config_entry.domain = DOMAIN
    config_entry.data = {"host": "192.168.1.10", "name": "Airfi Unit", "model_name": model_name}

    coordinator = MagicMock()
    coordinator.config_entry = config_entry
    coordinator.async_write = AsyncMock()
    coordinator.async_request_refresh = AsyncMock()
    coordinator.data = _make_data(holding_registers)
    return coordinator


@pytest.mark.unit
def test_native_unit() -> None:
    """Number entity exposes the setpoint in Celsius."""
    coordinator = _build_coordinator([0, 0, 0, 0, 200])

    entity = AirfiTemperatureNumber(coordinator, ENTITY_DESCRIPTIONS[0])

    assert entity.native_unit_of_measurement == UnitOfTemperature.CELSIUS


@pytest.mark.unit
def test_native_value_reads_register_5() -> None:
    """Test that native_value reads holding register 5 and divides by 10."""
    coordinator = _build_coordinator([0, 0, 0, 0, 200])  # HR5 = 200 => 20.0
    entity = AirfiTemperatureNumber(coordinator, ENTITY_DESCRIPTIONS[0])

    assert entity.native_value == 20.0


@pytest.mark.unit
def test_native_value_fractional() -> None:
    """Test that native_value returns fractional values correctly."""
    coordinator = _build_coordinator([0, 0, 0, 0, 185])  # HR5 = 185 => 18.5
    entity = AirfiTemperatureNumber(coordinator, ENTITY_DESCRIPTIONS[0])

    assert entity.native_value == 18.5


@pytest.mark.unit
def test_native_value_returns_none_when_register_missing() -> None:
    """Test that native_value returns None when register 5 is out of range."""
    coordinator = _build_coordinator([0, 0, 0])  # Only 3 registers
    entity = AirfiTemperatureNumber(coordinator, ENTITY_DESCRIPTIONS[0])

    assert entity.native_value is None


@pytest.mark.unit
async def test_set_value_writes_register_5() -> None:
    """Test that setting the value writes °C x 10 to register 5."""
    coordinator = _build_coordinator([0, 0, 0, 0, 200])
    entity = AirfiTemperatureNumber(coordinator, ENTITY_DESCRIPTIONS[0])

    await entity.async_set_native_value(18.0)

    assert (5, 180) in _writes(coordinator)


@pytest.mark.unit
async def test_set_value_leaves_the_minimum_alone() -> None:
    """The supply air minimum is a setting of its own: changing the supply air temperature setting never writes it."""
    coordinator = _build_coordinator([0, 0, 0, 0, 200])
    entity = AirfiTemperatureNumber(coordinator, ENTITY_DESCRIPTIONS[0])

    await entity.async_set_native_value(12.0)

    assert _writes(coordinator) == [(5, 120)]


@pytest.mark.unit
async def test_set_value_triggers_refresh() -> None:
    """Test that async_request_refresh is called after writing."""
    coordinator = _build_coordinator([0, 0, 0, 0, 200])
    entity = AirfiTemperatureNumber(coordinator, ENTITY_DESCRIPTIONS[0])

    await entity.async_set_native_value(20.0)

    coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.unit
def test_entity_description_constraints() -> None:
    """The setting runs across the range the unit accepts, in whole degrees."""
    desc = ENTITY_DESCRIPTIONS[0]
    assert desc.key == "supply_air_temperature_setting"
    assert desc.native_min_value == 5.0
    assert desc.native_max_value == 26.0
    assert desc.native_step == 1.0


@pytest.mark.unit
@pytest.mark.parametrize(
    ("model_name", "expected"),
    [
        pytest.param("60 L", 5.0, id="without-water-coil"),
        pytest.param("250 L Water", 13.0, id="with-water-coil"),
    ],
)
def test_lowest_setting_follows_the_model(model_name: str, expected: float) -> None:
    """A unit with a water coil accepts no setting below 13 °C."""
    coordinator = _build_coordinator([0, 0, 0, 0, 200], model_name=model_name)
    entity = AirfiTemperatureNumber(coordinator, ENTITY_DESCRIPTIONS[0])

    assert entity.native_min_value == expected
    assert entity.native_max_value == 26.0


def _setting(key: str) -> AirfiNumberEntityDescription:
    """Return the description of the temperature setting with this key."""
    return next(description for description in SETTING_DESCRIPTIONS if description.key == key)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("key", "lowest", "highest"),
    [
        pytest.param("supply_air_away_temperature_setting", 5.0, 26.0, id="away-temperature"),
        pytest.param("supply_air_minimum_temperature_setting", 10.0, 25.0, id="minimum-temperature"),
        pytest.param("cooling_temperature_setting", 15.0, 30.0, id="cooling-temperature"),
    ],
)
@pytest.mark.parametrize("model_name", ["60 L", "250 L Water"])
def test_setting_range_is_the_same_on_every_model(key: str, lowest: float, highest: float, model_name: str) -> None:
    """The away mode, minimum and cooling temperatures accept the same range with or without a water coil."""
    coordinator = _build_coordinator([0] * 52, model_name=model_name)
    entity = AirfiRegisterNumber(coordinator, _setting(key))

    assert entity.native_min_value == lowest
    assert entity.native_max_value == highest
    assert entity.native_step == 1.0
    assert entity.entity_category is EntityCategory.CONFIG
    assert entity.native_unit_of_measurement == UnitOfTemperature.CELSIUS


@pytest.mark.unit
async def test_away_mode_temperature_reads_and_writes_register_52() -> None:
    """The away mode temperature is °C x 10 in register 52, like the supply air temperature setting."""
    holding_registers = [0] * 52
    holding_registers[51] = 170
    coordinator = _build_coordinator(holding_registers)
    entity = AirfiRegisterNumber(coordinator, _setting("supply_air_away_temperature_setting"))

    assert entity.native_value == 17.0

    await entity.async_set_native_value(12.0)

    assert _writes(coordinator) == [(52, 120)]
    coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.unit
async def test_minimum_reads_and_writes_register_50() -> None:
    """The supply air minimum is whole °C in register 50, not scaled."""
    holding_registers = [0] * 52
    holding_registers[49] = 14
    coordinator = _build_coordinator(holding_registers)
    entity = AirfiRegisterNumber(coordinator, _setting("supply_air_minimum_temperature_setting"))

    assert entity.native_value == 14

    await entity.async_set_native_value(16.0)

    assert _writes(coordinator) == [(50, 16)]
    coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.unit
async def test_cooling_temperature_reads_and_writes_register_47() -> None:
    """The cooling temperature is whole °C in register 47, not scaled."""
    holding_registers = [0] * 52
    holding_registers[46] = 22
    coordinator = _build_coordinator(holding_registers)
    entity = AirfiRegisterNumber(coordinator, _setting("cooling_temperature_setting"))

    assert entity.native_value == 22

    await entity.async_set_native_value(24.0)

    assert _writes(coordinator) == [(47, 24)]
    coordinator.async_request_refresh.assert_awaited_once()
