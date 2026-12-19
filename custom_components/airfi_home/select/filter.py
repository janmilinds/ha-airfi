"""How many times a year the unit reminds about changing the filters."""

from custom_components.airfi_home.api.registers import FILTER_CHANGE_INTERVAL
from homeassistant.const import EntityCategory

from .register import AirfiSelectEntityDescription

ENTITY_DESCRIPTIONS: tuple[AirfiSelectEntityDescription, ...] = (
    AirfiSelectEntityDescription(
        key="filter_change_interval",
        translation_key="filter_change_interval",
        register=FILTER_CHANGE_INTERVAL,
        value_fn=str,
        options=[str(times_per_year) for times_per_year in FILTER_CHANGE_INTERVAL.accepts],
        entity_category=EntityCategory.CONFIG,
    ),
)
