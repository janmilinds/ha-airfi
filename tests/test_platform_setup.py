"""Test which entities each register map gets, and the state each one shows."""

from types import SimpleNamespace
from typing import Any

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry
from syrupy.assertion import SnapshotAssertion

from custom_components.airfi_home.api.register_map import register_lengths
from custom_components.airfi_home.api.version import version_tuple
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

LOOKUP_REGISTERS_BY_MAP: dict[str, list[int]] = {
    "2.0.0": [100, 300, 200],
    "2.1.0": [100, 300, 210],
    "2.4.0": [100, 293, 240],
    "2.5.0": [100, 310, 250],
    "2.7.0": [100, 310, 270],
    "2.8.0": [100, 340, 280],
    "2.9.0": [100, 381, 290],
    "3.0.0": [100, 381, 300],
    "3.4.0": [100, 400, 340],
}
INPUT_VALUES = {
    4: 193,
    6: 204,
    7: 65534,
    8: 206,
    11: 35,
    12: 40,
    21: 1139,
    22: 929,
    23: 47,
    24: 2,
    44: 1,
    49: 1,
    50: 612,
}
HOLDING_VALUES = {1: 3, 5: 190, 8: 2, 12: 0, 34: 1, 50: 19, 51: 1, 57: 0, 58: 1, 60: 900, 62: 45, 63: 50}


@pytest.mark.integration
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
@pytest.mark.parametrize("map_version", list(LOOKUP_REGISTERS_BY_MAP))
async def test_entities_per_register_map(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    snapshot: SnapshotAssertion,
    freezer: FrozenDateTimeFactory,
    map_version: str,
) -> None:
    """Every entity a unit on this register map gets, with its unique ID and the state its register gives it."""
    freezer.move_to("2026-12-01T12:00:00+00:00")
    lookup_registers = LOOKUP_REGISTERS_BY_MAP[map_version]
    input_count, holding_count = register_lengths(version_tuple(lookup_registers[2]))
    input_registers = [
        *lookup_registers,
        *(INPUT_VALUES.get(address, 0) for address in range(len(lookup_registers) + 1, input_count + 1)),
    ]
    holding_registers = [HOLDING_VALUES.get(address, 0) for address in range(1, holding_count + 1)]
    mock_api.get_lookup_registers.return_value = lookup_registers
    data = mock_api.get_data.return_value
    data["modbus_register_version"] = map_version
    data["input_registers"] = input_registers
    data["holding_registers"] = holding_registers

    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    entities: dict[str, tuple[str, str, dict[str, Any]]] = {}
    for entry in er.async_entries_for_config_entry(entity_registry, config_entry.entry_id):
        state = hass.states.get(entry.entity_id)
        assert state is not None
        entities[entry.entity_id] = (entry.unique_id, state.state, dict(state.attributes))
    assert dict(sorted(entities.items())) == snapshot
