"""Test the airfi coordinator."""

import asyncio
from collections.abc import Callable
import contextlib
from datetime import timedelta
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
from custom_components.airfi_home.const import (
    CONF_SERIAL_NUMBER,
    DOMAIN,
    ISSUE_DEVICE_UNREACHABLE,
    ISSUE_UNSUPPORTED_FIRMWARE,
    RECOVERY_ISSUE_SECONDS,
    RECOVERY_TRIGGER_SECONDS,
    UPDATE_INTERVAL,
)
from custom_components.airfi_home.coordinator import AirfiDataUpdateCoordinator
from custom_components.airfi_home.coordinator.base import RecoveryState
from custom_components.airfi_home.coordinator.feature_manager import AirfiDeviceError, InvalidDeviceDataError
from custom_components.airfi_home.data import AirfiData
from custom_components.airfi_home.utils.discovery import (
    DATA_DISCOVERY_LISTENER,
    AirfiDiscoveredDevice,
    AirfiDiscoveryListener,
    AirfiDiscoveryService,
)
from homeassistant.components.fan import ATTR_PERCENTAGE, DOMAIN as FAN_DOMAIN, SERVICE_SET_PERCENTAGE
from homeassistant.components.homeassistant import SERVICE_UPDATE_ENTITY
from homeassistant.components.number import ATTR_VALUE, DOMAIN as NUMBER_DOMAIN, SERVICE_SET_VALUE
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID, CONF_HOST, SERVICE_TURN_OFF, SERVICE_TURN_ON
from homeassistant.core import DOMAIN as HOMEASSISTANT_DOMAIN, HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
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

    coordinator = AirfiDataUpdateCoordinator(
        hass=hass,
        logger=MagicMock(),
        name=DOMAIN,
        config_entry=config_entry,
        update_interval=None,
        always_update=False,
    )
    config_entry.runtime_data = AirfiData(
        client=client,
        coordinator=coordinator,
        integration=mock_integration,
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
    coordinator = AirfiDataUpdateCoordinator(
        hass=hass,
        logger=MagicMock(),
        name=DOMAIN,
        config_entry=config_entry,
        update_interval=None,
        always_update=False,
    )
    config_entry.runtime_data = AirfiData(
        client=client,
        coordinator=coordinator,
        integration=mock_integration,
    )
    return coordinator, client


@pytest.mark.unit
async def test_async_set_holding_register_delegates_to_client(hass, config_entry, mock_integration) -> None:
    """Test that write bridge calls the API client with the correct arguments."""
    coordinator, client = _build_coordinator(hass, config_entry, mock_integration)

    await coordinator.async_set_holding_register(address=1, value=3)

    client.async_write_holding_register.assert_awaited_once_with(1, 3)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("error", "translation_key", "placeholders"),
    [
        (AirfiApiClientConnectionError("timeout"), "write_failed_unreachable", {"host": "192.168.1.10"}),
        (AirfiApiClientModbusError("illegal data value"), "write_failed", None),
        (AirfiApiClientError("unexpected"), "write_failed", None),
    ],
)
async def test_async_set_holding_register_raises_translated_error(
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
        await coordinator.async_set_holding_register(address=12, value=1)

    assert exc_info.value.translation_domain == DOMAIN
    assert exc_info.value.translation_key == translation_key
    assert exc_info.value.translation_placeholders == placeholders
    assert exc_info.value.__cause__ is error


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
        await coordinator.async_set_holding_register(address=12, value=1)

    assert "write of 1 to register 4x00012: illegal data value" in caplog.text


@pytest.mark.integration
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
@pytest.mark.parametrize(
    ("domain", "service", "service_data", "error", "translation_key"),
    [
        (FAN_DOMAIN, SERVICE_TURN_OFF, {}, AirfiApiClientModbusError("illegal data value"), "write_failed"),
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
    """Test that a write the unit does not take reaches a service caller as a translated error."""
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
    assert hass.states.get(entity_id) == state_before


@pytest.mark.integration
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
@pytest.mark.parametrize(
    ("domain", "service", "service_data", "write_results", "outcome"),
    [
        pytest.param(FAN_DOMAIN, SERVICE_TURN_OFF, {}, [None], contextlib.nullcontext(), id="fan-written"),
        pytest.param(SWITCH_DOMAIN, SERVICE_TURN_ON, {}, [None], contextlib.nullcontext(), id="switch-written"),
        pytest.param(
            NUMBER_DOMAIN,
            SERVICE_SET_VALUE,
            {ATTR_VALUE: 20.0},
            [None, None],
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
        pytest.param(
            NUMBER_DOMAIN,
            SERVICE_SET_VALUE,
            {ATTR_VALUE: 20.0},
            [None, AirfiApiClientModbusError("illegal")],
            pytest.raises(HomeAssistantError),
            id="minimum-rejected-after-setpoint",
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
    """Test that the unit is read again right after a command, even when only its first register was written."""
    entity_id = next(
        entry.entity_id
        for entry in er.async_entries_for_config_entry(entity_registry, init_integration.entry_id)
        if entry.domain == domain
    )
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


@pytest.mark.unit
async def test_async_update_data_does_not_rediscover_before_recovery_threshold(
    hass, config_entry, mock_integration
) -> None:
    """Test that the first connection failure only starts the outage timer."""
    client = MagicMock()
    client.async_get_data = AsyncMock(side_effect=AirfiApiClientConnectionError("timeout"))
    client.update_host = MagicMock()

    coordinator = AirfiDataUpdateCoordinator(
        hass=hass,
        logger=MagicMock(),
        name=DOMAIN,
        config_entry=config_entry,
        update_interval=None,
        always_update=False,
    )
    config_entry.runtime_data = AirfiData(
        client=client,
        coordinator=coordinator,
        integration=mock_integration,
    )

    with patch(
        "custom_components.airfi_home.coordinator.base.AirfiDiscoveryService.async_scan",
        new=AsyncMock(return_value=[]),
    ) as scan_mock:
        update_method = AirfiDataUpdateCoordinator.__dict__["_async_update_data"].__get__(
            coordinator,
            AirfiDataUpdateCoordinator,
        )
        with pytest.raises(UpdateFailed):
            await update_method()

    scan_mock.assert_not_awaited()
    client.update_host.assert_not_called()
    assert coordinator._connection_lost_at is not None  # noqa: SLF001 - Verify outage timer starts on first failure


@pytest.mark.unit
async def test_async_update_data_recovers_after_device_ip_change_once_recovery_threshold_is_exceeded(
    hass, config_entry, mock_integration
) -> None:
    """Test automatic rediscovery and host update after recovery threshold is exceeded."""
    client = MagicMock()
    client.async_get_data = AsyncMock(
        side_effect=[
            AirfiApiClientConnectionError("timeout"),
            {
                "firmware_version": "3.8.1",
                "modbus_register_version": "3.0.0",
                "holding_registers": [],
                "input_registers": [],
            },
        ]
    )
    client.update_host = MagicMock()

    coordinator = AirfiDataUpdateCoordinator(
        hass=hass,
        logger=MagicMock(),
        name=DOMAIN,
        config_entry=config_entry,
        update_interval=None,
        always_update=False,
    )
    config_entry.runtime_data = AirfiData(
        client=client,
        coordinator=coordinator,
        integration=mock_integration,
    )

    discovered_device = AirfiDiscoveredDevice(
        host="192.168.1.99",
        serial=int(config_entry.data[CONF_SERIAL_NUMBER].split("-")[-1]),
        model_id=1,
    )
    coordinator._connection_lost_at = asyncio.get_running_loop().time() - RECOVERY_TRIGGER_SECONDS - 1  # noqa: SLF001 - Seed outage timer past recovery threshold

    with (
        patch(
            "custom_components.airfi_home.coordinator.base.AirfiDiscoveryService.async_scan",
            new=AsyncMock(return_value=[discovered_device]),
        ),
        patch.object(hass.config_entries, "async_update_entry") as update_entry_mock,
    ):
        update_method = AirfiDataUpdateCoordinator.__dict__["_async_update_data"].__get__(
            coordinator,
            AirfiDataUpdateCoordinator,
        )
        result = await update_method()

    client.update_host.assert_called_once_with("192.168.1.99")
    update_entry_mock.assert_called_once_with(
        config_entry,
        data={**config_entry.data, CONF_HOST: "192.168.1.99"},
    )
    assert result.firmware_version == "3.8.1"


@pytest.mark.unit
async def test_async_update_data_does_not_rediscover_on_modbus_error(hass, config_entry, mock_integration) -> None:
    """Test that Modbus protocol errors do not trigger rediscovery.

    Rediscovery is only warranted when the device is unreachable at the
    TCP level. A Modbus error means the device is reachable but the
    protocol exchange failed.
    """
    client = MagicMock()
    client.async_get_data = AsyncMock(side_effect=AirfiApiClientModbusError("bad response"))
    client.async_get_lookup_registers = AsyncMock(return_value=[0, 381, 300])

    coordinator = AirfiDataUpdateCoordinator(
        hass=hass,
        logger=MagicMock(),
        name=DOMAIN,
        config_entry=config_entry,
        update_interval=None,
        always_update=False,
    )
    config_entry.runtime_data = AirfiData(
        client=client,
        coordinator=coordinator,
        integration=mock_integration,
    )

    with (
        patch(
            "custom_components.airfi_home.coordinator.base.AirfiDiscoveryService.async_scan",
            new=AsyncMock(return_value=[]),
        ) as scan_mock,
        patch(
            "custom_components.airfi_home.coordinator.base.should_try_rediscovery",
            return_value=False,
        ),
    ):
        update_method = AirfiDataUpdateCoordinator.__dict__["_async_update_data"].__get__(
            coordinator,
            AirfiDataUpdateCoordinator,
        )
        with pytest.raises(UpdateFailed):
            await update_method()

    scan_mock.assert_not_awaited()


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
        client.update_host = MagicMock()
        client.set_register_profile = MagicMock()
    coordinator = AirfiDataUpdateCoordinator(
        hass=hass,
        logger=MagicMock(),
        name=DOMAIN,
        config_entry=config_entry,
        update_interval=None,
        always_update=False,
    )
    config_entry.runtime_data = AirfiData(
        client=client,
        coordinator=coordinator,
        integration=mock_integration,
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
    """Test that async_initial_setup raises ConfigEntryNotReady when lookup fails and rediscovery fails."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_lookup_registers = AsyncMock(side_effect=AirfiApiClientConnectionError("timeout"))

    with (
        patch(
            "custom_components.airfi_home.coordinator.base.AirfiDiscoveryService.async_scan",
            new=AsyncMock(return_value=[]),
        ),
        pytest.raises(ConfigEntryNotReady),
    ):
        await _call_setup(coordinator)


@pytest.mark.unit
async def test_async_setup_rediscovers_on_connection_error(hass, config_entry, mock_integration) -> None:
    """Test that async_initial_setup tries rediscovery on connection error and retries lookup."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    # First call fails, second succeeds after rediscovery
    client.async_get_lookup_registers = AsyncMock(side_effect=[AirfiApiClientConnectionError("timeout"), [0, 381, 300]])

    discovered = AirfiDiscoveredDevice(host="192.168.1.99", serial=12345678, model_id=1)

    with (
        patch(
            "custom_components.airfi_home.coordinator.base.AirfiDiscoveryService.async_scan",
            new=AsyncMock(return_value=[discovered]),
        ),
        patch.object(hass.config_entries, "async_update_entry"),
        patch.object(coordinator.feature_manager, "initialize"),
        patch.object(coordinator.feature_manager, "get_register_lengths", return_value=(42, 59)),
    ):
        coordinator.feature_manager.firmware_version = "3.8.1"
        coordinator.feature_manager.modbus_register_version = "3.0.0"
        await _call_setup(coordinator)

    assert client.async_get_lookup_registers.await_count == 2


@pytest.mark.unit
async def test_async_setup_rediscovery_succeeds_but_retry_fails(hass, config_entry, mock_integration) -> None:
    """Test that async_initial_setup raises ConfigEntryNotReady when retry after rediscovery also fails."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_lookup_registers = AsyncMock(side_effect=AirfiApiClientConnectionError("timeout"))

    discovered = AirfiDiscoveredDevice(host="192.168.1.99", serial=12345678, model_id=1)

    with (
        patch(
            "custom_components.airfi_home.coordinator.base.AirfiDiscoveryService.async_scan",
            new=AsyncMock(return_value=[discovered]),
        ),
        patch.object(hass.config_entries, "async_update_entry"),
        pytest.raises(ConfigEntryNotReady),
    ):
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
async def test_async_setup_modbus_error_does_not_trigger_rediscovery(hass, config_entry, mock_integration) -> None:
    """Test that a Modbus protocol error in setup does not attempt rediscovery."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_lookup_registers = AsyncMock(side_effect=AirfiApiClientModbusError("bad response"))

    with pytest.raises(ConfigEntryNotReady):
        await _call_setup(coordinator)


# ---------------------------------------------------------------------------
# _async_update_data — recovery retry failure
# ---------------------------------------------------------------------------


@pytest.mark.unit
async def test_async_update_data_recovery_retry_fails_with_connection_error(
    hass, config_entry, mock_integration
) -> None:
    """Test UpdateFailed is raised with rediscovery key when post-recovery fetch fails."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_data = AsyncMock(side_effect=AirfiApiClientConnectionError("timeout"))

    discovered = AirfiDiscoveredDevice(host="192.168.1.99", serial=12345678, model_id=1)
    coordinator._connection_lost_at = asyncio.get_running_loop().time() - RECOVERY_TRIGGER_SECONDS - 1  # noqa: SLF001

    with (
        patch(
            "custom_components.airfi_home.coordinator.base.AirfiDiscoveryService.async_scan",
            new=AsyncMock(return_value=[discovered]),
        ),
        patch.object(hass.config_entries, "async_update_entry"),
        pytest.raises(UpdateFailed),
    ):
        await _call_update(coordinator)


@pytest.mark.unit
async def test_async_update_data_recovery_retry_fails_with_modbus_error(hass, config_entry, mock_integration) -> None:
    """Test UpdateFailed when post-recovery fetch returns Modbus error."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    client.async_get_data = AsyncMock(
        side_effect=[
            AirfiApiClientConnectionError("timeout"),
            AirfiApiClientModbusError("bad register"),
        ]
    )

    discovered = AirfiDiscoveredDevice(host="192.168.1.99", serial=12345678, model_id=1)
    coordinator._connection_lost_at = asyncio.get_running_loop().time() - RECOVERY_TRIGGER_SECONDS - 1  # noqa: SLF001

    with (
        patch(
            "custom_components.airfi_home.coordinator.base.AirfiDiscoveryService.async_scan",
            new=AsyncMock(return_value=[discovered]),
        ),
        patch.object(hass.config_entries, "async_update_entry"),
        pytest.raises(UpdateFailed),
    ):
        await _call_update(coordinator)


@pytest.mark.unit
async def test_async_update_data_success_restores_connection(hass, config_entry, mock_integration) -> None:
    """Test that a successful data fetch resets recovery state."""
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
    coordinator._recovery_state = RecoveryState.RECOVERING  # noqa: SLF001

    result = await _call_update(coordinator)
    assert result.firmware_version == "3.8.1"
    assert coordinator._connection_lost_at is None  # noqa: SLF001
    assert coordinator._recovery_state == RecoveryState.IDLE  # noqa: SLF001


# ---------------------------------------------------------------------------
# _async_on_connection_lost — thresholds
# ---------------------------------------------------------------------------


@pytest.mark.unit
async def test_connection_lost_triggers_recovery_after_threshold(hass, config_entry, mock_integration) -> None:
    """Test that recovery mode activates after RECOVERY_TRIGGER_SECONDS."""
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    loop = asyncio.get_running_loop()
    coordinator._connection_lost_at = loop.time() - RECOVERY_TRIGGER_SECONDS - 1  # noqa: SLF001

    coordinator._async_on_connection_lost()  # noqa: SLF001

    assert coordinator._recovery_state == RecoveryState.RECOVERING  # noqa: SLF001


@pytest.mark.unit
async def test_connection_lost_raises_issue_after_issue_threshold(hass, config_entry, mock_integration) -> None:
    """Test that a repair issue is created after RECOVERY_ISSUE_SECONDS."""
    config_entry.add_to_hass(hass)
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    loop = asyncio.get_running_loop()
    coordinator._connection_lost_at = loop.time() - RECOVERY_ISSUE_SECONDS - 1  # noqa: SLF001
    coordinator._recovery_state = RecoveryState.RECOVERING  # noqa: SLF001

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
    """Test that connection restored resets all recovery fields."""
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    coordinator._connection_lost_at = asyncio.get_running_loop().time() - 100  # noqa: SLF001
    coordinator._recovery_state = RecoveryState.RECOVERING  # noqa: SLF001

    coordinator._async_on_connection_restored()  # noqa: SLF001

    assert coordinator._connection_lost_at is None  # noqa: SLF001
    assert coordinator._recovery_state == RecoveryState.IDLE  # noqa: SLF001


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


@pytest.mark.unit
async def test_connection_restored_noop_when_idle(hass, config_entry, mock_integration) -> None:
    """Test that connection restored is a no-op when already idle."""
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)

    coordinator._async_on_connection_restored()  # noqa: SLF001

    assert coordinator._connection_lost_at is None  # noqa: SLF001
    assert coordinator._recovery_state == RecoveryState.IDLE  # noqa: SLF001


# ---------------------------------------------------------------------------
# _async_try_recover_host — edge cases
# ---------------------------------------------------------------------------


@pytest.mark.unit
async def test_recover_host_returns_false_when_not_recovering(hass, config_entry, mock_integration) -> None:
    """Test that recover_host is a no-op when not in recovery state."""
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    assert coordinator._recovery_state == RecoveryState.IDLE  # noqa: SLF001

    result = await coordinator._async_try_recover_host()  # noqa: SLF001
    assert result is False


@pytest.mark.unit
async def test_recover_host_returns_false_when_no_serial(hass, config_entry, mock_integration) -> None:
    """Test that recover_host returns False when serial is not in config."""
    config_entry.add_to_hass(hass)
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    coordinator._recovery_state = RecoveryState.RECOVERING  # noqa: SLF001

    hass.config_entries.async_update_entry(config_entry, data={CONF_HOST: "192.168.1.10"})

    result = await coordinator._async_try_recover_host()  # noqa: SLF001
    assert result is False


@pytest.mark.unit
async def test_recover_host_respects_cooldown(hass, config_entry, mock_integration) -> None:
    """Test that recover_host skips when cooldown has not elapsed."""
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    coordinator._recovery_state = RecoveryState.RECOVERING  # noqa: SLF001
    coordinator._last_rediscovery_attempt = asyncio.get_running_loop().time()  # noqa: SLF001

    result = await coordinator._async_try_recover_host()  # noqa: SLF001
    assert result is False


@pytest.mark.unit
async def test_recover_host_uses_the_address_the_listener_heard(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    mock_integration: MagicMock,
    announce: Callable[..., None],
) -> None:
    """When the running listener heard the unit at a new address, recovery takes it from there without a scan."""
    coordinator, client = _make_coordinator(hass, config_entry, mock_integration)
    coordinator._recovery_state = RecoveryState.RECOVERING  # noqa: SLF001
    hass.data[DATA_DISCOVERY_LISTENER] = AirfiDiscoveryListener(hass, lambda _device: None)
    announce("192.168.1.99", 12345678)

    with (
        patch(
            "custom_components.airfi_home.coordinator.base.AirfiDiscoveryService.async_scan", new=AsyncMock()
        ) as scan,
        patch.object(hass.config_entries, "async_update_entry"),
    ):
        assert await coordinator._async_try_recover_host()  # noqa: SLF001

    scan.assert_not_awaited()
    client.update_host.assert_called_once_with("192.168.1.99")


@pytest.mark.unit
async def test_recover_host_returns_false_same_ip(hass, config_entry, mock_integration) -> None:
    """Test that recover_host returns False when discovered IP matches current."""
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    coordinator._recovery_state = RecoveryState.RECOVERING  # noqa: SLF001

    discovered = AirfiDiscoveredDevice(host="192.168.1.10", serial=12345678, model_id=1)

    with patch(
        "custom_components.airfi_home.coordinator.base.AirfiDiscoveryService.async_scan",
        new=AsyncMock(return_value=[discovered]),
    ):
        result = await coordinator._async_try_recover_host()  # noqa: SLF001

    assert result is False


@pytest.mark.unit
async def test_recover_host_returns_false_no_match(hass, config_entry, mock_integration) -> None:
    """Test that recover_host returns False when no matching serial found."""
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    coordinator._recovery_state = RecoveryState.RECOVERING  # noqa: SLF001

    discovered = AirfiDiscoveredDevice(host="192.168.1.99", serial=99999, model_id=1)

    with patch(
        "custom_components.airfi_home.coordinator.base.AirfiDiscoveryService.async_scan",
        new=AsyncMock(return_value=[discovered]),
    ):
        result = await coordinator._async_try_recover_host()  # noqa: SLF001

    assert result is False


@pytest.mark.unit
@pytest.mark.parametrize(
    ("serial", "logged_as"),
    [
        pytest.param(12345678, "***5678", id="long-serial-keeps-last-four"),
        pytest.param(12345, "**REDACTED**", id="short-serial-fully-masked"),
    ],
)
async def test_recover_host_log_masks_the_serial_number(
    hass: HomeAssistant,
    mock_integration: MagicMock,
    caplog: pytest.LogCaptureFixture,
    serial: int,
    logged_as: str,
) -> None:
    """Test that the warning about a unit found at a new IP does not print its full serial number."""
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "192.168.1.10", CONF_SERIAL_NUMBER: str(serial)},
        unique_id=str(serial),
    )
    config_entry.add_to_hass(hass)
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    coordinator._recovery_state = RecoveryState.RECOVERING  # noqa: SLF001
    discovered = AirfiDiscoveredDevice(host="192.168.1.99", serial=serial, model_id=1)

    with (
        patch(
            "custom_components.airfi_home.coordinator.base.AirfiDiscoveryService.async_scan",
            new=AsyncMock(return_value=[discovered]),
        ),
        patch.object(hass.config_entries, "async_update_entry"),
    ):
        assert await coordinator._async_try_recover_host()  # noqa: SLF001

    assert f"Recovered Airfi device {logged_as} at new IP 192.168.1.99 (was 192.168.1.10)" in caplog.text
    assert str(serial) not in caplog.text


@pytest.mark.unit
async def test_recover_host_returns_false_on_oserror(hass, config_entry, mock_integration) -> None:
    """Test that OSError during discovery scan is treated as rediscovery not available."""
    coordinator, _ = _make_coordinator(hass, config_entry, mock_integration)
    coordinator._recovery_state = RecoveryState.RECOVERING  # noqa: SLF001

    with patch(
        "custom_components.airfi_home.coordinator.base.AirfiDiscoveryService.async_scan",
        new=AsyncMock(side_effect=OSError("Address already in use")),
    ):
        result = await coordinator._async_try_recover_host()  # noqa: SLF001

    assert result is False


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

    with patch.object(AirfiDiscoveryService, "async_scan", AsyncMock(return_value=[])):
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
        translation_placeholders={"name": entry.title},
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

    with patch.object(AirfiDiscoveryService, "async_scan", AsyncMock(return_value=[])):
        await hass.config_entries.async_reload(init_integration.entry_id)
        await hass.async_block_till_done()

    assert init_integration.state is ConfigEntryState.SETUP_RETRY
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is not None
