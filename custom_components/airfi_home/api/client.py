"""Modbus TCP API client for Airfi devices."""

import asyncio
from collections.abc import AsyncGenerator, Generator
import contextlib
import logging
from typing import Any
import weakref

from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ConnectionException, ModbusException, ModbusIOException

from .registers import AWAY_MODE, RegisterTable
from .version import version_string

_LOGGER = logging.getLogger(__name__)
# Keeps the name custom_components.airfi_home.modbus, which logger settings use to quiet the register dump.
_MODBUS_DUMP_LOGGER = logging.getLogger(__name__.rsplit(".", 2)[0]).getChild("modbus")

_DEVICE_LOCKS: weakref.WeakValueDictionary[tuple[str, int], asyncio.Lock] = weakref.WeakValueDictionary()
_WRITE_LOCKS: weakref.WeakValueDictionary[tuple[str, int], asyncio.Lock] = weakref.WeakValueDictionary()

DEFAULT_MODBUS_ID = 1
DEVICE_LOCK_TIMEOUT_SECONDS = 10
MODBUS_READ_LIMIT = 30
PYMODBUS_CONNECT_PAUSE_SECONDS = 0.1
"""How long pymodbus sleeps after every connect, on top of its own timeout."""
WRITE_RETRY_DELAY_SECONDS = 1
WRITTEN_ONLY_TO_CHANGE = frozenset({AWAY_MODE.address})
"""Holding registers where writing the value the unit already has is not harmless.

Each 1 in `AWAY_MODE` saves the current speed as the one to return to, which is 1 in away mode, and each 0 puts the
saved speed back, also at home.
"""


class AirfiApiClientError(Exception):
    """Base exception for Airfi API client errors."""


class AirfiApiClientConnectionError(AirfiApiClientError):
    """Exception raised when the device is unreachable at the TCP level.

    This includes failed TCP connections and timeouts.
    """


class _DeviceBusyError(AirfiApiClientConnectionError):
    """Exception raised when this integration's other connections hold the unit too long, so nothing was sent."""


class AirfiApiClientNoResponseError(AirfiApiClientConnectionError):
    """Exception raised when the unit accepts the connection but does not respond.

    The unit does not respond to a request for another Modbus ID, and sometimes closes the connection a few seconds
    later, so this is what a wrong Modbus ID looks like. To the coordinator it is still an unreachable unit.
    """


class AirfiApiClientModbusError(AirfiApiClientError):
    """Exception raised for Modbus protocol-level errors.

    The TCP connection succeeded but the Modbus exchange failed, for
    example due to an error response or unexpected register count.
    """


def _lock_for(locks: weakref.WeakValueDictionary[tuple[str, int], asyncio.Lock], host: str, port: int) -> asyncio.Lock:
    """Return the lock from the table shared by every client of the unit at this address."""
    key = (host.strip().lower().rstrip("."), port)
    return locks.setdefault(key, asyncio.Lock())


