"""Read-only sensors whose value is one Modbus register."""

from dataclasses import dataclass

from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.entity_utils.registers import (
    AirfiRegisterDescription,
    RegisterType,
    signed_tenths,
    unless_zero,
)
from custom_components.airfi_home.utils.carbon_dioxide import INPUT_REGISTER_CARBON_DIOXIDE
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import REVOLUTIONS_PER_MINUTE, UnitOfRatio, UnitOfTemperature
from homeassistant.helpers.typing import StateType


@dataclass(frozen=True, kw_only=True)
class AirfiSensorEntityDescription(SensorEntityDescription, AirfiRegisterDescription[StateType]):
    """Sensor description backed by one register."""


def _temperature(key: str, address: int) -> AirfiSensorEntityDescription:
    return AirfiSensorEntityDescription(
        key=key,
        translation_key=key,
        register_type=RegisterType.INPUT,
        address=address,
        value_fn=signed_tenths,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    )


def _fan_reading(key: str, address: int, unit: str | None = None) -> AirfiSensorEntityDescription:
    return AirfiSensorEntityDescription(
        key=key,
        translation_key=key,
        register_type=RegisterType.INPUT,
        address=address,
        value_fn=int,
        native_unit_of_measurement=unit,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    )


ENTITY_DESCRIPTIONS: tuple[AirfiSensorEntityDescription, ...] = (
    _temperature("outdoor_air_temperature", 4),
    _temperature("extract_air_temperature", 6),
    _temperature("exhaust_air_temperature", 7),
    _temperature("supply_air_temperature", 8),
    AirfiSensorEntityDescription(
        key="relative_humidity",
        translation_key="relative_humidity",
        register_type=RegisterType.INPUT,
        address=23,
        value_fn=int,
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=UnitOfRatio.PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    _fan_reading("ventilation_speed", 24),
    _fan_reading("extract_fan_output", 11, UnitOfRatio.PERCENTAGE),
    _fan_reading("supply_fan_output", 12, UnitOfRatio.PERCENTAGE),
    _fan_reading("supply_fan_rotation_speed", 21, REVOLUTIONS_PER_MINUTE),
    _fan_reading("extract_fan_rotation_speed", 22, REVOLUTIONS_PER_MINUTE),
    AirfiSensorEntityDescription(
        key="carbon_dioxide",
        register_type=RegisterType.INPUT,
        address=INPUT_REGISTER_CARBON_DIOXIDE,
        value_fn=unless_zero,
        needs_reading_of=INPUT_REGISTER_CARBON_DIOXIDE,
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
