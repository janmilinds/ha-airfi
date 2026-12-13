"""The unit's fault and alarm flags, and each error code of its error register."""

from custom_components.airfi_home.entity_utils.registers import RegisterType, bit, is_on
from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.const import EntityCategory

from .register import AirfiBinarySensorEntityDescription

ERROR_REGISTER = 32
ERROR_CODES = (0, 1, 2, 3, 4, 5, 6, 7, 8, 10)
WATER_COIL_ERROR_CODES = frozenset({5})


def _alarm(
    key: str, address: int, device_class: BinarySensorDeviceClass | None, *, water_models_only: bool = False
) -> AirfiBinarySensorEntityDescription:
    return AirfiBinarySensorEntityDescription(
        key=key,
        translation_key=key,
        register_type=RegisterType.INPUT,
        address=address,
        value_fn=is_on,
        device_class=device_class,
        entity_category=EntityCategory.DIAGNOSTIC,
        water_models_only=water_models_only,
    )


def _error_code(code: int) -> AirfiBinarySensorEntityDescription:
    return AirfiBinarySensorEntityDescription(
        key=f"error_e{code}",
        translation_key=f"error_e{code}",
        register_type=RegisterType.INPUT,
        address=ERROR_REGISTER,
        value_fn=bit(code),
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        water_models_only=code in WATER_COIL_ERROR_CODES,
    )


ENTITY_DESCRIPTIONS: tuple[AirfiBinarySensorEntityDescription, ...] = (
    _alarm("emergency_stop", 17, None),
    _alarm("freezing_risk_alarm", 18, BinarySensorDeviceClass.COLD, water_models_only=True),
    _alarm("fan_fault", 19, BinarySensorDeviceClass.PROBLEM),
    _alarm("fire_risk_alarm", 39, BinarySensorDeviceClass.SAFETY),
    *(_error_code(code) for code in ERROR_CODES),
)
