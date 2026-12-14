"""Test the button that resets the filter change reminder."""

from types import SimpleNamespace

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.api import AirfiApiClientConnectionError
from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.utils.filter import HOLDING_REGISTER_FILTER_REMINDER
from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN, SERVICE_PRESS
from homeassistant.const import ATTR_ENTITY_ID, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("entity_registry_enabled_by_default")]


@pytest.fixture
def entity_id(entity_registry: er.EntityRegistry, init_integration: MockConfigEntry) -> str:
    """Return the entity ID of the reset button."""
    entity_id = entity_registry.async_get_entity_id(
        BUTTON_DOMAIN, DOMAIN, f"{init_integration.unique_id}_reset_filter_reminder"
    )
    assert entity_id is not None
    return entity_id


async def test_press_resets_the_reminder_also_before_the_filters_are_due(
    hass: HomeAssistant, entity_registry: er.EntityRegistry, mock_api: SimpleNamespace, entity_id: str
) -> None:
    """A press writes 0 although the reminder already reads 0, then reads the unit."""
    reads = mock_api.get_data.await_count

    await hass.services.async_call(BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: entity_id}, blocking=True)

    mock_api.write_holding_register.assert_awaited_once_with(HOLDING_REGISTER_FILTER_REMINDER, 0)
    assert mock_api.get_data.await_count > reads
    assert entity_registry.entities[entity_id].entity_category is EntityCategory.CONFIG


async def test_failed_press_raises_a_translated_error(
    hass: HomeAssistant, mock_api: SimpleNamespace, entity_id: str
) -> None:
    """A press the unit did not receive tells the user so."""
    mock_api.write_holding_register.side_effect = AirfiApiClientConnectionError("gone")

    with pytest.raises(HomeAssistantError) as error:
        await hass.services.async_call(BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: entity_id}, blocking=True)

    assert error.value.translation_key == "write_failed_unreachable"
