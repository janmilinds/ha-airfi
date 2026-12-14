"""Test the filter change interval select."""

from collections.abc import Callable, Coroutine
from types import SimpleNamespace

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.utils.filter import HOLDING_REGISTER_FILTER_INTERVAL
from homeassistant.components.select import ATTR_OPTION, ATTR_OPTIONS, DOMAIN as SELECT_DOMAIN, SERVICE_SELECT_OPTION
from homeassistant.const import ATTR_ENTITY_ID, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er


@pytest.fixture
def entity_id(entity_registry: er.EntityRegistry, init_map_2_9_integration: MockConfigEntry) -> str:
    """Return the entity ID of the interval."""
    entity_id = entity_registry.async_get_entity_id(
        SELECT_DOMAIN, DOMAIN, f"{init_map_2_9_integration.unique_id}_filter_change_interval"
    )
    assert entity_id is not None
    return entity_id


@pytest.mark.integration
@pytest.mark.parametrize("times_per_year", range(7))
async def test_interval_shows_every_value_of_the_register(
    hass: HomeAssistant,
    report_holding_register: Callable[[int, int], Coroutine[None, None, None]],
    entity_id: str,
    times_per_year: int,
) -> None:
    """Every value the unit can hold is an option, 0 (no reminder, the factory default) included."""
    await report_holding_register(HOLDING_REGISTER_FILTER_INTERVAL, times_per_year)

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == str(times_per_year)
    assert state.state in state.attributes[ATTR_OPTIONS]


@pytest.mark.integration
async def test_selecting_an_interval_writes_it(
    hass: HomeAssistant, entity_registry: er.EntityRegistry, mock_api: SimpleNamespace, entity_id: str
) -> None:
    """The interval is an enabled setting, and an option writes its number of times per year."""
    registry_entry = entity_registry.async_get(entity_id)
    assert registry_entry is not None
    assert registry_entry.entity_category is EntityCategory.CONFIG
    assert registry_entry.disabled_by is None

    await hass.services.async_call(
        SELECT_DOMAIN, SERVICE_SELECT_OPTION, {ATTR_ENTITY_ID: entity_id, ATTR_OPTION: "2"}, blocking=True
    )

    mock_api.write_holding_register.assert_awaited_once_with(HOLDING_REGISTER_FILTER_INTERVAL, 2)
