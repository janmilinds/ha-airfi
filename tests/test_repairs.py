"""Tests for the Airfi repairs module."""

from collections.abc import Callable
from types import SimpleNamespace
from unittest.mock import AsyncMock, call, patch

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.repairs import process_repair_fix_flow, start_repair_fix_flow
from pytest_homeassistant.typing import ClientSessionGenerator

from custom_components.airfi_home.api import AirfiApiClient
from custom_components.airfi_home.api.client import AirfiApiClientConnectionError, AirfiApiClientModbusError
from custom_components.airfi_home.const import (
    CONF_MODBUS_ID,
    CONF_SPEED,
    DOMAIN,
    ISSUE_DEVICE_UNREACHABLE,
    ISSUE_VENTILATION_FAULT,
    ISSUE_VENTILATION_STOPPED,
    UNEXPLAINED_STOP_ISSUE_SECONDS,
)
from custom_components.airfi_home.coordinator.ventilation import StopCause
from custom_components.airfi_home.repairs import DeviceUnreachableRepairFlow, async_create_fix_flow
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, issue_registry as ir
from homeassistant.setup import async_setup_component

SUPPORTED_UNIT_LOOKUP = [100, 310, 270]


@pytest.mark.unit
async def test_async_create_fix_flow_returns_device_unreachable_flow(hass, config_entry) -> None:
    """Test that a device_unreachable issue_id returns a DeviceUnreachableRepairFlow."""
    config_entry.add_to_hass(hass)
    issue_id = f"{ISSUE_DEVICE_UNREACHABLE}_{config_entry.entry_id}"

    flow = await async_create_fix_flow(hass, issue_id, None)

    assert isinstance(flow, DeviceUnreachableRepairFlow)


@pytest.mark.unit
async def test_async_create_fix_flow_raises_for_unknown_entry_id(hass) -> None:
    """Test that a device_unreachable issue with an unknown entry_id raises ValueError."""
    issue_id = f"{ISSUE_DEVICE_UNREACHABLE}_nonexistent_entry"

    with pytest.raises(ValueError, match="Unknown config entry in issue ID"):
        await async_create_fix_flow(hass, issue_id, None)


@pytest.mark.unit
async def test_async_create_fix_flow_raises_for_unknown_issue_id(hass) -> None:
    """Test that an unrecognised issue_id raises ValueError."""
    with pytest.raises(ValueError, match="Unknown issue ID"):
        await async_create_fix_flow(hass, "some_completely_unknown_issue", None)


async def _raise_issue(
    hass: HomeAssistant, entry: MockConfigEntry, issue: str, translation_key: str | None = None
) -> str:
    """Raise one of the entry's fixable issues and return its ID."""
    assert await async_setup_component(hass, "repairs", {})
    issue_id = f"{issue}_{entry.entry_id}"
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        is_fixable=True,
        severity=ir.IssueSeverity.WARNING,
        translation_key=translation_key or issue,
        translation_placeholders={"name": entry.data[CONF_NAME]},
    )
    return issue_id


async def _raise_unreachable_issue(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    """Raise the unreachable-device issue for an entry and return its ID."""
    return await _raise_issue(hass, entry, ISSUE_DEVICE_UNREACHABLE)


@pytest.fixture
async def repair_issue(hass: HomeAssistant, init_integration: MockConfigEntry) -> str:
    """Raise the unreachable-device issue for the loaded entry and return its ID."""
    return await _raise_unreachable_issue(hass, init_integration)


@pytest.mark.integration
async def test_repair_form_opens_without_an_error(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    init_integration: MockConfigEntry,
    repair_issue: str,
) -> None:
    """Opening the repair shows the address form with the current address and no error yet."""
    result = await start_repair_fix_flow(await hass_client(), DOMAIN, repair_issue)

    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "init"
    assert result["errors"] == {}
    assert result["data_schema"][0]["default"] == init_integration.data[CONF_HOST]


@pytest.mark.integration
async def test_repair_saves_the_new_address_and_reloads(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
    repair_issue: str,
) -> None:
    """A reachable new address no unit was heard from is stored once confirmed; the issue goes away, one setup."""
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, repair_issue)
    setups_before = mock_api.get_lookup_registers.await_count

    with patch.object(AirfiApiClient, "async_get_lookup_registers", AsyncMock(return_value=SUPPORTED_UNIT_LOOKUP)):
        result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_HOST: " 10.0.0.1 "})
    assert result["step_id"] == "unverified"
    assert result["description_placeholders"] == {"host": "10.0.0.1", "name": "Airfi Model 60 L"}
    result = await process_repair_fix_flow(client, flow["flow_id"], {})
    await hass.async_block_till_done()

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert init_integration.data[CONF_HOST] == "10.0.0.1"
    assert issue_registry.async_get_issue(DOMAIN, repair_issue) is None
    assert init_integration.state is ConfigEntryState.LOADED
    assert mock_api.get_lookup_registers.await_count == setups_before + 1


