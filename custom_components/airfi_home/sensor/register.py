"""Read-only sensors whose value is one Modbus register."""

from dataclasses import dataclass

from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.entity_utils import AirfiRegisterDescription, RegisterType, signed_tenths
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import UnitOfRatio, UnitOfTemperature
from homeassistant.helpers.typing import StateType


@dataclass(frozen=True, kw_only=True)
class AirfiRegisterSensorEntityDescription(SensorEntityDescription, AirfiRegisterDescription[StateType]):
    """Sensor description backed by one register."""


def _temperature(key: str, address: int) -> AirfiRegisterSensorEntityDescription:
    return AirfiRegisterSensorEntityDescription(
        key=key,
        translation_key=key,
        register_type=RegisterType.INPUT,
        address=address,
        value_fn=signed_tenths,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    )


ENTITY_DESCRIPTIONS: tuple[AirfiRegisterSensorEntityDescription, ...] = (
    _temperature("outdoor_air_temperature", 4),
    _temperature("extract_air_temperature", 6),
    _temperature("exhaust_air_temperature", 7),
    _temperature("supply_air_temperature", 8),
    AirfiRegisterSensorEntityDescription(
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
)


class AirfiRegisterSensor(SensorEntity, AirfiEntity):
    """Sensor showing one register, converted by its description."""

    entity_description: AirfiRegisterSensorEntityDescription

    @property
    def native_value(self) -> StateType:
        """Return the register's value."""
        return self.entity_description.value(self.coordinator.data)
