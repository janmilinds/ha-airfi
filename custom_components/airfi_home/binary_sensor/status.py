"""What the unit does with the air: whether the heat recovery is bypassed and whether the unit defrosts."""

from custom_components.airfi_home.entity_utils.registers import RegisterType, is_on
from homeassistant.const import EntityCategory

from .register import AirfiBinarySensorEntityDescription


def _status(key: str, address: int) -> AirfiBinarySensorEntityDescription:
    return AirfiBinarySensorEntityDescription(
        key=key,
        translation_key=key,
        register_type=RegisterType.INPUT,
        address=address,
        value_fn=is_on,
        entity_category=EntityCategory.DIAGNOSTIC,
    )


ENTITY_DESCRIPTIONS: tuple[AirfiBinarySensorEntityDescription, ...] = (
    _status("defrost", 44),
    _status("heat_recovery_bypass", 49),
)
