"""Test the airfi coordinator."""

import asyncio
from collections.abc import Callable, Coroutine
import contextlib
from datetime import timedelta
from itertools import pairwise
import math
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.airfi_home.api.client import (
    AirfiApiClientConnectionError,
    AirfiApiClientError,
    AirfiApiClientModbusError,
)
from custom_components.airfi_home.api.registers import AWAY_MODE, FAN_SPEED, SUPPLY_AIR_TEMPERATURE_SETPOINT
from custom_components.airfi_home.const import (
    DOMAIN,
    ISSUE_DEVICE_UNREACHABLE,
    ISSUE_UNSUPPORTED_FIRMWARE,
    POLL_RETRY_SECONDS,
    RECOVERY_ISSUE_SECONDS,
    UPDATE_INTERVAL,
)
from custom_components.airfi_home.coordinator import AirfiDataUpdateCoordinator
from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
from custom_components.airfi_home.coordinator.feature_manager import AirfiDeviceError, InvalidDeviceDataError
from custom_components.airfi_home.data import AirfiData
from homeassistant.components.fan import ATTR_PERCENTAGE, DOMAIN as FAN_DOMAIN, SERVICE_SET_PERCENTAGE
from homeassistant.components.homeassistant import SERVICE_UPDATE_ENTITY
from homeassistant.components.number import ATTR_VALUE, DOMAIN as NUMBER_DOMAIN, SERVICE_SET_VALUE
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID, CONF_NAME, SERVICE_TURN_ON, STATE_UNAVAILABLE, Platform
from homeassistant.core import DOMAIN as HOMEASSISTANT_DOMAIN, HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er, issue_registry as ir
from homeassistant.helpers.update_coordinator import UpdateFailed
from homeassistant.setup import async_setup_component


@pytest.mark.unit
async def test_async_setup_uses_serial_number_and_caches_profile(hass, config_entry, mock_integration) -> None:
    """Test that coordinator setup uses serial_number and caches register lengths."""
    client = MagicMock()
    client.async_get_lookup_registers = AsyncMock(return_value=[0, 381, 300])
    client.async_get_data = AsyncMock(return_value={"input_registers": [], "holding_registers": []})
    client.set_register_profile = MagicMock()

    coordinator = AirfiDataUpdateCoordinator(hass, config_entry)
    config_entry.runtime_data = AirfiData(
        client=client,
        coordinator=coordinator,
        firmware_coordinator=MagicMock(),
        integration=mock_integration,
        entry_data=config_entry.data,
    )

    with (
        patch.object(coordinator.feature_manager, "initialize") as initialize_mock,
        patch.object(coordinator.feature_manager, "get_register_lengths", return_value=(42, 59)),
    ):
        coordinator.feature_manager.firmware_version = "3.8.1"
        coordinator.feature_manager.modbus_register_version = "3.0.0"
        setup_method = AirfiDataUpdateCoordinator.__dict__["async_initial_setup"].__get__(
            coordinator,
            AirfiDataUpdateCoordinator,
        )
        await setup_method()

    initialize_mock.assert_called_once_with("Airfi ***5678", [0, 381, 300])
    client.set_register_profile.assert_called_once_with(input_register_length=42, holding_register_length=59)


def _build_coordinator(hass, config_entry, mock_integration) -> tuple[AirfiDataUpdateCoordinator, MagicMock]:
    """Build a coordinator and its client mock for write bridge tests."""
    client = MagicMock()
    client.async_write_holding_register = AsyncMock()
    coordinator = AirfiDataUpdateCoordinator(hass, config_entry)
    config_entry.runtime_data = AirfiData(
        client=client,
        coordinator=coordinator,
        firmware_coordinator=MagicMock(),
        integration=mock_integration,
        entry_data=config_entry.data,
    )
    coordinator.data = AirfiDeviceData(
        firmware_version="3.1.0",
        modbus_register_version="2.7.0",
        holding_registers=[0] * 59,
        input_registers=[0] * 42,
    )
    return coordinator, client


@pytest.mark.unit
async def test_async_write_encodes_through_the_definition(hass, config_entry, mock_integration) -> None:
    """Test that the write bridge sends the API client the register's address and the value as it encodes it."""
    coordinator, client = _build_coordinator(hass, config_entry, mock_integration)

    await coordinator.async_write(SUPPLY_AIR_TEMPERATURE_SETPOINT, 21.5)

    client.async_write_holding_register.assert_awaited_once_with(5, 215)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("error", "translation_key", "placeholders"),
    [
        (AirfiApiClientConnectionError("timeout"), "write_failed_unreachable", {"host": "192.168.1.10"}),
        (AirfiApiClientModbusError("illegal data value"), "write_failed", None),
        (AirfiApiClientError("unexpected"), "write_failed", None),
    ],
)
async def test_async_write_raises_translated_error(
    hass,
    config_entry,
    mock_integration,
    error: AirfiApiClientError,
    translation_key: str,
    placeholders: dict[str, str] | None,
) -> None:
    """Test that a failed write becomes a translated error that keeps the client error as its cause."""
    coordinator, client = _build_coordinator(hass, config_entry, mock_integration)
    client.async_write_holding_register.side_effect = error

    with pytest.raises(HomeAssistantError) as exc_info:
        await coordinator.async_write(AWAY_MODE, True)

    assert exc_info.value.translation_domain == DOMAIN
    assert exc_info.value.translation_key == translation_key
    assert exc_info.value.translation_placeholders == placeholders
    assert exc_info.value.__cause__ is error


