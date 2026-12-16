"""Boost increase number entity for Airfi."""

from custom_components.airfi_home.entity_utils.registers import RegisterType
from custom_components.airfi_home.utils.boost import HOLDING_REGISTER_BOOST_SPEED
from homeassistant.const import EntityCategory, UnitOfRatio

from .register import AirfiNumberEntityDescription

ENTITY_DESCRIPTIONS: tuple[AirfiNumberEntityDescription, ...] = (
    AirfiNumberEntityDescription(
        key="boost_increase",
        translation_key="boost_increase",
        register_type=RegisterType.HOLDING,
        address=HOLDING_REGISTER_BOOST_SPEED,
        value_fn=int,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfRatio.PERCENTAGE,
        native_min_value=0,
        native_max_value=100,
        native_step=1,
    ),
)
