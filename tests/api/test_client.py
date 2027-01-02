"""Test the Airfi API client."""

import asyncio
from collections.abc import AsyncGenerator, Awaitable, Callable
import contextlib
import socket
import struct
from types import SimpleNamespace
from unittest.mock import ANY, AsyncMock, MagicMock, call
import weakref

from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ConnectionException, ModbusIOException, ParameterException
import pytest

from custom_components.airfi_home.api.client import (
    AirfiApiClient,
    AirfiApiClientConnectionError,
    AirfiApiClientError,
    AirfiApiClientModbusError,
    AirfiApiClientNoResponseError,
)
from custom_components.airfi_home.api.version import version_string, version_tuple

HOLDING = list(range(100, 159))
INPUTS = [100, 381, 270, *range(4, 43)]

type Request = Callable[[AirfiApiClient], Awaitable[object]]


@pytest.fixture(autouse=True)
def isolated_device_locks(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give each test its own lock table, so a lock bound to an earlier test's event loop is never reused."""
    monkeypatch.setattr("custom_components.airfi_home.api.client._DEVICE_LOCKS", weakref.WeakValueDictionary())
    monkeypatch.setattr("custom_components.airfi_home.api.client._WRITE_LOCKS", weakref.WeakValueDictionary())


@pytest.fixture
def unit(modbus_unit: SimpleNamespace) -> SimpleNamespace:
    """The patched unit, holding registers whose values differ, so a read from the wrong address shows."""
    modbus_unit.input_registers = INPUTS
    modbus_unit.holding_registers = HOLDING
    return modbus_unit


def _client(host: str = "192.168.1.10") -> AirfiApiClient:
    return AirfiApiClient(host=host, port=502)


async def _poll(client: AirfiApiClient) -> object:
    client.set_register_profile(input_register_length=42, holding_register_length=59)
    return await client.async_get_data()


async def _lookup(client: AirfiApiClient) -> object:
    return await client.async_get_lookup_registers()


async def _write(client: AirfiApiClient) -> object:
    return await client.async_write_holding_register(address=1, value=3)


# ---------------------------------------------------------------------------
# Version helpers
# ---------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (270, (2, 7, 0)),
        (381, (3, 8, 1)),
        (150, (1, 5, 0)),
        (99, (9, 9, 0)),
        (5, (5, 0, 0)),
        (0, (0, 0, 0)),
        (1230, (1, 2, 3)),
    ],
)
def test_as_version_tuple(value: int, expected: tuple[int, int, int]) -> None:
    """Test version tuple conversion from register values."""
    assert version_tuple(value) == expected


@pytest.mark.unit
@pytest.mark.parametrize(("value", "expected"), [(270, "2.7.0"), (381, "3.8.1"), (5, "5.0.0")])
def test_as_version_string(value: int, expected: str) -> None:
    """Test version string conversion from register values."""
    assert version_string(value) == expected


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------


@pytest.mark.unit
async def test_poll_reads_every_register_over_one_connection(unit: SimpleNamespace) -> None:
    """A poll reads the registers the profile names, in requests of at most 30, and reports the live versions."""
    result = await _poll(_client())

    assert result == {
        "firmware_version": "3.8.1",
        "modbus_register_version": "2.7.0",
        "holding_registers": HOLDING,
        "input_registers": INPUTS,
    }
    unit.connection.connect.assert_awaited_once()
    unit.connection.close.assert_called_once()
    assert unit.connection.read_holding_registers.call_args_list == [
        call(1, count=30, device_id=1),
        call(31, count=29, device_id=1),
    ]
    assert unit.connection.read_input_registers.call_args_list == [
        call(1, count=30, device_id=1),
        call(31, count=12, device_id=1),
    ]


@pytest.mark.unit
async def test_poll_before_the_profile_is_set_is_refused(unit: SimpleNamespace) -> None:
    """Without the register counts from setup, a poll does not guess them and opens no connection."""
    with pytest.raises(AirfiApiClientError, match="register profile"):
        await _client().async_get_data()

    unit.factory.assert_not_called()


@pytest.mark.unit
@pytest.mark.parametrize("address", [2, 3])
async def test_poll_without_a_version_fails(unit: SimpleNamespace, address: int) -> None:
    """A unit whose version registers read 0, as while it starts, has nothing to tell yet."""
    unit.input_registers = [*INPUTS[: address - 1], 0, *INPUTS[address:]]

    with pytest.raises(AirfiApiClientModbusError, match="no firmware and register map version"):
        await _poll(_client())


