"""Every Modbus register the integration reads or writes, each defined once: its table, address, value and range.

The version registers 3x00001-3x00003 are the exception: the lookup that finds the unit's map reads them before it is
known, so the client, the coordinator and the config flow read them by position.

`docs/development/REGISTER_MAP.md` describes every register of the unit; `tests/api/test_registers.py` keeps the
definitions here in step with it.
"""

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from .register_map import MapVersion


def register_address(prefix: str, address: int) -> str:
    """Return a Modbus register address in the form the unit's register map uses, such as 4x00012."""
    return f"{prefix}{address:05d}"


class RegisterTable(StrEnum):
    """The unit's two register tables: read-only input registers (3x) and writable holding registers (4x)."""

    INPUT = "input"
    HOLDING = "holding"

    @property
    def prefix(self) -> str:
        """Return the prefix the register map writes before an address in this table."""
        return "3x" if self is RegisterTable.INPUT else "4x"


ANY_REGISTER_VALUE = range(0x10000)


@dataclass(frozen=True, kw_only=True)
class Register[ValueT]:
    """One register, how its raw 16-bit value becomes the value it stands for, and how a value is written back."""

    table: RegisterTable
    address: int
    decode: Callable[[int], ValueT]
    encode: Callable[[ValueT], int] | None = None
    """Turn a value into the raw value to write; None for a register the integration never writes."""
    accepts: range = ANY_REGISTER_VALUE
    """The raw values the unit accepts in a write."""
    filled_from: MapVersion | None = None
    """The first register map that fills the register, where older maps have it but leave it at 0."""

    def __str__(self) -> str:
        """Return the register as the register map writes it, such as 4x00012."""
        return register_address(self.table.prefix, self.address)

    def to_raw(self, value: ValueT) -> int:
        """Return the raw value to write for a value.

        Raises:
            ValueError: If the integration never writes the register, or the unit does not accept the value.

        """
        if self.encode is None:
            msg = f"{self} is not written by the integration"
            raise ValueError(msg)
        raw = self.encode(value)
        if raw not in self.accepts:
            msg = f"{self} does not accept {value!r} (raw {raw})"
            raise ValueError(msg)
        return raw


def is_on(raw: int) -> bool:
    """Return whether a 0/1 register is on."""
    return raw == 1


def unless_zero(raw: int) -> int | None:
    """Return the register, or None while it reads 0, as a reading does from a sensor the unit does not have."""
    return raw or None


def bit(n: int) -> Callable[[int], bool]:
    """Return a converter that reads bit n of a bitmask register, so bit 3 of 10 is on."""

    def _bit(raw: int) -> bool:
        return bool(raw >> n & 1)

    return _bit


def signed_tenths(raw: int) -> float:
    """Return a signed 16-bit register in tenths, as the unit reports temperatures: 215 → 21.5, 65534 → -0.2."""
    signed = raw - 0x10000 if raw >= 0x8000 else raw
    return round(signed / 10, 1)


def tenths(value: float) -> int:
    """Return a value in tenths as a signed 16-bit register, the inverse of signed_tenths: 21.5 → 215, -0.2 → 65534."""
    return round(value * 10) & 0xFFFF


TEMPERATURE_SENSOR_MISSING_BELOW = -55.0
"""The unit's own limit: a temperature input reading below it has no sensor, or a broken one, which raises E6."""


def unless_no_sensor(raw: int) -> float | None:
    """Return a temperature register as signed_tenths does, or None below the unit's limit for a missing sensor."""
    value = signed_tenths(raw)
    return None if value < TEMPERATURE_SENSOR_MISSING_BELOW else value


def _input[ValueT](
    address: int, decode: Callable[[int], ValueT], *, filled_from: MapVersion | None = None
) -> Register[ValueT]:
    return Register(table=RegisterTable.INPUT, address=address, decode=decode, filled_from=filled_from)


def _holding[ValueT](
    address: int,
    decode: Callable[[int], ValueT],
    *,
    encode: Callable[[ValueT], int],
    accepts: range,
) -> Register[ValueT]:
    return Register(table=RegisterTable.HOLDING, address=address, decode=decode, encode=encode, accepts=accepts)


def _number(address: int, accepts: range) -> Register[int]:
    return _holding(address, int, encode=int, accepts=accepts)


def _switch(address: int) -> Register[bool]:
    return _holding(address, is_on, encode=int, accepts=range(2))


