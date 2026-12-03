"""Test which entities each register map gets, and the state each one shows."""

from types import SimpleNamespace

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry
from syrupy.assertion import SnapshotAssertion

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

MAPS: dict[str, tuple[list[int], int, int]] = {
    "2.0.0": ([100, 300, 200], 40, 34),
    "2.7.0": ([100, 310, 270], 42, 59),
    "2.9.0": ([100, 381, 290], 47, 65),
}
INPUT_VALUES = {4: 193, 6: 204, 7: 65534, 8: 206, 23: 47}
HOLDING_VALUES = {1: 3, 5: 190, 12: 0, 50: 19, 51: 1, 57: 0, 58: 1, 62: 45, 63: 50}


@pytest.mark.integration
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
@pytest.mark.parametrize("map_version", list(MAPS))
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
    lookup_registers, input_count, holding_count = MAPS[map_version]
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

    entities = {
        entry.entity_id: (entry.unique_id, state.state, dict(state.attributes))
        for entry in er.async_entries_for_config_entry(entity_registry, config_entry.entry_id)
        if (state := hass.states.get(entry.entity_id)) is not None
    }
    assert len(entities) == len(er.async_entries_for_config_entry(entity_registry, config_entry.entry_id))
    assert dict(sorted(entities.items())) == snapshot
