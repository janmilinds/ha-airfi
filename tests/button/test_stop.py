"""Test the button that stops the fans."""

from types import SimpleNamespace

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.api import AirfiApiClientConnectionError, AirfiApiClientError
from custom_components.airfi_home.api.registers import FAN_SPEED
from custom_components.airfi_home.api.version import version_string
from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.utils import unit_device
from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN, SERVICE_PRESS
from homeassistant.const import ATTR_ENTITY_ID, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er

pytestmark = pytest.mark.integration

STOPPABLE_MODEL = "Model 250 L Electric"
"""A model that accepts speed 0 on the register map 2.7 the patched unit reports."""


def _entity_id(entity_registry: er.EntityRegistry, entry: MockConfigEntry) -> str:
    entity_id = entity_registry.async_get_entity_id(BUTTON_DOMAIN, DOMAIN, f"{entry.unique_id}_stop_ventilation")
    assert entity_id is not None
    return entity_id


@pytest.mark.parametrize("model_name", [STOPPABLE_MODEL])
async def test_stop_is_a_disabled_setting_out_of_voice_assistants_and_homekit(
    entity_registry: er.EntityRegistry, init_integration: MockConfigEntry
) -> None:
    """The one control that stops the ventilation has to be enabled by hand, and its category keeps it to settings."""
    registered = entity_registry.async_get(_entity_id(entity_registry, init_integration))

    assert registered is not None
    assert registered.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert registered.entity_category is EntityCategory.CONFIG


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
@pytest.mark.parametrize("model_name", [STOPPABLE_MODEL])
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

    mock_api.write_holding_register.assert_awaited_once_with(FAN_SPEED.address, 0)
    assert mock_api.get_data.await_count > reads


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
@pytest.mark.parametrize("model_name", [STOPPABLE_MODEL])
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


@pytest.mark.parametrize(
    ("model_name", "lookup_registers", "created"),
    [
        pytest.param("Model 60 L", [160, 340, 280], False, id="60 on 3.4.0"),
        pytest.param("Model 60 L", [160, 370, 290], False, id="60 on 3.7.0"),
        pytest.param("Model 60 L", [160, 380, 300], True, id="60 on 3.8.0"),
        pytest.param("Model 60 L", [160, 433, 360], True, id="60 on 4.3.3"),
        pytest.param("Model 150 R", [160, 340, 280], False, id="150, the last model before 250"),
        pytest.param("Model 250 L Electric", [160, 340, 280], True, id="250, the first that always stops"),
        pytest.param("Model 350 R Water", [160, 340, 280], True, id="350, the last that always stops"),
        pytest.param("Model C5 L Electric", [160, 340, 280], False, id="C5, the first model after 350"),
        pytest.param("Model 250 ENT L Electric", [160, 340, 280], False, id="250 ENT on 3.4.0"),
        pytest.param("Model 350 ENT R Water", [160, 340, 280], False, id="350 ENT on 3.4.0"),
        pytest.param(None, [160, 340, 280], False, id="unknown model on 3.4.0"),
        pytest.param(None, [160, 380, 300], True, id="unknown model on 3.8.0"),
    ],
)
async def test_stop_is_created_only_where_the_unit_accepts_speed_0(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    lookup_registers: list[int],
    *,
    created: bool,
) -> None:
    """Firmware 3.4.0 and older refuses speed 0 on every model but 250 and 350, so a button there could only fail."""
    mock_api.get_lookup_registers.return_value = lookup_registers
    mock_api.get_data.return_value["modbus_register_version"] = version_string(lookup_registers[2])
    config_entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    entity_id = entity_registry.async_get_entity_id(BUTTON_DOMAIN, DOMAIN, "12345678_stop_ventilation")
    assert (entity_id is not None) is created


@pytest.mark.parametrize("disabled_by", [er.RegistryEntryDisabler.INTEGRATION, er.RegistryEntryDisabler.USER])
async def test_disabled_stop_from_an_earlier_release_is_removed_where_the_unit_refuses_it(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    disabled_by: er.RegistryEntryDisabler,
) -> None:
    """A button left in the entity list could still be enabled, and would do nothing in an emergency."""
    config_entry.add_to_hass(hass)
    left_over = entity_registry.async_get_or_create(
        BUTTON_DOMAIN,
        DOMAIN,
        "12345678_stop_ventilation",
        config_entry=config_entry,
        disabled_by=disabled_by,
    )

    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert entity_registry.async_get(left_over.entity_id) is None


async def test_enabled_stop_from_an_earlier_release_stays_and_fails_with_an_error(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
) -> None:
    """Pressing a deleted button raises nothing, so an automation would take the running fans for stopped."""
    config_entry.add_to_hass(hass)
    enabled = entity_registry.async_get_or_create(
        BUTTON_DOMAIN, DOMAIN, "12345678_stop_ventilation", config_entry=config_entry
    )
    mock_api.write_holding_register.side_effect = AirfiApiClientError("exception 3")

    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    with pytest.raises(HomeAssistantError) as error:
        await hass.services.async_call(BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: enabled.entity_id}, blocking=True)
    assert error.value.translation_key == "write_failed"


async def test_enabled_stop_from_an_earlier_release_stays_while_its_device_is_disabled(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    device_registry: dr.DeviceRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
) -> None:
    """Enabling the device again has to bring the button back with the unit's other entities."""
    config_entry.add_to_hass(hass)
    enabled = entity_registry.async_get_or_create(
        BUTTON_DOMAIN, DOMAIN, "12345678_stop_ventilation", config_entry=config_entry
    )
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    device = unit_device(hass, config_entry)
    assert device is not None

    device_registry.async_update_device(device.id, disabled_by=dr.DeviceEntryDisabler.USER)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()

    registered = entity_registry.async_get(enabled.entity_id)
    assert registered is not None
    assert registered.disabled_by is er.RegistryEntryDisabler.DEVICE
