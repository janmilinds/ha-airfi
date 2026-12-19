"""Number entities whose value is one holding register, written back as it is."""

from dataclasses import dataclass

from custom_components.airfi_home.api.registers import CARBON_DIOXIDE, CARBON_DIOXIDE_BOOST_LIMIT
from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.entity_utils.registers import AirfiRegisterDescription
from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.const import EntityCategory, UnitOfRatio


@dataclass(frozen=True, kw_only=True)
class AirfiNumberEntityDescription(NumberEntityDescription, AirfiRegisterDescription[float]):
    """Number description backed by one register."""


ENTITY_DESCRIPTIONS: tuple[AirfiNumberEntityDescription, ...] = (
    AirfiNumberEntityDescription(
        key="carbon_dioxide_boost_limit",
        translation_key="carbon_dioxide_boost_limit",
        register=CARBON_DIOXIDE_BOOST_LIMIT,
        needs_reading_of=CARBON_DIOXIDE,
        entity_category=EntityCategory.CONFIG,
        device_class=NumberDeviceClass.CO2,
        native_unit_of_measurement=UnitOfRatio.PARTS_PER_MILLION,
        native_min_value=CARBON_DIOXIDE_BOOST_LIMIT.accepts[0],
        native_max_value=CARBON_DIOXIDE_BOOST_LIMIT.accepts[-1],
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
        await self.coordinator.async_write(self.entity_description.register, round(value))
        await self.coordinator.async_request_refresh()
