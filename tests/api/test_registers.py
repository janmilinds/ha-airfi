"""Test the register definitions, their conversions both ways, and that REGISTER_MAP.md describes each of them."""

from pathlib import Path
import re

import pytest

from custom_components.airfi_home.api import registers
from custom_components.airfi_home.api.register_map import REGISTER_LENGTHS_BY_MAP_VERSION
from custom_components.airfi_home.api.registers import (
    CARBON_DIOXIDE_BOOST_LIMIT,
    FILTER_CHANGE_REMINDER,
    OUTDOOR_AIR_TEMPERATURE,
    SUPPLY_AIR_TEMPERATURE_SETPOINT,
    Register,
    RegisterTable,
    bit,
    is_on,
    signed_tenths,
    tenths,
    unless_no_sensor,
)

REGISTER_MAP = Path(__file__).parents[2] / "docs" / "development" / "REGISTER_MAP.md"
SECTIONS = {RegisterTable.INPUT: "## Input registers", RegisterTable.HOLDING: "## Holding registers"}
ROW = re.compile(r"^\| `(?P<register>[34]x\d{5})`\s*\| (?P<name>[^|]*)\| (?P<range>[^|]*)\| (?P<scale>[^|]*)\|")
RANGE = re.compile(r"^(?P<low>\d+)–(?P<high>\d+)$")

DEFINITIONS = {name: value for name, value in vars(registers).items() if isinstance(value, Register)}
WRITABLE = {name: register for name, register in DEFINITIONS.items() if register.encode is not None}
DOCUMENTED_NAMES = {
    "MAP_VERSION": "Map version",
    "OUTDOOR_AIR_TEMPERATURE": "T1 outdoor air temperature",
    "SUPPLY_AIR_AFTER_HEAT_RECOVERY_TEMPERATURE": "T2 supply air temperature",
    "EXTRACT_AIR_TEMPERATURE": "T3 extract air temperature",
    "EXHAUST_AIR_TEMPERATURE": "T4 exhaust air temperature",
    "SUPPLY_AIR_TEMPERATURE": "T5 supply air temperature",
    "WATER_COIL_TEMPERATURE": "T6 freeze protection temperature",
    "EXTRACT_FAN_OUTPUT": "Extract fan control",
    "SUPPLY_FAN_OUTPUT": "Supply fan control",
    "OVERPRESSURE": "Fireplace / pressure equalization (AUX1)",
    "EMERGENCY_STOP": "Emergency stop",
    "FREEZING_RISK_ALARM": "Freezing risk alarm",
    "FAN_FAULT": "Unit fault",
    "SUPPLY_FAN_ROTATION_SPEED": "Supply fan speed",
    "EXTRACT_FAN_ROTATION_SPEED": "Extract fan speed",
    "RELATIVE_HUMIDITY": "Measured humidity",
    "VENTILATION_SPEED": "Fan speed",
    "ERROR_INFO": "Error info",
    "FIRE_RISK_ALARM": "Fire risk alarm",
    "COOKER_HOOD_DAMPER": "Cooker hood damper",
    "DEFROST": "Defrost active",
    "HEAT_RECOVERY_BYPASS": "Bypass state",
    "CARBON_DIOXIDE": "CO2",
    "FAN_SPEED": "Speed",
    "FORCED_CONTROL": "Forced control",
    "SUPPLY_AIR_TEMPERATURE_SETPOINT": "Temperature setpoint",
    "FILTER_CHANGE_INTERVAL": "Filter change interval",
    "AWAY_MODE": "Home / away",
    "ALARM_ACKNOWLEDGEMENT": "Critical alarm acknowledgement",
    "FILTER_CHANGE_REMINDER": "Filter change reminder",
    "BYPASS_EXTRACT_AIR_THRESHOLD": "Bypass setpoint",
    "BYPASS_OUTDOOR_AIR_THRESHOLD": "Bypass outdoor air lower limit",
    "BYPASS_ADJUSTMENT_DELAY": "Bypass delay",
    "SUPPLY_AIR_MINIMUM": "Supply air minimum",
    "BOOSTED_COOLING": "Enhanced cooling allowed",
    "AWAY_MODE_TEMPERATURE_SETPOINT": "Away temperature setpoint",
    "SAUNA_FUNCTION": "Sauna mode",
    "FIREPLACE_FUNCTION": "Pressure equalization / fireplace",
    "CARBON_DIOXIDE_BOOST_LIMIT": "CO2 boost setpoint",
    "CARBON_DIOXIDE_BOOST": "CO2 boost",
    "BOOST_TIME": "Boost time",
    "BOOST_SPEED": "Boost speed",
}


