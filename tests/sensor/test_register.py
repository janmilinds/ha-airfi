"""Test the register-backed sensors."""

from types import SimpleNamespace

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.const import DOMAIN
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


def _carbon_dioxide_entity_id(hass: HomeAssistant) -> str:
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, "12345678_carbon_dioxide")
    assert entity_id is not None
    return entity_id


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
