"""
Custom integration to integrate Airfi with Home Assistant.

Connects to an Airfi ventilation unit over Modbus TCP on the local network and
exposes its fan, sensors, switches and setpoints as Home Assistant entities.

For more details about this integration, please refer to:
https://github.com/janmilinds/ha-airfi

For integration development guidelines:
https://developers.home-assistant.io/docs/creating_integration_manifest
"""

from dataclasses import asdict
from typing import TYPE_CHECKING

from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    SOURCE_INTEGRATION_DISCOVERY,
    ConfigEntry,
    ConfigEntryChange,
    ConfigEntryState,
)
from homeassistant.const import CONF_HOST, CONF_NAME, EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import discovery_flow, entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.loader import async_get_loaded_integration

from .api import AirfiApiClient
from .const import CONF_MODBUS_ID, CONF_MODEL_NAME, CONF_SERIAL_NUMBER, DEFAULT_MODBUS_PORT, DOMAIN, LOGGER
from .coordinator import AirfiDataUpdateCoordinator, AirfiFirmwareCoordinator
from .coordinator.base import own_stop_store
from .data import AirfiData
from .utils.discovery import DATA_DISCOVERY_LISTENER, AirfiDiscoveredDevice, AirfiDiscoveryListener, entry_title
from .utils.frontend import async_register_panel_card

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.typing import ConfigType

    from .data import AirfiConfigEntry

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.FAN,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.UPDATE,
]

# This integration is configured via config entries only
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """
    Set up the integration: listen for unit announcements until Home Assistant stops.

    A unit that announces itself is offered under Discovered, or, when it is already set up and announces another
    address than the stored one, has that address stored. A unit whose entry is removed, or no longer ignored, is
    offered again. When an entry cannot be set up while its unit has announced another address, the unit's next
    announcement replaces the stored one; an entry that loads keeps its address.
    The panel card is served and added to every dashboard.
    Home Assistant runs this once the first entry exists; before that, the DHCP matcher in the manifest finds the
    first unit.
    """

    @callback
    def _async_announced(device: AirfiDiscoveredDevice) -> None:
        entry = hass.config_entries.async_entry_for_domain_unique_id(DOMAIN, device.unique_key)
        if entry is not None and entry.data.get(CONF_HOST) == device.host:
            return
        discovery_flow.async_create_flow(
            hass,
            DOMAIN,
            context={"source": SOURCE_INTEGRATION_DISCOVERY},
            data=asdict(device),
            discovery_key=discovery_flow.DiscoveryKey(domain=DOMAIN, key=device.unique_key, version=1),
        )

    listener = AirfiDiscoveryListener(hass, _async_announced)
    hass.data[DATA_DISCOVERY_LISTENER] = listener

    @callback
    def _async_entry_changed(change: ConfigEntryChange, entry: ConfigEntry) -> None:
        if entry.domain != DOMAIN or not entry.unique_id:
            return
        heard = listener.device_with_serial(entry.unique_id)
        if change is ConfigEntryChange.REMOVED or (
            entry.state is ConfigEntryState.SETUP_RETRY
            and heard is not None
            and heard.host != entry.data.get(CONF_HOST)
        ):
            listener.async_forget(entry.unique_id)

    async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, _async_entry_changed)
    await listener.async_start()
    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, listener.async_stop)
    await async_register_panel_card(hass)
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: AirfiConfigEntry) -> None:
    """
    Bring an entry added by an earlier release up to date.

    Version 1.2 keeps the device's name in the entry data, so the title can show the model and serial number without
    renaming the device or its entities.
    """
    if entry.version == 1 and entry.minor_version < 2:
        hass.config_entries.async_update_entry(
            entry,
            title=entry_title(entry.data.get(CONF_MODEL_NAME), entry.data[CONF_SERIAL_NUMBER]),
            data={**entry.data, CONF_NAME: entry.title},
            minor_version=2,
        )
        LOGGER.debug("Migrated config entry %s to version 1.2", entry.entry_id)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AirfiConfigEntry,
) -> None:
    """
    Set up this integration using UI.

    This is called when a config entry is loaded. It:
    1. Creates the API client with device connection details from the config entry
    2. Initializes the DataUpdateCoordinator for data fetching
    3. Performs the first data refresh
    4. Sets up the entity platforms
    5. Reloads the entry when its connection details change

    Data flow in this integration:
    1. Device is discovered automatically or configured manually in config flow
    2. Connection details are stored in the config entry
    3. API Client initialized with connection settings (api/client.py)
    4. Coordinator fetches Modbus data using the client (coordinator/base.py)
    5. Entities access data via self.coordinator.data

    This pattern ensures connection details from setup flow are used throughout
    the integration lifecycle.

    Args:
        hass: The Home Assistant instance.
        entry: The config entry being set up.

    For more information:
    https://developers.home-assistant.io/docs/config_entries_index/#setting-up-an-entry
    """
    _async_remove_connectivity_sensor(hass, entry)

    client = AirfiApiClient(
        host=entry.data[CONF_HOST],
        port=DEFAULT_MODBUS_PORT,
        unit_id=entry.data[CONF_MODBUS_ID],
    )

    coordinator = AirfiDataUpdateCoordinator(hass, entry)

    # Store runtime data
    entry.runtime_data = AirfiData(
        client=client,
        integration=async_get_loaded_integration(hass, entry.domain),
        coordinator=coordinator,
        firmware_coordinator=AirfiFirmwareCoordinator(hass, entry, async_get_clientsession(hass)),
        entry_data=entry.data,
    )

    # https://developers.home-assistant.io/docs/integration_fetching_data#coordinated-single-api-poll-for-data-for-all-entities
    await coordinator.async_initial_setup()
    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryNotReady as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="first_refresh_failed",
            translation_placeholders={"host": entry.data.get(CONF_HOST, "unknown")},
        ) from err

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))


