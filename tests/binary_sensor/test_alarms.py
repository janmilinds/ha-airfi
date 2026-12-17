"""Test the fault, alarm and error code binary sensors."""

from types import SimpleNamespace

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.binary_sensor.alarms import ERROR_CODES, WATER_COIL_ERROR_CODES
from custom_components.airfi_home.const import CONF_MODEL_NAME, DOMAIN
from homeassistant.const import STATE_OFF, STATE_ON, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

FREEZE_PROTECTION_ALARMS = ("freezing_risk_alarm", "error_e5")


async def _set_up(
    hass: HomeAssistant, mock_api: SimpleNamespace, config_entry: MockConfigEntry, input_values: dict[int, int]
) -> None:
    registers = mock_api.get_data.return_value["input_registers"]
    for address, value in input_values.items():
        registers[address - 1] = value
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()


def _entity_id(entity_registry: er.EntityRegistry, entry: MockConfigEntry, key: str) -> str | None:
    return entity_registry.async_get_entity_id("binary_sensor", DOMAIN, f"{entry.unique_id}_{key}")


def _state(hass: HomeAssistant, entity_registry: er.EntityRegistry, entry: MockConfigEntry, key: str) -> str | None:
    entity_id = _entity_id(entity_registry, entry, key)
    if entity_id is None:
        return None
    state = hass.states.get(entity_id)
    assert state is not None
    return state.state


@pytest.mark.integration
@pytest.mark.parametrize(
    ("error_register", "active"),
    [
        pytest.param(0, set(), id="none"),
        pytest.param(6, {1, 2}, id="E1 and E2"),
        pytest.param(10, {1, 3}, id="E1 and E3"),
        pytest.param(1024, {10}, id="E10"),
        pytest.param(2048 + 512 + 16, {4}, id="E9 and unknown bits ignored"),
    ],
)
async def test_error_codes_follow_their_bits(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    error_register: int,
    active: set[int],
) -> None:
    """Each error code is on exactly while its bit of 3x32 is set, and an unpublished higher bit breaks nothing."""
    await _set_up(hass, mock_api, config_entry, {32: error_register})

    for code in sorted(set(ERROR_CODES) - WATER_COIL_ERROR_CODES):
        expected = STATE_ON if code in active else STATE_OFF
        assert _state(hass, entity_registry, config_entry, f"error_e{code}") == expected


@pytest.mark.integration
@pytest.mark.parametrize(
    ("address", "key"),
    [(17, "emergency_stop"), (19, "fan_fault"), (32, "error_e0"), (39, "fire_risk_alarm")],
)
@pytest.mark.parametrize(("raw", "expected"), [(0, STATE_OFF), (1, STATE_ON)])
async def test_alarm_follows_its_register(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    address: int,
    key: str,
    raw: int,
    expected: str,
) -> None:
    """The alarms are diagnostic, enabled by default and show their register's 0/1 state."""
    await _set_up(hass, mock_api, config_entry, {address: raw})

    assert _state(hass, entity_registry, config_entry, key) == expected
    registry_entry = entity_registry.async_get(_entity_id(entity_registry, config_entry, key) or "")
    assert registry_entry is not None
    assert registry_entry.entity_category is EntityCategory.DIAGNOSTIC
    assert registry_entry.disabled_by is None


def _entry_for_model(config_entry: MockConfigEntry, model: dict[str, str]) -> MockConfigEntry:
    data = {key: value for key, value in config_entry.data.items() if key != CONF_MODEL_NAME}
    return MockConfigEntry(
        domain=DOMAIN,
        data=data | model,
        unique_id=config_entry.unique_id,
        title=config_entry.title,
        minor_version=config_entry.minor_version,
    )


@pytest.mark.integration
@pytest.mark.parametrize(
    ("model", "disabled_by"),
    [
        pytest.param({CONF_MODEL_NAME: "Model 250 L Water"}, None, id="water coil"),
        pytest.param({CONF_MODEL_NAME: "Model 250 L Electric"}, er.RegistryEntryDisabler.INTEGRATION, id="electric"),
        pytest.param({}, er.RegistryEntryDisabler.INTEGRATION, id="model unknown"),
    ],
)
async def test_freeze_protection_alarms_disabled_without_water_coil(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    model: dict[str, str],
    disabled_by: er.RegistryEntryDisabler | None,
) -> None:
    """The freezing risk alarm and E5 exist on every model, enabled by default only on one with a water coil."""
    entry = _entry_for_model(config_entry, model)

    await _set_up(hass, mock_api, entry, {18: 1, 32: 32})

    for key in FREEZE_PROTECTION_ALARMS:
        registry_entry = entity_registry.async_get(_entity_id(entity_registry, entry, key) or "")
        assert registry_entry is not None
        assert registry_entry.entity_category is EntityCategory.DIAGNOSTIC
        assert registry_entry.disabled_by is disabled_by


@pytest.mark.integration
async def test_freeze_protection_alarms_follow_their_registers_on_a_water_coil_model(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
) -> None:
    """On a water coil model, the freezing risk alarm follows 3x18 and E5 its bit of the error register."""
    entry = _entry_for_model(config_entry, {CONF_MODEL_NAME: "Model 250 L Water"})

    await _set_up(hass, mock_api, entry, {18: 1, 32: 32})

    for key in FREEZE_PROTECTION_ALARMS:
        assert _state(hass, entity_registry, entry, key) == STATE_ON