def _documented_rows() -> dict[str, dict[str, str]]:
    """Return each register row of REGISTER_MAP.md by register, from the section of its own table."""
    text = REGISTER_MAP.read_text(encoding="utf-8")
    rows: dict[str, dict[str, str]] = {}
    for table, heading in SECTIONS.items():
        section = text[text.index(heading) :].split("\n## ", 1)[0]
        for line in section.splitlines():
            if (match := ROW.match(line)) and match["register"].startswith(table.prefix):
                rows[match["register"]] = {key: value.strip() for key, value in match.groupdict().items()}
    return rows


DOCUMENTED = _documented_rows()


@pytest.mark.unit
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param(215, 21.5, id="positive"),
        pytest.param(0, 0.0, id="zero"),
        pytest.param(65534, -0.2, id="just below zero"),
        pytest.param(62804, -273.2, id="far below zero"),
        pytest.param(32768, -3276.8, id="most negative"),
        pytest.param(32767, 3276.7, id="most positive"),
    ],
)
def test_signed_tenths(raw: int, expected: float) -> None:
    """A register in tenths is a signed 16-bit value, so the upper half of the range is negative."""
    assert signed_tenths(raw) == expected


@pytest.mark.unit
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param(180, 18.0, id="fitted"),
        pytest.param(65086, -45.0, id="fitted, very cold"),
        pytest.param(64986, -55.0, id="at the unit's limit"),
        pytest.param(64985, None, id="just below the limit"),
        pytest.param(64916, None, id="no sensor"),
    ],
)
def test_unless_no_sensor(raw: int, expected: float | None) -> None:
    """A temperature below -55 °C is the unit's own sign of a missing or broken sensor, so it has no value."""
    assert unless_no_sensor(raw) == expected


@pytest.mark.unit
@pytest.mark.parametrize("raw", [215, 0, 65534, 32768, 32767])
def test_tenths_reverses_signed_tenths(raw: int) -> None:
    """Writing a value read in tenths writes the raw value it was read from."""
    assert tenths(signed_tenths(raw)) == raw


@pytest.mark.unit
@pytest.mark.parametrize(("raw", "expected"), [(0, False), (1, True), (2, False)])
def test_is_on(raw: int, expected: bool) -> None:
    """Only 1 is on in a 0/1 register."""
    assert is_on(raw) is expected


@pytest.mark.unit
@pytest.mark.parametrize(
    ("n", "raw", "expected"),
    [(0, 1, True), (1, 10, True), (2, 10, False), (3, 10, True), (10, 1024, True), (9, 1024, False)],
)
def test_bit(n: int, raw: int, expected: bool) -> None:
    """A bitmask register is on for bit n exactly when that bit of the raw value is set."""
    assert bit(n)(raw) is expected


@pytest.mark.unit
@pytest.mark.parametrize(
    ("register", "value", "expected"),
    [
        pytest.param(SUPPLY_AIR_TEMPERATURE_SETPOINT, 18.0, 180, id="temperature-in-tenths"),
        pytest.param(CARBON_DIOXIDE_BOOST_LIMIT, 1200, 1200, id="as-it-is"),
        pytest.param(FILTER_CHANGE_REMINDER, False, 0, id="switch-off"),
    ],
)
def test_to_raw(register: Register[float], value: float, expected: int) -> None:
    """A written value is encoded as its register's definition says."""
    assert register.to_raw(value) == expected


