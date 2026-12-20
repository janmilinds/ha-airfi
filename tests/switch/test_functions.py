"""Test switch entities for Airfi special functions."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.api.registers import CARBON_DIOXIDE_BOOST
from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
from custom_components.airfi_home.switch.functions import ENTITY_DESCRIPTIONS, AirfiFunctionSwitch
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, SERVICE_TURN_ON, STATE_OFF, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er


def _writes(coordinator: MagicMock) -> list[tuple[int, int]]:
    """Return each write as the address and the raw value the unit receives."""
    return [
        (call.args[0].address, call.args[0].to_raw(call.args[1])) for call in coordinator.async_write.call_args_list
    ]


def _build_coordinator(holding_registers: list[int]) -> MagicMock:
    """Build a coordinator mock with holding register data."""
    config_entry = MagicMock()
    config_entry.entry_id = "entry-1"
    config_entry.domain = DOMAIN
    config_entry.data = {"host": "192.168.1.10", "name": "Airfi Unit"}

    coordinator = MagicMock()
    coordinator.config_entry = config_entry
    coordinator.async_write = AsyncMock()
    coordinator.async_request_refresh = AsyncMock()
    coordinator.data = AirfiDeviceData(
        holding_registers=holding_registers,
        input_registers=[],
        firmware_version="3.8.1",
        modbus_register_version="3.0.0",
    )
    return coordinator


def _build_switch(key: str, holding_registers: list[int]) -> AirfiFunctionSwitch:
    """Build a switch entity with mocked async_write_ha_state for optimistic updates."""
    desc = _description_for(key)
    coordinator = _build_coordinator(holding_registers)
    entity = AirfiFunctionSwitch(coordinator, desc)
    entity.async_write_ha_state = MagicMock()
    return entity


def _registers_with(address: int, value: int) -> list[int]:
    """Return a list of holding registers with a given value at address (1-based)."""
    regs = [0] * 59  # Full 2.7.0 register set
    regs[address - 1] = value
    return regs


def _description_for(key: str):
    """Get switch description by key."""
    return next(d for d in ENTITY_DESCRIPTIONS if d.key == key)


# ——— Fireplace function tests ———


@pytest.mark.unit
def test_fireplace_is_on() -> None:
    """Test fireplace switch reads ON when register 58 is 1."""
    desc = _description_for("fireplace_function")
    coordinator = _build_coordinator(_registers_with(58, 1))
    entity = AirfiFunctionSwitch(coordinator, desc)

    assert entity.is_on is True


@pytest.mark.unit
def test_fireplace_is_off() -> None:
    """Test fireplace switch reads OFF when register 58 is 0."""
    desc = _description_for("fireplace_function")
    coordinator = _build_coordinator(_registers_with(58, 0))
    entity = AirfiFunctionSwitch(coordinator, desc)

    assert entity.is_on is False


@pytest.mark.unit
async def test_fireplace_turn_on() -> None:
    """Test turning on fireplace writes 1 to register 58."""
    entity = _build_switch("fireplace_function", _registers_with(58, 0))

    await entity.async_turn_on()

    assert _writes(entity.coordinator) == [(58, 1)]
    # Optimistic write should have been performed
    entity.async_write_ha_state.assert_called_once()
    entity.coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.unit
async def test_fireplace_turn_off() -> None:
    """Test turning off fireplace writes 0 to register 58."""
    entity = _build_switch("fireplace_function", _registers_with(58, 1))

    await entity.async_turn_off()

    assert _writes(entity.coordinator) == [(58, 0)]
    # Optimistic write should have been performed
    entity.async_write_ha_state.assert_called_once()
    entity.coordinator.async_request_refresh.assert_awaited_once()


# ——— Sauna function tests ———


@pytest.mark.unit
def test_sauna_is_on() -> None:
    """Test sauna switch reads ON when register 57 is 1."""
    desc = _description_for("sauna_function")
    coordinator = _build_coordinator(_registers_with(57, 1))
    entity = AirfiFunctionSwitch(coordinator, desc)

    assert entity.is_on is True


@pytest.mark.unit
def test_sauna_is_off() -> None:
    """Test sauna switch reads OFF when register 57 is 0."""
    desc = _description_for("sauna_function")
    coordinator = _build_coordinator(_registers_with(57, 0))
    entity = AirfiFunctionSwitch(coordinator, desc)

    assert entity.is_on is False


@pytest.mark.unit
async def test_sauna_turn_on() -> None:
    """Test turning on sauna writes 1 to register 57."""
    entity = _build_switch("sauna_function", _registers_with(57, 0))

    await entity.async_turn_on()

    assert _writes(entity.coordinator) == [(57, 1)]
    entity.async_write_ha_state.assert_called_once()


@pytest.mark.unit
async def test_sauna_turn_off() -> None:
    """Test turning off sauna writes 0 to register 57."""
    entity = _build_switch("sauna_function", _registers_with(57, 1))

    await entity.async_turn_off()

    assert _writes(entity.coordinator) == [(57, 0)]
    entity.async_write_ha_state.assert_called_once()


# ——— Boosted cooling tests ———


@pytest.mark.unit
def test_boosted_cooling_is_on() -> None:
    """Test boosted cooling reads ON when register 51 is 1."""
    desc = _description_for("boosted_cooling")
    coordinator = _build_coordinator(_registers_with(51, 1))
    entity = AirfiFunctionSwitch(coordinator, desc)

    assert entity.is_on is True


@pytest.mark.unit
def test_boosted_cooling_is_off() -> None:
    """Test boosted cooling reads OFF when register 51 is 0."""
    desc = _description_for("boosted_cooling")
    coordinator = _build_coordinator(_registers_with(51, 0))
    entity = AirfiFunctionSwitch(coordinator, desc)

    assert entity.is_on is False


@pytest.mark.unit
async def test_boosted_cooling_turn_on() -> None:
    """Test turning on boosted cooling writes 1 to register 51."""
    entity = _build_switch("boosted_cooling", _registers_with(51, 0))

    await entity.async_turn_on()

    assert _writes(entity.coordinator) == [(51, 1)]
    entity.async_write_ha_state.assert_called_once()


@pytest.mark.unit
async def test_boosted_cooling_turn_off() -> None:
    """Test turning off boosted cooling writes 0 to register 51."""
    entity = _build_switch("boosted_cooling", _registers_with(51, 1))

    await entity.async_turn_off()

    assert _writes(entity.coordinator) == [(51, 0)]
    entity.async_write_ha_state.assert_called_once()


# ——— General tests ———


@pytest.mark.unit
def test_is_on_returns_none_when_register_missing() -> None:
    """Test that is_on returns None when the register index is out of range."""
    desc = _description_for("fireplace_function")
    coordinator = _build_coordinator([0, 0])  # Only 2 registers
    entity = AirfiFunctionSwitch(coordinator, desc)

    assert entity.is_on is None


@pytest.mark.unit
async def test_optimistic_state_set_and_cleared() -> None:
    """Test optimistic state is applied after write and cleared on coordinator update."""
    entity = _build_switch("boosted_cooling", _registers_with(51, 0))

    # After turn_on, optimistic state should be set and visible via is_on
    await entity.async_turn_on()
    assert entity._optimistic_state is True  # noqa: SLF001
    assert entity.is_on is True
    entity.async_write_ha_state.assert_called()

    # Simulate coordinator update which should clear optimistic state
    entity._handle_coordinator_update()  # noqa: SLF001
    assert entity._optimistic_state is None  # noqa: SLF001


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
