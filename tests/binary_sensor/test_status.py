"""Test the heat recovery bypass, defrost and cooker hood damper binary sensors."""

from collections.abc import Callable, Coroutine
from types import SimpleNamespace

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.api.register_map import MapVersion, register_lengths
from custom_components.airfi_home.const import DOMAIN
from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.const import STATE_OFF, STATE_ON, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er


async def _set_up(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    map_version: MapVersion,
    input_values: dict[int, int],
) -> None:
    input_count, holding_count = register_lengths(map_version)
    major, minor, patch = map_version
    data = mock_api.get_data.return_value
    registers = data["input_registers"][:input_count]
    registers = [*registers, *[0] * (input_count - len(registers))]
    registers[2] = major * 100 + minor * 10 + patch
    for address, value in input_values.items():
        registers[address - 1] = value
    mock_api.get_lookup_registers.return_value = registers[:3]
    data["modbus_register_version"] = f"{major}.{minor}.{patch}"
    data["input_registers"] = registers
    data["holding_registers"] = [0] * holding_count
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()


def _entity_id(entity_registry: er.EntityRegistry, entry: MockConfigEntry, key: str) -> str | None:
    return entity_registry.async_get_entity_id("binary_sensor", DOMAIN, f"{entry.unique_id}_{key}")


@pytest.mark.integration
@pytest.mark.parametrize(("address", "key"), [(44, "defrost"), (49, "heat_recovery_bypass")])
@pytest.mark.parametrize(("raw", "expected"), [(0, STATE_OFF), (1, STATE_ON)])
async def test_status_follows_its_register(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    address: int,
    key: str,
    raw: int,
    expected: str,
) -> None:
    """Defrost and the bypass are diagnostic, enabled by default and show their register's 0/1 state."""
    await _set_up(hass, mock_api, config_entry, (3, 4, 0), {address: raw})

    entity_id = _entity_id(entity_registry, config_entry, key)
    assert entity_id is not None
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == expected
    registry_entry = entity_registry.async_get(entity_id)
    assert registry_entry is not None
    assert registry_entry.entity_category is EntityCategory.DIAGNOSTIC
    assert registry_entry.disabled_by is None


@pytest.mark.integration
@pytest.mark.parametrize(
    ("map_version", "defrost", "bypass"),
    [
        pytest.param((2, 7, 0), False, False, id="map 2.7"),
        pytest.param((2, 8, 0), True, False, id="map 2.8"),
        pytest.param((2, 9, 0), True, False, id="map 2.9"),
        pytest.param((3, 4, 0), True, True, id="map 3.4"),
    ],
)
async def test_status_created_only_when_the_unit_reports_its_register(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    map_version: MapVersion,
    defrost: bool,
    bypass: bool,
) -> None:
    """Defrost (3x44) comes with map 2.8 and the bypass (3x49) with map 3.4."""
    await _set_up(hass, mock_api, config_entry, map_version, {})

    assert (_entity_id(entity_registry, config_entry, "defrost") is not None) is defrost
    assert (_entity_id(entity_registry, config_entry, "heat_recovery_bypass") is not None) is bypass


@pytest.mark.integration
async def test_cooker_hood_damper_enabled_once_it_opens(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    config_entry: MockConfigEntry,
    report_input_register: Callable[[int, int], Coroutine[None, None, None]],
) -> None:
    """A closed damper reads 0 as a unit without a hood does, so only an open one enables the sensor, for good."""
    entity_id = _entity_id(entity_registry, config_entry, "cooker_hood_damper")
    assert entity_id is not None
    registered = entity_registry.entities[entity_id]
    assert registered.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert registered.entity_category is EntityCategory.DIAGNOSTIC

    await report_input_register(40, 1)
    assert entity_registry.entities[entity_id].disabled_by is None
    assert await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_ON
    assert state.attributes["device_class"] == BinarySensorDeviceClass.OPENING

    await report_input_register(40, 0)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_OFF
    assert entity_registry.entities[entity_id].disabled_by is None
