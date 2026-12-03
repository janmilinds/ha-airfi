"""Number register address constants for Airfi."""

HOLDING_REGISTER_MINIMUM_TEMPERATURE = 50
"""Modbus holding register address for minimum temperature / bypass (4x00050).

Device values: temperature in °C (not scaled).
Requires Modbus map version >= 2.1.0 (feature ``minimum_temperature_set``).
"""
