"""Filter change register addresses for Airfi."""

HOLDING_REGISTER_FILTER_INTERVAL = 8
"""Modbus holding register address for the filter change interval (4x00008), 0–6 times per year, 0 for no reminder."""

FILTER_INTERVAL_MAX = 6
"""The most reminders a year; the unit stores a higher interval as this one."""

HOLDING_REGISTER_FILTER_REMINDER = 34
"""Modbus holding register address for the filter change reminder (4x00034), 1 when the filters are due.

Writing 0 restarts the unit's count to the next reminder, also before the filters are due, so nothing but the user's
own button press may write it. The unit refuses every other value.
"""
