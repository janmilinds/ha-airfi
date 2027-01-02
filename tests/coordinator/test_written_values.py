"""Test that every writable entity shows the value it wrote until a poll that started after the write reports it."""

import asyncio
from collections.abc import Callable, Coroutine
import copy
from types import SimpleNamespace
from typing import Any

import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from homeassistant.components.fan import ATTR_PERCENTAGE, DOMAIN as FAN_DOMAIN, SERVICE_SET_PERCENTAGE
from homeassistant.components.number import ATTR_VALUE, DOMAIN as NUMBER_DOMAIN, SERVICE_SET_VALUE
from homeassistant.components.select import ATTR_OPTION, DOMAIN as SELECT_DOMAIN, SERVICE_SELECT_OPTION
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, SERVICE_TURN_OFF, SERVICE_TURN_ON, STATE_OFF, STATE_ON, STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event

type Poll = Callable[[], Coroutine[None, None, None]]
type SetUp = Callable[[dict[int, int]], Coroutine[None, None, None]]

WRITES = [
    pytest.param(
        SWITCH_DOMAIN, "boosted_cooling", 51, 0, SERVICE_TURN_ON, {}, STATE_OFF, STATE_ON, 0, STATE_OFF, id="switch"
    ),
    pytest.param(
        SELECT_DOMAIN,
        "boost_timer",
        62,
        0,
        SERVICE_SELECT_OPTION,
        {ATTR_OPTION: "90"},
        "0",
        "90",
        60,
        "60",
        id="select",
    ),
    pytest.param(
        NUMBER_DOMAIN,
        "supply_air_minimum_temperature_setting",
        50,
        14,
        SERVICE_SET_VALUE,
        {ATTR_VALUE: 20},
        "14",
        "20",
        18,
        "18",
        id="number",
    ),
]


@pytest.fixture
def api(map_2_9_api: SimpleNamespace, writes_reach_unit: None) -> SimpleNamespace:
    """Return the patched unit on register map 2.9, which has the boost, storing each write."""
    return map_2_9_api


def _state(hass: HomeAssistant, entity_id: str) -> str:
    """Return the state the entity shows."""
    state = hass.states.get(entity_id)
    assert state is not None
    return state.state


def _record_states(hass: HomeAssistant, entity_id: str) -> list[str]:
    """Return a list that collects every state the entity shows from now on."""
    shown: list[str] = []

    @callback
    def _record(event: Event[EventStateChangedData]) -> None:
        new_state = event.data["new_state"]
        assert new_state is not None
        shown.append(new_state.state)

    async_track_state_change_event(hass, entity_id, _record)
    return shown


def _start_poll_that_reads_now(
    hass: HomeAssistant, api: SimpleNamespace, entry: MockConfigEntry
) -> tuple[asyncio.Event, asyncio.Task[None]]:
    """Start a poll that has read the unit already, and let it end once the returned event is set."""
    read = copy.deepcopy(api.get_data.return_value)
    release = asyncio.Event()

    async def _finish_later() -> dict[str, Any]:
        api.get_data.side_effect = None
        await release.wait()
        return read

    api.get_data.side_effect = _finish_later
    return release, hass.async_create_task(entry.runtime_data.coordinator.async_refresh())


@pytest.mark.integration
@pytest.mark.parametrize(
    ("domain", "key", "address", "raw", "service", "data", "before", "after", "reported", "shown_reported"), WRITES
)
async def test_poll_that_read_the_unit_before_a_write_does_not_undo_it(
    hass: HomeAssistant,
    api: SimpleNamespace,
    config_entry: MockConfigEntry,
    set_up_with_holding_registers: SetUp,
    poll_unit: Poll,
    entity_id_of: Callable[[str, str], str],
    domain: str,
    key: str,
    address: int,
    raw: int,
    service: str,
    data: dict[str, Any],
    before: str,
    after: str,
    reported: int,
    shown_reported: str,
) -> None:
    """The old value never shows again after a write, and the first poll after it shows what the unit reports."""
    await set_up_with_holding_registers({address: raw})
    entity_id = entity_id_of(domain, key)
    assert _state(hass, entity_id) == before
    shown = _record_states(hass, entity_id)
    release, stale_poll = _start_poll_that_reads_now(hass, api, config_entry)

    await hass.services.async_call(domain, service, {ATTR_ENTITY_ID: entity_id, **data}, blocking=True)
    release.set()
    await stale_poll
    await hass.async_block_till_done()
    assert shown == [after]

    api.get_data.return_value["holding_registers"][address - 1] = reported
    await poll_unit()
    assert shown == [after, shown_reported]


@pytest.mark.integration
async def test_writes_within_the_refresh_cooldown_all_show_at_once(
    hass: HomeAssistant,
    api: SimpleNamespace,
    set_up_with_holding_registers: SetUp,
    entity_id_of: Callable[[str, str], str],
) -> None:
    """Home Assistant delays the second read by its refresh cooldown, and the second value shows without it."""
    await set_up_with_holding_registers({47: 22, 50: 14})
    minimum = entity_id_of(NUMBER_DOMAIN, "supply_air_minimum_temperature_setting")
    threshold = entity_id_of(NUMBER_DOMAIN, "bypass_extract_air_threshold")
    reads = api.get_data.await_count

    for entity_id, value in ((minimum, 20), (threshold, 25)):
        await hass.services.async_call(
            NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_ENTITY_ID: entity_id, ATTR_VALUE: value}, blocking=True
        )

    assert api.get_data.await_count == reads + 1
    assert (_state(hass, minimum), _state(hass, threshold)) == ("20", "25")


