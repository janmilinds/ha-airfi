"""Shared fixtures for Airfi tests."""

from collections.abc import Callable, Coroutine, Generator
from datetime import timedelta
import logging
import socket
import struct
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from freezegun.api import FrozenDateTimeFactory
from pymodbus.exceptions import ModbusIOException
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.airfi_home.api import AirfiApiClient, AirfiFirmwareRelease
from custom_components.airfi_home.api.client import DEFAULT_MODBUS_ID
from custom_components.airfi_home.api.registers import (
    CARBON_DIOXIDE,
    CARBON_DIOXIDE_BOOST_LIMIT,
    CARBON_DIOXIDE_BOOST_LIMIT_DEFAULT,
)
from custom_components.airfi_home.const import (
    CONF_MODBUS_ID,
    CONF_MODEL_NAME,
    CONF_SERIAL_NUMBER,
    DISCOVERY_DEVICE_PORT,
    DISCOVERY_MULTICAST_PORT,
    DOMAIN,
    UPDATE_INTERVAL,
)
from custom_components.airfi_home.utils.discovery import DATA_DISCOVERY_LISTENER
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

# A unit on firmware 3.1.0 with Modbus register map 2.7.0, which supports every feature.
LOOKUP_REGISTERS = [100, 310, 270]
INPUT_REGISTER_COUNT = 42
HOLDING_REGISTER_COUNT = 59
INPUT_REGISTERS = [*LOOKUP_REGISTERS, *[0] * (INPUT_REGISTER_COUNT - len(LOOKUP_REGISTERS))]
HOLDING_REGISTERS = [0] * HOLDING_REGISTER_COUNT
MAP_2_9_INPUT_REGISTER_COUNT = 47
MAP_2_9_HOLDING_REGISTER_COUNT = 65
MAP_3_4_INPUT_REGISTER_COUNT = 50
MAP_3_4_HOLDING_REGISTER_COUNT = 68


@pytest.fixture(autouse=True)
def fail_on_deprecation_report(caplog: pytest.LogCaptureFixture) -> Generator[None]:
    """Fail a test when Home Assistant logs a deprecation this integration caused."""
    yield
    reports = [
        message
        for when in ("setup", "call", "teardown")
        for record in caplog.get_records(when)
        if record.levelno >= logging.WARNING
        and DOMAIN in (message := record.getMessage())
        and message.startswith(("Detected that custom integration", "The deprecated"))
    ]
    assert not reports, "\n".join(reports)


def _unconnected_socket() -> socket.socket:
    """Return a socket that never receives anything."""
    sock, peer = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
    peer.close()
    sock.setblocking(False)
    return sock


@pytest.fixture(autouse=True)
def discovery_socket() -> Generator[MagicMock]:
    """Keep the discovery listener and the scans off the network; `announce` feeds the listener instead."""
    with patch(
        "custom_components.airfi_home.utils.discovery.create_discovery_socket",
        side_effect=_unconnected_socket,
    ) as create:
        yield create


@pytest.fixture(autouse=True)
def latest_firmware() -> Generator[AsyncMock]:
    """Keep the firmware check off the network; the newest firmware is the one the patched unit runs."""
    with patch(
        "custom_components.airfi_home.coordinator.firmware.async_get_latest_firmware",
        AsyncMock(return_value=AirfiFirmwareRelease("3.1.0")),
    ) as get_latest_firmware:
        yield get_latest_firmware


@pytest.fixture
def announce(hass: HomeAssistant) -> Callable[..., None]:
    """
    Hand the running discovery listener an announcement, as the network would deliver it.

    Returns:
        A function taking the announced IP address, the serial number and the model ID.

    """

    def _announce(host: str, serial: int, model_id: int = 1) -> None:
        packet = socket.inet_aton(host)[::-1] + struct.pack("<HI", DISCOVERY_DEVICE_PORT, serial) + bytes([0, model_id])
        hass.data[DATA_DISCOVERY_LISTENER].datagram_received(packet, (host, DISCOVERY_MULTICAST_PORT))

    return _announce