@pytest.mark.unit
async def test_async_write_refuses_a_value_before_writing(hass, config_entry, mock_integration) -> None:
    """Test that a value the unit does not accept is a translated error and never reaches the API client."""
    coordinator, client = _build_coordinator(hass, config_entry, mock_integration)

    with pytest.raises(ServiceValidationError) as exc_info:
        await coordinator.async_write(FAN_SPEED, 6)

    assert exc_info.value.translation_domain == DOMAIN
    assert exc_info.value.translation_key == "value_not_accepted"
    assert exc_info.value.translation_placeholders == {"value": "6"}
    assert isinstance(exc_info.value.__cause__, ValueError)

    client.async_write_holding_register.assert_not_awaited()


@pytest.mark.unit
async def test_rejected_write_logs_the_register(
    hass,
    config_entry,
    mock_integration,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test that a rejected write names the register in the debug log, which the user-facing message leaves out."""
    coordinator, client = _build_coordinator(hass, config_entry, mock_integration)
    client.async_write_holding_register.side_effect = AirfiApiClientModbusError("illegal data value")
    caplog.set_level("DEBUG", logger="custom_components.airfi_home")

    with pytest.raises(HomeAssistantError):
        await coordinator.async_write(AWAY_MODE, True)

    assert "write of 1 to register 4x00012: illegal data value" in caplog.text


@pytest.mark.integration
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
@pytest.mark.parametrize(
    ("domain", "service", "service_data", "error", "translation_key"),
    [
        (FAN_DOMAIN, SERVICE_TURN_ON, {}, AirfiApiClientModbusError("illegal data value"), "write_failed"),
        (
            FAN_DOMAIN,
            SERVICE_SET_PERCENTAGE,
            {ATTR_PERCENTAGE: 100},
            AirfiApiClientConnectionError("lost"),
            "write_failed_unreachable",
        ),
        (SWITCH_DOMAIN, SERVICE_TURN_ON, {}, AirfiApiClientConnectionError("timeout"), "write_failed_unreachable"),
        (NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_VALUE: 20.0}, AirfiApiClientModbusError("illegal"), "write_failed"),
    ],
)
async def test_failed_write_reaches_service_caller_and_keeps_state(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
    domain: str,
    service: str,
    service_data: dict[str, float],
    error: AirfiApiClientError,
    translation_key: str,
) -> None:
    """Test that a write the unit does not take reaches a service caller as a translated error, and the state returns."""
    entity_id = next(
        entry.entity_id
        for entry in er.async_entries_for_config_entry(entity_registry, init_integration.entry_id)
        if entry.domain == domain
    )
    state_before = hass.states.get(entity_id)
    mock_api.write_holding_register.side_effect = error

    with pytest.raises(HomeAssistantError) as exc_info:
        await hass.services.async_call(domain, service, {ATTR_ENTITY_ID: entity_id, **service_data}, blocking=True)

    assert exc_info.value.translation_key == translation_key
    state_after = hass.states.get(entity_id)
    assert state_before is not None
    assert state_after is not None
    assert (state_after.state, state_after.attributes) == (state_before.state, state_before.attributes)


@pytest.mark.integration
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
@pytest.mark.parametrize(
    ("domain", "service", "service_data", "write_results", "outcome"),
    [
        pytest.param(FAN_DOMAIN, SERVICE_TURN_ON, {}, [None, None], contextlib.nullcontext(), id="fan-written"),
        pytest.param(SWITCH_DOMAIN, SERVICE_TURN_ON, {}, [None], contextlib.nullcontext(), id="switch-written"),
        pytest.param(
            NUMBER_DOMAIN,
            SERVICE_SET_VALUE,
            {ATTR_VALUE: 20.0},
            [None],
            contextlib.nullcontext(),
            id="number-written",
        ),
        pytest.param(
            FAN_DOMAIN,
            SERVICE_SET_PERCENTAGE,
            {ATTR_PERCENTAGE: 60},
            [None, AirfiApiClientModbusError("illegal")],
            pytest.raises(HomeAssistantError),
            id="fan-speed-rejected-after-turning-on",
        ),
    ],
)
async def test_write_that_reached_the_unit_is_confirmed_at_once(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
    domain: str,
    service: str,
    service_data: dict[str, float],
    write_results: list[Exception | None],
    outcome: contextlib.AbstractContextManager[object],
) -> None:
    """Test that the unit is read again right after a command, even when only its first register was written.

    The unit is in away mode, so a fan command writes both away mode and the speed.
    """
    entity_id = next(
        entry.entity_id
        for entry in er.async_entries_for_config_entry(entity_registry, init_integration.entry_id)
        if entry.domain == domain
    )
    mock_api.get_data.return_value["holding_registers"][AWAY_MODE.address - 1] = 1
    await init_integration.runtime_data.coordinator.async_refresh()
    mock_api.write_holding_register.side_effect = write_results
    polls_before = mock_api.get_data.await_count

    with outcome:
        await hass.services.async_call(domain, service, {ATTR_ENTITY_ID: entity_id, **service_data}, blocking=True)

    assert mock_api.write_holding_register.await_count == len(write_results)
    assert mock_api.get_data.await_count == polls_before + 1


@pytest.mark.integration
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_write_that_never_reached_the_unit_is_not_followed_by_a_read(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
) -> None:
    """Test that a command the unit did not take adds no read, so an unreachable unit is not waited for twice."""
    entity_id = next(
        entry.entity_id
        for entry in er.async_entries_for_config_entry(entity_registry, init_integration.entry_id)
        if entry.domain == FAN_DOMAIN
    )
    mock_api.write_holding_register.side_effect = AirfiApiClientConnectionError("timeout")
    polls_before = mock_api.get_data.await_count

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            FAN_DOMAIN, SERVICE_SET_PERCENTAGE, {ATTR_ENTITY_ID: entity_id, ATTR_PERCENTAGE: 60}, blocking=True
        )

    assert mock_api.get_data.await_count == polls_before


@pytest.mark.integration
async def test_device_shows_firmware_the_unit_reports_after_an_update(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
) -> None:
    """Test that a firmware update on the unit reaches the device page without a reload."""
    device = device_registry.async_get_device_by_identifier((DOMAIN, "12345678"), init_integration.entry_id)
    assert device is not None
    assert device.sw_version == "3.1.0"
    entity_id = next(
        entry.entity_id
        for entry in er.async_entries_for_config_entry(entity_registry, init_integration.entry_id)
        if entry.disabled_by is None
    )
    mock_api.get_data.return_value = {**mock_api.get_data.return_value, "firmware_version": "3.8.1"}
    assert await async_setup_component(hass, HOMEASSISTANT_DOMAIN, {})

    await hass.services.async_call(
        HOMEASSISTANT_DOMAIN, SERVICE_UPDATE_ENTITY, {ATTR_ENTITY_ID: entity_id}, blocking=True
    )

    device = device_registry.async_get(device.id)
    assert device is not None
    assert device.sw_version == "3.8.1"


@pytest.mark.integration
async def test_device_shows_firmware_from_the_lookup_after_a_failed_poll(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
) -> None:
    """Test that the firmware read by the lookup after a failed poll reaches the device page."""
    entity_id = next(
        entry.entity_id
        for entry in er.async_entries_for_config_entry(entity_registry, init_integration.entry_id)
        if entry.disabled_by is None
    )
    mock_api.get_data.side_effect = AirfiApiClientModbusError("illegal")
    mock_api.get_lookup_registers.return_value = [100, 381, 270]
    assert await async_setup_component(hass, HOMEASSISTANT_DOMAIN, {})

    await hass.services.async_call(
        HOMEASSISTANT_DOMAIN, SERVICE_UPDATE_ENTITY, {ATTR_ENTITY_ID: entity_id}, blocking=True
    )

    device = device_registry.async_get_device_by_identifier((DOMAIN, "12345678"), init_integration.entry_id)
    assert device is not None
    assert device.sw_version == "3.8.1"


@pytest.mark.integration
async def test_new_register_map_reloads_the_entry_and_adds_its_entities(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
) -> None:
    """Test that a firmware update to a newer register map reloads the entry, which then reads the new registers."""
    bypass_unique_id = "12345678_heat_recovery_bypass"
    assert entity_registry.async_get_entity_id(Platform.BINARY_SENSOR, DOMAIN, bypass_unique_id) is None
    lookup_registers = [100, 433, 340]
    mock_api.get_lookup_registers.return_value = lookup_registers
    mock_api.get_data.return_value = {
        "firmware_version": "4.3.3",
        "modbus_register_version": "3.4.0",
        "input_registers": [*lookup_registers, *[0] * 47],
        "holding_registers": [0] * 68,
    }

    await init_integration.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()

    assert init_integration.state is ConfigEntryState.LOADED
    assert init_integration.runtime_data.coordinator.feature_manager.modbus_register_version == "3.4.0"
    assert entity_registry.async_get_entity_id(Platform.BINARY_SENSOR, DOMAIN, bypass_unique_id) is not None


@pytest.mark.integration
async def test_older_register_map_from_the_lookup_reloads_the_entry(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
) -> None:
    """Test that a full read failing after a downgrade to a shorter register map reloads the entry with its lengths."""
    lookup_registers = [100, 300, 250]
    mock_api.get_lookup_registers.return_value = lookup_registers
    mock_api.get_data.side_effect = [
        AirfiApiClientModbusError("illegal data address"),
        {
            "firmware_version": "3.0.0",
            "modbus_register_version": "2.5.0",
            "input_registers": [*lookup_registers, *[0] * 37],
            "holding_registers": [0] * 58,
        },
    ]

    await init_integration.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()

    coordinator = init_integration.runtime_data.coordinator
    assert init_integration.state is ConfigEntryState.LOADED
    assert coordinator.last_update_success
    assert (coordinator.input_registers, coordinator.holding_registers) == (40, 58)


@pytest.mark.unit
async def test_new_register_map_schedules_one_reload(hass, config_entry, mock_integration) -> None:
    """Test that polls reporting the new register map before the reload has run do not reload the entry again."""
    config_entry.add_to_hass(hass)
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    coordinator.feature_manager.modbus_register_version = "2.7.0"

    with patch.object(hass.config_entries, "async_schedule_reload") as schedule_reload:
        coordinator._check_runtime_firmware("3.8.1", "2.7.0")  # noqa: SLF001
        coordinator._check_runtime_firmware("3.8.1", "3.0.0")  # noqa: SLF001
        coordinator._check_runtime_firmware("3.8.1", "3.0.0")  # noqa: SLF001

    schedule_reload.assert_called_once_with(config_entry.entry_id)


@pytest.mark.integration
@pytest.mark.parametrize(
    ("error", "delay"),
    [
        pytest.param(AirfiApiClientConnectionError("connection reset"), timedelta(seconds=3), id="lost-connection"),
        pytest.param(AirfiApiClientModbusError("illegal data address"), UPDATE_INTERVAL, id="modbus-error"),
    ],
)
async def test_lost_connection_moves_the_next_poll_to_another_moment(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    init_integration: MockConfigEntry,
    mock_api: SimpleNamespace,
    error: AirfiApiClientError,
    delay: timedelta,
) -> None:
    """A poll that lost its connection is repeated after 3 seconds, so it does not meet the same client again."""
    mock_api.get_data.reset_mock()
    mock_api.get_data.side_effect = [error, mock_api.get_data.return_value]

    for step, polls, available in (
        (UPDATE_INTERVAL, 1, False),
        (delay - timedelta(seconds=2), 1, False),
        (timedelta(seconds=2), 2, True),
    ):
        freezer.tick(step)
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert mock_api.get_data.await_count == polls
        state = hass.states.get("fan.airfi_model_60_l_ventilation")
        assert state is not None
        assert (state.state != STATE_UNAVAILABLE) is available


@pytest.mark.integration
@pytest.mark.parametrize(
    ("results", "delays"),
    [
        pytest.param(["lost", "lost", "lost", "lost"], [3, 10, 3], id="outage"),
        pytest.param(["modbus-error", "lost", "lost"], [10, 3], id="already-failing"),
        pytest.param(["lost", "ok", "lost", "lost"], [3, 10, 3], id="second-collision"),
    ],
)
async def test_polls_that_keep_losing_their_connection_alternate_between_two_delays(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    init_integration: MockConfigEntry,
    mock_api: SimpleNamespace,
    results: list[str],
    delays: list[int],
) -> None:
    """Neither delay is repeated alone, so the polls cannot stay in step with another client from any starting state."""
    outcomes = {
        "ok": mock_api.get_data.return_value,
        "lost": AirfiApiClientConnectionError("connection reset"),
        "modbus-error": AirfiApiClientModbusError("illegal data address"),
    }
    mock_api.get_data.reset_mock()
    mock_api.get_data.side_effect = [outcomes[result] for result in results]
    polled_after: list[int] = []

    for _ in range(int(UPDATE_INTERVAL.total_seconds()) + sum(delays) + 2):
        polls = mock_api.get_data.await_count
        freezer.tick(timedelta(seconds=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)
        polled_after.append(mock_api.get_data.await_count - polls)

    assert mock_api.get_data.await_count == len(results)
    moments = [second for second, polls in enumerate(polled_after) if polls]
    # Home Assistant rounds to whole seconds of its own clock, so a delay can be a second off.
    assert [later - earlier for earlier, later in pairwise(moments)] == [
        pytest.approx(delay, abs=1) for delay in delays
    ]


@pytest.mark.unit
def test_poll_delay_after_a_lost_connection_shares_no_factor_with_the_interval() -> None:
    """Any other delay could keep the polls in step with another Modbus client's."""
    assert math.gcd(POLL_RETRY_SECONDS, int(UPDATE_INTERVAL.total_seconds())) == 1


@pytest.mark.unit
async def test_unreachable_unit_starts_the_outage_timer(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_integration: MagicMock
) -> None:
    """A poll that cannot reach the unit fails and starts the outage timer behind the unreachable repair issue."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_data = AsyncMock(side_effect=AirfiApiClientConnectionError("timeout"))

    with pytest.raises(UpdateFailed):
        await _call_update(coordinator)

    assert coordinator._connection_lost_at is not None  # noqa: SLF001 - Verify outage timer starts on first failure


@pytest.mark.unit
async def test_modbus_error_does_not_start_the_outage_timer(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_integration: MagicMock
) -> None:
    """A Modbus error means the unit answered, so it does not count towards the unreachable repair issue."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_data = AsyncMock(side_effect=AirfiApiClientModbusError("bad response"))
    client.async_get_lookup_registers = AsyncMock(return_value=[0, 381, 300])

    with pytest.raises(UpdateFailed):
        await _call_update(coordinator)

    assert coordinator._connection_lost_at is None  # noqa: SLF001


@pytest.mark.integration
async def test_modbus_error_ends_an_outage(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
    advance: Callable[..., Coroutine[None, None, None]],
) -> None:
    """A unit that responds with an error between two lost connections was not unreachable all that time."""
    mock_api.get_data.side_effect = AirfiApiClientConnectionError("timeout")
    await advance(UPDATE_INTERVAL.total_seconds())
    mock_api.get_data.side_effect = AirfiApiClientModbusError("illegal")
    await advance(RECOVERY_ISSUE_SECONDS)
    mock_api.get_data.side_effect = AirfiApiClientConnectionError("timeout")
    await advance(UPDATE_INTERVAL.total_seconds())

    assert issue_registry.async_get_issue(DOMAIN, f"{ISSUE_DEVICE_UNREACHABLE}_{init_integration.entry_id}") is None


@pytest.mark.integration
async def test_unit_that_reports_no_version_while_running_is_not_called_unsupported(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    mock_api: SimpleNamespace,
    init_integration: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
    poll_unit: Callable[[], Coroutine[None, None, None]],
) -> None:
    """Version registers that hold nothing fail the poll, as they fail the setup, and say nothing of the software."""
    mock_api.get_data.side_effect = AirfiApiClientModbusError("no version")
    mock_api.get_lookup_registers.return_value = [0, 0, 0]

    await poll_unit()

    assert init_integration.runtime_data.coordinator.last_update_success is False
    assert issue_registry.async_get_issue(DOMAIN, f"{ISSUE_UNSUPPORTED_FIRMWARE}_{init_integration.entry_id}") is None
    device = device_registry.async_get_device_by_identifier((DOMAIN, "12345678"), init_integration.entry_id)
    assert device is not None
    assert device.sw_version == "3.1.0"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_coordinator(
    hass, config_entry, mock_integration, *, client: MagicMock | None = None
) -> tuple[AirfiDataUpdateCoordinator, MagicMock]:
    """Construct a coordinator with an attached mock client."""
    if client is None:
        client = MagicMock()
        client.async_get_data = AsyncMock()
        client.async_get_lookup_registers = AsyncMock()
        client.async_write_holding_register = AsyncMock()
        client.set_register_profile = MagicMock()
    coordinator = AirfiDataUpdateCoordinator(hass, config_entry)
    config_entry.runtime_data = AirfiData(
        client=client,
        coordinator=coordinator,
        firmware_coordinator=MagicMock(),
        integration=mock_integration,
        entry_data=config_entry.data,
    )
    return coordinator, client


async def _call_setup(coordinator: AirfiDataUpdateCoordinator) -> None:
    """Call the coordinator's async_initial_setup directly."""
    await coordinator.async_initial_setup()


async def _call_update(coordinator: AirfiDataUpdateCoordinator):
    """Call the coordinator's _async_update_data directly."""
    update = AirfiDataUpdateCoordinator.__dict__["_async_update_data"].__get__(coordinator, AirfiDataUpdateCoordinator)
    return await update()


# ---------------------------------------------------------------------------
# async_initial_setup — error paths
# ---------------------------------------------------------------------------


@pytest.mark.unit
async def test_async_setup_raises_config_entry_not_ready_on_api_error(hass, config_entry, mock_integration) -> None:
    """Test that async_initial_setup raises ConfigEntryNotReady when the lookup cannot reach the unit."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_lookup_registers = AsyncMock(side_effect=AirfiApiClientConnectionError("timeout"))

    with pytest.raises(ConfigEntryNotReady):
        await _call_setup(coordinator)


@pytest.mark.unit
async def test_async_setup_feature_manager_validation_error(hass, config_entry, mock_integration) -> None:
    """Test that async_initial_setup raises ConfigEntryNotReady with device data error key."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_lookup_registers = AsyncMock(return_value=[0, 381, 300])

    with (
        patch.object(coordinator.feature_manager, "initialize", side_effect=AirfiDeviceError("bad data")),
        pytest.raises(ConfigEntryNotReady, match="setup_invalid_device_data"),
    ):
        await _call_setup(coordinator)


@pytest.mark.unit
async def test_async_setup_raises_config_entry_not_ready_on_modbus_error(hass, config_entry, mock_integration) -> None:
    """Test that a Modbus protocol error in setup raises ConfigEntryNotReady."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_lookup_registers = AsyncMock(side_effect=AirfiApiClientModbusError("bad response"))

    with pytest.raises(ConfigEntryNotReady):
        await _call_setup(coordinator)


@pytest.mark.unit
async def test_async_update_data_success_restores_connection(hass, config_entry, mock_integration) -> None:
    """Test that a successful data fetch stops the outage timer."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_data = AsyncMock(
        return_value={
            "firmware_version": "3.8.1",
            "modbus_register_version": "3.0.0",
            "holding_registers": [],
            "input_registers": [],
        }
    )

    coordinator._connection_lost_at = asyncio.get_running_loop().time() - 100  # noqa: SLF001

    result = await _call_update(coordinator)
    assert result.firmware_version == "3.8.1"
    assert coordinator._connection_lost_at is None  # noqa: SLF001


