"""Test the heat recovery bypass settings of an Airfi unit."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
from custom_components.airfi_home.number.bypass import (
    ENTITY_DESCRIPTIONS,
    OUTDOOR_AIR_THRESHOLD_DESCRIPTIONS,
    AirfiBypassOutdoorAirThresholdNumber,
)
from custom_components.airfi_home.number.register import AirfiNumberEntityDescription, AirfiRegisterNumber
from homeassistant.const import EntityCategory, UnitOfTemperature, UnitOfTime


def _writes(coordinator: MagicMock) -> list[tuple[int, int]]:
    """Return each write as the address and the raw value the unit receives."""
    return [
        (call.args[0].address, call.args[0].to_raw(call.args[1])) for call in coordinator.async_write.call_args_list
    ]


def _build_coordinator(holding_registers: list[int], *, model_name: str = "60 L") -> MagicMock:
    """Build a coordinator mock with holding register data."""
    config_entry = MagicMock()
    config_entry.entry_id = "entry-1"
    config_entry.domain = DOMAIN
    config_entry.data = {"host": "192.168.1.10", "name": "Airfi Unit", "model_name": model_name}

    coordinator = MagicMock()
    coordinator.config_entry = config_entry
    coordinator.async_write = AsyncMock()
    coordinator.async_request_refresh = AsyncMock()
    coordinator.data = AirfiDeviceData(
        holding_registers=holding_registers,
        input_registers=[],
        firmware_version="4.3.3",
        modbus_register_version="3.0.0",
    )
    return coordinator


def _setting(key: str) -> AirfiNumberEntityDescription:
    """Return the description of the bypass setting with this key."""
    return next(description for description in ENTITY_DESCRIPTIONS if description.key == key)


def _holding_registers(address: int, value: int) -> list[int]:
    """Return holding registers 1 to 52 with one register set."""
    holding_registers = [0] * 52
    holding_registers[address - 1] = value
    return holding_registers


@pytest.mark.unit
@pytest.mark.parametrize(
    ("key", "lowest", "highest", "unit"),
    [
        pytest.param("bypass_extract_air_threshold", 15.0, 30.0, UnitOfTemperature.CELSIUS, id="extract-air-threshold"),
        pytest.param("bypass_adjustment_interval", 5.0, 30.0, UnitOfTime.MINUTES, id="adjustment-interval"),
    ],
)
@pytest.mark.parametrize("model_name", ["60 L", "250 L Water"])
def test_setting_range_is_the_same_on_every_model(
    key: str, lowest: float, highest: float, unit: str, model_name: str
) -> None:
    """The extract air threshold and the adjustment interval accept the same range with or without a water coil."""
    entity = AirfiRegisterNumber(_build_coordinator([0] * 52, model_name=model_name), _setting(key))

    assert entity.native_min_value == lowest
    assert entity.native_max_value == highest
    assert entity.native_step == 1.0
    assert entity.entity_category is EntityCategory.CONFIG
    assert entity.native_unit_of_measurement == unit


@pytest.mark.unit
@pytest.mark.parametrize(
    ("model_name", "lowest"),
    [
        pytest.param("60 L", 1.0, id="without-water-coil"),
        pytest.param("250 L Water", 9.0, id="with-water-coil"),
    ],
)
def test_outdoor_air_threshold_lowest_value_follows_the_model(model_name: str, lowest: float) -> None:
    """A unit with a water coil accepts no outdoor air threshold below 9 °C."""
    entity = AirfiBypassOutdoorAirThresholdNumber(
        _build_coordinator([0] * 52, model_name=model_name), OUTDOOR_AIR_THRESHOLD_DESCRIPTIONS[0]
    )

    assert entity.native_min_value == lowest
    assert entity.native_max_value == 30.0
    assert entity.native_step == 1.0
    assert entity.entity_category is EntityCategory.CONFIG
    assert entity.native_unit_of_measurement == UnitOfTemperature.CELSIUS


@pytest.mark.unit
def test_only_the_adjustment_interval_is_disabled_by_default() -> None:
    """The adjustment interval is rarely changed, so it starts disabled; the thresholds start enabled."""
    enabled = {
        description.key: description.entity_registry_enabled_default
        for description in (*ENTITY_DESCRIPTIONS, *OUTDOOR_AIR_THRESHOLD_DESCRIPTIONS)
    }

    assert enabled == {
        "bypass_extract_air_threshold": True,
        "bypass_adjustment_interval": False,
        "bypass_outdoor_air_threshold": True,
    }


@pytest.mark.unit
async def test_extract_air_threshold_reads_and_writes_register_47() -> None:
    """The extract air threshold is whole °C in register 47, not scaled."""
    coordinator = _build_coordinator(_holding_registers(47, 22))
    entity = AirfiRegisterNumber(coordinator, _setting("bypass_extract_air_threshold"))

    assert entity.native_value == 22

    await entity.async_set_native_value(24.0)

    assert _writes(coordinator) == [(47, 24)]
    coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.unit
async def test_outdoor_air_threshold_reads_and_writes_register_48() -> None:
    """The outdoor air threshold is whole °C in register 48, not scaled."""
    coordinator = _build_coordinator(_holding_registers(48, 9))
    entity = AirfiBypassOutdoorAirThresholdNumber(coordinator, OUTDOOR_AIR_THRESHOLD_DESCRIPTIONS[0])

    assert entity.native_value == 9

    await entity.async_set_native_value(5.0)

    assert _writes(coordinator) == [(48, 5)]
    coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.unit
async def test_adjustment_interval_reads_and_writes_register_49() -> None:
    """The adjustment interval is whole minutes in register 49."""
    coordinator = _build_coordinator(_holding_registers(49, 5))
    entity = AirfiRegisterNumber(coordinator, _setting("bypass_adjustment_interval"))

    assert entity.native_value == 5

    await entity.async_set_native_value(10.0)

    assert _writes(coordinator) == [(49, 10)]
    coordinator.async_request_refresh.assert_awaited_once()