@pytest.fixture
def model_name() -> str | None:
    """Return the model name in the config entry; parametrize it to set up another model, None for an entry without."""
    return "Model 60 L"


@pytest.fixture
def config_entry(model_name: str | None) -> MockConfigEntry:
    """Create a mock config entry for Airfi."""
    model = {} if model_name is None else {CONF_MODEL_NAME: model_name}
    return MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: "192.168.1.10",
            CONF_SERIAL_NUMBER: "12345678",
            **model,
            CONF_MODBUS_ID: DEFAULT_MODBUS_ID,
            CONF_NAME: "Airfi Model 60 L",
        },
        unique_id="12345678",
        title="Model 60 L 12345678",
        minor_version=2,
    )


@pytest.fixture
def mock_api() -> Generator[SimpleNamespace]:
    """Patch the client with a unit that answers with every register and accepts every write."""
    data = {
        "firmware_version": "3.1.0",
        "modbus_register_version": "2.7.0",
        "input_registers": list(INPUT_REGISTERS),
        "holding_registers": list(HOLDING_REGISTERS),
    }
    with (
        patch.object(
            AirfiApiClient, "async_get_lookup_registers", AsyncMock(return_value=LOOKUP_REGISTERS)
        ) as get_lookup_registers,
        patch.object(AirfiApiClient, "async_get_data", AsyncMock(return_value=data)) as get_data,
        patch.object(AirfiApiClient, "async_write_holding_register", AsyncMock()) as write_holding_register,
    ):
        yield SimpleNamespace(
            get_lookup_registers=get_lookup_registers,
            get_data=get_data,
            write_holding_register=write_holding_register,
        )


async def _async_set_up(hass: HomeAssistant, config_entry: MockConfigEntry) -> MockConfigEntry:
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry


def _set_registers(mock_api: SimpleNamespace, table: str, values: dict[int, int]) -> None:
    registers = mock_api.get_data.return_value[table]
    for address, value in values.items():
        registers[address - 1] = value


@pytest.fixture
def set_up_with_input_registers(
    hass: HomeAssistant, mock_api: SimpleNamespace, config_entry: MockConfigEntry
) -> Callable[[dict[int, int]], Coroutine[None, None, None]]:
    """
    Set the integration up from a unit whose input registers hold the given values.

    Returns:
        A coroutine function taking the values by register address.

    """

    async def _set_up(values: dict[int, int]) -> None:
        _set_registers(mock_api, "input_registers", values)
        assert (await _async_set_up(hass, config_entry)).state is ConfigEntryState.LOADED

    return _set_up


@pytest.fixture
def set_up_with_holding_registers(
    hass: HomeAssistant, mock_api: SimpleNamespace, config_entry: MockConfigEntry
) -> Callable[[dict[int, int]], Coroutine[None, None, None]]:
    """
    Set the integration up from a unit whose holding registers hold the given values.

    Returns:
        A coroutine function taking the values by register address.

    """

    async def _set_up(values: dict[int, int]) -> None:
        _set_registers(mock_api, "holding_registers", values)
        assert (await _async_set_up(hass, config_entry)).state is ConfigEntryState.LOADED

    return _set_up


@pytest.fixture
def poll_unit(hass: HomeAssistant, config_entry: MockConfigEntry) -> Callable[[], Coroutine[None, None, None]]:
    """
    Poll the set-up unit now, for a test that changed what it answers.

    Returns:
        A coroutine function taking nothing.

    """

    async def _poll() -> None:
        await config_entry.runtime_data.coordinator.async_refresh()
        await hass.async_block_till_done()

    return _poll


