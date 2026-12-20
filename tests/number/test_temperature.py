"""Test supply air temperature number entity for Airfi."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
from custom_components.airfi_home.number.temperature import ENTITY_DESCRIPTIONS, AirfiTemperatureNumber
from homeassistant.const import UnitOfTemperature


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
    has_minimum_temperature: bool = False,
    model_name: str = "60 L",
) -> MagicMock:
    """Build a coordinator mock with holding register data."""
    config_entry = MagicMock()
    config_entry.entry_id = "entry-1"
    config_entry.domain = DOMAIN
    config_entry.data = {"host": "192.168.1.10", "name": "Airfi Unit", "model_name": model_name}

    feature_manager = MagicMock()
    feature_manager.has_feature = MagicMock(
        side_effect=lambda f: f == "minimum_temperature_set" and has_minimum_temperature
    )

    coordinator = MagicMock()
    coordinator.config_entry = config_entry
    coordinator.async_write = AsyncMock()
    coordinator.async_request_refresh = AsyncMock()
    coordinator.feature_manager = feature_manager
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
async def test_set_value_does_not_write_minimum_without_feature() -> None:
    """Test that register 50 is NOT written when feature is unavailable."""
    coordinator = _build_coordinator([0, 0, 0, 0, 200], has_minimum_temperature=False)
    entity = AirfiTemperatureNumber(coordinator, ENTITY_DESCRIPTIONS[0])

    await entity.async_set_native_value(18.0)

    assert len(_writes(coordinator)) == 1
    assert _writes(coordinator) == [(5, 180)]


@pytest.mark.unit
async def test_set_value_writes_minimum_with_feature() -> None:
    """Test that register 50 is also written when minimum_temperature_set is available."""
    coordinator = _build_coordinator([0, 0, 0, 0, 200], has_minimum_temperature=True)
    entity = AirfiTemperatureNumber(coordinator, ENTITY_DESCRIPTIONS[0])

    await entity.async_set_native_value(18.0)

    calls = _writes(coordinator)
    assert len(calls) == 2
    # First call: register 5 = 180 (18.0 x 10)
    assert calls[0] == (5, 180)
    # Second call: register 50 = 18 (raw °C)
    assert calls[1] == (50, 18)


@pytest.mark.unit
async def test_set_value_triggers_refresh() -> None:
    """Test that async_request_refresh is called after writing."""
    coordinator = _build_coordinator([0, 0, 0, 0, 200])
    entity = AirfiTemperatureNumber(coordinator, ENTITY_DESCRIPTIONS[0])

    await entity.async_set_native_value(20.0)

    coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.unit
def test_entity_description_constraints() -> None:
    """The setting runs from the supply air minimum's floor to the unit's ceiling, in whole degrees."""
    desc = ENTITY_DESCRIPTIONS[0]
    assert desc.key == "supply_air_temperature_setting"
    assert desc.native_min_value == 10.0
    assert desc.native_max_value == 26.0
    assert desc.native_step == 1.0


@pytest.mark.unit
@pytest.mark.parametrize(
    ("model_name", "expected"),
    [
        pytest.param("60 L", 10.0, id="without-water-coil"),
        pytest.param("250 L Water", 13.0, id="with-water-coil"),
    ],
)
def test_lowest_setting_follows_the_model(model_name: str, expected: float) -> None:
    """A unit with a water coil accepts no setting below 13 °C."""
    coordinator = _build_coordinator([0, 0, 0, 0, 200], model_name=model_name)
    entity = AirfiTemperatureNumber(coordinator, ENTITY_DESCRIPTIONS[0])

    assert entity.native_min_value == expected
    assert entity.native_max_value == 26.0


@pytest.mark.unit
@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(10.0, [(5, 100), (50, 10)], id="lowest"),
        pytest.param(25.0, [(5, 250), (50, 25)], id="highest-minimum"),
        pytest.param(26.0, [(5, 260), (50, 25)], id="above-the-minimum-range"),
    ],
)
async def test_minimum_stays_within_its_range(value: float, expected: list[tuple[int, int]]) -> None:
    """The supply air minimum follows the setting but never leaves 10-25 °C, so 26 °C writes 25."""
    coordinator = _build_coordinator([0, 0, 0, 0, 200], has_minimum_temperature=True)
    entity = AirfiTemperatureNumber(coordinator, ENTITY_DESCRIPTIONS[0])

    await entity.async_set_native_value(value)

    assert _writes(coordinator) == expected
