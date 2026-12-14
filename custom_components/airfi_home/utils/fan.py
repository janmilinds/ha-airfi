"""Fan register addresses and values for Airfi."""

HOLDING_REGISTER_FAN_SPEED = 1
"""Modbus holding register address for the ventilation speed (4x00001).

Device values: 1-5, where 1 = slowest and 5 = fastest; 0 stops both fans.
"""

SPEED_RANGE = (1, 5)
"""The lowest and highest ventilation speed the fans run at."""

DEFAULT_SPEED = 3
"""The speed offered for starting stopped fans."""

HOLDING_REGISTER_FORCED_CONTROL = 2
"""Modbus holding register address for the forced control (4x00002).

Device values: 0 = off, 1 = emergency stop, 2 = away; away mode also sets it to 2.
"""

FORCED_CONTROL_OFF = 0
FORCED_CONTROL_STOP = 1

HOLDING_REGISTER_FAN_ACTIVE = 12
"""Modbus holding register address for fan active state (4x00012).

Device values: 0 = at-home (active), 1 = away (inactive).
Device autonomously manages fan speed: away→minimum, at-home→previous speed.
"""