@callback
def _async_remove_connectivity_sensor(hass: HomeAssistant, entry: AirfiConfigEntry) -> None:
    """Delete the Device connection sensor an entry set up by a 2.0.0 beta still has in the entity registry."""
    entity_registry = er.async_get(hass)
    if entity_id := entity_registry.async_get_entity_id(
        Platform.BINARY_SENSOR, DOMAIN, f"{entry.unique_id}_device_connectivity"
    ):
        entity_registry.async_remove(entity_id)


async def async_unload_entry(
    hass: HomeAssistant,
    entry: AirfiConfigEntry,
) -> None:
    """
    Unload a config entry.

    This is called when the integration is being removed or reloaded.
    It unloads the platform entities; the update listener is removed by the
    entry's unload callbacks.

    Args:
        hass: The Home Assistant instance.
        entry: The config entry being unloaded.

    Raises:
        ConfigEntryError: A platform could not be unloaded.

    For more information:
    https://developers.home-assistant.io/docs/config_entries_index/#unloading-entries
    """
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: AirfiConfigEntry) -> None:
    """Delete what is stored for a removed entry."""
    await own_stop_store(hass, entry.entry_id).async_remove()


async def async_reload_entry(
    hass: HomeAssistant,
    entry: AirfiConfigEntry,
) -> None:
    """
    Reload the config entry when its data has changed.

    The data changes with a new address or Modbus ID from reconfiguring, a repair, or an announcement from another
    address. Home Assistant also calls this for changes that need no reload, such as a new title, and calls it a second
    time when it stores the discovery key of an announced address.

    Args:
        hass: The Home Assistant instance.
        entry: The config entry being reloaded.

    For more information:
    https://developers.home-assistant.io/docs/config_entries_index/#reloading-entries
    """
    if entry.data == entry.runtime_data.entry_data:
        return
    entry.runtime_data.entry_data = entry.data
    await hass.config_entries.async_reload(entry.entry_id)
