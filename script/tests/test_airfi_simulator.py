"""Tests for the simulated Airfi unit in script/airfi-simulator.py."""

import argparse
import asyncio
from collections.abc import Callable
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


def _request(function: int, address: int, value: int, *, unit_id: int = 1, transaction: int = 7) -> bytes:
    return struct.pack(">HHHBBHH", transaction, 0, 6, unit_id, function, address, value)


def _unit(
    *,
    firmware: tuple[int, int, int] = (3, 8, 1),
    map_version: tuple[int, int, int] = (3, 0, 0),
    unit_id: int = 1,
    clock: Callable[[], float] = lambda: 0.0,
    fixed_input_registers: dict[int, int] | None = None,
) -> Any:
    return airfi_simulator.AirfiSimulator.for_versions(
        firmware=firmware,
        map_version=map_version,
        fixed_input_registers=fixed_input_registers,
        unit_id=unit_id,
        clock=clock,
    )


def _values(response: bytes) -> list[int]:
    count = response[8] // 2
    return list(struct.unpack(f">{count}H", response[9 : 9 + 2 * count]))


def test_reads_the_version_registers() -> None:
    """Input registers 1-3 hold hardware, firmware and register map versions."""
    response = _unit().handle(_request(4, 1, 3))

    assert isinstance(response, bytes)
    assert response[:8] == struct.pack(">HHHBB", 7, 0, 9, 1, 4)
    assert _values(response) == [160, 381, 300]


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
        pytest.param(4, 47, 2, id="input past the end"),
        pytest.param(3, 65, 2, id="holding past the end"),
        pytest.param(3, 1, 0, id="zero registers"),
        pytest.param(6, 66, 1, id="write past the end"),
    ],
)
def test_out_of_range_is_an_illegal_address(function: int, address: int, value: int) -> None:
    """Registers the map version lacks answer with exception 2."""
    response = _unit().handle(_request(function, address, value))

    assert isinstance(response, bytes)
    assert response[7:] == bytes([function | 0x80, 2])


def test_short_request_is_an_illegal_data_value() -> None:
    """A read without its address and count answers with exception 3."""
    response = _unit().handle(struct.pack(">HHHBB", 7, 0, 2, 1, 4))

    assert isinstance(response, bytes)
    assert response[7:] == bytes([4 | 0x80, 3])


def test_unknown_function_is_an_illegal_function() -> None:
    """A function the unit lacks answers with exception 1."""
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
    response = _unit(firmware=(3, 2, 0), map_version=(2, 7, 0)).handle(_request(4, address, count))

    assert isinstance(response, bytes)
    assert (response[7] == 4 | 0x80) is fails


