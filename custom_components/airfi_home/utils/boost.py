"""Boost register addresses and durations for Airfi."""

HOLDING_REGISTER_BOOST_TIME = 62
"""Modbus holding register address for the boost time (4x00062).

Writing N minutes (0–120) starts a boost that counts down once a minute; writing 0 stops it.
Requires Modbus map version >= 2.9.0.
"""

HOLDING_REGISTER_BOOST_SPEED = 63
"""Modbus holding register address for the boost speed (4x00063), 0–100 %.

Requires Modbus map version >= 2.9.0.
"""

BOOST_DURATIONS_MINUTES: tuple[int, ...] = (30, 60, 90, 120)