@pytest.mark.integration
@pytest.mark.usefixtures("mock_api")
async def test_repair_names_the_device_as_the_user_renamed_it(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    device_registry: dr.DeviceRegistry,
    init_integration: MockConfigEntry,
    repair_issue: str,
) -> None:
    """A name given on the device page is the one the repair shows, not the one the unit was added with."""
    device = device_registry.async_get_device_by_identifier((DOMAIN, "12345678"), init_integration.entry_id)
    assert device is not None
    device_registry.async_update_device(device.id, name_by_user="Upstairs")
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, repair_issue)

    with patch.object(AirfiApiClient, "async_get_lookup_registers", AsyncMock(return_value=SUPPORTED_UNIT_LOOKUP)):
        result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_HOST: "10.0.0.1"})

    assert result["description_placeholders"] == {"host": "10.0.0.1", "name": "Upstairs"}


@pytest.mark.integration
@pytest.mark.parametrize(
    ("error", "expected"),
    [
        pytest.param(AirfiApiClientConnectionError("timeout"), "cannot_connect", id="unreachable"),
        pytest.param(AirfiApiClientModbusError("read failed"), "cannot_retrieve_data", id="no-data"),
    ],
)
async def test_repair_keeps_the_address_when_the_new_one_fails(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    issue_registry: ir.IssueRegistry,
    init_integration: MockConfigEntry,
    repair_issue: str,
    error: Exception,
    expected: str,
) -> None:
    """A new address that does not answer shows why, and nothing is stored."""
    original_host = init_integration.data[CONF_HOST]
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, repair_issue)

    with patch.object(AirfiApiClient, "async_get_lookup_registers", AsyncMock(side_effect=error)):
        result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_HOST: "10.0.0.1"})

    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": expected}
    assert init_integration.data[CONF_HOST] == original_host
    assert issue_registry.async_get_issue(DOMAIN, repair_issue) is not None


@pytest.mark.integration
async def test_repair_sets_up_an_entry_that_is_retrying(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
) -> None:
    """An entry waiting to retry setup loads at once with the new address."""
    mock_api.get_data.side_effect = AirfiApiClientModbusError("illegal")
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_RETRY
    issue_id = await _raise_unreachable_issue(hass, config_entry)
    mock_api.get_data.side_effect = None
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, issue_id)

    with patch.object(AirfiApiClient, "async_get_lookup_registers", AsyncMock(return_value=SUPPORTED_UNIT_LOOKUP)):
        await process_repair_fix_flow(client, flow["flow_id"], {CONF_HOST: "10.0.0.1"})
    await process_repair_fix_flow(client, flow["flow_id"], {})
    await hass.async_block_till_done()

    assert config_entry.state is ConfigEntryState.LOADED


@pytest.mark.integration
@pytest.mark.parametrize(
    ("serial", "stored", "errors"),
    [
        pytest.param(12345678, True, None, id="same-unit"),
        pytest.param(67890, False, {"base": "wrong_device"}, id="other-unit"),
    ],
)
async def test_repair_checks_which_unit_announced_from_the_address(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    announce: Callable[..., None],
    init_integration: MockConfigEntry,
    serial: int,
    stored: bool,
    errors: dict[str, str] | None,
) -> None:
    """The unit's own address is stored at once; one another unit announced from is refused."""
    announce("10.0.0.1", serial)
    await hass.async_block_till_done()
    repair_issue = await _raise_unreachable_issue(hass, init_integration)
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, repair_issue)

    with patch.object(AirfiApiClient, "async_get_lookup_registers", AsyncMock(return_value=SUPPORTED_UNIT_LOOKUP)):
        result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_HOST: "10.0.0.1"})
    await hass.async_block_till_done()

    assert result.get("errors") == errors
    assert (init_integration.data[CONF_HOST] == "10.0.0.1") is stored


