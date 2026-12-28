"""Temperature settings of an Airfi air handling unit."""

from custom_components.airfi_home.api.registers import (
    AWAY_MODE_TEMPERATURE_SETPOINT,
    SUPPLY_AIR_MINIMUM,
    SUPPLY_AIR_TEMPERATURE_SETPOINT,
    WATER_COIL_SETPOINTS,
)

from .register import AirfiNumberEntityDescription, temperature_setting

ENTITY_DESCRIPTIONS: tuple[AirfiNumberEntityDescription, ...] = (
    temperature_setting(
        "supply_air_temperature_setting", SUPPLY_AIR_TEMPERATURE_SETPOINT, water_coil_accepts=WATER_COIL_SETPOINTS
    ),
    temperature_setting("supply_air_away_temperature_setting", AWAY_MODE_TEMPERATURE_SETPOINT),
    temperature_setting("supply_air_minimum_temperature_setting", SUPPLY_AIR_MINIMUM),
)
