"""Binary sensors whose state is one Modbus register, or one bit of it."""

from dataclasses import dataclass

from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.entity_utils.registers import AirfiRegisterDescription
from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorEntityDescription


@dataclass(frozen=True, kw_only=True)
class AirfiBinarySensorEntityDescription(BinarySensorEntityDescription, AirfiRegisterDescription[bool]):
    """Binary sensor description backed by one register."""

    water_models_only: bool = False


class AirfiRegisterBinarySensor(BinarySensorEntity, AirfiEntity):
    """Binary sensor showing one register, converted by its description."""

    entity_description: AirfiBinarySensorEntityDescription

    @property
    def is_on(self) -> bool | None:
        """Return the register's state."""
        return self.entity_description.value(self.coordinator.data)
