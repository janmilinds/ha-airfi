"""Whether the unit ventilates: on while both fans turn, with the cause as an attribute while they do not."""

from custom_components.airfi_home.entity import AirfiEntity
from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)

ATTR_STOP_CAUSE = "stop_cause"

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
        return self.coordinator.data.ventilation.running

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        """Return why either fan stands, the same cause as the repair issue names; None while both turn."""
        return {ATTR_STOP_CAUSE: self.coordinator.data.ventilation.stop_cause}