@pytest.mark.integration
async def test_repair_asks_for_the_modbus_id_when_the_unit_stops_answering_to_it(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    modbus_unit: SimpleNamespace,
    config_entry: MockConfigEntry,
) -> None:
    """A unit whose ID was changed is asked for its new ID, which is stored with the address once it answers."""
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    modbus_unit.modbus_id = 5
    repair_issue = await _raise_unreachable_issue(hass, config_entry)
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, repair_issue)

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_HOST: "192.168.1.10"})
    assert result["step_id"] == "modbus_id"
    assert result["errors"] == {}
    assert result["description_placeholders"] == {"host": "192.168.1.10", "name": "Airfi Model 60 L"}
    assert result["data_schema"][0]["default"] == 1

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_MODBUS_ID: 6})
    assert result["step_id"] == "modbus_id"
    assert result["errors"] == {"base": "no_response"}

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_MODBUS_ID: 5})
    assert result["step_id"] == "unverified"
    result = await process_repair_fix_flow(client, flow["flow_id"], {})
    await hass.async_block_till_done()

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert config_entry.data[CONF_MODBUS_ID] == 5
    assert config_entry.state is ConfigEntryState.LOADED
    assert modbus_unit.connection.read_holding_registers.call_args.kwargs["device_id"] == 5


@pytest.fixture
async def stopped_issue(hass: HomeAssistant, mock_api: SimpleNamespace, init_integration: MockConfigEntry) -> str:
    """Raise the stopped-ventilation issue for the loaded entry, whose unit is at speed 0, and return its ID."""
    return await _raise_issue(hass, init_integration, ISSUE_VENTILATION_STOPPED)


@pytest.mark.integration
@pytest.mark.parametrize(
    "forced_control",
    [
        pytest.param(0, id="speed 0"),
        pytest.param(2, id="away mode"),
    ],
)
async def test_stopped_repair_starts_the_fans_at_the_chosen_speed(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
    stopped_issue: str,
    forced_control: int,
) -> None:
    """The repair offers speed 3, writes no release of an emergency stop, and closes the issue."""
    mock_api.get_data.return_value["holding_registers"][2 - 1] = forced_control
    await init_integration.runtime_data.coordinator.async_refresh()
    polls_before = mock_api.get_data.await_count
    client = await hass_client()

    flow = await start_repair_fix_flow(client, DOMAIN, stopped_issue)
    assert flow["step_id"] == "init"
    assert flow["errors"] == {}
    assert flow["data_schema"][0]["default"] == 3

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_SPEED: 2})
    await hass.async_block_till_done()

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert mock_api.write_holding_register.await_args_list == [call(12, 0), call(1, 2)]
    assert mock_api.get_data.await_count > polls_before
    assert issue_registry.async_get_issue(DOMAIN, stopped_issue) is None


@pytest.mark.integration
async def test_stopped_repair_stays_open_when_the_unit_does_not_take_the_speed(
    hass_client: ClientSessionGenerator,
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    stopped_issue: str,
) -> None:
    """A failed write shows an error, keeps the chosen speed in the form and leaves the issue open."""
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, stopped_issue)
    mock_api.write_holding_register.side_effect = AirfiApiClientConnectionError("timeout")

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_SPEED: 5})

    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "start_failed"}
    assert result["data_schema"][0]["default"] == 5
    assert issue_registry.async_get_issue(DOMAIN, stopped_issue) is not None


@pytest.mark.integration
async def test_stopped_repair_writes_nothing_while_the_entry_is_not_loaded(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
    stopped_issue: str,
) -> None:
    """An entry that waits for the unit to respond has nothing to write through."""
    await hass.config_entries.async_unload(init_integration.entry_id)
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, stopped_issue)

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_SPEED: 3})

    assert result["errors"] == {"base": "start_failed"}
    mock_api.write_holding_register.assert_not_awaited()