# ---------------------------------------------------------------------------
# _async_on_connection_lost — thresholds
# ---------------------------------------------------------------------------


@pytest.mark.unit
async def test_connection_lost_raises_issue_after_issue_threshold(hass, config_entry, mock_integration) -> None:
    """Test that a repair issue is created after RECOVERY_ISSUE_SECONDS."""
    config_entry.add_to_hass(hass)
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    loop = asyncio.get_running_loop()
    coordinator._connection_lost_at = loop.time() - RECOVERY_ISSUE_SECONDS - 1  # noqa: SLF001

    coordinator._async_on_connection_lost()  # noqa: SLF001

    assert coordinator._issue_raised is True  # noqa: SLF001
    issue_reg = ir.async_get(hass)
    expected_id = f"{ISSUE_DEVICE_UNREACHABLE}_{config_entry.entry_id}"
    issue = issue_reg.async_get_issue(DOMAIN, expected_id)
    assert issue is not None


# ---------------------------------------------------------------------------
# _async_on_connection_restored
# ---------------------------------------------------------------------------


@pytest.mark.unit
async def test_connection_restored_resets_state(hass, config_entry, mock_integration) -> None:
    """Test that connection restored stops the outage timer."""
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    coordinator._connection_lost_at = asyncio.get_running_loop().time() - 100  # noqa: SLF001

    coordinator._async_on_connection_restored()  # noqa: SLF001

    assert coordinator._connection_lost_at is None  # noqa: SLF001


