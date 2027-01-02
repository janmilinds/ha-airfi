#!/usr/bin/env python3
"""Simulated Airfi air handling unit for local development.

Runs a small Modbus TCP server that answers like an Airfi unit, plus the
unit's UDP multicast announcements so Home Assistant can discover it.
Run it with the Home Assistant venv's Python; it takes register numbers,
ports and model names from the integration. `--help` lists the options.

Usage
-----
Basic (single unit on the newest known firmware):
    python3 script/airfi-simulator.py --serial=12345678

Older unit, which reports the register map its firmware does:
    python3 script/airfi-simulator.py --serial=12345678 --firmware=3.1.1 --model=3

Unsupported register map, to try the refusal:
    python3 script/airfi-simulator.py --serial=12345678 --modbus=1.5.0

Fixed IP in announcements (useful for rediscovery testing):
    python3 script/airfi-simulator.py --serial=12345678 --ip=127.0.0.2

Rediscovery test workflow:
    # Step 1 - start the simulator announcing 127.0.0.2
    python3 script/airfi-simulator.py --serial=12345678 --ip=127.0.0.2
    # Add the unit in Home Assistant with host=127.0.0.2
    # Step 2 - restart the simulator announcing 127.0.0.3 (simulates an IP change)
    python3 script/airfi-simulator.py --serial=12345678 --ip=127.0.0.3
    # Any 127.x.x.x address works without 'ip addr add' on Linux (the whole /8 is loopback)

Faults and alarms (repeatable; 39=1 fire risk alarm, 32=8 supply fan fault E3):
    python3 script/airfi-simulator.py --serial=12345678 --input-register=39=1 --input-register=32=8

Filters due, reminder twice a year (without the option, the reminder is off as from the factory):
    python3 script/airfi-simulator.py --serial=12345678 --filters-due

Unit that answers to another Modbus ID:
    python3 script/airfi-simulator.py --serial=12345678 --unit-id=5

Multiple units (separate terminals):
    python3 script/airfi-simulator.py --serial=12345678 --ip=127.0.0.2
    python3 script/airfi-simulator.py --serial=87654321 --ip=127.0.0.3

Behaviour
---------
- --firmware decides the reported register map, the register counts, which writes the unit refuses, which fan
  readings it fills, and how it treats long reads and a second client. A version without known facts behaves as the
  nearest lower one, with a warning. What each version does: docs/development/REGISTER_MAP.md.
- --modbus reports another register map, also one the firmware never had, with the registers that map lists. A firmware
  can have a few more than its own map does, so naming that map can leave some out.
- The unit serves the client that connected last. Firmware 4.3.3 closes the older connection. Older firmware leaves it
  open: while the newer client is connected, the unit carries out the older one's requests but sends the responses to
  the newer, and closes the newer connection when the older one ends. After the newer client has left, it ignores the
  older one's requests.
- A read of more than 30 registers returns the first 30, all of them on firmware 2.6.2, and is refused from firmware
  4.3.3.
- Requests for a Modbus ID other than the unit's own (--unit-id) or 0 get no answer, and every other such request also
  closes the connection 3 s later. A unit has shown both reactions; what decides between them is not known.
- Only the functions the integration uses work: reads (3, 4) and single writes (6). The unit also has function 16.
- Firmware 3.2.0 hides input register 10: any read covering it fails.
- Temperatures drift by up to 2 °C and humidity by up to 5 % around their start values.
- T2 (3x05) and T6 (3x09) read about -62 °C, as inputs with no sensor do, and do not drift; fit one with
  --input-register=5=180.
- A boost (4x62) reads the whole minutes left, so 0 during its last minute; writing 0 stops it.
  The fan control % (3x11, 3x12) follows the speed and is raised by the boost speed
  (4x63, 30 %) unless either fan would go above 100 %, in which case the unit does not boost.
- Away mode (4x12 = 1) runs speed 1 as the unit does: 4x01 reads 1 and 4x02 and 3x25 read 2. Each 4x12 = 1 saves the
  speed it finds and each 4x12 = 0 puts the saved one back, whatever mode the unit is in, so a second 4x12 = 1 makes
  the unit return home at speed 1, as does a 4x12 = 0 before any away mode. Only models 250 and 350, ENT included,
  return to speed 0; the others stay at 1.
- The fan speed 3x24 shows the speed the unit runs at; a boost leaves it at the selected speed.
- The fan rpm (3x21, 3x22) follows each fan's control %, as measured on a unit.
- An emergency stop (4x02 = 1), a fixed hardwired stop (--input-register=17=1), a fixed E1 (32=2) or a
  fixed fire risk alarm (39=1) stops both fans and sets 3x17 and E1, as the unit does; fire also sets E0.
  Meanwhile 4x01 and 3x24 read 0, and the speed comes back when the stop ends.
- 4x02 = 2 starts away mode as 4x12 = 1 does, and 4x02 = 0 ends both a stop and away mode.
- While 4x27 is 1, a stop stays on after its cause has ended, until 4x02 = 0 or 4x27 = 0.
- A fixed freezing risk alarm (18=1) stops both fans and sets E5. With 4x27 = 1, a model with a water coil also turns
  its emergency stop on.
- A fixed constant pressure alarm (35 or 36) sets E9.
- 3x19 is on while E3 or E4 is, and a fan with E3 (supply) or E4 (extract) reads 0 rpm at its usual control %.
- --input-register fixes an input register at a value, except 3x01-03 and 3x19; 3x17 takes only 1, and fixed bits of
  3x32 add to the derived ones.
- The filter reminder (4x34) accepts only 0, which resets it, and a filter change interval (4x08) over 6 is stored as 6.
  The unit's count to the next reminder is not simulated.
- The filter guard (4x24) reads 1 whatever is written, as on a unit without the guard. 4x55 reads 2 while neither 4x53 nor
  4x54 is 99.
- The CO2 reading (3x50) exists from firmware 4.0.0 and reads 0, as on a unit without the sensor; give it a reading
  with --input-register=50=650. The CO2 boost, sauna and fireplace functions only store their settings.
- Announcements keep retrying after a send error (no route, VPN).
- Stop with Ctrl+C.
"""

import argparse
import asyncio
from collections.abc import Callable, Container
import contextlib
from dataclasses import dataclass, field, replace
from enum import Enum, auto
import errno
import ipaddress
import itertools
import logging
import math
from pathlib import Path
import random
import signal
import socket
import struct
import sys
import time

sys.path.insert(0, str(Path(__file__).parent / ".."))

