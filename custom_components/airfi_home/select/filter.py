"""How many times a year the unit reminds about changing the filters."""

from custom_components.airfi_home.utils.filter import FILTER_INTERVAL_MAX, HOLDING_REGISTER_FILTER_INTERVAL
from homeassistant.const import EntityCategory

from .register import AirfiSelectEntityDescription

ENTITY_DESCRIPTIONS: tuple[AirfiSelectEntityDescription, ...] = (
    AirfiSelectEntityDescription(
        key="filter_change_interval",
        translation_key="filter_change_interval",
        address=HOLDING_REGISTER_FILTER_INTERVAL,
        value_fn=str,
        options=[str(times_per_year) for times_per_year in range(FILTER_INTERVAL_MAX + 1)],
        entity_category=EntityCategory.CONFIG,
    ),
)