@pytest.fixture
def advance(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> Callable[..., Coroutine[None, None, None]]:
    """
    Let time pass, which runs the poll that is due by then.

    Returns:
        A coroutine function taking the seconds, by default until the next poll.

    """

    async def _advance(seconds: float = UPDATE_INTERVAL.total_seconds()) -> None:
        freezer.tick(timedelta(seconds=seconds))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    return _advance


@pytest.fixture
def emergency_stop(mock_api: SimpleNamespace) -> Callable[..., None]:
    """
    Run the unit at speed 3, and turn its emergency stop on or off in every register that shows it.

    Returns:
        A function taking `on` as a keyword.

    """

    def _switch(*, on: bool) -> None:
        _set_registers(mock_api, "input_registers", {17: int(on)})
        _set_registers(mock_api, "holding_registers", {1: 0 if on else 3, 2: int(on)})

    _switch(on=False)
    return _switch


@pytest.fixture
def writes_reach_unit(mock_api: SimpleNamespace) -> None:
    """Let the patched unit store each write, so that only a poll after the write reports the new value."""

    async def _write(address: int, value: int) -> None:
        _set_registers(mock_api, "holding_registers", {address: value})

    mock_api.write_holding_register.side_effect = _write


@pytest.fixture
def entity_id_of(entity_registry: er.EntityRegistry, config_entry: MockConfigEntry) -> Callable[[str, str], str]:
    """
    Look up the entity ID of an entity the set-up integration created.

    Returns:
        A function taking the entity's platform and its description's key.

    """

    def _entity_id_of(platform: str, key: str) -> str:
        entity_id = entity_registry.async_get_entity_id(platform, DOMAIN, f"{config_entry.unique_id}_{key}")
        assert entity_id is not None
        return entity_id

    return _entity_id_of


@pytest.fixture
def poll_input_registers(
    mock_api: SimpleNamespace, poll_unit: Callable[[], Coroutine[None, None, None]]
) -> Callable[[dict[int, int]], Coroutine[None, None, None]]:
    """
    Let the set-up unit report new input register values, and poll them.

    Returns:
        A coroutine function taking the values by register address.

    """

    async def _poll(values: dict[int, int]) -> None:
        _set_registers(mock_api, "input_registers", values)
        await poll_unit()

    return _poll


@pytest.fixture
def modbus_unit() -> Generator[SimpleNamespace]:
    """
    Patch the Modbus connection with a supported unit that answers only to its own Modbus ID.

    Like a real unit, it stays silent towards any other ID. Set `modbus_id` to change the ID it answers to, and
    `input_registers` or `holding_registers` to change what it holds. `connection` is the patched pymodbus client, for
    asserting what was sent, and `factory` the patched class, for asserting where it connected.
    """
    unit = SimpleNamespace(
        modbus_id=DEFAULT_MODBUS_ID,
        input_registers=INPUT_REGISTERS,
        holding_registers=HOLDING_REGISTERS,
        connection=MagicMock(),
    )

    def _reader(register_type: str) -> Callable[..., Coroutine[None, None, MagicMock]]:
        async def _read(address: int, *, count: int, device_id: int) -> MagicMock:
            if device_id != unit.modbus_id:
                raise ModbusIOException("No response received after 0 retries")
            registers = getattr(unit, register_type)
            return MagicMock(
                isError=MagicMock(return_value=False), registers=registers[address - 1 : address - 1 + count]
            )

        return _read

    unit.connection.connect = AsyncMock(return_value=True)
    unit.connection.read_input_registers = AsyncMock(side_effect=_reader("input_registers"))
    unit.connection.read_holding_registers = AsyncMock(side_effect=_reader("holding_registers"))
    unit.connection.write_register = AsyncMock(return_value=MagicMock(isError=MagicMock(return_value=False)))
    with patch(
        "custom_components.airfi_home.api.client.AsyncModbusTcpClient", return_value=unit.connection
    ) as unit.factory:
        yield unit


@pytest.fixture
def immediate_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    """Send a lost write again without the delay."""
    monkeypatch.setattr("custom_components.airfi_home.api.client.WRITE_RETRY_DELAY_SECONDS", 0)


@pytest.fixture
async def init_integration(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    config_entry: MockConfigEntry,
) -> MockConfigEntry:
    """
    Set up the integration from a config entry.

    Returns:
        The config entry, now loaded.

    """
    return await _async_set_up(hass, config_entry)


def _use_register_map(
    api: SimpleNamespace, version: str, lookup_registers: list[int], input_count: int, holding_count: int
) -> SimpleNamespace:
    api.get_lookup_registers.return_value = lookup_registers
    data = api.get_data.return_value
    data["modbus_register_version"] = version
    data["input_registers"] = [*lookup_registers, *[0] * (input_count - len(lookup_registers))]
    data["holding_registers"] = [0] * holding_count
    return api


@pytest.fixture
def map_2_9_api(mock_api: SimpleNamespace) -> SimpleNamespace:
    """Turn the patched unit into one on register map 2.9, a map with the boost registers."""
    return _use_register_map(
        mock_api, "2.9.0", [100, 381, 290], MAP_2_9_INPUT_REGISTER_COUNT, MAP_2_9_HOLDING_REGISTER_COUNT
    )


@pytest.fixture
def carbon_dioxide_reading() -> int:
    """Return the carbon dioxide reading of the map 3.4 unit: 0, as on a unit without the sensor.

    Parametrize it to give the unit a reading.
    """
    return 0


@pytest.fixture
def map_3_4_api(mock_api: SimpleNamespace, carbon_dioxide_reading: int) -> SimpleNamespace:
    """Turn the patched unit into one on register map 3.4, the first with the carbon dioxide reading."""
    api = _use_register_map(
        mock_api, "3.4.0", [100, 433, 340], MAP_3_4_INPUT_REGISTER_COUNT, MAP_3_4_HOLDING_REGISTER_COUNT
    )
    data = api.get_data.return_value
    data["input_registers"][CARBON_DIOXIDE.address - 1] = carbon_dioxide_reading
    data["holding_registers"][CARBON_DIOXIDE_BOOST_LIMIT.address - 1] = CARBON_DIOXIDE_BOOST_LIMIT_DEFAULT
    return api


@pytest.fixture
async def init_map_3_4_integration(
    hass: HomeAssistant,
    map_3_4_api: SimpleNamespace,
    config_entry: MockConfigEntry,
) -> MockConfigEntry:
    """
    Set up the integration for a unit on register map 3.4.

    Returns:
        The config entry, now loaded.

    """
    return await _async_set_up(hass, config_entry)


@pytest.fixture
async def init_map_2_9_integration(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    config_entry: MockConfigEntry,
) -> MockConfigEntry:
    """
    Set up the integration for a unit on register map 2.9.

    Returns:
        The config entry, now loaded.

    """
    return await _async_set_up(hass, config_entry)


@pytest.fixture
def report_holding_register(
    hass: HomeAssistant,
    map_2_9_api: SimpleNamespace,
    init_map_2_9_integration: MockConfigEntry,
) -> Callable[[int, int], Coroutine[None, None, None]]:
    """
    Let the register map 2.9 unit report a new holding register value, and poll it.

    Returns:
        A coroutine function taking the register address and its new value.

    """

    async def _report(address: int, value: int) -> None:
        map_2_9_api.get_data.return_value["holding_registers"][address - 1] = value
        await init_map_2_9_integration.runtime_data.coordinator.async_refresh()
        await hass.async_block_till_done()

    return _report


@pytest.fixture
def report_input_register(
    hass: HomeAssistant,
    map_3_4_api: SimpleNamespace,
    init_map_3_4_integration: MockConfigEntry,
) -> Callable[[int, int], Coroutine[None, None, None]]:
    """
    Let the register map 3.4 unit report a new input register value, and poll it.

    Returns:
        A coroutine function taking the register address and its new value.

    """

    async def _report(address: int, value: int) -> None:
        map_3_4_api.get_data.return_value["input_registers"][address - 1] = value
        await init_map_3_4_integration.runtime_data.coordinator.async_refresh()
        await hass.async_block_till_done()

    return _report


@pytest.fixture
def mock_integration() -> MagicMock:
    """Create a mock integration object for runtime data."""
    return MagicMock()
