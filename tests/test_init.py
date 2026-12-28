"""Tests for the Airfi integration __init__.py."""

from types import MappingProxyType, SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.airfi_home import async_setup_entry, async_unload_entry

# Force coverage of re-export shim
import custom_components.airfi_home.config_flow  # noqa: F401
from custom_components.airfi_home.const import (
    CONF_MODBUS_ID,
    CONF_MODEL_NAME,
    CONF_SERIAL_NUMBER,
    DOMAIN,
    UPDATE_INTERVAL,
)
from custom_components.airfi_home.utils import unit_name
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.discovery_flow import DiscoveryKey
from homeassistant.setup import async_setup_component


@pytest.fixture
def entry(hass) -> MockConfigEntry:
    """Create and register a config entry for setUp tests."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: "192.168.1.10",
            CONF_SERIAL_NUMBER: "AIRFI-12345",
            CONF_MODBUS_ID: 1,
        },
        unique_id="airfi-12345",
        title="Airfi AIRFI-12345",
    )
    entry.add_to_hass(hass)
    return entry


@pytest.mark.integration
async def test_async_setup_returns_true(hass: HomeAssistant) -> None:
    """The integration sets up with no YAML configuration, as a config-entry-only integration."""
    assert await async_setup_component(hass, DOMAIN, {})


@pytest.mark.unit
async def test_async_setup_entry_creates_runtime_data(hass, entry) -> None:
    """Test that async_setup_entry initialises client, coordinator and platforms."""
    with (
        patch(
            "custom_components.airfi_home.AirfiDataUpdateCoordinator.async_initial_setup",
            new=AsyncMock(),
        ),
        patch(
            "custom_components.airfi_home.AirfiDataUpdateCoordinator.async_config_entry_first_refresh",
            new=AsyncMock(),
        ),
        patch("custom_components.airfi_home.async_get_loaded_integration", return_value=MagicMock()),
        patch.object(hass.config_entries, "async_forward_entry_setups", new=AsyncMock()) as fwd,
    ):
        await async_setup_entry(hass, entry)

    assert entry.runtime_data is not None
    assert entry.runtime_data.client is not None
    assert entry.runtime_data.coordinator is not None
    fwd.assert_awaited_once()


@pytest.mark.unit
async def test_async_unload_entry_unloads_platforms(hass, entry) -> None:
    """Test that async_unload_entry delegates to async_unload_platforms."""
    with (
        patch(
            "custom_components.airfi_home.AirfiDataUpdateCoordinator.async_initial_setup",
            new=AsyncMock(),
        ),
        patch(
            "custom_components.airfi_home.AirfiDataUpdateCoordinator.async_config_entry_first_refresh",
            new=AsyncMock(),
        ),
        patch("custom_components.airfi_home.async_get_loaded_integration", return_value=MagicMock()),
        patch.object(hass.config_entries, "async_forward_entry_setups", new=AsyncMock()),
    ):
        await async_setup_entry(hass, entry)

    with patch.object(hass.config_entries, "async_unload_platforms", new=AsyncMock(return_value=True)) as unload_mock:
        await async_unload_entry(hass, entry)

    unload_mock.assert_awaited_once()


@pytest.mark.unit
async def test_async_unload_entry_raises_when_a_platform_fails(hass, entry) -> None:
    """A platform that cannot be unloaded fails the unload instead of reporting success."""
    with (
        patch.object(hass.config_entries, "async_unload_platforms", new=AsyncMock(return_value=False)),
        pytest.raises(ConfigEntryError),
    ):
        await async_unload_entry(hass, entry)


@pytest.mark.integration
async def test_changed_address_reloads_the_entry_once(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """Home Assistant stores the discovery key of an announced address as a second change while the reload runs."""
    with patch.object(hass.config_entries, "async_reload", wraps=hass.config_entries.async_reload) as reload_mock:
        hass.config_entries.async_update_entry(
            init_integration, data={**init_integration.data, CONF_HOST: "192.168.1.77"}
        )
        hass.config_entries.async_update_entry(
            init_integration,
            discovery_keys=MappingProxyType({DOMAIN: (DiscoveryKey(domain=DOMAIN, key="12345678", version=1),)}),
        )
        await hass.async_block_till_done()

    reload_mock.assert_awaited_once_with(init_integration.entry_id)
    assert init_integration.state is ConfigEntryState.LOADED


@pytest.mark.integration
@pytest.mark.parametrize("change", [{"title": "Something else"}, {"pref_disable_new_entities": True}])
async def test_change_that_is_not_in_the_data_does_not_reload_the_entry(
    hass: HomeAssistant, init_integration: MockConfigEntry, change: dict[str, Any]
) -> None:
    """A reload would make every entity unavailable and start the timers of the repair issues again."""
    with patch.object(hass.config_entries, "async_reload", new=AsyncMock()) as reload_mock:
        hass.config_entries.async_update_entry(init_integration, **change)
        await hass.async_block_till_done()

    reload_mock.assert_not_awaited()


@pytest.mark.unit
async def test_async_setup_entry_raises_on_first_refresh_failure(hass, entry) -> None:
    """Test that async_setup_entry raises ConfigEntryNotReady when first refresh fails."""
    with (
        patch(
            "custom_components.airfi_home.AirfiDataUpdateCoordinator.async_initial_setup",
            new=AsyncMock(),
        ),
        patch(
            "custom_components.airfi_home.AirfiDataUpdateCoordinator.async_config_entry_first_refresh",
            new=AsyncMock(side_effect=ConfigEntryNotReady()),
        ),
        patch("custom_components.airfi_home.async_get_loaded_integration", return_value=MagicMock()),
        pytest.raises(ConfigEntryNotReady) as exc,
    ):
        await async_setup_entry(hass, entry)

    assert getattr(exc.value, "translation_key", None) == "first_refresh_failed"


@pytest.mark.integration
async def test_unit_is_polled_at_the_fixed_interval(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    mock_api: SimpleNamespace,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The unit is read again each time the fixed update interval has passed."""
    reads = mock_api.get_data.await_count

    freezer.tick(UPDATE_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert mock_api.get_data.await_count == reads + 1


@pytest.mark.unit
async def test_entry_has_no_options(init_integration: MockConfigEntry) -> None:
    """The entry offers no options dialog, since the update interval is fixed."""
    assert not init_integration.supports_options


@pytest.mark.integration
async def test_unit_is_read_with_the_stored_modbus_id(
    hass: HomeAssistant, modbus_unit: SimpleNamespace, config_entry: MockConfigEntry
) -> None:
    """An entry that stores a Modbus ID sends every request to it."""
    modbus_unit.modbus_id = 5
    config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(config_entry, data={**config_entry.data, CONF_MODBUS_ID: 5})
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert config_entry.state is ConfigEntryState.LOADED
    assert {call.kwargs["device_id"] for call in modbus_unit.connection.read_input_registers.call_args_list} == {5}


@pytest.mark.integration
@pytest.mark.usefixtures("mock_api")
async def test_setup_deletes_the_device_connection_sensor_a_beta_left(
    hass: HomeAssistant, config_entry: MockConfigEntry, entity_registry: er.EntityRegistry
) -> None:
    """The sensor is no longer provided, so its registry entry would otherwise stay as unavailable for good."""
    config_entry.add_to_hass(hass)
    left_over = entity_registry.async_get_or_create(
        "binary_sensor", DOMAIN, f"{config_entry.unique_id}_device_connectivity", config_entry=config_entry
    )

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert config_entry.state is ConfigEntryState.LOADED
    assert entity_registry.async_get(left_over.entity_id) is None
    assert hass.states.get(left_over.entity_id) is None


@pytest.mark.integration
@pytest.mark.usefixtures("mock_api")
@pytest.mark.parametrize(
    ("model_name", "title"),
    [
        pytest.param("Model 60 L", "Model 60 L 12345678", id="known-model"),
        pytest.param(None, "Airfi 12345678", id="unknown-model"),
    ],
)
async def test_entry_from_an_earlier_release_keeps_its_name_on_the_device(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
    model_name: str | None,
    title: str,
) -> None:
    """The old title moves to the device, so its entities keep their names, and the entry is titled by model and serial."""
    data = {CONF_HOST: "192.168.1.10", CONF_SERIAL_NUMBER: "12345678", CONF_MODBUS_ID: 1}
    if model_name:
        data[CONF_MODEL_NAME] = model_name
    entry = MockConfigEntry(domain=DOMAIN, data=data, unique_id="12345678", title="Upstairs", minor_version=1)
    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert (entry.version, entry.minor_version) == (1, 2)
    assert entry.title == title
    assert entry.data == {**data, CONF_NAME: "Upstairs"}
    device = device_registry.async_get_device_by_identifier((DOMAIN, "12345678"), entry.entry_id)
    assert device is not None
    assert device.name == "Upstairs"
    assert entity_registry.async_get_entity_id("fan", DOMAIN, "12345678_fan") == "fan.upstairs_ventilation"


@pytest.mark.integration
async def test_renaming_the_entry_leaves_the_device_name(
    hass: HomeAssistant, init_integration: MockConfigEntry, device_registry: dr.DeviceRegistry
) -> None:
    """The title only tells the entries apart; the device keeps its name through the reload."""
    hass.config_entries.async_update_entry(init_integration, title="Something else")
    await hass.config_entries.async_reload(init_integration.entry_id)
    await hass.async_block_till_done()

    device = device_registry.async_get_device_by_identifier((DOMAIN, "12345678"), init_integration.entry_id)
    assert device is not None
    assert device.name == "Airfi Model 60 L"


@pytest.mark.unit
async def test_entry_not_yet_migrated_is_named_by_its_title(hass: HomeAssistant) -> None:
    """An entry an earlier release added, and that has not been set up since, is named by its title."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "192.168.1.10", CONF_SERIAL_NUMBER: "12345678", CONF_MODBUS_ID: 1},
        unique_id="12345678",
        title="Upstairs",
        minor_version=1,
    )
    entry.add_to_hass(hass)

    assert unit_name(hass, entry) == "Upstairs"
