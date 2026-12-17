"""Test the number entities whose value is one holding register."""

from types import SimpleNamespace

import pytest

from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.utils.carbon_dioxide import (
    CARBON_DIOXIDE_BOOST_LIMIT_DEFAULT,
    HOLDING_REGISTER_CARBON_DIOXIDE_BOOST_LIMIT,
)
from homeassistant.components.number import ATTR_VALUE, DOMAIN as NUMBER_DOMAIN, SERVICE_SET_VALUE
from homeassistant.const import ATTR_ENTITY_ID, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er


@pytest.mark.integration
@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_map_3_4_integration")
async def test_carbon_dioxide_boost_limit_reads_and_writes_4x60(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    map_3_4_api: SimpleNamespace,
) -> None:
    """The limit is a setting in ppm within the range the unit accepts, and a new limit is written to 4x60."""
    entity_id = entity_registry.async_get_entity_id(NUMBER_DOMAIN, DOMAIN, "12345678_carbon_dioxide_boost_limit")
    assert entity_id is not None
    registry_entry = entity_registry.async_get(entity_id)
    assert registry_entry is not None
    assert registry_entry.entity_category is EntityCategory.CONFIG
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == str(CARBON_DIOXIDE_BOOST_LIMIT_DEFAULT)
    assert state.attributes["unit_of_measurement"] == "ppm"
    assert (state.attributes["min"], state.attributes["max"], state.attributes["step"]) == (200, 3000, 100)

    await hass.services.async_call(
        NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_ENTITY_ID: entity_id, ATTR_VALUE: 1200}, blocking=True
    )

    map_3_4_api.write_holding_register.assert_awaited_once_with(HOLDING_REGISTER_CARBON_DIOXIDE_BOOST_LIMIT, 1200)
