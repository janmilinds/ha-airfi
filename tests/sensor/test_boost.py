"""Test the boost end time sensor."""

from collections.abc import Callable, Coroutine
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.api.registers import BOOST_TIME
from custom_components.airfi_home.const import DOMAIN
from homeassistant.components.fan import ATTR_PERCENTAGE, DOMAIN as FAN_DOMAIN, SERVICE_SET_PERCENTAGE
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event

START = datetime(2026, 11, 27, 12, 0, 0, tzinfo=UTC)


def _end_entity_id(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(SENSOR_DOMAIN, DOMAIN, f"{entry.unique_id}_boost_end")
    assert entity_id is not None
    return entity_id


@pytest.mark.integration
async def test_boost_end_is_unknown_without_a_boost(
    hass: HomeAssistant,
    init_map_2_9_integration: MockConfigEntry,
) -> None:
    """With no boost running there is no end time."""
    assert hass.states.get(_end_entity_id(hass, init_map_2_9_integration)).state == STATE_UNKNOWN


@pytest.mark.integration
async def test_boost_end_stays_put_while_the_boost_counts_down(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    init_map_2_9_integration: MockConfigEntry,
    report_holding_register: Callable[[int, int], Coroutine[None, None, None]],
) -> None:
    """The end time is set when a boost starts and does not wander as the whole-minute countdown runs."""
    entry = init_map_2_9_integration
    entity_id = _end_entity_id(hass, entry)
    freezer.move_to(START)
    await report_holding_register(BOOST_TIME.address, 30)
    expected = (START + timedelta(minutes=30)).isoformat()
    assert hass.states.get(entity_id).state == expected

    freezer.tick(timedelta(seconds=15))
    await report_holding_register(BOOST_TIME.address, 29)
    assert hass.states.get(entity_id).state == expected

    freezer.tick(timedelta(seconds=50))
    await report_holding_register(BOOST_TIME.address, 29)
    assert hass.states.get(entity_id).state == expected


@pytest.mark.integration
async def test_boost_end_moves_when_the_boost_changes(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    init_map_2_9_integration: MockConfigEntry,
    report_holding_register: Callable[[int, int], Coroutine[None, None, None]],
) -> None:
    """A boost restarted with another time moves the end time, and a stopped boost clears it."""
    entry = init_map_2_9_integration
    entity_id = _end_entity_id(hass, entry)
    freezer.move_to(START)
    await report_holding_register(BOOST_TIME.address, 30)

    freezer.tick(timedelta(minutes=5))
    await report_holding_register(BOOST_TIME.address, 60)
    assert hass.states.get(entity_id).state == (START + timedelta(minutes=65)).isoformat()

    await report_holding_register(BOOST_TIME.address, 0)
    assert hass.states.get(entity_id).state == STATE_UNKNOWN


@pytest.mark.integration
async def test_boost_end_stays_put_when_another_register_is_written_long_after_a_poll(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    map_2_9_api: SimpleNamespace,
    init_map_2_9_integration: MockConfigEntry,
    report_holding_register: Callable[[int, int], Coroutine[None, None, None]],
    entity_id_of: Callable[[str, str], str],
) -> None:
    """With polling turned off, the remaining time can be minutes old when a write updates every entity."""
    entity_id = _end_entity_id(hass, init_map_2_9_integration)
    freezer.move_to(START)
    await report_holding_register(BOOST_TIME.address, 30)
    shown: list[str] = []

    @callback
    def _record(event: Event[EventStateChangedData]) -> None:
        new_state = event.data["new_state"]
        assert new_state is not None
        shown.append(new_state.state)

    async_track_state_change_event(hass, entity_id, _record)

    freezer.tick(timedelta(minutes=5))
    map_2_9_api.get_data.return_value["holding_registers"][BOOST_TIME.address - 1] = 25
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PERCENTAGE,
        {ATTR_ENTITY_ID: entity_id_of(FAN_DOMAIN, "fan"), ATTR_PERCENTAGE: 60},
        blocking=True,
    )
    await hass.async_block_till_done()

    assert shown == []
    assert hass.states.get(entity_id).state == (START + timedelta(minutes=30)).isoformat()


@pytest.mark.integration
async def test_boost_end_is_not_offered_before_register_map_2_8(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
) -> None:
    """A unit on register map 2.7 has no boost registers, so the sensor is not created."""
    registry = er.async_get(hass)
    assert registry.async_get_entity_id(SENSOR_DOMAIN, DOMAIN, f"{init_integration.unique_id}_boost_end") is None