@pytest.mark.unit
async def test_lookup_registers_are_the_first_three_input_registers(unit: SimpleNamespace) -> None:
    """The setup check reads input registers 1 to 3 and closes the connection."""
    assert await _client().async_get_lookup_registers() == INPUTS[:3]

    unit.connection.read_input_registers.assert_awaited_once_with(1, count=3, device_id=1)
    unit.connection.close.assert_called_once()


@pytest.mark.unit
async def test_requests_go_to_the_clients_address_and_modbus_id(unit: SimpleNamespace) -> None:
    """Every connection uses the client's address and settings, and every request its Modbus ID."""
    unit.modbus_id = 5
    client = AirfiApiClient(host="192.168.1.10", port=502, unit_id=5, retries=0)

    await client.async_get_lookup_registers()
    await client.async_write_holding_register(address=1, value=3)

    unit.factory.assert_called_with(
        "192.168.1.10", port=502, timeout=2.0, retries=0, reconnect_delay=0, trace_connect=ANY
    )
    unit.connection.read_input_registers.assert_awaited_once_with(1, count=3, device_id=5)
    unit.connection.write_register.assert_awaited_once_with(1, 3, device_id=5)


# ---------------------------------------------------------------------------
# Writing
# ---------------------------------------------------------------------------


@pytest.mark.unit
async def test_write_sends_the_register_and_value(unit: SimpleNamespace) -> None:
    """A write reaches the register it names and closes its connection."""
    await _client().async_write_holding_register(address=12, value=1)

    unit.connection.write_register.assert_awaited_once_with(12, 1, device_id=1)
    unit.connection.close.assert_called_once()


@pytest.mark.unit
async def test_write_refused_by_the_unit_is_a_modbus_error(unit: SimpleNamespace) -> None:
    """A Modbus exception response to a write is a protocol error, not an unreachable unit, and is not retried."""
    unit.connection.write_register.return_value = MagicMock(isError=MagicMock(return_value=True))

    with pytest.raises(AirfiApiClientModbusError, match="Modbus write error"):
        await _client().async_write_holding_register(address=1, value=3)

    unit.connection.write_register.assert_awaited_once()


@pytest.mark.unit
@pytest.mark.parametrize("value", [pytest.param(1, id="away"), pytest.param(0, id="home")])
async def test_mode_the_unit_already_has_is_not_written(unit: SimpleNamespace, value: int) -> None:
    """A second away would save speed 1 as the one to return to, and a second home would put an old speed back."""
    unit.holding_registers = [*HOLDING[:11], value, *HOLDING[12:]]

    await _client().async_write_holding_register(address=12, value=value)

    unit.connection.read_holding_registers.assert_awaited_once_with(12, count=1, device_id=1)
    unit.connection.write_register.assert_not_awaited()
    unit.connection.close.assert_called_once()


@pytest.mark.unit
@pytest.mark.parametrize("value", [pytest.param(1, id="away"), pytest.param(0, id="home")])
async def test_mode_the_unit_does_not_have_is_written_over_the_same_connection(
    unit: SimpleNamespace, value: int
) -> None:
    """The mode is read and written before another client can change it, and pymodbus sends the write only once."""
    unit.holding_registers = [*HOLDING[:11], 1 - value, *HOLDING[12:]]

    await _client().async_write_holding_register(address=12, value=value)

    unit.connection.write_register.assert_awaited_once_with(12, value, device_id=1)
    unit.connection.connect.assert_awaited_once()
    assert (unit.factory.call_args.kwargs["retries"], unit.factory.call_args.kwargs["timeout"]) == (0, 8.0)


@pytest.mark.unit
@pytest.mark.usefixtures("immediate_retry")
async def test_mode_that_cannot_be_read_is_not_written(unit: SimpleNamespace) -> None:
    """Without knowing the unit's mode the write could do harm, so it fails after the second attempt."""
    unit.connection.read_holding_registers.side_effect = ModbusIOException("No response received after 0 retries")

    with pytest.raises(AirfiApiClientNoResponseError):
        await _client().async_write_holding_register(address=12, value=1)

    assert unit.connection.read_holding_registers.await_count == 2
    unit.connection.write_register.assert_not_awaited()