from custom_components.airfi_home.api import registers
from custom_components.airfi_home.api.client import DEFAULT_MODBUS_ID
from custom_components.airfi_home.api.register_map import MapVersion
from custom_components.airfi_home.const import (
    AIRFI_MODELS,
    DEFAULT_MODBUS_PORT,
    DISCOVERY_DEVICE_PORT,
    DISCOVERY_MULTICAST_GROUP,
    DISCOVERY_MULTICAST_PORT,
    MODBUS_ID_MAX,
    MODBUS_ID_MIN,
)
from custom_components.airfi_home.utils.discovery import get_model_name

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
LOGGER = logging.getLogger("airfi-simulator")

BROADCAST_UNIT_ID = 0
WRONG_UNIT_ID_CLOSE_SECONDS = 3.0
CONNECT_SECONDS = 0.005
MAX_FRAME_LENGTH = 254
READ_LIMIT = 30

READ_HOLDING_REGISTERS = 3
READ_INPUT_REGISTERS = 4
WRITE_SINGLE_REGISTER = 6
ILLEGAL_FUNCTION = 1
ILLEGAL_DATA_ADDRESS = 2
ILLEGAL_DATA_VALUE = 3

MBAP_HEADER = struct.Struct(">HHHB")

HARDWARE_VERSION = 160
HOLDING_REGISTER_FAN_SPEED = registers.FAN_SPEED.address
HOLDING_REGISTER_FORCED_CONTROL = registers.FORCED_CONTROL.address
HOLDING_REGISTER_TARGET_TEMPERATURE = registers.SUPPLY_AIR_TEMPERATURE_SETPOINT.address
HOLDING_REGISTER_FILTER_INTERVAL = registers.FILTER_CHANGE_INTERVAL.address
HOLDING_REGISTER_FAN_ACTIVE = registers.AWAY_MODE.address
HOLDING_REGISTER_FILTER_REMINDER = registers.FILTER_CHANGE_REMINDER.address
HOLDING_REGISTER_BYPASS_EXTRACT_AIR_THRESHOLD = registers.BYPASS_EXTRACT_AIR_THRESHOLD.address
HOLDING_REGISTER_BYPASS_OUTDOOR_AIR_THRESHOLD = registers.BYPASS_OUTDOOR_AIR_THRESHOLD.address
HOLDING_REGISTER_BYPASS_ADJUSTMENT_DELAY = registers.BYPASS_ADJUSTMENT_DELAY.address
HOLDING_REGISTER_MINIMUM_TEMPERATURE = registers.SUPPLY_AIR_MINIMUM.address
HOLDING_REGISTER_AWAY_TEMPERATURE = registers.AWAY_MODE_TEMPERATURE_SETPOINT.address
HOLDING_REGISTER_BOOSTED_COOLING = registers.BOOSTED_COOLING.address
HOLDING_REGISTER_SAUNA_FUNCTION = registers.SAUNA_FUNCTION.address
HOLDING_REGISTER_FIREPLACE_FUNCTION = registers.FIREPLACE_FUNCTION.address
HOLDING_REGISTER_CARBON_DIOXIDE_BOOST_LIMIT = registers.CARBON_DIOXIDE_BOOST_LIMIT.address
HOLDING_REGISTER_CARBON_DIOXIDE_BOOST = registers.CARBON_DIOXIDE_BOOST.address
HOLDING_REGISTER_BOOST_TIME = registers.BOOST_TIME.address
HOLDING_REGISTER_BOOST_SPEED = registers.BOOST_SPEED.address
HOLDING_REGISTER_AUX3_SETPOINT = 6
HOLDING_REGISTER_AUX4_SETPOINT = 7
HOLDING_REGISTER_CONSTANT_PRESSURE_MODE = 9
HOLDING_REGISTER_FILTER_GUARD = 24
HOLDING_REGISTER_ALARM_ACKNOWLEDGEMENT = registers.ALARM_ACKNOWLEDGEMENT.address
HOLDING_REGISTER_COOLING_LIMIT = 53
HOLDING_REGISTER_PREHEATING_LIMIT = 54
HOLDING_REGISTER_AUX2_CONTROL = 55
AUX2_LIMIT_OFF = 99
AUX2_NOT_CONTROLLED = 2
HOLDING_REGISTERS_SUPPLY_FAN_SPEEDS = range(35, 40)
HOLDING_REGISTERS_EXTRACT_FAN_SPEEDS = range(40, 45)
HOLDING_REGISTERS_DIRECT_CONTROL = frozenset({4, 10, 11})
LOW_BYTE_REGISTERS = frozenset(
    {
        HOLDING_REGISTER_FORCED_CONTROL,
        HOLDING_REGISTER_FILTER_INTERVAL,
        HOLDING_REGISTER_FAN_ACTIVE,
        HOLDING_REGISTER_FILTER_GUARD,
        HOLDING_REGISTER_ALARM_ACKNOWLEDGEMENT,
    }
)
WHOLE_DEGREE_REGISTERS = frozenset({HOLDING_REGISTER_TARGET_TEMPERATURE, HOLDING_REGISTER_AWAY_TEMPERATURE})
FILTER_INTERVAL_MAX = 6
ERROR_REGISTER = registers.ERROR_INFO.address
TEMPERATURE_START_VALUES = {
    registers.OUTDOOR_AIR_TEMPERATURE.address: 52,
    registers.EXTRACT_AIR_TEMPERATURE.address: 215,
    registers.EXHAUST_AIR_TEMPERATURE.address: 83,
    registers.SUPPLY_AIR_TEMPERATURE.address: 200,
}
INPUT_REGISTER_RELATIVE_HUMIDITY = registers.RELATIVE_HUMIDITY.address
SENSOR_START_VALUES = {
    **TEMPERATURE_START_VALUES,
    registers.SUPPLY_AIR_AFTER_HEAT_RECOVERY_TEMPERATURE.address: registers.tenths(-62.0),
    registers.WATER_COIL_TEMPERATURE.address: registers.tenths(-62.0),
    INPUT_REGISTER_RELATIVE_HUMIDITY: 45,
}
TEMPERATURE_DRIFT_LIMIT = 20
HUMIDITY_DRIFT_LIMIT = 5
DRIFT_INTERVAL_SECONDS = 5.0
INPUT_REGISTER_EXHAUST_FAN_CONTROL = registers.EXTRACT_FAN_OUTPUT.address
INPUT_REGISTER_SUPPLY_FAN_CONTROL = registers.SUPPLY_FAN_OUTPUT.address
INPUT_REGISTER_SUPPLY_FAN_RPM = registers.SUPPLY_FAN_ROTATION_SPEED.address
INPUT_REGISTER_EXHAUST_FAN_RPM = registers.EXTRACT_FAN_ROTATION_SPEED.address
INPUT_REGISTER_FAN_SPEED = registers.VENTILATION_SPEED.address
INPUT_REGISTER_FORCED_CONTROL = 25
INPUT_REGISTER_HOME_AWAY = 16
SETTING_COPIES = {
    28: HOLDING_REGISTER_TARGET_TEMPERATURE,
    29: HOLDING_REGISTER_AUX3_SETPOINT,
    30: HOLDING_REGISTER_AUX4_SETPOINT,
    31: HOLDING_REGISTER_FILTER_INTERVAL,
}
"""Input registers that repeat a holding register."""
FORCED_CONTROL_AWAY = 2
FORCED_CONTROL_STOP = registers.FORCED_CONTROL_STOP
AWAY_SPEED = 1
HOME_SPEED_AT_POWER_UP = 1
INPUT_REGISTER_EMERGENCY_STOP = registers.EMERGENCY_STOP.address
INPUT_REGISTER_FAN_FAULT = registers.FAN_FAULT.address
INPUT_REGISTER_FIRE_RISK_ALARM = registers.FIRE_RISK_ALARM.address
INPUT_REGISTER_FREEZING_RISK_ALARM = registers.FREEZING_RISK_ALARM.address
INPUT_REGISTERS_PRESSURE_ALARM = (35, 36)
ERROR_GENERAL_ALARM = 1 << 0
ERROR_EXTERNAL_STOP = 1 << 1
ERROR_SUPPLY_FAN = 1 << 3
ERROR_EXTRACT_FAN = 1 << 4
ERROR_FREEZE_PROTECTION = 1 << 5
ERROR_CONSTANT_PRESSURE = 1 << 9
DERIVED_INPUT_REGISTERS = frozenset({INPUT_REGISTER_EMERGENCY_STOP, ERROR_REGISTER})
UNFIXABLE_INPUT_REGISTERS = frozenset({1, 2, 3, INPUT_REGISTER_FAN_FAULT})
FAN_CONTROL_BY_SPEED: dict[int, tuple[int, int]] = {
    1: (27, 30),
    2: (35, 40),
    3: (55, 63),
    4: (66, 75),
    5: (88, 100),
}
"""Exhaust and supply fan control % per speed step, as measured on a Model 60 (fw 381, map 3.0)."""
SUPPLY_FAN_RPM_BY_CONTROL: tuple[tuple[int, int], ...] = (
    (0, 0),
    (30, 779),
    (40, 1139),
    (63, 2068),
    (75, 2458),
    (83, 2608),
    (100, 2668),
)
EXHAUST_FAN_RPM_BY_CONTROL: tuple[tuple[int, int], ...] = (
    (0, 0),
    (27, 599),
    (35, 929),
    (55, 1679),
    (66, 2098),
    (73, 2278),
    (88, 2488),
)
"""Fan rpm at a control %, as measured on a Model 60 R (fw 4.3.3, map 3.6) at each speed and in a boost."""
ANNOUNCE_INTERVAL_SECONDS = 2.0