@pytest.fixture
async def emergency_stop_issue(
    hass: HomeAssistant,
    monkeypatch: pytest.MonkeyPatch,
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
) -> str:
    """Raise the emergency stop issue for the loaded entry, whose unit reports the stop, and return its ID."""
    monkeypatch.setattr("custom_components.airfi_home.repairs.RELEASE_CHECK_DELAY_SECONDS", 0)
    emergency_stop(on=True)
    await init_integration.runtime_data.coordinator.async_refresh()
    return await _raise_issue(
        hass, init_integration, ISSUE_VENTILATION_FAULT, f"{ISSUE_VENTILATION_FAULT}_emergency_stop"
    )


@pytest.mark.integration
async def test_emergency_stop_repair_releases_the_stop_and_starts_the_fans(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    emergency_stop: Callable[..., None],
    emergency_stop_issue: str,
) -> None:
    """The release goes first, then the end of away mode and the speed."""

    async def write(address: int, value: int) -> None:
        if (address, value) == (2, 0):
            emergency_stop(on=False)

    mock_api.write_holding_register.side_effect = write
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, emergency_stop_issue)
    assert flow["step_id"] == "init"
    assert flow["errors"] == {}

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_SPEED: 2})
    await hass.async_block_till_done()

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert mock_api.write_holding_register.await_args_list == [call(2, 0), call(12, 0), call(1, 2)]
    assert issue_registry.async_get_issue(DOMAIN, emergency_stop_issue) is None


@pytest.mark.integration
async def test_emergency_stop_repair_shows_that_the_stop_circuit_holds_the_stop(
    hass_client: ClientSessionGenerator,
    issue_registry: ir.IssueRegistry,
    emergency_stop_issue: str,
) -> None:
    """The unit accepts the release and turns the stop on again, so an accepted write alone is no success."""
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, emergency_stop_issue)

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_SPEED: 4})

    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "stop_held"}
    assert result["data_schema"][0]["default"] == 4
    assert issue_registry.async_get_issue(DOMAIN, emergency_stop_issue) is not None


@pytest.mark.integration
async def test_emergency_stop_repair_stays_open_when_the_unit_does_not_take_the_release(
    hass_client: ClientSessionGenerator,
    mock_api: SimpleNamespace,
    emergency_stop_issue: str,
) -> None:
    """A release the unit did not receive is a failed start, and no speed is written after it."""
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, emergency_stop_issue)
    mock_api.write_holding_register.side_effect = AirfiApiClientConnectionError("timeout")

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_SPEED: 3})

    assert result["errors"] == {"base": "start_failed"}
    assert mock_api.write_holding_register.await_args_list == [call(2, 0)]


@pytest.mark.integration
@pytest.mark.parametrize("alarm", [pytest.param(39, id="fire risk alarm"), pytest.param(18, id="freeze protection")])
async def test_emergency_stop_repair_does_not_release_a_stop_an_alarm_has_taken_over(
    hass_client: ClientSessionGenerator,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
    emergency_stop_issue: str,
    alarm: int,
) -> None:
    """An alarm that comes on while the form is open keeps its stop, also once only the unit's stop flag is left."""
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, emergency_stop_issue)
    mock_api.get_data.return_value["holding_registers"][27 - 1] = 1
    inputs = mock_api.get_data.return_value["input_registers"]
    for on in (1, 0):
        inputs[alarm - 1] = on
        await init_integration.runtime_data.coordinator.async_refresh()

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_SPEED: 3})

    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "alarm_active"}
    mock_api.write_holding_register.assert_not_awaited()


@pytest.mark.integration
async def test_emergency_stop_repair_looks_for_an_alarm_before_the_release(
    hass_client: ClientSessionGenerator,
    mock_api: SimpleNamespace,
    emergency_stop_issue: str,
) -> None:
    """An alarm that came on after the last poll is found before anything is written."""
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, emergency_stop_issue)
    mock_api.get_data.return_value["input_registers"][39 - 1] = 1

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_SPEED: 3})

    assert result["errors"] == {"base": "alarm_active"}
    mock_api.write_holding_register.assert_not_awaited()


