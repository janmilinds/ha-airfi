"""Heat recovery bypass settings of an Airfi air handling unit."""

from custom_components.airfi_home.api.registers import (
    BYPASS_ADJUSTMENT_INTERVAL,
    BYPASS_EXTRACT_AIR_THRESHOLD,
    BYPASS_OUTDOOR_AIR_THRESHOLD,
    WATER_COIL_BYPASS_OUTDOOR_AIR_THRESHOLDS,
)
from custom_components.airfi_home.utils import has_water_coil
from homeassistant.components.number import NumberDeviceClass, NumberMode
from homeassistant.const import EntityCategory, UnitOfTemperature, UnitOfTime

from .register import AirfiNumberEntityDescription, AirfiRegisterNumber

ENTITY_DESCRIPTIONS: tuple[AirfiNumberEntityDescription, ...] = (
    AirfiNumberEntityDescription(
        key="bypass_extract_air_threshold",
        translation_key="bypass_extract_air_threshold",
        register=BYPASS_EXTRACT_AIR_THRESHOLD,
        entity_category=EntityCategory.CONFIG,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        native_min_value=float(BYPASS_EXTRACT_AIR_THRESHOLD.accepts[0]),
        native_max_value=float(BYPASS_EXTRACT_AIR_THRESHOLD.accepts[-1]),
        native_step=1.0,
        mode=NumberMode.BOX,
    ),
    AirfiNumberEntityDescription(
        key="bypass_adjustment_interval",
        translation_key="bypass_adjustment_interval",
        register=BYPASS_ADJUSTMENT_INTERVAL,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        native_min_value=float(BYPASS_ADJUSTMENT_INTERVAL.accepts[0]),
        native_max_value=float(BYPASS_ADJUSTMENT_INTERVAL.accepts[-1]),
        native_step=1.0,
        mode=NumberMode.BOX,
    ),
)
"""The bypass settings whose range is the same on every model."""

OUTDOOR_AIR_THRESHOLD_DESCRIPTIONS: tuple[AirfiNumberEntityDescription, ...] = (
    AirfiNumberEntityDescription(
        key="bypass_outdoor_air_threshold",
        translation_key="bypass_outdoor_air_threshold",
        register=BYPASS_OUTDOOR_AIR_THRESHOLD,
        entity_category=EntityCategory.CONFIG,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        native_min_value=float(BYPASS_OUTDOOR_AIR_THRESHOLD.accepts[0]),
        native_max_value=float(BYPASS_OUTDOOR_AIR_THRESHOLD.accepts[-1]),
        native_step=1.0,
        mode=NumberMode.BOX,
    ),
)


class AirfiBypassOutdoorAirThresholdNumber(AirfiRegisterNumber):
    """Bypass outdoor air threshold, whose lowest value depends on whether the unit has a water coil."""

    @property
    def native_min_value(self) -> float:
        """Return the lowest threshold, 9 °C on a unit with a water coil."""
        if has_water_coil(self.coordinator.config_entry):
            return float(WATER_COIL_BYPASS_OUTDOOR_AIR_THRESHOLDS[0])
        return super().native_min_value