MODELS_250 = frozenset(range(9, 13))
MODELS_350 = frozenset(range(13, 17))
MODELS_250_ENT = frozenset(range(31, 35))
MODELS_350_ENT = frozenset(range(35, 39))
MODELS_WITH_WATER_COIL = frozenset({11, 12, 15, 16, 19, 20, 33, 34, 37, 38})


@dataclass(frozen=True)
class FirmwareProfile:
    """What one firmware version provides, and how it treats a model."""

    firmware: MapVersion
    map_version: MapVersion
    input_count: int
    holding_count: int
    hidden_input_registers: frozenset[int] = field(default=frozenset(), kw_only=True)

    @property
    def fills_fan_control(self) -> bool:
        """Return whether 3x11 and 3x12 show the fan control %; they read 0 on older firmware."""
        return self.firmware >= (2, 8, 0)

    @property
    def fills_fan_rpm(self) -> bool:
        """Return whether 3x21 and 3x22 show the fan rpm; they read 0 on older firmware."""
        return self.firmware >= (3, 8, 1)

    @property
    def refuses_long_reads(self) -> bool:
        """Return whether a read of no or over 30 registers gets exception 3."""
        return self.firmware >= (4, 3, 3)

    @property
    def cuts_long_reads(self) -> bool:
        """Return whether a read of over 30 registers returns the first 30; firmware 2.6.2 returns them all."""
        return (2, 7, 0) <= self.firmware < (4, 3, 3)

    @property
    def closes_replaced_client(self) -> bool:
        """Return whether a new client's connection closes the older one."""
        return self.firmware >= (4, 3, 3)

    @property
    def has_aux_setpoints(self) -> bool:
        """Return whether 4x06 and 4x07 store what is written; before, 4x06 sets 4x09 and 4x07 changes nothing."""
        return self.firmware >= (4, 0, 0)

    def limits_fans_to_75(self, model: int) -> bool:
        """Return whether the fan settings of a model end at 75 %."""
        return model in MODELS_250 or (model in MODELS_250_ENT and self.firmware >= (3, 8, 1))

    def limits_low_temperatures(self, model: int) -> bool:
        """Return whether the water coil of a model raises the lowest temperatures a write may set."""
        if self.firmware < (3, 8, 1):
            return self.firmware >= (3, 4, 0) and model in MODELS_WITH_WATER_COIL & (MODELS_250 | MODELS_350)
        return model in MODELS_WITH_WATER_COIL

    @property
    def shows_preheating_limit_signed(self) -> bool:
        """Return whether 4x54 starts as -4; newer firmware shows the same limit as 4."""
        return self.firmware < (3, 0, 0)

    def accepted_values(self, register: int, model: int) -> Container[int]:
        """Return the values a write to a holding register may carry; others get exception 3."""
        if (
            register == HOLDING_REGISTER_FAN_SPEED
            and self.firmware < (3, 8, 1)
            and model not in MODELS_250 | MODELS_350
        ):
            return range(1, 6)
        if register in HOLDING_REGISTERS_DIRECT_CONTROL and self.limits_fans_to_75(model):
            return range(76)
        if register == HOLDING_REGISTER_TARGET_TEMPERATURE and self.limits_low_temperatures(model):
            return range(130, 261)
        if register == HOLDING_REGISTER_BYPASS_OUTDOOR_AIR_THRESHOLD and self.limits_low_temperatures(model):
            return range(9, 31)
        if not self.has_aux_setpoints:
            if register == HOLDING_REGISTER_AUX3_SETPOINT:
                return range(3)
            if register == HOLDING_REGISTER_AUX4_SETPOINT:
                return range(101)
        return ACCEPTED_VALUES.get(register, range(0x10000))


