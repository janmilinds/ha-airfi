"""Number entities whose value is one holding register, written back as it is."""

from dataclasses import dataclass
from typing import Any

from custom_components.airfi_home.api.registers import CARBON_DIOXIDE, CARBON_DIOXIDE_BOOST_LIMIT, Register
from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.entity_utils.registers import AirfiRegisterDescription
from custom_components.airfi_home.utils import has_water_coil
from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.const import EntityCategory, UnitOfRatio, UnitOfTemperature


@dataclass(frozen=True, kw_only=True)
class AirfiNumberEntityDescription(NumberEntityDescription, AirfiRegisterDescription[float]):
    """Number description backed by one register."""

    water_coil_min_value: float | None = None
    """The lowest value a unit with a water coil accepts, where it refuses some of `native_min_value`."""


def temperature_setting(
    key: str, register: Register[Any], *, water_coil_accepts: range | None = None
) -> AirfiNumberEntityDescription:
    """Describe a temperature setting in whole °C, named by its key, that takes what its register accepts."""
    return AirfiNumberEntityDescription(
        key=key,
        translation_key=key,
        register=register,
        entity_category=EntityCategory.CONFIG,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        native_min_value=float(register.decode(register.accepts[0])),
        native_max_value=float(register.decode(register.accepts[-1])),
        water_coil_min_value=float(register.decode(water_coil_accepts[0])) if water_coil_accepts else None,
        native_step=1.0,
        mode=NumberMode.BOX,
    )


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
    def native_min_value(self) -> float:
        """Return the lowest value, which is higher on some settings of a unit with a water coil."""
        lowest = self.entity_description.water_coil_min_value
        if lowest is not None and has_water_coil(self.coordinator.config_entry):
            return lowest
        return super().native_min_value

    @property
    def native_value(self) -> float | None:
        """Return the register's value."""
        return self.entity_description.value(self.coordinator.data)

    async def async_set_native_value(self, value: float) -> None:
        """Write the value as a whole number."""
        await self._async_write(self.entity_description.register, round(value))
