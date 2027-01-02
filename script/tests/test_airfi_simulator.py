"""Tests for the simulated Airfi unit in script/airfi-simulator.py."""

import argparse
import asyncio
import importlib.util
from pathlib import Path
import struct
from types import ModuleType
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

SIMULATOR_PATH = Path(__file__).parents[1] / "airfi-simulator.py"


def _load_simulator() -> ModuleType:
    spec = importlib.util.spec_from_file_location("airfi_simulator", SIMULATOR_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


airfi_simulator = _load_simulator()
# Importable only once the simulator has put the repository root on the path.
discovery = importlib.import_module("custom_components.airfi_home.utils.discovery")
data_processing = importlib.import_module("custom_components.airfi_home.coordinator.data_processing")
ventilation = importlib.import_module("custom_components.airfi_home.coordinator.ventilation")


def _request(function: int, address: int, value: int, *, unit_id: int = 1, transaction: int = 7) -> bytes:
    return struct.pack(">HHHBBHH", transaction, 0, 6, unit_id, function, address, value)


type Version = tuple[int, int, int]


def _unit(**options: Any) -> Any:
    return airfi_simulator.AirfiSimulator(**{"clock": lambda: 0.0, **options})


def _values(response: bytes) -> list[int]:
    count = response[8] // 2
    return list(struct.unpack(f">{count}H", response[9 : 9 + 2 * count]))


def _input(unit: Any, register: int) -> int:
    return unit.input_registers[register - 1]


def _holding(unit: Any, register: int) -> int:
    return unit.holding_registers[register - 1]


def test_reads_the_version_registers() -> None:
    """Input registers 1-3 hold the hardware version, the firmware and the register map it reports."""
    response = _unit().handle(_request(4, 1, 3))

    assert isinstance(response, bytes)
    assert response[:8] == struct.pack(">HHHBB", 7, 0, 9, 1, 4)
    assert _values(response) == [160, 433, 360]


def test_reads_holding_registers() -> None:
    """Holding register 1 is the fan speed and 5 the supply air setpoint."""
    response = _unit().handle(_request(3, 1, 5))

    assert isinstance(response, bytes)
    assert _values(response) == [3, 0, 0, 0, 200]


def test_write_stores_the_value_and_echoes_it() -> None:
    """A single register write is stored and echoed back."""
    unit = _unit()

    response = unit.handle(_request(6, 1, 5))

    assert isinstance(response, bytes)
    assert response[7:] == struct.pack(">BHH", 6, 1, 5)
    assert unit.holding_registers[0] == 5


@pytest.mark.parametrize(
    ("function", "address", "value"),
    [
        pytest.param(4, 0, 1, id="input address 0"),
        pytest.param(4, 52, 2, id="input past the end"),
        pytest.param(3, 68, 2, id="holding past the end"),
        pytest.param(6, 69, 1, id="write past the end"),
    ],
)
def test_out_of_range_is_an_illegal_address(function: int, address: int, value: int) -> None:
    """Registers the unit lacks give exception 2."""
    response = _unit().handle(_request(function, address, value))

    assert isinstance(response, bytes)
    assert response[7:] == bytes([function | 0x80, 2])


def test_short_request_is_an_illegal_data_value() -> None:
    """A read without its address and count answers with exception 3."""
    response = _unit().handle(struct.pack(">HHHBB", 7, 0, 2, 1, 4))

    assert isinstance(response, bytes)
    assert response[7:] == bytes([4 | 0x80, 3])


def test_unknown_function_is_an_illegal_function() -> None:
    """A function the simulator does not serve, such as the unit's own 16, answers with exception 1."""
    response = _unit().handle(_request(16, 1, 1))

    assert isinstance(response, bytes)
    assert response[7:] == bytes([16 | 0x80, 1])


@pytest.mark.parametrize(
    ("unit_id", "answered"),
    [
        pytest.param(5, True, id="own ID"),
        pytest.param(0, True, id="broadcast ID"),
        pytest.param(1, False, id="ID 1"),
        pytest.param(247, False, id="ID 247"),
    ],
)
def test_answers_only_its_own_and_the_broadcast_id(unit_id: int, *, answered: bool) -> None:
    """The unit answers its Modbus ID and 0, and stays silent for any other."""
    response = _unit(unit_id=5).handle(_request(4, 1, 1, unit_id=unit_id))

    assert isinstance(response, bytes) is answered


def test_every_other_request_for_another_id_closes_the_connection_later() -> None:
    """The unit keeps the connection after one unanswered request for another ID, and closes it after the next."""
    unit = _unit()

    silences = [unit.handle(_request(4, 1, 1, unit_id=2)) for _ in range(4)]

    assert silences == [airfi_simulator.Silence.KEEP_OPEN, airfi_simulator.Silence.CLOSE_LATER] * 2


def test_short_frame_gets_no_answer() -> None:
    """A frame without a function code is ignored, and the connection stays open."""
    assert _unit().handle(struct.pack(">HHHB", 1, 0, 1, 1)) is airfi_simulator.Silence.KEEP_OPEN


@pytest.mark.parametrize(
    ("address", "count", "fails"),
    [
        pytest.param(1, 3, False, id="before"),
        pytest.param(8, 5, True, id="across"),
        pytest.param(10, 1, True, id="only register 10"),
        pytest.param(11, 2, False, id="after"),
    ],
)
def test_firmware_320_hides_input_register_10(address: int, count: int, *, fails: bool) -> None:
    """On firmware 3.2.0 every input read covering register 10 fails."""
    response = _unit(firmware=(3, 2, 0)).handle(_request(4, address, count))

    assert isinstance(response, bytes)
    assert (response[7] == 4 | 0x80) is fails


@pytest.mark.parametrize(
    ("map_version", "counts"),
    [
        pytest.param((3, 6, 0), (52, 68), id="3.6"),
        pytest.param((3, 4, 0), (50, 68), id="3.4"),
        pytest.param((3, 0, 0), (47, 65), id="3.0 reads 2.9"),
        pytest.param((2, 9, 0), (47, 65), id="2.9"),
        pytest.param((2, 8, 0), (44, 63), id="2.8"),
        pytest.param((2, 7, 0), (42, 59), id="2.7"),
        pytest.param((2, 6, 0), (41, 58), id="2.6"),
        pytest.param((2, 5, 0), (40, 58), id="2.5"),
        pytest.param((2, 4, 5), (40, 55), id="2.4.5 reads 2.3"),
        pytest.param((2, 0, 0), (40, 34), id="2.0"),
        pytest.param((1, 5, 0), (31, 12), id="1.5"),
        pytest.param((1, 0, 0), (31, 12), id="below every map"),
    ],
)
def test_register_counts_follow_the_highest_known_map(
    map_version: tuple[int, int, int], counts: tuple[int, int]
) -> None:
    """A map between two known ones gets the lower one's counts; below every known map, the lowest."""
    assert airfi_simulator.register_counts(map_version) == counts


@pytest.mark.parametrize(
    ("firmware", "map_register", "counts"),
    [
        pytest.param((4, 3, 3), 360, (52, 68), id="4.3.3"),
        pytest.param((4, 1, 0), 360, (52, 68), id="4.1.0"),
        pytest.param((4, 0, 1), 340, (50, 68), id="4.0.1"),
        pytest.param((4, 0, 0), 340, (50, 68), id="4.0.0"),
        pytest.param((3, 8, 1), 300, (47, 65), id="3.8.1"),
        pytest.param((3, 4, 0), 280, (44, 63), id="3.4.0"),
        pytest.param((3, 2, 0), 260, (42, 59), id="3.2.0"),
        pytest.param((3, 1, 1), 260, (41, 59), id="3.1.1"),
        pytest.param((3, 0, 2), 250, (41, 58), id="3.0.2"),
        pytest.param((3, 0, 0), 245, (40, 56), id="3.0.0"),
        pytest.param((2, 9, 3), 240, (40, 56), id="2.9.3"),
        pytest.param((2, 9, 2), 220, (40, 55), id="2.9.2"),
        pytest.param((2, 9, 1), 210, (40, 55), id="2.9.1"),
        pytest.param((2, 8, 0), 210, (40, 52), id="2.8.0"),
        pytest.param((2, 7, 1), 210, (40, 52), id="2.7.1"),
        pytest.param((2, 7, 0), 210, (40, 52), id="2.7.0"),
        pytest.param((2, 6, 2), 210, (40, 51), id="2.6.2"),
    ],
)
def test_firmware_decides_the_map_and_the_register_counts(
    firmware: Version, map_register: int, counts: tuple[int, int]
) -> None:
    """Each firmware reports its own register map, and a read past its last register fails."""
    unit = _unit(firmware=firmware)

    assert _values(unit.handle(_request(4, 3, 1))) == [map_register]
    for function, count in zip((4, 3), counts, strict=True):
        assert len(_values(unit.handle(_request(function, count, 1)))) == 1
        assert unit.handle(_request(function, count + 1, 1))[7:] == bytes([function | 0x80, 2])


@pytest.mark.parametrize(
    ("firmware", "behaves_as"),
    [
        pytest.param((4, 2, 0), (4, 1, 0), id="between two"),
        pytest.param((5, 0, 0), (4, 3, 3), id="above all"),
        pytest.param((2, 3, 0), (2, 6, 2), id="below all"),
    ],
)
def test_unknown_firmware_behaves_as_the_nearest_lower_one(firmware: Version, behaves_as: Version) -> None:
    """A firmware without known facts reports its own version and behaves as a known one."""
    unit = _unit(firmware=firmware)

    assert unit.profile.firmware == behaves_as
    assert _values(unit.handle(_request(4, 2, 1))) == [airfi_simulator.version_to_register(firmware)]


def test_modbus_option_reports_another_map() -> None:
    """Another register map is reported with its own register counts, and registers it lacks are left out."""
    unit = _unit(map_version=(1, 5, 0))

    assert _values(unit.handle(_request(4, 2, 2))) == [433, 150]
    assert len(unit.input_registers) == 31
    assert unit.holding_registers == [3, 0, 0, 0, 200, 0, 0, 0, 0, 0, 0, 0]
    assert _fan_control(unit) == (55, 63)


@pytest.mark.parametrize(
    ("firmware", "count", "expected"),
    [
        pytest.param((4, 3, 3), 30, 30, id="4.3.3 the limit"),
        pytest.param((4, 3, 3), 31, None, id="4.3.3 over the limit"),
        pytest.param((4, 3, 3), 0, None, id="4.3.3 nothing"),
        pytest.param((4, 1, 0), 31, 30, id="4.1.0 over the limit"),
        pytest.param((4, 1, 0), 0, 0, id="4.1.0 nothing"),
        pytest.param((2, 7, 0), 40, 30, id="2.7.0 over the limit"),
        pytest.param((2, 6, 2), 40, 40, id="2.6.2 no limit"),
    ],
)
def test_long_reads(firmware: Version, count: int, expected: int | None) -> None:
    """Firmware 4.3.3 refuses a read of no or over 30 registers with exception 3; older firmware cuts it to 30, but 2.6.2."""
    response = _unit(firmware=firmware).handle(_request(3, 1, count))

    if expected is None:
        assert response[7:] == bytes([0x83, 3])
    else:
        assert len(_values(response)) == expected


MODEL_60 = 1
MODEL_250_ELECTRIC = 9
MODEL_250_WATER = 11
MODEL_350_ELECTRIC = 13
MODEL_C5_WATER = 19
MODEL_250_ENT = 31


def _refused(unit: Any, address: int, value: int) -> bool:
    response = unit.handle(_request(6, address, value))
    assert response[7:] in (struct.pack(">BHH", 6, address, value), bytes([0x86, 3]))
    return response[7] == 0x86


@pytest.mark.parametrize(
    ("firmware", "model", "address", "value", "refused"),
    [
        pytest.param((3, 4, 0), MODEL_60, 1, 0, True, id="3.4.0 speed 0"),
        pytest.param((3, 4, 0), MODEL_350_ELECTRIC, 1, 0, False, id="3.4.0 speed 0 on 350"),
        pytest.param((3, 4, 0), MODEL_250_ENT, 1, 0, True, id="3.4.0 speed 0 on 250 ENT"),
        pytest.param((3, 8, 1), MODEL_60, 1, 0, False, id="3.8.1 speed 0"),
        pytest.param((4, 3, 3), MODEL_60, 1, 6, True, id="speed 6"),
        pytest.param((3, 2, 0), MODEL_250_WATER, 5, 120, False, id="3.2.0 low setpoint on 250 water"),
        pytest.param((3, 4, 0), MODEL_250_WATER, 5, 120, True, id="3.4.0 low setpoint on 250 water"),
        pytest.param((3, 4, 0), MODEL_C5_WATER, 5, 120, False, id="3.4.0 low setpoint on C5 water"),
        pytest.param((3, 8, 1), MODEL_C5_WATER, 5, 120, True, id="3.8.1 low setpoint on C5 water"),
        pytest.param((4, 3, 3), MODEL_60, 5, 120, False, id="low setpoint"),
        pytest.param((4, 3, 3), MODEL_60, 5, 49, True, id="too low setpoint"),
        pytest.param((3, 4, 0), MODEL_C5_WATER, 48, 8, False, id="3.4.0 low threshold on C5 water"),
        pytest.param((3, 8, 1), MODEL_C5_WATER, 48, 8, True, id="3.8.1 low threshold on C5 water"),
        pytest.param((2, 8, 0), MODEL_250_ELECTRIC, 10, 76, True, id="direct control on 250"),
        pytest.param((3, 4, 0), MODEL_250_ENT, 10, 76, False, id="3.4.0 direct control on 250 ENT"),
        pytest.param((3, 8, 1), MODEL_250_ENT, 10, 76, True, id="3.8.1 direct control on 250 ENT"),
        pytest.param((3, 8, 1), MODEL_60, 6, 3, True, id="3.8.1 AUX3 setpoint"),
        pytest.param((4, 0, 0), MODEL_60, 6, 3000, False, id="4.0.0 AUX3 setpoint"),
        pytest.param((4, 0, 0), MODEL_60, 7, 3001, True, id="4.0.0 AUX4 setpoint"),
        pytest.param((4, 3, 3), MODEL_60, 53, 99, False, id="99 for off"),
        pytest.param((4, 3, 3), MODEL_60, 53, 98, True, id="98"),
        pytest.param((4, 3, 3), MODEL_60, 66, 0xFFFF, True, id="no humidity"),
        pytest.param((4, 3, 3), MODEL_60, 68, 0xFFFF, False, id="any temperature"),
    ],
)
def test_firmware_and_model_decide_what_a_write_accepts(
    firmware: Version, model: int, address: int, value: int, *, refused: bool
) -> None:
    """A write outside what the firmware accepts on the model gives exception 3."""
    assert _refused(_unit(firmware=firmware, model=model), address, value) is refused


@pytest.mark.parametrize("firmware", [profile.firmware for profile in airfi_simulator.FIRMWARE_PROFILES])
def test_firmware_accepts_every_value_the_integration_writes(firmware: Version) -> None:
    """No firmware refuses a value in the integration's own ranges, apart from the documented exceptions."""
    registers = airfi_simulator.registers
    profile = airfi_simulator.profile_for(firmware)
    written = [
        register
        for register in vars(registers).values()
        if isinstance(register, registers.Register) and register.encode and register.address <= profile.holding_count
    ]
    assert written

    refused = {
        (str(register), model, value)
        for register in written
        for model in range(1, 47)
        for value in register.accepts
        if value not in profile.accepted_values(register.address, model)
    }

    water_models = {11, 12, 15, 16} if firmware == (3, 4, 0) else {11, 12, 15, 16, 19, 20, 33, 34, 37, 38}
    expected = set()
    if firmware < (3, 8, 1):
        expected |= {("4x00001", model, 0) for model in range(1, 47) if not 9 <= model <= 16}
    if firmware >= (3, 4, 0):
        expected |= {("4x00005", model, value) for model in water_models for value in range(50, 130)}
        expected |= {("4x00048", model, value) for model in water_models for value in range(1, 9)}
    assert refused == expected


def test_integration_ranges_leave_out_nothing_the_unit_accepts() -> None:
    """The integration offers every value the newest firmware takes, except those the unit ignores or stores as others."""
    registers = airfi_simulator.registers
    profile = airfi_simulator.FIRMWARE_PROFILES[0]

    wider = {
        str(register)
        for register in vars(registers).values()
        if isinstance(register, registers.Register)
        and register.encode
        and any(
            value in profile.accepted_values(register.address, MODEL_60)
            for value in (register.accepts[0] - 1, register.accepts[-1] + 1)
            if value >= 0
        )
    }

    assert wider == {str(registers.FORCED_CONTROL), str(registers.FILTER_CHANGE_INTERVAL)}


@pytest.mark.parametrize(
    ("options", "address", "written", "stored"),
    [
        pytest.param({}, 5, 215, 210, id="whole degrees"),
        pytest.param({}, 52, 179, 170, id="whole degrees away"),
        pytest.param({}, 12, 257, 1, id="low byte"),
        pytest.param({}, 8, 257, 1, id="low byte of the filter interval"),
        pytest.param({}, 2, 3, 0, id="ignored forced control"),
        pytest.param({"model": MODEL_60}, 35, 80, 80, id="fan speed setting"),
        pytest.param({"model": MODEL_250_ELECTRIC}, 35, 80, 75, id="fan speed setting on 250"),
        pytest.param({"model": MODEL_250_ENT}, 44, 80, 75, id="fan speed setting on 250 ENT"),
        pytest.param({"model": MODEL_250_ENT, "firmware": (3, 4, 0)}, 44, 80, 80, id="3.4.0 on 250 ENT"),
        pytest.param({"firmware": (3, 8, 1)}, 7, 50, 0, id="3.8.1 AUX4 setpoint"),
        pytest.param({"firmware": (3, 8, 1)}, 6, 2, 0, id="3.8.1 AUX3 setpoint"),
        pytest.param({"firmware": (4, 0, 0)}, 6, 2, 2, id="4.0.0 AUX3 setpoint"),
    ],
)
def test_value_the_unit_keeps(options: dict[str, Any], address: int, written: int, stored: int) -> None:
    """Some registers keep another value than the one written, though the write succeeds."""
    unit = _unit(**options)

    assert not _refused(unit, address, written)
    assert _values(unit.handle(_request(3, address, 1))) == [stored]


def _holding_value(unit: Any, address: int) -> int:
    return _values(unit.handle(_request(3, address, 1)))[0]


def test_filter_guard_reads_1_whatever_is_written() -> None:
    """Without the guard and a calibration, 4x24 accepts a write and still reads 1."""
    unit = _unit()

    for value in (0, 2):
        assert not _refused(unit, 24, value)
        assert _holding_value(unit, 24) == 1


@pytest.mark.parametrize(("address", "limit"), [(53, 17), (54, 4)])
def test_aux2_control_needs_a_limit_turned_off(address: int, limit: int) -> None:
    """4x55 reads 2 while neither 4x53 nor 4x54 is 99, and what is written to it otherwise."""
    unit = _unit()
    unit.handle(_request(6, 55, 1))
    assert _holding_value(unit, 55) == 2

    unit.handle(_request(6, address, 99))
    unit.handle(_request(6, 55, 1))
    assert _holding_value(unit, 55) == 1

    unit.handle(_request(6, address, limit))
    assert _holding_value(unit, 55) == 2


@pytest.mark.parametrize(("firmware", "limit"), [((2, 9, 3), 65532), ((3, 0, 2), 4)])
def test_preheating_limit_is_signed_on_old_firmware(firmware: Version, limit: int) -> None:
    """4x54 starts as -4 on firmware 2.9.3 and as 4 on newer."""
    assert _holding_value(_unit(firmware=firmware), 54) == limit


def test_aux3_setpoint_sets_the_constant_pressure_mode_on_old_firmware() -> None:
    """Firmware 3.8.1 and older puts a write to 4x06 into 4x09."""
    unit = _unit(firmware=(3, 8, 1))

    unit.handle(_request(6, 6, 2))

    assert _values(unit.handle(_request(3, 6, 4))) == [0, 0, 0, 2]


@pytest.mark.parametrize(
    "text", [pytest.param(t, id=t) for t in ("3.1", "3.1.x", "a.b.c", "2.10.0", "0.2.0", "10.0.0")]
)
def test_invalid_version_is_refused(text: str) -> None:
    """Versions need three numeric parts."""
    with pytest.raises(argparse.ArgumentTypeError, match="invalid version"):
        airfi_simulator.parse_version(text)


@pytest.mark.parametrize("text", [pytest.param(t, id=t) for t in ("-1", "4294967296", "x")])
def test_invalid_serial_is_refused(text: str) -> None:
    """Serial numbers must fit the announcement's 32 bits."""
    with pytest.raises(argparse.ArgumentTypeError, match="invalid serial"):
        airfi_simulator.parse_serial(text)


@pytest.mark.parametrize("text", [pytest.param(t, id=t) for t in ("localhost", "127.0.0", "::1")])
def test_invalid_ip_is_refused(text: str) -> None:
    """The announcement carries an IPv4 address."""
    with pytest.raises(argparse.ArgumentTypeError, match="invalid IPv4"):
        airfi_simulator.parse_ipv4(text)


def test_sensor_values_drift_only_after_the_interval(monkeypatch: pytest.MonkeyPatch) -> None:
    """Temperatures move by up to 2 and humidity by up to 1 per drift, no sooner than every 5 s; missing sensors stay."""
    monkeypatch.setattr(airfi_simulator.random, "randint", lambda _low, high: high)
    now = [0.0]
    unit = _unit(clock=lambda: now[0])
    sensors = {4: 52, 5: 64916, 6: 215, 7: 83, 8: 200, 9: 64916, 23: 45}

    unit.handle(_request(4, 1, 30))
    assert {register: _input(unit, register) for register in sensors} == sensors

    now[0] = 5.0
    unit.handle(_request(4, 1, 30))
    assert {register: _input(unit, register) for register in sensors} == {
        4: 54,
        5: 64916,
        6: 217,
        7: 85,
        8: 202,
        9: 64916,
        23: 46,
    }


@pytest.mark.parametrize("direction", [-1, 1])
def test_sensor_values_stay_near_their_start(monkeypatch: pytest.MonkeyPatch, direction: int) -> None:
    """However long the simulator runs, a temperature stays within 2 °C of its start and humidity within 5 %."""
    monkeypatch.setattr(airfi_simulator.random, "randint", lambda _low, high: direction * high)
    now = [0.0]
    unit = _unit(clock=lambda: now[0])

    for now[0] in range(0, 1000, 10):
        unit.handle(_request(4, 1, 30))

    assert [_input(unit, register) for register in (4, 6, 7, 8)] == [
        start + 20 * direction for start in (52, 215, 83, 200)
    ]
    assert _input(unit, 23) == 45 + 5 * direction


def test_announcement_is_read_by_the_integration() -> None:
    """The integration's own parser reads the simulator's announcement."""
    packet = airfi_simulator.build_discovery_packet(ip="192.168.1.20", serial=12345678, model_id=3)

    assert packet == bytes([20, 1, 168, 192, 0xA0, 0x0F, 0x4E, 0x61, 0xBC, 0, 1, 3, 0, 0, 0])
    assert discovery.parse_announcement(packet, "192.168.1.20") == discovery.AirfiDiscoveredDevice(
        host="192.168.1.20", serial=12345678, model_id=3
    )


def _writer() -> MagicMock:
    writer = MagicMock()
    writer.drain = AsyncMock()
    writer.wait_closed = AsyncMock()
    return writer


async def test_connection_answers_each_request_until_closed() -> None:
    """Several requests on one connection each get their answer; silence for another Modbus ID."""
    reader = asyncio.StreamReader()
    reader.feed_data(_request(4, 1, 3, transaction=1) + _request(4, 1, 3, unit_id=5) + _request(3, 1, 1, transaction=2))
    reader.feed_eof()
    writer = _writer()

    await airfi_simulator.ModbusServer(_unit()).serve_client(reader, writer)

    responses = [call.args[0] for call in writer.write.call_args_list]
    assert [struct.unpack_from(">H", response)[0] for response in responses] == [1, 2]
    writer.close.assert_called_once()


async def test_connection_with_a_bad_length_is_closed() -> None:
    """A frame claiming an impossible length closes the connection without an answer."""
    reader = asyncio.StreamReader()
    reader.feed_data(struct.pack(">HHHB", 1, 0, 1000, 1))
    writer = _writer()

    await airfi_simulator.ModbusServer(_unit()).serve_client(reader, writer)

    writer.write.assert_not_called()
    writer.close.assert_called_once()


async def test_connection_closes_after_the_second_request_for_another_id(monkeypatch: pytest.MonkeyPatch) -> None:
    """After the second unanswered request for another ID, the unit closes the connection and reads no further."""
    monkeypatch.setattr(airfi_simulator, "WRONG_UNIT_ID_CLOSE_SECONDS", 0)
    reader = asyncio.StreamReader()
    reader.feed_data(_request(4, 1, 3, unit_id=5) + _request(4, 1, 3, unit_id=5) + _request(4, 1, 3))
    writer = _writer()

    await airfi_simulator.ModbusServer(_unit()).serve_client(reader, writer)

    writer.write.assert_not_called()
    writer.close.assert_called_once()


def test_unit_id_option_sets_the_id_the_unit_answers(monkeypatch: pytest.MonkeyPatch) -> None:
    """--unit-id takes 1-247 and defaults to 1."""
    monkeypatch.setattr(airfi_simulator.sys, "argv", ["airfi-simulator.py"])
    assert airfi_simulator.parse_args().unit_id == 1

    monkeypatch.setattr(airfi_simulator.sys, "argv", ["airfi-simulator.py", "--unit-id=5"])
    assert airfi_simulator.parse_args().unit_id == 5

    monkeypatch.setattr(airfi_simulator.sys, "argv", ["airfi-simulator.py", "--unit-id=0"])
    with pytest.raises(SystemExit):
        airfi_simulator.parse_args()


def _fan_control(unit: Any) -> tuple[int, int]:
    return _input(unit, 11), _input(unit, 12)


async def _connected(port: int) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    """Connect a client and make sure the server has accepted it."""
    client = await asyncio.open_connection("127.0.0.1", port)
    await _exchange(client)
    return client


async def _exchange(client: tuple[asyncio.StreamReader, asyncio.StreamWriter], transaction: int = 1) -> bytes:
    reader, writer = client
    writer.write(_request(4, 1, 1, transaction=transaction))
    return await reader.readexactly(11)


@pytest.mark.parametrize("firmware", [(4, 3, 3), (4, 1, 0)], ids=["4.3.3", "4.1.0"])
async def test_new_client_replaces_the_older_one(firmware: Version, socket_enabled: None) -> None:
    """Firmware 4.3.3 closes the older connection; older firmware responds to the newer client instead of it."""
    unit = _unit(firmware=firmware)
    server = await asyncio.start_server(airfi_simulator.ModbusServer(unit).serve_client, "127.0.0.1", 0)
    async with server:
        port = server.sockets[0].getsockname()[1]
        older = await _connected(port)
        newer = await _connected(port)

        if firmware == (4, 3, 3):
            assert await older[0].read() == b""
            assert struct.unpack_from(">H", await _exchange(newer, transaction=5))[0] == 5
        else:
            older[1].write(_request(6, 1, 5, transaction=9))
            assert struct.unpack_from(">H", await newer[0].readexactly(12))[0] == 9
            assert unit.holding_registers[0] == 5

            older[1].close()
            assert await newer[0].read() == b""

        for _, writer in (older, newer):
            writer.close()


async def test_client_that_reconnects_does_not_replace_itself() -> None:
    """A connection that closes just after the next one opened leaves that one open, also on older firmware."""
    server = airfi_simulator.ModbusServer(_unit(firmware=(4, 1, 0)))
    older, newer = asyncio.StreamReader(), asyncio.StreamReader()
    newer_writer = _writer()
    older.feed_data(_request(4, 1, 1))
    serving_older = asyncio.create_task(server.serve_client(older, older_writer := _writer()))
    while not older_writer.write.called:
        await asyncio.sleep(0)

    serving_newer = asyncio.create_task(server.serve_client(newer, newer_writer))
    await asyncio.sleep(0)
    older.feed_eof()
    await serving_older
    newer_writer.close.assert_not_called()

    newer.feed_data(_request(4, 1, 1))
    newer.feed_eof()
    await serving_newer
    newer_writer.write.assert_called_once()


async def test_older_client_is_ignored_once_the_newer_one_has_left() -> None:
    """Older firmware carries out nothing the older client sends after the newer one left."""
    unit = _unit(firmware=(4, 1, 0))
    server = airfi_simulator.ModbusServer(unit)
    older, newer = asyncio.StreamReader(), asyncio.StreamReader()
    older_writer, newer_writer = _writer(), _writer()
    older.feed_data(_request(4, 1, 1))
    serving_older = asyncio.create_task(server.serve_client(older, older_writer))
    while not older_writer.write.called:
        await asyncio.sleep(0)

    newer.feed_eof()
    await server.serve_client(newer, newer_writer)
    older.feed_data(_request(6, 1, 5))
    older.feed_eof()
    await serving_older

    assert unit.holding_registers[0] == 3
    older_writer.write.assert_called_once()
    newer_writer.write.assert_not_called()


async def test_client_that_leaves_after_a_wrong_id_does_not_close_the_next_one() -> None:
    """The wait before closing for a wrong Modbus ID ends when that client leaves, before the next one connects."""
    server = airfi_simulator.ModbusServer(_unit(firmware=(4, 1, 0)))
    leaving = asyncio.StreamReader()
    leaving.feed_data(_request(4, 1, 1, unit_id=5) * 2)
    leaving.feed_eof()

    async with asyncio.timeout(airfi_simulator.WRONG_UNIT_ID_CLOSE_SECONDS / 2):
        await server.serve_client(leaving, _writer())

    following, writer = asyncio.StreamReader(), _writer()
    following.feed_data(_request(4, 1, 1))
    following.feed_eof()
    await server.serve_client(following, writer)
    writer.write.assert_called_once()


def test_boost_counts_down_once_a_minute_and_zero_stops_it() -> None:
    """A new boost drops one minute at once and one per minute after that; writing 0 stops it."""
    now = [0.0]
    unit = _unit(clock=lambda: now[0])

    unit.handle(_request(6, 62, 30))
    assert _holding(unit, 62) == 29

    now[0] = 59.0
    unit.handle(_request(3, 62, 1))
    assert _holding(unit, 62) == 29

    now[0] = 180.0
    unit.handle(_request(3, 62, 1))
    assert _holding(unit, 62) == 26

    unit.handle(_request(6, 62, 0))
    now[0] = 600.0
    unit.handle(_request(3, 62, 1))
    assert _holding(unit, 62) == 0


@pytest.mark.parametrize("minutes", [1, 3])
def test_boost_runs_through_its_last_minute(minutes: int) -> None:
    """The fans stay raised until the time is up, although 4x62 reads 0 for the last minute."""
    now = [0.0]
    unit = _unit(clock=lambda: now[0])
    unit.handle(_request(6, 62, minutes))

    now[0] = 60.0 * minutes - 1
    assert _values(unit.handle(_request(3, 62, 1))) == [0]
    assert _fan_control(unit) == (71, 81)

    now[0] = 60.0 * minutes
    unit.handle(_request(3, 62, 1))
    assert _fan_control(unit) == (55, 63)


@pytest.mark.parametrize(
    ("speed", "percent", "writes", "expected"),
    [
        pytest.param(3, 50, [], (82, 94), id="speed 3 boosted by half"),
        pytest.param(4, 50, [], (66, 75), id="speed 4 would pass 100 %, no boost"),
        pytest.param(4, 33, [], (87, 99), id="speed 4 just under 100 %"),
        pytest.param(4, 25, [(38, 80)], (82, 100), id="speed 4 at exactly 100 %"),
        pytest.param(4, 34, [], (66, 75), id="speed 4 would be 100.5 %, no boost"),
        pytest.param(5, 50, [(12, 1)], (40, 45), id="away runs speed 1, boosted"),
    ],
)
def test_boost_raises_the_fan_control_unless_a_fan_would_pass_100(
    speed: int, percent: int, writes: list[tuple[int, int]], expected: tuple[int, int]
) -> None:
    """A boost multiplies both fans by the boost speed, and does nothing if either would go above 100 %."""
    unit = _unit()

    for write in [(63, percent), (1, speed), *writes, (62, 30)]:
        unit.handle(_request(6, *write))

    assert _fan_control(unit) == expected


def test_fan_control_follows_the_speed_without_a_boost() -> None:
    """With no boost the fans run at the speed step's own values."""
    unit = _unit()

    assert _fan_control(unit) == (55, 63)


def _fan_rpm(unit: Any) -> tuple[int, int]:
    return _input(unit, 21), _input(unit, 22)


def test_away_runs_speed_1_and_home_puts_the_previous_speed_back() -> None:
    """Away mode sets the speed to 1 and forced control to away; returning home restores the speed."""
    unit = _unit()
    unit.handle(_request(6, 1, 4))

    unit.handle(_request(6, 12, 1))
    assert _modes(unit) == [1, 2, 1, 1, 1, 2]

    unit.handle(_request(6, 12, 0))
    assert _modes(unit) == [4, 0, 0, 0, 4, 0]


@pytest.mark.parametrize(
    ("writes", "speed"),
    [
        pytest.param([(1, 4), (12, 1), (12, 1), (12, 0)], 1, id="away twice"),
        pytest.param([(1, 4), (12, 1), (2, 2), (12, 0)], 1, id="away by both registers"),
        pytest.param([(1, 2), (12, 1), (12, 0), (1, 4), (12, 0)], 2, id="home twice"),
        pytest.param([(1, 4), (12, 0)], 1, id="home before any away"),
        pytest.param([(1, 2), (12, 1), (12, 0), (1, 4), (2, 0)], 4, id="forced control off at home"),
    ],
)
def test_each_away_saves_the_speed_and_each_home_puts_the_saved_one_back(
    writes: list[tuple[int, int]], speed: int
) -> None:
    """The unit does not look at the mode it is in, except for 4x02 = 0, which changes nothing at home."""
    unit = _unit()

    for write in writes:
        unit.handle(_request(6, *write))

    assert _modes(unit) == [speed, 0, 0, 0, speed, 0]


@pytest.mark.parametrize(("model", "speed"), [(3, 1), (9, 0), (16, 0), (30, 1), (31, 0), (38, 0), (39, 1)])
def test_only_models_250_and_350_return_to_a_stop_by_speed_0(model: int, speed: int) -> None:
    """Away mode starts fans that speed 0 has stopped; at home again, most models keep them running at speed 1."""
    unit = _unit(model=model)

    for write in [(1, 0), (12, 1), (12, 0)]:
        unit.handle(_request(6, *write))

    assert _modes(unit) == [speed, 0, 0, 0, speed, 0]


def test_boost_leaves_the_fan_speed_and_raises_the_rpm() -> None:
    """A boost keeps 3x24 at the selected speed while the fans turn faster."""
    unit = _unit()
    before = _fan_rpm(unit)

    unit.handle(_request(6, 62, 30))

    assert _input(unit, 24) == 3
    assert all(boosted > running for boosted, running in zip(_fan_rpm(unit), before, strict=True))


@pytest.mark.parametrize(
    ("speed", "expected"),
    [
        pytest.param(0, (0, 0), id="stopped"),
        pytest.param(1, (779, 599), id="speed 1"),
        pytest.param(3, (2068, 1679), id="speed 3"),
    ],
)
def test_fan_rpm_follows_the_control(speed: int, expected: tuple[int, int]) -> None:
    """Each fan turns at the rpm measured at its control %, and stands at 0 %."""
    unit = _unit()

    unit.handle(_request(6, 1, speed))

    assert _fan_rpm(unit) == expected
    assert _input(unit, 24) == speed


def test_fan_control_follows_the_unit_settings() -> None:
    """The control % of a speed is the unit's own setting for it, 4x35-39 supply and 4x40-44 extract."""
    unit = _unit()

    unit.handle(_request(6, 37, 50))
    unit.handle(_request(6, 42, 45))

    assert _fan_control(unit) == (45, 50)


@pytest.mark.parametrize(
    ("firmware", "has_control", "has_rpm"),
    [
        pytest.param((2, 7, 1), False, False, id="2.7.1"),
        pytest.param((2, 8, 0), True, False, id="2.8.0"),
        pytest.param((3, 4, 0), True, False, id="3.4.0"),
        pytest.param((3, 8, 1), True, True, id="3.8.1"),
    ],
)
def test_fan_readings_follow_the_firmware(firmware: Version, *, has_control: bool, has_rpm: bool) -> None:
    """A firmware that does not fill a fan reading yet reads 0 there while the fans run."""
    unit = _unit(firmware=firmware)

    assert all(_fan_control(unit)) is has_control
    assert all(_fan_rpm(unit)) is has_rpm
    assert _input(unit, 24) == 3


@pytest.mark.parametrize(("x", "expected"), [(0, 0), (35, 959), (100, 2668), (120, 2668)])
def test_interpolate(x: int, expected: int) -> None:
    """Values between points lie on the line through them; past the last point the last value holds."""
    assert airfi_simulator.interpolate(airfi_simulator.SUPPLY_FAN_RPM_BY_CONTROL, x) == expected


def _alarms(unit: Any) -> tuple[int, int, int]:
    return (
        _input(unit, 17),
        _input(unit, 19),
        _input(unit, 32),
    )


def test_emergency_stop_stops_the_fans_and_sets_e1_until_released() -> None:
    """4x02 = 1 stops both fans and sets 3x17 and E1; 4x02 = 0 lets them run again."""
    unit = _unit()
    running = (_fan_control(unit), _fan_rpm(unit))
    forced = 2

    unit.handle(_request(6, forced, 1))

    assert _alarms(unit) == (1, 0, 0b10)
    assert (_fan_control(unit), _fan_rpm(unit)) == ((0, 0), (0, 0))

    unit.handle(_request(6, forced, 0))

    assert _alarms(unit) == (0, 0, 0)
    assert (_fan_control(unit), _fan_rpm(unit)) == running


def _modes(unit: Any) -> list[int]:
    """Return 4x01, 4x02, 4x12, 3x16, 3x24 and 3x25."""
    holding = _values(unit.handle(_request(3, 1, 12)))
    inputs = _values(unit.handle(_request(4, 16, 10)))
    return [holding[0], holding[1], holding[11], inputs[0], inputs[8], inputs[9]]


def test_forced_control_stops_starts_away_mode_and_ends_both() -> None:
    """A stop reads as speed 0 and keeps a speed written meanwhile; 4x02 = 2 is away mode and 4x02 = 0 ends either."""
    unit = _unit()

    unit.handle(_request(6, 2, 1))
    assert _modes(unit) == [0, 1, 0, 0, 0, 1]

    unit.handle(_request(6, 1, 4))
    unit.handle(_request(6, 2, 4))
    assert _modes(unit) == [0, 1, 0, 0, 0, 1]

    unit.handle(_request(6, 2, 2))
    assert _modes(unit) == [1, 2, 1, 1, 1, 2]

    unit.handle(_request(6, 2, 0))
    assert _modes(unit) == [4, 0, 0, 0, 4, 0]


def test_away_mode_does_not_end_a_stop() -> None:
    """4x12 = 1 during a stop leaves the fans stopped; 4x02 = 0 then ends both."""
    unit = _unit()
    unit.handle(_request(6, 2, 1))

    unit.handle(_request(6, 12, 1))
    assert _modes(unit) == [0, 1, 1, 1, 0, 1]

    unit.handle(_request(6, 2, 0))
    assert _modes(unit) == [3, 0, 0, 0, 3, 0]


@pytest.mark.parametrize("release", [(2, 0), (27, 0)], ids=["forced control off", "acknowledgement off"])
def test_acknowledgement_keeps_a_stop_whose_cause_has_ended(release: tuple[int, int]) -> None:
    """With 4x27 = 1 a stop outlives the fire risk alarm, and 4x02 = 2, until 4x02 = 0 or 4x27 = 0."""
    unit = _unit(fixed_input_registers={39: 1})
    unit.handle(_request(6, 27, 1))

    unit.handle(_request(6, *release))
    assert _alarms(unit)[0] == 1
    unit.handle(_request(6, 27, 1))

    unit.fixed_input_registers[39] = 0
    unit.handle(_request(6, 2, 2))
    assert _alarms(unit) == (1, 0, 0b10)
    assert _modes(unit) == [0, 1, 1, 1, 0, 1]

    unit.handle(_request(6, *release))
    assert _alarms(unit) == (0, 0, 0)


def test_ending_the_acknowledgement_keeps_a_stop_by_forced_control() -> None:
    """4x27 = 0 releases only a held stop; one started with 4x02 = 1 stays on."""
    unit = _unit()
    unit.handle(_request(6, 27, 1))
    unit.handle(_request(6, 2, 1))

    unit.handle(_request(6, 27, 0))

    assert _alarms(unit) == (1, 0, 0b10)
    assert _modes(unit) == [0, 1, 0, 0, 0, 1]


def test_stop_ends_with_its_cause_without_acknowledgement() -> None:
    """With 4x27 = 0 the fans start again as soon as the fire risk alarm ends."""
    unit = _unit(fixed_input_registers={39: 1})

    unit.fixed_input_registers[39] = 0
    unit.handle(_request(4, 1, 1))

    assert _alarms(unit) == (0, 0, 0)
    assert _modes(unit) == [3, 0, 0, 0, 3, 0]


@pytest.mark.parametrize(
    ("model", "acknowledgement", "expected"),
    [
        pytest.param(11, 0, (0, 0, 0b100000), id="water coil"),
        pytest.param(11, 1, (1, 0, 0b100010), id="water coil, acknowledgement on"),
        pytest.param(9, 1, (0, 0, 0b100000), id="no water coil, acknowledgement on"),
    ],
)
def test_freezing_risk_alarm_stops_the_fans_and_sets_e5(
    model: int, acknowledgement: int, expected: tuple[int, int, int]
) -> None:
    """Freeze protection stops both fans and leaves the speed; only a held water coil alarm is an emergency stop."""
    unit = _unit(model=model, fixed_input_registers={18: 1})

    unit.handle(_request(6, 27, acknowledgement))

    assert _alarms(unit) == expected
    assert (_fan_control(unit), _fan_rpm(unit)) == ((0, 0), (0, 0))
    assert _input(unit, 24) == (0 if acknowledgement and model == 11 else 3)


@pytest.mark.parametrize("register", [35, 36])
def test_pressure_alarm_sets_e9_and_leaves_the_fans_running(register: int) -> None:
    """A constant pressure alarm is shown as E9 and stops nothing."""
    unit = _unit(fixed_input_registers={register: 1})

    assert _alarms(unit) == (0, 0, 0b1000000000)
    assert _fan_control(unit) == (55, 63)


def test_input_registers_repeat_settings() -> None:
    """3x28-31 repeat the temperature, AUX3 and AUX4 setpoints and the filter change interval."""
    unit = _unit()
    for address, value in ((5, 180), (6, 700), (7, 50), (8, 2)):
        unit.handle(_request(6, address, value))

    assert _values(unit.handle(_request(4, 28, 4))) == [180, 700, 50, 2]


@pytest.mark.parametrize(
    ("fixed", "expected"),
    [
        pytest.param({17: 1}, (1, 0, 0b10), id="hardwired stop"),
        pytest.param({39: 1}, (1, 0, 0b11), id="fire risk alarm"),
        pytest.param({32: 0b10}, (1, 0, 0b10), id="fixed E1"),
    ],
)
def test_fixed_stop_or_fire_risk_alarm_stops_the_fans(fixed: dict[int, int], expected: tuple[int, int, int]) -> None:
    """A fixed hardwired stop, fire risk alarm or E1 stops the fans and sets 3x17 as 4x02 does; fire also sets E0."""
    unit = _unit(fixed_input_registers=fixed)

    assert _alarms(unit) == expected
    assert _fan_rpm(unit) == (0, 0)


@pytest.mark.parametrize("firmware", [(3, 4, 0), (4, 3, 3)])
@pytest.mark.parametrize(
    ("fixed", "write", "cause"),
    [
        pytest.param({17: 1}, None, "emergency_stop", id="hardwired stop"),
        pytest.param({39: 1}, None, "fire_risk_alarm", id="fire risk alarm"),
        pytest.param({18: 1}, None, "freezing_risk", id="freezing risk alarm"),
        pytest.param({}, (2, 1), "emergency_stop", id="emergency stop by a command"),
        pytest.param({}, (1, 0), "speed_0", id="speed 0"),
    ],
)
def test_integration_names_each_stop_from_the_registers_the_unit_reports(
    firmware: Version, fixed: dict[int, int], write: tuple[int, int] | None, cause: str
) -> None:
    """Every emergency stop also reads as speed 0, which the integration must not take for a stop by speed 0."""
    unit = _unit(firmware=firmware, model=min(airfi_simulator.MODELS_250), fixed_input_registers=fixed)
    if write is not None:
        unit.handle(_request(6, *write))
    inputs, holdings = (
        [_values(unit.handle(_request(function, address, 1)))[0] for address in range(1, 45)] for function in (4, 3)
    )
    monitor = ventilation.VentilationMonitor()

    state = monitor.update(data_processing.AirfiDeviceData("", "", holdings, inputs), 0)

    assert not state.running
    assert state.stop_cause == cause
    assert monitor.stop_cause == cause


@pytest.mark.parametrize(
    ("errors", "stopped_fan"),
    [(0b1000, 0), (0b10000, 1)],
)
def test_fan_error_sets_the_fan_fault_and_stands_that_fan(errors: int, stopped_fan: int) -> None:
    """E3 or E4 turns 3x19 on and that fan reads 0 rpm at its usual control %, while the other keeps turning."""
    unit = _unit(fixed_input_registers={32: errors})

    assert _alarms(unit) == (0, 1, errors)
    assert 0 not in _fan_control(unit)
    rpm = _fan_rpm(unit)
    assert rpm[stopped_fan] == 0
    assert rpm[1 - stopped_fan] > 0


def test_fixed_input_register_holds_its_value() -> None:
    """A fixed register keeps its value through writes and the passing time."""
    clock = [0.0]
    unit = _unit(fixed_input_registers={37: 3, 4: 65000}, clock=lambda: clock[0])

    clock[0] = 120.0
    unit.handle(_request(4, 1, 40))
    unit.handle(_request(6, 1, 5))

    assert (_input(unit, 37), _input(unit, 4)) == (3, 65000)


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        pytest.param([], [], id="none"),
        pytest.param(["--input-register=39=1", "--input-register=32=8"], [(39, 1), (32, 8)], id="repeated"),
    ],
)
def test_input_register_option(
    monkeypatch: pytest.MonkeyPatch, argv: list[str], expected: list[tuple[int, int]]
) -> None:
    """--input-register takes ADDRESS=VALUE and may be repeated."""
    monkeypatch.setattr(airfi_simulator.sys, "argv", ["airfi-simulator.py", *argv])
    assert airfi_simulator.parse_args().input_register == expected


