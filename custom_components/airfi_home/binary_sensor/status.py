"""What the unit does with the air: the heat recovery bypass, the defrost and a connected cooker hood's damper."""

from custom_components.airfi_home.api.registers import COOKER_HOOD_DAMPER, DEFROST, HEAT_RECOVERY_BYPASS
from homeassistant.components.binary_sensor import BinarySensorDeviceClass

from .register import AirfiBinarySensorEntityDescription, diagnostic_input_flag

ENTITY_DESCRIPTIONS: tuple[AirfiBinarySensorEntityDescription, ...] = (
    diagnostic_input_flag(
        "cooker_hood_damper",
        COOKER_HOOD_DAMPER,
        BinarySensorDeviceClass.OPENING,
        # A closed damper and no hood both read 0, so only an open damper shows that there is a hood.
        needs_reading_of=COOKER_HOOD_DAMPER,
        missing_reads=False,
    ),
    diagnostic_input_flag("defrost", DEFROST),
    diagnostic_input_flag("heat_recovery_bypass", HEAT_RECOVERY_BYPASS),
)