FIRMWARE_PROFILES = (
    FirmwareProfile((4, 3, 3), (3, 6, 0), 52, 68),
    FirmwareProfile((4, 1, 0), (3, 6, 0), 52, 68),
    FirmwareProfile((4, 0, 1), (3, 4, 0), 50, 68),
    FirmwareProfile((4, 0, 0), (3, 4, 0), 50, 68),
    FirmwareProfile((3, 8, 1), (3, 0, 0), 47, 65),
    FirmwareProfile((3, 4, 0), (2, 8, 0), 44, 63),
    FirmwareProfile((3, 2, 0), (2, 6, 0), 42, 59, hidden_input_registers=frozenset({10})),
    FirmwareProfile((3, 1, 1), (2, 6, 0), 41, 59),
    FirmwareProfile((3, 0, 2), (2, 5, 0), 41, 58),
    FirmwareProfile((3, 0, 0), (2, 4, 5), 40, 56),
    FirmwareProfile((2, 9, 3), (2, 4, 0), 40, 56),
    FirmwareProfile((2, 9, 2), (2, 2, 0), 40, 55),
    FirmwareProfile((2, 9, 1), (2, 1, 0), 40, 55),
    FirmwareProfile((2, 8, 0), (2, 1, 0), 40, 52),
    FirmwareProfile((2, 7, 1), (2, 1, 0), 40, 52),
    FirmwareProfile((2, 7, 0), (2, 1, 0), 40, 52),
    FirmwareProfile((2, 6, 2), (2, 1, 0), 40, 51),
)
"""Newest first. The holding count of 3.0.0 is not known; it is the nearest lower one's."""

ACCEPTED_VALUES: dict[int, Container[int]] = {
    HOLDING_REGISTER_FAN_SPEED: range(6),
    3: range(2),
    **dict.fromkeys(HOLDING_REGISTERS_DIRECT_CONTROL, range(101)),
    HOLDING_REGISTER_TARGET_TEMPERATURE: range(50, 261),
    HOLDING_REGISTER_AUX3_SETPOINT: range(3001),
    HOLDING_REGISTER_AUX4_SETPOINT: range(3001),
    HOLDING_REGISTER_CONSTANT_PRESSURE_MODE: range(3),
    HOLDING_REGISTER_FAN_ACTIVE: range(2),
    HOLDING_REGISTER_FILTER_GUARD: range(3),
    HOLDING_REGISTER_ALARM_ACKNOWLEDGEMENT: range(2),
    28: range(101),
    29: range(1, 6),
    **dict.fromkeys(range(30, 33), range(100)),
    33: range(2),
    HOLDING_REGISTER_FILTER_REMINDER: range(1),
    **dict.fromkeys((*HOLDING_REGISTERS_SUPPLY_FAN_SPEEDS, *HOLDING_REGISTERS_EXTRACT_FAN_SPEEDS), range(25, 101)),
    45: range(2),
    46: range(1, 200),
    HOLDING_REGISTER_BYPASS_EXTRACT_AIR_THRESHOLD: range(15, 31),
    HOLDING_REGISTER_BYPASS_OUTDOOR_AIR_THRESHOLD: range(1, 31),
    HOLDING_REGISTER_BYPASS_ADJUSTMENT_DELAY: range(5, 31),
    HOLDING_REGISTER_MINIMUM_TEMPERATURE: range(10, 26),
    HOLDING_REGISTER_BOOSTED_COOLING: range(2),
    HOLDING_REGISTER_AWAY_TEMPERATURE: range(50, 261),
    HOLDING_REGISTER_COOLING_LIMIT: (*range(10, 26), AUX2_LIMIT_OFF),
    HOLDING_REGISTER_PREHEATING_LIMIT: (*range(2, 7), AUX2_LIMIT_OFF),
    HOLDING_REGISTER_AUX2_CONTROL: range(2),
    56: range(3),
    HOLDING_REGISTER_SAUNA_FUNCTION: range(2),
    HOLDING_REGISTER_FIREPLACE_FUNCTION: range(2),
    59: range(2),
    HOLDING_REGISTER_CARBON_DIOXIDE_BOOST_LIMIT: range(200, 3001),
    HOLDING_REGISTER_CARBON_DIOXIDE_BOOST: range(2),
    HOLDING_REGISTER_BOOST_TIME: range(121),
    HOLDING_REGISTER_BOOST_SPEED: range(101),
    64: range(5),
    65: range(2),
    66: range(101),
    67: range(10001),
}
"""What the unit's own firmware accepts, from 2.6.2 to 4.3.3; a register not listed takes any value.

Stated apart from the ranges in api/registers.py on purpose, so that a wrong range in the integration shows here.
"""
HOLDING_START_VALUES: dict[int, int] = {
    HOLDING_REGISTER_FAN_SPEED: 3,
    HOLDING_REGISTER_TARGET_TEMPERATURE: 200,
    **dict.fromkeys(range(13, 23), 41),
    23: 10,
    HOLDING_REGISTER_FILTER_GUARD: 1,
    28: 50,
    29: 5,
    30: 50,
    31: 70,
    32: 3,
    **{34 + speed: supply for speed, (_, supply) in FAN_CONTROL_BY_SPEED.items()},
    **{39 + speed: extract for speed, (extract, _) in FAN_CONTROL_BY_SPEED.items()},
    46: 100,
    HOLDING_REGISTER_BYPASS_EXTRACT_AIR_THRESHOLD: 22,
    HOLDING_REGISTER_BYPASS_OUTDOOR_AIR_THRESHOLD: 9,
    HOLDING_REGISTER_BYPASS_ADJUSTMENT_DELAY: 5,
    HOLDING_REGISTER_MINIMUM_TEMPERATURE: 15,
    HOLDING_REGISTER_AWAY_TEMPERATURE: 170,
    HOLDING_REGISTER_COOLING_LIMIT: 17,
    HOLDING_REGISTER_PREHEATING_LIMIT: 4,
    HOLDING_REGISTER_CARBON_DIOXIDE_BOOST_LIMIT: 900,
    HOLDING_REGISTER_BOOST_SPEED: 30,
    66: 0xFFFF,
    67: 0xFFFF,
    68: 0xFC18,
}
"""Speed 3, at home, supply air setpoint 20 °C, minimum 15 °C, away 17 °C; the rest as read from a unit."""

REGISTER_PROFILES: tuple[tuple[MapVersion, tuple[int, int]], ...] = (
    ((3, 6, 0), (52, 68)),
    ((3, 4, 0), (50, 68)),
    ((2, 9, 0), (47, 65)),
    ((2, 8, 0), (44, 63)),
    ((2, 7, 0), (42, 59)),
    ((2, 6, 0), (41, 58)),
    ((2, 5, 0), (40, 58)),
    ((2, 3, 0), (40, 55)),
    ((2, 1, 0), (40, 51)),
    ((2, 0, 0), (40, 34)),
    ((1, 5, 0), (31, 12)),
)
"""The input and holding registers each register map lists; a firmware can have more than the map it reports."""
DEFAULT_FIRMWARE = FIRMWARE_PROFILES[0].firmware
DEFAULT_MODEL = 3


