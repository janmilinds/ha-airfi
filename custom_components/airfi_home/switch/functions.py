"""Switch entities for Airfi special functions (sauna, fireplace, boosted cooling) and the CO2 boost."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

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
from homeassistant.core import callback

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator import AirfiDataUpdateCoordinator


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

    Uses optimistic state updates: writes the expected value to HA immediately
    after the Modbus write succeeds, then requests a coordinator refresh to
    confirm. This prevents the UI from briefly bouncing back to the old state.
    """

    entity_description: AirfiSwitchEntityDescription

    def __init__(
        self,
        coordinator: AirfiDataUpdateCoordinator,
        entity_description: AirfiSwitchEntityDescription,
    ) -> None:
        """Initialize with no optimistic state."""
        super().__init__(coordinator, entity_description)
        self._optimistic_state: bool | None = None

    @property
    def is_on(self) -> bool | None:
        """Return True if the function is active."""
        if self._optimistic_state is not None:
            return self._optimistic_state
        return self.entity_description.value(self.coordinator.data)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Clear optimistic state when real data arrives from coordinator."""
        self._optimistic_state = None
        super()._handle_coordinator_update()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Activate the function."""
        await self.coordinator.async_write(self.entity_description.register, True)
        self._optimistic_state = True
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Deactivate the function."""
        await self.coordinator.async_write(self.entity_description.register, False)
        self._optimistic_state = False
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
