"""Test the register-backed sensors."""

from collections.abc import Callable, Coroutine
from types import SimpleNamespace

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.api.registers import (
    EXHAUST_AIR_TEMPERATURE,
    EXTRACT_AIR_TEMPERATURE,
    OUTDOOR_AIR_TEMPERATURE,
    SUPPLY_AIR_AFTER_HEAT_RECOVERY_TEMPERATURE,
    SUPPLY_AIR_TEMPERATURE,
    WATER_COIL_TEMPERATURE,
    Register,
)
from custom_components.airfi_home.const import DOMAIN
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er


@pytest.mark.integration
async def test_sensor_not_created_when_the_poll_does_not_reach_its_register(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
) -> None:
    """A unit whose input registers end before 3x23 gets the temperatures but no humidity sensor."""
    data = mock_api.get_data.return_value
    data["input_registers"] = data["input_registers"][:22]

    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert entity_registry.async_get_entity_id("sensor", DOMAIN, "12345678_relative_humidity") is None
    assert entity_registry.async_get_entity_id("sensor", DOMAIN, "12345678_supply_air_temperature") is not None


def _registry_entry(entity_registry: er.EntityRegistry, key: str) -> er.RegistryEntry:
    entity_id = entity_registry.async_get_entity_id("sensor", DOMAIN, f"12345678_{key}")
    assert entity_id is not None
    registry_entry = entity_registry.async_get(entity_id)
    assert registry_entry is not None
    return registry_entry


def _carbon_dioxide_entity_id(hass: HomeAssistant) -> str:
    return _registry_entry(er.async_get(hass), "carbon_dioxide").entity_id


@pytest.mark.integration
@pytest.mark.parametrize("carbon_dioxide_reading", [612])
@pytest.mark.usefixtures("init_map_3_4_integration")
async def test_carbon_dioxide_shows_the_reading_in_ppm(hass: HomeAssistant, entity_registry: er.EntityRegistry) -> None:
    """The reading shows in ppm on a sensor with no category, so it reaches dashboards and HomeKit Bridge."""
    entity_id = _carbon_dioxide_entity_id(hass)

    registry_entry = entity_registry.async_get(entity_id)
    assert registry_entry is not None
    assert registry_entry.entity_category is None
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == "612"
    assert state.attributes["unit_of_measurement"] == "ppm"
    assert state.attributes["device_class"] == "carbon_dioxide"


@pytest.mark.integration
@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_map_3_4_integration")
async def test_carbon_dioxide_zero_is_unknown(hass: HomeAssistant) -> None:
    """A 0 from the carbon dioxide register is no reading, so an enabled sensor shows unknown rather than 0 ppm."""
    state = hass.states.get(_carbon_dioxide_entity_id(hass))

    assert state is not None
    assert state.state == "unknown"


NO_SENSOR = 64916
"""About -62 °C, what a temperature input reads with no sensor fitted."""
InputRegisters = Callable[[dict[int, int]], Coroutine[None, None, None]]
HEAT_RECOVERY_KEY = "supply_air_after_heat_recovery_temperature"
WATER_COIL_KEY = "water_coil_temperature"


@pytest.mark.integration
@pytest.mark.parametrize(
    ("key", "register"),
    [
        pytest.param("outdoor_air_temperature", OUTDOOR_AIR_TEMPERATURE, id="T1"),
        pytest.param("extract_air_temperature", EXTRACT_AIR_TEMPERATURE, id="T3"),
        pytest.param("exhaust_air_temperature", EXHAUST_AIR_TEMPERATURE, id="T4"),
        pytest.param("supply_air_temperature", SUPPLY_AIR_TEMPERATURE, id="T5"),
    ],
)
async def test_temperature_shows_unknown_without_its_sensor(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    set_up_with_input_registers: InputRegisters,
    poll_input_registers: InputRegisters,
    key: str,
    register: Register[float | None],
) -> None:
    """A missing or broken sensor shows unknown rather than about -62 °C, and the sensor stays enabled."""
    await set_up_with_input_registers({register.address: NO_SENSOR})
    registry_entry = _registry_entry(entity_registry, key)
    assert registry_entry.disabled_by is None
    state = hass.states.get(registry_entry.entity_id)
    assert state is not None
    assert state.state == "unknown"

    await poll_input_registers({register.address: 64986})

    state = hass.states.get(registry_entry.entity_id)
    assert state is not None
    assert state.state == "-55.0"


@pytest.mark.integration
async def test_supply_air_after_heat_recovery_enabled_once_the_sensor_reads(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    set_up_with_input_registers: InputRegisters,
    poll_input_registers: InputRegisters,
) -> None:
    """T2 starts disabled while it reads below -55 °C, as with no sensor, and a later reading enables it."""
    await set_up_with_input_registers({SUPPLY_AIR_AFTER_HEAT_RECOVERY_TEMPERATURE.address: NO_SENSOR})
    registry_entry = _registry_entry(entity_registry, HEAT_RECOVERY_KEY)
    assert registry_entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert registry_entry.entity_category is None

    await poll_input_registers({SUPPLY_AIR_AFTER_HEAT_RECOVERY_TEMPERATURE.address: 165})

    assert _registry_entry(entity_registry, HEAT_RECOVERY_KEY).disabled_by is None


@pytest.mark.integration
async def test_supply_air_after_heat_recovery_shows_unknown_once_the_sensor_is_gone(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    set_up_with_input_registers: InputRegisters,
    poll_input_registers: InputRegisters,
) -> None:
    """A fitted T2 shows its reading, and the no-sensor value afterwards is unknown rather than about -62 °C."""
    await set_up_with_input_registers({SUPPLY_AIR_AFTER_HEAT_RECOVERY_TEMPERATURE.address: 165})
    entity_id = _registry_entry(entity_registry, HEAT_RECOVERY_KEY).entity_id
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == "16.5"
    assert state.attributes["device_class"] == "temperature"

    await poll_input_registers({SUPPLY_AIR_AFTER_HEAT_RECOVERY_TEMPERATURE.address: NO_SENSOR})

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == "unknown"
    assert _registry_entry(entity_registry, HEAT_RECOVERY_KEY).disabled_by is None


@pytest.mark.integration
@pytest.mark.parametrize(
    ("model_name", "raw", "disabled_by", "expected"),
    [
        pytest.param("Model 250 L Water", 95, None, "9.5", id="water coil"),
        pytest.param("Model 250 L Water", NO_SENSOR, None, "unknown", id="water coil, sensor broken"),
        pytest.param("Model 60 L Electric", NO_SENSOR, er.RegistryEntryDisabler.INTEGRATION, None, id="electric"),
        pytest.param(None, NO_SENSOR, er.RegistryEntryDisabler.INTEGRATION, None, id="model unknown"),
    ],
)
async def test_water_coil_temperature_enabled_on_water_models(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    set_up_with_input_registers: InputRegisters,
    raw: int,
    disabled_by: er.RegistryEntryDisabler | None,
    expected: str | None,
) -> None:
    """T6 is a diagnostic sensor on every model, enabled by default only where the unit has a water coil."""
    await set_up_with_input_registers({WATER_COIL_TEMPERATURE.address: raw})

    registry_entry = _registry_entry(entity_registry, WATER_COIL_KEY)
    assert registry_entry.entity_category is EntityCategory.DIAGNOSTIC
    assert registry_entry.disabled_by is disabled_by
    assert getattr(hass.states.get(registry_entry.entity_id), "state", None) == expected
