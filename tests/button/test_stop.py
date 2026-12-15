"""Test the button that stops the fans."""

from types import SimpleNamespace

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.api import AirfiApiClientConnectionError
from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.utils.fan import HOLDING_REGISTER_FAN_SPEED
from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN, SERVICE_PRESS
from homeassistant.const import ATTR_ENTITY_ID, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

pytestmark = pytest.mark.integration


def _entity_id(entity_registry: er.EntityRegistry, entry: MockConfigEntry) -> str:
    entity_id = entity_registry.async_get_entity_id(BUTTON_DOMAIN, DOMAIN, f"{entry.unique_id}_stop_ventilation")
    assert entity_id is not None
    return entity_id


async def test_stop_is_a_disabled_setting_out_of_voice_assistants_and_homekit(
    entity_registry: er.EntityRegistry, init_integration: MockConfigEntry
) -> None:
    """The one control that stops the ventilation has to be enabled by hand, and its category keeps it to settings."""
    registered = entity_registry.async_get(_entity_id(entity_registry, init_integration))

    assert registered is not None
    assert registered.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert registered.entity_category is EntityCategory.CONFIG


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_press_writes_speed_0_and_reads_the_unit(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
) -> None:
    """A press stops the fans by speed 0, then reads the unit."""
    reads = mock_api.get_data.await_count

    await hass.services.async_call(
        BUTTON_DOMAIN,
        SERVICE_PRESS,
        {ATTR_ENTITY_ID: _entity_id(entity_registry, init_integration)},
        blocking=True,
    )

    mock_api.write_holding_register.assert_awaited_once_with(HOLDING_REGISTER_FAN_SPEED, 0)
    assert mock_api.get_data.await_count > reads


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_failed_press_raises_a_translated_error(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
) -> None:
    """A stop the unit did not receive tells the user so."""
    mock_api.write_holding_register.side_effect = AirfiApiClientConnectionError("gone")

    with pytest.raises(HomeAssistantError) as error:
        await hass.services.async_call(
            BUTTON_DOMAIN,
            SERVICE_PRESS,
            {ATTR_ENTITY_ID: _entity_id(entity_registry, init_integration)},
            blocking=True,
        )

    assert error.value.translation_key == "write_failed_unreachable"
