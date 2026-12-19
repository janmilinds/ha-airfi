"""Binary sensors whose state is one Modbus register, or one bit of it."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from custom_components.airfi_home.api.registers import Register
from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.entity_utils.registers import AirfiRegisterDescription
from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory


@dataclass(frozen=True, kw_only=True)
class AirfiBinarySensorEntityDescription(BinarySensorEntityDescription, AirfiRegisterDescription[bool]):
    """Binary sensor description backed by one register."""

    enabled_on_water_models_only: bool = False


def diagnostic_input_flag(
    key: str,
    register: Register[Any],
    device_class: BinarySensorDeviceClass | None = None,
    *,
    value_fn: Callable[[Any], bool] = bool,
    enabled_on_water_models_only: bool = False,
) -> AirfiBinarySensorEntityDescription:
    """Describe a diagnostic binary sensor read from an input register, named by its key."""
    return AirfiBinarySensorEntityDescription(
        key=key,
        translation_key=key,
        register=register,
        value_fn=value_fn,
        device_class=device_class,
        entity_category=EntityCategory.DIAGNOSTIC,
        enabled_on_water_models_only=enabled_on_water_models_only,
    )


class AirfiRegisterBinarySensor(BinarySensorEntity, AirfiEntity):
    """Binary sensor showing one register, converted by its description."""

    entity_description: AirfiBinarySensorEntityDescription

    @property
    def is_on(self) -> bool | None:
        """Return the register's state."""
        return self.entity_description.value(self.coordinator.data)