@pytest.mark.unit
@pytest.mark.usefixtures("immediate_retry")
async def test_connection_for_away_mode_that_opens_too_late_is_unreachable(unit: SimpleNamespace) -> None:
    """Opening the connection does not get the longer time a response to away mode has."""
    unit.connection.connect.side_effect = asyncio.Event().wait
    client = AirfiApiClient(host="192.168.1.10", port=502, timeout_seconds=0.05, retries=100)

    async with asyncio.timeout(2):
        with pytest.raises(AirfiApiClientConnectionError, match="Unable to connect"):
            await client.async_write_holding_register(address=12, value=1)

    assert unit.connection.connect.await_count == 2


@pytest.mark.unit
async def test_other_registers_are_written_without_reading_them(unit: SimpleNamespace) -> None:
    """A write that can be repeated without harm is sent at once, with pymodbus's own retries."""
    await _client().async_write_holding_register(address=1, value=HOLDING[0])

    unit.connection.read_holding_registers.assert_not_awaited()
    unit.connection.write_register.assert_awaited_once_with(1, HOLDING[0], device_id=1)
    assert (unit.factory.call_args.kwargs["retries"], unit.factory.call_args.kwargs["timeout"]) == (3, 2.0)


# ---------------------------------------------------------------------------
# Failures
# ---------------------------------------------------------------------------

REQUESTS = [
    pytest.param(_poll, "read_holding_registers", id="poll"),
    pytest.param(_lookup, "read_input_registers", id="lookup"),
    pytest.param(_write, "write_register", id="write"),
]
REQUESTS_AND_ATTEMPTS = [
    pytest.param(_poll, "read_holding_registers", 1, id="poll"),
    pytest.param(_lookup, "read_input_registers", 1, id="lookup"),
    pytest.param(_write, "write_register", 2, id="write"),
]


@pytest.mark.unit
@pytest.mark.usefixtures("immediate_retry")
@pytest.mark.parametrize(("request_unit", "method", "attempts"), REQUESTS_AND_ATTEMPTS)
async def test_connection_that_does_not_open_is_unreachable(
    unit: SimpleNamespace, request_unit: Request, method: str, attempts: int
) -> None:
    """A unit that does not take the connection is unreachable, and nothing is sent."""
    unit.connection.connect.return_value = False

    with pytest.raises(AirfiApiClientConnectionError, match="Unable to connect") as exc_info:
        await request_unit(_client())

    assert not isinstance(exc_info.value, AirfiApiClientNoResponseError)
    getattr(unit.connection, method).assert_not_awaited()
    assert unit.connection.connect.await_count == attempts
    assert unit.connection.close.call_count == attempts


LOST_CONNECTIONS = [
    pytest.param(ModbusIOException("No response received after 3 retries"), id="timeout"),
    pytest.param(ConnectionException("connection reset"), id="reset-by-unit"),
]


@pytest.mark.unit
@pytest.mark.usefixtures("immediate_retry")
@pytest.mark.parametrize("error", LOST_CONNECTIONS)
@pytest.mark.parametrize(("request_unit", "method", "attempts"), REQUESTS_AND_ATTEMPTS)
async def test_request_without_an_answer_is_no_response(
    unit: SimpleNamespace, request_unit: Request, method: str, attempts: int, error: Exception
) -> None:
    """A unit that takes the connection but times out or resets it instead of answering does not answer."""
    getattr(unit.connection, method).side_effect = error

    with pytest.raises(AirfiApiClientNoResponseError) as exc_info:
        await request_unit(_client())

    assert exc_info.value.__cause__ is error
    assert getattr(unit.connection, method).await_count == attempts
    assert unit.connection.close.call_count == attempts


@pytest.mark.unit
@pytest.mark.parametrize(("request_unit", "method"), REQUESTS)
async def test_exchange_pymodbus_cannot_complete_is_a_modbus_error(
    unit: SimpleNamespace, request_unit: Request, method: str
) -> None:
    """Any other pymodbus failure is a protocol error with the unit, which answered, and is not retried."""
    getattr(unit.connection, method).side_effect = ParameterException("bad frame")

    with pytest.raises(AirfiApiClientModbusError, match="bad frame"):
        await request_unit(_client())

    unit.connection.connect.assert_awaited_once()