def parse_version(text: str) -> MapVersion:
    """Parse a version such as 3.1.0."""
    parts = text.split(".")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        raise argparse.ArgumentTypeError(f"invalid version: {text}")
    major, minor, patch = (int(part) for part in parts)
    if not 1 <= major <= 9 or minor > 9 or patch > 9:
        raise argparse.ArgumentTypeError(
            f"invalid version: {text} (the unit reports each part as one digit, major 1-9)"
        )
    return major, minor, patch


def parse_input_register(text: str) -> tuple[int, int]:
    """Parse ADDRESS=VALUE for an input register the simulator may hold fixed."""
    try:
        address, value = (int(part) for part in text.split("=", 1))
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected ADDRESS=VALUE: {text}") from None
    if address in UNFIXABLE_INPUT_REGISTERS:
        hint = "; set E3 or E4 instead (32=8 or 32=16)" if address == INPUT_REGISTER_FAN_FAULT else ""
        raise argparse.ArgumentTypeError(f"input register {address} cannot be fixed{hint}")
    if address == INPUT_REGISTER_EMERGENCY_STOP and value != 1:
        raise argparse.ArgumentTypeError("input register 17 takes only 1, a stop by the hardwired input")
    if address < 1 or not 0 <= value <= 0xFFFF:
        raise argparse.ArgumentTypeError(f"invalid input register or value: {text}")
    return address, value


def parse_serial(text: str) -> int:
    """Parse a serial number that fits the announcement's 32 bits."""
    try:
        serial = int(text)
    except ValueError:
        serial = -1
    if not 0 <= serial <= 0xFFFFFFFF:
        raise argparse.ArgumentTypeError(f"invalid serial number: {text}")
    return serial


def parse_ipv4(text: str) -> str:
    """Parse an IPv4 address."""
    try:
        return str(ipaddress.IPv4Address(text))
    except ValueError as err:
        raise argparse.ArgumentTypeError(f"invalid IPv4 address: {text}") from err


class Silence(Enum):
    """How the unit leaves a request unanswered."""

    KEEP_OPEN = auto()
    CLOSE_LATER = auto()


def version_to_register(version: MapVersion) -> int:
    """Encode a version the way the unit reports it: 3.1.0 is 310."""
    major, minor, patch = version
    return major * 100 + minor * 10 + patch


def register_counts(map_version: MapVersion) -> tuple[int, int]:
    """Return the (input, holding) register counts for a register map version."""
    for version, counts in REGISTER_PROFILES:
        if map_version >= version:
            return counts
    return REGISTER_PROFILES[-1][1]


def profile_for(firmware: MapVersion, map_version: MapVersion | None = None) -> FirmwareProfile:
    """Return what a firmware provides: its own profile, or the nearest lower one; below them all, the oldest.

    Another register map brings its own register counts.
    """
    profile = next((known for known in FIRMWARE_PROFILES if firmware >= known.firmware), FIRMWARE_PROFILES[-1])
    if map_version is None:
        return profile
    input_count, holding_count = register_counts(map_version)
    return replace(profile, map_version=map_version, input_count=input_count, holding_count=holding_count)