class AirfiApiClient:
    """API client that reads and writes Airfi Modbus registers, one connection to an address at a time."""

    def __init__(
        self,
        host: str,
        port: int,
        timeout_seconds: float = 2.0,
        *,
        unit_id: int = DEFAULT_MODBUS_ID,
        retries: int = 3,
    ) -> None:
        """Initialize the Modbus client configuration.

        Args:
            host: Address of the unit.
            port: Modbus TCP port of the unit.
            timeout_seconds: How long to wait for the connection, and for a response before sending the request again.
            unit_id: Modbus ID the unit responds to.
            retries: How many times a request without a response is sent again. A write to a register in
                `WRITTEN_ONLY_TO_CHANGE` waits as long for its response, but is sent once.
        """
        self._host = host
        self._port = port
        self._timeout_seconds = timeout_seconds
        self._unit_id = unit_id
        self._retries = retries
        self._register_lengths: tuple[int, int] | None = None

    async def async_get_lookup_registers(self) -> list[int]:
        """Read device lookup registers (hardware, firmware and modbus map version).

        Returns:
            List of lookup register values [hardware_version, firmware_version, modbus_register_version].

        Raises:
            AirfiApiClientConnectionError: If unable to reach the device.
            AirfiApiClientModbusError: If the Modbus exchange fails.
        """
        async with self._async_connection() as client:
            return await self._async_read(client, RegisterTable.INPUT, 1, 3)

    def set_register_profile(self, *, input_register_length: int, holding_register_length: int) -> None:
        """Set how many input and holding registers a poll reads, as the unit's register map provides."""
        self._register_lengths = (input_register_length, holding_register_length)

    async def async_get_data(self) -> dict[str, Any]:
        """Read every holding and input register of the unit over one connection.

        Raises:
            AirfiApiClientError: If the register profile was never set.
            AirfiApiClientConnectionError: If the device is unreachable.
            AirfiApiClientNoResponseError: If the device takes the connection but does not respond.
            AirfiApiClientModbusError: If the Modbus exchange fails, or the version registers read 0, which setup
                refuses too: the unit may still be starting up.
        """
        if self._register_lengths is None:
            msg = "The register profile must be set before polling"
            raise AirfiApiClientError(msg)
        input_length, holding_length = self._register_lengths
        async with self._async_connection() as client:
            holding_registers = await self._async_read(client, RegisterTable.HOLDING, 1, holding_length)
            input_registers = await self._async_read(client, RegisterTable.INPUT, 1, input_length)
        _MODBUS_DUMP_LOGGER.debug("Input registers (length=%d): %s", len(input_registers), input_registers)
        _MODBUS_DUMP_LOGGER.debug("Holding registers (length=%d): %s", len(holding_registers), holding_registers)
        if 0 in input_registers[1:3]:
            msg = f"Device at {self._host}:{self._port} reports no firmware and register map version"
            raise AirfiApiClientModbusError(msg)

        return {
            "firmware_version": version_string(input_registers[1]),
            "modbus_register_version": version_string(input_registers[2]),
            "holding_registers": holding_registers,
            "input_registers": input_registers,
        }

    async def async_write_holding_register(self, address: int, value: int) -> None:
        """Write a single Airfi holding register over Modbus TCP, and once more if the unit could not be reached.

        Nothing else repeats a lost write, while a lost poll is followed by the next one. Polls can use the unit between
        the two attempts. Writes to the unit go in the order they were made, second attempts included, so a late attempt
        never undoes a newer write such as a stop of the fans: a write waits for the ones before it however long they
        take, as each attempt is bounded on its own. A write that never got its turn is not tried again.

        A register in `WRITTEN_ONLY_TO_CHANGE` is read first, and left alone when it has the value already.

        Args:
            address: 1-based Modbus holding register address (e.g. 1 for 4x00001).
            value: Integer value to write.

        Raises:
            AirfiApiClientConnectionError: If the device is unreachable both times.
            AirfiApiClientNoResponseError: If the device takes the connection but does not respond the second time.
            AirfiApiClientModbusError: If the Modbus write fails.
        """
        async with _lock_for(_WRITE_LOCKS, self._host, self._port):
            try:
                await self._async_write(address, value)
            except _DeviceBusyError:
                raise
            except AirfiApiClientConnectionError as exception:
                _LOGGER.debug("Writing again in %s s: %s", WRITE_RETRY_DELAY_SECONDS, exception)
            else:
                return
            await asyncio.sleep(WRITE_RETRY_DELAY_SECONDS)
            await self._async_write(address, value)

    @contextlib.asynccontextmanager
    async def _async_connection(self, *, resend: bool = True) -> AsyncGenerator[AsyncModbusTcpClient]:
        """Open a connection to the unit once no other client is connected to its address, and close it afterwards.

        Args:
            resend: Whether pymodbus may send a request again when the response is late. Without it, one request waits
                as long as all of them would.

        Raises:
            AirfiApiClientConnectionError: If another connection holds the address too long, or this one cannot open.
            AirfiApiClientNoResponseError: If the connection is lost before the exchange ends.
        """
        lock = _lock_for(_DEVICE_LOCKS, self._host, self._port)
        try:
            async with asyncio.timeout(DEVICE_LOCK_TIMEOUT_SECONDS):
                await lock.acquire()
        except TimeoutError as exception:
            msg = f"Timeout while another connection to {self._host}:{self._port} held the device"
            raise _DeviceBusyError(msg) from exception
        retries = self._retries if resend else 0
        try:
            async with asyncio.timeout(None) as exchange:
                client = AsyncModbusTcpClient(
                    self._host,
                    port=self._port,
                    timeout=self._timeout_seconds * (1 + self._retries - retries),
                    retries=retries,
                    reconnect_delay=0,
                    # pymodbus goes on waiting through every timeout and retry for a response on a lost connection.
                    trace_connect=lambda connected: None if connected else exchange.reschedule(0),
                )
                try:
                    if not await (client.connect() if resend else self._async_connect_in_time(client)):
                        msg = f"Unable to connect to device at {self._host}:{self._port}"
                        raise AirfiApiClientConnectionError(msg)
                    yield client
                finally:
                    client.close()
        except TimeoutError as exception:
            msg = f"Device at {self._host}:{self._port} closed the connection before responding"
            raise AirfiApiClientNoResponseError(msg) from exception
        finally:
            lock.release()

    async def _async_connect_in_time(self, client: AsyncModbusTcpClient) -> bool:
        """Return whether the connection opened in time, where the client's own timeout is the longer one of a response."""
        try:
            async with asyncio.timeout(self._timeout_seconds + PYMODBUS_CONNECT_PAUSE_SECONDS):
                return await client.connect()
        except TimeoutError:
            return False

    async def _async_write(self, address: int, value: int) -> None:
        """Write a holding register over its own connection, unless only a change may be written and there is none."""
        only_to_change = address in WRITTEN_ONLY_TO_CHANGE
        async with self._async_connection(resend=not only_to_change) as client:
            if only_to_change and await self._async_read(client, RegisterTable.HOLDING, address, 1) == [value]:
                _LOGGER.debug("Holding register %d has the value %d already", address, value)
                return
            _LOGGER.debug("Writing holding register: address=%d, value=%d", address, value)
            with self._translated_errors():
                response = await client.write_register(address, value, device_id=self._unit_id)
        if response.isError():
            msg = f"Modbus write error for holding register at {address}"
            raise AirfiApiClientModbusError(msg)

    async def _async_read(
        self, client: AsyncModbusTcpClient, register_table: RegisterTable, start_address: int, length: int
    ) -> list[int]:
        """Read registers on an open connection, in requests of at most MODBUS_READ_LIMIT registers."""
        read = client.read_holding_registers if register_table is RegisterTable.HOLDING else client.read_input_registers
        values: list[int] = []
        for offset in range(0, length, MODBUS_READ_LIMIT):
            read_start = start_address + offset
            read_length = min(MODBUS_READ_LIMIT, length - offset)
            _LOGGER.debug("Reading %s registers: start_address=%d, length=%d", register_table, read_start, read_length)
            with self._translated_errors():
                response = await read(read_start, count=read_length, device_id=self._unit_id)
            if response.isError():
                msg = f"Modbus read error for {register_table} registers at {read_start}"
                raise AirfiApiClientModbusError(msg)
            if len(response.registers) != read_length:
                msg = f"Unexpected Modbus response length for {register_table} registers at {read_start}"
                raise AirfiApiClientModbusError(msg)
            values.extend(response.registers)
        return values

    @contextlib.contextmanager
    def _translated_errors(self) -> Generator[None]:
        """Turn pymodbus's failures of a request on an open connection into this client's exceptions.

        Raises:
            AirfiApiClientNoResponseError: If the unit times out or closes the connection instead of responding.
            AirfiApiClientModbusError: If pymodbus cannot make sense of the exchange.
        """
        try:
            yield
        except (ConnectionException, ModbusIOException) as exception:
            # pymodbus turns the cancellation of a request it is waiting on into ModbusIOException.
            if (task := asyncio.current_task()) is not None and task.cancelling():
                raise asyncio.CancelledError from exception
            msg = f"No response from device at {self._host}:{self._port} to Modbus ID {self._unit_id}: {exception}"
            raise AirfiApiClientNoResponseError(msg) from exception
        except ModbusException as exception:
            msg = f"Modbus exchange with device at {self._host}:{self._port} failed: {exception}"
            raise AirfiApiClientModbusError(msg) from exception