@pytest.mark.unit
@pytest.mark.parametrize(
    ("register", "value"),
    [
        pytest.param(SUPPLY_AIR_TEMPERATURE_SETPOINT, 26.1, id="above-the-range"),
        pytest.param(CARBON_DIOXIDE_BOOST_LIMIT, 199, id="below-the-range"),
        pytest.param(FILTER_CHANGE_REMINDER, True, id="value-the-unit-refuses"),
        pytest.param(OUTDOOR_AIR_TEMPERATURE, 20.0, id="never-written"),
    ],
)
def test_to_raw_refuses(register: Register[float], value: float) -> None:
    """A value the unit does not accept, or a register the integration never writes, is refused before any write."""
    with pytest.raises(ValueError, match=re.escape(str(register))):
        register.to_raw(value)


@pytest.mark.unit
def test_str_is_the_register_map_notation() -> None:
    """A register prints as the register map writes it."""
    assert str(OUTDOOR_AIR_TEMPERATURE) == "3x00004"
    assert str(FILTER_CHANGE_REMINDER) == "4x00034"


@pytest.mark.unit
def test_each_register_is_defined_once() -> None:
    """No two definitions name the same register."""
    names = [str(register) for register in DEFINITIONS.values()]
    assert len(names) == len(set(names))


@pytest.mark.unit
@pytest.mark.parametrize("name", DEFINITIONS)
def test_newest_map_reads_the_register(name: str) -> None:
    """A poll reaches the register on the newest known map, or no entity or coordinator logic would ever see it."""
    register = DEFINITIONS[name]
    input_length, holding_length = REGISTER_LENGTHS_BY_MAP_VERSION[0][1]
    length = input_length if register.table is RegisterTable.INPUT else holding_length
    assert register.address <= length


@pytest.mark.unit
@pytest.mark.parametrize("name", WRITABLE)
def test_only_holding_registers_are_written(name: str) -> None:
    """A definition that encodes a value is in the writable table."""
    assert WRITABLE[name].table is RegisterTable.HOLDING


@pytest.mark.unit
@pytest.mark.parametrize("name", DEFINITIONS)
def test_register_map_names_the_register(name: str) -> None:
    """The definition's address is the one REGISTER_MAP.md gives the register named for it in DOCUMENTED_NAMES.

    The names are kept apart from the definitions, so an address changed by mistake fails here.
    """
    register = str(DEFINITIONS[name])
    assert register in DOCUMENTED
    assert DOCUMENTED[register]["name"] == DOCUMENTED_NAMES[name]


@pytest.mark.unit
def test_each_definition_has_a_documented_name() -> None:
    """DOCUMENTED_NAMES lists every definition and no other."""
    assert DOCUMENTED_NAMES.keys() == DEFINITIONS.keys()


@pytest.mark.unit
@pytest.mark.parametrize("name", DEFINITIONS)
def test_register_map_scale_matches(name: str) -> None:
    """A register the map gives in tenths is read in tenths, and written in tenths where it is written."""
    register = DEFINITIONS[name]
    in_tenths = "×10" in DOCUMENTED[str(register)]["scale"]
    assert (register.decode in {signed_tenths, unless_no_sensor}) is in_tenths
    assert register.encode is None or (register.encode is tenths) is in_tenths


@pytest.mark.unit
@pytest.mark.parametrize("name", WRITABLE)
def test_register_map_range_covers_the_writes(name: str) -> None:
    """A register is written only with values within the range the map gives it; a definition may narrow it."""
    register = WRITABLE[name]
    documented = RANGE.match(DOCUMENTED[str(register)]["range"])
    assert documented is not None
    assert int(documented["low"]) <= register.accepts[0]
    assert register.accepts[-1] <= int(documented["high"])
