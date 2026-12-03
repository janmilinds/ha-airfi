"""Supply air temperature number entity for Airfi air handling unit."""

from dataclasses import dataclass

from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.entity_utils import AirfiRegisterDescription, RegisterType, signed_tenths
from custom_components.airfi_home.utils.number import HOLDING_REGISTER_MINIMUM_TEMPERATURE
from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.const import UnitOfTemperature


@dataclass(frozen=True, kw_only=True)
class AirfiTemperatureNumberEntityDescription(NumberEntityDescription, AirfiRegisterDescription[float]):
    """Temperature setting description backed by one holding register in tenths of a degree."""


ENTITY_DESCRIPTIONS: tuple[AirfiTemperatureNumberEntityDescription, ...] = (
    AirfiTemperatureNumberEntityDescription(
        key="supply_air_temperature_setting",
        translation_key="supply_air_temperature_setting",
        register_type=RegisterType.HOLDING,
        address=5,
        value_fn=signed_tenths,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        native_min_value=13.0,
        native_max_value=25.0,
        native_step=1.0,
        mode=NumberMode.BOX,
    ),
)


class AirfiTemperatureNumber(NumberEntity, AirfiEntity):
    """Supply air target temperature control.

    When the ``minimum_temperature_set`` feature is available (modbus >= 2.1.0),
    also writes holding register 50 (4x00050) with the whole °C value so the two
    settings stay in parity.
    """

    entity_description: AirfiTemperatureNumberEntityDescription

    @property
    def native_value(self) -> float | None:
        """Return the current target temperature in °C."""
        return self.entity_description.value(self.coordinator.data)

    async def async_set_native_value(self, value: float) -> None:
        """Set the supply air temperature (°C, written as value x 10)."""
        device_value = round(value * 10)
        await self.coordinator.async_set_holding_register(self.entity_description.address, device_value)
        try:
            if self.coordinator.feature_manager.has_feature("minimum_temperature_set"):
                await self.coordinator.async_set_holding_register(HOLDING_REGISTER_MINIMUM_TEMPERATURE, round(value))
        finally:
            await self.coordinator.async_request_refresh()
