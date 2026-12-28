"""Heat recovery bypass settings of an Airfi air handling unit."""

from custom_components.airfi_home.api.registers import (
    BYPASS_ADJUSTMENT_DELAY,
    BYPASS_EXTRACT_AIR_THRESHOLD,
    BYPASS_OUTDOOR_AIR_THRESHOLD,
    WATER_COIL_BYPASS_OUTDOOR_AIR_THRESHOLDS,
)
from homeassistant.components.number import NumberDeviceClass, NumberMode
from homeassistant.const import EntityCategory, UnitOfTime

from .register import AirfiNumberEntityDescription, temperature_setting

ENTITY_DESCRIPTIONS: tuple[AirfiNumberEntityDescription, ...] = (
    temperature_setting("bypass_extract_air_threshold", BYPASS_EXTRACT_AIR_THRESHOLD),
    temperature_setting(
        "bypass_outdoor_air_threshold",
        BYPASS_OUTDOOR_AIR_THRESHOLD,
        water_coil_accepts=WATER_COIL_BYPASS_OUTDOOR_AIR_THRESHOLDS,
    ),
    AirfiNumberEntityDescription(
        key="bypass_adjustment_delay",
        translation_key="bypass_adjustment_delay",
        register=BYPASS_ADJUSTMENT_DELAY,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        native_min_value=float(BYPASS_ADJUSTMENT_DELAY.accepts[0]),
        native_max_value=float(BYPASS_ADJUSTMENT_DELAY.accepts[-1]),
        native_step=1.0,
        mode=NumberMode.BOX,
    ),
)
