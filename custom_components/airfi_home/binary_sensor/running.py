"""Whether the unit ventilates: on while both fans turn."""

from custom_components.airfi_home.entity import AirfiEntity
from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)

ENTITY_DESCRIPTIONS: tuple[BinarySensorEntityDescription, ...] = (
    BinarySensorEntityDescription(
        key="ventilation_running",
        translation_key="ventilation_running",
        device_class=BinarySensorDeviceClass.RUNNING,
    ),
)


class AirfiRunningBinarySensor(BinarySensorEntity, AirfiEntity):
    """Binary sensor that is off while either fan stands: stopped, reported faulty or measured at a standstill."""

    @property
    def is_on(self) -> bool:
        """Return whether both fans turn."""
        return self.coordinator.data.ventilation_running
