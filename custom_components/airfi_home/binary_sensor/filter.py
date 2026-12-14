"""The unit's filter change reminder."""

from custom_components.airfi_home.entity_utils.registers import RegisterType, is_on
from custom_components.airfi_home.utils.filter import HOLDING_REGISTER_FILTER_REMINDER
from homeassistant.const import EntityCategory

from .register import AirfiBinarySensorEntityDescription

ENTITY_DESCRIPTIONS: tuple[AirfiBinarySensorEntityDescription, ...] = (
    AirfiBinarySensorEntityDescription(
        key="filter_change_due",
        translation_key="filter_change_due",
        register_type=RegisterType.HOLDING,
        address=HOLDING_REGISTER_FILTER_REMINDER,
        value_fn=is_on,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)