@pytest.mark.parametrize("text", ["39", "a=1", "19=1", "17=0", "17=2", "3=300", "0=1", "39=65536", "39=-1"])
def test_invalid_input_register_is_refused(text: str) -> None:
    """A malformed pair, a version register, a derived flag or an out-of-range value is refused."""
    with pytest.raises(argparse.ArgumentTypeError):
        airfi_simulator.parse_input_register(text)


def test_filter_reminder_accepts_only_a_reset() -> None:
    """4x34 takes 0 and refuses any other value with exception 3."""
    unit = _unit()
    unit.holding_registers[34 - 1] = 1

    assert unit.handle(_request(6, 34, 1))[7:] == bytes([0x86, 3])
    assert _values(unit.handle(_request(3, 34, 1))) == [1]

    unit.handle(_request(6, 34, 0))
    assert _values(unit.handle(_request(3, 34, 1))) == [0]


@pytest.mark.parametrize(
    ("address", "value", "stored"),
    [(60, 199, 900), (60, 200, 200), (60, 3000, 3000), (60, 3001, 900), (61, 1, 1), (61, 2, 0)],
)
def test_carbon_dioxide_boost_refuses_values_outside_its_range(address: int, value: int, stored: int) -> None:
    """4x60 takes 200 to 3000 ppm and 4x61 takes 0 or 1; other values answer with exception 3 and leave the register."""
    unit = _unit()

    response = unit.handle(_request(6, address, value))

    assert (response[7:] == bytes([0x86, 3])) is (stored != value)
    assert _values(unit.handle(_request(3, address, 1))) == [stored]


