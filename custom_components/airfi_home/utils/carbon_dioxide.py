"""Carbon dioxide register addresses for Airfi."""

INPUT_REGISTER_CARBON_DIOXIDE = 50
"""Modbus input register address for the carbon dioxide reading (3x00050), in ppm.

The reading the unit's own CO2 boost follows, from its built-in sensor or multisensor; 0 when the unit has none.
A transmitter on AUX3 or AUX4 never shows here. Requires Modbus map version >= 3.4.0.
"""

HOLDING_REGISTER_CARBON_DIOXIDE_BOOST_LIMIT = 60
"""Modbus holding register address for the CO2 boost limit (4x00060), in ppm; the unit refuses values outside 200–3000."""

CARBON_DIOXIDE_BOOST_LIMIT_MIN = 200
CARBON_DIOXIDE_BOOST_LIMIT_MAX = 3000
CARBON_DIOXIDE_BOOST_LIMIT_DEFAULT = 900
"""The CO2 boost limit a new unit comes with."""

HOLDING_REGISTER_CARBON_DIOXIDE_BOOST = 61
"""Modbus holding register address for the CO2 boost (4x00061), 1 to raise both fans while the reading is above the limit."""