@pytest.mark.unit
@pytest.mark.parametrize(
    "response",
    [
        pytest.param(MagicMock(isError=MagicMock(return_value=True)), id="exception-response"),
        pytest.param(MagicMock(isError=MagicMock(return_value=False), registers=[1, 2]), id="too-few-registers"),
    ],
)
async def test_read_answer_that_does_not_fit_is_a_modbus_error(unit: SimpleNamespace, response: MagicMock) -> None:
    """An exception response, or an answer with another register count than asked, is a protocol error."""
    unit.connection.read_input_registers = AsyncMock(return_value=response)

    with pytest.raises(AirfiApiClientModbusError, match="input registers at 1"):
        await _client().async_get_lookup_registers()


@pytest.mark.unit
async def test_cancelled_request_stays_cancelled(unit: SimpleNamespace) -> None:
    """A request cancelled while it waits for the answer is cancelled, not a unit that did not answer."""
    waiting = asyncio.Event()

    async def _cancelled_inside_pymodbus(*_args: object, **_kwargs: object) -> MagicMock:
        waiting.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError as exception:
            raise ModbusIOException("Request cancelled outside library.") from exception
        raise AssertionError  # pragma: no cover

    unit.connection.read_input_registers = AsyncMock(side_effect=_cancelled_inside_pymodbus)
    request = asyncio.create_task(_client().async_get_lookup_registers())
    await waiting.wait()

    request.cancel()

    with pytest.raises(asyncio.CancelledError):
        await request
    unit.connection.close.assert_called_once()


# ---------------------------------------------------------------------------
# A connection lost to another Modbus client
# ---------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.usefixtures("immediate_retry")
@pytest.mark.parametrize("error", LOST_CONNECTIONS)
async def test_write_that_loses_its_connection_is_sent_again(unit: SimpleNamespace, error: Exception) -> None:
    """A change whose connection is lost reaches the unit on the second attempt."""
    unit.connection.write_register.side_effect = [error, unit.connection.write_register.return_value]

    await _client().async_write_holding_register(address=12, value=0)

    assert unit.connection.write_register.await_args_list == [call(12, 0, device_id=1)] * 2


@pytest.mark.unit
async def test_second_attempt_starts_a_second_after_the_first(unit: SimpleNamespace) -> None:
    """The other client gets a second to finish before the write takes the connection back."""
    loop = asyncio.get_running_loop()
    attempts: list[float] = []

    async def _connect() -> bool:
        attempts.append(loop.time())
        return len(attempts) > 1

    unit.connection.connect.side_effect = _connect

    await _client().async_write_holding_register(address=12, value=0)

    first, second = attempts
    assert second - first >= 1