@pytest.mark.parametrize(("written", "stored"), [(0, 0), (6, 6), (7, 6)])
def test_filter_interval_is_stored_as_six_at_most(written: int, stored: int) -> None:
    """An interval over 6 is accepted and stored as 6."""
    unit = _unit()

    unit.handle(_request(6, 8, written))

    assert _values(unit.handle(_request(3, 8, 1))) == [stored]


@pytest.mark.parametrize(("options", "interval", "reminder"), [([], 0, 0), (["--filters-due"], 2, 1)])
async def test_filters_due_option(
    monkeypatch: pytest.MonkeyPatch, options: list[str], interval: int, reminder: int
) -> None:
    """--filters-due starts the unit with the reminder on; without it, the reminder is off as from the factory."""
    unit = _unit()
    monkeypatch.setattr(airfi_simulator, "AirfiSimulator", MagicMock(return_value=unit))
    monkeypatch.setattr(airfi_simulator.asyncio, "start_server", AsyncMock(side_effect=OSError))
    monkeypatch.setattr("sys.argv", ["airfi-simulator.py", "--serial=12345678", "--ip=127.0.0.2", *options])

    with pytest.raises(SystemExit):
        await airfi_simulator.run_simulator(airfi_simulator.parse_args())

    assert _values(unit.handle(_request(3, 8, 1))) == [interval]
    assert _values(unit.handle(_request(3, 34, 1))) == [reminder]