@pytest.mark.integration
async def test_poll_between_two_writes_keeps_only_the_later_one(
    hass: HomeAssistant,
    api: SimpleNamespace,
    config_entry: MockConfigEntry,
    set_up_with_holding_registers: SetUp,
    entity_id_of: Callable[[str, str], str],
) -> None:
    """A poll that started between two writes shows what the unit made of the first, and the second as written."""
    await set_up_with_holding_registers({47: 22, 50: 14})
    minimum = entity_id_of(NUMBER_DOMAIN, "supply_air_minimum_temperature_setting")
    threshold = entity_id_of(NUMBER_DOMAIN, "bypass_extract_air_threshold")
    fan = entity_id_of(FAN_DOMAIN, "fan")
    # The fan's command starts the refresh cooldown, so that no read follows the numbers' writes.
    await hass.services.async_call(
        FAN_DOMAIN, SERVICE_SET_PERCENTAGE, {ATTR_ENTITY_ID: fan, ATTR_PERCENTAGE: 60}, blocking=True
    )

    await hass.services.async_call(
        NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_ENTITY_ID: minimum, ATTR_VALUE: 20}, blocking=True
    )
    api.get_data.return_value["holding_registers"][49] = 18
    release, poll = _start_poll_that_reads_now(hass, api, config_entry)
    await hass.services.async_call(
        NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_ENTITY_ID: threshold, ATTR_VALUE: 25}, blocking=True
    )
    release.set()
    await poll

    assert (_state(hass, minimum), _state(hass, threshold)) == ("18", "25")


@pytest.mark.integration
async def test_boost_end_follows_the_boost_time_as_soon_as_it_is_written(
    hass: HomeAssistant,
    api: SimpleNamespace,
    config_entry: MockConfigEntry,
    set_up_with_holding_registers: SetUp,
    entity_id_of: Callable[[str, str], str],
) -> None:
    """Every entity that reads the register shows the written value, not only the one that wrote it."""
    await set_up_with_holding_registers({62: 0})
    boost_end = entity_id_of(SENSOR_DOMAIN, "boost_end")
    assert _state(hass, boost_end) == STATE_UNKNOWN
    release, stale_poll = _start_poll_that_reads_now(hass, api, config_entry)

    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {ATTR_ENTITY_ID: entity_id_of(SELECT_DOMAIN, "boost_timer"), ATTR_OPTION: "30"},
        blocking=True,
    )
    shown_before_the_poll_ended = _state(hass, boost_end)
    release.set()
    await stale_poll

    assert shown_before_the_poll_ended != STATE_UNKNOWN


@pytest.mark.integration
@pytest.mark.parametrize(
    ("domain", "key", "service", "data", "shown_by"),
    [
        pytest.param(
            FAN_DOMAIN, "fan", SERVICE_SET_PERCENTAGE, {ATTR_PERCENTAGE: 100}, [(FAN_DOMAIN, "fan")], id="speed"
        ),
        pytest.param(FAN_DOMAIN, "fan", SERVICE_TURN_OFF, {}, [(FAN_DOMAIN, "fan")], id="away"),
        pytest.param(
            SELECT_DOMAIN,
            "boost_timer",
            SERVICE_SELECT_OPTION,
            {ATTR_OPTION: "30"},
            [(SELECT_DOMAIN, "boost_timer"), (SENSOR_DOMAIN, "boost_end")],
            id="boost",
        ),
    ],
)
async def test_frontend_gets_the_written_value_before_the_result_of_the_action(
    hass: HomeAssistant,
    api: SimpleNamespace,
    hass_ws_client: WebSocketGenerator,
    set_up_with_holding_registers: SetUp,
    entity_id_of: Callable[[str, str], str],
    domain: str,
    key: str,
    service: str,
    data: dict[str, Any],
    shown_by: list[tuple[str, str]],
) -> None:
    """The panel card shows a chosen value only until its action finishes, so the entities must have it by then."""
    await set_up_with_holding_registers({1: 3, 12: 0, 50: 14, 62: 0})
    # Starts the refresh cooldown, so that no read follows the action under test and shows the value in its place.
    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: entity_id_of(NUMBER_DOMAIN, "supply_air_minimum_temperature_setting"), ATTR_VALUE: 20},
        blocking=True,
    )
    client = await hass_ws_client(hass)
    entity_ids = {entity_id_of(*entity) for entity in shown_by}
    await client.send_json_auto_id({"type": "subscribe_entities", "entity_ids": sorted(entity_ids)})
    assert (await client.receive_json())["success"]
    assert (await client.receive_json())["event"]["a"].keys() == entity_ids

    await client.send_json_auto_id(
        {
            "type": "call_service",
            "domain": domain,
            "service": service,
            "service_data": {ATTR_ENTITY_ID: entity_id_of(domain, key), **data},
        }
    )
    changed: set[str] = set()
    while (message := await client.receive_json())["type"] == "event":
        changed |= message["event"]["c"].keys()

    assert message["success"]
    assert changed == entity_ids
