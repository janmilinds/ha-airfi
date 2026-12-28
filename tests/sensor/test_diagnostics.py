"""Test diagnostic sensors for Airfi."""

from collections.abc import Callable

import pytest

from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er


@pytest.mark.integration
@pytest.mark.parametrize(
    ("key", "version"),
    [
        pytest.param("firmware_version", "3.1.0", id="firmware"),
        pytest.param("modbus_register_version", "2.7.0", id="register map"),
    ],
)
@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
async def test_version_sensor_shows_the_version_the_unit_reports(
    hass: HomeAssistant, entity_id_of: Callable[[str, str], str], key: str, version: str
) -> None:
    """The firmware and register map versions show as the unit reports them."""
    state = hass.states.get(entity_id_of(SENSOR_DOMAIN, key))

    assert state is not None
    assert state.state == version


@pytest.mark.integration
@pytest.mark.parametrize("key", ["firmware_version", "modbus_register_version"])
@pytest.mark.usefixtures("init_integration")
async def test_version_sensor_is_a_disabled_diagnostic(
    entity_registry: er.EntityRegistry, entity_id_of: Callable[[str, str], str], key: str
) -> None:
    """The versions are for troubleshooting, so their sensors are diagnostic and start disabled."""
    registry_entry = entity_registry.async_get(entity_id_of(SENSOR_DOMAIN, key))

    assert registry_entry is not None
    assert registry_entry.entity_category is EntityCategory.DIAGNOSTIC
    assert registry_entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert registry_entry.translation_key == key