@pytest.mark.unit
async def test_connection_restored_deletes_issue(hass, config_entry, mock_integration) -> None:
    """Test that connection restored deletes the repair issue."""
    config_entry.add_to_hass(hass)
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    coordinator._connection_lost_at = asyncio.get_running_loop().time() - 100  # noqa: SLF001
    coordinator._issue_raised = True  # noqa: SLF001

    issue_id = f"{ISSUE_DEVICE_UNREACHABLE}_{config_entry.entry_id}"
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        is_fixable=True,
        severity=ir.IssueSeverity.WARNING,
        translation_key=ISSUE_DEVICE_UNREACHABLE,
    )

    coordinator._async_on_connection_restored()  # noqa: SLF001

    assert coordinator._issue_raised is False  # noqa: SLF001
    issue_reg = ir.async_get(hass)
    assert issue_reg.async_get_issue(DOMAIN, issue_id) is None


@pytest.mark.unit
async def test_async_check_firmware_via_lookup_ignores_lookup_failure(hass, config_entry, mock_integration) -> None:
    """Test that _async_check_firmware_via_lookup silently ignores lookup failures."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_lookup_registers = AsyncMock(side_effect=AirfiApiClientConnectionError("timeout"))

    # Should not raise and should not create an issue
    await coordinator._async_check_firmware_via_lookup()  # noqa: SLF001

    issue_reg = ir.async_get(hass)
    expected_id = f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}"
    assert issue_reg.async_get_issue(DOMAIN, expected_id) is None


@pytest.mark.unit
async def test_check_runtime_firmware_no_fw_noop(hass, config_entry, mock_integration) -> None:
    """Test that _check_runtime_firmware returns early when firmware is empty."""
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)

    coordinator._check_runtime_firmware({})  # noqa: SLF001

    issue_reg = ir.async_get(hass)
    expected_id = f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}"
    assert issue_reg.async_get_issue(DOMAIN, expected_id) is None


# ---------------------------------------------------------------------------
# _check_runtime_firmware — unsupported firmware issue lifecycle
# ---------------------------------------------------------------------------


@pytest.mark.unit
async def test_runtime_firmware_creates_issue_when_unsupported(hass, config_entry, mock_integration) -> None:
    """Test that an unsupported firmware version during polling creates a repairs issue."""
    config_entry.add_to_hass(hass)
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_data = AsyncMock(
        return_value={
            "firmware_version": "3.2.0",
            "modbus_register_version": "3.0.0",
            "holding_registers": [],
            "input_registers": [],
        }
    )

    with patch.object(coordinator.feature_manager, "is_configuration_unsupported", return_value=True):
        result = await _call_update(coordinator)

    assert result.firmware_version == "3.2.0"
    issue_reg = ir.async_get(hass)
    expected_id = f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}"
    issue = issue_reg.async_get_issue(DOMAIN, expected_id)
    assert issue is not None
    assert issue.severity == ir.IssueSeverity.ERROR
    assert issue.is_fixable is False


@pytest.mark.unit
async def test_runtime_firmware_clears_issue_when_supported(hass, config_entry, mock_integration) -> None:
    """Test that a previously raised firmware issue is cleared when firmware becomes supported."""
    config_entry.add_to_hass(hass)
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)

    # Pre-create the issue as if it was raised earlier
    issue_id = f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}"
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        is_fixable=False,
        severity=ir.IssueSeverity.ERROR,
        translation_key=ISSUE_UNSUPPORTED_FIRMWARE,
    )

    client.async_get_data = AsyncMock(
        return_value={
            "firmware_version": "3.8.1",
            "modbus_register_version": "3.0.0",
            "holding_registers": [],
            "input_registers": [],
        }
    )

    with patch.object(coordinator.feature_manager, "is_configuration_unsupported", return_value=False):
        result = await _call_update(coordinator)

    assert result.firmware_version == "3.8.1"
    issue_reg = ir.async_get(hass)
    assert issue_reg.async_get_issue(DOMAIN, issue_id) is None


@pytest.mark.unit
async def test_runtime_firmware_does_not_duplicate_issue(hass, config_entry, mock_integration) -> None:
    """Test that calling _check_runtime_firmware repeatedly does not duplicate or error."""
    config_entry.add_to_hass(hass)
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_data = AsyncMock(
        return_value={
            "firmware_version": "3.2.0",
            "modbus_register_version": "3.0.0",
            "holding_registers": [],
            "input_registers": [],
        }
    )

    with patch.object(coordinator.feature_manager, "is_configuration_unsupported", return_value=True):
        await _call_update(coordinator)
        await _call_update(coordinator)

    issue_reg = ir.async_get(hass)
    expected_id = f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}"
    assert issue_reg.async_get_issue(DOMAIN, expected_id) is not None


@pytest.mark.unit
async def test_runtime_firmware_no_issue_when_supported(hass, config_entry, mock_integration) -> None:
    """Test that no issue is created when firmware is supported and none existed before."""
    config_entry.add_to_hass(hass)
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_data = AsyncMock(
        return_value={
            "firmware_version": "3.8.1",
            "modbus_register_version": "3.0.0",
            "holding_registers": [],
            "input_registers": [],
        }
    )

    with patch.object(coordinator.feature_manager, "is_configuration_unsupported", return_value=False):
        await _call_update(coordinator)

    issue_reg = ir.async_get(hass)
    expected_id = f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}"
    assert issue_reg.async_get_issue(DOMAIN, expected_id) is None


@pytest.mark.integration
async def test_unit_that_reports_no_version_is_retried_without_a_repair_issue(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
) -> None:
    """Version registers that hold nothing, as from a unit still starting or another device, mean retry, not update."""
    mock_api.get_lookup_registers.return_value = [0, 0, 0]
    config_entry.add_to_hass(hass)

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert config_entry.state is ConfigEntryState.SETUP_RETRY
    assert issue_registry.async_get_issue(DOMAIN, f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}") is None


@pytest.mark.integration
async def test_ignored_software_issue_stays_ignored_when_raised_again(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
) -> None:
    """An issue the user ignored, restored after a restart without its details, keeps the ignore when raised again."""
    issue_id = f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}"
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        is_fixable=False,
        severity=ir.IssueSeverity.ERROR,
        translation_key=ISSUE_UNSUPPORTED_FIRMWARE,
    )
    ir.async_ignore_issue(hass, DOMAIN, issue_id, True)
    mock_api.get_lookup_registers.return_value = [100, 381, 150]
    config_entry.add_to_hass(hass)

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    issue = issue_registry.async_get_issue(DOMAIN, issue_id)
    assert issue is not None
    assert issue.dismissed_version is not None
    assert issue.translation_placeholders is not None
    assert issue.translation_placeholders["map_version"] == "1.5.0"


@pytest.mark.integration
async def test_deleting_an_entry_stopped_by_unsupported_software_removes_its_repair_issue(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
) -> None:
    """The repair issue of a unit the user gives up on goes with its entry."""
    mock_api.get_lookup_registers.return_value = [100, 381, 150]
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    issue_id = f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}"
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is not None

    await hass.config_entries.async_remove(config_entry.entry_id)
    await hass.async_block_till_done()

    assert issue_registry.async_get_issue(DOMAIN, issue_id) is None


@pytest.mark.integration
@pytest.mark.parametrize(
    ("lookup", "firmware", "map_version"),
    [
        pytest.param([100, 381, 150], "3.8.1", "1.5.0", id="register-map-1.5"),
        pytest.param([100, 320, 300], "3.2.0", "3.0.0", id="blocklisted-firmware"),
    ],
)
async def test_unit_with_unsupported_software_stops_with_a_repair_issue(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
    lookup: list[int],
    firmware: str,
    map_version: str,
) -> None:
    """A unit whose software is not supported stops setting up, without retrying, and tells the user what to update."""
    mock_api.get_lookup_registers.return_value = lookup
    config_entry.add_to_hass(hass)

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    issue = issue_registry.async_get_issue(DOMAIN, f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}")
    assert issue is not None
    assert issue.severity is ir.IssueSeverity.ERROR
    assert issue.translation_placeholders is not None
    assert (issue.translation_placeholders["firmware_version"], issue.translation_placeholders["map_version"]) == (
        firmware,
        map_version,
    )


@pytest.mark.unit
async def test_firmware_issue_cleared_after_restart_with_supported_firmware(
    hass, config_entry, mock_integration
) -> None:
    """Test that an issue persisted from a previous session is cleared when firmware is now supported.

    This verifies that clearing works based on issue registry state,
    not in-memory boolean flags that reset on restart.
    """
    config_entry.add_to_hass(hass)
    # Simulate an issue left from a previous coordinator session
    issue_id = f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}"
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        is_fixable=False,
        severity=ir.IssueSeverity.ERROR,
        translation_key=ISSUE_UNSUPPORTED_FIRMWARE,
    )

    # New coordinator instance (simulates restart — no in-memory flag)
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_data = AsyncMock(
        return_value={
            "firmware_version": "3.8.1",
            "modbus_register_version": "3.0.0",
            "holding_registers": [],
            "input_registers": [],
        }
    )

    with patch.object(coordinator.feature_manager, "is_configuration_unsupported", return_value=False):
        await _call_update(coordinator)

    issue_reg = ir.async_get(hass)
    assert issue_reg.async_get_issue(DOMAIN, issue_id) is None


@pytest.mark.unit
async def test_setup_insufficient_registers_does_not_create_firmware_issue(
    hass, config_entry, mock_integration
) -> None:
    """Test that an InvalidDeviceDataError from insufficient registers does not create a firmware issue.

    initialize() can raise InvalidDeviceDataError for non-firmware reasons (e.g. fewer than
    3 lookup registers). Only genuinely unsupported firmware should generate
    the repairs issue.
    """
    config_entry.add_to_hass(hass)
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_lookup_registers = AsyncMock(return_value=[0])
    coordinator.feature_manager.firmware_version = ""

    with (
        patch.object(
            coordinator.feature_manager, "initialize", side_effect=InvalidDeviceDataError("insufficient registers")
        ),
        patch.object(coordinator.feature_manager, "is_configuration_unsupported", return_value=False),
        pytest.raises(ConfigEntryNotReady),
    ):
        await _call_setup(coordinator)

    issue_reg = ir.async_get(hass)
    expected_id = f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}"
    assert issue_reg.async_get_issue(DOMAIN, expected_id) is None


@pytest.mark.unit
async def test_runtime_old_modbus_version_creates_issue(hass, config_entry, mock_integration) -> None:
    """Test that a runtime downgrade to too-old Modbus version creates a firmware issue."""
    config_entry.add_to_hass(hass)
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_data = AsyncMock(
        return_value={
            "firmware_version": "3.8.0",
            "modbus_register_version": "1.0.0",
            "holding_registers": [],
            "input_registers": [],
        }
    )

    with patch.object(coordinator.feature_manager, "is_configuration_unsupported", return_value=True):
        await _call_update(coordinator)

    issue_reg = ir.async_get(hass)
    expected_id = f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}"
    assert issue_reg.async_get_issue(DOMAIN, expected_id) is not None


@pytest.mark.unit
async def test_firmware_issue_updated_when_version_changes(hass, config_entry, mock_integration) -> None:
    """Test that the issue is updated with new firmware version when still unsupported."""
    config_entry.add_to_hass(hass)
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)

    # First poll with unsupported 3.2.0
    client.async_get_data = AsyncMock(
        return_value={
            "firmware_version": "3.2.0",
            "modbus_register_version": "3.0.0",
            "holding_registers": [],
            "input_registers": [],
        }
    )
    with patch.object(coordinator.feature_manager, "is_configuration_unsupported", return_value=True):
        await _call_update(coordinator)

    issue_reg = ir.async_get(hass)
    expected_id = f"{ISSUE_UNSUPPORTED_FIRMWARE}_{config_entry.entry_id}"
    issue = issue_reg.async_get_issue(DOMAIN, expected_id)
    assert issue is not None
    assert issue.translation_placeholders is not None
    assert issue.translation_placeholders["firmware_version"] == "3.2.0"

    # Second poll with different unsupported version
    client.async_get_data = AsyncMock(
        return_value={
            "firmware_version": "3.3.0",
            "modbus_register_version": "3.0.0",
            "holding_registers": [],
            "input_registers": [],
        }
    )
    with patch.object(coordinator.feature_manager, "is_configuration_unsupported", return_value=True):
        await _call_update(coordinator)

    issue = issue_reg.async_get_issue(DOMAIN, expected_id)
    assert issue is not None
    assert issue.translation_placeholders is not None
    assert issue.translation_placeholders["firmware_version"] == "3.3.0"


@pytest.mark.integration
async def test_unit_that_stops_answering_its_modbus_id_raises_the_unreachable_issue(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
    modbus_unit: SimpleNamespace,
    config_entry: MockConfigEntry,
) -> None:
    """A unit whose Modbus ID was changed on the unit counts as unreachable, so the repair that asks for it opens."""
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    modbus_unit.modbus_id = 5

    for step in (UPDATE_INTERVAL, timedelta(seconds=RECOVERY_ISSUE_SECONDS) + UPDATE_INTERVAL):
        freezer.tick(step)
        async_fire_time_changed(hass)
        # The scheduled poll is a background task.
        await hass.async_block_till_done(wait_background_tasks=True)

    assert issue_registry.async_get_issue(DOMAIN, f"{ISSUE_DEVICE_UNREACHABLE}_{config_entry.entry_id}") is not None


def _open_unreachable_issue(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    """Open the unreachable-unit issue the way a long outage leaves it, and return its ID."""
    issue_id = f"{ISSUE_DEVICE_UNREACHABLE}_{entry.entry_id}"
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        config_entry_id=entry.entry_id,
        is_fixable=True,
        severity=ir.IssueSeverity.WARNING,
        translation_key=ISSUE_DEVICE_UNREACHABLE,
        translation_placeholders={"name": entry.data[CONF_NAME]},
    )
    return issue_id


@pytest.mark.integration
async def test_reload_that_reaches_the_unit_closes_the_unreachable_issue(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
) -> None:
    """A reconfigure or a manual reload while the issue is open must not leave it open once the unit answers."""
    issue_id = _open_unreachable_issue(hass, init_integration)

    await hass.config_entries.async_reload(init_integration.entry_id)
    await hass.async_block_till_done()

    assert init_integration.state is ConfigEntryState.LOADED
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is None


@pytest.mark.integration
async def test_reload_that_cannot_reach_the_unit_keeps_the_unreachable_issue(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    mock_api: SimpleNamespace,
    issue_registry: ir.IssueRegistry,
) -> None:
    """The issue is the user's way to the repair, so it stays while the unit is still out of reach."""
    issue_id = _open_unreachable_issue(hass, init_integration)
    mock_api.get_lookup_registers.side_effect = AirfiApiClientConnectionError("unreachable")

    await hass.config_entries.async_reload(init_integration.entry_id)
    await hass.async_block_till_done()

    assert init_integration.state is ConfigEntryState.SETUP_RETRY
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is not None
