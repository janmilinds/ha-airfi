"""Switch entities for Airfi special functions (sauna, fireplace, boosted cooling) and the CO2 boost."""

from dataclasses import dataclass
from typing import Any

from custom_components.airfi_home.api.registers import (
    BOOSTED_COOLING,
    CARBON_DIOXIDE,
    CARBON_DIOXIDE_BOOST,
    FIREPLACE_FUNCTION,
    SAUNA_FUNCTION,
)
from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.entity_utils.registers import AirfiRegisterDescription
from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory


@dataclass(frozen=True, kw_only=True)
class AirfiSwitchEntityDescription(SwitchEntityDescription, AirfiRegisterDescription[bool]):
    """Switch description backed by a 0/1 holding register."""


ENTITY_DESCRIPTIONS: tuple[AirfiSwitchEntityDescription, ...] = (
    AirfiSwitchEntityDescription(
        key="fireplace_function",
        translation_key="fireplace_function",
        register=FIREPLACE_FUNCTION,
        entity_registry_enabled_default=False,
    ),
    AirfiSwitchEntityDescription(
        key="sauna_function",
        translation_key="sauna_function",
        register=SAUNA_FUNCTION,
        entity_registry_enabled_default=False,
    ),
    AirfiSwitchEntityDescription(
        key="boosted_cooling",
        translation_key="boosted_cooling",
        register=BOOSTED_COOLING,
        entity_category=EntityCategory.CONFIG,
    ),
    AirfiSwitchEntityDescription(
        key="carbon_dioxide_boost",
        translation_key="carbon_dioxide_boost",
        register=CARBON_DIOXIDE_BOOST,
        needs_reading_of=CARBON_DIOXIDE,
        entity_category=EntityCategory.CONFIG,
    ),
)


class AirfiFunctionSwitch(SwitchEntity, AirfiEntity):
    """On/off switch backed by a single holding register (0/1).

    Each switch controls a special ventilation function (sauna, fireplace,
    boosted cooling) or the CO2 boost via a dedicated Modbus holding register.
    """

    entity_description: AirfiSwitchEntityDescription

    @property
    def is_on(self) -> bool | None:
        """Return True if the function is active."""
        return self.entity_description.value(self.coordinator.data)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Activate the function."""
        await self.coordinator.async_write(self.entity_description.register, True)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Deactivate the function."""
        await self.coordinator.async_write(self.entity_description.register, False)
        await self.coordinator.async_request_refresh()