@pytest.mark.integration
async def test_emergency_stop_repair_names_an_alarm_that_comes_on_during_the_release(
    hass_client: ClientSessionGenerator,
    mock_api: SimpleNamespace,
    emergency_stop: Callable[..., None],
    emergency_stop_issue: str,
) -> None:
    """The freeze protection can stop the fans without the emergency stop, which is no successful start either."""

    async def write(address: int, value: int) -> None:
        if (address, value) == (2, 0):
            emergency_stop(on=False)
            mock_api.get_data.return_value["input_registers"][18 - 1] = 1

    mock_api.write_holding_register.side_effect = write
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, emergency_stop_issue)

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_SPEED: 3})

    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "alarm_after_release"}


@pytest.mark.integration
async def test_emergency_stop_repair_succeeds_after_a_freeze_that_has_ended(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    freezer: FrozenDateTimeFactory,
    mock_api: SimpleNamespace,
    emergency_stop: Callable[..., None],
    init_integration: MockConfigEntry,
    emergency_stop_issue: str,
) -> None:
    """The freeze protection stays a known cause for ten minutes, but it no longer keeps the fans stopped."""
    coordinator = init_integration.runtime_data.coordinator
    inputs = mock_api.get_data.return_value["input_registers"]
    half = UNEXPLAINED_STOP_ISSUE_SECONDS / 2
    for on, seconds in ((1, half), (1, half), (1, 10), (0, 10), (0, 0)):
        inputs[18 - 1] = on
        await coordinator.async_refresh()
        freezer.tick(seconds)

    async def write(address: int, value: int) -> None:
        if (address, value) == (2, 0):
            emergency_stop(on=False)

    mock_api.write_holding_register.side_effect = write
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, emergency_stop_issue)

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_SPEED: 3})

    assert result["type"] == FlowResultType.CREATE_ENTRY
    await coordinator.async_refresh()
    issue = ir.async_get(hass).async_get_issue(DOMAIN, emergency_stop_issue)
    assert issue is not None
    assert issue.data is not None
    assert issue.data["cause"] == StopCause.FREEZING_RISK


@pytest.mark.integration
async def test_emergency_stop_repair_writes_nothing_without_a_poll_that_rules_an_alarm_out(
    hass_client: ClientSessionGenerator,
    mock_api: SimpleNamespace,
    emergency_stop_issue: str,
) -> None:
    """A unit that does not respond to the poll before the release gets no command."""
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, emergency_stop_issue)
    mock_api.get_data.side_effect = AirfiApiClientConnectionError("lost")

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_SPEED: 3})

    assert result["errors"] == {"base": "start_failed"}
    mock_api.write_holding_register.assert_not_awaited()


@pytest.mark.integration
async def test_emergency_stop_repair_writes_nothing_while_the_entry_is_not_loaded(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
    emergency_stop_issue: str,
) -> None:
    """An entry that waits for the unit to respond has nothing to release the stop through."""
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, emergency_stop_issue)
    await hass.config_entries.async_unload(init_integration.entry_id)

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_SPEED: 3})

    assert result["errors"] == {"base": "start_failed"}
    mock_api.write_holding_register.assert_not_awaited()


@pytest.mark.integration
async def test_emergency_stop_repair_does_not_succeed_without_a_poll_that_shows_the_release(
    hass_client: ClientSessionGenerator,
    issue_registry: ir.IssueRegistry,
    mock_api: SimpleNamespace,
    emergency_stop_issue: str,
) -> None:
    """The unit takes every write, but the poll that would show whether the stop came back fails."""

    async def write(address: int, _value: int) -> None:
        if address == 1:
            mock_api.get_data.side_effect = AirfiApiClientConnectionError("lost")

    mock_api.write_holding_register.side_effect = write
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, emergency_stop_issue)

    result = await process_repair_fix_flow(client, flow["flow_id"], {CONF_SPEED: 3})

    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "start_failed"}
    assert issue_registry.async_get_issue(DOMAIN, emergency_stop_issue) is not None