def interpolate(points: tuple[tuple[int, int], ...], x: int) -> int:
    """Return the value at x on a line through the points, held at the last point beyond it."""
    for (x0, y0), (x1, y1) in itertools.pairwise(points):
        if x <= x1:
            return round(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
    return points[-1][1]


def _set(values: list[int], register: int, value: int) -> None:
    if register <= len(values):
        values[register - 1] = value


def build_input_registers(profile: FirmwareProfile, firmware: MapVersion) -> list[int]:
    """Build input registers with versions and plausible sensor values (temperatures in tenths of °C)."""
    values = [0] * profile.input_count
    _set(values, 1, HARDWARE_VERSION)
    _set(values, 2, version_to_register(firmware))
    _set(values, 3, version_to_register(profile.map_version))
    for register, value in SENSOR_START_VALUES.items():
        _set(values, register, value)
    return values


class AirfiSimulator:
    """Answers Modbus TCP request frames like an Airfi unit.

    Register N is protocol address N in both blocks, as in the Airfi register map.
    """

    def __init__(
        self,
        *,
        firmware: MapVersion = DEFAULT_FIRMWARE,
        map_version: MapVersion | None = None,
        model: int = DEFAULT_MODEL,
        fixed_input_registers: dict[int, int] | None = None,
        unit_id: int = DEFAULT_MODBUS_ID,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Build a unit with the registers and quirks of a firmware, reporting another register map if one is given."""
        self.profile = profile_for(firmware, map_version)
        self.model = model
        self.input_registers = build_input_registers(self.profile, firmware)
        self.holding_registers = [0] * self.profile.holding_count
        for register, value in HOLDING_START_VALUES.items():
            _set(self.holding_registers, register, self._stored_value(register, value))
        if self.profile.shows_preheating_limit_signed:
            _set(self.holding_registers, HOLDING_REGISTER_PREHEATING_LIMIT, 0xFFFC)
        self._aux2_control = 0
        self.fixed_input_registers = dict(fixed_input_registers or {})
        self._home_speed = HOME_SPEED_AT_POWER_UP
        self._stopped_over_modbus = False
        self._stopped = False
        self._boost_ends = clock()
        self.unit_id = unit_id
        self._clock = clock
        self._last_drift = clock()
        self._unanswered_for_other_ids = 0
        self._refresh_input_registers()

    def handle(self, frame: bytes) -> bytes | Silence:
        """Return the response frame for one request frame, or how the unit stays silent."""
        if len(frame) < MBAP_HEADER.size + 1:
            return Silence.KEEP_OPEN
        transaction, _protocol, _length, unit_id = MBAP_HEADER.unpack_from(frame)
        if unit_id not in (BROADCAST_UNIT_ID, self.unit_id):
            self._unanswered_for_other_ids += 1
            return Silence.CLOSE_LATER if self._unanswered_for_other_ids % 2 == 0 else Silence.KEEP_OPEN
        self._advance()
        function = frame[MBAP_HEADER.size]
        data = frame[MBAP_HEADER.size + 1 :]

        if function in (READ_HOLDING_REGISTERS, READ_INPUT_REGISTERS, WRITE_SINGLE_REGISTER) and len(data) < 4:
            return _exception(transaction, unit_id, function, ILLEGAL_DATA_VALUE)

        if function in (READ_HOLDING_REGISTERS, READ_INPUT_REGISTERS):
            address, count = struct.unpack_from(">HH", data)
            if self.profile.refuses_long_reads and not 1 <= count <= READ_LIMIT:
                return _exception(transaction, unit_id, function, ILLEGAL_DATA_VALUE)
            if self.profile.cuts_long_reads:
                count = min(count, READ_LIMIT)
            values = self._read(function, address, count)
            if values is None:
                return _exception(transaction, unit_id, function, ILLEGAL_DATA_ADDRESS)
            return _frame(transaction, unit_id, struct.pack(f">BB{count}H", function, 2 * count, *values))

        if function == WRITE_SINGLE_REGISTER:
            address, value = struct.unpack_from(">HH", data)
            if not 1 <= address <= len(self.holding_registers):
                return _exception(transaction, unit_id, function, ILLEGAL_DATA_ADDRESS)
            effective = value & 0xFF if address in LOW_BYTE_REGISTERS else value
            if effective not in self.profile.accepted_values(address, self.model):
                return _exception(transaction, unit_id, function, ILLEGAL_DATA_VALUE)
            self._write(address, effective)
            return _frame(transaction, unit_id, struct.pack(">BHH", function, address, value))

        return _exception(transaction, unit_id, function, ILLEGAL_FUNCTION)

    def _read(self, function: int, address: int, count: int) -> list[int] | None:
        values = self.holding_registers if function == READ_HOLDING_REGISTERS else self.input_registers
        last = address + count - 1
        if address < 1 or last > len(values):
            return None
        if function == READ_INPUT_REGISTERS:
            if any(address <= hidden <= last for hidden in self.profile.hidden_input_registers):
                return None
        elif self._stopped:
            values = values.copy()
            _set(values, HOLDING_REGISTER_FAN_SPEED, 0)
        return values[address - 1 : last]

    def _stored_value(self, register: int, value: int) -> int:
        """Return what the unit keeps of a value it accepted."""
        if register == HOLDING_REGISTER_FILTER_INTERVAL:
            return min(value, FILTER_INTERVAL_MAX)
        if register in WHOLE_DEGREE_REGISTERS:
            return value - value % 10
        if register in (
            *HOLDING_REGISTERS_SUPPLY_FAN_SPEEDS,
            *HOLDING_REGISTERS_EXTRACT_FAN_SPEEDS,
        ) and self.profile.limits_fans_to_75(self.model):
            return min(value, 75)
        return value

    def _write(self, address: int, value: int) -> None:
        if not self.profile.has_aux_setpoints:
            if address == HOLDING_REGISTER_AUX4_SETPOINT:
                return
            if address == HOLDING_REGISTER_AUX3_SETPOINT:
                address = HOLDING_REGISTER_CONSTANT_PRESSURE_MODE
        if address == HOLDING_REGISTER_FORCED_CONTROL:
            self._write_forced_control(value)
        elif address == HOLDING_REGISTER_FAN_ACTIVE:
            if value == 1:
                self._start_away_mode()
            else:
                self._end_away_mode()
        elif address == HOLDING_REGISTER_AUX2_CONTROL:
            self._aux2_control = value
        elif address == HOLDING_REGISTER_BOOST_TIME:
            self._boost_ends = self._clock() + 60 * value
        elif address != HOLDING_REGISTER_FILTER_GUARD:
            self.holding_registers[address - 1] = self._stored_value(address, value)
        self._refresh_input_registers()

    def _write_forced_control(self, value: int) -> None:
        """Stop the fans, start away mode, or end both; the unit ignores any other value."""
        if value > FORCED_CONTROL_AWAY:
            return
        self._stopped_over_modbus = value == FORCED_CONTROL_STOP
        if value == FORCED_CONTROL_AWAY:
            self._start_away_mode()
        elif value == 0:
            self._stopped = False
            if self._holding(HOLDING_REGISTER_FAN_ACTIVE) == 1:
                self._end_away_mode()

    def _start_away_mode(self) -> None:
        """Save the speed and run speed 1; in away mode already, the unit saves that 1."""
        self._home_speed = self._holding(HOLDING_REGISTER_FAN_SPEED)
        _set(self.holding_registers, HOLDING_REGISTER_FAN_ACTIVE, 1)
        _set(self.holding_registers, HOLDING_REGISTER_FAN_SPEED, AWAY_SPEED)

    def _end_away_mode(self) -> None:
        """Put the saved speed back, also at home already; most models do not return to speed 0."""
        _set(self.holding_registers, HOLDING_REGISTER_FAN_ACTIVE, 0)
        if self._home_speed > 0 or self.model in MODELS_250 | MODELS_350 | MODELS_250_ENT | MODELS_350_ENT:
            _set(self.holding_registers, HOLDING_REGISTER_FAN_SPEED, self._home_speed)

    def _advance(self) -> None:
        """Bring the time-driven registers up to the clock."""
        now = self._clock()
        if now - self._last_drift >= DRIFT_INTERVAL_SECONDS:
            self._last_drift = now
            self._drift()
        self._refresh_input_registers()

    def _boost_seconds_left(self) -> float:
        return max(0.0, self._boost_ends - self._clock())

    def _refresh_input_registers(self) -> None:
        """Derive the alarm flags, then the fan readings from them, then put back the fixed registers."""
        errors = self._update_alarms()
        self._stopped = bool(errors & ERROR_EXTERNAL_STOP)
        self._update_modes()
        self._update_fan_control(errors)
        for register, value in self.fixed_input_registers.items():
            if register not in DERIVED_INPUT_REGISTERS:
                _set(self.input_registers, register, value)

    def _update_modes(self) -> None:
        """Show a stop or away mode, the boost time left, and the settings the unit repeats among the input registers."""
        away = self._holding(HOLDING_REGISTER_FAN_ACTIVE)
        forced_control = FORCED_CONTROL_STOP if self._stopped else FORCED_CONTROL_AWAY if away else 0
        _set(self.holding_registers, HOLDING_REGISTER_FORCED_CONTROL, forced_control)
        _set(self.input_registers, INPUT_REGISTER_FORCED_CONTROL, forced_control)
        _set(self.input_registers, INPUT_REGISTER_HOME_AWAY, away)
        limits = self._holding(HOLDING_REGISTER_COOLING_LIMIT), self._holding(HOLDING_REGISTER_PREHEATING_LIMIT)
        aux2_control = self._aux2_control if AUX2_LIMIT_OFF in limits else AUX2_NOT_CONTROLLED
        _set(self.holding_registers, HOLDING_REGISTER_AUX2_CONTROL, aux2_control)
        # Rounded down once the first second has passed, so a new boost of 30 minutes reads 29.
        _set(
            self.holding_registers, HOLDING_REGISTER_BOOST_TIME, max(0, math.ceil(self._boost_seconds_left() / 60) - 1)
        )
        for register, source in SETTING_COPIES.items():
            _set(self.input_registers, register, self._holding(source))

    def _fan_control_at(self, speed: int) -> tuple[int, int]:
        """Return the exhaust and supply fan control % the unit's settings give a speed."""
        if speed not in FAN_CONTROL_BY_SPEED or self.profile.holding_count < HOLDING_REGISTERS_EXTRACT_FAN_SPEEDS[-1]:
            return FAN_CONTROL_BY_SPEED.get(speed, (0, 0))
        return (
            self._holding(HOLDING_REGISTERS_EXTRACT_FAN_SPEEDS[speed - 1]),
            self._holding(HOLDING_REGISTERS_SUPPLY_FAN_SPEEDS[speed - 1]),
        )

    def _update_fan_control(self, errors: int) -> None:
        """Show the speed, each fan's control % and rpm; a boost raises the fans unless one would pass 100 %."""
        speed = 0 if self._stopped else self._holding(HOLDING_REGISTER_FAN_SPEED)
        exhaust, supply = (0, 0) if self._freezing else self._fan_control_at(speed)
        if self._boost_seconds_left() > 0:
            percent = 100 + self._holding(HOLDING_REGISTER_BOOST_SPEED)
            if max(exhaust, supply) * percent <= 100 * 100:
                exhaust, supply = exhaust * percent // 100, supply * percent // 100
        _set(self.input_registers, INPUT_REGISTER_FAN_SPEED, speed)
        if self.profile.fills_fan_control:
            _set(self.input_registers, INPUT_REGISTER_EXHAUST_FAN_CONTROL, exhaust)
            _set(self.input_registers, INPUT_REGISTER_SUPPLY_FAN_CONTROL, supply)
        if not self.profile.fills_fan_rpm:
            return
        exhaust_rpm = 0 if errors & ERROR_EXTRACT_FAN else interpolate(EXHAUST_FAN_RPM_BY_CONTROL, exhaust)
        supply_rpm = 0 if errors & ERROR_SUPPLY_FAN else interpolate(SUPPLY_FAN_RPM_BY_CONTROL, supply)
        _set(self.input_registers, INPUT_REGISTER_EXHAUST_FAN_RPM, exhaust_rpm)
        _set(self.input_registers, INPUT_REGISTER_SUPPLY_FAN_RPM, supply_rpm)

    def _update_alarms(self) -> int:
        """Set the stop flag, the error bits and the fan fault as the unit derives them, and return the error bits."""
        fixed = self.fixed_input_registers
        fire = fixed.get(INPUT_REGISTER_FIRE_RISK_ALARM) == 1
        acknowledged = self._holding(HOLDING_REGISTER_ALARM_ACKNOWLEDGEMENT) == 1
        errors = fixed.get(ERROR_REGISTER, 0)
        stopped = (
            self._stopped_over_modbus
            or fixed.get(INPUT_REGISTER_EMERGENCY_STOP) == 1
            or fire
            or bool(errors & ERROR_EXTERNAL_STOP)
            or (acknowledged and (self._stopped or (self._freezing and self.model in MODELS_WITH_WATER_COIL)))
        )
        if self._freezing:
            errors |= ERROR_FREEZE_PROTECTION
        if any(fixed.get(register) for register in INPUT_REGISTERS_PRESSURE_ALARM):
            errors |= ERROR_CONSTANT_PRESSURE
        if stopped:
            errors |= ERROR_EXTERNAL_STOP
        if fire:
            errors |= ERROR_GENERAL_ALARM
        _set(self.input_registers, INPUT_REGISTER_EMERGENCY_STOP, int(stopped))
        _set(self.input_registers, ERROR_REGISTER, errors)
        _set(self.input_registers, INPUT_REGISTER_FAN_FAULT, int(bool(errors & (ERROR_SUPPLY_FAN | ERROR_EXTRACT_FAN))))
        return errors

    @property
    def _freezing(self) -> bool:
        return self.fixed_input_registers.get(INPUT_REGISTER_FREEZING_RISK_ALARM) == 1

    def _holding(self, register: int) -> int:
        return self.holding_registers[register - 1] if register <= len(self.holding_registers) else 0

    def _drift(self) -> None:
        for register, start in TEMPERATURE_START_VALUES.items():
            self._drift_one(register, start, step=2, limit=TEMPERATURE_DRIFT_LIMIT)
        humidity = INPUT_REGISTER_RELATIVE_HUMIDITY
        self._drift_one(humidity, SENSOR_START_VALUES[humidity], step=1, limit=HUMIDITY_DRIFT_LIMIT)

    def _drift_one(self, register: int, start: int, *, step: int, limit: int) -> None:
        value = self.input_registers[register - 1] + random.randint(-step, step)
        self.input_registers[register - 1] = max(start - limit, min(start + limit, value))


def _frame(transaction: int, unit_id: int, pdu: bytes) -> bytes:
    return MBAP_HEADER.pack(transaction, 0, len(pdu) + 1, unit_id) + pdu


def _exception(transaction: int, unit_id: int, function: int, code: int) -> bytes:
    return _frame(transaction, unit_id, struct.pack(">BB", function | 0x80, code))


class ModbusServer:
    """Serves one client at a time as the unit does: the one that connected last."""

    def __init__(self, unit: AirfiSimulator) -> None:
        """Initialize the server without a client."""
        self._unit = unit
        self._client: asyncio.StreamWriter | None = None

    async def serve_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """Handle the requests on one connection until it closes."""
        peer = writer.get_extra_info("peername")
        LOGGER.debug("Client connected: %s", peer)
        # Over loopback a connection opens before the close a client sent just ahead of it; over a network it does not.
        await asyncio.sleep(CONNECT_SECONDS)
        replaced, self._client = self._client, writer
        if replaced is not None:
            LOGGER.info("Client %s replaces %s", peer, replaced.get_extra_info("peername"))
            if self._unit.profile.closes_replaced_client:
                replaced.close()
        try:
            while True:
                header = await reader.readexactly(MBAP_HEADER.size)
                length = MBAP_HEADER.unpack(header)[2]
                if not 2 <= length <= MAX_FRAME_LENGTH:
                    LOGGER.warning("Closing %s: frame length %d", peer, length)
                    return
                frame = header + await reader.readexactly(length - 1)
                if self._client is not writer and self._unit.profile.closes_replaced_client:
                    return
                client = self._client
                if client is None:
                    continue
                response = self._unit.handle(frame)
                if response is Silence.CLOSE_LATER:
                    LOGGER.debug("Closing %s soon: request for another Modbus ID", peer)
                    with contextlib.suppress(TimeoutError):
                        async with asyncio.timeout(WRONG_UNIT_ID_CLOSE_SECONDS):
                            await reader.read()
                    return
                if isinstance(response, bytes):
                    client.write(response)
                    await client.drain()
        except asyncio.IncompleteReadError, ConnectionError:
            pass
        finally:
            self._forget_client(writer)
            writer.close()
            with contextlib.suppress(ConnectionError):
                await writer.wait_closed()
            LOGGER.debug("Client disconnected: %s", peer)

    def _forget_client(self, writer: asyncio.StreamWriter) -> None:
        """Forget the client that left; older firmware closes the newest client's connection whichever one left."""
        if self._client is None or (self._client is not writer and self._unit.profile.closes_replaced_client):
            return
        if self._client is not writer:
            self._client.close()
        self._client = None


def get_local_ip() -> str:
    """Get the local IP address used for outbound connections."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def build_discovery_packet(*, ip: str, serial: int, model_id: int) -> bytes:
    """Build the unit's 15-byte announcement.

    Bytes 0-3 IP address octets in reverse order, 4-5 device port (uint16 LE, always 4000),
    6-9 serial number (uint32 LE), 10 constant 1, 11-14 model ID (uint32 LE).
    """
    octets = bytes(reversed([int(octet) for octet in ip.split(".")]))
    return octets + struct.pack("<HIBI", DISCOVERY_DEVICE_PORT, serial, 1, model_id)


async def send_announcements(packet: bytes, stop_event: asyncio.Event) -> None:
    """Send the announcement every ANNOUNCE_INTERVAL_SECONDS, retrying after send errors."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP, 1)
    sending = True
    try:
        while not stop_event.is_set():
            try:
                sock.sendto(packet, (DISCOVERY_MULTICAST_GROUP, DISCOVERY_MULTICAST_PORT))
            except OSError as err:
                if sending:
                    LOGGER.warning(
                        "Announcement not sent (%s); retrying. Adding the unit by its address still works", err
                    )
                    sending = False
            else:
                if not sending:
                    LOGGER.info("Announcements sent again")
                    sending = True
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stop_event.wait(), timeout=ANNOUNCE_INTERVAL_SECONDS)
    finally:
        sock.close()


async def run_simulator(args: argparse.Namespace) -> None:
    """Run the Modbus server and the announcements until stopped."""
    unit = AirfiSimulator(
        firmware=args.firmware,
        map_version=args.modbus,
        model=args.model,
        fixed_input_registers=dict(args.input_register),
        unit_id=args.unit_id,
    )
    if args.filters_due:
        _set(unit.holding_registers, HOLDING_REGISTER_FILTER_INTERVAL, 2)
        _set(unit.holding_registers, HOLDING_REGISTER_FILTER_REMINDER, 1)
    bind_address = args.ip or "0.0.0.0"
    announced_ip = args.ip or get_local_ip()

    try:
        server = await asyncio.start_server(
            ModbusServer(unit).serve_client,
            host=bind_address,
            port=DEFAULT_MODBUS_PORT,
            reuse_address=True,
        )
    except OSError as err:
        hint = ". Use a loopback address like 127.0.0.2" if err.errno == errno.EADDRNOTAVAIL else ""
        LOGGER.error("Cannot listen on %s:%d: %s%s", bind_address, DEFAULT_MODBUS_PORT, err, hint)
        raise SystemExit(1) from err

    LOGGER.info("Simulated Airfi unit: serial %d, %s (ID %d)", args.serial, get_model_name(args.model), args.model)
    LOGGER.info(
        "Firmware %s, register map %s: %d input, %d holding",
        ".".join(map(str, args.firmware)),
        ".".join(map(str, unit.profile.map_version)),
        len(unit.input_registers),
        len(unit.holding_registers),
    )
    if unit.profile.firmware != args.firmware:
        LOGGER.warning(
            "No facts about firmware %s; behaving as %s",
            ".".join(map(str, args.firmware)),
            ".".join(map(str, unit.profile.firmware)),
        )
    LOGGER.info("Modbus TCP on %s:%d, answering Modbus ID %d", bind_address, DEFAULT_MODBUS_PORT, unit.unit_id)
    if unit.fixed_input_registers:
        LOGGER.info("Fixed input registers: %s", unit.fixed_input_registers)
    if beyond := sorted(register for register in unit.fixed_input_registers if register > len(unit.input_registers)):
        LOGGER.warning("Input registers %s are beyond this register map and stay unanswered", beyond)
    if hidden := unit.profile.hidden_input_registers:
        LOGGER.warning("Input registers %s are hidden, reads covering them fail", sorted(hidden))

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop_event.set)

    announcer: asyncio.Task[None] | None = None
    if args.no_announce:
        LOGGER.info("Announcements off")
    else:
        packet = build_discovery_packet(ip=announced_ip, serial=args.serial, model_id=args.model)
        announcer = asyncio.create_task(send_announcements(packet, stop_event))
        LOGGER.info("Announcing %s on %s:%d", announced_ip, DISCOVERY_MULTICAST_GROUP, DISCOVERY_MULTICAST_PORT)

    async with server:
        await stop_event.wait()
        # Leaving the block waits for every client to disconnect, so a client still connected would keep the simulator running.
        server.close_clients()
    if announcer is not None:
        await announcer
    LOGGER.info("Simulator stopped")


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Simulated Airfi air handling unit (Modbus TCP server + announcements)",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--serial", type=parse_serial, default=12345678, help="serial number")
    parser.add_argument(
        "--firmware",
        type=parse_version,
        default=".".join(map(str, DEFAULT_FIRMWARE)),
        help="firmware version, which decides how the unit behaves",
    )
    parser.add_argument(
        "--modbus",
        type=parse_version,
        default=None,
        help="report this register map version instead of the firmware's own",
    )
    parser.add_argument(
        "--model",
        type=int,
        default=DEFAULT_MODEL,
        choices=range(1, 2 * len(AIRFI_MODELS) + 1),
        metavar=f"1-{2 * len(AIRFI_MODELS)}",
        help="model ID; odd IDs are L, even R models",
    )
    parser.add_argument(
        "--ip",
        type=parse_ipv4,
        default=None,
        help="address to announce and bind to; without it, the detected local address is announced and all are bound",
    )
    parser.add_argument(
        "--unit-id",
        type=int,
        default=DEFAULT_MODBUS_ID,
        choices=range(MODBUS_ID_MIN, MODBUS_ID_MAX + 1),
        metavar=f"{MODBUS_ID_MIN}-{MODBUS_ID_MAX}",
        help="Modbus ID the unit answers to, besides 0",
    )
    parser.add_argument(
        "--filters-due",
        action="store_true",
        help="start with the filter change reminder on, and an interval of twice a year",
    )
    parser.add_argument(
        "--input-register",
        type=parse_input_register,
        action="append",
        default=[],
        metavar="ADDRESS=VALUE",
        help="hold an input register at a value, repeatable: 39=1 fire risk alarm, 32=8 supply fan fault (E3)",
    )
    parser.add_argument("--no-announce", action="store_true", help="do not send announcements")
    return parser.parse_args()


def main() -> int:
    """Entry point."""
    args = parse_args()
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(run_simulator(args))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
