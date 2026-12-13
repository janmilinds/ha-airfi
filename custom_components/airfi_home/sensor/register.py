"""Read-only sensors whose value is one Modbus register."""

from dataclasses import dataclass

from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.entity_utils.registers import AirfiRegisterDescription, RegisterType, signed_tenths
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


def _fan_output(key: str, address: int) -> AirfiSensorEntityDescription:
    return AirfiSensorEntityDescription(
        key=key,
        translation_key=key,
        register_type=RegisterType.INPUT,
        address=address,
        value_fn=int,
        min_map_version=(2, 4, 0),
        native_unit_of_measurement=UnitOfRatio.PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    )


def _fan_rotation_speed(key: str, address: int) -> AirfiSensorEntityDescription:
    return AirfiSensorEntityDescription(
        key=key,
        translation_key=key,
        register_type=RegisterType.INPUT,
        address=address,
        value_fn=int,
        min_map_version=(3, 0, 0),
        native_unit_of_measurement=REVOLUTIONS_PER_MINUTE,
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
    AirfiSensorEntityDescription(
        key="ventilation_speed",
        translation_key="ventilation_speed",
        register_type=RegisterType.INPUT,
        address=24,
        value_fn=int,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    _fan_output("extract_fan_output", 11),
    _fan_output("supply_fan_output", 12),
    _fan_rotation_speed("supply_fan_rotation_speed", 21),
    _fan_rotation_speed("extract_fan_rotation_speed", 22),
)


class AirfiRegisterSensor(SensorEntity, AirfiEntity):
    """Sensor showing one register, converted by its description."""

    entity_description: AirfiSensorEntityDescription

    @property
    def native_value(self) -> StateType:
        """Return the register's value."""
        return self.entity_description.value(self.coordinator.data)
