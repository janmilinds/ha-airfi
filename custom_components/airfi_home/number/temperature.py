"""Supply air temperature setting of an Airfi air handling unit."""

from custom_components.airfi_home.api.registers import SUPPLY_AIR_MINIMUM, SUPPLY_AIR_TEMPERATURE_SETPOINT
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
        native_min_value=13.0,
        native_max_value=25.0,
        native_step=1.0,
        mode=NumberMode.BOX,
    ),
)


class AirfiTemperatureNumber(AirfiRegisterNumber):
    """Supply air temperature setting.

    When the ``minimum_temperature_set`` feature is available (modbus >= 2.1.0),
    also writes the supply air minimum with the whole °C value so the two
    settings stay in parity.
    """

    async def async_set_native_value(self, value: float) -> None:
        """Set the supply air temperature, and the supply air minimum with it."""
        await self.coordinator.async_write(SUPPLY_AIR_TEMPERATURE_SETPOINT, value)
        try:
            if self.coordinator.feature_manager.has_feature("minimum_temperature_set"):
                await self.coordinator.async_write(SUPPLY_AIR_MINIMUM, round(value))
        finally:
            await self.coordinator.async_request_refresh()
