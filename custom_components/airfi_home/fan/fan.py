"""Fan entity for Airfi air handling unit."""

import math
from typing import TYPE_CHECKING, Any

from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.utils.fan import (
    DEFAULT_SPEED,
    HOLDING_REGISTER_FAN_ACTIVE,
    HOLDING_REGISTER_FAN_SPEED,
    SPEED_RANGE,
)
from homeassistant.components.fan import FanEntity, FanEntityDescription, FanEntityFeature
from homeassistant.util.percentage import percentage_to_ranged_value, ranged_value_to_percentage

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator import AirfiDataUpdateCoordinator

ATTR_OPERATING_MODE = "operating_mode"
OPERATING_MODE_AWAY = "away"
OPERATING_MODE_HOME = "home"
OPERATING_MODE_STOPPED = "stopped"

ENTITY_DESCRIPTIONS: tuple[FanEntityDescription, ...] = (
    FanEntityDescription(
        key="fan",
        translation_key="fan",
    ),
)


class AirfiFan(FanEntity, AirfiEntity):
    """Fan entity combining on/off state and speed control.

    At-home/away mode controls power: away mode (register 12 = 1) reduces to minimum speed,
    at-home mode (register 12 = 0) restores previous speed. Speed is independently controlled
    via register 1 (device values 1-5 map to HA percentages 20-100).

    Speed 0, written by the stop button or another Modbus client, also shows as off; turning on then restarts the fans
    at DEFAULT_SPEED. Turning off always means away mode and never stops the fans, and writes nothing while a command
    keeps them stopped: away mode would start them at speed 1.

    The operating_mode attribute shows whether away mode or a stop holds: speed 0 or the unit's forced emergency stop.

    Uses optimistic state updates: writes the expected value to HA immediately
    after the Modbus write succeeds, then requests a coordinator refresh to
    confirm. This prevents the UI from briefly bouncing back to the old state.
    """

    _attr_supported_features = FanEntityFeature.SET_SPEED | FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF
    _attr_speed_count = 5  # Device supports 5 speed levels

    def __init__(
        self,
        coordinator: AirfiDataUpdateCoordinator,
        entity_description: FanEntityDescription,
    ) -> None:
        """Initialize with no optimistic state."""
        super().__init__(coordinator, entity_description)
        self._optimistic_is_on: bool | None = None
        self._optimistic_percentage: int | None = None

    @property
    def is_on(self) -> bool | None:
        """Return true if fan is in at-home mode (on) and not stopped by speed 0.

        Device value 0 (register 12) = at-home (on), device value 1 = away (off).
        """
        if self._optimistic_is_on is not None:
            return self._optimistic_is_on
        if self.coordinator.data.stopped_by_speed:
            return False
        active = self.coordinator.data.holding_register(HOLDING_REGISTER_FAN_ACTIVE)
        return None if active is None else active == 0

    @property
    def icon(self) -> str | None:
        """Return the stopped fan icon while speed 0 holds, as off also means away mode; otherwise icons.json's."""
        if self._optimistic_is_on is None and self.coordinator.data.stopped_by_speed:
            return "mdi:fan-off"
        return None

    @property
    def _stopped(self) -> bool:
        """Return whether a command keeps the fans stopped: speed 0, or the unit's forced emergency stop."""
        data = self.coordinator.data
        return data.forced_stop or (self.is_on is False and data.stopped_by_speed)

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        """Return the operating mode: home, away, or stopped, which wins over both; None while is_on is."""
        is_on = self.is_on
        if self._stopped:
            mode: str | None = OPERATING_MODE_STOPPED
        elif is_on is None:
            mode = None
        else:
            mode = OPERATING_MODE_HOME if is_on else OPERATING_MODE_AWAY
        return {ATTR_OPERATING_MODE: mode}

    @property
    def percentage(self) -> int | None:
        """Return the current fan speed as a percentage (20-100).

        Maps device values 1-5 to HA percentages 20-100 (step 20).
        """
        if self._optimistic_percentage is not None:
            return self._optimistic_percentage
        if self.is_on is False:
            return 0
        device_speed = self.coordinator.data.holding_register(HOLDING_REGISTER_FAN_SPEED)
        return None if device_speed is None else ranged_value_to_percentage(SPEED_RANGE, device_speed)

    def _handle_coordinator_update(self) -> None:
        """Clear optimistic state when real data arrives from coordinator."""
        self._optimistic_is_on = None
        self._optimistic_percentage = None
        super()._handle_coordinator_update()

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Turn on (set at-home mode, device value 0 to register 12), and restart stopped fans at DEFAULT_SPEED."""
        if not percentage and self.coordinator.data.stopped_by_speed:
            percentage = ranged_value_to_percentage(SPEED_RANGE, DEFAULT_SPEED)
        if percentage is not None and percentage > 0:
            await self.async_set_percentage(percentage)
            return
        await self.coordinator.async_set_holding_register(HOLDING_REGISTER_FAN_ACTIVE, 0)
        self._optimistic_is_on = True
        if self._optimistic_percentage == 0:
            self._optimistic_percentage = None
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off (set away mode, device value 1 to register 12), unless a command keeps the fans stopped."""
        if self._stopped:
            return
        await self.coordinator.async_set_holding_register(HOLDING_REGISTER_FAN_ACTIVE, 1)
        self._optimistic_is_on = False
        self._optimistic_percentage = 0
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()

    async def async_set_percentage(self, percentage: int) -> None:
        """Set fan speed percentage (20-100, maps to device 1-5)."""
        if percentage == 0:
            await self.async_turn_off()
            return
        device_speed = math.ceil(percentage_to_ranged_value(SPEED_RANGE, percentage))
        await self.coordinator.async_set_holding_register(HOLDING_REGISTER_FAN_ACTIVE, 0)
        try:
            await self.coordinator.async_set_holding_register(HOLDING_REGISTER_FAN_SPEED, device_speed)
            self._optimistic_is_on = True
            self._optimistic_percentage = percentage
            self.async_write_ha_state()
        finally:
            await self.coordinator.async_request_refresh()
