"""Temperature settings of an Airfi air handling unit."""

from custom_components.airfi_home.api.registers import (
    AWAY_MODE_TEMPERATURE_SETPOINT,
    SUPPLY_AIR_MINIMUM,
    SUPPLY_AIR_TEMPERATURE_SETPOINT,
    WATER_COIL_SETPOINTS,
)
from homeassistant.components.number import NumberDeviceClass, NumberMode
from homeassistant.const import EntityCategory, UnitOfTemperature

from .register import AirfiNumberEntityDescription

ENTITY_DESCRIPTIONS: tuple[AirfiNumberEntityDescription, ...] = (
    AirfiNumberEntityDescription(
        key="supply_air_temperature_setting",
        translation_key="supply_air_temperature_setting",
        register=SUPPLY_AIR_TEMPERATURE_SETPOINT,
        entity_category=EntityCategory.CONFIG,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        native_min_value=SUPPLY_AIR_TEMPERATURE_SETPOINT.accepts[0] / 10,
        native_max_value=SUPPLY_AIR_TEMPERATURE_SETPOINT.accepts[-1] / 10,
        water_coil_min_value=WATER_COIL_SETPOINTS[0] / 10,
        native_step=1.0,
        mode=NumberMode.BOX,
    ),
    AirfiNumberEntityDescription(
        key="supply_air_away_temperature_setting",
        translation_key="supply_air_away_temperature_setting",
        register=AWAY_MODE_TEMPERATURE_SETPOINT,
        entity_category=EntityCategory.CONFIG,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        native_min_value=AWAY_MODE_TEMPERATURE_SETPOINT.accepts[0] / 10,
        native_max_value=AWAY_MODE_TEMPERATURE_SETPOINT.accepts[-1] / 10,
        native_step=1.0,
        mode=NumberMode.BOX,
    ),
    AirfiNumberEntityDescription(
        key="supply_air_minimum_temperature_setting",
        translation_key="supply_air_minimum_temperature_setting",
        register=SUPPLY_AIR_MINIMUM,
        entity_category=EntityCategory.CONFIG,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        native_min_value=float(SUPPLY_AIR_MINIMUM.accepts[0]),
        native_max_value=float(SUPPLY_AIR_MINIMUM.accepts[-1]),
        native_step=1.0,
        mode=NumberMode.BOX,
    ),
)
