"""The unit's fault and alarm flags, and each error code of its error register."""

from custom_components.airfi_home.api.registers import (
    EMERGENCY_STOP,
    ERROR_INFO,
    FAN_FAULT,
    FIRE_RISK_ALARM,
    FREEZING_RISK_ALARM,
    bit,
)
from homeassistant.components.binary_sensor import BinarySensorDeviceClass

from .register import AirfiBinarySensorEntityDescription, diagnostic_input_flag

ERROR_CODES = (0, 1, 2, 3, 4, 5, 6, 7, 8, 10)
WATER_COIL_ERROR_CODES = frozenset({5})


ENTITY_DESCRIPTIONS: tuple[AirfiBinarySensorEntityDescription, ...] = (
    diagnostic_input_flag("emergency_stop", EMERGENCY_STOP),
    diagnostic_input_flag(
        "freezing_risk_alarm", FREEZING_RISK_ALARM, BinarySensorDeviceClass.COLD, enabled_on_water_models_only=True
    ),
    diagnostic_input_flag("fan_fault", FAN_FAULT, BinarySensorDeviceClass.PROBLEM),
    diagnostic_input_flag("fire_risk_alarm", FIRE_RISK_ALARM, BinarySensorDeviceClass.SAFETY),
    *(
        diagnostic_input_flag(
            f"error_e{code}",
            ERROR_INFO,
            BinarySensorDeviceClass.PROBLEM,
            value_fn=bit(code),
            enabled_on_water_models_only=code in WATER_COIL_ERROR_CODES,
        )
        for code in ERROR_CODES
    ),
)
