"""The unit's filter change reminder."""

from custom_components.airfi_home.api.registers import FILTER_CHANGE_INTERVAL, FILTER_CHANGE_REMINDER
from homeassistant.const import EntityCategory

from .register import AirfiBinarySensorEntityDescription

ENTITY_DESCRIPTIONS: tuple[AirfiBinarySensorEntityDescription, ...] = (
    AirfiBinarySensorEntityDescription(
        key="filter_change_due",
        translation_key="filter_change_due",
        register=FILTER_CHANGE_REMINDER,
        # Of use only while the unit reminds, and an interval of 0 means that it does not.
        needs_reading_of=FILTER_CHANGE_INTERVAL,
        missing_reads=0,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)
