"""Supply air temperature setting of an Airfi air handling unit."""

from custom_components.airfi_home.api.registers import (
    SUPPLY_AIR_MINIMUM,
    SUPPLY_AIR_TEMPERATURE_SETPOINT,
    WATER_COIL_SETPOINTS,
)
from custom_components.airfi_home.utils import has_water_coil
from homeassistant.components.number import NumberDeviceClass, NumberMode
from homeassistant.const import EntityCategory, UnitOfTemperature

from .register import AirfiNumberEntityDescription, AirfiRegisterNumber

ENTITY_DESCRIPTIONS: tuple[AirfiNumberEntityDescription, ...] = (
    AirfiNumberEntityDescription(
        key="supply_air_temperature_setting",
        translation_key="supply_air_temperature_setting",
        register=SUPPLY_AIR_TEMPERATURE_SETPOINT,
        entity_category=EntityCategory.CONFIG,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        native_min_value=float(SUPPLY_AIR_MINIMUM.accepts[0]),
        native_max_value=SUPPLY_AIR_TEMPERATURE_SETPOINT.accepts[-1] / 10,
        native_step=1.0,
        mode=NumberMode.BOX,
    ),
)


class AirfiTemperatureNumber(AirfiRegisterNumber):
    """Supply air temperature setting.

    The unit's heater warms the supply air up to this setting, while the supply air minimum keeps the heat recovery
    bypass from cooling the supply air below its own value. So that a lower setting takes effect, every change also
    writes the minimum, held within the range the minimum accepts. That range's floor is also this setting's: the unit
    accepts settings down to 5 °C, but the minimum could not follow them.
    """

    @property
    def native_min_value(self) -> float:
        """Return the lowest setting, 13 °C on a unit with a water coil."""
        if has_water_coil(self.coordinator.config_entry):
            return WATER_COIL_SETPOINTS[0] / 10
        return super().native_min_value

    async def async_set_native_value(self, value: float) -> None:
        """Set the supply air temperature, and the supply air minimum with it on register map 2.1 or newer."""
        await self.coordinator.async_write(SUPPLY_AIR_TEMPERATURE_SETPOINT, value)
        try:
            if self.coordinator.feature_manager.has_feature("minimum_temperature_set"):
                minimum = SUPPLY_AIR_MINIMUM.accepts
                await self.coordinator.async_write(SUPPLY_AIR_MINIMUM, min(max(round(value), minimum[0]), minimum[-1]))
        finally:
            await self.coordinator.async_request_refresh()
