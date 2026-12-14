"""Test which entities the filter change reminder brings, and when they are enabled."""

from collections.abc import Callable, Coroutine
from types import SimpleNamespace

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.utils.filter import HOLDING_REGISTER_FILTER_INTERVAL, HOLDING_REGISTER_FILTER_REMINDER
from homeassistant.const import STATE_OFF, STATE_ON, EntityCategory, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

INTEGRATION = er.RegistryEntryDisabler.INTEGRATION
USER = er.RegistryEntryDisabler.USER


def _entities(entity_registry: er.EntityRegistry, entry: MockConfigEntry) -> list[er.RegistryEntry]:
    """Return the registry entries of the reminder and of its reset button."""
    return [
        entity_registry.entities[entity_registry.async_get_entity_id(platform, DOMAIN, f"{entry.unique_id}_{key}")]
        for platform, key in (
            (Platform.BINARY_SENSOR, "filter_change_due"),
            (Platform.BUTTON, "reset_filter_reminder"),
        )
    ]


def _disabled_by(entity_registry: er.EntityRegistry, entry: MockConfigEntry) -> list[er.RegistryEntryDisabler | None]:
    return [entity.disabled_by for entity in _entities(entity_registry, entry)]


@pytest.mark.integration
@pytest.mark.parametrize(("interval", "disabled_by"), [(0, INTEGRATION), (1, None), (6, None)])
async def test_entities_are_enabled_when_the_unit_reminds(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    interval: int,
    disabled_by: er.RegistryEntryDisabler | None,
) -> None:
    """A unit added with the reminder off gets its entities disabled, one with an interval gets them enabled."""
    mock_api.get_data.return_value["holding_registers"][HOLDING_REGISTER_FILTER_INTERVAL - 1] = interval
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert _disabled_by(entity_registry, config_entry) == [disabled_by, disabled_by]


@pytest.mark.integration
async def test_turning_the_reminder_on_enables_the_entities(
    entity_registry: er.EntityRegistry,
    init_map_2_9_integration: MockConfigEntry,
    report_holding_register: Callable[[int, int], Coroutine[None, None, None]],
) -> None:
    """An interval set later, also on the unit itself, enables the entities, and turning it off leaves them."""
    assert _disabled_by(entity_registry, init_map_2_9_integration) == [INTEGRATION, INTEGRATION]

    await report_holding_register(HOLDING_REGISTER_FILTER_INTERVAL, 2)
    assert _disabled_by(entity_registry, init_map_2_9_integration) == [None, None]

    await report_holding_register(HOLDING_REGISTER_FILTER_INTERVAL, 0)
    assert _disabled_by(entity_registry, init_map_2_9_integration) == [None, None]


@pytest.mark.integration
async def test_entities_a_user_disabled_stay_disabled(
    entity_registry: er.EntityRegistry,
    init_map_2_9_integration: MockConfigEntry,
    report_holding_register: Callable[[int, int], Coroutine[None, None, None]],
) -> None:
    """Turning the reminder on does not override a user who disabled its entities."""
    for entity in _entities(entity_registry, init_map_2_9_integration):
        entity_registry.async_update_entity(entity.entity_id, disabled_by=USER)

    await report_holding_register(HOLDING_REGISTER_FILTER_INTERVAL, 2)

    assert _disabled_by(entity_registry, init_map_2_9_integration) == [USER, USER]


@pytest.mark.integration
async def test_entities_stay_disabled_when_new_entities_are_turned_off(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    init_map_2_9_integration: MockConfigEntry,
    report_holding_register: Callable[[int, int], Coroutine[None, None, None]],
) -> None:
    """Turning the reminder on does not override a user who keeps the unit's new entities disabled."""
    hass.config_entries.async_update_entry(init_map_2_9_integration, pref_disable_new_entities=True)

    await report_holding_register(HOLDING_REGISTER_FILTER_INTERVAL, 2)

    assert _disabled_by(entity_registry, init_map_2_9_integration) == [INTEGRATION, INTEGRATION]


@pytest.mark.integration
@pytest.mark.parametrize(("raw", "expected"), [(0, STATE_OFF), (1, STATE_ON)])
async def test_interval_set_while_home_assistant_was_down(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
    raw: int,
    expected: str,
) -> None:
    """The entities are enabled as soon as the integration loads again, and the reminder shows its register."""
    assert await hass.config_entries.async_unload(init_integration.entry_id)
    registers = mock_api.get_data.return_value["holding_registers"]
    registers[HOLDING_REGISTER_FILTER_INTERVAL - 1] = 2
    registers[HOLDING_REGISTER_FILTER_REMINDER - 1] = raw

    assert await hass.config_entries.async_setup(init_integration.entry_id)
    await hass.async_block_till_done()

    assert _disabled_by(entity_registry, init_integration) == [None, None]
    reminder = _entities(entity_registry, init_integration)[0]
    assert reminder.entity_category is EntityCategory.DIAGNOSTIC
    state = hass.states.get(reminder.entity_id)
    assert state is not None
    assert state.state == expected
