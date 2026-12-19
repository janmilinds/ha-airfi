"""What the unit does with the air: whether the heat recovery is bypassed and whether the unit defrosts."""

from custom_components.airfi_home.api.registers import DEFROST, HEAT_RECOVERY_BYPASS

from .register import AirfiBinarySensorEntityDescription, diagnostic_input_flag

ENTITY_DESCRIPTIONS: tuple[AirfiBinarySensorEntityDescription, ...] = (
    diagnostic_input_flag("defrost", DEFROST),
    diagnostic_input_flag("heat_recovery_bypass", HEAT_RECOVERY_BYPASS),
)