@pytest.mark.parametrize(
    ("map_version", "counts"),
    [
        pytest.param((3, 4, 0), (50, 68), id="3.4"),
        pytest.param((3, 0, 0), (47, 65), id="3.0 reads 2.9"),
        pytest.param((2, 9, 0), (47, 65), id="2.9"),
        pytest.param((2, 8, 0), (44, 63), id="2.8"),
        pytest.param((2, 7, 0), (42, 59), id="2.7"),
        pytest.param((2, 6, 0), (40, 58), id="2.6 reads 2.5"),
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


def test_short_maps_leave_out_registers_they_lack() -> None:
    """Map 1.5 has 12 holding registers, so the minimum temperature (50) is not set."""
    assert airfi_simulator.build_holding_registers(map_version=(1, 5, 0)) == [3, 0, 0, 0, 200, 0, 0, 0, 0, 0, 0, 0]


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
    before = list(unit.input_registers)
    humidity = airfi_simulator.INPUT_REGISTER_RELATIVE_HUMIDITY - 1

    unit.handle(_request(4, 1, 30))
    assert unit.input_registers == before

    now[0] = 5.0
    unit.handle(_request(4, 1, 30))
    missing = {
        airfi_simulator.registers.SUPPLY_AIR_AFTER_HEAT_RECOVERY_TEMPERATURE.address,
        airfi_simulator.registers.WATER_COIL_TEMPERATURE.address,
    }
    fitted = set(airfi_simulator.TEMPERATURE_REGISTERS) - missing
    assert fitted
    assert all(unit.input_registers[r - 1] == before[r - 1] + 2 for r in fitted)
    assert all(unit.input_registers[r - 1] == before[r - 1] for r in missing)
    assert unit.input_registers[humidity] == before[humidity] + 1


def test_announcement_is_read_by_the_integration() -> None:
    """The integration's own parser reads the simulator's announcement."""
    packet = airfi_simulator.build_discovery_packet(ip="192.168.1.20", serial=12345678, model_id=3)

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

    await airfi_simulator.serve_client(_unit(), reader, writer)

    responses = [call.args[0] for call in writer.write.call_args_list]
    assert [struct.unpack_from(">H", response)[0] for response in responses] == [1, 2]
    writer.close.assert_called_once()


async def test_connection_with_a_bad_length_is_closed() -> None:
    """A frame claiming an impossible length closes the connection without an answer."""
    reader = asyncio.StreamReader()
    reader.feed_data(struct.pack(">HHHB", 1, 0, 1000, 1))
    writer = _writer()

    await airfi_simulator.serve_client(_unit(), reader, writer)

    writer.write.assert_not_called()
    writer.close.assert_called_once()


async def test_connection_closes_after_the_second_request_for_another_id(monkeypatch: pytest.MonkeyPatch) -> None:
    """After the second unanswered request for another ID, the unit closes the connection and reads no further."""
    monkeypatch.setattr(airfi_simulator, "WRONG_UNIT_ID_CLOSE_SECONDS", 0)
    reader = asyncio.StreamReader()
    reader.feed_data(_request(4, 1, 3, unit_id=5) + _request(4, 1, 3, unit_id=5) + _request(4, 1, 3))
    writer = _writer()

    await airfi_simulator.serve_client(_unit(), reader, writer)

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
    return (
        unit.input_registers[airfi_simulator.INPUT_REGISTER_EXHAUST_FAN_CONTROL - 1],
        unit.input_registers[airfi_simulator.INPUT_REGISTER_SUPPLY_FAN_CONTROL - 1],
    )


def test_boost_counts_down_once_a_minute_and_zero_stops_it() -> None:
    """A new boost drops one minute at once and one per minute after that; writing 0 stops it."""
    now = [0.0]
    unit = _unit(clock=lambda: now[0])
    boost_time = airfi_simulator.HOLDING_REGISTER_BOOST_TIME

    unit.handle(_request(6, boost_time, 30))
    assert unit.holding_registers[boost_time - 1] == 29

    now[0] = 59.0
    unit.handle(_request(3, boost_time, 1))
    assert unit.holding_registers[boost_time - 1] == 29

    now[0] = 180.0
    unit.handle(_request(3, boost_time, 1))
    assert unit.holding_registers[boost_time - 1] == 26

    unit.handle(_request(6, boost_time, 0))
    now[0] = 600.0
    unit.handle(_request(3, boost_time, 1))
    assert unit.holding_registers[boost_time - 1] == 0


@pytest.mark.parametrize(
    ("speed", "away", "expected"),
    [
        pytest.param(3, 0, (82, 94), id="speed 3 boosted by half"),
        pytest.param(4, 0, (66, 75), id="speed 4 would pass 100 %, no boost"),
        pytest.param(5, 1, (40, 45), id="away runs speed 1, boosted"),
    ],
)
def test_boost_raises_the_fan_control_unless_a_fan_would_pass_100(
    speed: int, away: int, expected: tuple[int, int]
) -> None:
    """A boost multiplies both fans by the boost speed, and does nothing if either would go above 100 %."""
    unit = _unit()
    unit.handle(_request(6, airfi_simulator.HOLDING_REGISTER_FAN_SPEED, speed))
    unit.handle(_request(6, airfi_simulator.HOLDING_REGISTER_FAN_ACTIVE, away))

    unit.handle(_request(6, airfi_simulator.HOLDING_REGISTER_BOOST_TIME, 30))

    assert _fan_control(unit) == expected


def test_fan_control_follows_the_speed_without_a_boost() -> None:
    """With no boost the fans run at the speed step's own values."""
    unit = _unit()

    assert _fan_control(unit) == (55, 63)


def _input(unit: Any, register: int) -> int:
    return unit.input_registers[register - 1]


def _fan_rpm(unit: Any) -> tuple[int, int]:
    return _input(unit, airfi_simulator.INPUT_REGISTER_SUPPLY_FAN_RPM), _input(
        unit, airfi_simulator.INPUT_REGISTER_EXHAUST_FAN_RPM
    )


def test_away_runs_speed_1_and_home_puts_the_previous_speed_back() -> None:
    """Away mode sets the speed to 1 and forced control to away; returning home restores the speed."""
    unit = _unit()
    speed, forced = airfi_simulator.HOLDING_REGISTER_FAN_SPEED, airfi_simulator.HOLDING_REGISTER_FORCED_CONTROL
    unit.handle(_request(6, speed, 4))

    unit.handle(_request(6, airfi_simulator.HOLDING_REGISTER_FAN_ACTIVE, 1))
    unit.handle(_request(6, airfi_simulator.HOLDING_REGISTER_FAN_ACTIVE, 1))

    assert (unit.holding_registers[speed - 1], unit.holding_registers[forced - 1]) == (1, 2)
    assert _input(unit, airfi_simulator.INPUT_REGISTER_FAN_SPEED) == 1
    assert _input(unit, airfi_simulator.INPUT_REGISTER_FORCED_CONTROL) == 2

    unit.handle(_request(6, airfi_simulator.HOLDING_REGISTER_FAN_ACTIVE, 0))

    assert (unit.holding_registers[speed - 1], unit.holding_registers[forced - 1]) == (4, 0)
    assert _input(unit, airfi_simulator.INPUT_REGISTER_FAN_SPEED) == 4
    assert _input(unit, airfi_simulator.INPUT_REGISTER_FORCED_CONTROL) == 0


def test_boost_leaves_the_fan_speed_and_raises_the_rpm() -> None:
    """A boost keeps 3x24 at the selected speed while the fans turn faster."""
    unit = _unit()
    before = _fan_rpm(unit)

    unit.handle(_request(6, airfi_simulator.HOLDING_REGISTER_BOOST_TIME, 30))

    assert _input(unit, airfi_simulator.INPUT_REGISTER_FAN_SPEED) == 3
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

    unit.handle(_request(6, airfi_simulator.HOLDING_REGISTER_FAN_SPEED, speed))

    assert _fan_rpm(unit) == expected
    assert _input(unit, airfi_simulator.INPUT_REGISTER_FAN_SPEED) == speed


@pytest.mark.parametrize(
    ("map_version", "has_control", "has_rpm"),
    [
        pytest.param((2, 1, 0), False, False, id="map 2.1"),
        pytest.param((2, 7, 0), True, False, id="map 2.7"),
        pytest.param((3, 0, 0), True, True, id="map 3.0"),
    ],
)
def test_fan_readings_follow_the_register_map(
    map_version: tuple[int, int, int], *, has_control: bool, has_rpm: bool
) -> None:
    """A map that does not fill a fan reading yet reads 0 there while the fans run."""
    unit = _unit(map_version=map_version)

    assert all(_fan_control(unit)) is has_control
    assert all(_fan_rpm(unit)) is has_rpm
    assert _input(unit, airfi_simulator.INPUT_REGISTER_FAN_SPEED) == 3


@pytest.mark.parametrize(("x", "expected"), [(0, 0), (35, 959), (100, 2668), (120, 2668)])
def test_interpolate(x: int, expected: int) -> None:
    """Values between points lie on the line through them; past the last point the last value holds."""
    assert airfi_simulator.interpolate(airfi_simulator.SUPPLY_FAN_RPM_BY_CONTROL, x) == expected


def _alarms(unit: Any) -> tuple[int, int, int]:
    return (
        _input(unit, airfi_simulator.INPUT_REGISTER_EMERGENCY_STOP),
        _input(unit, airfi_simulator.INPUT_REGISTER_FAN_FAULT),
        _input(unit, airfi_simulator.ERROR_REGISTER),
    )


def test_emergency_stop_stops_the_fans_and_sets_e1_until_released() -> None:
    """4x02 = 1 stops both fans and sets 3x17 and E1; 4x02 = 0 lets them run again."""
    unit = _unit()
    running = (_fan_control(unit), _fan_rpm(unit))
    forced = airfi_simulator.HOLDING_REGISTER_FORCED_CONTROL

    unit.handle(_request(6, forced, airfi_simulator.FORCED_CONTROL_STOP))

    assert _alarms(unit) == (1, 0, airfi_simulator.ERROR_EXTERNAL_STOP)
    assert (_fan_control(unit), _fan_rpm(unit)) == ((0, 0), (0, 0))

    unit.handle(_request(6, forced, 0))

    assert _alarms(unit) == (0, 0, 0)
    assert (_fan_control(unit), _fan_rpm(unit)) == running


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


@pytest.mark.parametrize(
    ("errors", "stopped_fan"),
    [(airfi_simulator.ERROR_SUPPLY_FAN, 0), (airfi_simulator.ERROR_EXTRACT_FAN, 1)],
)
def test_fan_error_sets_the_fan_fault_and_stands_that_fan(errors: int, stopped_fan: int) -> None:
    """E3 or E4 turns 3x19 on and that fan reads 0 rpm at its usual control %, while the other keeps turning."""
    unit = _unit(fixed_input_registers={airfi_simulator.ERROR_REGISTER: errors})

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
    unit.handle(_request(6, airfi_simulator.HOLDING_REGISTER_FAN_SPEED, 5))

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


@pytest.mark.parametrize("text", ["39", "a=1", "19=1", "3=300", "0=1", "39=65536", "39=-1"])
def test_invalid_input_register_is_refused(text: str) -> None:
    """A malformed pair, a version register, the derived fan fault or an out-of-range value is refused."""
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
    unit = _unit(map_version=(3, 4, 0))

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
    monkeypatch.setattr(airfi_simulator.AirfiSimulator, "for_versions", MagicMock(return_value=unit))
    monkeypatch.setattr(airfi_simulator.asyncio, "start_server", AsyncMock(side_effect=OSError))
    monkeypatch.setattr("sys.argv", ["airfi-simulator.py", "--serial=12345678", "--ip=127.0.0.2", *options])

    with pytest.raises(SystemExit):
        await airfi_simulator.run_simulator(airfi_simulator.parse_args())

    assert _values(unit.handle(_request(3, 8, 1))) == [interval]
    assert _values(unit.handle(_request(3, 34, 1))) == [reminder]
