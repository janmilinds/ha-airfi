"""Read-only sensors whose value is one Modbus register."""

from dataclasses import dataclass

from custom_components.airfi_home.api.registers import (
    CARBON_DIOXIDE,
    EXHAUST_AIR_TEMPERATURE,
    EXTRACT_AIR_TEMPERATURE,
    EXTRACT_FAN_OUTPUT,
    EXTRACT_FAN_ROTATION_SPEED,
    OUTDOOR_AIR_TEMPERATURE,
    RELATIVE_HUMIDITY,
    SUPPLY_AIR_AFTER_HEAT_RECOVERY_TEMPERATURE,
    SUPPLY_AIR_TEMPERATURE,
    SUPPLY_FAN_OUTPUT,
    SUPPLY_FAN_ROTATION_SPEED,
    VENTILATION_SPEED,
    WATER_COIL_TEMPERATURE,
    Register,
)
from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.entity_utils.registers import AirfiRegisterDescription
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import REVOLUTIONS_PER_MINUTE, EntityCategory, UnitOfRatio, UnitOfTemperature
from homeassistant.helpers.typing import StateType


@dataclass(frozen=True, kw_only=True)
class AirfiSensorEntityDescription(SensorEntityDescription, AirfiRegisterDescription[StateType]):
    """Sensor description backed by one register."""


def _temperature(
    key: str,
    register: Register[float] | Register[float | None],
    *,
    needs_reading_of: Register[float | None] | None = None,
    enabled_on_water_models_only: bool = False,
    entity_category: EntityCategory | None = None,
) -> AirfiSensorEntityDescription:
    return AirfiSensorEntityDescription(
        key=key,
        translation_key=key,
        register=register,
        needs_reading_of=needs_reading_of,
        enabled_on_water_models_only=enabled_on_water_models_only,
        entity_category=entity_category,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    )


def _fan_reading(key: str, register: Register[int], unit: str | None = None) -> AirfiSensorEntityDescription:
    return AirfiSensorEntityDescription(
        key=key,
        translation_key=key,
        register=register,
        native_unit_of_measurement=unit,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    )


ENTITY_DESCRIPTIONS: tuple[AirfiSensorEntityDescription, ...] = (
    _temperature("outdoor_air_temperature", OUTDOOR_AIR_TEMPERATURE),
    _temperature("extract_air_temperature", EXTRACT_AIR_TEMPERATURE),
    _temperature("exhaust_air_temperature", EXHAUST_AIR_TEMPERATURE),
    _temperature("supply_air_temperature", SUPPLY_AIR_TEMPERATURE),
    _temperature(
        "supply_air_after_heat_recovery_temperature",
        SUPPLY_AIR_AFTER_HEAT_RECOVERY_TEMPERATURE,
        needs_reading_of=SUPPLY_AIR_AFTER_HEAT_RECOVERY_TEMPERATURE,
    ),
    _temperature(
        "water_coil_temperature",
        WATER_COIL_TEMPERATURE,
        enabled_on_water_models_only=True,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    AirfiSensorEntityDescription(
        key="relative_humidity",
        translation_key="relative_humidity",
        register=RELATIVE_HUMIDITY,
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=UnitOfRatio.PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    _fan_reading("ventilation_speed", VENTILATION_SPEED),
    _fan_reading("extract_fan_output", EXTRACT_FAN_OUTPUT, UnitOfRatio.PERCENTAGE),
    _fan_reading("supply_fan_output", SUPPLY_FAN_OUTPUT, UnitOfRatio.PERCENTAGE),
    _fan_reading("supply_fan_rotation_speed", SUPPLY_FAN_ROTATION_SPEED, REVOLUTIONS_PER_MINUTE),
    _fan_reading("extract_fan_rotation_speed", EXTRACT_FAN_ROTATION_SPEED, REVOLUTIONS_PER_MINUTE),
    AirfiSensorEntityDescription(
        key="carbon_dioxide",
        register=CARBON_DIOXIDE,
        needs_reading_of=CARBON_DIOXIDE,
        device_class=SensorDeviceClass.CO2,
        native_unit_of_measurement=UnitOfRatio.PARTS_PER_MILLION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
)


class AirfiRegisterSensor(SensorEntity, AirfiEntity):
    """Sensor showing one register, converted by its description."""

    entity_description: AirfiSensorEntityDescription

    @property
    def native_value(self) -> StateType:
        """Return the register's value."""
        return self.entity_description.value(self.coordinator.data)
