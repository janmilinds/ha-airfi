"""What the unit does with the air: whether the heat recovery is bypassed and whether the unit defrosts."""

from .register import AirfiBinarySensorEntityDescription, diagnostic_input_flag

ENTITY_DESCRIPTIONS: tuple[AirfiBinarySensorEntityDescription, ...] = (
    diagnostic_input_flag("defrost", 44),
    diagnostic_input_flag("heat_recovery_bypass", 49),
)
