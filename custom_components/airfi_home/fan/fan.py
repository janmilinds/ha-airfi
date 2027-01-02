"""Fan entity for Airfi air handling unit."""

import math
from typing import TYPE_CHECKING, Any, NamedTuple

from custom_components.airfi_home.api.registers import AWAY_MODE, FAN_SPEED
from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.utils.fan import DEFAULT_SPEED, SPEED_RANGE
from homeassistant.components.fan import FanEntity, FanEntityDescription, FanEntityFeature
from homeassistant.util.percentage import percentage_to_ranged_value, ranged_value_to_percentage

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator import AirfiDataUpdateCoordinator

ATTR_OPERATING_MODE = "operating_mode"
OPERATING_MODE_AWAY = "away"
OPERATING_MODE_HOME = "home"
OPERATING_MODE_STOPPED = "stopped"


class _Request(NamedTuple):
    """The state a command requests: away mode, and a speed or None to keep the unit's."""

    away: bool
    speed: int | None


ENTITY_DESCRIPTIONS: tuple[FanEntityDescription, ...] = (
    FanEntityDescription(
        key="fan",
        translation_key="fan",
    ),
)


class AirfiFan(FanEntity, AirfiEntity):
    """Fan entity combining on/off state and speed control.

    At-home/away mode controls power: AWAY_MODE on reduces to minimum speed, off restores the
    previous speed. Speed is independently controlled through FAN_SPEED (device values 1-5 map
    to HA percentages 20-100).

    A stop also shows as off: speed 0, written by the stop button or another Modbus client, or the unit's emergency
    stop. Turning on then restarts the fans at DEFAULT_SPEED, after an emergency stop once the unit releases it. Turning
    off always means away mode and never stops the fans, and writes nothing while a stop holds: away mode would start
    fans stopped by speed 0 at speed 1.

    The operating_mode attribute shows whether away mode or a stop holds.

    A command shows its state at once, rounded to the unit's speed step, and writes only the registers whose value the
    unit does not have yet. PARALLEL_UPDATES = 1 runs the commands one at a time in the order they arrive, so a burst of
    them, such as a dragged slider, ends at the last one.
    """

    _attr_supported_features = FanEntityFeature.SET_SPEED | FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF
    _attr_speed_count = 5  # Device supports 5 speed levels

    def __init__(
        self,
        coordinator: AirfiDataUpdateCoordinator,
        entity_description: FanEntityDescription,
    ) -> None:
        """Initialize with no command under way."""
        super().__init__(coordinator, entity_description)
        self._requested: _Request | None = None

    @property
    def is_on(self) -> bool | None:
        """Return true if fan is in at-home mode (on) and not stopped.

        AWAY_MODE off is at home (on), on is away (off).
        """
        if self._requested is not None:
            return not self._requested.away
        if self.coordinator.data.stopped:
            return False
        away = self.coordinator.data.value(AWAY_MODE)
        return None if away is None else not away

    @property
    def icon(self) -> str | None:
        """Return the stopped fan icon while a stop holds, as off also means away mode; otherwise icons.json's."""
        if self._requested is None and self.coordinator.data.stopped:
            return "mdi:fan-off"
        return None

    @property
    def _stopped(self) -> bool:
        """Return whether a stop holds, which a command under way ends only when speed 0 made it."""
        data = self.coordinator.data
        return data.emergency_stop or (self.is_on is False and data.stopped_by_speed)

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
        if self.is_on is False:
            return 0
        speed = self.coordinator.data.fan_speed
        if self._requested is not None and self._requested.speed is not None:
            speed = self._requested.speed
        return None if speed is None else ranged_value_to_percentage(SPEED_RANGE, speed)

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Turn on (end away mode), and restart stopped fans at DEFAULT_SPEED."""
        if percentage:
            await self.async_set_percentage(percentage)
            return
        speed = DEFAULT_SPEED if self.coordinator.data.stopped else None
        await self._async_request(_Request(away=False, speed=speed))

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off (start away mode), unless a stop holds."""
        if self._stopped:
            return
        await self._async_request(_Request(away=True, speed=None))

    async def async_set_percentage(self, percentage: int) -> None:
        """Set fan speed percentage (20-100, maps to device 1-5)."""
        if percentage == 0:
            await self.async_turn_off()
            return
        speed = math.ceil(percentage_to_ranged_value(SPEED_RANGE, percentage))
        await self._async_request(_Request(away=False, speed=speed))

    async def _async_request(self, requested: _Request) -> None:
        """Show the requested state, write away mode and the speed where the unit has another value, then read it.

        A command the unit already matches writes nothing. The unit is read again after any write that reached it,
        also when a later one failed.
        """
        write_away = requested.away != self.coordinator.data.value(AWAY_MODE)
        if not write_away and not self._has_to_write(requested.speed):
            return
        self._requested = requested
        self.async_write_ha_state()
        reached_unit = False
        try:
            if write_away:
                await self.coordinator.async_write(AWAY_MODE, requested.away)
                reached_unit = True
            if requested.speed is not None and self._has_to_write(requested.speed):
                await self.coordinator.async_write(FAN_SPEED, requested.speed)
                reached_unit = True
        finally:
            self._requested = None
            self.async_write_ha_state()
            if reached_unit:
                await self.coordinator.async_request_refresh()

    def _has_to_write(self, speed: int | None) -> bool:
        """Return whether the unit is not known to have the speed, as right after away mode, whose speed it reported."""
        data = self.coordinator.data
        return speed is not None and (data.speed_is_from_away_mode or speed != data.value(FAN_SPEED))
