"""Test switch entities for Airfi special functions."""

from collections.abc import Callable, Coroutine
from types import SimpleNamespace

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.api.registers import CARBON_DIOXIDE_BOOST
from custom_components.airfi_home.const import DOMAIN
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
    STATE_UNKNOWN,
    EntityCategory,
)
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event

FUNCTION_REGISTERS = [
    pytest.param("boosted_cooling", 51, id="boosted cooling"),
    pytest.param("sauna_function", 57, id="sauna"),
    pytest.param("fireplace_function", 58, id="fireplace"),
]


@pytest.mark.integration
@pytest.mark.parametrize(("key", "address"), FUNCTION_REGISTERS)
@pytest.mark.parametrize(
    ("raw", "service", "written", "before", "after"),
    [
        pytest.param(0, SERVICE_TURN_ON, 1, STATE_OFF, STATE_ON, id="turned on"),
        pytest.param(1, SERVICE_TURN_OFF, 0, STATE_ON, STATE_OFF, id="turned off"),
    ],
)
@pytest.mark.usefixtures("entity_registry_enabled_by_default", "writes_reach_unit")
async def test_switch_shows_and_writes_its_register(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    set_up_with_holding_registers: Callable[[dict[int, int]], Coroutine[None, None, None]],
    entity_id_of: Callable[[str, str], str],
    key: str,
    address: int,
    raw: int,
    service: str,
    written: int,
    before: str,
    after: str,
) -> None:
    """A switch shows its register, writes 1 to turn on and 0 to turn off, and reads the unit again."""
    await set_up_with_holding_registers({address: raw})
    entity_id = entity_id_of(SWITCH_DOMAIN, key)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == before
    reads = mock_api.get_data.await_count

    await hass.services.async_call(SWITCH_DOMAIN, service, {ATTR_ENTITY_ID: entity_id}, blocking=True)

    mock_api.write_holding_register.assert_awaited_once_with(address, written)
    assert mock_api.get_data.await_count == reads + 1
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == after


@pytest.mark.integration
@pytest.mark.usefixtures("init_integration")
async def test_switch_is_unknown_when_the_unit_leaves_the_register_out(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    poll_unit: Callable[[], Coroutine[None, None, None]],
    entity_id_of: Callable[[str, str], str],
) -> None:
    """A poll that ends before register 51 leaves boosted cooling unknown, not unavailable."""
    mock_api.get_data.return_value["holding_registers"] = [0] * 50
    await poll_unit()

    state = hass.states.get(entity_id_of(SWITCH_DOMAIN, "boosted_cooling"))
    assert state is not None
    assert state.state == STATE_UNKNOWN


@pytest.mark.integration
@pytest.mark.parametrize(
    ("raw", "service", "expected"),
    [
        pytest.param(0, SERVICE_TURN_ON, [STATE_ON, STATE_OFF], id="turned on"),
        pytest.param(1, SERVICE_TURN_OFF, [STATE_OFF, STATE_ON], id="turned off"),
    ],
)
async def test_switch_shows_the_new_state_at_once_and_then_what_the_unit_reports(
    hass: HomeAssistant,
    set_up_with_holding_registers: Callable[[dict[int, int]], Coroutine[None, None, None]],
    entity_id_of: Callable[[str, str], str],
    raw: int,
    service: str,
    expected: list[str],
) -> None:
    """The new state shows before the unit is read again; a unit that did not take it then shows its own."""
    await set_up_with_holding_registers({51: raw})
    entity_id = entity_id_of(SWITCH_DOMAIN, "boosted_cooling")
    shown: list[str] = []

    @callback
    def _record(event: Event[EventStateChangedData]) -> None:
        new_state = event.data["new_state"]
        assert new_state is not None
        shown.append(new_state.state)

    async_track_state_change_event(hass, entity_id, _record)
    await hass.services.async_call(SWITCH_DOMAIN, service, {ATTR_ENTITY_ID: entity_id}, blocking=True)
    await hass.async_block_till_done()

    assert shown == expected


@pytest.mark.integration
@pytest.mark.parametrize(
    ("map_version", "lookup", "holding_count", "expected"),
    [
        pytest.param("2.0.0", 200, 34, set(), id="map-2.0"),
        pytest.param("2.1.0", 210, 51, {"boosted_cooling"}, id="map-2.1"),
        pytest.param("2.3.0", 230, 55, {"boosted_cooling"}, id="map-2.3"),
        pytest.param("2.5.0", 250, 58, {"boosted_cooling", "fireplace_function", "sauna_function"}, id="map-2.5"),
    ],
)
async def test_unit_gets_the_switches_its_register_map_has(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    map_version: str,
    lookup: int,
    holding_count: int,
    expected: set[str],
) -> None:
    """Boosted cooling (4x51) exists from register map 2.1; sauna and fireplace from 2.5."""
    lookup_registers = [100, 310, lookup]
    mock_api.get_lookup_registers.return_value = lookup_registers
    data = mock_api.get_data.return_value
    data["modbus_register_version"] = map_version
    data["input_registers"] = [*lookup_registers, *[0] * 37]
    data["holding_registers"] = [0] * holding_count
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    switches = {
        entry.translation_key
        for entry in er.async_entries_for_config_entry(entity_registry, config_entry.entry_id)
        if entry.domain == "switch"
    }

    assert switches == expected


@pytest.mark.integration
async def test_boosted_cooling_is_an_enabled_setting_and_the_special_functions_start_disabled(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
) -> None:
    """Boosted cooling is a setting enabled like the temperature settings; sauna and fireplace stay disabled controls."""
    lookup_registers = [100, 310, 250]
    mock_api.get_lookup_registers.return_value = lookup_registers
    data = mock_api.get_data.return_value
    data["modbus_register_version"] = "2.5.0"
    data["input_registers"] = [*lookup_registers, *[0] * 37]
    data["holding_registers"] = [0] * 58
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    switches = {
        entry.translation_key: (entry.entity_category, entry.disabled_by)
        for entry in er.async_entries_for_config_entry(entity_registry, config_entry.entry_id)
        if entry.domain == SWITCH_DOMAIN
    }

    assert switches == {
        "boosted_cooling": (EntityCategory.CONFIG, None),
        "fireplace_function": (None, er.RegistryEntryDisabler.INTEGRATION),
        "sauna_function": (None, er.RegistryEntryDisabler.INTEGRATION),
    }


@pytest.mark.integration
@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_map_3_4_integration")
async def test_carbon_dioxide_boost_is_a_setting_written_to_4x61(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    map_3_4_api: SimpleNamespace,
) -> None:
    """The CO2 boost is a setting that shows 4x61 and turns on by writing 1 to it."""
    entity_id = entity_registry.async_get_entity_id(SWITCH_DOMAIN, DOMAIN, "12345678_carbon_dioxide_boost")
    assert entity_id is not None
    registry_entry = entity_registry.async_get(entity_id)
    assert registry_entry is not None
    assert registry_entry.entity_category is EntityCategory.CONFIG
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_OFF

    await hass.services.async_call(SWITCH_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: entity_id}, blocking=True)

    map_3_4_api.write_holding_register.assert_awaited_once_with(CARBON_DIOXIDE_BOOST.address, 1)