MAP_VERSION = _input(3, int)
OUTDOOR_AIR_TEMPERATURE = _input(4, unless_no_sensor)
SUPPLY_AIR_AFTER_HEAT_RECOVERY_TEMPERATURE = _input(5, unless_no_sensor)
EXTRACT_AIR_TEMPERATURE = _input(6, unless_no_sensor)
EXHAUST_AIR_TEMPERATURE = _input(7, unless_no_sensor)
SUPPLY_AIR_TEMPERATURE = _input(8, unless_no_sensor)
WATER_COIL_TEMPERATURE = _input(9, unless_no_sensor)
EXTRACT_FAN_OUTPUT = _input(11, int, filled_from=(2, 4, 0))
SUPPLY_FAN_OUTPUT = _input(12, int, filled_from=(2, 4, 0))
OVERPRESSURE = _input(15, is_on)
"""The fireplace function, which can set the extract fan to 0 % on purpose."""
EMERGENCY_STOP = _input(17, is_on)
FREEZING_RISK_ALARM = _input(18, is_on)
FAN_FAULT = _input(19, is_on)
SUPPLY_FAN_ROTATION_SPEED = _input(21, int, filled_from=(3, 0, 0))
EXTRACT_FAN_ROTATION_SPEED = _input(22, int, filled_from=(3, 0, 0))
RELATIVE_HUMIDITY = _input(23, int)
VENTILATION_SPEED = _input(24, int)
ERROR_INFO = _input(32, int)
"""A bitmask with bit n set while error En is on."""
FIRE_RISK_ALARM = _input(39, is_on)
COOKER_HOOD_DAMPER = _input(40, is_on)
"""On while a hood connected to the unit reports its damper open; also 0 on a unit without such a hood."""
DEFROST = _input(44, is_on)
HEAT_RECOVERY_BYPASS = _input(49, is_on)
CARBON_DIOXIDE = _input(50, unless_zero)
"""The reading the unit's own CO2 boost follows, from its built-in sensor or multisensor, in ppm.

None while the unit has no sensor. A transmitter on AUX3 or AUX4 never shows here.
"""

FAN_SPEED = _number(1, range(6))
"""1 slowest to 5 fastest; 0 stops both fans.

Software 3.4.0 and older refuses 0, except on models 250 and 350 without ENT; 3.8.1 and newer accepts it.
"""
FORCED_CONTROL = _number(2, range(3))
"""0 off, 1 emergency stop, 2 away; away mode also sets it to 2.

Reads 1 during every emergency stop, also one by the fire risk alarm or the emergency stop circuit, so a 1 does not
mean that a command wrote it. `FAN_SPEED` reads 0 meanwhile.
"""
SUPPLY_AIR_TEMPERATURE_SETPOINT = _holding(5, signed_tenths, encode=tenths, accepts=range(50, 261))
"""Whole °C only: the unit drops the tenths, so 215 sets 21 °C."""
WATER_COIL_SETPOINTS = range(130, 261)
"""The raw values a unit with a water coil accepts in `SUPPLY_AIR_TEMPERATURE_SETPOINT`; it refuses lower ones."""
FILTER_CHANGE_INTERVAL = _number(8, range(7))
"""Reminders a year, 0 for none; the unit stores a higher number as 6."""
AWAY_MODE = _switch(12)
"""On in away mode, which runs the fans at speed 1; off at home, which restores the speed before it."""
ALARM_ACKNOWLEDGEMENT = _switch(27)
"""On when an emergency stop by an alarm stays on after the alarm has ended, until `FORCED_CONTROL` is written 0."""
FILTER_CHANGE_REMINDER = _holding(34, is_on, encode=int, accepts=range(1))
"""On when the filters are due.

Writing 0 restarts the unit's count to the next reminder, also before the filters are due, so nothing but the user's
own button press may write it. The unit refuses every other value.
"""
BYPASS_EXTRACT_AIR_THRESHOLD = _number(47, range(15, 31))
"""Whole °C: the heat recovery bypass opens only while the extract air is warmer."""
BYPASS_OUTDOOR_AIR_THRESHOLD = _number(48, range(1, 31))
"""Whole °C: the heat recovery bypass is used only while the outdoor air is at least this warm."""
WATER_COIL_BYPASS_OUTDOOR_AIR_THRESHOLDS = range(9, 31)
"""The values a unit with a water coil accepts in `BYPASS_OUTDOOR_AIR_THRESHOLD`; it refuses lower ones."""
BYPASS_ADJUSTMENT_DELAY = _number(49, range(5, 31))
"""Minutes between the heat recovery bypass's steps towards open or closed."""
SUPPLY_AIR_MINIMUM = _number(50, range(10, 26))
"""Whole °C, not scaled."""
BOOSTED_COOLING = _switch(51)
AWAY_MODE_TEMPERATURE_SETPOINT = _holding(52, signed_tenths, encode=tenths, accepts=range(50, 261))
"""Whole °C only, like `SUPPLY_AIR_TEMPERATURE_SETPOINT`; on every model, also one with a water coil."""
SAUNA_FUNCTION = _switch(57)
FIREPLACE_FUNCTION = _switch(58)
CARBON_DIOXIDE_BOOST_LIMIT = _number(60, range(200, 3001))
"""The reading in ppm above which the CO2 boost raises both fans."""
CARBON_DIOXIDE_BOOST_LIMIT_DEFAULT = 900
"""The CO2 boost limit a new unit comes with."""
CARBON_DIOXIDE_BOOST = _switch(61)
BOOST_TIME = _number(62, range(121))
"""Minutes of boost left; writing N starts a boost that counts down once a minute, writing 0 stops it."""
BOOST_SPEED = _number(63, range(101))
"""How many percent a boost raises the fans."""