@pytest.mark.unit
async def test_another_request_can_use_the_unit_before_the_second_attempt(
    unit: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A request waiting for its second attempt does not hold the unit's address."""
    monkeypatch.setattr("custom_components.airfi_home.api.client.WRITE_RETRY_DELAY_SECONDS", 0.05)
    unit.connection.connect.side_effect = [False, True, True]
    write = asyncio.create_task(_client().async_write_holding_register(address=12, value=0))
    await asyncio.sleep(0)

    await _client().async_get_lookup_registers()

    assert unit.connection.connect.await_count == 2
    unit.connection.write_register.assert_not_awaited()
    await write
    unit.connection.write_register.assert_awaited_once_with(12, 0, device_id=1)


@pytest.mark.unit
async def test_newer_write_waits_for_the_second_attempt_of_an_older_one(
    unit: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A speed whose first attempt was lost cannot reach the unit after a stop made while it waited."""
    monkeypatch.setattr("custom_components.airfi_home.api.client.WRITE_RETRY_DELAY_SECONDS", 0.05)
    unit.connection.connect.side_effect = [False, True, True]
    speed = asyncio.create_task(_client().async_write_holding_register(address=1, value=3))
    await asyncio.sleep(0)

    await _client().async_write_holding_register(address=1, value=0)
    await speed

    assert unit.connection.write_register.await_args_list == [call(1, 3, device_id=1), call(1, 0, device_id=1)]


@pytest.mark.unit
async def test_writes_to_different_addresses_do_not_wait_for_each_other(
    unit: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A write waiting for its second attempt holds back writes to the same unit only."""
    monkeypatch.setattr("custom_components.airfi_home.api.client.WRITE_RETRY_DELAY_SECONDS", 60)
    unit.connection.connect.side_effect = [False, True]
    waiting = asyncio.create_task(_client().async_write_holding_register(address=1, value=3))
    await asyncio.sleep(0)

    async with asyncio.timeout(1):
        await _client("192.168.1.20").async_write_holding_register(address=1, value=0)

    unit.connection.write_register.assert_awaited_once_with(1, 0, device_id=1)
    waiting.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await waiting


@pytest.mark.unit
async def test_write_cancelled_before_its_second_attempt_is_not_sent(unit: SimpleNamespace) -> None:
    """A write given up while it waits for its second attempt is dropped."""
    unit.connection.connect.side_effect = [False, True]
    write = asyncio.create_task(_client().async_write_holding_register(address=12, value=0))
    await asyncio.sleep(0)

    write.cancel()

    with pytest.raises(asyncio.CancelledError):
        await write
    unit.connection.connect.assert_awaited_once()
    unit.connection.write_register.assert_not_awaited()


# ---------------------------------------------------------------------------
# One connection to an address at a time
# ---------------------------------------------------------------------------


def _blocking_unit(unit: SimpleNamespace, calls: list[str]) -> asyncio.Event:
    """Make every write block until the returned event is set, and record the order of requests and closes."""
    release = asyncio.Event()
    read = unit.connection.read_input_registers.side_effect

    async def _blocking_write(*_args: object, **_kwargs: object) -> MagicMock:
        calls.append("write")
        await release.wait()
        return MagicMock(isError=MagicMock(return_value=False))

    async def _recorded_read(*args: object, **kwargs: object) -> MagicMock:
        calls.append("read")
        return await read(*args, **kwargs)

    unit.connection.write_register = AsyncMock(side_effect=_blocking_write)
    unit.connection.read_input_registers = AsyncMock(side_effect=_recorded_read)
    unit.connection.close.side_effect = lambda: calls.append("close")
    return release


@pytest.mark.unit
@pytest.mark.parametrize(("first", "second"), [("192.168.1.10", "192.168.1.10"), ("Airfi.local", " airfi.local.")])
async def test_clients_for_the_same_address_take_turns(unit: SimpleNamespace, first: str, second: str) -> None:
    """A second request to the address, however its name is spelled, waits until the first closed its connection."""
    calls: list[str] = []
    release = _blocking_unit(unit, calls)
    write = asyncio.create_task(_client(first).async_write_holding_register(address=12, value=1))
    await asyncio.sleep(0)
    check = asyncio.create_task(_client(second).async_get_lookup_registers())
    await asyncio.sleep(0.01)

    assert calls == ["write"]
    assert not check.done()

    release.set()
    await asyncio.gather(write, check)

    assert calls == ["write", "close", "read", "close"]


@pytest.mark.unit
async def test_clients_for_different_addresses_do_not_wait_for_each_other(unit: SimpleNamespace) -> None:
    """A request to one unit does not hold back a request to another unit."""
    calls: list[str] = []
    release = _blocking_unit(unit, calls)
    write = asyncio.create_task(_client().async_write_holding_register(address=12, value=1))
    await asyncio.sleep(0)

    async with asyncio.timeout(1):
        await _client("192.168.1.20").async_get_lookup_registers()
    release.set()
    await write

    assert calls == ["write", "read", "close", "close"]


@pytest.mark.unit
async def test_request_cancelled_while_waiting_for_the_unit_never_reaches_it(unit: SimpleNamespace) -> None:
    """A write given up while another connection holds the unit is dropped, not sent later."""
    release = _blocking_unit(unit, [])
    write = asyncio.create_task(_client().async_write_holding_register(address=12, value=1))
    await asyncio.sleep(0)
    abandoned = asyncio.create_task(_client().async_write_holding_register(address=12, value=2))
    await asyncio.sleep(0.01)

    abandoned.cancel()
    with pytest.raises(asyncio.CancelledError):
        await abandoned
    release.set()
    await write

    unit.connection.write_register.assert_awaited_once_with(12, 1, device_id=1)


@pytest.mark.unit
async def test_request_held_up_too_long_by_another_connection_is_never_sent(
    unit: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A write that cannot get its turn in time fails as unreachable, not as a wrong Modbus ID, and is not sent later."""
    monkeypatch.setattr("custom_components.airfi_home.api.client.DEVICE_LOCK_TIMEOUT_SECONDS", 0.01)
    release = asyncio.Event()
    read = unit.connection.read_input_registers.side_effect

    async def _blocking_read(*args: object, **kwargs: object) -> MagicMock:
        await release.wait()
        return await read(*args, **kwargs)

    unit.connection.read_input_registers = AsyncMock(side_effect=_blocking_read)
    check = asyncio.create_task(_client().async_get_lookup_registers())
    await asyncio.sleep(0)

    with pytest.raises(AirfiApiClientConnectionError, match="held the device") as exc_info:
        async with asyncio.timeout(0.5):
            await _client().async_write_holding_register(address=12, value=2)
    release.set()
    await check

    assert not isinstance(exc_info.value, AirfiApiClientNoResponseError)
    unit.connection.write_register.assert_not_awaited()


@pytest.mark.unit
async def test_write_waits_for_an_earlier_write_longer_than_for_the_connection(
    unit: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A stop queued behind a slow write is sent after it, however long that takes, instead of failing as unreachable."""
    monkeypatch.setattr("custom_components.airfi_home.api.client.DEVICE_LOCK_TIMEOUT_SECONDS", 0.01)
    calls: list[str] = []
    release = _blocking_unit(unit, calls)
    speed = asyncio.create_task(_client().async_write_holding_register(address=1, value=3))
    await asyncio.sleep(0)
    stop = asyncio.create_task(_client().async_write_holding_register(address=1, value=0))
    await asyncio.sleep(0.05)

    release.set()
    await asyncio.gather(speed, stop)

    assert unit.connection.write_register.await_args_list == [call(1, 3, device_id=1), call(1, 0, device_id=1)]


# ---------------------------------------------------------------------------
# Against a Modbus TCP server on the loopback interface
# ---------------------------------------------------------------------------


@pytest.fixture
async def modbus_server() -> AsyncGenerator[SimpleNamespace]:
    """
    Serve registers to Modbus ID 1 on a free loopback `port`, staying silent towards any other ID, and record writes.

    Like a real unit, it serves one client at a time: a new connection drops the older one. `before_response` is
    awaited between each request, whose write has then been made, and its response.
    """
    unit = SimpleNamespace(port=0, before_response=AsyncMock(), written=[])
    registers = {3: [*HOLDING], 4: INPUTS}
    current: asyncio.StreamWriter | None = None
    serving: set[asyncio.Task[None] | None] = set()

    async def _serve(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        nonlocal current
        serving.add(asyncio.current_task())
        if current is not None:
            current.transport.abort()
        current = writer
        try:
            while True:
                transaction, _, length, device_id = struct.unpack(">HHHB", await reader.readexactly(7))
                function, address, count = struct.unpack(">BHH", await reader.readexactly(length - 1))
                if device_id != 1:
                    continue
                if function == 6:
                    unit.written.append((address, count))
                    registers[3][address - 1] = count
                    payload = struct.pack(">BHH", function, address, count)
                else:
                    values = registers[function][address - 1 : address - 1 + count]
                    payload = struct.pack(f">BB{count}H", function, 2 * count, *values)
                await unit.before_response()
                writer.write(struct.pack(">HHHB", transaction, 0, len(payload) + 1, device_id) + payload)
                await writer.drain()
        except asyncio.IncompleteReadError, ConnectionResetError:
            writer.close()

    server = await asyncio.start_server(_serve, "127.0.0.1", 0)
    async with server:
        unit.port = server.sockets[0].getsockname()[1]
        yield unit
        for task in filter(None, serving):
            task.cancel()
        await asyncio.gather(*filter(None, serving), return_exceptions=True)


@pytest.mark.unit
@pytest.mark.usefixtures("socket_enabled")
async def test_reads_from_a_real_modbus_server(modbus_server: SimpleNamespace) -> None:
    """pymodbus's async client reads the registers the server holds."""
    client = AirfiApiClient(host="127.0.0.1", port=modbus_server.port, timeout_seconds=0.5, retries=0)

    assert await client.async_get_lookup_registers() == INPUTS[:3]


@pytest.mark.unit
@pytest.mark.usefixtures("socket_enabled")
async def test_real_server_silent_towards_another_modbus_id_is_no_response(modbus_server: SimpleNamespace) -> None:
    """A server that takes the connection but ignores the Modbus ID asked for does not answer."""
    client = AirfiApiClient(host="127.0.0.1", port=modbus_server.port, timeout_seconds=0.1, unit_id=5, retries=0)

    with pytest.raises(AirfiApiClientNoResponseError):
        await client.async_get_lookup_registers()


@pytest.fixture
def interrupted_server(modbus_server: SimpleNamespace) -> SimpleNamespace:
    """The server, whose first request is cut off by another client that connects and reads."""

    async def _another_client_reads() -> None:
        modbus_server.before_response.side_effect = None
        other = AsyncModbusTcpClient("127.0.0.1", port=modbus_server.port, reconnect_delay=0)
        assert await other.connect()
        assert (await other.read_input_registers(1, count=1)).registers == INPUTS[:1]
        other.close()

    modbus_server.before_response.side_effect = _another_client_reads
    return modbus_server


@pytest.mark.unit
@pytest.mark.usefixtures("socket_enabled")
async def test_poll_dropped_by_another_client_fails_at_once(interrupted_server: SimpleNamespace) -> None:
    """A poll whose connection the server drops for another client's does not wait for a timeout."""
    client = AirfiApiClient(host="127.0.0.1", port=interrupted_server.port, timeout_seconds=10)

    async with asyncio.timeout(5):
        with pytest.raises(AirfiApiClientNoResponseError, match="closed the connection"):
            await _poll(client)


@pytest.mark.unit
@pytest.mark.usefixtures("socket_enabled")
async def test_write_dropped_by_another_client_reaches_the_unit(interrupted_server: SimpleNamespace) -> None:
    """A write whose connection the server drops for another client's is sent again without waiting for a timeout."""
    client = AirfiApiClient(host="127.0.0.1", port=interrupted_server.port, timeout_seconds=10)

    async with asyncio.timeout(5):
        await client.async_write_holding_register(address=5, value=215)

    assert interrupted_server.written[-1] == (5, 215)
    # The write that was cut off, the other client's read, and the second attempt.
    assert interrupted_server.before_response.await_count == 3


@pytest.mark.unit
@pytest.mark.usefixtures("socket_enabled", "immediate_retry")
async def test_away_mode_whose_response_is_lost_is_written_once(modbus_server: SimpleNamespace) -> None:
    """The second attempt finds the unit in away mode already, and leaves the speed it returns to alone."""

    async def _another_client_connects_after_the_write() -> None:
        if modbus_server.written:
            modbus_server.before_response.side_effect = None
            other = AsyncModbusTcpClient("127.0.0.1", port=modbus_server.port, reconnect_delay=0)
            assert await other.connect()
            other.close()

    modbus_server.before_response.side_effect = _another_client_connects_after_the_write
    client = AirfiApiClient(host="127.0.0.1", port=modbus_server.port, timeout_seconds=10)

    async with asyncio.timeout(5):
        await client.async_write_holding_register(address=12, value=1)

    assert modbus_server.written == [(12, 1)]


@pytest.mark.unit
@pytest.mark.usefixtures("socket_enabled")
async def test_away_mode_is_sent_once_to_a_unit_that_responds_late(modbus_server: SimpleNamespace) -> None:
    """Responses that take longer than the timeout are waited for instead of sending the requests again."""

    async def _respond_late() -> None:
        await asyncio.sleep(0.3)

    modbus_server.before_response.side_effect = _respond_late
    client = AirfiApiClient(host="127.0.0.1", port=modbus_server.port, timeout_seconds=0.2)

    await client.async_write_holding_register(address=12, value=1)

    assert modbus_server.written == [(12, 1)]
    # The read of the mode and the write.
    assert modbus_server.before_response.await_count == 2


@pytest.mark.unit
@pytest.mark.usefixtures("socket_enabled")
async def test_closed_port_is_unreachable() -> None:
    """Nothing listening at the address is a connection that does not open."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    client = AirfiApiClient(host="127.0.0.1", port=port, timeout_seconds=0.5, retries=0)

    with pytest.raises(AirfiApiClientConnectionError, match="Unable to connect") as exc_info:
        await client.async_get_lookup_registers()

    assert not isinstance(exc_info.value, AirfiApiClientNoResponseError)
