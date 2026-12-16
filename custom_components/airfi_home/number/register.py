"""Number entities whose value is one holding register, written back as it is."""

from dataclasses import dataclass

from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.entity_utils.registers import AirfiRegisterDescription, RegisterType
from custom_components.airfi_home.utils.carbon_dioxide import (
    CARBON_DIOXIDE_BOOST_LIMIT_MAX,
    CARBON_DIOXIDE_BOOST_LIMIT_MIN,
    HOLDING_REGISTER_CARBON_DIOXIDE_BOOST_LIMIT,
    INPUT_REGISTER_CARBON_DIOXIDE,
)
from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.const import EntityCategory, UnitOfRatio


@dataclass(frozen=True, kw_only=True)
class AirfiNumberEntityDescription(NumberEntityDescription, AirfiRegisterDescription[float]):
    """Number description backed by one register."""


ENTITY_DESCRIPTIONS: tuple[AirfiNumberEntityDescription, ...] = (
    AirfiNumberEntityDescription(
        key="carbon_dioxide_boost_limit",
        translation_key="carbon_dioxide_boost_limit",
        register_type=RegisterType.HOLDING,
        address=HOLDING_REGISTER_CARBON_DIOXIDE_BOOST_LIMIT,
        value_fn=int,
        needs_reading_of=INPUT_REGISTER_CARBON_DIOXIDE,
        entity_category=EntityCategory.CONFIG,
        device_class=NumberDeviceClass.CO2,
        native_unit_of_measurement=UnitOfRatio.PARTS_PER_MILLION,
        native_min_value=CARBON_DIOXIDE_BOOST_LIMIT_MIN,
        native_max_value=CARBON_DIOXIDE_BOOST_LIMIT_MAX,
        native_step=100,
        mode=NumberMode.BOX,
    ),
)


class AirfiRegisterNumber(NumberEntity, AirfiEntity):
    """Number showing one holding register and writing the value set as a whole number."""

    entity_description: AirfiNumberEntityDescription

    @property
    def native_value(self) -> float | None:
        """Return the register's value."""
        return self.entity_description.value(self.coordinator.data)

    async def async_set_native_value(self, value: float) -> None:
        """Write the value as a whole number."""
        await self.coordinator.async_set_holding_register(self.entity_description.address, round(value))
        await self.coordinator.async_request_refresh()
