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
